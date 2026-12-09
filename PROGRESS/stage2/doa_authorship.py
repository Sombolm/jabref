"""File authorship by Degree of Authorship (DOA), truck factors, and developer abandonment.

Method (Avelino, Passos, Hora & Valente, ICPC 2016):
    DOA(d, f) = 3.293 + 1.098 * FA + 0.164 * DL - 0.321 * ln(1 + AC)
    FA = 1 if developer d created file f, else 0; DL = number of changes d made to f; AC = number of changes to f
    by other developers. DOA is normalised per file by its maximum; d is an author of f if the normalised DOA
    is > 0.75 and the absolute DOA is >= 3.293.
    Truck factor of a set of files: repeatedly remove the developer who is author of most files, until more than
    50% of the files have no author left; the truck factor is the number of developers removed.

Abandonment (Avelino, Constantinou, Valente & Serebrenik, ESEM 2019): a developer has left the project if their
last commit is at least one year before the most recent commit of the repository (here the analysed commit,
2026-11-18). Last commits are taken over the whole repository (all files), bots excluded, aliases merged.

Input: PROGRESS/stage1/git_file_history_full.csv (whole history of every production file, renames followed).

Outputs (PROGRESS/stage2/):
    doa_file_authors.csv      per file: authors, number of authors, active authors, first author, changes
    doa_developer_files.csv   per developer: files authored, last commit, abandoned
    doa_truck_factor.csv      truck factor of the system, of every module and of every package
    doa_meta.json             settings and headline numbers

    python PROGRESS/stage2/doa_authorship.py
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

STAGE2 = Path(__file__).resolve().parent
STAGE1 = STAGE2.parent / "stage1"
REPO_ROOT = STAGE2.parents[1]
sys.path.insert(0, str(STAGE1))
from git_identity import build_resolver  # noqa: E402

BASELINE_COMMIT = "454ee663981cf6c51b5fc3f190fb0ed0fcdf799b"
LATEST_COMMIT_DT = datetime(2026, 11, 18, 15, 19, 13, tzinfo=timezone.utc)
ABANDON_AFTER = timedelta(days=365)
DOA_MIN, DOA_NORM_MIN = 3.293, 0.75


def doa(fa: int, dl: int, ac: int) -> float:
    return 3.293 + 1.098 * fa + 0.164 * dl - 0.321 * math.log(1 + ac)


def truck_factor(file_authors: dict[str, set[str]]) -> tuple[int, list[str]]:
    """Avelino et al. 2016: greedy removal of the top author until > 50% of the files are orphans."""
    authors = {f: set(a) for f, a in file_authors.items()}
    n, removed = len(authors), []
    if n == 0:
        return 0, removed
    while sum(1 for a in authors.values() if not a) <= n / 2:
        count = Counter(d for a in authors.values() for d in a)
        if not count:
            break
        top = max(count, key=lambda d: (count[d], d))
        removed.append(top)
        for a in authors.values():
            a.discard(top)
    return len(removed), removed


def last_commits(resolver) -> dict[str, datetime]:
    out = subprocess.run(["git", "log", "--no-merges", "--format=%aI%x09%an%x09%ae", BASELINE_COMMIT],
                         cwd=REPO_ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace",
                         check=True).stdout
    last: dict[str, datetime] = {}
    for line in out.splitlines():
        date, name, email = line.split("\t")
        if resolver.is_bot(name, email):
            continue
        key = resolver.key(name, email)
        dt = datetime.fromisoformat(date).astimezone(timezone.utc)
        if key not in last or dt > last[key]:
            last[key] = dt
    return last


def package_of(path: str) -> str:
    p = path.split("/src/main/java/", 1)[-1]
    return p.rsplit("/", 1)[0].replace("/", ".") if "/" in p else "(default)"


def main() -> None:
    hist = pd.read_csv(STAGE1 / "git_file_history_full.csv")
    resolver = build_resolver(REPO_ROOT, BASELINE_COMMIT)
    names = {k: resolver.name(k, k) for k in hist["author_key"].unique()}
    last = last_commits(resolver)
    cutoff = LATEST_COMMIT_DT - ABANDON_AFTER

    file_rows, file_authors = [], {}
    for path, g in hist.groupby("file_path"):
        g = g.sort_values("commit_date")
        creators = g.loc[g["status"].isin(["A", "C"]), "author_key"]
        first = creators.iloc[0] if len(creators) else g["author_key"].iloc[0]  # oldest change if no 'A' row
        changes = g["author_key"].value_counts()
        total = int(changes.sum())
        scores = {d: doa(int(d == first), int(dl), total - int(dl)) for d, dl in changes.items()}
        if first not in scores:
            scores[first] = doa(1, 0, total)
        top = max(scores.values())
        authors = sorted(d for d, s in scores.items() if s / top > DOA_NORM_MIN and s >= DOA_MIN)
        file_authors[path] = set(authors)
        active = [d for d in authors if last.get(d, datetime.min.replace(tzinfo=timezone.utc)) > cutoff]
        file_rows.append({
            "file_path": path, "module": path.split("/", 1)[0], "package": package_of(path),
            "changes": total, "developers": len(changes), "first_author": names.get(first, first),
            "authors": "; ".join(names.get(d, d) for d in authors), "n_authors": len(authors),
            "n_active_authors": len(active), "all_authors_left": bool(authors) and not active,
            "top_doa_author": names.get(max(scores, key=scores.get), ""),
        })
    files = pd.DataFrame(file_rows)

    dev_files = Counter(d for a in file_authors.values() for d in a)
    dev_rows = [{"developer": names.get(d, d), "author_key": d, "files_authored": n,
                 "last_commit": last[d].date().isoformat() if d in last else "",
                 "abandoned": d not in last or last[d] <= cutoff} for d, n in dev_files.most_common()]
    devs = pd.DataFrame(dev_rows)

    tf_rows = []
    tf, removed = truck_factor(file_authors)
    tf_rows.append({"scope": "system", "name": "production code", "files": len(file_authors), "truck_factor": tf,
                    "tf_developers": "; ".join(names.get(d, d) for d in removed),
                    "tf_developers_abandoned": sum(1 for d in removed if d not in last or last[d] <= cutoff)})
    for scope, key in (("module", "module"), ("package", "package")):
        for name, g in files.groupby(key):
            sub = {f: file_authors[f] for f in g["file_path"]}
            tf, removed = truck_factor(sub)
            tf_rows.append({"scope": scope, "name": name, "files": len(sub), "truck_factor": tf,
                            "tf_developers": "; ".join(names.get(d, d) for d in removed),
                            "tf_developers_abandoned": sum(1 for d in removed
                                                           if d not in last or last[d] <= cutoff)})
    tfs = pd.DataFrame(tf_rows)

    files.to_csv(STAGE2 / "doa_file_authors.csv", index=False)
    devs.to_csv(STAGE2 / "doa_developer_files.csv", index=False)
    tfs.to_csv(STAGE2 / "doa_truck_factor.csv", index=False)
    pk = tfs[tfs.scope == "package"]
    meta = {
        "sources": {"doa_and_truck_factor": "Avelino et al. 2016", "abandonment": "Avelino et al. 2019"},
        "doa_thresholds": {"normalised_gt": DOA_NORM_MIN, "absolute_ge": DOA_MIN},
        "abandoned_if_last_commit_on_or_before": cutoff.date().isoformat(),
        "files": len(files), "files_without_author": int((files.n_authors == 0).sum()),
        "files_with_one_author": int((files.n_authors == 1).sum()),
        "files_all_authors_left": int(files.all_authors_left.sum()),
        "system_truck_factor": int(tfs.iloc[0].truck_factor), "system_tf_developers": tfs.iloc[0].tf_developers,
        "packages": len(pk), "packages_tf_1": int((pk.truck_factor == 1).sum()),
        "packages_tf_1_developer_abandoned": int(((pk.truck_factor == 1) & (pk.tf_developers_abandoned > 0)).sum()),
        "authors": len(devs), "authors_abandoned": int(devs.abandoned.sum()),
    }
    (STAGE2 / "doa_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(json.dumps(meta, indent=2))
    print(tfs[tfs.scope == "module"].to_string(index=False))


if __name__ == "__main__":
    main()
