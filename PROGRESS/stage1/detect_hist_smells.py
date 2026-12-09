"""Shotgun Surgery and Feature Envy detected from change history with HIST.

HIST (Palomba, Bavota, Di Penta, Oliveto, De Lucia & Poshyvanyk, ASE 2013; IEEE TSE 2015) mines association rules
between methods that change in the same change set (commit):
    Support(L => R)    = |L u R| / T      (T = number of change sets)
    Confidence(L => R) = |L u R| / |L|
with the calibrated thresholds support >= 0.008 and confidence >= 0.70 (Table III of the paper).

- Shotgun Surgery: "a class is identified as affected by a Shotgun Surgery smell if it contains at least one
  method that changes with methods present in more than delta different classes", delta = 3.
- Feature Envy: methods "involved in commits with methods of another class of the system beta% more than in
  commits with methods of their class", beta = 80%.

Operationalisation (stated in the report):
- change sets: the commits of git_method_commits_24m.csv (24 months, humans only), without the bulk commits
  that touch more than 30 Java files (tests included, as in git_commit_files_24m.csv), the same 57 commits the
  file-level coupling analysis leaves out; T counts every remaining commit;
- a class is a production Java file (top-level class with its nested classes); a method is identified by its file
  and its signature as reported by lizard;
- rules have one method on each side (m => m'); a rule with more methods on the right side never has a higher
  confidence than its one-method parts, so no Shotgun Surgery candidate is lost;
- Feature Envy: for method m in class C, n_X = commits in which m changed together with at least one method of
  class X; m envies X if n_X >= (1 + beta) * n_C and n_X reaches the minimum support count (so that a single
  shared commit cannot flag a method);
- like HIST, only classes and methods that still exist at the analysed commit are reported (method name found
  in the file by extract_units.py).

Outputs (PROGRESS/stage1/): hist_shotgun_surgery.csv, hist_feature_envy.csv, hist_rules.csv, hist_smells.json

    python PROGRESS/stage1/detect_hist_smells.py
"""

from __future__ import annotations

import json
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

import pandas as pd

STAGE1 = Path(__file__).resolve().parent
MIN_SUPPORT, MIN_CONFIDENCE, DELTA, BETA = 0.008, 0.70, 3, 0.80


def main() -> None:
    changes = pd.read_csv(STAGE1 / "git_method_changes_24m.csv")
    commits = pd.read_csv(STAGE1 / "git_method_commits_24m.csv")
    java = pd.read_csv(STAGE1 / "git_commit_files_24m.csv").groupby("commit_hash")["java_files_in_commit"].first()
    bulk = set(java[java > 30].index)
    n_bulk = int(commits["commit_hash"].isin(bulk).sum())
    commits = commits[~commits["commit_hash"].isin(bulk)]
    changes = changes[changes["commit_hash"].isin(set(commits["commit_hash"]))]
    units = pd.read_csv(STAGE1 / "units_main.csv")
    T = len(commits)
    min_count = MIN_SUPPORT * T

    changes["mid"] = changes["file_path"] + "::" + changes["method"]
    current = set(zip(units["file_path"], units["unit"].str.split("(").str[0]))
    cls = dict(zip(changes["mid"], changes["file_path"]))
    name = dict(zip(changes["mid"], changes["method_name"]))
    sets = changes.groupby("commit_hash")["mid"].apply(lambda s: sorted(set(s)))

    single, pair = Counter(), Counter()
    with_class = defaultdict(Counter)  # method -> class -> commits in which it changed with a method of that class
    for ms in sets:
        single.update(ms)
        for a, b in combinations(ms, 2):
            pair[(a, b)] += 1
        classes_by_method = defaultdict(set)
        for m in ms:
            classes_by_method[cls[m]].add(m)
        for m in ms:
            for c, members in classes_by_method.items():
                if c != cls[m] or len(members) > 1:  # own class counts only with another method of it
                    with_class[m][c] += 1

    rules = []
    for (a, b), n in pair.items():
        if n < min_count:
            continue
        for left, right in ((a, b), (b, a)):
            conf = n / single[left]
            if conf >= MIN_CONFIDENCE:
                rules.append({"left": left, "right": right, "count": n, "support": round(n / T, 4),
                              "confidence": round(conf, 3), "cross_class": cls[left] != cls[right]})
    rules_df = pd.DataFrame(rules, columns=["left", "right", "count", "support", "confidence", "cross_class"])

    def exists(m: str) -> bool:
        return (cls[m], name[m]) in current

    ss_rows = []
    cross = rules_df[rules_df.cross_class] if len(rules_df) else rules_df
    for left, g in cross.groupby("left"):
        partner_classes = {cls[r] for r in g["right"]}
        if len(partner_classes) > DELTA and exists(left):
            ss_rows.append({"file_path": cls[left], "method": left.split("::", 1)[1],
                            "partner_classes": len(partner_classes),
                            "partners": "; ".join(sorted(partner_classes))})
    ss = pd.DataFrame(ss_rows, columns=["file_path", "method", "partner_classes", "partners"])

    fe_rows = []
    for m, counts in with_class.items():
        own = counts.get(cls[m], 0)
        for c, n in counts.items():
            if c != cls[m] and n >= min_count and n >= (1 + BETA) * own and exists(m):
                fe_rows.append({"file_path": cls[m], "method": m.split("::", 1)[1], "envied_class": c,
                                "commits_with_envied": n, "commits_with_own": own, "method_commits": single[m]})
    fe = pd.DataFrame(fe_rows, columns=["file_path", "method", "envied_class", "commits_with_envied",
                                        "commits_with_own", "method_commits"])

    rules_df.to_csv(STAGE1 / "hist_rules.csv", index=False)
    ss.sort_values("partner_classes", ascending=False).to_csv(STAGE1 / "hist_shotgun_surgery.csv", index=False)
    fe.sort_values("commits_with_envied", ascending=False).to_csv(STAGE1 / "hist_feature_envy.csv", index=False)
    summary = {
        "source": "Palomba et al. 2013 (HIST), thresholds of Table III",
        "change_sets_T": T, "bulk_commits_removed_over_30_java_files": n_bulk, "methods_changed": len(single),
        "min_support": MIN_SUPPORT, "min_support_count": round(min_count, 2), "min_confidence": MIN_CONFIDENCE,
        "delta": DELTA, "beta": BETA,
        "rules": len(rules_df), "cross_class_rules": int(rules_df["cross_class"].sum()) if len(rules_df) else 0,
        "shotgun_surgery_classes": int(ss["file_path"].nunique()), "shotgun_surgery_methods": len(ss),
        "feature_envy_methods": int(fe[["file_path", "method"]].drop_duplicates().shape[0]),
    }
    (STAGE1 / "hist_smells.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
