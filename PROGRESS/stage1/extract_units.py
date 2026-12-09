"""Measure every unit (method or constructor) of the production code: lines of code and cyclomatic complexity.

The SIG maintainability model (Heitlager, Kuipers & Visser, QUATIC 2007) rates "complexity per unit" and "unit
size" from the share of the code's lines that lie in units of each risk category. For Java a unit is a method (or
constructor). The model needs, per unit, its lines of code and its McCabe complexity:

- McCabe (cyclomatic) and Cognitive Complexity per unit come from PMD 7 (rules CyclomaticComplexity and
  CognitiveComplexity with report level 1, ruleset pmd-metrics-ruleset.xml), in XML format. PMD 7 reports the
  position of the unit's name only, so the end of the unit is found by matching its braces in the source, with
  comments and literals blanked out; units without a body (abstract and interface methods) are kept with LOC 0;
- lines of code (LOC) are counted from the name line to the closing brace the way Heitlager et al. count
  volume: lines that are neither blank nor comment (annotations above the name are not counted).

The same LOC rule gives the volume of every production file (file_loc), used for the volume rating and as the
denominator of the risk profiles.

Outputs (PROGRESS/stage1/):
    pmd_units_main.xml   raw PMD report
    units_main.csv       file, unit, kind, begin/end line, LOC, McCabe, Cognitive
    units_meta.json      totals and the files PMD could not process (their units are missing)
    file_loc_main.csv    file, LOC (non-blank, non-comment), LOC inside units

    python PROGRESS/stage1/extract_units.py [--reuse-xml]
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = Path(__file__).resolve().parent
BASELINE_COMMIT = "454ee663981cf6c51b5fc3f190fb0ed0fcdf799b"
PMD = REPO_ROOT / ".audit-tools" / "pmd-bin-7.29.0" / "bin" / ("pmd.bat" if sys.platform == "win32" else "pmd")
RULESET = OUT_DIR / "pmd-metrics-ruleset.xml"
XML_OUT = OUT_DIR / "pmd_units_main.xml"
MANIFESTS = ("module-info.java", "package-info.java")
UNIT_RE = re.compile(r"The (method|constructor) '([^']+)' has a (cyclomatic|cognitive) complexity of (\d+)")


def production_files() -> list[str]:
    out = subprocess.run(["git", "ls-tree", "-r", "--name-only", BASELINE_COMMIT], cwd=REPO_ROOT,
                         capture_output=True, text=True, check=True).stdout
    return sorted(p for p in (line.strip() for line in out.splitlines())
                  if p.endswith(".java") and "/src/main/java/" in p and not p.endswith(MANIFESTS))


def code_lines(text: str) -> list[bool]:
    """Per physical line: True if it holds code (not blank, not only comment). Strings are respected."""
    flags, in_block = [], False
    for line in text.split("\n"):
        has_code, i, n = False, 0, len(line)
        while i < n:
            if in_block:
                end = line.find("*/", i)
                if end < 0:
                    i = n
                else:
                    in_block, i = False, end + 2
                continue
            ch = line[i]
            if line.startswith("//", i):
                break
            if line.startswith("/*", i):
                in_block, i = True, i + 2
                continue
            if ch in "\"'":  # skip a string or char literal on this line
                q, i = ch, i + 1
                while i < n and line[i] != q:
                    i += 2 if line[i] == "\\" else 1
                has_code, i = True, i + 1
                continue
            if not ch.isspace():
                has_code = True
            i += 1
        flags.append(has_code)
    return flags


def sanitize(text: str) -> str:
    """Blank out comments, string, text-block and char literals (newlines kept) so that braces can be matched."""
    out, i, n = list(text), 0, len(text)

    def blank(a: int, b: int) -> None:
        for k in range(a, min(b, n)):
            if out[k] != "\n":
                out[k] = " "

    while i < n:
        if text.startswith("//", i):
            j = text.find("\n", i)
            j = n if j < 0 else j
            blank(i, j)
            i = j
        elif text.startswith("/*", i):
            j = text.find("*/", i + 2)
            j = n if j < 0 else j + 2
            blank(i, j)
            i = j
        elif text.startswith('"""', i):
            j = text.find('"""', i + 3)
            while j > 0 and text[j - 1] == "\\":
                j = text.find('"""', j + 1)
            j = n if j < 0 else j + 3
            blank(i, j)
            i = j
        elif text[i] in "\"'":
            q, j = text[i], i + 1
            while j < n and text[j] != q and text[j] != "\n":
                j += 2 if text[j] == "\\" else 1
            blank(i, j + 1)
            i = j + 1
        else:
            i += 1
    return "".join(out)


