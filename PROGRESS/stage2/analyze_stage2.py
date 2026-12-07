"""Stage 2: Data Correlation & Hotspot Analysis for JabRef - with an explicit decision trail.

Every threshold lives in PARAMS and every filtering step is counted, so each result in the report can be traced
back to a rule and re-derived (stage2_decisions.json feeds the charts, SUMMARY.md and the dashboard Decision Lab).

Task 2.1  Hotspot Identification
    Change frequency (24m human commits) overlaid with complexity (PMD Cognitive Complexity, SLOC, CK CBO).
    - Primary score M1: (0.5 Cog + 0.3 SLOC + 0.2 CBO, each log-normalised) x log-normalised commits, 0-100.
    - Robustness: five alternative definitions (M2-M6) rank every file; a top-5 hotspot is "robust" when it is in
      the top 10 of at least ROBUST_MIN_METHODS of the six definitions.
    - Quadrants: P90 of commits and of Cognitive Complexity split files into Hotspot / Latent debt /
      Churn without complexity / Stable & simple.
    - Package level: the same overlay for packages (distinct commits touching the package x summed Cognitive).

Task 2.2  Logical Coupling Analysis
    Funnel: Java pairs co-changed in non-bulk commits -> support >= MIN_SHARED -> confidence > CONF -> production
    only -> no build manifests -> no direct static dependency.
    - Direct dependency = import (incl. static / wildcard), same-package reference or fully qualified reference in
      either direction, read from the source with comments and string literals removed.
    - For each pair without a direct dependency the static graph is searched for what ties the two files together
      indirectly (shared dependencies, two-hop paths, common dependents) - input for the Stage 3 root causes.
    - Sensitivity grid over MIN_SHARED x CONF shows how the result depends on the two thresholds.

Task 2.3  Knowledge Loss Risk
    Funnel over production files: substantial (SLOC) -> complex (Cognitive or CBO >= P75) -> concentrated
    ownership in 24 months (main author share >= 80%) -> confirmed over the whole Git history -> owner inactive.
    - "Core" = static fan-in (files depending on it, across modules) >= P90.
    - Component level: per package, the number of authors needed to cover > 50% of the 24m file changes
      (component Bus Factor) and whether its top author is still active.

Bridge to Stage 3
    Candidate issue areas (fixed path patterns) are scored on every Stage 2 signal, so the choice of the Stage 3
    issues can be read off one evidence matrix (stage2_stage3_candidates.csv).

Inputs: PROGRESS/stage1/*.csv (+ git history for all-time ownership).  Bots excluded, aliases merged
(stage1/git_identity.py).

Outputs (PROGRESS/stage2/):
    stage2_hotspots_all.csv            every production file: score components, ranks under M1-M6, quadrant
    stage2_hotspots_top25.csv          top 25 by M1
    stage2_hotspot_robustness.csv      union of the top 10 of all methods with their ranks
    stage2_package_hotspots.csv        package-level hotspot ranking
    stage2_coupling_candidates.csv     production pairs with >= 3 shared commits and confidence >= 50%, with
                                       dependency flag (feeds the sensitivity grid and the dashboard)
    stage2_logical_coupling_gt70.csv   pairs after the confidence step, with dependency evidence and mediators
    stage2_coupling_sensitivity.csv    MIN_SHARED x CONF grid
    stage2_knowledge_loss_all.csv      every production file with knowledge-loss criteria flags
    stage2_knowledge_loss_risk.csv     files passing the ownership-concentration step, ranked by risk
    stage2_component_bus_factor.csv    package-level Bus Factor
    stage2_stage3_candidates.csv       evidence matrix for the Stage 3 selection
    stage2_decisions.json              parameters, funnel counts and decisions
    stage2_summary.json                short machine-readable summary (backwards compatible)
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
STAGE1_DIR = REPO_ROOT / "PROGRESS" / "stage1"
STAGE2_DIR = Path(__file__).resolve().parent
BASELINE_COMMIT = "454ee663981cf6c51b5fc3f190fb0ed0fcdf799b"
BASELINE_DT = datetime(2026, 11, 18, 15, 19, 13, tzinfo=timezone.utc)

sys.path.insert(0, str(STAGE1_DIR))
from git_identity import build_resolver  # noqa: E402

PARAMS = {
    # 2.1
    "hotspot_weights": {"cog": 0.5, "sloc": 0.3, "cbo": 0.2},
    "quadrant_percentile": 0.90,
    "robust_top_n": 10,
    "robust_min_methods": 5,
    "package_min_files": 3,
    # 2.2
    "bulk_commit_max_java_files": 30,
    "coupling_min_shared": 5,
    "coupling_min_confidence": 0.70,
    "sensitivity_min_shared": [3, 4, 5, 6, 8, 10],
    "sensitivity_confidence": [0.5, 0.6, 0.7, 0.8, 0.9],
    # 2.3
    "kl_min_sloc": 100,
    "kl_complex_percentile": 0.75,
    "kl_min_owner_share": 0.80,
    "kl_inactive_days": 182,
    "kl_core_fanin_percentile": 0.90,
    "component_min_files": 3,
    "component_min_sloc": 300,
    "component_min_changes": 10,
}

MANIFESTS = ("module-info.java", "package-info.java")


# ----------------------------------------------------------------------------------------------------------------
# Static dependency graph (imports, same-package and fully qualified references; comments and strings removed)
# ----------------------------------------------------------------------------------------------------------------
IMPORT_RE = re.compile(r"^\s*import\s+(static\s+)?([\w.]+?)(\.\*)?\s*;", re.M)
PACKAGE_RE = re.compile(r"^\s*package\s+([\w.]+)\s*;", re.M)
FQN_RE = re.compile(r"\borg\.jabref(?:\.[A-Za-z_$][\w$]*)+")
TYPE_TOKEN_RE = re.compile(r"\b[A-Z][\w$]*\b")


def strip_code(text: str) -> str:
    text = re.sub(r'"""[\s\S]*?"""', '""', text)
    text = re.sub(r"'(?:\\.|[^'\\])'", "''", text)
    text = re.sub(r'"(?:\\.|[^"\\\n])*"', '""', text)
    text = re.sub(r"/\*[\s\S]*?\*/", " ", text)
    text = re.sub(r"//[^\n]*", " ", text)
    return re.sub(r"^\s*(?:package|import)\s+[^;]*;", " ", text, flags=re.M)


def build_dependency_graph(files: list[str]) -> dict[str, dict[str, str]]:
    """Return deps[a][b] = kind of the first evidence that file a depends on file b."""
    info = {}
    fqn_to_file: dict[str, str] = {}
    pkg_stems: dict[str, dict[str, str]] = defaultdict(dict)
    for f in files:
        text = (REPO_ROOT / f).read_text(encoding="utf-8", errors="replace")
        m = PACKAGE_RE.search(text)
        pkg = m.group(1) if m else ""
        stem = Path(f).stem
        info[f] = (pkg, stem, text)
        fqn_to_file[f"{pkg}.{stem}" if pkg else stem] = f
        pkg_stems[pkg][stem] = f

    def resolve(name: str) -> str | None:
        parts = name.split(".")
        for k in range(len(parts), 1, -1):
            hit = fqn_to_file.get(".".join(parts[:k]))
            if hit:
                return hit
        return None

    deps: dict[str, dict[str, str]] = {}
    for f, (pkg, stem, text) in info.items():
        d: dict[str, str] = {}
        body = strip_code(text)
        tokens = set(TYPE_TOKEN_RE.findall(body))
        for static, name, wildcard in IMPORT_RE.findall(text):
            if wildcard and not static:
                for s, target in pkg_stems.get(name, {}).items():
                    if s in tokens and target != f:
                        d.setdefault(target, "import")
                continue
            target = resolve(name)
            if target and target != f:
                d.setdefault(target, "import")
        for s, target in pkg_stems.get(pkg, {}).items():
            if target != f and s in tokens:
                d.setdefault(target, "same-package reference")
        for name in FQN_RE.findall(body):
            target = resolve(name)
            if target and target != f:
                d.setdefault(target, "qualified reference")
        deps[f] = d
    return deps


# ----------------------------------------------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------------------------------------------
def lognorm(s: pd.Series) -> pd.Series:
    s = s.fillna(0).astype(float)
    return np.log1p(s) / np.log1p(s.max())


def short(path: str) -> str:
    return Path(path).stem


def package_of(path: str) -> str:
    rel = path.split("/src/main/java/", 1)[-1]
    parent = str(Path(rel).parent).replace("\\", "/")
    return parent.replace("/", ".") if parent != "." else "(default)"


def all_time_ownership(files: set[str]) -> pd.DataFrame:
    """One pass over the whole non-merge history: commits per (file, person), bots excluded, aliases merged.

    Ownership is counted twice: over all commits, and over non-bulk commits only (<= bulk_commit_max_java_files
    Java files changed). Bulk commits are mechanical (mass refactorings, API migrations, reformatting) and do not
    show who knows a file; the non-bulk figures are the primary ones for Task 2.3.

    Renames are followed (git rename detection, newest -> oldest, same technique as mine_git_history.py): the
    2025 split into jablib/ jabgui/ ... moved every file, so a path-only history would start at that move.
    """
    resolver = build_resolver(REPO_ROOT, BASELINE_COMMIT)
    res = subprocess.run(
        ["git", "log", "--no-merges", "-M", "--name-status", "--format=@@%x1f%an%x1f%ae%x1f%aI", BASELINE_COMMIT],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=True,
    )
    counts_all: dict[str, Counter[str]] = defaultdict(Counter)
    counts_nb: dict[str, Counter[str]] = defaultdict(Counter)
    last_seen: dict[str, str] = {}
    rename_map: dict[str, str] = {}  # historical path -> path at the baseline
    bulk = PARAMS["bulk_commit_max_java_files"]

    def flush(author: str | None, paths: list[str]) -> None:
        if author is None:
            return
        n_java = sum(1 for x in paths if x.endswith(".java"))
        for path in set(paths):
            if path in files:
                counts_all[path][author] += 1
                if n_java <= bulk:
                    counts_nb[path][author] += 1

    author: str | None = None
    paths: list[str] = []
    for line in res.stdout.splitlines():
        if line.startswith("@@\x1f"):
            flush(author, paths)
            paths = []
            _, name, email, date = line.split("\x1f", 3)
            if resolver.is_bot(name, email):
                author = None
            else:
                author = resolver.key(name, email)
                if author not in last_seen or date > last_seen[author]:
                    last_seen[author] = date
            continue
        parts = line.rstrip("\n").split("\t")
        if len(parts) < 2:
            continue
        status = parts[0]
        if status.startswith("R") and len(parts) == 3:
            old, new = parts[1].replace("\\", "/"), parts[2].replace("\\", "/")
            target = rename_map.get(new, new)
            rename_map[old] = target  # bot commits still feed rename tracking
            paths.append(target)
        else:
            p = parts[-1].replace("\\", "/")
            paths.append(rename_map.get(p, p))
    flush(author, paths)

    cutoff = BASELINE_DT - timedelta(days=PARAMS["kl_inactive_days"])
    rows = []
    for f in files:
        c_all = counts_all.get(f)
        if not c_all:
            rows.append({"file_path": f, "all_time_commits": 0, "all_time_authors": 0})
            continue
        c = counts_nb.get(f) or c_all  # a file only ever touched by bulk commits falls back to all commits
        top, top_n = c.most_common(1)[0]
        top_all, top_all_n = c_all.most_common(1)[0]
        last = datetime.fromisoformat(last_seen[top])
        rows.append(
            {
                "file_path": f,
                "all_time_commits": sum(c.values()),
                "all_time_authors": len(c),
                "all_time_top_author": resolver.name(top),
                "all_time_top_email": top,
                "all_time_top_share": round(top_n / sum(c.values()), 4),
                "all_time_top_last_commit": last_seen[top],
                "all_time_top_active_6m": bool(last >= cutoff),
                "all_time_commits_incl_bulk": sum(c_all.values()),
                "all_time_top_author_incl_bulk": resolver.name(top_all),
                "all_time_top_share_incl_bulk": round(top_all_n / sum(c_all.values()), 4),
            }
        )
    return pd.DataFrame(rows)


def ownership_24m_nonbulk(commit_files: pd.DataFrame, authors: pd.DataFrame) -> pd.DataFrame:
    """24-month ownership over non-bulk commits (rows of git_commit_files_24m are unique per commit and file)."""
    nb = commit_files[commit_files["java_files_in_commit"] <= PARAMS["bulk_commit_max_java_files"]]
    g = nb.groupby(["file_path", "author_email"]).size().rename("n").reset_index()
    tot = g.groupby("file_path")["n"].sum()
    top = g.sort_values(["file_path", "n", "author_email"], ascending=[True, False, True]).drop_duplicates("file_path")
    active = dict(zip(authors["author_email"], authors["active_last_6m"]))
    names = dict(zip(authors["author_email"], authors["author_name"]))
    return pd.DataFrame(
        {
            "file_path": top["file_path"].values,
            "nb_commits_24m": top["file_path"].map(tot).values,
            "nb_authors_24m": top["file_path"].map(g.groupby("file_path").size()).values,
            "nb_owner_24m": top["author_email"].map(names).values,
            "nb_owner_share_24m": (top["n"].values / top["file_path"].map(tot).values).round(4),
            "nb_owner_active_6m": top["author_email"].map(active).fillna(False).astype(bool).values,
        }
    )


# ----------------------------------------------------------------------------------------------------------------
# Task 2.1
# ----------------------------------------------------------------------------------------------------------------
METHODS = {
    "M1": "Composite (0.5 Cog + 0.3 SLOC + 0.2 CBO) x commits 24m  [primary]",
    "M2": "Equal weights (1/3 each) x commits 24m",
    "M3": "Composite x commits 12m (recency)",
    "M4": "Cognitive Complexity x commits 24m (raw product)",
    "M5": "SLOC x commits 24m (Tornhill-style)",
    "M6": "Percentile(Cognitive) x percentile(commits 24m)",
}


def task_2_1(code: pd.DataFrame, commit_files: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict]:
    w = PARAMS["hotspot_weights"]
    code["norm_cog"] = lognorm(code["pmd_cog_sum"])
    code["norm_sloc"] = lognorm(code["scc_sloc"])
    code["norm_cbo"] = lognorm(code["ck_primary_cbo"])
    code["norm_churn"] = lognorm(code["commits_24m"])
    code["norm_churn_12m"] = lognorm(code["commits_12m"])
    code["complexity_index"] = w["cog"] * code["norm_cog"] + w["sloc"] * code["norm_sloc"] + w["cbo"] * code["norm_cbo"]
    equal = (code["norm_cog"] + code["norm_sloc"] + code["norm_cbo"]) / 3

    scores = {
        "M1": code["complexity_index"] * code["norm_churn"] * 100,
        "M2": equal * code["norm_churn"] * 100,
        "M3": code["complexity_index"] * code["norm_churn_12m"] * 100,
        "M4": code["pmd_cog_sum"] * code["commits_24m"],
        "M5": code["scc_sloc"] * code["commits_24m"],
        "M6": code["pmd_cog_sum"].rank(pct=True) * code["commits_24m"].rank(pct=True),
    }
    code["hotspot_score"] = scores["M1"].round(2)
    code["cog_x_commits24m"] = scores["M4"].astype(int)
    code["sloc_x_commits24m"] = scores["M5"].astype(int)
    for k, s in scores.items():
        code[f"rank_{k}"] = s.rank(ascending=False, method="min").astype(int)

    top_n = PARAMS["robust_top_n"]
    rank_cols = [f"rank_{k}" for k in METHODS]
    code["methods_in_top5"] = (code[rank_cols] <= 5).sum(axis=1)
    code["methods_in_top10"] = (code[rank_cols] <= top_n).sum(axis=1)
    code["median_rank"] = code[rank_cols].median(axis=1)

    q = PARAMS["quadrant_percentile"]
    churn_thr = float(code["commits_24m"].quantile(q))
    cog_thr = float(code["pmd_cog_sum"].quantile(q))
    hi_churn = code["commits_24m"] >= churn_thr
    hi_cog = code["pmd_cog_sum"] >= cog_thr
    code["quadrant"] = np.select(
        [hi_churn & hi_cog, ~hi_churn & hi_cog, hi_churn & ~hi_cog],
        ["Hotspot", "Latent debt", "Churn without complexity"],
        default="Stable & simple",
    )

    code = code.sort_values("hotspot_score", ascending=False).reset_index(drop=True)
    code["hotspot_rank"] = np.arange(1, len(code) + 1)
    top5 = code.head(5)
    robust = code[code["methods_in_top10"] > 0].sort_values(["median_rank"]).copy()
    robust = robust[(robust[rank_cols] <= top_n).any(axis=1)]

    # Package level: distinct commits touching the package x summed Cognitive Complexity
    code["package"] = code["file_path"].map(package_of)
    cf = commit_files[commit_files["file_path"].isin(set(code["file_path"]))].copy()
    cf["package"] = cf["file_path"].map(package_of)
    pkg_commits = cf.groupby("package")["commit_hash"].nunique()
    pkg = (
        code.groupby("package")
        .agg(
            module=("module", "first"),
            files=("file_path", "count"),
            sloc=("scc_sloc", "sum"),
            cog_sum=("pmd_cog_sum", "sum"),
            god_classes=("smell_GodClass", "sum"),
            hotspot_files=("quadrant", lambda s: int((s == "Hotspot").sum())),
            top_file=("file_path", lambda s: short(s.iloc[0])),
        )
        .reset_index()
    )
    pkg["distinct_commits_24m"] = pkg["package"].map(pkg_commits).fillna(0).astype(int)
    pkg = pkg[pkg["files"] >= PARAMS["package_min_files"]].copy()
    pkg["package_score"] = (pkg["cog_sum"].rank(pct=True) * pkg["distinct_commits_24m"].rank(pct=True) * 100).round(1)
    pkg = pkg.sort_values("package_score", ascending=False).reset_index(drop=True)

    decisions = {
        "population_files": int(len(code)),
        "quadrant_thresholds": {"commits_24m_p90": churn_thr, "cognitive_sum_p90": cog_thr},
        "quadrant_counts": code["quadrant"].value_counts().to_dict(),
        "methods": METHODS,
        "top5": [
            {
                "rank": int(r.hotspot_rank),
                "file": r.file_path,
                "score": float(r.hotspot_score),
                "methods_in_top5": int(r.methods_in_top5),
                "methods_in_top10": int(r.methods_in_top10),
                "median_rank": float(r.median_rank),
                "robust": bool(r.methods_in_top10 >= PARAMS["robust_min_methods"]),
                "quadrant": r.quadrant,
            }
            for r in top5.itertuples()
        ],
        "latent_debt_top": code[code["quadrant"] == "Latent debt"]
        .sort_values("pmd_cog_sum", ascending=False)
        .head(5)[["file_path", "pmd_cog_sum", "commits_24m"]]
        .to_dict(orient="records"),
        "top_packages": pkg.head(10)[["package", "files", "sloc", "cog_sum", "distinct_commits_24m", "package_score"]].to_dict(orient="records"),
    }
    return code, robust, pkg, decisions


# ----------------------------------------------------------------------------------------------------------------
# Task 2.2
# ----------------------------------------------------------------------------------------------------------------
def pair_dependency(a: str, b: str, deps: dict[str, dict[str, str]]) -> tuple[bool, str]:
    reasons = []
    if b in deps.get(a, {}):
        reasons.append(f"{short(a)} -> {short(b)} ({deps[a][b]})")
    if a in deps.get(b, {}):
        reasons.append(f"{short(b)} -> {short(a)} ({deps[b][a]})")
    return bool(reasons), "; ".join(reasons) if reasons else "none"


def mediators(a: str, b: str, deps: dict[str, dict[str, str]], rdeps: dict[str, set[str]], fanin: dict[str, int]) -> dict:
    da, db = set(deps.get(a, {})), set(deps.get(b, {}))
    shared = sorted(da & db, key=lambda m: (fanin.get(m, 0), m))
    two_hop = sorted(
        {f"{short(a)} -> {short(m)} -> {short(b)}" for m in da if b in deps.get(m, {})}
        | {f"{short(b)} -> {short(m)} -> {short(a)}" for m in db if a in deps.get(m, {})}
    )
    common_users = sorted(rdeps.get(a, set()) & rdeps.get(b, set()), key=lambda m: (fanin.get(m, 0), m))
    if two_hop:
        link = "two-hop path"
    elif shared:
        link = "shared dependency"
    elif common_users:
        link = "common dependent"
    else:
        link = "no static link (convention / data / build only)"
    return {
        "indirect_link": link,
        "two_hop_paths": "; ".join(two_hop[:3]),
        "shared_dependencies": "; ".join(short(m) for m in shared[:4]) + (f" (+{len(shared) - 4})" if len(shared) > 4 else ""),
        "common_dependents": "; ".join(short(m) for m in common_users[:4]) + (f" (+{len(common_users) - 4})" if len(common_users) > 4 else ""),
    }


def task_2_2(commit_files: pd.DataFrame, evo: pd.DataFrame, production: set[str], deps, rdeps, fanin) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict]:
    bulk = PARAMS["bulk_commit_max_java_files"]
    nb = commit_files[(commit_files["java_files_in_commit"] >= 2) & (commit_files["java_files_in_commit"] <= bulk)]
    pair_counts: Counter[tuple[str, str]] = Counter()
    for _, g in nb.groupby("commit_hash"):
        for a, b in combinations(sorted(set(g["file_path"])), 2):
            pair_counts[(a, b)] += 1
    commits = dict(zip(evo["file_path"], evo["commits_24m"]))

    rows = []
    for (a, b), shared in pair_counts.items():
        ca, cb = commits.get(a, 0), commits.get(b, 0)
        conf_ab, conf_ba = (shared / ca if ca else 0.0), (shared / cb if cb else 0.0)
        rows.append((a, b, shared, ca, cb, conf_ab, conf_ba))
    pairs = pd.DataFrame(rows, columns=["file_a", "file_b", "shared_commits", "commits_a", "commits_b", "confidence_a_to_b", "confidence_b_to_a"])
    pairs["max_confidence"] = pairs[["confidence_a_to_b", "confidence_b_to_a"]].max(axis=1)
    pairs["is_production"] = pairs["file_a"].str.contains("/src/main/java/", regex=False) & pairs["file_b"].str.contains("/src/main/java/", regex=False)
    pairs["is_module_info"] = pairs["file_a"].str.endswith(MANIFESTS) | pairs["file_b"].str.endswith(MANIFESTS)

    min_shared, conf = PARAMS["coupling_min_shared"], PARAMS["coupling_min_confidence"]
    f0 = pairs
    f1 = f0[f0["shared_commits"] >= min_shared]
    f2 = f1[f1["max_confidence"] > conf]
    f3 = f2[f2["is_production"]]
    f4 = f3[~f3["is_module_info"]]

    # dependency check for every production pair that any sensitivity cell can reach
    cand = pairs[
        pairs["is_production"]
        & ~pairs["is_module_info"]
        & (pairs["shared_commits"] >= min(PARAMS["sensitivity_min_shared"]))
        & (pairs["max_confidence"] >= min(PARAMS["sensitivity_confidence"]))
    ].copy()
    dep = [pair_dependency(a, b, deps) for a, b in zip(cand["file_a"], cand["file_b"])]
    cand["has_direct_dep"] = [d[0] for d in dep]
    cand["dep_reason"] = [d[1] for d in dep]
    cand["same_package"] = [package_of(a) == package_of(b) for a, b in zip(cand["file_a"], cand["file_b"])]
    cand["same_module"] = cand["file_a"].str.split("/").str[0] == cand["file_b"].str.split("/").str[0]

    grid = []
    for s in PARAMS["sensitivity_min_shared"]:
        for c in PARAMS["sensitivity_confidence"]:
            sel = cand[(cand["shared_commits"] >= s) & (cand["max_confidence"] > c)]
            grid.append({"min_shared": s, "min_confidence": c, "pairs": int(len(sel)), "pairs_without_direct_dep": int((~sel["has_direct_dep"]).sum())})
    grid_df = pd.DataFrame(grid)

    # Result table: every production pair after the confidence step (manifests flagged), with evidence
    res = f3.copy()
    res_dep = [pair_dependency(a, b, deps) if not m else (True, "build manifest") for a, b, m in zip(res["file_a"], res["file_b"], res["is_module_info"])]
    res["has_direct_dep"] = [d[0] for d in res_dep]
    res["dep_reason"] = [d[1] for d in res_dep]
    med = [mediators(a, b, deps, rdeps, fanin) if not d else {} for a, b, d in zip(res["file_a"], res["file_b"], res["has_direct_dep"])]
    med_df = pd.DataFrame(med, index=res.index)
    res = pd.concat([res, med_df], axis=1)
    res["jaccard_similarity"] = (res["shared_commits"] / (res["commits_a"] + res["commits_b"] - res["shared_commits"])).round(4)
    res = res.sort_values(["is_module_info", "has_direct_dep", "shared_commits", "max_confidence"], ascending=[True, True, False, False])
    no_dep = res[~res["has_direct_dep"] & ~res["is_module_info"]]

    # clusters among the hidden-coupling pairs
    parent: dict[str, str] = {}

    def find(x: str) -> str:
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for a, b in zip(no_dep["file_a"], no_dep["file_b"]):
        parent[find(a)] = find(b)
    clusters: dict[str, list[str]] = defaultdict(list)
    for f in set(no_dep["file_a"]) | set(no_dep["file_b"]):
        clusters[find(f)].append(short(f))
    cluster_list = sorted((sorted(v) for v in clusters.values()), key=len, reverse=True)

    excluded_with_dep = f4.merge(res[["file_a", "file_b", "has_direct_dep", "dep_reason"]], on=["file_a", "file_b"])
    decisions = {
        "funnel": [
            {"step": "Java file pairs changed together in >= 1 non-bulk commit", "pairs": int(len(f0))},
            {"step": f"Support: >= {min_shared} shared commits", "pairs": int(len(f1))},
            {"step": f"Confidence: > {int(conf * 100)}% in at least one direction", "pairs": int(len(f2))},
            {"step": "Both files are production code (no tests)", "pairs": int(len(f3))},
            {"step": "No build manifests (module-info / package-info)", "pairs": int(len(f4))},
            {"step": "No direct static dependency in either direction", "pairs": int(len(no_dep))},
        ],
        "why_support_filter": {
            "pairs_conf_gt70_with_lt5_shared": int(((f0["shared_commits"] < min_shared) & (f0["max_confidence"] > conf)).sum()),
            "of_which_one_or_two_shared": int(((f0["shared_commits"] <= 2) & (f0["max_confidence"] > conf)).sum()),
        },
        "excluded_test_pairs": int(len(f2) - len(f3)),
        "excluded_manifest_pairs": int(len(f3) - len(f4)),
        "excluded_with_direct_dependency": excluded_with_dep[excluded_with_dep["has_direct_dep"]][["file_a", "file_b", "dep_reason"]]
        .assign(file_a=lambda d: d["file_a"].map(short), file_b=lambda d: d["file_b"].map(short))
        .to_dict(orient="records"),
        "hidden_pairs": no_dep[["file_a", "file_b", "shared_commits", "confidence_a_to_b", "confidence_b_to_a", "indirect_link", "two_hop_paths", "shared_dependencies"]]
        .assign(file_a=lambda d: d["file_a"].map(short), file_b=lambda d: d["file_b"].map(short))
        .to_dict(orient="records"),
        "hidden_pair_clusters": cluster_list,
        "indirect_link_counts": no_dep["indirect_link"].value_counts().to_dict(),
        "cross_module_hidden_pairs": int((no_dep["file_a"].str.split("/").str[0] != no_dep["file_b"].str.split("/").str[0]).sum()),
    }
    return res, cand, grid_df, decisions


# ----------------------------------------------------------------------------------------------------------------
# Task 2.3
# ----------------------------------------------------------------------------------------------------------------
def task_2_3(code: pd.DataFrame, at: pd.DataFrame, commit_files: pd.DataFrame, authors: pd.DataFrame, fanin: dict[str, int]) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    p = PARAMS
    kl = code.merge(at, on="file_path", how="left").merge(ownership_24m_nonbulk(commit_files, authors), on="file_path", how="left")
    # files only ever touched by bulk commits in the window fall back to the all-commit ownership of Stage 1
    kl["ownership_basis"] = np.where(kl["nb_owner_share_24m"].isna(), "all commits", "non-bulk commits")
    kl["nb_owner_24m"] = kl["nb_owner_24m"].fillna(kl["main_author_name"])
    kl["nb_owner_share_24m"] = kl["nb_owner_share_24m"].fillna(kl["main_author_share"])
    kl["nb_owner_active_6m"] = kl["nb_owner_active_6m"].astype("boolean").fillna(kl["main_author_active_6m"].astype("boolean")).astype(bool)
    kl["nb_authors_24m"] = kl["nb_authors_24m"].fillna(kl["distinct_authors_24m"]).astype(int)
    kl["static_fan_in"] = kl["file_path"].map(fanin).fillna(0).astype(int)
    cog_thr = float(code["pmd_cog_sum"].quantile(p["kl_complex_percentile"]))
    cbo_thr = float(code["ck_primary_cbo"].fillna(0).quantile(p["kl_complex_percentile"]))
    core_thr = float(kl["static_fan_in"].quantile(p["kl_core_fanin_percentile"]))

    kl["c_substantial"] = kl["scc_sloc"] >= p["kl_min_sloc"]
    kl["c_complex"] = (kl["pmd_cog_sum"] >= cog_thr) | (kl["ck_primary_cbo"].fillna(0) >= cbo_thr)
    kl["c_concentrated_24m"] = kl["nb_owner_share_24m"] >= p["kl_min_owner_share"]
    kl["c_bus_factor_1_24m"] = kl["nb_authors_24m"] == 1
    # confirmed = the SAME person also owns >= threshold of the whole (rename-following, non-bulk) history
    kl["c_confirmed_all_time"] = (kl["all_time_top_share"].fillna(0) >= p["kl_min_owner_share"]) & (kl["all_time_top_author"] == kl["nb_owner_24m"])
    kl["c_owner_inactive"] = ~kl["nb_owner_active_6m"]
    kl["c_core"] = kl["static_fan_in"] >= core_thr

    s1 = kl["c_substantial"]
    s2 = s1 & kl["c_complex"]
    s3 = s2 & kl["c_concentrated_24m"]
    s4 = s3 & kl["c_confirmed_all_time"]
    s5 = s4 & kl["c_owner_inactive"]

    # Same funnel with bulk commits counted (Stage 1 ownership), to show what the bulk filter changes
    b3 = s2 & (kl["main_author_share"] >= p["kl_min_owner_share"])
    b4 = b3 & (kl["all_time_top_share_incl_bulk"].fillna(0) >= p["kl_min_owner_share"]) & (kl["all_time_top_author_incl_bulk"] == kl["main_author_name"])
    b5 = b4 & (kl["main_author_active_6m"] == False)  # noqa: E712
    bulk_comparison = {
        "concentrated_24m": [int(b3.sum()), int(s3.sum())],
        "confirmed_all_time": [int(b4.sum()), int(s4.sum())],
        "owner_inactive": [int(b5.sum()), int(s5.sum())],
        "only_with_bulk": sorted(short(f) for f in kl.loc[b5 & ~s5, "file_path"]),
        "only_without_bulk": sorted(short(f) for f in kl.loc[s5 & ~b5, "file_path"]),
    }
    kl["kl_stage"] = np.select(
        [s5, s4, s3, s2, s1],
        ["5 owner inactive", "4 confirmed all-time", "3 concentrated 24m", "2 complex", "1 substantial"],
        default="0 small",
    )
    kl["risk_score"] = (
        kl["complexity_index"].rank(pct=True)
        * kl["all_time_top_share"].fillna(kl["nb_owner_share_24m"])
        * np.where(kl["c_owner_inactive"], 1.5, 1.0)
        * np.where(kl["c_core"], 1.25, 1.0)
        * 100
    ).round(1)

    risk = kl[s3].sort_values(["c_owner_inactive", "c_confirmed_all_time", "risk_score"], ascending=[False, False, False]).copy()

    # Component (package) Bus Factor over the 24m human, non-bulk file changes
    active = dict(zip(authors["author_email"], authors["active_last_6m"]))
    names = dict(zip(authors["author_email"], authors["author_name"]))
    cf = commit_files[
        commit_files["file_path"].isin(set(code["file_path"])) & (commit_files["java_files_in_commit"] <= p["bulk_commit_max_java_files"])
    ].copy()
    cf["package"] = cf["file_path"].map(package_of)
    pkg_meta = code.assign(package=code["file_path"].map(package_of)).groupby("package").agg(
        module=("module", "first"), files=("file_path", "count"), sloc=("scc_sloc", "sum"), cog_sum=("pmd_cog_sum", "sum")
    )
    comp_rows = []
    for pkg, g in cf.groupby("package"):
        meta = pkg_meta.loc[pkg] if pkg in pkg_meta.index else None
        if meta is None or meta["files"] < p["component_min_files"] or meta["sloc"] < p["component_min_sloc"]:
            continue
        if len(g) < p["component_min_changes"]:
            continue  # too little activity in the window to say who holds the knowledge
        touches = g["author_email"].value_counts()
        total = touches.sum()
        cum = touches.cumsum() / total
        bus_factor = int((cum < 0.5).sum() + 1)
        top = touches.index[0]
        comp_rows.append(
            {
                "package": pkg,
                "module": meta["module"],
                "files": int(meta["files"]),
                "sloc": int(meta["sloc"]),
                "cog_sum": int(meta["cog_sum"]),
                "authors_24m": int(len(touches)),
                "file_changes_24m": int(total),
                "top_author": names.get(top, top),
                "top_author_share": round(float(touches.iloc[0] / total), 3),
                "top_author_active_6m": bool(active.get(top, False)),
                "component_bus_factor": bus_factor,
            }
        )
    comp = pd.DataFrame(comp_rows)
    comp_cog_thr = float(comp["cog_sum"].quantile(p["kl_complex_percentile"]))
    comp["complex_component"] = comp["cog_sum"] >= comp_cog_thr
    comp = comp.sort_values(["component_bus_factor", "top_author_active_6m", "cog_sum"], ascending=[True, True, False])

    decisions = {
        "thresholds": {
            "min_sloc": p["kl_min_sloc"],
            "cognitive_sum_p75": cog_thr,
            "cbo_p75": cbo_thr,
            "owner_share": p["kl_min_owner_share"],
            "inactive_days": p["kl_inactive_days"],
            "core_static_fan_in_p90": core_thr,
            "component_cognitive_sum_p75": comp_cog_thr,
        },
        "funnel": [
            {"step": "Production code files", "files": int(len(kl))},
            {"step": f"Substantial: SLOC >= {p['kl_min_sloc']}", "files": int(s1.sum())},
            {"step": f"Complex: Cognitive >= {cog_thr:g} or CBO >= {cbo_thr:g} (P75)", "files": int(s2.sum())},
            {"step": f"Concentrated: 24m main author >= {int(p['kl_min_owner_share'] * 100)}% of non-bulk commits", "files": int(s3.sum())},
            {"step": f"Confirmed: same owner >= {int(p['kl_min_owner_share'] * 100)}% of whole history", "files": int(s4.sum())},
            {"step": "Owner inactive for > 6 months", "files": int(s5.sum())},
        ],
        "bulk_filter_comparison_with_vs_without": bulk_comparison,
        "files_with_ownership_from_all_commits": int((kl["ownership_basis"] == "all commits").sum()),
        "strict_bus_factor_1_in_funnel": int((s3 & kl["c_bus_factor_1_24m"]).sum()),
        "core_files_at_confirmed_step": int((s4 & kl["c_core"]).sum()),
        "inactive_owner_files": kl[s5][["file_path", "scc_sloc", "pmd_cog_sum", "ck_primary_cbo", "nb_owner_24m", "nb_owner_share_24m", "all_time_top_share", "static_fan_in"]].to_dict(orient="records"),
        "confirmed_core_files": kl[s4 & kl["c_core"]][["file_path", "scc_sloc", "pmd_cog_sum", "static_fan_in", "all_time_top_author", "all_time_top_share"]].to_dict(orient="records"),
        "components_evaluated": int(len(comp)),
        "components_bus_factor_1": int((comp["component_bus_factor"] == 1).sum()),
        "components_bus_factor_1_inactive_owner": comp[(comp["component_bus_factor"] == 1) & ~comp["top_author_active_6m"]][
            ["package", "files", "sloc", "cog_sum", "top_author", "top_author_share"]
        ].to_dict(orient="records"),
        "complex_components_bus_factor_1": comp[(comp["component_bus_factor"] == 1) & comp["complex_component"]][
            ["package", "files", "sloc", "cog_sum", "top_author", "top_author_share", "top_author_active_6m"]
        ].to_dict(orient="records"),
    }
    return kl, risk, comp, decisions


# ----------------------------------------------------------------------------------------------------------------
# Bridge to Stage 3: candidate issue areas x Stage 2 signals
# ----------------------------------------------------------------------------------------------------------------
CANDIDATE_AREAS = [
    ("Preferences subsystem", r"/logic/preferences/|/gui/preferences/|/migrations/PreferencesMigrations"),
    ("LibraryTab", r"/gui/LibraryTab\.java$"),
    ("Main window (JabRefFrame)", r"/gui/frame/JabRefFrame(ViewModel)?\.java$"),
    ("Citation relations tab", r"/citationrelationtab/"),
    ("External file import (ImportHandler)", r"/gui/externalfiles/ImportHandler\.java$"),
    ("Git integration", r"/git/"),
    ("Guided walkthrough", r"/gui/walkthrough/"),
    ("Language server (jabls)", r"^jabls/"),
    ("Legacy import parsers", r"/importer/fileformat/(MedlineImporter|RisImporter|ModsImporter|BibtexParser)\.java$|/BracketedPattern\.java$"),
]


def stage3_candidates(code: pd.DataFrame, kl: pd.DataFrame, coupling: pd.DataFrame, commit_files: pd.DataFrame, ss: pd.DataFrame) -> pd.DataFrame:
    hidden = coupling[~coupling["has_direct_dep"] & ~coupling["is_module_info"]]
    ss_flag = set(ss.loc[ss["ss_flag"], "file_path"])
    rows = []
    for name, pattern in CANDIDATE_AREAS:
        rx = re.compile(pattern)
        sel = code[code["file_path"].map(lambda f: bool(rx.search(f)))]
        files = set(sel["file_path"])
        k = kl[kl["file_path"].isin(files)]
        rows.append(
            {
                "area": name,
                "pattern": pattern,
                "files": len(files),
                "sloc": int(sel["scc_sloc"].sum()),
                "best_hotspot_rank": int(sel["hotspot_rank"].min()),
                "files_in_hotspot_quadrant": int((sel["quadrant"] == "Hotspot").sum()),
                "distinct_commits_24m": int(commit_files[commit_files["file_path"].isin(files)]["commit_hash"].nunique()),
                "cog_sum": int(sel["pmd_cog_sum"].sum()),
                "max_method_cog": int(sel["pmd_cog_max"].max()),
                "god_classes": int(sel["smell_GodClass"].sum()),
                "shotgun_surgery_files": len(files & ss_flag),
                "hidden_coupling_pairs": int((hidden["file_a"].isin(files) | hidden["file_b"].isin(files)).sum()),
                "knowledge_loss_files": int(k["c_confirmed_all_time"].where(k["c_substantial"] & k["c_complex"] & k["c_concentrated_24m"], False).sum()),
                # same rule as funnel step 6 of Task 2.3 (confirmed over whole history AND owner inactive)
                "inactive_owner_files": int((k["c_substantial"] & k["c_complex"] & k["c_concentrated_24m"] & k["c_confirmed_all_time"] & k["c_owner_inactive"]).sum()),
                "duplicated_lines": int(sel["cpd_duplicated_lines"].fillna(0).sum()),
            }
        )
    df = pd.DataFrame(rows)
    df["signal_hotspot"] = df["best_hotspot_rank"] <= PARAMS["robust_top_n"]
    df["signal_change_coupling"] = (df["shotgun_surgery_files"] > 0) | (df["hidden_coupling_pairs"] > 0)
    df["signal_design_smell"] = (df["god_classes"] > 0) | (df["max_method_cog"] >= 25)
    df["signal_knowledge_loss"] = df["knowledge_loss_files"] > 0
    df["signal_duplication"] = df["duplicated_lines"] > 0
    sig = [c for c in df.columns if c.startswith("signal_")]
    df["signals_hit"] = df[sig].sum(axis=1)
    return df.sort_values(["signals_hit", "best_hotspot_rank"], ascending=[False, True]).reset_index(drop=True)


# ----------------------------------------------------------------------------------------------------------------
def main() -> None:
    STAGE2_DIR.mkdir(parents=True, exist_ok=True)
    master = pd.read_csv(STAGE1_DIR / "stage1_master_java_metrics.csv")
    evo = pd.read_csv(STAGE1_DIR / "git_file_evolution_24m.csv")
    commit_files = pd.read_csv(STAGE1_DIR / "git_commit_files_24m.csv")
    authors = pd.read_csv(STAGE1_DIR / "git_author_activity_24m.csv")
    ss = pd.read_csv(STAGE1_DIR / "shotgun_surgery_metrics.csv")

    code = master[~master["file_path"].str.endswith(MANIFESTS)].copy()
    production = set(code["file_path"])

    print("Building static dependency graph...", flush=True)
    deps = build_dependency_graph(sorted(production))
    rdeps: dict[str, set[str]] = defaultdict(set)
    for a, d in deps.items():
        for b in d:
            rdeps[b].add(a)
    fanin = {f: len(rdeps.get(f, ())) for f in production}

    print("Task 2.1...", flush=True)
    code, robust, pkg, d21 = task_2_1(code, commit_files)
    code["static_fan_in"] = code["file_path"].map(fanin)
    code["static_fan_out"] = code["file_path"].map(lambda f: len(deps.get(f, {})))

    print("Task 2.2...", flush=True)
    coupling, cand, grid, d22 = task_2_2(commit_files, evo, production, deps, rdeps, fanin)

    print("Task 2.3 (all-time ownership pass)...", flush=True)
    at = all_time_ownership(production)
    kl, risk, comp, d23 = task_2_3(code, at, commit_files, authors, fanin)

    cands = stage3_candidates(code, kl, coupling, commit_files, ss)

    # ---------------- outputs ----------------
    rank_cols = [f"rank_{k}" for k in METHODS]
    hs_cols = [
        "hotspot_rank", "file_path", "module", "package", "hotspot_score", "complexity_index", "norm_cog", "norm_sloc", "norm_cbo", "norm_churn",
        *rank_cols, "methods_in_top5", "methods_in_top10", "median_rank", "quadrant",
        "cog_x_commits24m", "sloc_x_commits24m", "commits_24m", "commits_12m", "total_churn_lines_24m", "scc_sloc", "pmd_cog_sum", "pmd_cog_max",
        "pmd_cyclo_class_total", "ck_primary_wmc", "ck_primary_cbo", "ck_primary_dit", "ck_primary_lcom_norm", "static_fan_in", "static_fan_out",
        "pmd_total_smells", "smell_GodClass", "distinct_authors_24m", "main_author_share",
    ]
    code[hs_cols].round(4).to_csv(STAGE2_DIR / "stage2_hotspots_all.csv", index=False)
    code[hs_cols].head(25).round(4).to_csv(STAGE2_DIR / "stage2_hotspots_top25.csv", index=False)
    robust[["hotspot_rank", "file_path", *rank_cols, "methods_in_top5", "methods_in_top10", "median_rank", "quadrant"]].to_csv(
        STAGE2_DIR / "stage2_hotspot_robustness.csv", index=False
    )
    pkg.to_csv(STAGE2_DIR / "stage2_package_hotspots.csv", index=False)

    coupling.round(4).to_csv(STAGE2_DIR / "stage2_logical_coupling_gt70.csv", index=False)
    cand.round(4).to_csv(STAGE2_DIR / "stage2_coupling_candidates.csv", index=False)
    grid.to_csv(STAGE2_DIR / "stage2_coupling_sensitivity.csv", index=False)

    kl_cols = [
        "file_path", "module", "kl_stage", "risk_score", "scc_sloc", "pmd_cog_sum", "pmd_cog_max", "ck_primary_wmc", "ck_primary_cbo", "static_fan_in",
        "pmd_total_smells", "commits_24m", "distinct_authors_24m", "main_author_name", "main_author_share", "main_author_active_6m",
        "ownership_basis", "nb_commits_24m", "nb_authors_24m", "nb_owner_24m", "nb_owner_share_24m", "nb_owner_active_6m",
        "all_time_commits", "all_time_authors", "all_time_top_author", "all_time_top_share", "all_time_top_active_6m", "all_time_top_last_commit",
        "all_time_commits_incl_bulk", "all_time_top_author_incl_bulk", "all_time_top_share_incl_bulk",
        "c_substantial", "c_complex", "c_concentrated_24m", "c_bus_factor_1_24m", "c_confirmed_all_time", "c_owner_inactive", "c_core",
    ]
    kl[kl_cols].to_csv(STAGE2_DIR / "stage2_knowledge_loss_all.csv", index=False)
    risk[kl_cols].to_csv(STAGE2_DIR / "stage2_knowledge_loss_risk.csv", index=False)
    comp.to_csv(STAGE2_DIR / "stage2_component_bus_factor.csv", index=False)
    cands.to_csv(STAGE2_DIR / "stage2_stage3_candidates.csv", index=False)

    decisions = {"baseline_commit": BASELINE_COMMIT, "params": PARAMS, "task_2_1": d21, "task_2_2": d22, "task_2_3": d23,
                 "stage3_candidates": cands.drop(columns=["pattern"]).to_dict(orient="records")}
    (STAGE2_DIR / "stage2_decisions.json").write_text(json.dumps(decisions, indent=2, default=str), encoding="utf-8")

    no_dep = coupling[~coupling["has_direct_dep"] & ~coupling["is_module_info"]]
    summary = {
        "top5_hotspots": code[hs_cols].head(5).round(4).to_dict(orient="records"),
        "logical_coupling_gt70_total": int(len(coupling)),
        "logical_coupling_gt70_no_direct_dep_non_manifest": int(len(no_dep)),
        "knowledge_loss_funnel": d23["funnel"],
        "knowledge_loss_inactive_owner_count": int(kl["kl_stage"].eq("5 owner inactive").sum()),
    }
    (STAGE2_DIR / "stage2_summary.json").write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")

    # ---------------- console report ----------------
    pd.set_option("display.width", 250)
    print("\n=== 2.1 TOP 10 HOTSPOTS (M1) with robustness ===")
    print(code[["hotspot_rank", "file_path", "hotspot_score", *rank_cols, "methods_in_top10", "quadrant"]].head(10).assign(file_path=lambda d: d.file_path.map(short)).to_string(index=False))
    print("quadrants:", d21["quadrant_counts"], d21["quadrant_thresholds"])
    print("\n=== 2.1 TOP 10 PACKAGES ===")
    print(pkg.head(10)[["package", "files", "sloc", "cog_sum", "distinct_commits_24m", "package_score"]].to_string(index=False))
    print("\n=== 2.2 FUNNEL ===")
    for s in d22["funnel"]:
        print(f"  {s['pairs']:>7}  {s['step']}")
    print(no_dep[["file_a", "file_b", "shared_commits", "indirect_link", "two_hop_paths", "shared_dependencies"]].assign(file_a=lambda d: d.file_a.map(short), file_b=lambda d: d.file_b.map(short)).to_string(index=False))
    print("clusters:", d22["hidden_pair_clusters"])
    print(grid.pivot(index="min_shared", columns="min_confidence", values="pairs_without_direct_dep"))
    print("\n=== 2.3 FUNNEL ===")
    for s in d23["funnel"]:
        print(f"  {s['files']:>7}  {s['step']}")
    print("bulk comparison:", d23["bulk_filter_comparison_with_vs_without"])
    print(risk[["file_path", "kl_stage", "risk_score", "scc_sloc", "pmd_cog_sum", "static_fan_in", "nb_owner_24m", "nb_owner_share_24m", "all_time_top_share", "c_core"]].head(15).assign(file_path=lambda d: d.file_path.map(short)).to_string(index=False))
    print("components BF=1:", d23["components_bus_factor_1"], "of", d23["components_evaluated"])
    print(comp.head(12).to_string(index=False))
    print("\n=== STAGE 3 CANDIDATES ===")
    print(cands.drop(columns=["pattern"]).to_string(index=False))


if __name__ == "__main__":
    main()
