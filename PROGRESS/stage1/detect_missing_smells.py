"""Detect the two Task 1.2 smells that PMD and CK do not report directly: Shotgun Surgery and Feature Envy.

Both detectors are metric-based detection strategies in the spirit of Lanza & Marinescu,
"Object-Oriented Metrics in Practice" (2006), built only from data the audit toolchain already produces.

Shotgun Surgery (one change forces many small edits spread over other classes)
    Evolutionary evidence (PyDriller): for every production Java file F, look at the 24-month commits that touch F
    (bulk commits touching > 30 Java files are ignored, as in the temporal coupling analysis) and measure
      - ss_distinct_partners        distinct other production files changed together with F
      - ss_avg_partners_per_commit  other production files touched per commit of F
      - ss_avg_modules_per_commit   Gradle modules (jablib, jabgui, ...) touched per commit of F
      - ss_cross_module_share       share of F's commits that touch >= 2 modules
    Structural evidence (CK): ck_fanin_max, the number of classes depending on F (stand-in for Marinescu's
    ChC "changing classes"; CK has no method-level call graph for CM "changing methods").
    Rule: commits_24m >= 10
          AND ss_distinct_partners >= P90 of files with >= 10 commits
          AND (ss_cross_module_share >= 0.5 OR ck_fanin_max >= P90 of all production files)

Feature Envy (a method is more interested in another object's data than in its own class)
    PMD LawOfDemeter is re-run with the XML report (pmd_lod_main.xml), which names the enclosing method of every
    violation. PMD reports two kinds of violation:
      "Access to field f on foreign value v"  -> the method reads/writes a field of another object directly
      "Call to m on foreign value v"          -> the method calls through a chain of returned objects
    Following Marinescu, ATFD counts *distinct* foreign attributes, so only field accesses feed the detector;
    call chains are a different smell (Message Chains) and are only reported as fe_chain_calls. Per method:
      - fe_atfd_proxy  distinct foreign fields accessed, as (root object, field) pairs   (ATFD)
      - fe_fdp_proxy   distinct foreign root objects those fields belong to              (FDP)
    Accesses whose root is a type name (upper-case identifier, e.g. IconTheme.JabRefIcons.X or enum constants)
    are static/constant look-ups, not envy of another object's state, and are excluded.
    Rule: fe_atfd_proxy > FEW (>= 4, FEW = 3) AND fe_fdp_proxy <= FEW (<= 3): many foreign fields read from a few
    objects. LAA (locality of attribute accesses) is not available from PMD, so this is a heuristic, not a full
    detector. A first version that counted raw violations (>= 5) was checked by hand and dropped: it rewarded long
    stream()/builder chains and JavaFX API calls (see SUMMARY.md, Feature Envy validation).

Outputs (PROGRESS/stage1/):
    shotgun_surgery_metrics.csv     all production files with their ss_* metrics and the ss_flag
    shotgun_surgery_candidates.csv  flagged files only
    feature_envy_methods.csv        every method with >= 1 instance-level foreign access, with fe_flag
    feature_envy_candidates.csv     flagged methods only
    missing_smells_summary.json     thresholds and counts
    stage1_master_java_metrics.csv  gains ss_* and fe_* columns (re-run this script after build_stage1_metrics.py)
"""

from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path

import pandas as pd

STAGE1_DIR = Path(__file__).resolve().parent
MASTER_CSV = STAGE1_DIR / "stage1_master_java_metrics.csv"
COMMIT_FILES_CSV = STAGE1_DIR / "git_commit_files_24m.csv"
LOD_XML = STAGE1_DIR / "pmd_lod_main.xml"

MAX_JAVA_FILES_PER_COMMIT = 30  # same bulk-commit filter as git_temporal_coupling_24m.csv
SS_MIN_COMMITS = 10
SS_PERCENTILE = 0.90
SS_MIN_CROSS_MODULE_SHARE = 0.5
FE_MIN_ATFD = 4
FE_MAX_FDP = 3

MANIFESTS = ("module-info.java", "package-info.java")
VIOLATION_RE = re.compile(
    r"(?P<kind>Access to field|Call to) `(?P<member>[^`]*)` on foreign value `(?P<value>.*)` \(degree (?P<degree>\d+)\)"
)
ROOT_IDENT_RE = re.compile(r"[A-Za-z_$][\w$]*")


def module_of(path: str) -> str:
    return path.split("/", 1)[0]


