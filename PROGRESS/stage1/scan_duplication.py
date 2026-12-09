"""Code duplication as defined by the SIG maintainability model.

Heitlager, Kuipers & Visser (QUATIC 2007) measure duplication as "the percentage of all code that occurs more than
once in equal code blocks of at least 6 lines", comparing lines exactly after removing leading spaces. Code lines
are the lines counted as volume: neither blank nor comment (same rule as extract_units.py).

Method:
- every production file becomes its sequence of code lines, each stripped of leading and trailing whitespace;
- every window of 6 consecutive code lines is hashed; a window that occurs at least twice anywhere in the
  production code (in the same or another file) is a duplicate, and all its lines in all its occurrences count
  as duplicated (blocks longer than 6 lines are covered by their overlapping windows);
- duplication = duplicated code lines / all code lines.

The paper does not say whether import statements count. The main figure follows the paper literally; a second
figure leaves out package and import lines, which are repeated across files by convention, to show how much of
the result they carry.

Outputs (PROGRESS/stage1/):
    sig_duplication_files.csv   per file: code lines, duplicated lines (both variants)
    sig_duplication_blocks.csv  duplicated 6-line windows with all their locations (literal variant)
    sig_duplication.json        totals, percentages and the SIG rating

    python PROGRESS/stage1/scan_duplication.py
"""

from __future__ import annotations

import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path

from extract_units import REPO_ROOT, code_lines, production_files

OUT_DIR = Path(__file__).resolve().parent
BLOCK = 6
# Heitlager et al. 2007: ++ 0-3%, + 3-5%, o 5-10%, - 10-20%, -- 20-100%
RATING = [(3, "++"), (5, "+"), (10, "o"), (20, "-"), (100, "--")]


def rating(pct: float) -> str:
    return next(r for limit, r in RATING if pct <= limit)


def scan(files: dict[str, list[str]]) -> tuple[dict[str, set[int]], dict[str, list[tuple[str, int]]]]:
    windows: dict[str, list[tuple[str, int]]] = defaultdict(list)
    for f, lines in files.items():
        for i in range(len(lines) - BLOCK + 1):
            h = hashlib.blake2b("\n".join(lines[i:i + BLOCK]).encode(), digest_size=12).hexdigest()
            windows[h].append((f, i))
    dup: dict[str, set[int]] = defaultdict(set)
    blocks = {}
    for h, occ in windows.items():
        if len(occ) > 1:
            blocks[h] = occ
            for f, i in occ:
                dup[f].update(range(i, i + BLOCK))
    return dup, blocks


def main() -> None:
    literal, no_imports = {}, {}
    for f in production_files():
        text = (REPO_ROOT / f).read_text(encoding="utf-8", errors="replace")
        raw = text.split("\n")
        lines = [ln.strip() for ln, is_code in zip(raw, code_lines(text)) if is_code]
        literal[f] = lines
        no_imports[f] = [ln for ln in lines if not ln.startswith(("import ", "package "))]

    dup_a, blocks = scan(literal)
    dup_b, _ = scan(no_imports)
    rows, tot = [], {"loc": 0, "dup": 0, "loc_ni": 0, "dup_ni": 0}
    for f in literal:
        r = {"file_path": f, "code_lines": len(literal[f]), "duplicated_lines": len(dup_a.get(f, ())),
             "code_lines_without_imports": len(no_imports[f]),
             "duplicated_lines_without_imports": len(dup_b.get(f, ()))}
        rows.append(r)
        tot["loc"] += r["code_lines"]
        tot["dup"] += r["duplicated_lines"]
        tot["loc_ni"] += r["code_lines_without_imports"]
        tot["dup_ni"] += r["duplicated_lines_without_imports"]

    with open(OUT_DIR / "sig_duplication_files.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(sorted(rows, key=lambda r: -r["duplicated_lines"]))
    with open(OUT_DIR / "sig_duplication_blocks.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["block_id", "occurrences", "file_path", "code_line_index", "first_line"])
        for h, occ in sorted(blocks.items(), key=lambda kv: -len(kv[1])):
            for f, i in occ:
                w.writerow([h, len(occ), f, i, literal[f][i]])
    pct = 100 * tot["dup"] / tot["loc"]
    pct_ni = 100 * tot["dup_ni"] / tot["loc_ni"]
    summary = {
        "source": "Heitlager, Kuipers & Visser 2007: exact blocks of >= 6 code lines, leading spaces ignored",
        "code_lines": tot["loc"], "duplicated_lines": tot["dup"], "duplication_pct": round(pct, 2),
        "rating": rating(pct),
        "without_package_import_lines": {"code_lines": tot["loc_ni"], "duplicated_lines": tot["dup_ni"],
                                         "duplication_pct": round(pct_ni, 2), "rating": rating(pct_ni)},
        "duplicated_windows": len(blocks),
    }
    (OUT_DIR / "sig_duplication.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
