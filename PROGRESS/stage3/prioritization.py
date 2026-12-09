"""Stage 3.3: prioritise the three issues and the 11 refactorings of 3.2 by cost, risk (unit-test coverage) and impact.

Impact follows the two questions of the assignment:
    technical impact = how frequently the team touches the code (commits in 24 months, measured);
    business impact  = how much the code slows down feature delivery (judged against the written rules).
Value = technical + business impact (2-6). A Quick win is cheap (S), low-risk and worth doing (value >= 3).

Coverage comes from JaCoCo, run with PROGRESS/stage3/jacoco-init.gradle (JabRef's own JaCoCo set-up is disabled):
    ./gradlew --init-script PROGRESS/stage3/jacoco-init.gradle --continue \
        :jabls:test :jabls:jacocoTestReport :jablib:test :jablib:jacocoTestReport :jabgui:test :jabgui:jacocoTestReport
Only the default unit-test task runs (no fetcher, database or other tagged suites that need external services).

Scores are ordinal (1-3) and follow the written rules in RULES below; every input value is in the outputs, so each
score can be checked. The rules are a decision aid, not a measurement: the report quotes them next to the result.

Outputs (PROGRESS/stage3/):
    coverage_classes.csv          line / branch coverage per production class of jablib, jabgui, jabls (from JaCoCo)
    coverage_touched.csv          coverage of the code each refactoring changes
    prioritization.csv            cost, risk, impact, quadrant, wave, dependencies and risk mitigation per refactoring
    prioritization_issues.csv     the three issues ranked: change frequency, delivery slowdown, coverage, cost, value
    prioritization.json           the same plus module and feature coverage

Run from the repository root:  .venv/Scripts/python PROGRESS/stage3/prioritization.py
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "PROGRESS" / "stage3"
MODULES = ["jablib", "jabgui", "jabls"]

PREF_CLI = "jablib/src/main/java/org/jabref/logic/preferences/JabRefCliPreferences.java"
PREF_GUI = "jabgui/src/main/java/org/jabref/gui/preferences/JabRefGuiPreferences.java"
G = "jabgui/src/main/java/org/jabref/gui/git/"
L = "jablib/src/main/java/org/jabref/logic/git/"
STEP = "jabgui/src/main/java/org/jabref/gui/walkthrough/declarative/step/"


# ----------------------------------------------------------------------------------------------------------------
# Coverage
# ----------------------------------------------------------------------------------------------------------------
def coverage_classes() -> pd.DataFrame:
    """Line and branch coverage per top-level production class (inner and anonymous classes folded into it)."""
    frames = []
    for m in MODULES:
        f = REPO / m / "build/reports/jacoco/test/jacocoTestReport.csv"
        if not f.exists():
            raise SystemExit(f"missing {f}: run the Gradle command in the docstring first")
        d = pd.read_csv(f)
        d["module"] = m
        frames.append(d)
    d = pd.concat(frames)
    d["outer"] = d.CLASS.str.split(".").str[0]
    agg = d.groupby(["module", "PACKAGE", "outer"], as_index=False)[
        ["LINE_MISSED", "LINE_COVERED", "BRANCH_MISSED", "BRANCH_COVERED"]].sum()
    agg["file"] = agg.apply(lambda r: f"{r.module}/src/main/java/{r.PACKAGE.replace('.', '/')}/{r.outer}.java", axis=1)
    agg["lines"] = agg.LINE_MISSED + agg.LINE_COVERED
    agg["line_coverage"] = (agg.LINE_COVERED / agg.lines).round(3)
    br = agg.BRANCH_MISSED + agg.BRANCH_COVERED
    agg["branch_coverage"] = (agg.BRANCH_COVERED / br.where(br > 0)).round(3)
    agg = agg[agg.lines > 0]
    agg.to_csv(OUT / "coverage_classes.csv", index=False)
    return agg


def cover(cov: pd.DataFrame, files: list[str]) -> dict:
    d = cov[cov.file.isin(files)]
    lines = int(d.lines.sum())
    return {"files_with_coverage_data": int(len(d)), "files_requested": len(files), "executable_lines": lines,
            "line_coverage": round(float(d.LINE_COVERED.sum() / lines), 3) if lines else None,
            "untested_files": int((d.LINE_COVERED == 0).sum()),
            "per_file": "; ".join(f"{Path(r.file).stem} {r.line_coverage:.0%} of {r.lines}"
                                  for r in d.sort_values("line_coverage").itertuples()) if len(d) <= 6 else ""}


# ----------------------------------------------------------------------------------------------------------------
# What each refactoring changes (files), and the scoring inputs that are not coverage
# ----------------------------------------------------------------------------------------------------------------
def touched_files() -> dict[str, list[str]]:
    isp = pd.read_csv(OUT / "rca_issue1_isp_consumers.csv")
    narrow_candidates = isp[isp.groups_read <= 2].file.tolist()
    return {
        "R1.1": [PREF_CLI, PREF_GUI],
        "R1.2": narrow_candidates,
        "R1.3": [PREF_CLI, PREF_GUI],
        # the pull flows move out of the two UI classes into GitSyncService; merge.* and io.* are only called, not changed
        "R2.1": [G + "GitPullAction.java", G + "GitAutoSync.java", L + "GitSyncService.java"],
        "R2.2": [G + "GitPullAction.java", G + "GitPushAction.java", G + "GitAutoSync.java"],
        "R2.3": [G + "GitPullAction.java", G + "GitPushAction.java", G + "GitCommitDialogViewModel.java",
                 G + "GitShareToGitHubDialogViewModel.java"],
        "R2.4": [],
        "R3.1": [],
        "R3.2": [],
        "R3.3": [STEP + "PanelStep.java", STEP + "TooltipStep.java"],
        "R3.4": [],
    }


RULES = {
    "cost": {
        1: "S: <= 5 production files, one pull request, no API change between modules",
        2: "M: 6-30 files, or an API change between modules, or a new test suite for ~10 classes",
        3: "L: > 30 files or a migration in many pull requests",
    },
    "risk": {
        1: "low: process or test-only change, or changed code has >= 60% line coverage",
        2: "medium: 30-60% line coverage, or a user-visible behaviour must be decided",
        3: "high: < 30% line coverage of the changed code",
    },
    "technical_impact": {
        1: "touched less than monthly: < 24 commits in 24 months to the code the item changes or protects",
        2: "touched monthly to weekly: 24-103 commits",
        3: "touched weekly or more: >= 104 commits",
    },
    "business_impact": {
        1: "does not slow feature work",
        2: "some feature changes need extra work: the same change in two places or modules, "
           "no knowledgeable reviewer, or behaviour that has to be worked out first",
        3: "most feature work in the area has to edit this code (>= 50% of its commits are other features' work)",
    },
}
MONTHLY, WEEKLY = 24, 104  # commits in 24 months

# cost, business impact, and why (inputs from 3.1 / 3.2); technical impact and risk are measured below
JUDGEMENT = {
    "R1.1": (3, 3, "migration of 60 feature regions (2,971 lines) in many PRs",
             "91% of hub commits (69 of 76) are other features' work that had to edit the hub"),
    "R1.2": (3, 1, "229 consumer files, class by class",
             "a whole-object parameter does not block feature work; it hides dependencies"),
    "R1.3": (2, 1, "2 classes, but composition roots change; depends on R1.1",
             "a change to both hubs is one change in two classes of the same feature"),
    "R2.1": (2, 2, "new service method across jablib/jabgui, 3 call sites, threading",
             "every change to the pull protocol is made on both sides of the module boundary, in 3 flows"),
    "R2.2": (1, 2, "3 UI files + one exception type", "a new Git failure has to be handled in 5 places"),
    "R2.3": (1, 2, "4 UI files", "a new precondition has to be added in 5 copies"),
    "R2.4": (1, 1, "one ArchUnit rule (after R2.1)", "a guard: it keeps the coupling from returning, saves no work today"),
    "R3.1": (1, 2, "naming owners + CODEOWNERS file", "changes to 4 features have no knowledgeable reviewer"),
    "R3.2": (2, 2, "tests for ~10 classes + one how-to page",
             "without tests or a how-to, every change to jabls / walkthrough first rebuilds the absent author's knowledge"),
    "R3.3": (1, 2, "2 files", "a change to a step option is made in two near-copies"),
    "R3.4": (1, 2, "PR template change + switching the existing coverage job back on",
             "new features arrive reviewable and with visible coverage, so they do not become the next orphans"),
}


def frequency_sets(isp: pd.DataFrame, hidden_git: set[str]) -> dict[str, tuple[str, callable]]:
    """For each item, the code whose change frequency it addresses: the code it changes, or for process / test
    items the code it protects. Returns (description, predicate on a file path)."""
    hubs = {PREF_CLI, PREF_GUI}
    consumers = set(isp[isp.groups_read <= 2].file)
    orphaned = lambda f: ("/gui/walkthrough/" in f or "/gui/welcome/" in f or f.startswith("jabls/src/main/")
                          or "/http/server/cayw/gui/" in f)
    return {
        "R1.1": ("the two preference hubs", lambda f: f in hubs),
        "R1.2": ("commits that change a whole-object consumer and a preferences class", None),
        "R1.3": ("commits that change both hubs", None),
        "R2.1": ("the pull flows and the Git classes of the hidden-coupling pairs",
                 lambda f: f in hidden_git | {G + "GitAutoSync.java", L + "GitSyncService.java"}),
        "R2.2": ("the three Git actions", lambda f: f in {G + "GitPullAction.java", G + "GitPushAction.java", G + "GitAutoSync.java"}),
        "R2.3": ("the four Git UI classes with the precondition",
                 lambda f: f in {G + "GitPullAction.java", G + "GitPushAction.java", G + "GitCommitDialogViewModel.java",
                                 G + "GitShareToGitHubDialogViewModel.java"}),
        "R2.4": ("gui.git and logic.git (the code the rule protects)", lambda f: f.startswith(G) or f.startswith(L)),
        "R3.1": ("the four orphaned features", orphaned),
        "R3.2": ("jabls and the walkthrough", lambda f: "/gui/walkthrough/" in f or f.startswith("jabls/src/main/")),
        "R3.3": ("PanelStep and TooltipStep", lambda f: f.startswith(STEP) and ("PanelStep" in f or "TooltipStep" in f)),
        "R3.4": ("the four orphaned features (the kind of contribution it addresses)", orphaned),
        "_consumers": ("", lambda f: f in consumers),
    }


def commit_frequency(isp: pd.DataFrame) -> dict[str, tuple[str, int]]:
    """Distinct human commits in the 24-month window that touch each item's code (bulk commits included, as in Table 4)."""
    cf = pd.read_csv(REPO / "PROGRESS" / "stage1" / "git_commit_files_24m.csv")
    by_commit = cf.groupby("commit_hash").file_path.apply(set)
    cpl = pd.read_csv(REPO / "PROGRESS" / "stage2" / "stage2_logical_coupling_gt70.csv")
    hidden = cpl[cpl.is_production.astype(bool) & ~cpl.has_direct_dep.astype(bool)]
    hidden_git = {f for f in pd.concat([hidden.file_a, hidden.file_b]) if "/git/" in f}
    sets = frequency_sets(isp, hidden_git)
    consumers = sets.pop("_consumers")[1]
    out = {}
    for rid, (desc, pred) in sets.items():
        if rid == "R1.2":
            n = sum(1 for s in by_commit if any(consumers(f) for f in s)
                    and any(f.endswith("Preferences.java") and not consumers(f) for f in s))
        elif rid == "R1.3":
            n = sum(1 for s in by_commit if PREF_CLI in s and PREF_GUI in s)
        else:
            n = sum(1 for s in by_commit if any(pred(f) for f in s))
        out[rid] = (desc, n)
    return out