def shotgun_surgery(master: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    production = {p for p in master["file_path"] if not p.endswith(MANIFESTS)}

    rows = pd.read_csv(COMMIT_FILES_CSV)
    rows = rows[rows["java_files_in_commit"] <= MAX_JAVA_FILES_PER_COMMIT]
    rows = rows[rows["file_path"].isin(production)]

    partners: dict[str, set[str]] = defaultdict(set)
    n_commits: Counter[str] = Counter()
    sum_partners: Counter[str] = Counter()
    sum_modules: Counter[str] = Counter()
    cross_module: Counter[str] = Counter()

    for _, group in rows.groupby("commit_hash"):
        files = set(group["file_path"])
        modules = {module_of(f) for f in files}
        for f in files:
            partners[f] |= files - {f}
            n_commits[f] += 1
            sum_partners[f] += len(files) - 1
            sum_modules[f] += len(modules)
            cross_module[f] += len(modules) >= 2

    df = master[master["file_path"].isin(production)][
        ["file_path", "module", "primary_class", "scc_sloc", "commits_24m", "distinct_authors_24m", "ck_fanin_max", "ck_cbo_max"]
    ].copy()
    df["ss_commits_nonbulk"] = df["file_path"].map(n_commits).fillna(0).astype(int)
    df["ss_distinct_partners"] = df["file_path"].map(lambda f: len(partners.get(f, ()))).astype(int)
    denom = df["ss_commits_nonbulk"].where(df["ss_commits_nonbulk"] > 0)
    df["ss_avg_partners_per_commit"] = (df["file_path"].map(sum_partners).fillna(0) / denom).fillna(0).round(2)
    df["ss_avg_modules_per_commit"] = (df["file_path"].map(sum_modules).fillna(0) / denom).fillna(0).round(2)
    df["ss_cross_module_share"] = (df["file_path"].map(cross_module).fillna(0) / denom).fillna(0).round(3)
    df["ss_partner_modules"] = df["file_path"].map(
        lambda f: len({module_of(p) for p in partners.get(f, ())})
    ).astype(int)

    eligible = df["commits_24m"] >= SS_MIN_COMMITS
    partners_threshold = float(df.loc[eligible, "ss_distinct_partners"].quantile(SS_PERCENTILE))
    fanin_threshold = float(df["ck_fanin_max"].quantile(SS_PERCENTILE))

    df["ss_flag"] = (
        eligible
        & (df["ss_distinct_partners"] >= partners_threshold)
        & ((df["ss_cross_module_share"] >= SS_MIN_CROSS_MODULE_SHARE) | (df["ck_fanin_max"] >= fanin_threshold))
    )
    df["ss_evidence"] = ""
    df.loc[df["ss_flag"] & (df["ss_cross_module_share"] >= SS_MIN_CROSS_MODULE_SHARE), "ss_evidence"] += "cross-module;"
    df.loc[df["ss_flag"] & (df["ck_fanin_max"] >= fanin_threshold), "ss_evidence"] += "high-fan-in;"
    df["ss_evidence"] = df["ss_evidence"].str.rstrip(";")

    df = df.sort_values(["ss_flag", "ss_distinct_partners"], ascending=False)
    stats = {
        "eligible_files_min_commits": int(eligible.sum()),
        "partners_p90_threshold": partners_threshold,
        "fanin_p90_threshold": fanin_threshold,
        "cross_module_share_threshold": SS_MIN_CROSS_MODULE_SHARE,
        "candidates": int(df["ss_flag"].sum()),
        "candidates_cross_module": int((df["ss_flag"] & df["ss_evidence"].str.contains("cross-module")).sum()),
        "candidates_high_fan_in": int((df["ss_flag"] & df["ss_evidence"].str.contains("high-fan-in")).sum()),
        "commit_file_rows_used": int(len(rows)),
    }
    return df, stats


def feature_envy() -> tuple[pd.DataFrame, dict]:
    root = ET.parse(LOD_XML).getroot()
    ns = root.tag.split("}")[0] + "}" if root.tag.startswith("{") else ""

    per_method: dict[tuple[str, str, str], dict] = {}
    total = outside_method = static_roots = chain_calls = 0
    for file_el in root.iter(f"{ns}file"):
        path = file_el.attrib["name"].replace("\\", "/")
        for v in file_el.iter(f"{ns}violation"):
            total += 1
            method = v.attrib.get("method")
            if not method:
                outside_method += 1  # field initializers / static blocks
                continue
            match = VIOLATION_RE.search(v.text or "")
            if not match:
                continue
            value = match.group("value")
            ident = ROOT_IDENT_RE.match(value)
            root_id = ident.group(0) if ident else value
            if root_id[:1].isupper():
                static_roots += 1
                continue
            key = (path, v.attrib.get("class", ""), method)
            entry = per_method.setdefault(
                key, {"fields": set(), "accesses": 0, "chains": 0, "first_line": int(v.attrib["beginline"]), "max_degree": 0}
            )
            entry["first_line"] = min(entry["first_line"], int(v.attrib["beginline"]))
            entry["max_degree"] = max(entry["max_degree"], int(match.group("degree")))
            if match.group("kind") == "Call to":
                entry["chains"] += 1
                chain_calls += 1
                continue
            # value may itself be a chain (a.b.c); the envied object is its root, the field its first hop
            first_hop = value[len(root_id):].lstrip(".").split(".", 1)[0].split("(", 1)[0] or match.group("member")
            entry["fields"].add((root_id, first_hop))
            entry["accesses"] += 1

    records = []
    for (path, cls, method), e in per_method.items():
        providers = Counter(root for root, _ in e["fields"])
        atfd = len(e["fields"])
        provider, provider_fields = providers.most_common(1)[0] if providers else ("", 0)
        records.append(
            {
                "file_path": path,
                "module": module_of(path),
                "class": cls,
                "method": method,
                "first_violation_line": e["first_line"],
                "fe_atfd_proxy": atfd,
                "fe_fdp_proxy": len(providers),
                "fe_field_accesses": e["accesses"],
                "fe_chain_calls": e["chains"],
                "fe_top_provider": provider,
                "fe_top_provider_share": round(provider_fields / atfd, 3) if atfd else 0.0,
                "fe_max_degree": e["max_degree"],
                "fe_foreign_fields": "; ".join(f"{r}.{f}" for r, f in sorted(e["fields"])),
            }
        )
    df = pd.DataFrame(records)
    df["fe_flag"] = (df["fe_atfd_proxy"] >= FE_MIN_ATFD) & (df["fe_fdp_proxy"] <= FE_MAX_FDP)
    df = df.sort_values(["fe_flag", "fe_atfd_proxy", "fe_top_provider_share"], ascending=False)

    stats = {
        "lod_violations_total": total,
        "lod_violations_outside_methods": outside_method,
        "lod_violations_static_type_roots_excluded": static_roots,
        "lod_call_chain_violations_not_counted": chain_calls,
        "methods_with_instance_foreign_access": int(len(df)),
        "atfd_threshold": FE_MIN_ATFD,
        "fdp_threshold": FE_MAX_FDP,
        "candidates": int(df["fe_flag"].sum()),
        "candidate_files": int(df.loc[df["fe_flag"], "file_path"].nunique()),
    }
    return df, stats


def main() -> None:
    master = pd.read_csv(MASTER_CSV)
    master = master[[c for c in master.columns if not c.startswith(("ss_", "fe_"))]]

    ss, ss_stats = shotgun_surgery(master)
    ss.to_csv(STAGE1_DIR / "shotgun_surgery_metrics.csv", index=False)
    ss[ss["ss_flag"]].to_csv(STAGE1_DIR / "shotgun_surgery_candidates.csv", index=False)

    fe, fe_stats = feature_envy()
    fe.to_csv(STAGE1_DIR / "feature_envy_methods.csv", index=False)
    fe[fe["fe_flag"]].to_csv(STAGE1_DIR / "feature_envy_candidates.csv", index=False)

    ss_cols = [c for c in ss.columns if c.startswith("ss_")]
    fe_file = (
        fe.groupby("file_path")
        .agg(fe_flagged_methods=("fe_flag", "sum"), fe_max_atfd_proxy=("fe_atfd_proxy", "max"))
        .reset_index()
    )
    master = master.merge(ss[["file_path", *ss_cols]], on="file_path", how="left")
    master = master.merge(fe_file, on="file_path", how="left")
    master["ss_flag"] = master["ss_flag"].astype("boolean").fillna(False).astype(bool)
    for c in ("fe_flagged_methods", "fe_max_atfd_proxy"):
        master[c] = master[c].fillna(0).astype(int)
    master.to_csv(MASTER_CSV, index=False)

    summary = {"shotgun_surgery": ss_stats, "feature_envy": fe_stats}
    with (STAGE1_DIR / "missing_smells_summary.json").open("w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    print(json.dumps(summary, indent=2))

    show = ["file_path", "commits_24m", "ss_distinct_partners", "ss_avg_partners_per_commit", "ss_cross_module_share", "ss_partner_modules", "ck_fanin_max", "ss_evidence"]
    print(ss[ss["ss_flag"]][show].to_string(index=False))
    print(fe[fe["fe_flag"]][["class", "method", "fe_atfd_proxy", "fe_fdp_proxy", "fe_top_provider", "fe_foreign_fields"]].to_string(index=False, max_colwidth=90))


if __name__ == "__main__":
    main()
