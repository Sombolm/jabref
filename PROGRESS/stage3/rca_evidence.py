"""Stage 3.1: evidence for the root-cause analysis of the three selected issues.

Each number quoted in PROGRESS/SUMMARY.md, section 3.1, comes from this script. It reads the cleaned Git history
of Stage 1 (human, non-bulk commits) and the baseline source tree; commit messages and diffs come from `git`.

Issue #1  Preferences subsystem      why the hub classes change, what changes with them, how they grew
Issue #2  Git integration coupling   what the shared commits of the hidden-coupling cluster were about
Issue #3  Orphaned features          who wrote the code, who touched it after the author left, tests, docs
Pattern check                        indicators of issue #1 measured on the GUI hotspots #2, #4, #5
Resolved series check (#1)           the per-group reset/import fixes ended with a generic mechanism; effect on Stage 2 ranks
Static symptoms                      Stage 1 metrics and PMD/CPD smells, per file (#1, #2) or per feature (#3)
ISP check (#1)                       how many settings groups each consumer of the preferences interfaces reads

Outputs (PROGRESS/stage3/):
    rca_issue1_hub_commits.csv       every non-bulk commit touching a preferences hub, with its reason category
    rca_issue1_size_history.csv      size of the preferences hub(s) 2019-2026 (renames followed)
    rca_issue2_git_shared_commits.csv commits touching >= 2 files of the Git cluster, phase and concern
    rca_issue3_feature_history.csv   authorship and maintenance per orphaned feature
    rca_pattern_check.csv            issue #1 indicators for the five GUI / preferences hotspots, with verdict
    rca_static_symptoms.csv          static metrics, most complex method and smells per issue file / feature
    rca_issue1_isp_consumers.csv     every consumer of CliPreferences / GuiPreferences and the groups it reads
    rca_evidence.json                all headline numbers

Run from the repository root:  .venv/Scripts/python PROGRESS/stage3/rca_evidence.py
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[2]
STAGE1 = REPO / "PROGRESS" / "stage1"
STAGE2 = REPO / "PROGRESS" / "stage2"
OUT = REPO / "PROGRESS" / "stage3"
BASE = "454ee663981cf6c51b5fc3f190fb0ed0fcdf799b"
BULK = 30

sys.path.insert(0, str(STAGE1))
from git_identity import build_resolver  # noqa: E402

CLI = "jablib/src/main/java/org/jabref/logic/preferences/JabRefCliPreferences.java"
GUI = "jabgui/src/main/java/org/jabref/gui/preferences/JabRefGuiPreferences.java"


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True, encoding="utf-8", errors="replace").stdout


def subject(h: str) -> str:
    return git("log", "-1", "--format=%s", h).strip()


def meta(h: str) -> tuple[str, str, str]:
    d, e, n = git("log", "-1", "--format=%ad|%ae|%an", "--date=short", h).strip().split("|", 2)
    return d, e, n


def package(path: str) -> str:
    return "/".join(path.split("/org/jabref/")[-1].split("/")[:-1])


def lines_at(path: str, date: str) -> tuple[int, str]:
    """Line count of the file as of `date`, following renames; returns (lines, path at that time)."""
    out = git("log", BASE, "--follow", "-M", "--format=C %h %ad", "--date=short", "--name-only", "--", path)
    cur = None
    for line in out.splitlines():
        if line.startswith("C "):
            _, h, d = line.split()
            cur = (h, d)
        elif line.strip() and cur and cur[1] <= date:
            return len(git("show", f"{cur[0]}:{line.strip()}").splitlines()), line.strip()
    return 0, ""


# ----------------------------------------------------------------------------------------------------------------
# Issue #1
# ----------------------------------------------------------------------------------------------------------------
REASON_RULES = [
    ("A reset/import/export, fixed per preference group", r"reset|clear and import|and import|import for|import/export (prefer|functionality)"),
    ("B restructuring of the hub", r"observable pref|preferencebinding|preferencesbinding|bindings|miscellaneous refactoring|refactor"),
    ("C storage / migration", r"migrat"),
]


def reason(msg: str) -> str:
    low = msg.lower()
    for name, rx in REASON_RULES:
        if re.search(rx, low):
            return name
    return "D feature work that needs a setting"


def cochange_category(f: str, target: str) -> str:
    if f in (CLI, GUI):
        return "other preferences hub"
    if "/src/test/" in f:
        return "tests"
    if "PreferencesMigrations" in f:
        return "migrations"
    if "/gui/preferences/" in f:
        return "preferences UI tab"
    if f.endswith("Preferences.java"):
        return "feature *Preferences model"
    if f.endswith(".java"):
        return "feature code"
    return "other (l10n, docs, build)"


def issue1(cf: pd.DataFrame, resolver) -> dict:
    rows, cochange = [], {}
    for target in (CLI, GUI):
        hashes = list(dict.fromkeys(cf[cf.file_path == target].commit_hash))
        files = cf[cf.commit_hash.isin(hashes)]
        per_commit = files.groupby("commit_hash").file_path.agg(list)
        cats = Counter(c for fl in per_commit for c in {cochange_category(f, target) for f in fl if f != target})
        prod = files[files.file_path.str.contains("/src/main/java/") & (files.file_path != target)]
        cochange[Path(target).stem] = {
            "non_bulk_commits": len(hashes),
            "commits_also_touching": {k: v for k, v in cats.most_common()},
            "co_changed_production_files": int(prod.file_path.nunique()),
            "co_changed_packages": int(prod.file_path.map(package).nunique()),
            "median_files_per_commit": float(files.groupby("commit_hash").size().median()),
        }
        # the same without the finished per-group reset/import series (resolved at the baseline, see resolved_series_check)
        active = [h for h in hashes if not reason(subject(h)).startswith("A")]
        af = cf[cf.commit_hash.isin(active)]
        aprod = af[af.file_path.str.contains("/src/main/java/") & (af.file_path != target)]
        aother = aprod[aprod.file_path.map(package) != package(target)]
        cochange[Path(target).stem]["without_resolved_series"] = {
            "non_bulk_commits": len(active),
            "co_changed_production_files": int(aprod.file_path.nunique()),
            "co_changed_packages": int(aprod.file_path.map(package).nunique()),
            "median_files_per_commit": float(af.groupby("commit_hash").size().median()),
            "pct_commits_touching_other_packages": round(aother.commit_hash.nunique() / len(active) * 100),
        }
        for h in hashes:
            msg = subject(h)
            d, e, n = meta(h)
            diff = git("show", "--format=", "-U0", h, "--", target)
            rows.append(
                {
                    "hub": Path(target).stem,
                    "commit": h[:10],
                    "date": d,
                    "author": resolver.name(resolver.key(n, e), n),
                    "reason": reason(msg),
                    "subject": msg,
                    "lines_added": len(re.findall(r"^\+(?!\+)", diff, re.M)),
                    "lines_removed": len(re.findall(r"^-(?!-)", diff, re.M)),
                    "keys_added": len(re.findall(r"^\+\s*(?:public |private |protected )?static final String [A-Z0-9_]+ =", diff, re.M)),
                }
            )
    commits = pd.DataFrame(rows)
    commits.to_csv(OUT / "rca_issue1_hub_commits.csv", index=False)

    cli = commits[commits.hub == "JabRefCliPreferences"]
    by_reason = cli.groupby("reason").agg(commits=("commit", "size"), authors=("author", "nunique"),
                                          lines_changed=("lines_added", "sum"))
    by_reason["lines_changed"] += cli.groupby("reason").lines_removed.sum()
    camp = commits[commits.reason.str.startswith("A")].drop_duplicates("commit")

    # size history (renames followed: JabRefPreferences -> JabRefCliPreferences, split in 2024)
    hist = []
    for date in ["2019-01-01", "2020-01-01", "2021-01-01", "2022-01-01", "2023-01-01", "2024-01-01", "2024-11-18",
                 "2025-06-01", "2025-11-18", "2026-06-01", "2026-11-18"]:
        n_cli, p_cli = lines_at(CLI, date)
        n_gui, p_gui = lines_at(GUI, date)
        hist.append({"date": date, "cli_or_monolith_lines": n_cli, "cli_path": p_cli, "gui_lines": n_gui, "gui_path": p_gui,
                     "total_lines": n_cli + n_gui})
    pd.DataFrame(hist).to_csv(OUT / "rca_issue1_size_history.csv", index=False)
    all_time_commits = len([l for l in git("log", BASE, "--follow", "-M", "--format=%h", "--", CLI).splitlines() if l])

    # structure of the hub at the baseline
    src_cli = (REPO / CLI).read_text(encoding="utf-8")
    src_gui = (REPO / GUI).read_text(encoding="utf-8")
    cli_if = (REPO / "jablib/src/main/java/org/jabref/logic/preferences/CliPreferences.java").read_text(encoding="utf-8")
    gui_if = (REPO / "jabgui/src/main/java/org/jabref/gui/preferences/GuiPreferences.java").read_text(encoding="utf-8")
    getter_rx = re.compile(r"^\s+[A-Z][\w<>?, ]* get\w+\(\);", re.M)
    users = {}
    for name in ("CliPreferences", "GuiPreferences"):
        n = 0
        for p in REPO.glob("*/src/main/java/**/*.java"):
            if p.name != f"{name}.java" and re.search(rf"\b{name}\b", p.read_text(encoding="utf-8", errors="replace")):
                n += 1
        users[name] = n
    return {
        "cochange": cochange,
        "cli_commits_by_reason": by_reason.reset_index().to_dict(orient="records"),
        "reset_import_campaign": {
            "commits": int(len(camp)),
            "first": camp.date.min(),
            "last": camp.date.max(),
            "authors": camp.author.value_counts().to_dict(),
        },
        "feature_work_authors_cli": int(cli[cli.reason.str.startswith("D")].author.nunique()),
        "keys_added_24m_cli": int(cli.keys_added.sum()),
        "all_time_commits_following_renames": all_time_commits,
        "structure_at_baseline": {
            "cli_lines": len(src_cli.splitlines()),
            "gui_lines": len(src_gui.splitlines()),
            "cli_public_key_constants": len(re.findall(r"public static final String [A-Z0-9_]+ =", src_cli)),
            "gui_public_key_constants": len(re.findall(r"public static final String [A-Z0-9_]+ =", src_gui)),
            "cli_group_getters": len(re.findall(r"public \w+ get\w+Preferences\(\) \{", src_cli)),
            "gui_extends_cli": "extends JabRefCliPreferences" in src_gui,
            "groups_in_CliPreferences_interface": len(getter_rx.findall(cli_if)),
            "groups_added_by_GuiPreferences_interface": len(getter_rx.findall(gui_if)),
            "production_files_referencing": users,
        },
        "size_history": hist,
    }


def resolved_series_check() -> dict:
    """The per-group reset/import fixes (category A) are a finished series: a generic mechanism replaced them.

    Checks, on the baseline history, (1) when the generic mechanism was introduced, (2) hub commits by reason before and
    after it, and (3) whether the Stage 2 hotspot top 5 changes when the series is removed from the commit counts.
    A cause that is resolved at the baseline is not reported as a root cause; the series only corrects the churn numbers.
    """
    intro = git("log", BASE, "--reverse", "--format=%h|%ad|%s", "--date=short", "-S", "allBindings", "--", CLI).splitlines()[0]
    h, fix_date, fix_subject = intro.split("|", 2)
    c = pd.read_csv(OUT / "rca_issue1_hub_commits.csv")
    distinct = c.drop_duplicates("commit")
    series = c[c.reason.str.startswith("A")]
    by_reason = pd.crosstab(distinct.reason, distinct.date >= fix_date).rename(columns={False: "before", True: "after"})

    hs = pd.read_csv(STAGE2 / "stage2_hotspots_all.csv")
    removed = series.groupby("hub").commit.nunique()
    adj = hs.copy()
    for hub, path in (("JabRefCliPreferences", CLI), ("JabRefGuiPreferences", GUI)):
        adj.loc[adj.file_path == path, "commits_24m"] -= int(removed.get(hub, 0))
    # M1 of Stage 2: complexity index x log-normalised commit count (reproduces the stored top 10 exactly)
    norm = lambda s: np.log1p(s) / np.log1p(s.max())  # noqa: E731
    stored = hs.assign(s=hs.complexity_index * hs.norm_churn).sort_values("s", ascending=False).file_path.head(5).map(lambda f: Path(f).stem).tolist()
    adj["s"] = adj.complexity_index * norm(adj.commits_24m)
    top5 = adj.sort_values("s", ascending=False).file_path.head(5).map(lambda f: Path(f).stem).tolist()

    gui_commits = set(c[c.hub == "JabRefGuiPreferences"].commit)
    cli = c[c.hub == "JabRefCliPreferences"]
    active = cli[~cli.reason.str.startswith("A")]

    def hub_view(d: pd.DataFrame) -> dict:
        return {"commits": int(len(d)), "feature_work": int(d.reason.str.startswith("D").sum()),
                "feature_share": round(float(d.reason.str.startswith("D").mean()), 3),
                "also_change_gui_hub": int(d.commit.isin(gui_commits).sum()),
                "also_change_gui_hub_share": round(float(d.commit.isin(gui_commits).mean()), 3)}
    return {
        "cli_hub_all_commits": hub_view(cli),
        "cli_hub_without_series": hub_view(active),
        "generic_mechanism": {"commit": h, "date": fix_date, "subject": fix_subject},
        "series_distinct_commits": int(series.commit.nunique()),
        "series_first_last": [series.date.min(), series.date.max()],
        "series_commits_per_hub": {k: int(v) for k, v in removed.items()},
        "hub_commits_by_reason_before_after_fix": {r: {k: int(v) for k, v in row.items()} for r, row in by_reason.iterrows()},
        "hotspot_top5_stored": stored,
        "hotspot_top5_without_series": top5,
    }


PREF_INTERFACES = {
    "CliPreferences": "jablib/src/main/java/org/jabref/logic/preferences/CliPreferences.java",
    "GuiPreferences": "jabgui/src/main/java/org/jabref/gui/preferences/GuiPreferences.java",
}
NOT_A_GROUP = {"getPreferences", "getDefaults"}  # raw key/value maps, not a feature's settings group


def code_only(src: str) -> str:
    """Source without import lines and comment lines (//, ///, /* */ blocks), so a type named only there is ignored."""
    src = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
    return "\n".join(l for l in src.splitlines() if not l.lstrip().startswith(("//", "import ")))


def isp_check() -> dict:
    """Interface Segregation check: how many settings groups does each consumer of the preferences interfaces read?

    A consumer is a production file (outside the hubs and the interfaces) whose code names CliPreferences or
    GuiPreferences. A group accessor is an interface method `get...` except the raw maps. A file "reads" a group if
    it calls it (`.getX(` or `::getX`). Calls on other objects with the same method name are counted too, so the
    numbers are an upper bound of what each consumer reads (conservative for the ISP claim).
    """
    decl = re.compile(r"^    (?:default )?[A-Z][\w<>,?\s]*?\s(\w+)\([^)]*\)\s*[;{]", re.M)
    methods = {k: set(decl.findall((REPO / p).read_text(encoding="utf-8"))) for k, p in PREF_INTERFACES.items()}
    groups = {m for ms in methods.values() for m in ms if m.startswith("get") and m not in NOT_A_GROUP}
    skip = {Path(CLI).name, Path(GUI).name} | {Path(p).name for p in PREF_INTERFACES.values()}
    rows = []
    for p in sorted(REPO.glob("*/src/main/java/**/*.java")):
        if p.name in skip:
            continue
        code = code_only(p.read_text(encoding="utf-8", errors="replace"))
        types = [t for t in PREF_INTERFACES if re.search(rf"\b{t}\b", code)]
        if not types:
            continue
        used = sorted(m for m in groups if re.search(rf"(?:\.|::){m}\b", code))
        rows.append({"file": p.relative_to(REPO).as_posix(), "types": ";".join(types),
                     "groups_read": len(used), "groups": ";".join(used)})
    df = pd.DataFrame(rows).sort_values(["groups_read", "file"], ascending=[False, True])
    df.to_csv(OUT / "rca_issue1_isp_consumers.csv", index=False)
    g = df.groups_read
    return {
        "group_accessors_offered": len(groups),
        "consumer_files": int(len(df)),
        "median_groups_read": float(g.median()),
        "mean_groups_read": round(float(g.mean()), 2),
        "files_reading_0_groups_pass_through": int((g == 0).sum()),
        "files_reading_1_or_2_groups": int(g.between(1, 2).sum()),
        "files_reading_at_most_2_groups": int((g <= 2).sum()),
        "files_reading_6_or_more_groups": int((g >= 6).sum()),
        "distribution": {str(k): int(v) for k, v in g.clip(upper=6).value_counts().sort_index().items()},
        "broadest_consumers": df.head(8)[["file", "groups_read"]].to_dict(orient="records"),
    }


# ----------------------------------------------------------------------------------------------------------------
# Issue #2
# ----------------------------------------------------------------------------------------------------------------
GIT_CLUSTER = ["GitPullAction", "GitPushAction", "GitHandler", "GitStatusChecker", "GitRevisionLocator"]
CONCERNS = [
    ("error handling", r"exception|error|gracefully"),
    ("authentication", r"\bpat\b|token|auth|credential"),
    ("file sync with editor", r"file modification|external file"),
    ("initial feature build", r"implement|add .*flow|semantic merge|decouple githandler"),
]


def issue2(cf: pd.DataFrame, resolver) -> dict:
    cf = cf.assign(name=cf.file_path.map(lambda f: Path(f).stem))
    touched = cf[cf.name.isin(GIT_CLUSTER)].groupby("commit_hash").name.agg(set)
    shared = touched[touched.map(len) >= 2]
    created = {}
    for n in GIT_CLUSTER + ["GitSyncService", "GitStatusViewModel", "GitHandlerRegistry"]:
        path = cf[cf.name == n].file_path.iloc[0]
        add = git("log", BASE, "--follow", "--diff-filter=A", "--format=%ad|%ae|%an", "--date=short", "--", path).strip().splitlines()
        d, e, nm = add[-1].split("|", 2)
        created[n] = {"created": d, "by": resolver.name(resolver.key(nm, e), nm), "path": path}
    first_created = min(v["created"] for k, v in created.items() if k != "GitHandler")
    build_end = (pd.Timestamp(first_created) + pd.Timedelta(days=30)).strftime("%Y-%m-%d")
    rows = []
    for h, names in shared.items():
        d, e, n = meta(h)
        msg = subject(h)
        files = cf[cf.commit_hash == h]
        concern = next((c for c, rx in CONCERNS if re.search(rx, msg.lower())), "other change")
        rows.append({
            "commit": h[:10], "date": d, "author": resolver.name(resolver.key(n, e), n), "subject": msg,
            "phase": "initial build (first 30 days)" if d <= build_end else "after initial build",
            "concern": concern, "cluster_files": ";".join(sorted(names)), "files_in_commit": len(files),
            "jabgui_files": int(files.file_path.str.startswith("jabgui").sum()),
            "jablib_files": int(files.file_path.str.startswith("jablib").sum()),
            "test_files": int(files.file_path.str.contains("/src/test/").sum()),
        })
    df = pd.DataFrame(rows).sort_values("date")
    df.to_csv(OUT / "rca_issue2_git_shared_commits.csv", index=False)

    ui = {}
    for n in ["GitPullAction", "GitPushAction", "GitCommitAction", "GitStatusViewModel"]:
        p = REPO / "jabgui/src/main/java/org/jabref/gui/git" / f"{n}.java"
        s = p.read_text(encoding="utf-8")
        ui[n] = {
            "lines": len(s.splitlines()),
            "imports_from_logic_git": len(re.findall(r"^import (static )?org\.jabref\.logic\.git", s, re.M)),
            "own_error_dispatch_branches": len(re.findall(r"instanceof (JabRefException|GitAPIException|IOException)|case (JabRefException|GitAPIException|IOException)", s)),
            "creates_GitSyncService": "GitSyncService.create" in s,
        }
    return {
        "files": created,
        "shared_commits": int(len(df)),
        "commits_touching_any_cluster_file": int(len(touched)),
        "by_phase": df.phase.value_counts().to_dict(),
        "by_concern": df.concern.value_counts().to_dict(),
        "authors": df.author.value_counts().to_dict(),
        "initial_build_window": [first_created, build_end],
        "ui_layer": ui,
    }


# ----------------------------------------------------------------------------------------------------------------
# Issue #3
# ----------------------------------------------------------------------------------------------------------------
FEATURES = {
    "guided walkthrough": ("jabgui/src/main/java/org/jabref/gui/walkthrough", "jabgui/src/test/java/org/jabref/gui/walkthrough", "docs/code-howtos/walkthrough.md"),
    "welcome tab / quick settings": ("jabgui/src/main/java/org/jabref/gui/welcome", "jabgui/src/test/java/org/jabref/gui/welcome", None),
    "language server (jabls)": ("jabls/src/main/java", "jabls/src/test/java", None),
    "CAYW picker GUI (jabsrv)": ("jabsrv/src/main/java/org/jabref/http/server/cayw/gui", "jabsrv/src/test/java/org/jabref/http/server/cayw", None),
}


DESCRIPTORS = {"module-info.java", "package-info.java"}


def issue3(resolver) -> dict:
    rows, detail = [], {}
    for name, (src, test, doc) in FEATURES.items():
        out = git("log", BASE, "--no-merges", "--format=C|%H|%ad|%ae|%an|%s", "--date=short", "--numstat", "--", src)
        commits, cur = [], None
        for line in out.splitlines():
            if line.startswith("C|"):
                _, h, d, e, n, s = line.split("|", 5)
                cur = {"h": h, "d": d, "a": None if resolver.is_bot(n, e) else resolver.name(resolver.key(n, e), n), "s": s, "ins": 0}
                commits.append(cur)
            elif line.strip() and cur:
                p = line.split("\t")
                if p[0].isdigit():
                    cur["ins"] += int(p[0])
        df = pd.DataFrame(commits)
        df = df[df.a.notna()]
        by_author = df.groupby("a").ins.sum().sort_values(ascending=False)
        owner = by_author.index[0]
        own = df[df.a == owner]
        after = df[df.d > own.d.max()]
        biggest = df.sort_values("ins", ascending=False).head(2)
        # application code only: module / package descriptors are not counted (same rule as Stage 1)
        prod_files = len([f for f in (REPO / src).rglob("*.java") if f.name not in DESCRIPTORS])
        test_files = len([f for f in (REPO / test).rglob("*.java") if f.name not in DESCRIPTORS]) if (REPO / test).exists() else 0
        rows.append({
            "feature": name,
            "production_files": prod_files,
            "test_files": test_files,
            "dev_doc": doc if doc and (REPO / doc).exists() else "",
            "human_commits": len(df),
            "authors": df.a.nunique(),
            "first_commit": df.d.min(),
            "owner": owner,
            "owner_share_of_added_lines": round(by_author.iloc[0] / by_author.sum(), 3),
            "owner_commits": len(own),
            "owner_last_commit": own.d.max(),
            "two_largest_commits_share_of_added_lines": round(biggest.ins.sum() / by_author.sum(), 3),
            "commits_by_others_after_owner_left": len(after),
            "lines_added_by_others_after_owner_left": int(after.ins.sum()),
            "median_lines_per_later_commit": float(after.ins.median()) if len(after) else 0.0,
        })
        detail[name] = {"largest_commits": biggest[["d", "a", "ins", "s"]].to_dict(orient="records"),
                        "later_commits": after[["d", "a", "ins", "s"]].head(12).to_dict(orient="records")}
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "rca_issue3_feature_history.csv", index=False)
    return {"features": rows, "detail": detail}


