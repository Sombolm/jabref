"""Stage 2: Data Correlation & Hotspot Analysis for JabRef - every rule taken from a published study.

Every threshold lives in PARAMS and every filtering step is counted, so each result in the report can be traced
back to a rule and its source (stage2_decisions.json feeds the charts, SUMMARY.md and the report).

Task 2.1  Hotspot Identification (Tornhill, Your Code as a Crime Scene, 2015)
    A hotspot is code that is complex and changed often: the files above a complexity threshold are ranked by their
    number of commits. Three choices are open, so all combinations are computed, as an uncertainty analysis of a
    ranking prescribes (Saisana, Saltelli & Tarantola 2005; OECD/JRC 2008):
      complexity measure  sum of cyclomatic complexity of the file's methods, sum of cognitive complexity, LOC
      threshold           above the 70 / 80 / 90% quantile of production files (the quantile levels of Alves et al.
                          2010)
      window              commits in the last 12 or 24 months
    -> 18 rankings. A file not above the threshold in a ranking has no rank there (counted as worse than any rank).
    The top 5 are the files with the best median rank over the 18 rankings; ties are reported, not broken.

Task 2.2  Logical Coupling Analysis
    Funnel: Java pairs co-changed in non-bulk commits -> support >= 5 shared commits (the strictest minimum support
    evaluated by Zimmermann et al. 2004) -> confidence > 70% (assignment; HIST calibrated 0.70) -> production only ->
    no build manifests -> no direct static dependency.
    - Direct dependency = import (incl. static / wildcard), same-package reference or fully qualified reference in
      either direction, read from the source with comments and string literals removed.
    - For each pair without a direct dependency the static graph is searched for what ties the two files together
      indirectly (shared dependencies, two-hop paths, common dependents) - input for the Stage 3 root causes.
    - Sensitivity grid over MIN_SHARED x CONF shows how the result depends on the two thresholds.

Task 2.3  Knowledge Loss Risk
    Complex (a method with cyclomatic complexity > 14, the 90% threshold of Alves et al. 2010, as in Task 1.1) and
    core (static fan-in > 22, the 80% fan-in threshold of Alves et al. 2010) files, read in two ways:
      authorship   one author by Degree of Authorship over the whole history (Avelino et al. 2016) -> author left
      maintenance  changed in the last 24 months by one person only (non-bulk human commits) -> that person left
    Left = last commit at least one year before the newest commit (Avelino et al. 2019). 'Especially if no longer
    active' ranks the cases, it does not filter them.
    Code whose only author has left, grouped by that author (files, LOC, complex and core files, recent changes).
    Packages with truck factor 1 whose developer has left feed the Stage 3 evidence matrix.

Bridge to Stage 3
    Candidate issue areas (fixed path patterns, one for every area a Stage 2 result points to) are scored on every
    signal, so the choice of the Stage 3 issues can be read off one evidence matrix (stage2_stage3_candidates.csv).

Inputs: PROGRESS/stage1/*.csv, PROGRESS/stage2/doa_*.csv.  Bots excluded, aliases merged (stage1/git_identity.py).

Outputs (PROGRESS/stage2/):
    stage2_hotspots_all.csv            every production file: complexity measures, commits, rank in each of the 18
                                       rankings, median / best / worst rank, rankings in the top 5 / top 10
    stage2_hotspots_top25.csv          the 25 files with the best median rank
    stage2_hotspot_variants.csv        the 18 rankings: measure, quantile, threshold, window, complex files, top 5
    stage2_coupling_candidates.csv     production pairs with >= 3 shared commits and confidence >= 50%, with
                                       dependency flag (feeds the sensitivity grid)
    stage2_logical_coupling_gt70.csv   pairs after the confidence step, with dependency evidence and mediators
    stage2_coupling_sensitivity.csv    MIN_SHARED x CONF grid
    stage2_knowledge_loss_all.csv      every production file with the Task 2.3 criteria
    stage2_knowledge_loss_packages.csv packages with truck factor 1 whose developer has left
    stage2_knowledge_loss_developers.csv files whose only author has left, grouped by that author
    stage2_stage3_candidates.csv       evidence matrix for the Stage 3 selection
    stage2_decisions.json              parameters, funnel counts and decisions
    stage2_summary.json                short machine-readable summary
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from itertools import combinations, product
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
    # 2.1  Tornhill 2015; uncertainty analysis: Saisana et al. 2005, OECD/JRC 2008; quantile levels: Alves et al. 2010
    "hotspot_measures": ["cyclomatic_sum", "cognitive_sum", "loc"],
    "hotspot_quantiles": [0.70, 0.80, 0.90],
    "hotspot_windows": ["commits_12m", "commits_24m"],
    "hotspot_top_n": 5,
    # 2.2  Zimmermann et al. 2004 (support, > 30 entities); confidence from the assignment
    "bulk_commit_max_java_files": 30,
    "coupling_min_shared": 5,
    "coupling_min_confidence": 0.70,
    "sensitivity_min_shared": [3, 4, 5, 6, 8, 10],
    "sensitivity_confidence": [0.5, 0.6, 0.7, 0.8, 0.9],
    # 2.3  Alves et al. 2010: complexity 90% threshold 14 (same level as Task 1.1), fan-in 80% threshold 22
    "kl_complex_mccabe_gt": 14,
    "kl_core_fanin_gt": 22,
    # Stage 3 bridge: Long Method = method above the 90% threshold of Alves et al. 2010
    "long_method_loc_gt": 74,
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


# ----------------------------------------------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------------------------------------------
def short(path: str) -> str:
    return Path(path).stem


def package_of(path: str) -> str:
    rel = path.split("/src/main/java/", 1)[-1]
    parent = str(Path(rel).parent).replace("\\", "/")
    return parent.replace("/", ".") if parent != "." else "(default)"


# ----------------------------------------------------------------------------------------------------------------
# Task 2.1
# ----------------------------------------------------------------------------------------------------------------
def task_2_1(code: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    p = PARAMS
    ranks, variants = {}, []
    for measure, q, window in product(p["hotspot_measures"], p["hotspot_quantiles"], p["hotspot_windows"]):
        thr = float(code[measure].quantile(q))
        complex_ = code[measure] > thr
        rank = code.loc[complex_, window].rank(ascending=False, method="min")
        key = f"rank_{measure}_q{int(q * 100)}_{window.split('_')[1]}"
        ranks[key] = rank.reindex(code.index)
        top = code.loc[rank[rank <= p["hotspot_top_n"]].sort_values().index, "file_path"].map(short).tolist()
        variants.append({"ranking": key, "measure": measure, "quantile": q, "threshold": round(thr, 1),
                         "window": window, "complex_files": int(complex_.sum()), "top5": "; ".join(top)})
    R = pd.DataFrame(ranks)
    code = pd.concat([code, R], axis=1)
    rank_cols = list(R.columns)
    worse = R.fillna(np.inf)  # not complex in a ranking = worse than any rank
    code["median_rank"] = worse.median(axis=1)
    code["best_rank"] = R.min(axis=1)
    code["worst_rank"] = worse.max(axis=1)
    code["rankings_complex"] = R.notna().sum(axis=1)
    code["rankings_in_top5"] = (R <= 5).sum(axis=1)
    code["rankings_in_top10"] = (R <= 10).sum(axis=1)
    code = code.sort_values(["median_rank", "rankings_in_top5", "commits_24m"], ascending=[True, False, False])
    code = code.reset_index(drop=True)
    # position by median rank; files with the same median rank share a position
    code["hotspot_rank"] = code["median_rank"].rank(method="min").astype(int)
    cutoff = code["median_rank"].iloc[p["hotspot_top_n"] - 1]
    code["hotspot_top5"] = code["median_rank"] <= cutoff
    top = code[code["hotspot_top5"]]
    decisions = {
        "population_files": int(len(code)),
        "rankings": len(rank_cols),
        "variants": variants,
        "top5_rule": "best median rank over the 18 rankings; files tied at the cut-off are all reported",
        "top5": [
            {"position": int(r.hotspot_rank), "file": r.file_path, "median_rank": float(r.median_rank),
             "best_rank": float(r.best_rank), "worst_rank": float(r.worst_rank),
             "rankings_in_top5": int(r.rankings_in_top5), "rankings_in_top10": int(r.rankings_in_top10),
             "commits_24m": int(r.commits_24m), "commits_12m": int(r.commits_12m)}
            for r in top.itertuples()
        ],
        "tie_at_cutoff": int(len(top)) > p["hotspot_top_n"],
    }
    return code, pd.DataFrame(variants), decisions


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
def task_2_3(code: pd.DataFrame, commit_files: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict]:
    """Two readings of 'maintained almost exclusively by a single developer':
    authorship  - Degree of Authorship over the whole history (Avelino et al. 2016): who knows the file;
    maintenance - who changed the file in the non-bulk human commits of the last 24 months: who maintains it now.
    'Especially if no longer active' ranks the cases; it is not a further filter."""
    p = PARAMS
    doa = pd.read_csv(STAGE2_DIR / "doa_file_authors.csv")
    tf = pd.read_csv(STAGE2_DIR / "doa_truck_factor.csv")
    devs = pd.read_csv(STAGE2_DIR / "doa_developer_files.csv")
    act = pd.read_csv(STAGE1_DIR / "git_author_activity_24m.csv")
    doa_meta = json.loads((STAGE2_DIR / "doa_meta.json").read_text(encoding="utf-8"))
    cutoff = doa_meta["abandoned_if_last_commit_on_or_before"]
    names = dict(zip(act["author_email"], act["author_name"]))
    last_24m = dict(zip(act["author_email"], act["last_commit_24m"].astype(str).str[:10]))

    kl = code[["file_path", "module", "loc", "cyclomatic_sum", "max_method_mccabe", "static_fan_in", "commits_24m"]].merge(
        doa[["file_path", "package", "authors", "n_authors", "n_active_authors", "all_authors_left", "first_author"]],
        on="file_path", how="left")

    # current maintenance: non-bulk human commits of the last 24 months
    cf = commit_files[commit_files["java_files_in_commit"] <= p["bulk_commit_max_java_files"]]
    per = cf.groupby(["file_path", "author_email"])["commit_hash"].nunique().reset_index(name="n")
    per = per.sort_values(["file_path", "n"], ascending=[True, False])
    m = per.groupby("file_path").agg(maintainers_24m=("author_email", "nunique"), changes_24m=("n", "sum"),
                                     top_maintainer=("author_email", "first"), top_maintainer_changes=("n", "first"))
    kl = kl.merge(m, on="file_path", how="left")
    kl["maintainers_24m"] = kl["maintainers_24m"].fillna(0).astype(int)
    kl["changes_24m"] = kl["changes_24m"].fillna(0).astype(int)
    kl["top_maintainer_share"] = (kl["top_maintainer_changes"] / kl["changes_24m"].replace(0, np.nan)).round(3)
    kl["top_maintainer_left"] = kl["top_maintainer"].map(lambda e: last_24m.get(e, "") <= cutoff if isinstance(e, str) else False)
    kl["top_maintainer"] = kl["top_maintainer"].map(lambda e: names.get(e, e) if isinstance(e, str) else "")

    kl["c_complex"] = kl["max_method_mccabe"] > p["kl_complex_mccabe_gt"]
    kl["c_core"] = kl["static_fan_in"] > p["kl_core_fanin_gt"]
    kl["c_bus_factor_1"] = kl["n_authors"] == 1
    kl["c_author_left"] = kl["all_authors_left"].fillna(False).astype(bool)
    kl["c_changed_24m"] = kl["changes_24m"] > 0
    kl["c_one_maintainer"] = kl["maintainers_24m"] == 1
    s1 = kl["c_complex"]
    s2 = s1 & kl["c_core"]
    a3 = s2 & kl["c_bus_factor_1"]
    a4 = a3 & kl["c_author_left"]
    m3 = s2 & kl["c_changed_24m"]
    m4 = m3 & kl["c_one_maintainer"]
    m5 = m4 & kl["top_maintainer_left"]
    kl["kl_stage"] = np.select([a4, a3, s2, s1], ["4 author left", "3 bus factor 1", "2 core", "1 complex"], default="0")

    answer_cols = ["file_path", "max_method_mccabe", "static_fan_in", "authors", "n_authors", "all_authors_left",
                   "changes_24m", "maintainers_24m", "top_maintainer", "top_maintainer_share"]
    answer = kl[s2].sort_values(["n_authors", "maintainers_24m"])[answer_cols]

    # code whose only author has left, by that author (file-based, independent of the package layout)
    gone = kl[kl["c_bus_factor_1"] & kl["c_author_left"]].copy()
    touched = cf[cf["file_path"].isin(set(gone["file_path"]))].merge(gone[["file_path", "authors"]], on="file_path")
    last = dict(zip(devs["developer"], devs["last_commit"]))
    by_dev = gone.groupby("authors").agg(files=("file_path", "count"), loc=("loc", "sum"), complex_files=("c_complex", "sum"),
                                         core_files=("c_core", "sum"), files_changed_24m=("c_changed_24m", "sum"))
    by_dev["commits_24m"] = touched.groupby("authors")["commit_hash"].nunique()
    by_dev["maintainers_24m"] = touched.groupby("authors")["author_email"].nunique()
    by_dev = by_dev.fillna(0).astype(int)
    by_dev["last_commit"] = by_dev.index.map(last)
    by_dev = by_dev.rename_axis("developer").reset_index().sort_values("loc", ascending=False)
    total_loc = int(kl["loc"].sum())

    # packages with truck factor 1 whose developer has left (feeds the Stage 3 evidence matrix)
    cfp = commit_files[commit_files["file_path"].isin(set(code["file_path"]))].copy()
    cfp["package"] = cfp["file_path"].map(package_of)
    pkg_commits = cfp.groupby("package")["commit_hash"].nunique()
    pk = tf[tf["scope"] == "package"].rename(columns={"name": "package"})
    flags = kl.groupby("package").agg(loc=("loc", "sum"), complex_files=("c_complex", "sum"), core_files=("c_core", "sum"))
    pk = pk.merge(flags, on="package", how="left")
    pk["commits_24m"] = pk["package"].map(pkg_commits).fillna(0).astype(int)
    left_pk = pk[(pk["truck_factor"] == 1) & (pk["tf_developers_abandoned"] > 0)].sort_values("commits_24m", ascending=False)
    left_pk = left_pk.assign(last_commit=left_pk["tf_developers"].map(last))

    decisions = {
        "rules": {"complex": f"a method with cyclomatic complexity > {p['kl_complex_mccabe_gt']}",
                  "core": f"static fan-in > {p['kl_core_fanin_gt']}",
                  "one_author": "one author by Degree of Authorship (whole history)",
                  "one_maintainer": "one person made all non-bulk human changes in the last 24 months",
                  "left": f"last commit on or before {cutoff}",
                  "especially_inactive": "ranks the cases; not a filter"},
        "funnel_authorship": [
            {"step": "Production code files", "files": int(len(kl))},
            {"step": f"Complex: a method with cyclomatic complexity > {p['kl_complex_mccabe_gt']}", "files": int(s1.sum())},
            {"step": f"Core: more than {p['kl_core_fanin_gt']} files depend on it", "files": int(s2.sum())},
            {"step": "One author (whole history)", "files": int(a3.sum())},
            {"step": "That author has left", "files": int(a4.sum())},
        ],
        "funnel_maintenance": [
            {"step": "Production code files", "files": int(len(kl))},
            {"step": f"Complex: a method with cyclomatic complexity > {p['kl_complex_mccabe_gt']}", "files": int(s1.sum())},
            {"step": f"Core: more than {p['kl_core_fanin_gt']} files depend on it", "files": int(s2.sum())},
            {"step": "Changed in the last 24 months", "files": int(m3.sum())},
            {"step": "Changed by one person only", "files": int(m4.sum())},
            {"step": "That person has left", "files": int(m5.sum())},
        ],
        "complex_core_files": answer.to_dict(orient="records"),
        "bus_factor_1_overall": {"one_author": int(kl["c_bus_factor_1"].sum()),
                                 "changed_24m": int(kl["c_changed_24m"].sum()),
                                 "one_maintainer_24m": int((kl["c_changed_24m"] & kl["c_one_maintainer"]).sum()),
                                 "one_author_left": int(len(gone)), "one_author_left_loc": int(gone["loc"].sum()),
                                 "one_author_left_loc_pct": round(100 * gone["loc"].sum() / total_loc, 1),
                                 "one_author_left_complex": int(gone["c_complex"].sum()),
                                 "one_author_left_core": int(gone["c_core"].sum()),
                                 "one_author_left_changed_24m": int(gone["c_changed_24m"].sum())},
        "by_developer_top": by_dev.head(12).to_dict(orient="records"),
        "system_truck_factor": doa_meta["system_truck_factor"],
        "system_tf_developers": doa_meta["system_tf_developers"],
        "packages": int(len(pk)),
        "packages_truck_factor_1": int((pk["truck_factor"] == 1).sum()),
        "packages_truck_factor_1_developer_left": int(len(left_pk)),
    }
    return kl, left_pk, by_dev, decisions


# ----------------------------------------------------------------------------------------------------------------
# Bridge to Stage 3: candidate issue areas x Stage 2 signals
# ----------------------------------------------------------------------------------------------------------------
CANDIDATE_AREAS = [
    ("Preferences subsystem", r"/logic/preferences/|/gui/preferences/|/migrations/PreferencesMigrations"),
    ("Application start (JabRefGUI)", r"/gui/JabRefGUI\.java$"),
    ("LibraryTab", r"/gui/LibraryTab\.java$"),
    ("Window frame (JabRefFrame)", r"/gui/frame/JabRefFrame(ViewModel)?\.java$"),
    ("Citation relations tab", r"/citationrelationtab/"),
    ("External file import (ImportHandler)", r"/gui/externalfiles/ImportHandler\.java$"),
    ("Git integration", r"/git/"),
    ("Guided walkthrough", r"/gui/walkthrough/"),
    ("Welcome tab", r"/gui/welcome/"),
    ("OpenOffice integration", r"/openoffice/"),
    ("Auto-completion", r"/gui/autocompleter/"),
    ("Language server (jabls)", r"^jabls/"),
    ("Legacy import parsers", r"/importer/fileformat/(MedlineImporter|RisImporter|ModsImporter|BibtexParser)\.java$|/BracketedPattern\.java$"),
]


def stage3_candidates(code: pd.DataFrame, kl: pd.DataFrame, coupling: pd.DataFrame, left_pk: pd.DataFrame,
                      commit_files: pd.DataFrame) -> pd.DataFrame:
    hidden = coupling[~coupling["has_direct_dep"] & ~coupling["is_module_info"]]
    hist_ss = set(pd.read_csv(STAGE1_DIR / "hist_shotgun_surgery.csv")["file_path"])
    left_packages = set(left_pk["package"])
    rows = []
    for name, pattern in CANDIDATE_AREAS:
        rx = re.compile(pattern)
        sel = code[code["file_path"].map(lambda f: bool(rx.search(f)))]
        files = set(sel["file_path"])
        k = kl[kl["file_path"].isin(files)]
        rows.append({
            "area": name, "pattern": pattern, "files": len(files), "loc": int(sel["loc"].sum()),
            "best_median_rank": float(sel["median_rank"].min()),
            "top5_hotspots": int(sel["hotspot_top5"].sum()),
            "distinct_commits_24m": int(commit_files[commit_files["file_path"].isin(files)]["commit_hash"].nunique()),
            "god_classes": int(sel["smell_GodClass"].sum()),
            "long_methods": int(sel["long_methods"].sum()),
            "hist_shotgun_surgery_files": len(files & hist_ss),
            "hidden_coupling_pairs": int((hidden["file_a"].isin(files) | hidden["file_b"].isin(files)).sum()),
            "files_one_author_left": int((k["c_bus_factor_1"] & k["c_author_left"]).sum()),
            "tf1_packages_developer_left": int(len(set(sel["file_path"].map(package_of)) & left_packages)),
            "duplicated_lines": int(sel["dup_lines_6"].sum()),
        })
    df = pd.DataFrame(rows)
    df["signal_hotspot"] = df["top5_hotspots"] > 0
    df["signal_change_coupling"] = (df["hist_shotgun_surgery_files"] > 0) | (df["hidden_coupling_pairs"] > 0)
    df["signal_design_smell"] = (df["god_classes"] > 0) | (df["long_methods"] > 0)
    df["signal_knowledge_loss"] = df["tf1_packages_developer_left"] > 0
    df["signal_duplication"] = df["duplicated_lines"] > 0
    sig = [c for c in df.columns if c.startswith("signal_")]
    df["signals_hit"] = df[sig].sum(axis=1)
    return df.sort_values(["signals_hit", "best_median_rank"], ascending=[False, True]).reset_index(drop=True)


# ----------------------------------------------------------------------------------------------------------------
def main() -> None:
    STAGE2_DIR.mkdir(parents=True, exist_ok=True)
    master = pd.read_csv(STAGE1_DIR / "stage1_master_java_metrics.csv")
    evo = pd.read_csv(STAGE1_DIR / "git_file_evolution_24m.csv")
    commit_files = pd.read_csv(STAGE1_DIR / "git_commit_files_24m.csv")
    units = pd.read_csv(STAGE1_DIR / "units_main.csv")
    file_loc = pd.read_csv(STAGE1_DIR / "file_loc_main.csv")
    dup = pd.read_csv(STAGE1_DIR / "sig_duplication_files.csv")

    code = master[~master["file_path"].str.endswith(MANIFESTS)].copy()
    per_file = units.groupby("file_path").agg(
        cyclomatic_sum=("mccabe", "sum"), cognitive_sum=("cognitive", "sum"), max_method_mccabe=("mccabe", "max"),
        long_methods=("loc", lambda s: int((s > PARAMS["long_method_loc_gt"]).sum())))
    code = code.merge(per_file, on="file_path", how="left").merge(file_loc[["file_path", "loc"]], on="file_path", how="left")
    code = code.merge(dup[["file_path", "duplicated_lines_without_imports"]].rename(
        columns={"duplicated_lines_without_imports": "dup_lines_6"}), on="file_path", how="left")
    for c in ("cyclomatic_sum", "cognitive_sum", "max_method_mccabe", "long_methods", "loc", "dup_lines_6"):
        code[c] = code[c].fillna(0)
    production = set(code["file_path"])

    print("Building static dependency graph...", flush=True)
    deps = build_dependency_graph(sorted(production))
    rdeps: dict[str, set[str]] = defaultdict(set)
    for a, d in deps.items():
        for b in d:
            rdeps[b].add(a)
    fanin = {f: len(rdeps.get(f, ())) for f in production}
    code["static_fan_in"] = code["file_path"].map(fanin)
    code["static_fan_out"] = code["file_path"].map(lambda f: len(deps.get(f, {})))
    code["package"] = code["file_path"].map(package_of)

    print("Task 2.1...", flush=True)
    code, variants, d21 = task_2_1(code)

    print("Task 2.2...", flush=True)
    coupling, cand, grid, d22 = task_2_2(commit_files, evo, production, deps, rdeps, fanin)

    print("Task 2.3...", flush=True)
    kl, left_pk, by_dev, d23 = task_2_3(code, commit_files)

    cands = stage3_candidates(code, kl, coupling, left_pk, commit_files)

    # ---------------- outputs ----------------
    rank_cols = [c for c in code.columns if c.startswith("rank_")]
    hs_cols = [
        "hotspot_rank", "file_path", "module", "package", "median_rank", "best_rank", "worst_rank", "rankings_complex",
        "rankings_in_top5", "rankings_in_top10", "hotspot_top5", "commits_24m", "commits_12m", "cyclomatic_sum",
        "cognitive_sum", "loc", "scc_sloc", "max_method_mccabe", "long_methods", "ck_primary_wmc", "ck_primary_cbo",
        "ck_primary_dit", "static_fan_in", "static_fan_out", "smell_GodClass", "pmd_total_smells", "dup_lines_6",
        "distinct_authors_24m", *rank_cols,
    ]
    code[hs_cols].to_csv(STAGE2_DIR / "stage2_hotspots_all.csv", index=False)
    code[hs_cols].head(25).to_csv(STAGE2_DIR / "stage2_hotspots_top25.csv", index=False)
    variants.to_csv(STAGE2_DIR / "stage2_hotspot_variants.csv", index=False)

    coupling.round(4).to_csv(STAGE2_DIR / "stage2_logical_coupling_gt70.csv", index=False)
    cand.round(4).to_csv(STAGE2_DIR / "stage2_coupling_candidates.csv", index=False)
    grid.to_csv(STAGE2_DIR / "stage2_coupling_sensitivity.csv", index=False)

    kl.to_csv(STAGE2_DIR / "stage2_knowledge_loss_all.csv", index=False)
    left_pk.to_csv(STAGE2_DIR / "stage2_knowledge_loss_packages.csv", index=False)
    by_dev.to_csv(STAGE2_DIR / "stage2_knowledge_loss_developers.csv", index=False)
    cands.to_csv(STAGE2_DIR / "stage2_stage3_candidates.csv", index=False)

    decisions = {"baseline_commit": BASELINE_COMMIT, "params": PARAMS, "task_2_1": d21, "task_2_2": d22, "task_2_3": d23,
                 "stage3_candidates": cands.drop(columns=["pattern"]).to_dict(orient="records")}
    (STAGE2_DIR / "stage2_decisions.json").write_text(json.dumps(decisions, indent=2, default=str), encoding="utf-8")

    no_dep = coupling[~coupling["has_direct_dep"] & ~coupling["is_module_info"]]
    summary = {
        "top5_hotspots": d21["top5"],
        "logical_coupling_gt70_total": int(len(coupling)),
        "logical_coupling_gt70_no_direct_dep_non_manifest": int(len(no_dep)),
        "knowledge_loss_funnel_authorship": d23["funnel_authorship"],
        "knowledge_loss_funnel_maintenance": d23["funnel_maintenance"],
        "packages_truck_factor_1_developer_left": d23["packages_truck_factor_1_developer_left"],
    }
    (STAGE2_DIR / "stage2_summary.json").write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")

    # ---------------- console report ----------------
    pd.set_option("display.width", 250)
    print("\n=== 2.1 TOP 12 BY MEDIAN RANK OVER 18 RANKINGS ===")
    print(code[["hotspot_rank", "file_path", "median_rank", "best_rank", "worst_rank", "rankings_in_top5", "rankings_in_top10",
                "commits_24m", "commits_12m"]].head(12).assign(file_path=lambda d: d.file_path.map(short)).to_string(index=False))
    print("\n=== 2.2 FUNNEL ===")
    for s in d22["funnel"]:
        print(f"  {s['pairs']:>7}  {s['step']}")
    print(no_dep[["file_a", "file_b", "shared_commits", "indirect_link"]].assign(
        file_a=lambda d: d.file_a.map(short), file_b=lambda d: d.file_b.map(short)).to_string(index=False))
    print("\n=== 2.3 FUNNELS ===")
    for k in ("funnel_authorship", "funnel_maintenance"):
        print(k)
        for st in d23[k]:
            print(f"  {st['files']:>7}  {st['step']}")
    print(pd.DataFrame(d23["complex_core_files"]).assign(file_path=lambda d: d.file_path.map(short)).to_string(index=False))
    print(d23["bus_factor_1_overall"])
    print(by_dev.head(12).to_string(index=False))
    print("\n=== STAGE 3 CANDIDATES ===")
    print(cands.drop(columns=["pattern"]).to_string(index=False))


if __name__ == "__main__":
    main()
