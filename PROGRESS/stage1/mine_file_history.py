"""Mine the full change history of every production file, the input of Degree of Authorship (DOA).

Avelino et al. (ICPC 2016) decide who is an author of a file with the DOA model:
    DOA = 3.293 + 1.098 * FA + 0.164 * DL - 0.321 * ln(1 + AC)
FA (first authorship) needs the developer who created the file, DL (deliveries) the developer's changes to it and
AC (acceptances) the changes by all other developers. All three need the whole history of the file, not only the
24-month window, so this script reads the complete history up to the analysed commit.

Rules:
- non-merge commits, newest to oldest, with Git's rename detection (-M); renames are followed back to the path at
  the analysed commit, so a file's history includes its earlier names;
- bot commits are excluded and author aliases merged (git_identity.py), as in every other history analysis;
- bulk commits are kept: in JabRef every pull request is merged as one commit, so a commit that touches many
  files is often a whole feature (e.g. the walkthrough infrastructure, #13182) and leaving such commits out
  would erase real authorship; every row records how many Java files (tests included) its commit touched, so
  that the effect of bulk commits can be checked;
- production code only: Java files under */src/main/java that exist at the analysed commit, without
  module-info.java and package-info.java.

Output (PROGRESS/stage1/):
    git_file_history_full.csv   one row per (commit, production file): commit, date, author key, Git status (A/M/R),
                                Java files in the commit
    git_file_history_meta.json  counts

    python PROGRESS/stage1/mine_file_history.py
"""

from __future__ import annotations

import csv
import json
import subprocess
from pathlib import Path

from git_identity import build_resolver

REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = Path(__file__).resolve().parent
BASELINE_COMMIT = "454ee663981cf6c51b5fc3f190fb0ed0fcdf799b"
MANIFESTS = ("module-info.java", "package-info.java")
SEP = "\x1e"


def production_files() -> set[str]:
    out = subprocess.run(["git", "ls-tree", "-r", "--name-only", BASELINE_COMMIT], cwd=REPO_ROOT,
                         capture_output=True, text=True, check=True).stdout
    return {p for p in (line.strip() for line in out.splitlines())
            if p.endswith(".java") and "/src/main/java/" in p and not p.endswith(MANIFESTS)}


def main() -> None:
    prod = production_files()
    resolver = build_resolver(REPO_ROOT, BASELINE_COMMIT)
    log = subprocess.run(
        ["git", "log", "--no-merges", "-M", "--name-status", f"--format={SEP}%H%x09%aI%x09%an%x09%ae",
         BASELINE_COMMIT, "--", "*.java"],
        cwd=REPO_ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", check=True).stdout

    rename_map: dict[str, str] = {}
    rows, n_commits, n_bot = [], 0, 0
    for block in log.split(SEP)[1:]:
        lines = [ln for ln in block.split("\n") if ln.strip()]
        sha, date, name, email = lines[0].split("\t")
        n_commits += 1
        bot = resolver.is_bot(name, email)
        n_bot += bot
        author = resolver.key(name, email)
        seen = set()
        java_files = len(lines) - 1
        for ln in lines[1:]:
            parts = ln.split("\t")
            status = parts[0][0]
            if status in "RC" and len(parts) == 3:
                old_p, new_p = parts[1], parts[2]
                if status == "R":
                    rename_map[old_p] = rename_map.get(new_p, new_p)
                path = rename_map.get(new_p, new_p)
            else:
                raw = parts[-1]
                path = rename_map.get(raw, raw)
            if bot or path not in prod or path in seen:
                continue
            seen.add(path)
            rows.append({"commit_hash": sha, "commit_date": date, "author_key": author,
                         "status": status, "file_path": path, "java_files_in_commit": java_files})

    with open(OUT_DIR / "git_file_history_full.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    covered = {r["file_path"] for r in rows}
    created = {r["file_path"] for r in rows if r["status"] in "AC"}
    meta = {"baseline_commit": BASELINE_COMMIT, "commits_read": n_commits, "bot_commits": n_bot,
            "rows": len(rows), "production_files": len(prod), "files_with_history": len(covered),
            "files_with_creation_commit": len(created),
            "source_rules": "Avelino et al. 2016 (DOA needs first authorship, deliveries, acceptances)"}
    (OUT_DIR / "git_file_history_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
