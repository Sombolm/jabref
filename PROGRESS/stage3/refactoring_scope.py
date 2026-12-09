"""Stage 3.2: scope and baseline of the proposed refactorings, measured on the baseline source tree.

Every number quoted in PROGRESS/SUMMARY.md, section 3.2, comes from this script. The refactorings themselves are a
design proposal; this script measures what each of them would touch and the value its success check starts from.

Issue #1  Preferences   how much of each hub is feature-specific, the hand-kept group lists, key constants used
                        elsewhere, narrow vs whole-object injection per layer, groups read per consumer (from 3.1)
Issue #2  Git           every place that runs the pull protocol and the order of its steps, imports of Git internals
                        in the UI, error handlers, use of the existing conflict-resolver strategy
Issue #3  Orphaned      classes without a name-matched test class (proxy; measured coverage follows in 3.3),
                        the walkthrough clones, CODEOWNERS and PR-template rules

Outputs (PROGRESS/stage3/):
    refactoring_scope.json            all measured numbers
    refactoring_catalog.csv           the refactorings: cause removed, technique, scope, success check with baseline
    refactoring_git_pull_steps.csv    pull protocol: step order per call site (input of chart 12)
    refactoring_test_gaps.csv         orphaned features: classes without a name-matched test, by Cognitive Complexity

Run from the repository root:  .venv/Scripts/python PROGRESS/stage3/refactoring_scope.py
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[2]
STAGE1 = REPO / "PROGRESS" / "stage1"
OUT = REPO / "PROGRESS" / "stage3"

CLI = "jablib/src/main/java/org/jabref/logic/preferences/JabRefCliPreferences.java"
GUI = "jabgui/src/main/java/org/jabref/gui/preferences/JabRefGuiPreferences.java"
GIT_UI = "jabgui/src/main/java/org/jabref/gui/git"


def read(path: str) -> str:
    return (REPO / path).read_text(encoding="utf-8", errors="replace")


def method_body(src: str, name: str) -> tuple[int, str]:
    """Start line and text of the first method `name(` declared in `src` (brace matching)."""
    # a declaration, not a call: return type before the name and a body after the parameter list
    m = re.search(rf"^[ \t]+(?:(?:public|private|protected|static|final|synchronized|default)\s+)*[\w<>\[\],?. ]*?[\w>\]]\s+{name}\([^)]*\)\s*(?:throws [\w., ]+)?\{{",
                  src, re.M)
    if not m:
        raise ValueError(name)
    start = m.end() - 1
    depth, i = 0, start
    while True:
        if src[i] == "{":
            depth += 1
        elif src[i] == "}":
            depth -= 1
            if depth == 0:
                break
        i += 1
    return src.count("\n", 0, m.start()) + 1, src[m.start():i + 1]


# ----------------------------------------------------------------------------------------------------------------
# Issue #1: preferences
# ----------------------------------------------------------------------------------------------------------------
GENERIC_REGIONS = {"Common serializer logic", "generic column handling"}


def hub_structure(path: str) -> dict:
    lines = read(path).splitlines()
    regions, cur = [], None
    for i, line in enumerate(lines):
        m = re.match(r"\s*// region (.*)", line)
        if m:
            cur = (m.group(1).strip(), i)
        elif re.match(r"\s*// endregion", line) and cur:
            regions.append((cur[0], i - cur[1] + 1))
            cur = None
    feature = [(n, k) for n, k in regions if n not in GENERIC_REGIONS]
    src = "\n".join(lines)
    _, init = method_body(src, "initializeAll")
    return {
        "lines": len(lines),
        "feature_regions": len({n for n, _ in feature}),  # distinct names (a group can have a constants and a getter region)
        "lines_in_feature_regions": sum(k for _, k in feature),
        "share_in_feature_regions": round(sum(k for _, k in feature) / len(lines), 3),
        "largest_feature_regions": sorted(feature, key=lambda r: -r[1])[:5],
        "key_constants": len(re.findall(r"static final String [A-Z0-9_]+ =", src)),
        "initializeAll_entries": len(re.findall(r"get\w+\(", init)),
    }


def preferences() -> dict:
    cli, gui = hub_structure(CLI), hub_structure(GUI)
    src = read(CLI)
    getters = set(re.findall(r"public \w+ (get\w+Preferences)\(", src))
    _, init = method_body(src, "initializeAll")
    outside_init = sorted(g for g in getters if g not in init)
    _, clear = method_body(src, "clear")
    _, imp = method_body(src, "importPreferences")
    special = {g: {"handled_in_clear": g in clear, "handled_in_import": g in imp} for g in outside_init}

    ext_refs, ext_files = 0, set()
    for p in REPO.glob("*/src/main/java/**/*.java"):
        if p.name in (Path(CLI).name, Path(GUI).name):
            continue
        n = len(re.findall(r"JabRef(?:Cli|Gui)Preferences\.[A-Z][A-Z0-9_]{2,}", p.read_text(encoding="utf-8", errors="replace")))
        if n:
            ext_refs += n
            ext_files.add(p.name)

    # narrow (a specific *Preferences group) vs whole object (CliPreferences / GuiPreferences) as a parameter
    narrow = re.compile(r"[(,]\s*(?:@\w+\s+)?(?:final\s+)?(?!Cli|Gui)([A-Z]\w*Preferences)\s+\w+\s*[,)]")
    broad = re.compile(r"[(,]\s*(?:@\w+\s+)?(?:final\s+)?(?:CliPreferences|GuiPreferences)\s+\w+\s*[,)]")
    inj = []
    for p in REPO.glob("*/src/main/java/**/*.java"):
        if p.name in (Path(CLI).name, Path(GUI).name):
            continue
        t = re.sub(r"\s+", " ", p.read_text(encoding="utf-8", errors="replace"))
        n, b = bool(narrow.search(t)), bool(broad.search(t))
        if not (n or b):
            continue
        rel = p.relative_to(REPO).as_posix()
        layer = "logic" if "/org/jabref/logic/" in rel else "gui" if "/org/jabref/gui/" in rel else "other modules"
        inj.append({"layer": layer, "kind": "both" if n and b else "group only" if n else "whole object only"})
    inj = pd.DataFrame(inj).value_counts().unstack(fill_value=0)

    isp = pd.read_csv(OUT / "rca_issue1_isp_consumers.csv")
    isp["layer"] = isp.file.map(lambda f: "logic" if "/org/jabref/logic/" in f else "gui" if "/org/jabref/gui/" in f else "other modules")
    g = isp.groups_read
    return {
        "cli_hub": cli,
        "gui_hub": gui,
        "group_getters_not_in_initializeAll": special,
        "key_constants_used_outside_hubs": {"references": ext_refs, "files": sorted(ext_files)},
        "injection_by_layer": {layer: {k: int(v) for k, v in row.items()} for layer, row in inj.iterrows()},
        "consumers": {
            "files": int(len(isp)),
            "read_0_groups": int((g == 0).sum()),
            "read_1_or_2_groups": int(g.between(1, 2).sum()),
            "read_3_to_5_groups": int(g.between(3, 5).sum()),
            "read_6_or_more_groups": int((g >= 6).sum()),
            "read_0_groups_by_layer": isp[g == 0].layer.value_counts().to_dict(),
            "distribution": {str(k): int(v) for k, v in g.clip(upper=6).value_counts().sort_index().items()},
        },
    }


# ----------------------------------------------------------------------------------------------------------------
# Issue #2: Git
# ----------------------------------------------------------------------------------------------------------------
PULL_SITES = {
    "GitPullAction (manual pull)": (f"{GIT_UI}/GitPullAction.java", ["execute", "prepareMergeResult", "saveAndFinalize"]),
    "GitAutoSync (sync: pull, then push)": (f"{GIT_UI}/GitAutoSync.java", ["pullThenPush", "applyMerge", "writeAndFinalize"]),
    "GitAutoSync (scheduled pull)": (f"{GIT_UI}/GitAutoSync.java", ["pull", "preparePull", "applyCleanMerge", "writeAndFinalize"]),
}
PULL_STEPS = [
    ("Fetch and compute the merge plan", r"prepareMerge\("),
    ("Handle conflicts (dialog or skip)", r"conflicts\(\)\.isEmpty\(\)|conflicts\.isEmpty\(\)"),
    ("Apply automatic changes to the library", r"applyAutoPlan\("),
    ("Apply the user's resolutions", r"applyResolved\("),
    ("Write the .bib file", r"GitFileWriter\.write\("),
    ("Create the merge commit", r"finalizeMerge\("),
    ("Report the merge result", r"Merged and updated|showPullResult\("),
    ("Push to the remote", r"\.onSuccess\(_ -> push\("),
]


def inline_flow(src: str, methods: list[str]) -> tuple[int, str]:
    """Text of the first method with each helper's body inserted where it is first called, so positions follow the
    order of execution rather than the order of declaration."""
    first_line, text = method_body(src, methods[0])
    for helper in methods[1:]:
        _, body = method_body(src, helper)
        call = re.search(rf"(?<![\w.]){helper}\(|\.{helper}\(|this::{helper}\b", text)
        if not call:
            raise ValueError(f"{helper} is not called in the flow")
        text = text[:call.start()] + body + text[call.start():]
    return first_line, text


def git() -> dict:
    rows = []
    for site, (path, methods) in PULL_SITES.items():
        first_line, text = inline_flow(read(path), methods)
        found = []
        for step, rx in PULL_STEPS:
            hit = re.search(rx, text)
            found.append((step, hit.start() if hit else None))
        order = {s: i + 1 for i, (s, _) in enumerate(sorted((f for f in found if f[1] is not None), key=lambda f: f[1]))}
        for step, pos in found:
            rows.append({"call_site": site, "file": path, "methods": " -> ".join(methods), "starts_at_line": first_line,
                         "step": step, "order": order.get(step)})
    steps = pd.DataFrame(rows)
    steps.to_csv(OUT / "refactoring_git_pull_steps.csv", index=False)
    piv = steps.pivot(index="step", columns="call_site", values="order")
    auto_vs_conflict = {s: (int(piv.loc["Apply automatic changes to the library", s]), int(piv.loc["Handle conflicts (dialog or skip)", s]))
                        for s in piv.columns}

    ui = {}
    for p in sorted((REPO / GIT_UI).glob("*.java")):
        s = p.read_text(encoding="utf-8")
        internal = re.findall(r"^import (?:static )?org\.jabref\.logic\.git\.(\w+)\.", s, re.M)
        ui[p.stem] = {"imports_from_logic_git_subpackages": len(internal),
                      "error_handlers": len(re.findall(r"private void show\w*Error\(", s)),
                      "no_library_checks": s.count('Localization.lang("No library open")')}
    ui = {k: v for k, v in ui.items() if any(v.values())}
    cli_strategy_users = sum(
        1 for p in REPO.glob("*/src/main/java/**/*.java")
        if p.name != "CliGitConflictResolverStrategy.java" and "CliGitConflictResolverStrategy" in p.read_text(encoding="utf-8", errors="replace"))
    sync = read("jablib/src/main/java/org/jabref/logic/git/GitSyncService.java")
    # imports the proposed ArchUnit rule (R2.4) would forbid: the merge-execution and file-writing internals
    rule = {}
    for p in sorted((REPO / GIT_UI).glob("*.java")):
        n = len(re.findall(r"^import (?:static )?org\.jabref\.logic\.git\.(?:merge|io)\.", p.read_text(encoding="utf-8"), re.M))
        if n:
            rule[p.stem] = n
    tests = [t for t in ("jablib/src/test/java/org/jabref/logic/git/GitSyncServiceTest.java",
                         "jabgui/src/test/java/org/jabref/gui/git/GitAutoSyncTest.java",
                         "jabgui/src/test/java/org/jabref/gui/git/GitPullActionTest.java") if (REPO / t).exists()]
    return {
        "pull_protocol_call_sites": len(PULL_SITES),
        "pull_step_order": {s: {k: (None if pd.isna(v) else int(v)) for k, v in piv[s].items()} for s in piv.columns},
        "apply_auto_plan_vs_conflict_handling_order": auto_vs_conflict,
        "ui_classes": ui,
        "ui_imports_from_logic_git_subpackages_total": sum(v["imports_from_logic_git_subpackages"] for v in ui.values()),
        "ui_error_handlers_total": sum(v["error_handlers"] for v in ui.values()),
        "ui_no_library_checks_total": sum(v["no_library_checks"] for v in ui.values()),
        "ui_classes_with_no_library_check": sum(1 for v in ui.values() if v["no_library_checks"]),
        "cli_conflict_strategy_users": cli_strategy_users,
        "service_has_single_push_method": bool(re.search(r"public PushResult push\(", sync)),
        "service_has_single_pull_method": bool(re.search(r"public \w+ pull\(", sync)),
        "r24_rule_violations_by_file": rule,
        "r24_rule_violations_total": sum(rule.values()),
        "existing_git_tests": tests,
        "architecture_tests": sorted(p.relative_to(REPO).as_posix() for p in REPO.glob("*/src/test/java/**/*ArchitectureTest.java")),
    }


# ----------------------------------------------------------------------------------------------------------------
# Issue #3: orphaned features
# ----------------------------------------------------------------------------------------------------------------
FEATURES = {
    "guided walkthrough": ("jabgui/src/main/java/org/jabref/gui/walkthrough", "jabgui/src/test/java"),
    "welcome tab / quick settings": ("jabgui/src/main/java/org/jabref/gui/welcome", "jabgui/src/test/java"),
    "language server (jabls)": ("jabls/src/main/java", "jabls/src/test/java"),
}


DESCRIPTORS = {"module-info.java", "package-info.java"}


def orphaned() -> dict:
    m = pd.read_csv(STAGE1 / "stage1_master_java_metrics.csv").set_index("file_path")
    rows, summary = [], {}
    for feat, (src, test) in FEATURES.items():
        tests = {p.stem for p in (REPO / test).rglob("*Test.java")}
        for p in sorted((REPO / src).rglob("*.java")):
            if p.name in DESCRIPTORS:  # module / package descriptors are not application code (same rule as Stage 1)
                continue
            rel = p.relative_to(REPO).as_posix()
            r = m.loc[rel] if rel in m.index else None
            rows.append({"feature": feat, "class": p.stem, "file": rel,
                         "sloc": int(r.scc_sloc) if r is not None else 0,
                         "cognitive": int(r.pmd_cog_sum) if r is not None else 0,
                         "max_method_cognitive": int(r.pmd_cog_max) if r is not None else 0,
                         "has_name_matched_test": p.stem + "Test" in tests})
    df = pd.DataFrame(rows)
    gaps = df[~df.has_name_matched_test].sort_values(["feature", "cognitive"], ascending=[True, False])
    gaps.to_csv(OUT / "refactoring_test_gaps.csv", index=False)
    for feat, d in df.groupby("feature"):
        u = d[~d.has_name_matched_test]
        summary[feat] = {
            "classes": int(len(d)), "with_name_matched_test": int(d.has_name_matched_test.sum()),
            "sloc_in_tested_classes_share": round(d[d.has_name_matched_test].sloc.sum() / d.sloc.sum(), 2),
            "cognitive_in_untested_classes": int(u.cognitive.sum()), "cognitive_total": int(d.cognitive.sum()),
            "top_untested_by_cognitive": u.sort_values("cognitive", ascending=False).head(5)[["class", "sloc", "cognitive"]].to_dict(orient="records"),
        }

    cpd = pd.read_csv(STAGE1 / "pmd_cpd_main.csv", header=None, skiprows=1, encoding="utf-8-sig", on_bad_lines="skip")
    clones = []
    for r in cpd.itertuples(index=False):
        files = [str(x).replace("\\", "/") for x in r[4::2] if isinstance(x, str)]
        if files and all("/gui/walkthrough/" in f for f in files):
            clones.append({"lines": int(r[0]), "files": sorted({Path(f).stem for f in files})})
    template = (REPO / ".github/PULL_REQUEST_TEMPLATE.md").read_text(encoding="utf-8")
    kl = pd.read_csv(REPO / "PROGRESS" / "stage2" / "stage2_knowledge_loss_risk.csv")
    inactive = kl[kl.c_owner_inactive & kl.c_confirmed_all_time].file_path
    in_features = inactive[inactive.map(lambda f: any(f.startswith(src + "/") for src, _ in FEATURES.values()))]
    return {
        "inactive_owner_files_total": int(len(inactive)),
        "inactive_owner_files_in_features": int(len(in_features)),
        "features": summary,
        "walkthrough_clones": clones,
        "walkthrough_clone_lines_per_file": sum(c["lines"] for c in clones),
        "codeowners_file_exists": any((REPO / p).exists() for p in (".github/CODEOWNERS", "CODEOWNERS", "docs/CODEOWNERS")),
        "pr_template": {
            "tests_required_only_if_applicable": "I added JUnit tests for changes (if applicable)" in template,
            "mentions_developer_docs": bool(re.search(r"devdocs|docs/code-howtos|developer documentation", template, re.I)),
            "mentions_co_maintainer": bool(re.search(r"maintainer|code owner|owner", template, re.I)),
        },
        "developer_howtos": sorted(p.name for p in (REPO / "docs/code-howtos").glob("*.md")),
    }


# ----------------------------------------------------------------------------------------------------------------
# Catalog
# ----------------------------------------------------------------------------------------------------------------
def catalog(p: dict, g: dict, o: dict) -> pd.DataFrame:
    cli, gui, c = p["cli_hub"], p["gui_hub"], p["consumers"]
    # commit-based baselines exclude the finished per-group reset/import series (resolved at the baseline, 3.1)
    act = json.loads((OUT / "rca_evidence.json").read_text(encoding="utf-8"))["issue1_resolved_reset_import_series"]["cli_hub_without_series"]
    gui_inj = p["injection_by_layer"]["gui"]
    logic_inj = p["injection_by_layer"]["logic"]
    jabls = o["features"]["language server (jabls)"]
    walk = o["features"]["guided walkthrough"]
    rows = [
        ("R1.1", "#1", "Move each settings group out of the hub into its feature",
         "Extract Class per group + Registry (feature-owned PreferenceGroup); the registry also replaces the hand-kept group lists", "1, 3",
         f"{cli['feature_regions']} + {gui['feature_regions']} feature regions = {cli['lines_in_feature_regions']:,} + {gui['lines_in_feature_regions']:,} lines "
         f"({cli['share_in_feature_regions']:.0%} / {gui['share_in_feature_regions']:.0%} of the hubs); {cli['key_constants']} + {gui['key_constants']} key constants, "
         f"{p['key_constants_used_outside_hubs']['references']} of them referenced by migrations; initializeAll() lists "
         f"{cli['initializeAll_entries']} + {gui['initializeAll_entries']} groups by hand, {len(p['group_getters_not_in_initializeAll'])} groups are special cases",
         "Share of hub commits that are other features' work",
         f"{act['feature_share']:.0%} ({act['feature_work']} of {act['commits']}, finished reset/import series excluded)", "near 0 for migrated groups",
         "Round-trip test per group (store -> import -> equal; reset -> defaults); stored key names unchanged"),
        ("R1.2", "#1", "Inject only the settings group a class needs",
         "Interface Segregation: narrow constructor parameters (extend the logic layer's convention to the GUI)", "2",
         f"{c['files']} consumers: {c['read_0_groups']} read no group (pass-through), {c['read_1_or_2_groups']} read 1-2; "
         f"GUI: {gui_inj.get('whole object only', 0)} files take the whole object vs {gui_inj.get('group only', 0)} a group; "
         f"logic: {logic_inj.get('whole object only', 0)} vs {logic_inj.get('group only', 0)}",
         "Consumers that receive the whole object but read <= 2 groups", f"{c['read_0_groups'] + c['read_1_or_2_groups']} of {c['files']}",
         f"only composition roots ({c['read_6_or_more_groups']} files read >= 6 groups)",
         "ArchUnit rule (freeze) on new whole-object dependencies; existing unit tests of the touched classes"),
        ("R1.3", "#1", "Compose GUI and CLI preferences by delegation",
         "Replace Inheritance with Delegation", "2",
         f"JabRefGuiPreferences extends JabRefCliPreferences ({gui['lines']:,} lines); {act['also_change_gui_hub_share']:.0%} of CLI-hub commits "
         f"({act['also_change_gui_hub']} of {act['commits']}, series excluded) also change the GUI hub",
         "Commits that change both hubs", f"{act['also_change_gui_hub_share']:.0%} of CLI-hub commits", "only commits to the shared store infrastructure",
         "Depends on R1.1"),
        ("R2.1", "#2", "Run the pull use case in the logic layer",
         "Introduce Application Service method GitSyncService.pull(...) using the existing GitConflictResolverStrategy port", "1",
         f"pull protocol assembled in {g['pull_protocol_call_sites']} UI places; {g['ui_imports_from_logic_git_subpackages_total']} imports of Git internals in gui.git; "
         f"CliGitConflictResolverStrategy used by {g['cli_conflict_strategy_users']} classes",
         "Places that assemble the pull protocol", str(g["pull_protocol_call_sites"]), "1 (in jablib)",
         "Service-level tests of pull with a stub strategy (up to date, fast-forward, merge, conflicts, cancel)"),
        ("R2.2", "#2", "Translate Git failures in one place",
         "Extract Class (GitFailure / one presenter for dialogs and notifications)", "2",
         f"{g['ui_error_handlers_total']} error handlers for Git failures in gui.git (GitPullAction and GitPushAction dispatch on exception type, "
         "GitAutoSync shows the raw message)",
         "Places that turn a Git failure into a user message", str(g["ui_error_handlers_total"]), "1 mapping, shown as dialog or notification",
         "Unit test of the mapping per exception type"),
        ("R2.3", "#2", "Share the action preconditions by composition",
         "Extract Method / helper object (no new base class)", "3",
         f"the 'No library open' check is written {g['ui_no_library_checks_total']} times in {g['ui_classes_with_no_library_check']} gui.git classes; "
         "pull and push also repeat the file-path check and the status view-model set-up",
         "Copies of the precondition check", str(g["ui_no_library_checks_total"]), "1", "Existing action behaviour; small"),
        ("R2.4", "#2", "Guard the boundary with an architecture rule",
         "ArchUnit rule: gui.git may use the logic.git facade, not its internal packages", "lasting cause (prevents the pattern from returning)",
         f"project already has {len(g['architecture_tests'])} ArchUnit test classes with layer rules; the rule would flag "
         f"{g['r24_rule_violations_total']} imports in {len(g['r24_rule_violations_by_file'])} files today (the pull flows)",
         "gui.git imports of logic.git.merge / logic.git.io", str(g["r24_rule_violations_total"]), "0",
         "Depends on R2.1"),
        ("R3.1", "#3", "Hand over ownership of each orphaned feature",
         "Process: named maintainer + CODEOWNERS entry for review routing", "2",
         f"no CODEOWNERS file; {o['inactive_owner_files_in_features']} of the {o['inactive_owner_files_total']} inactive-owner files (Stage 2.3) are in these features; "
         "walkthrough has a maintainer batch since 2026-09, jabls has none",
         "Orphaned features with a named active maintainer", "0 of 4", "4 of 4 (walkthrough, welcome tab, jabls, CAYW picker GUI); inactive-owner files fall as the new owners work on the code (re-check with the Stage 2.3 script)",
         "None (process change)"),
        ("R3.2", "#3", "Encode the absent author's knowledge: characterisation tests and a developer how-to",
         "Characterisation tests (pin current behaviour) + docs/code-howtos page", "3",
         f"jabls: {jabls['with_name_matched_test']} of {jabls['classes']} classes have a name-matched test, untested Cognitive {jabls['cognitive_in_untested_classes']} of {jabls['cognitive_total']}; "
         f"walkthrough: {walk['with_name_matched_test']} of {walk['classes']}, untested Cognitive {walk['cognitive_in_untested_classes']} of {walk['cognitive_total']}",
         "Cognitive Complexity in classes without a name-matched test (jabls)", f"{jabls['cognitive_in_untested_classes']} of {jabls['cognitive_total']}",
         "the top 5 untested classes covered; measured coverage in 3.3", "Is itself the safety net for later changes"),
        ("R3.3", "#3", "Remove the PanelStep / TooltipStep clone",
         "Extract shared step options (composition, records cannot inherit) + generic builder", "4",
         f"{len(o['walkthrough_clones'])} clones, {o['walkthrough_clone_lines_per_file']} lines in each of the two files",
         "CPD duplicated lines in the walkthrough", str(2 * o["walkthrough_clone_lines_per_file"]), "0",
         "Existing walkthrough tests + builder tests"),
        ("R3.4", "#3", "Make large feature contributions hand-over-ready",
         "Process: PR checklist for new features (developer how-to, tests for core classes, a co-reviewer who stays)", "1",
         "PR template asks for JUnit tests only 'if applicable' and for no developer documentation or co-owner",
         "Features merged with a how-to page and a second active reviewer", "1 of 4 examined has a how-to (walkthrough); 0 have a second owner",
         "all features merged after the rule",
         "None (process change)"),
    ]
    cols = ["id", "issue", "refactoring", "technique", "removes_root_cause", "measured_scope", "success_metric", "baseline", "target", "safety_net_or_dependency"]
    df = pd.DataFrame(rows, columns=cols)
    df.to_csv(OUT / "refactoring_catalog.csv", index=False)
    return df


def main() -> None:
    p, g, o = preferences(), git(), orphaned()
    cat = catalog(p, g, o)
    (OUT / "refactoring_scope.json").write_text(json.dumps({"issue1_preferences": p, "issue2_git": g, "issue3_orphaned": o},
                                                           indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    print(json.dumps({"issue1": p, "issue2": g}, indent=1, default=str)[:6000])
    print(json.dumps({k: v for k, v in o.items() if k != "developer_howtos"}, indent=1, default=str)[:3000])
    print(cat[["id", "measured_scope", "baseline"]].to_string(index=False))


if __name__ == "__main__":
    main()