# ----------------------------------------------------------------------------------------------------------------
# Pattern check
# ----------------------------------------------------------------------------------------------------------------
PATTERN_FILES = {
    "JabRefCliPreferences": CLI,
    "JabRefGuiPreferences": GUI,
    "LibraryTab": "jabgui/src/main/java/org/jabref/gui/LibraryTab.java",
    "JabRefFrame": "jabgui/src/main/java/org/jabref/gui/frame/JabRefFrame.java",
    "CitationRelationsTab": "jabgui/src/main/java/org/jabref/gui/entryeditor/citationrelationtab/CitationRelationsTab.java",
}
KIND_RULES = [("fix", r"^(fix|bug|correct|repair|resolve|revert)|^\S+ fix"),
              ("refactor", r"^(refactor|move|rename|extract|clean|replace|remove|migrate|use |simplif|restructur|split|reduce|drop|update|bump|apply|add openrewrite)")]
VERDICT = {
    "JabRefCliPreferences": "reference case (issue #1)",
    "JabRefGuiPreferences": "same pattern (part of issue #1)",
    "LibraryTab": "partly: same accretion, but also a hub used by 58 classes",
    "JabRefFrame": "same pattern confirmed",
    "CitationRelationsTab": "partly: same accretion, but growth driven by redesigns of a young feature",
}


