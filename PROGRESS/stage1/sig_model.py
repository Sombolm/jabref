"""Maintainability rating with the SIG model (Heitlager, Kuipers & Visser, QUATIC 2007).

Five source-code properties are rated on the scale ++ / + / o / - / -- and mapped onto the four ISO 9126
sub-characteristics of maintainability (Heitlager et al., Fig. 3); each sub-characteristic is the average of its
properties with equal weights, and the overall rating the average of the sub-characteristics ("weights are all
equal by default"). Ratings are averaged as numbers (++ = 5 ... -- = 1) and rounded half up.

Properties and thresholds:
- Volume: lines of code (non-blank, non-comment) of the production code; Java: ++ 0-66 K, + 66-246 K,
  o 246-665 K, - 655 K-1,310 K, -- > 1,310 K (Heitlager et al. 2007, as printed).
- Complexity per unit: share of all LOC that lies in units (methods, constructors) of moderate / high / very
  high risk by McCabe complexity, with the SEI risk bands 1-10 / 11-20 / 21-50 / > 50 and the rating table of
  Heitlager et al. 2007 (max. relative LOC; ++ 25/0/0, + 30/5/0, o 40/10/0, - 50/15/5, otherwise --).
  Variant: the benchmark-derived bands 6 / 8 / 14 of Alves, Ypma & Visser (ICSM 2010) with the same table.
- Duplication: % of code lines in exact blocks of >= 6 lines (scan_duplication.py); ++ 0-3, + 3-5, o 5-10,
  - 10-20, -- 20-100 (Heitlager et al. 2007).
- Unit size: Heitlager et al. rate it "similar" to complexity per unit with other thresholds, which the paper
  does not give; the unit-size bands 30 / 44 / 74 LOC of Alves et al. 2010 are used with the same table.
- Unit testing: line coverage of the unit tests (JaCoCo, PROGRESS/stage3/coverage_classes.csv); ++ 95-100,
  + 80-95, o 60-80, - 20-60, -- 0-20 (Heitlager et al. 2007). Only jablib, jabgui and jabls were measured.

Every code line is attributed to the innermost unit that contains it, so lines of a method nested in another
(e.g. in an anonymous class) are counted once.

Output: PROGRESS/stage1/sig_model.json, sig_model_profiles.csv

    python PROGRESS/stage1/sig_model.py
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import pandas as pd

from extract_units import REPO_ROOT, code_lines

STAGE1 = Path(__file__).resolve().parent
STAGE3 = STAGE1.parent / "stage3"
SCORE = {"++": 5, "+": 4, "o": 3, "-": 2, "--": 1}
LABEL = {v: k for k, v in SCORE.items()}
PROFILE_TABLE = [("++", 25, 0, 0), ("+", 30, 5, 0), ("o", 40, 10, 0), ("-", 50, 15, 5)]
BANDS = {
    "complexity_sei": ("mccabe", (10, 20, 50), "SEI bands as used by Heitlager et al. 2007"),
    "complexity_alves": ("mccabe", (6, 8, 14), "Alves et al. 2010 benchmark bands (variant)"),
    "unit_size_alves": ("loc", (30, 44, 74), "Alves et al. 2010 benchmark bands"),
}
MAPPING = {  # Heitlager et al. 2007, Fig. 3
    "analysability": ["volume", "duplication", "unit_size", "unit_testing"],
    "changeability": ["complexity_per_unit", "duplication"],
    "stability": ["unit_testing"],
    "testability": ["complexity_per_unit", "unit_size", "unit_testing"],
}


def band_rating(value: float, upper_limits: list[tuple[float, str]]) -> str:
    return next(r for limit, r in upper_limits if value <= limit)


def profile_rating(moderate: float, high: float, very_high: float) -> str:
    for rating, m, h, v in PROFILE_TABLE:
        if moderate <= m and high <= h and very_high <= v:
            return rating
    return "--"


def mean(ratings: list[str]) -> float:
    return sum(SCORE[r] for r in ratings) / len(ratings)


def average(ratings: list[str]) -> str:
    return LABEL[math.floor(mean(ratings) + 0.5)]


def main() -> None:
    units = pd.read_csv(STAGE1 / "units_main.csv")
    files = pd.read_csv(STAGE1 / "file_loc_main.csv")
    total_loc = int(files["loc"].sum())

    # code lines per unit, each line given to the innermost unit containing it
    owned = {}
    for path, group in units[units["end_line"].notna()].groupby("file_path"):
        flags = code_lines((REPO_ROOT / path).read_text(encoding="utf-8", errors="replace"))
        owner = [None] * len(flags)
        for idx, u in group.sort_values("begin_line").iterrows():  # later start = more inner
            for i in range(int(u.begin_line) - 1, min(int(u.end_line), len(flags))):
                owner[i] = idx
        for i, idx in enumerate(owner):
            if idx is not None and flags[i]:
                owned[idx] = owned.get(idx, 0) + 1
    units["owned_loc"] = units.index.map(lambda i: owned.get(i, 0))

    profiles, rows = {}, []
    for name, (metric, (lo, mid, hi), source) in BANDS.items():
        v = units[metric]
        shares = {
            "moderate": units.loc[(v > lo) & (v <= mid), "owned_loc"].sum() / total_loc * 100,
            "high": units.loc[(v > mid) & (v <= hi), "owned_loc"].sum() / total_loc * 100,
            "very_high": units.loc[v > hi, "owned_loc"].sum() / total_loc * 100,
        }
        shares["low"] = 100 - sum(shares.values())
        rating = profile_rating(shares["moderate"], shares["high"], shares["very_high"])
        profiles[name] = {"metric": metric, "bands": [lo, mid, hi], "source": source,
                          **{k: round(x, 2) for k, x in shares.items()}, "rating": rating}
        rows.append({"profile": name, **profiles[name]})

    dup = json.loads((STAGE1 / "sig_duplication.json").read_text())
    cov = pd.read_csv(STAGE3 / "coverage_classes.csv")
    covered, missed = int(cov["LINE_COVERED"].sum()), int(cov["LINE_MISSED"].sum())
    coverage = covered / (covered + missed) * 100

    props = {
        "volume": {"value": total_loc, "unit": "LOC",
                   "rating": band_rating(total_loc / 1000, [(66, "++"), (246, "+"), (665, "o"), (1310, "-"),
                                                            (math.inf, "--")])},
        "complexity_per_unit": {"profile": "complexity_sei", "rating": profiles["complexity_sei"]["rating"]},
        "duplication": {"value": dup["duplication_pct"], "unit": "%", "rating": dup["rating"]},
        "unit_size": {"profile": "unit_size_alves", "rating": profiles["unit_size_alves"]["rating"]},
        "unit_testing": {"value": round(coverage, 1), "unit": "% line coverage (jablib, jabgui, jabls)",
                         "rating": band_rating(coverage, [(20, "--"), (60, "-"), (80, "o"), (95, "+"),
                                                          (100, "++")])},
    }
    subs = {s: average([props[p]["rating"] for p in ps]) for s, ps in MAPPING.items()}
    overall = average(list(subs.values()))
    alt_props = {**props, "complexity_per_unit": {"rating": profiles["complexity_alves"]["rating"]}}
    alt_subs = {s: average([alt_props[p]["rating"] for p in ps]) for s, ps in MAPPING.items()}

    result = {
        "source": "Heitlager, Kuipers & Visser 2007 (SIG model); unit-size and variant complexity bands: "
                  "Alves, Ypma & Visser 2010",
        "properties": props, "profiles": profiles, "sub_characteristics": subs,
        "sub_characteristic_means": {s: round(mean([props[p]["rating"] for p in ps]), 2)
                                     for s, ps in MAPPING.items()},
        "overall": overall, "overall_score_1_to_5": SCORE[overall],
        "overall_mean": round(mean(list(subs.values())), 2),
        "overall_mean_of_unrounded_subs": round(sum(mean([props[p]["rating"] for p in ps])
                                                    for ps in MAPPING.values()) / len(MAPPING), 2),
        "rounding": "half up; the paper does not fix a rounding rule",
        "variant_alves_complexity_bands": {"complexity_per_unit": profiles["complexity_alves"]["rating"],
                                           "sub_characteristics": alt_subs,
                                           "overall": average(list(alt_subs.values()))},
        "unit_loc_counted": int(units["owned_loc"].sum()), "total_loc": total_loc,
    }
    (STAGE1 / "sig_model.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    pd.DataFrame(rows).to_csv(STAGE1 / "sig_model_profiles.csv", index=False)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