def tech_from(commits: int) -> int:
    return 1 if commits < MONTHLY else 2 if commits < WEEKLY else 3


# the three issues of section 4: the area the team touches, where the change happens, and why it slows delivery
ISSUES = {
    "#1": ("Preferences subsystem",
           lambda f: "/logic/preferences/" in f or "/gui/preferences/" in f or f.endswith("PreferencesMigrations.java"),
           lambda f: f in (PREF_CLI, PREF_GUI),
           "91% of hub commits are other features' work: adding a setting means editing the hub in two modules"),
    "#2": ("Git integration", lambda f: f.startswith(G) or f.startswith(L), lambda f: f.startswith(G),
           "a change to the pull protocol is made in 3 UI flows and across the module boundary"),
    "#3": ("Orphaned features",
           lambda f: ("/gui/walkthrough/" in f or "/gui/welcome/" in f or f.startswith("jabls/src/main/")
                      or "/http/server/cayw/gui/" in f),
           lambda f: ("/gui/walkthrough/" in f or "/gui/welcome/" in f or f.startswith("jabls/src/main/")
                      or "/http/server/cayw/gui/" in f),
           "changes have no knowledgeable reviewer; later changes by others stay small (median 3.5-7 lines per commit)"),
}
SHORT = {
    "R1.1": "Preference groups move to their features", "R1.2": "Inject only the needed group",
    "R1.3": "GUI preferences by delegation", "R2.1": "Pull use case in the logic layer",
    "R2.2": "One Git failure mapping", "R2.3": "Shared action preconditions",
    "R2.4": "ArchUnit rule for gui.git", "R3.1": "Named owners + CODEOWNERS",
    "R3.2": "Characterisation tests + how-to", "R3.3": "Remove the PanelStep / TooltipStep clone",
    "R3.4": "PR checklist + coverage in CI",
}
NO_CODE = {"R2.4": "adds a test rule", "R3.1": "process change", "R3.2": "adds tests and docs", "R3.4": "process change"}
DECISION_NEEDED = {"R2.1": "order of 'apply automatic changes' vs. 'resolve conflicts' must be decided (it differs today)"}
DEPENDS = {"R1.3": "R1.1", "R2.4": "R2.1 for a strict rule; earlier with the 6 known violations frozen (ArchUnit FreezingArchRule)",
           "R1.1": "round-trip test per group before it moves", "R1.2": "done group by group with R1.1",
           "R2.1": "service-level pull tests with a stub strategy", "R2.3": "do in the same pull requests as R2.1 / R2.2",
           "R3.3": "R3.2 (tests of the walkthrough steps) and R3.1 (an owner to review it)"}