def kind(msg: str) -> str:
    low = msg.lower()
    return next((k for k, rx in KIND_RULES if re.search(rx, low)), "feature")


def pattern_check(cf: pd.DataFrame) -> list[dict]:
    """Issue #1 indicators on the GUI hotspots. Commits of the finished per-group reset/import series are left out
    (a cause resolved at the baseline is not evidence; see resolved_series_check)."""
    hs = pd.read_csv(STAGE2 / "stage2_hotspots_all.csv").set_index("file_path")
    hub = pd.read_csv(OUT / "rca_issue1_hub_commits.csv")
    resolved = tuple(hub[hub.reason.str.startswith("A")].commit.astype(str).unique())
    cf = cf[~cf.commit_hash.str.startswith(resolved)]
    rows = []
    for name, path in PATTERN_FILES.items():
        hashes = set(cf[cf.file_path == path].commit_hash)
        co = cf[cf.commit_hash.isin(hashes) & cf.file_path.str.contains("/src/main/java/") & (cf.file_path != path)]
        other = co[co.file_path.map(package) != package(path)]
        kinds = Counter(kind(subject(h)) for h in hashes)
        l0, _ = lines_at(path, "2024-11-18")
        l1, _ = lines_at(path, "2026-11-18")
        added = []
        skip = False
        for line in git("log", BASE, "--since=2024-11-18", "--no-merges", "--follow", "-M", "--format=C %H", "--numstat", "--", path).splitlines():
            if line.startswith("C "):
                skip = line[2:].startswith(resolved)
                continue
            p = line.split("\t")
            if not skip and len(p) == 3 and p[0].isdigit():
                added.append(int(p[0]))
        added.sort(reverse=True)
        r = hs.loc[path]
        rows.append({
            "file": name,
            "non_bulk_commits_24m": len(hashes),
            "authors_24m": int(r.distinct_authors_24m),
            "pct_commits_touching_other_packages": round(other.commit_hash.nunique() / len(hashes) * 100),
            "co_changed_packages": int(other.file_path.map(package).nunique()),
            "co_changed_production_files": int(co.file_path.nunique()),
            "pct_feature_commits": round(kinds["feature"] / len(hashes) * 100),
            "pct_fix_commits": round(kinds["fix"] / len(hashes) * 100),
            "lines_2024_11_18": l0,
            "lines_2026_11_18": l1,
            "growth_pct": round((l1 - l0) / l0 * 100) if l0 else None,
            "top3_commits_share_of_added_lines": round(sum(added[:3]) / sum(added) * 100) if added else None,
            "static_fan_in": int(r.static_fan_in),
            "static_fan_out": int(r.static_fan_out),
            "lcom_norm": round(float(r.ck_primary_lcom_norm), 2),
            "verdict": VERDICT[name],
        })
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "rca_pattern_check.csv", index=False)
    return rows


