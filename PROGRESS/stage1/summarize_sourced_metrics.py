"""Stage 1 results under the sourced thresholds (Tasks 1.1 and 1.2).

Task 1.1  Static metrics with the benchmark thresholds of Alves, Ypma & Visser (ICSM 2010), the values below which
          70 / 80 / 90% of the code of 100 systems lies:
            cyclomatic complexity per method  6 / 8 / 14
            method size (LOC)                 30 / 44 / 74
            file fan-in                       10 / 22 / 56
          For each threshold: how many methods (files) lie above it and what share of the code they hold.
          CBO and DIT have no such published thresholds and are reported as distributions (CK, primary class).
Task 1.2  Smells:
            God Class      PMD rule GodClass (detection strategy of Lanza & Marinescu 2006, implemented by PMD)
            Long Method    method above 74 LOC (very-high-risk threshold of Alves et al. 2010)
            Duplication    identical blocks of >= 6 code lines (Heitlager et al. 2007), scan_duplication.py
            Shotgun Surgery, Feature Envy   HIST (Palomba et al. 2013), detect_hist_smells.py
          plus the counts of every PMD design rule run in Stage 1 (pmd_smells_main.csv), with tool defaults.

Inputs: units_main.csv, file_loc_main.csv, stage1_master_java_metrics.csv, sig_duplication.json, hist_smells.json,
        stage2/stage2_hotspots_all.csv (fan-in from the import graph of analyze_stage2.py)
Output: stage1_sourced_summary.json, stage1_long_methods.csv

    python PROGRESS/stage1/summarize_sourced_metrics.py   (after analyze_stage2.py for the fan-in)
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

STAGE1 = Path(__file__).resolve().parent
STAGE2 = STAGE1.parent / "stage2"
MANIFESTS = ("module-info.java", "package-info.java")
ALVES = {"mccabe": (6, 8, 14), "loc": (30, 44, 74), "fan_in": (10, 22, 56)}


def main() -> None:
    units = pd.read_csv(STAGE1 / "units_main.csv")
    total_loc = int(pd.read_csv(STAGE1 / "file_loc_main.csv")["loc"].sum())
    master = pd.read_csv(STAGE1 / "stage1_master_java_metrics.csv")
    master = master[~master["file_path"].str.endswith(MANIFESTS)]
    hot = pd.read_csv(STAGE2 / "stage2_hotspots_all.csv")
    with_body = units[units["end_line"].notna()]

    def above(metric: str) -> list[dict]:
        rows = []
        for t in ALVES[metric]:
            sel = with_body[with_body[metric] > t]
            rows.append({"threshold": t, "methods": int(len(sel)),
                         "share_of_methods_pct": round(100 * len(sel) / len(with_body), 1),
                         "share_of_code_pct": round(100 * sel["loc"].sum() / total_loc, 1)})
        return rows

    fan = hot["static_fan_in"]
    long_methods = with_body[with_body["loc"] > ALVES["loc"][2]].sort_values("loc", ascending=False)
    long_methods[["file_path", "unit", "begin_line", "loc", "mccabe", "cognitive"]].to_csv(
        STAGE1 / "stage1_long_methods.csv", index=False)
    pmd = master[[c for c in master.columns if c.startswith("smell_")]].sum().astype(int)
    dist = lambda s: {k: round(float(v), 1) for k, v in s.describe(percentiles=[.5, .9]).items() if k != "count"}

    summary = {
        "sources": {"thresholds": "Alves et al. 2010", "god_class": "PMD GodClass (Lanza & Marinescu 2006)",
                    "duplication": "Heitlager et al. 2007", "history_smells": "Palomba et al. 2013 (HIST)"},
        "methods_with_body": int(len(with_body)), "production_loc": total_loc,
        "task_1_1": {
            "cyclomatic_per_method_above": above("mccabe"),
            "method_size_above": above("loc"),
            "file_fan_in_above": [{"threshold": t, "files": int((fan > t).sum()),
                                   "share_of_files_pct": round(100 * (fan > t).mean(), 1)} for t in ALVES["fan_in"]],
            "cbo_primary_class": dist(master["ck_primary_cbo"].dropna()),
            "dit_primary_class": dist(master["ck_primary_dit"].dropna()),
            "dit_ge_4_files": int((master["ck_primary_dit"] >= 4).sum()),
        },
        "task_1_2": {
            "god_classes": int(pmd.get("smell_GodClass", 0)),
            "long_methods_gt_74_loc": int(len(long_methods)),
            "long_methods_files": int(long_methods["file_path"].nunique()),
            "longest_methods": long_methods.head(5)[["file_path", "unit", "loc", "mccabe"]].to_dict(orient="records"),
            "duplication": json.loads((STAGE1 / "sig_duplication.json").read_text()),
            "hist": json.loads((STAGE1 / "hist_smells.json").read_text()),
            "pmd_rule_counts": pmd.sort_values(ascending=False).to_dict(),
        },
    }
    (STAGE1 / "stage1_sourced_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps({k: summary[k] for k in ("task_1_1",)}, indent=1))
    t = summary["task_1_2"]
    print({k: t[k] for k in ("god_classes", "long_methods_gt_74_loc", "long_methods_files")})


if __name__ == "__main__":
    main()