# how the risk is brought down before the change (only where risk is medium or high)
MITIGATION = {
    "R1.1": "write a save/load round-trip test for each group before moving it; keys stay unchanged",
    "R1.2": "constructor change only; compile errors show every call site",
    "R1.3": "after R1.1, the hubs are thin and covered by the round-trip tests",
    "R2.1": "service-level pull tests first (up to date, fast-forward, merge, conflicts resolved, cancelled); decide the step order",
    "R2.2": "unit-test the new mapping class; today's handlers are not tested at all",
    "R2.3": "covered by the R2.1 / R2.2 tests of the same actions",
    "R3.3": "only after R3.2 adds tests of the walkthrough steps",
}
# waves: what can start now, what builds the safety net, what is strategic, what follows
WAVES = {
    1: ("Quick wins: cheap, low-risk, independent", ["R3.1", "R3.4", "R2.4"]),
    2: ("Safety nets for the strategic work", ["R3.2"]),
    3: ("Strategic refactoring, with the fill-ins that touch the same code", ["R1.1", "R2.1", "R2.2", "R2.3"]),
    4: ("Follow-ups", ["R1.2", "R1.3", "R3.3"]),
}
WAVE_OF = {rid: w for w, (_, ids) in WAVES.items() for rid in ids}


def risk_from(cov: float | None, rid: str) -> tuple[int, str]:
    if rid in NO_CODE:
        return 1, NO_CODE[rid]
    level = 3 if cov is None or cov < 0.30 else 2 if cov < 0.60 else 1
    why = f"{cov:.0%} line coverage of the changed code" if cov is not None else "no coverage data"
    if rid in DECISION_NEEDED:
        level = max(level, 2)
        why += "; " + DECISION_NEEDED[rid]
    return level, why