# ----------------------------------------------------------------------------------------------------------------
# Static symptoms (Stage 1 metrics, chosen per issue: only those that speak to the issue's causes)
# ----------------------------------------------------------------------------------------------------------------
STATIC_FILES = {
    "issue1": [CLI, GUI],
    "issue2": [f"{m}/src/main/java/org/jabref/{p}/{n}.java" for m, p, n in [
        ("jabgui", "gui/git", "GitPullAction"), ("jabgui", "gui/git", "GitPushAction"),
        ("jablib", "logic/git", "GitHandler"), ("jablib", "logic/git/status", "GitStatusChecker"),
        ("jablib", "logic/git/io", "GitRevisionLocator")]],
}


def method_complexity() -> pd.DataFrame:
    """Per-method cognitive and cyclomatic complexity from the PMD metrics run (threshold 1 = every method)."""
    raw = pd.read_csv(STAGE1 / "pmd_complexity_main.csv")
    raw["file"] = raw.File.str.replace("\\", "/", regex=False)
    rx = re.compile(r"The (?:method|constructor) '([^']+)' has a (cognitive|cyclomatic) complexity of (\d+)")
    rec = []
    for f, d in zip(raw.file, raw.Description):
        m = rx.search(d)
        if m:
            rec.append({"file": f, "method": m.group(1).split("(")[0], "metric": m.group(2), "value": int(m.group(3))})
    return pd.DataFrame(rec).pivot_table(index=["file", "method"], columns="metric", values="value", aggfunc="max").reset_index()


