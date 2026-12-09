"""Mine the method-level change history of the 24-month window, the input of HIST.

HIST (Palomba et al., ASE 2013 / IEEE TSE 2015) detects Shotgun Surgery and Feature Envy from association rules
between *methods* that change in the same commit. The file-level history of mine_git_history.py is not enough, so
this script records, for every human commit, which methods of which production files it changed.

Rules (same as mine_git_history.py, so that both histories describe the same commits):
- window: the 24 months before the analysed commit, non-merge commits only;
- bot commits are excluded and author aliases merged (git_identity.py);
- file renames are followed to the path at the analysed commit;
- production code only: Java files under */src/main/java that exist at the analysed commit, without
  module-info.java and package-info.java;
- commits that touch more than 30 production Java files are skipped as bulk changes. Zimmermann et al. (ICSE 2004)
  ignore "all changes that affect more than 30 entities" for the same reason.

Changed methods come from PyDriller's ModifiedFile.changed_methods (methods whose lines were added or deleted,
located with lizard in the old and the new version of the file).

Outputs (PROGRESS/stage1/):
    git_method_changes_24m.csv   one row per (commit, file, changed method)
    git_method_commits_24m.csv   one row per kept commit (the HIST transactions), with the number of production
                                 files and methods it changed; commits that change no method still count as
                                 transactions
    git_method_history_meta.json counts and settings

    python PROGRESS/stage1/mine_method_history.py
"""

from __future__ import annotations

import csv
import json
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

from pydriller import Repository

from git_identity import build_resolver

REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = Path(__file__).resolve().parent
BASELINE_COMMIT = "454ee663981cf6c51b5fc3f190fb0ed0fcdf799b"
BASELINE_DT = datetime(2026, 11, 18, 15, 19, 13, tzinfo=timezone.utc)
MAX_FILES_PER_COMMIT = 30
MANIFESTS = ("module-info.java", "package-info.java")


def production_files() -> set[str]:
    out = subprocess.run(["git", "ls-tree", "-r", "--name-only", BASELINE_COMMIT], cwd=REPO_ROOT,
                         capture_output=True, text=True, check=True).stdout
    return {p for p in (line.strip() for line in out.splitlines())
            if p.endswith(".java") and "/src/main/java/" in p and not p.endswith(MANIFESTS)}


def norm(path: str | None) -> str | None:
    return path.replace("\\", "/") if path else None


def main() -> None:
    prod = production_files()
    resolver = build_resolver(REPO_ROOT, BASELINE_COMMIT)
    since = BASELINE_DT - timedelta(days=730)
    rename_map: dict[str, str] = {}
    method_rows, commit_rows = [], []
    n_total = n_bot = n_bulk = n_no_prod = 0

    repo = Repository(str(REPO_ROOT), since=since, to_commit=BASELINE_COMMIT, only_no_merge=True,
                      order="reverse", only_modifications_with_file_types=[".java"])
    for commit in repo.traverse_commits():
        n_total += 1
        if n_total % 200 == 0:
            print(f"  {n_total} commits ...", flush=True)
        mods = commit.modified_files
        touched = []
        for mod in mods:
            new_p, old_p = norm(mod.new_path), norm(mod.old_path)
            if new_p and old_p and new_p != old_p:  # newest -> oldest: map old names to the analysed name
                rename_map[old_p] = rename_map.get(new_p, new_p)
            raw = new_p or old_p
            path = rename_map.get(raw, raw) if raw else None
            if path in prod:
                touched.append((path, mod))
        if resolver.is_bot(commit.author.name, commit.author.email):
            n_bot += 1
            continue
        if not touched:
            n_no_prod += 1
            continue
        files = {p for p, _ in touched}
        if len(files) > MAX_FILES_PER_COMMIT:
            n_bulk += 1
            continue
        author = resolver.key(commit.author.name, commit.author.email)
        date = commit.committer_date.astimezone(timezone.utc).isoformat()
        n_methods = 0
        for path, mod in touched:
            try:
                changed = mod.changed_methods
            except Exception as exc:  # lizard can fail on unusual syntax; record and continue
                print(f"  changed_methods failed for {commit.hash[:10]} {path}: {exc}", flush=True)
                changed = []
            for m in changed:
                method_rows.append({"commit_hash": commit.hash, "commit_date": date, "author_key": author,
                                    "file_path": path, "method": m.long_name, "method_name": m.name})
                n_methods += 1
        commit_rows.append({"commit_hash": commit.hash, "commit_date": date, "author_key": author,
                            "production_files": len(files), "changed_methods": n_methods})

    with open(OUT_DIR / "git_method_changes_24m.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(method_rows[0]))
        w.writeheader()
        w.writerows(method_rows)
    with open(OUT_DIR / "git_method_commits_24m.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(commit_rows[0]))
        w.writeheader()
        w.writerows(commit_rows)
    meta = {
        "baseline_commit": BASELINE_COMMIT, "since": since.isoformat(),
        "commits_with_java_changes": n_total, "bot_commits": n_bot,
        "commits_without_production_java": n_no_prod, "bulk_commits_over_30_files": n_bulk,
        "transactions": len(commit_rows), "method_changes": len(method_rows),
        "source_rules": "Palomba et al. 2013 (HIST, method-level co-change); Zimmermann et al. 2004 (> 30 entities)",
    }
    (OUT_DIR / "git_method_history_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