def quadrant(cost: int, risk: int, value: int) -> str:
    """Quick win = low risk and immediate value (the assignment's definition); Strategic = high value, not quick."""
    if cost == 1 and risk == 1 and value >= 3:
        return "Quick win"
    if value >= 4:
        return "Strategic"
    if cost == 1:
        return "Fill-in (do when touching the code)"
    return "Later"


def main() -> None:
    cov = coverage_classes()
    cat = pd.read_csv(OUT / "refactoring_catalog.csv").set_index("id")
    touched = touched_files()
    isp = pd.read_csv(OUT / "rca_issue1_isp_consumers.csv")
    freq = commit_frequency(isp)
    rows, touched_rows = [], []
    for rid, files in touched.items():
        c = cover(cov, files) if files else {"line_coverage": None}
        if files:
            touched_rows.append({"id": rid, **c})
        cost, biz, why_cost, why_biz = JUDGEMENT[rid]
        freq_desc, commits = freq[rid]
        tech = tech_from(commits)
        risk, why_risk = risk_from(c.get("line_coverage"), rid)
        value = tech + biz
        rows.append({
            "id": rid, "issue": cat.loc[rid, "issue"], "refactoring": cat.loc[rid, "refactoring"], "short_name": SHORT[rid],
            "cost": cost, "cost_reason": why_cost,
            "risk": risk, "risk_reason": why_risk, "touched_line_coverage": c.get("line_coverage"),
            "commits_24m": commits, "technical_impact": tech, "technical_reason": f"{commits} commits in 24 months to {freq_desc}",
            "business_impact": biz, "business_reason": why_biz,
            "value": value, "quadrant": quadrant(cost, risk, value),
            "depends_on": DEPENDS.get(rid, ""),
            "mitigation": MITIGATION.get(rid, "") if risk >= 2 else "",
            "wave": WAVE_OF[rid], "wave_name": WAVES[WAVE_OF[rid]][0],
        })
    df = pd.DataFrame(rows)
    # sensitivity: which single one-step change of a score (judged cost / business, or technical at a threshold)
    # moves the item to another quadrant
    flips = []
    for r in df.itertuples():
        moves = []
        for name in ("cost", "technical_impact", "business_impact"):
            for step in (-1, 1):
                v = getattr(r, name) + step
                if not 1 <= v <= 3:
                    continue
                cost = v if name == "cost" else r.cost
                tech = v if name == "technical_impact" else r.technical_impact
                biz = v if name == "business_impact" else r.business_impact
                q = quadrant(cost, r.risk, tech + biz)
                if q != r.quadrant:
                    moves.append(f"{name.replace('_impact', '')} {'+' if step > 0 else '-'}1 -> {q.split(' (')[0]}")
        flips.append("; ".join(moves))
    df["quadrant_changes_if_one_score_moves"] = flips
    # ordering inside the plan: value first, then cheaper, then safer
    order = df.sort_values(["value", "cost", "risk", "id"], ascending=[False, True, True, True]).id.tolist()
    df["priority_rank"] = df.id.map({rid: i + 1 for i, rid in enumerate(order)})
    df = df.sort_values("priority_rank")
    df.to_csv(OUT / "prioritization.csv", index=False)
    pd.DataFrame(touched_rows).to_csv(OUT / "coverage_touched.csv", index=False)

    # the three issues: ranked by the value of their best item, then by how often the team touches the area
    cf = pd.read_csv(REPO / "PROGRESS" / "stage1" / "git_commit_files_24m.csv")
    issues = []
    for iid, (name, area, change, slowdown) in ISSUES.items():
        items = df[df.issue == iid]
        change_files = cov[cov.file.map(change)].file.tolist()
        issues.append({
            "issue": iid, "name": name,
            "area_commits_24m": int(cf[cf.file_path.map(area)].commit_hash.nunique()),
            "delivery_slowdown": slowdown,
            "coverage_where_change_happens": cover(cov, change_files)["line_coverage"],
            "items": len(items), "best_value": int(items.value.max()),
            "items_value_ge_4": int((items.value >= 4).sum()),
            "quick_wins": ", ".join(items[items.quadrant == "Quick win"].id),
            "strategic": ", ".join(items[items.quadrant == "Strategic"].id),
            "highest_cost_of_a_strategic_item": int(items[items.quadrant == "Strategic"].cost.max()),
        })
    iss = pd.DataFrame(issues).sort_values(["best_value", "area_commits_24m"], ascending=False)
    iss.insert(0, "priority", range(1, len(iss) + 1))
    iss.to_csv(OUT / "prioritization_issues.csv", index=False)
    print(iss.to_string(index=False))

    modules = {m: round(float(cov[cov.module == m].LINE_COVERED.sum() / cov[cov.module == m].lines.sum()), 3) for m in MODULES}
    feats = {
        "preferences hubs": [PREF_CLI, PREF_GUI],
        "git UI (jabgui gui.git)": cov[cov.file.str.startswith(G)].file.tolist(),
        "git logic (jablib logic.git)": cov[cov.file.str.startswith(L)].file.tolist(),
        "walkthrough": cov[cov.file.str.startswith("jabgui/src/main/java/org/jabref/gui/walkthrough/")].file.tolist(),
        "welcome tab": cov[cov.file.str.startswith("jabgui/src/main/java/org/jabref/gui/welcome/")].file.tolist(),
        "language server (jabls)": cov[cov.module == "jabls"].file.tolist(),
    }
    tests = {}
    for m in MODULES:
        xs = list((REPO / m / "build/test-results/test").glob("*.xml"))
        t = f = s = 0
        for x in xs:
            head = x.read_text(encoding="utf-8", errors="replace")[:600]
            mm = re.search(r'tests="(\d+)" skipped="(\d+)" failures="(\d+)" errors="(\d+)"', head)
            if mm:
                t += int(mm.group(1)); s += int(mm.group(2)); f += int(mm.group(3)) + int(mm.group(4))
        tests[m] = {"test_classes": len(xs), "tests": t, "skipped": s, "failed_or_error": f}
    out = {
        "module_line_coverage": modules,
        "test_runs": tests,
        "area_line_coverage": {k: cover(cov, v) for k, v in feats.items()},
        "rules": RULES,
        "waves": {w: {"name": n, "items": ids} for w, (n, ids) in WAVES.items()},
        "issues": iss.to_dict(orient="records"),
        "prioritization": df.to_dict(orient="records"),
    }
    (OUT / "prioritization.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("module_line_coverage", "test_runs", "area_line_coverage")}, indent=1))
    print(pd.DataFrame(touched_rows).to_string(index=False))
    print(df[["priority_rank", "id", "cost", "risk", "touched_line_coverage", "commits_24m", "technical_impact", "business_impact", "value", "quadrant", "wave"]].to_string(index=False))


if __name__ == "__main__":
    main()