def static_symptoms() -> dict:
    m = pd.read_csv(STAGE1 / "stage1_master_java_metrics.csv")
    smell_cols = [c for c in m.columns if c.startswith("smell_")]
    meth = method_complexity()

    def smells(rows: pd.DataFrame) -> dict:
        s = rows[smell_cols].sum()
        return {c.removeprefix("smell_"): int(v) for c, v in s[s > 0].sort_values(ascending=False).items()}

    def top_method(files: list[str]) -> dict:
        t = meth[meth.file.isin(files)].sort_values("cognitive", ascending=False).head(1)
        if t.empty:
            return {}
        r = t.iloc[0]
        return {"method": f"{Path(r.file).stem}.{r.method}()", "cognitive": int(r.cognitive), "cyclomatic": int(r.cyclomatic)}

    rows, out = [], {}
    for issue, files in STATIC_FILES.items():
        for f in files:
            r = m[m.file_path == f]
            assert len(r) == 1, f
            x = r.iloc[0]
            rec = {"issue": issue, "level": "file", "name": Path(f).stem, "files": 1, "sloc": int(x.scc_sloc),
                   "cyclomatic_total": int(x.pmd_cyclo_class_total), "cyclomatic_max_method": int(x.pmd_cyclo_method_max),
                   "cognitive_total": int(x.pmd_cog_sum), "cognitive_max_method": int(x.pmd_cog_max),
                   "cbo": int(x.ck_primary_cbo), "commits_24m": int(x.commits_24m),
                   "cpd_duplicated_lines": int(x.cpd_duplicated_lines), "smells": smells(r), "top_method": top_method([f])}
            rows.append(rec)
    for name, (src, _test, _doc) in FEATURES.items():
        r = m[m.file_path.str.startswith(src + "/")]
        rows.append({"issue": "issue3", "level": "feature", "name": name, "files": int(len(r)), "sloc": int(r.scc_sloc.sum()),
                     "cyclomatic_total": int(r.pmd_cyclo_class_total.sum()), "cyclomatic_max_method": int(r.pmd_cyclo_method_max.max()),
                     "cognitive_total": int(r.pmd_cog_sum.sum()), "cognitive_max_method": int(r.pmd_cog_max.max()),
                     "cbo": int(r.ck_primary_cbo.max()), "commits_24m": int(r.commits_24m.sum()),
                     "cpd_duplicated_lines": int(r.cpd_duplicated_lines.sum()), "smells": smells(r),
                     "top_method": top_method(r.file_path.tolist())})
    df = pd.DataFrame(rows)
    flat = df.assign(smells=df.smells.map(lambda d: "; ".join(f"{k}x{v}" for k, v in d.items())),
                     top_method=df.top_method.map(lambda d: f"{d['method']} cog {d['cognitive']} / cyc {d['cyclomatic']}" if d else ""))
    flat = flat.rename(columns={"cbo": "cbo (feature: max)"})
    flat.to_csv(OUT / "rca_static_symptoms.csv", index=False)
    for issue in df.issue.unique():
        out[issue] = df[df.issue == issue].drop(columns="issue").to_dict(orient="records")
    return out


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    resolver = build_resolver(REPO, BASE)
    cf = pd.read_csv(STAGE1 / "git_commit_files_24m.csv")
    cf = cf[cf.java_files_in_commit <= BULK]
    evidence = {
        "baseline": BASE,
        "basis": "human non-bulk commits (<= 30 Java files) of the 24-month window; renames followed for history",
        "issue1_preferences": issue1(cf, resolver),
        "issue1_resolved_reset_import_series": resolved_series_check(),
        "issue2_git": issue2(cf, resolver),
        "issue3_orphaned_features": issue3(resolver),
        "pattern_check": pattern_check(cf),
        "static_symptoms": static_symptoms(),
        "issue1_isp_check": isp_check(),
    }
    (OUT / "rca_evidence.json").write_text(json.dumps(evidence, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    print(json.dumps({k: v for k, v in evidence["issue1_preferences"].items() if k != "size_history"}, indent=1, ensure_ascii=False, default=str)[:3500])
    print(json.dumps({k: v for k, v in evidence["issue2_git"].items() if k != "files"}, indent=1, ensure_ascii=False, default=str)[:2000])
    print(pd.DataFrame(evidence["issue3_orphaned_features"]["features"]).drop(columns=["dev_doc"]).to_string(index=False))
    print(pd.DataFrame(evidence["pattern_check"]).drop(columns=["verdict"]).to_string(index=False))
    print(pd.read_csv(OUT / "rca_static_symptoms.csv").to_string(index=False))
    print(json.dumps(evidence["issue1_isp_check"], indent=1))
    print(json.dumps(evidence["issue1_resolved_reset_import_series"], indent=1))


if __name__ == "__main__":
    main()