def unit_end_line(clean: str, line_starts: list[int], begin_line: int, begin_col: int) -> int | None:
    """Last line of the unit whose name starts at (begin_line, begin_col); None if it has no body."""
    pos = line_starts[begin_line - 1] + begin_col - 1
    n = len(clean)
    # skip the name; a compact record constructor goes straight to '{', any other unit has a parameter list
    while pos < n and (clean[pos].isalnum() or clean[pos] in "_$"):
        pos += 1
    while pos < n and clean[pos].isspace():
        pos += 1
    if pos < n and clean[pos] == "(":
        depth = 0
        while pos < n:
            depth += clean[pos] == "("
            depth -= clean[pos] == ")"
            pos += 1
            if depth == 0:
                break
    while pos < n and clean[pos] not in "{;":
        pos += 1
    if pos >= n or clean[pos] == ";":
        return None
    depth = 0
    while pos < n:
        depth += clean[pos] == "{"
        depth -= clean[pos] == "}"
        if depth == 0:
            return clean.count("\n", 0, pos) + 1
        pos += 1
    return None


def run_pmd(files: list[str]) -> None:
    file_list = OUT_DIR / "pmd_units_filelist.txt"
    file_list.write_text("\n".join(str(REPO_ROOT / f) for f in files), encoding="utf-8")
    cmd = [str(PMD), "check", "--file-list", str(file_list), "-R", str(RULESET), "-f", "xml",
           "-r", str(XML_OUT), "--no-progress", "--no-cache"]
    res = subprocess.run(cmd, cwd=REPO_ROOT, capture_output=True, text=True)
    file_list.unlink()
    if res.returncode not in (0, 4, 5) or not XML_OUT.exists():  # 4 = violations, 5 = recoverable errors
        sys.exit(f"PMD failed ({res.returncode}): {res.stderr[-2000:]}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reuse-xml", action="store_true")
    args = ap.parse_args()
    files = production_files()
    if not (args.reuse_xml and XML_OUT.exists()):
        run_pmd(files)

    units: dict[tuple[str, int], dict] = {}
    ns = ""
    root = ET.parse(XML_OUT).getroot()
    if root.tag.startswith("{"):
        ns = root.tag.split("}")[0] + "}"
    for fnode in root.iter(f"{ns}file"):
        path = Path(fnode.get("name")).resolve().relative_to(REPO_ROOT).as_posix()
        for v in fnode.iter(f"{ns}violation"):
            m = UNIT_RE.search(v.text or "")
            if not m:
                continue
            key = (path, int(v.get("beginline")))
            u = units.setdefault(key, {"file_path": path, "unit": m.group(2), "kind": m.group(1),
                                       "begin_line": int(v.get("beginline")), "begin_col": int(v.get("begincolumn")),
                                       "end_line": None, "mccabe": None, "cognitive": None})
            u["mccabe" if m.group(3) == "cyclomatic" else "cognitive"] = int(m.group(4))

    by_file = defaultdict(list)
    for u in units.values():
        by_file[u["file_path"]].append(u)
    file_rows = []
    for f in files:
        text = (REPO_ROOT / f).read_text(encoding="utf-8", errors="replace")
        flags = code_lines(text)
        clean = sanitize(text)
        line_starts = [0] + [i + 1 for i, ch in enumerate(text) if ch == "\n"]
        in_unit = [False] * len(flags)
        for u in by_file.get(f, []):
            u["end_line"] = unit_end_line(clean, line_starts, u["begin_line"], u["begin_col"])
            if u["end_line"] is None:  # abstract or interface method: no body, not a unit of code
                u["loc"] = 0
                continue
            lo, hi = u["begin_line"] - 1, min(u["end_line"], len(flags))
            u["loc"] = sum(flags[lo:hi])
            for i in range(lo, hi):
                in_unit[i] = True
        file_rows.append({"file_path": f, "loc": sum(flags),
                          "loc_in_units": sum(a and b for a, b in zip(flags, in_unit))})

    unit_rows = sorted(units.values(), key=lambda u: (u["file_path"], u["begin_line"]))
    with open(OUT_DIR / "units_main.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["file_path", "unit", "kind", "begin_line", "end_line", "loc",
                                           "mccabe", "cognitive"], extrasaction="ignore")
        w.writeheader()
        w.writerows(unit_rows)
    with open(OUT_DIR / "file_loc_main.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["file_path", "loc", "loc_in_units"])
        w.writeheader()
        w.writerows(file_rows)
    total = sum(r["loc"] for r in file_rows)
    errors = sorted(Path(e.get("filename")).resolve().relative_to(REPO_ROOT).as_posix()
                    for e in root.iter(f"{ns}error"))
    meta = {"production_files": len(files), "loc": total, "units": len(unit_rows),
            "loc_in_units": sum(r["loc_in_units"] for r in file_rows),
            "units_without_body": sum(1 for u in unit_rows if u["end_line"] is None),
            "pmd_processing_errors": errors,
            "loc_in_files_with_pmd_errors": sum(r["loc"] for r in file_rows if r["file_path"] in errors)}
    (OUT_DIR / "units_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
