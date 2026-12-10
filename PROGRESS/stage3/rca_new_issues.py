"""Stage 3.1 (re-run with sourced methods): evidence for the two issues that entered the top 3 after the re-run.

Issue #2  OpenOffice integration   three citation engines side by side, copied reference-mark code, document access
                                   without a test seam, the layered core whose only author has left
Issue #3  Main window              JabRefGUI, LibraryTab, JabRefFrame: what makes them change, who depends on them

Issue #1 (preferences) keeps its evidence from rca_evidence.py; its numbers come from the same history.
Basis: human non-bulk commits (<= 30 Java files) of the 24-month window, the baseline source tree, Stage 1 / 2 data.

Outputs (PROGRESS/stage3/):
    rca_issue2_openoffice_parts.csv    the parts of the OpenOffice integration: size, coverage, changes, authors left
    rca_issue2_style_checks.csv        every check of the citation-style type in production code
    rca_issue3_main_window.csv         change pattern of the three main-window classes
    rca_issue3_librarytab_consumers.csv every file that uses LibraryTab and the LibraryTab methods it calls
    rca_refactoring_risk.csv           per refactoring: line coverage of the code it changes and the risk band
    rca_new_issues.json                all headline numbers

Run from the repository root:  .venv/Scripts/python PROGRESS/stage3/rca_new_issues.py
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rca_evidence as R  # noqa: E402

REPO, STAGE1, STAGE2, OUT, BASE, BULK = R.REPO, R.STAGE1, R.STAGE2, R.OUT, R.BASE, R.BULK

OO = r"/openoffice/|/oocsltext/"
OO_PARTS = {  # path patterns inside the OpenOffice integration
    "Layered core (model, backend, frontend, actions, JStyle)": r"/model/openoffice/|/logic/openoffice/(backend|frontend|action|style)/",
    "CSL and BST engines": r"/logic/openoffice/(?:oocsltext|bst)/",
    "GUI (panel, dialogs, OOBibBase)": r"/gui/openoffice/",
}
STYLE_CHECK = re.compile(r"instanceof (JStyle|CitationStyle|BstStyle)\b|case (JStyle|CitationStyle|BstStyle)\b")
MAIN_WINDOW = {
    "JabRefGUI": "jabgui/src/main/java/org/jabref/gui/JabRefGUI.java",
    "LibraryTab": "jabgui/src/main/java/org/jabref/gui/LibraryTab.java",
    "JabRefFrame": "jabgui/src/main/java/org/jabref/gui/frame/JabRefFrame.java",
}
BST_COMMITS = {"8a1ec40c73": "Support BST styles in LibreOffice (#16315)",
               "9d87d95220": "Improve BST integration (#16678)"}


def production_files() -> list[str]:
    out = R.git("ls-tree", "-r", "--name-only", BASE)
    return [f for f in out.splitlines() if re.match(r"jab\w+/src/main/java/.*\.java$", f)]


def source(path: str) -> str:
    return R.git("show", f"{BASE}:{path}")


def coverage(cov: pd.DataFrame, files) -> tuple[float, int]:
    c = cov[cov.file.isin(set(files))]
    tot = c.LINE_COVERED.sum() + c.LINE_MISSED.sum()
    return (round(100 * c.LINE_COVERED.sum() / tot, 1) if tot else float("nan")), int(tot)


# ----------------------------------------------------------------------------------------------------------------
def issue2(cf: pd.DataFrame, prod: list[str], cov: pd.DataFrame, kl: pd.DataFrame, hs: pd.DataFrame) -> dict:
    files = [f for f in prod if re.search(OO, f)]
    srcs = {f: source(f) for f in files}
    k = kl.set_index("file_path")

    # parts
    rows = []
    for name, rx in OO_PARTS.items():
        fs = [f for f in files if re.search(rx, f)]
        x = cf[cf.file_path.isin(fs)]
        left = [f for f in fs if f in k.index and bool(k.at[f, "c_bus_factor_1"]) and bool(k.at[f, "c_author_left"])]
        rows.append({"part": name, "files": len(fs), "loc": int(k.loc[k.index.intersection(fs), "loc"].sum()),
                     "line_coverage_pct": coverage(cov, fs)[0], "commits_24m": x.commit_hash.nunique(),
                     "people_24m": x.author_email.nunique(), "files_only_author_left": len(left)})
    parts = pd.DataFrame(rows)
    parts.to_csv(OUT / "rca_issue2_openoffice_parts.csv", index=False)

    # citation-style type checks in all production code (equals() of the style classes excluded)
    checks = []
    for f in prod:
        s = srcs.get(f) or (source(f) if ("openoffice" in f or "Style" in f or "Preferences" in f) else "")
        for i, line in enumerate(s.splitlines(), 1):
            if STYLE_CHECK.search(line) and "boolean equals" not in s.splitlines()[max(0, i - 3)] and "(o instanceof" not in line and "(object instanceof" not in line:
                checks.append({"file": f, "line": i, "code": line.strip()[:120]})
    checks = pd.DataFrame(checks)
    checks.to_csv(OUT / "rca_issue2_style_checks.csv", index=False)

    # document access: files that import the LibreOffice API (UNO), and their coverage
    uno = [f for f in files if "com.sun.star" in srcs[f]]
    no_uno = [f for f in files if f not in uno]
    uno_all = [f for f in prod if f not in srcs and "openoffice" not in f and "com.sun.star" in (source(f) if "office" in f.lower() else "")]

    # copied reference-mark code (6-line duplicated blocks of Stage 1)
    b = pd.read_csv(STAGE1 / "sig_duplication_blocks.csv")
    b["name"] = b.file_path.str.split("/").str[-1].str.removesuffix(".java")
    csl = set(b[b.name == "CSLReferenceMarkManager"].block_id)
    bst = set(b[b.name == "BSTReferenceMarkManager"].block_id)
    shared_blocks = csl & bst
    dup = pd.read_csv(STAGE1 / "sig_duplication_files.csv").set_index("file_path")
    mgr = [f for f in files if f.endswith(("CSLReferenceMarkManager.java", "BSTReferenceMarkManager.java"))]

    # adding the third engine (BST): which existing files had to change
    bst_change = {}
    for h, title in BST_COMMITS.items():
        st = [l.split("\t") for l in R.git("show", "--name-status", "--format=", h).splitlines() if "src/main/java" in l]
        bst_change[h] = {"title": title, "date": R.git("show", "-s", "--format=%ad", "--date=short", h).strip(),
                         "added": sum(1 for s in st if s[0] == "A"),
                         "modified_existing": [s[-1].split("/org/jabref/")[-1] for s in st if s[0] != "A"]}

    # engines: when each arrived
    first = {n: R.git("log", BASE, "--follow", "--diff-filter=A", "--format=%ad %an", "--date=short", "--", p).splitlines()[-1]
             for n, p in {"JStyle": "jablib/src/main/java/org/jabref/logic/openoffice/style/JStyle.java",
                          "layered core (Backend52)": "jablib/src/main/java/org/jabref/logic/openoffice/backend/Backend52.java",
                          "CSL": "jablib/src/main/java/org/jabref/logic/openoffice/oocsltext/CSLCitationOOAdapter.java",
                          "BST": "jablib/src/main/java/org/jabref/logic/openoffice/oocsltext/BSTCitationOOAdapter.java"}.items()}

    # common style interface
    oostyle = source("jablib/src/main/java/org/jabref/logic/openoffice/style/OOStyle.java")
    oostyle_methods = re.findall(r"^\s+\w[\w<>]*\s+(\w+)\(\);", oostyle, re.M)

    # static symptoms
    h = hs[hs.file_path.isin(files)]
    god = h[h.smell_GodClass > 0].sort_values("loc", ascending=False)
    x = cf[cf.file_path.isin(files)]
    k_oo = kl[kl.file_path.isin(files)]
    left = k_oo[k_oo.c_bus_factor_1 & k_oo.c_author_left]
    return {
        "files": len(files), "loc": int(k_oo["loc"].sum()), "commits_24m": x.commit_hash.nunique(),
        "people_24m": x.author_email.nunique(), "line_coverage_pct": coverage(cov, files)[0],
        "god_classes": int(h.smell_GodClass.sum()), "god_class_files": god.file_path.str.split("/").str[-1].tolist(),
        "long_methods": int(h.long_methods.sum()), "complex_files": int((h.max_method_mccabe > 14).sum()),
        "duplicated_lines": int(h.dup_lines_6.sum()), "best_median_rank": float(h.median_rank.min()),
        "files_only_author_left": len(left), "loc_only_author_left": int(left["loc"].sum()),
        "only_author_left_by_author": left.authors.value_counts().to_dict(),
        "parts": parts.to_dict(orient="records"),
        "engines_first_commit": first,
        "oostyle_interface_methods": oostyle_methods,
        "style_type_checks": int(len(checks)), "style_type_check_files": int(checks.file.nunique()) if len(checks) else 0,
        "style_type_checks_by_file": checks.file.str.split("/").str[-1].value_counts().to_dict() if len(checks) else {},
        "uno_files": len(uno), "uno_coverage_pct": coverage(cov, uno)[0], "uno_lines": coverage(cov, uno)[1],
        "non_uno_files": len(no_uno), "non_uno_coverage_pct": coverage(cov, no_uno)[0],
        "uno_files_outside_openoffice": len(uno_all),
        "reference_mark_managers_shared_blocks": len(shared_blocks),
        "reference_mark_managers_duplicated_lines": {f.split("/")[-1]: int(dup.at[f, "duplicated_lines"]) for f in mgr},
        "bst_engine_commits": bst_change,
    }


# ----------------------------------------------------------------------------------------------------------------
def issue3(cf: pd.DataFrame, prod: list[str], cov: pd.DataFrame, kl: pd.DataFrame, hs: pd.DataFrame) -> dict:
    hub = pd.read_csv(OUT / "rca_issue1_hub_commits.csv")
    resolved = tuple(hub[hub.reason.str.startswith("A")].commit.astype(str).unique())
    c = cf[~cf.commit_hash.str.startswith(resolved)]
    hsi, k = hs.set_index("file_path"), kl.set_index("file_path")
    rows = []
    for name, path in MAIN_WINDOW.items():
        hashes = set(c[c.file_path == path].commit_hash)
        co = c[c.commit_hash.isin(hashes) & c.file_path.str.contains("/src/main/java/") & (c.file_path != path)]
        other = co[co.file_path.map(R.package) != R.package(path)]
        kinds = Counter(R.kind(R.subject(hh)) for hh in hashes)
        l0, _ = R.lines_at(path, "2024-11-18")
        l1, _ = R.lines_at(path, "2026-11-18")
        r = hsi.loc[path]
        rows.append({"file": name, "commits_24m": int(r.commits_24m), "non_bulk_commits_24m": len(hashes),
                     "people_24m": int(k.at[path, "maintainers_24m"]),
                     "doa_authors": k.at[path, "authors"],
                     "pct_feature_commits": round(kinds["feature"] / len(hashes) * 100),
                     "pct_fix_commits": round(kinds["fix"] / len(hashes) * 100),
                     "pct_commits_touching_other_packages": round(other.commit_hash.nunique() / len(hashes) * 100),
                     "co_changed_packages": int(other.file_path.map(R.package).nunique()),
                     "lines_2024_11_18": l0, "lines_2026_11_18": l1,
                     "loc": int(r["loc"]), "cyclomatic_sum": int(r.cyclomatic_sum), "cbo": int(r.ck_primary_cbo) if "ck_primary_cbo" in r else None,
                     "static_fan_in": int(r.static_fan_in), "static_fan_out": int(r.static_fan_out),
                     "median_rank": float(r.median_rank), "god_class": bool(r.smell_GodClass > 0),
                     "long_methods": int(r.long_methods),
                     "line_coverage_pct": coverage(cov, [path])[0]})
    mw = pd.DataFrame(rows)
    mw.to_csv(OUT / "rca_issue3_main_window.csv", index=False)

    paths = set(MAIN_WINDOW.values())
    per_commit = c[c.file_path.isin(paths)].groupby("commit_hash").file_path.nunique()

    # JabRefGUI: the composition root
    gui = source(MAIN_WINDOW["JabRefGUI"])
    registrations = len(re.findall(r"Injector\.setModelOrService\(", gui))
    static_services = len(re.findall(r"^    private static (?!final)\w[\w<>]* \w+;", gui, re.M))
    gui_hashes = set(c[c.file_path == MAIN_WINDOW["JabRefGUI"]].commit_hash)
    gui_kinds = Counter(R.kind(R.subject(hh)) for hh in gui_hashes)

    # JabRefFrame: what it holds
    frame = source(MAIN_WINDOW["JabRefFrame"])
    shared_db_lines = sum(1 for l in frame.splitlines() if re.search(r"[Ss]haredDatabase", l))

    # LibraryTab: who uses it and how much of it
    lt = source(MAIN_WINDOW["LibraryTab"])
    methods = sorted(set(re.findall(r"^    public (?:static )?(?:<[^>]+> )?[\w<>\[\], ?]+ (\w+)\(", lt, re.M)) - {"LibraryTab", "toString", "equals", "hashCode"})
    cons = []
    for f in prod:
        if f == MAIN_WINDOW["LibraryTab"]:
            continue
        s = source(f) if ("/gui/" in f or "/jabgui/" in f) else ""
        if not re.search(r"\bLibraryTab\b", s):
            continue
        used = sorted({m for m in methods if re.search(rf"\.{m}\(", s)})
        cons.append({"file": f, "methods_used": len(used), "methods": "; ".join(used)})
    cons = pd.DataFrame(cons).sort_values("methods_used", ascending=False)
    cons.to_csv(OUT / "rca_issue3_librarytab_consumers.csv", index=False)
    return {
        "files": mw.to_dict(orient="records"),
        "commits_touching_2plus": int((per_commit >= 2).sum()), "commits_touching_any": int(len(per_commit)),
        "jabrefgui_injector_registrations": registrations, "jabrefgui_static_service_fields": static_services,
        "jabrefgui_commit_kinds": dict(gui_kinds),
        "jabrefframe_shared_database_lines": shared_db_lines,
        "librarytab_public_methods": len(methods),
        "librarytab_consumers": int(len(cons)),
        "librarytab_methods_used_median": float(cons.methods_used.median()),
        "librarytab_consumers_using_le_3": int((cons.methods_used <= 3).sum()),
        "librarytab_consumers_using_0": int((cons.methods_used == 0).sum()),
        "librarytab_method_popularity": Counter("; ".join(cons.methods).split("; ")).most_common(12),
    }


def refactoring_risk(cov: pd.DataFrame, prod: list[str], cf_all: pd.DataFrame) -> pd.DataFrame:
    """Risk of each refactoring from the unit-test coverage of the code it changes, in the bands of Heitlager et al.
    2007: high below 60%, medium 60-80%, low from 80% or when no production code changes."""
    by_name = lambda *names: [f for f in cov.file if f.endswith(tuple("/" + n for n in names))]
    isp = pd.read_csv(OUT / "rca_issue1_isp_consumers.csv")
    hubs = by_name("JabRefCliPreferences.java", "JabRefGuiPreferences.java")
    uno = [f for f in prod if re.search(OO, f) and "com.sun.star" in source(f)]
    lt = pd.read_csv(OUT / "rca_issue3_librarytab_consumers.csv")
    scope = {
        "R1.1": ("the two central classes", hubs),
        "R1.2": ("files that receive the whole object and read at most 2 groups", list(isp[isp.groups_read <= 2].file)),
        "R1.3": ("the two central classes", hubs),
        "R2.1": ("files that check the style type", list(pd.read_csv(OUT / "rca_issue2_style_checks.csv").file.unique())),
        "R2.2": ("the two reference-mark managers", by_name("CSLReferenceMarkManager.java", "BSTReferenceMarkManager.java")),
        "R2.3": ("files that call the LibreOffice API", uno),
        "R2.4": ("no production code", []),
        "R3.1": ("JabRefGUI", by_name("JabRefGUI.java")),
        "R3.2": ("files that receive the tab and call at most 3 of its methods", list(lt[lt.methods_used <= 3].file)),
        "R3.3": ("JabRefFrame", by_name("JabRefFrame.java")),
    }
    core = [f for f in prod if re.search(list(OO_PARTS.values())[0], f)]
    touched = dict(scope, **{"R2.4": ("the layered core it protects", core)})
    rows = []
    for rid, (what, files) in scope.items():
        pct, lines = coverage(cov, files) if files else (None, 0)
        commits = cf_all[cf_all.file_path.isin(set(touched[rid][1]))].commit_hash.nunique()
        risk = "low" if not files else ("high" if pct < 60 else "medium" if pct < 80 else "low")
        rows.append({"refactoring": rid, "changed_code": what, "files": len(set(files)), "covered_lines_basis": lines,
                     "line_coverage_pct": pct, "risk": risk,
                     "commits_24m_in_that_code": commits})
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "rca_refactoring_risk.csv", index=False)
    return df


def main() -> None:
    cf = pd.read_csv(STAGE1 / "git_commit_files_24m.csv")
    cf = cf[cf.java_files_in_commit <= BULK]
    prod = production_files()
    cov = pd.read_csv(OUT / "coverage_classes.csv")
    kl = pd.read_csv(STAGE2 / "stage2_knowledge_loss_all.csv")
    kl["c_bus_factor_1"] = kl.c_bus_factor_1.fillna(False).astype(bool)
    kl["c_author_left"] = kl.c_author_left.fillna(False).astype(bool)
    hs = pd.read_csv(STAGE2 / "stage2_hotspots_all.csv")
    ev = {"baseline": BASE, "issue2_openoffice": issue2(cf, prod, cov, kl, hs), "issue3_main_window": issue3(cf, prod, cov, kl, hs)}
    ev["refactoring_risk"] = refactoring_risk(cov, prod, pd.read_csv(STAGE1 / "git_commit_files_24m.csv")).to_dict(orient="records")
    # R1.2: consumers that get the preferences object by field injection (a missing group shows only at run time)
    isp = pd.read_csv(OUT / "rca_issue1_isp_consumers.csv")
    inj = {f for f in prod if f.startswith("jabgui/")
           and re.search(r"@Inject\s+(?:private |protected )?(?:Gui|Cli)Preferences\b", source(f))}
    ev["r12_injected_consumers"] = {"all": len(inj), "in_scope_read_le_2": len(inj & set(isp[isp.groups_read <= 2].file))}
    (OUT / "rca_new_issues.json").write_text(json.dumps(ev, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    print(json.dumps(ev, indent=1, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
