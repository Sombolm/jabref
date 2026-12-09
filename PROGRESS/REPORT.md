<div class="cover">
<div class="cover-hero">
<div class="cover-title">JabRef Maintainability Audit</div>
<div class="cover-authors">Miłosz Sobol, Adam Bednarek</div>
</div>
<p class="cover-purpose">This document's purpose is to assess the maintainability of JabRef by combining static code analysis, code smell detection and an analysis of the project's Git history, to identify the critical maintainability bottlenecks, explain their root causes and propose a prioritised refactoring plan.</p>
</div>

<!-- toc:begin -->
<div class="toc">
<div class="toc-title">Contents</div>
<a class="toc-1" href="#1-executive-summary"><span class="n">1</span><span class="t">Executive summary</span><span class="p">2</span></a>
<a class="toc-1" href="#2-methodology-and-setup"><span class="n">2</span><span class="t">Methodology and setup</span><span class="p">3</span></a>
<a class="toc-2" href="#21-scope"><span class="n">2.1</span><span class="t">Scope</span><span class="p">3</span></a>
<a class="toc-2" href="#22-toolchain-and-configuration"><span class="n">2.2</span><span class="t">Toolchain and configuration</span><span class="p">4</span></a>
<a class="toc-2" href="#23-data-rules"><span class="n">2.3</span><span class="t">Data rules</span><span class="p">4</span></a>
<a class="toc-2" href="#24-limitations"><span class="n">2.4</span><span class="t">Limitations</span><span class="p">4</span></a>
<a class="toc-1" href="#3-results-of-the-analysis"><span class="n">3</span><span class="t">Results of the analysis</span><span class="p">6</span></a>
<a class="toc-2" href="#31-static-metrics-and-code-smells-tasks-11-12"><span class="n">3.1</span><span class="t">Static metrics and code smells (Tasks 1.1, 1.2)</span><span class="p">6</span></a>
<a class="toc-2" href="#32-hotspots-complexity-and-change-frequency-task-21"><span class="n">3.2</span><span class="t">Hotspots: complexity and change frequency (Task 2.1)</span><span class="p">7</span></a>
<a class="toc-2" href="#33-logical-coupling-task-22"><span class="n">3.3</span><span class="t">Logical coupling (Task 2.2)</span><span class="p">8</span></a>
<a class="toc-2" href="#34-knowledge-loss-task-23"><span class="n">3.4</span><span class="t">Knowledge loss (Task 2.3)</span><span class="p">9</span></a>
<a class="toc-2" href="#35-test-coverage-task-33-input"><span class="n">3.5</span><span class="t">Test coverage (Task 3.3 input)</span><span class="p">10</span></a>
<a class="toc-2" href="#36-from-signals-to-issues-selection-for-stage-3"><span class="n">3.6</span><span class="t">From signals to issues (selection for Stage 3)</span><span class="p">10</span></a>
<a class="toc-1" href="#4-diagnostic-cards"><span class="n">4</span><span class="t">Diagnostic cards</span><span class="p">11</span></a>
<a class="toc-2" href="#41-issue-1-preferences-subsystem-cost-of-change"><span class="n">4.1</span><span class="t">Issue #1: Preferences subsystem (cost of change)</span><span class="p">11</span></a>
<a class="toc-2" href="#42-issue-2-git-integration-hidden-coupling"><span class="n">4.2</span><span class="t">Issue #2: Git integration (hidden coupling)</span><span class="p">13</span></a>
<a class="toc-2" href="#43-issue-3-orphaned-features-knowledge-loss"><span class="n">4.3</span><span class="t">Issue #3: Orphaned features (knowledge loss)</span><span class="p">15</span></a>
<a class="toc-2" href="#44-other-findings"><span class="n">4.4</span><span class="t">Other findings</span><span class="p">16</span></a>
<a class="toc-1" href="#5-prioritised-roadmap"><span class="n">5</span><span class="t">Prioritised roadmap</span><span class="p">18</span></a>
<a class="toc-2" href="#51-method"><span class="n">5.1</span><span class="t">Method</span><span class="p">18</span></a>
<a class="toc-2" href="#52-result"><span class="n">5.2</span><span class="t">Result</span><span class="p">18</span></a>
<a class="toc-2" href="#53-roadmap-in-waves"><span class="n">5.3</span><span class="t">Roadmap in waves</span><span class="p">19</span></a>
<a class="toc-1" href="#appendix-a-artifacts-and-reproduction"><span class="n">A</span><span class="t">Artifacts and reproduction</span><span class="p">21</span></a>
</div>
<!-- toc:end -->

## <span class="num">1</span> Executive summary

<p class="table-caption" id="tab-1" data-title="Maintainability scores by area"><strong>Table 1.</strong> Maintainability of JabRef by area, scored from 1 (poor) to 5 (very good). The scores are suggestions of an AI assistant (Claude), based on the measurements in <a href="#3-results-of-the-analysis">section 3</a> and <a href="#4-diagnostic-cards">section 4</a>.</p>

| Area | Score | Main reason |
| :--- | :---: | :--- |
| Size and modularity | 4 | Clear split into modules; layer rules are checked by tests |
| Complexity | 3 | Most files are simple; complexity sits in a few hotspots and old parsers |
| Code smells and duplication | 3 | Little duplication; large classes are concentrated in a few central places |
| Coupling and architecture | 2 | One preferences object reaches most of the code; the Git UI bypasses its service |
| Change and knowledge | 3 | Many active contributors; a few features depend on one inactive author |
| Tests | 3 | Logic well covered, user interface much less; coverage is not tracked |

We estimate the maintainability of JabRef as **3 out of 5 (adequate)**. Most of the code is simple and stable, has little duplication, and the logic layer is well tested. The debt is concentrated in a small part of the code, since only about 5% of the files are both complex and changed often. For each of the three risks we analysed, cost of change, hidden coupling and knowledge loss, we selected the most critical issue; [section 4](#4-diagnostic-cards) analyses them in detail.

The rating weighs the area scores in [Table 1](#tab-1) against how the debt is distributed. A rating of 4 would require code in which changes stay local; each of the three issues makes future changes costly or risky. A rating of 2 would correspond to debt spread across the code base; the measured debt sits in about 5% of the files. The code base also contains building blocks for the fixes (a registry for preference bindings, an interface for resolving Git conflicts, automated architecture tests), and 135 of the 360 contributors of the last 24 months were active in the last six months.

[Section 5](#5-prioritised-roadmap) sets out the order in which we recommend fixing the three issues.

## <span class="num">2</span> Methodology and setup

<div class="terms">
<div class="terms-title">Terms used throughout</div>

- **Production code**: the 2,291 Java files under `*/src/main/java`, without `module-info.java` and `package-info.java`.
- **Commits**: non-merge commits by humans in the 24-month window. Bot commits are excluded and author aliases merged. *Non-bulk* additionally excludes the 57 commits that touch more than 30 Java files (formatter runs, the 2025 module split).
- **Hotspot**: a file that is both complex (Cognitive Complexity) and frequently changed (commits), ranked by the score M1 ([section 2.3](#23-data-rules)).
- **Hidden coupling**: two files that change together in more than 70% of the commits of at least one of them (at least 5 shared commits) without a direct static dependency.
- **Orphaned feature**: a feature whose files are owned (≥ 80% of the history) by one author who has been inactive for more than 6 months (no commit since 2026-05-20).
- **Coverage**: line coverage by the default unit-test task, measured with JaCoCo ([section 2.2](#22-toolchain-and-configuration)).
- **Evidence labels** on root causes: <span class="ev ev-strong">strong</span> measured over all relevant commits or code; <span class="ev ev-moderate">moderate</span> inferred from several indicators or a small sample; <span class="ev ev-hypothesis">hypothesis</span> plausible and unverified.

</div>

### <span class="num">2.1</span> Scope

<p class="table-caption" id="tab-2" data-title="Audited code base"><strong>Table 2.</strong> Scope of the audit, with the repository, baseline commit, analysed history and size of the code base.</p>

| Item | Value |
| :--- | :--- |
| Repository | `https://github.com/JabRef/jabref` (fork `https://github.com/Sombolm/jabref`, branch `main`) |
| Baseline commit | `454ee663981cf6c51b5fc3f190fb0ed0fcdf799b`, 2026-11-18. The audit commits change only `PROGRESS/`, `CLAUDE.md`, `GEMINI.md`, `.gitignore` and editor settings; the code is identical to the baseline |
| History window | 2024-11-18 → 2026-11-18: 4,330 non-merge commits, of which 1,352 by bots (excluded) → **2,978 human commits** by 360 authors |
| Repository size (`scc`) | 4,073 files, 446,248 SLOC; Java 3,289 files, 321,742 SLOC (72%) |
| Production code | 2,291 Java files (2,311 with module and package descriptors), 208,262 SLOC, 7 Gradle modules (`jablib`, `jabgui`, `jabsrv`, `jabkit`, `jabls`, …) |
| Test code | 966 files, 112,603 SLOC (0.54 test SLOC per production SLOC) |

### <span class="num">2.2</span> Toolchain and configuration

<p class="table-caption" id="tab-3" data-title="Toolchain and configuration"><strong>Table 3.</strong> Tools used in each analysis category, with their versions and configuration.</p>

| Category | Tool | Configuration |
| :--- | :--- | :--- |
| Size | `scc` 4.1.0 | Whole repository; per-file Java export |
| Complexity | PMD 7.29.0 | `pmd-metrics-ruleset.xml`: Cyclomatic and Cognitive Complexity at report level 1 (every method). Smell threshold for Cognitive Complexity: 15 (PMD default) |
| Dependencies and coupling | CK 0.7.0 | Class level: LOC, WMC, DIT, CBO, LCOM*, RFC, fan-in / fan-out. `jablib-examples` (3 files) excluded: parser crash |
| Smells and duplication | PMD 7.29.0 + CPD | `pmd-smells-ruleset.xml`: 18 design and dead-code rules with PMD default thresholds (e.g. `GodClass` after Marinescu, `CouplingBetweenObjects` > 20, `NcssCount` for Long Method). CPD: minimum 100 tokens |
| Derived smells | Python on the data above | Shotgun Surgery: commits ≥ 10, ≥ 87 co-change partners (P90), and cross-module share ≥ 50% or fan-in ≥ 4. Feature Envy: ≥ 4 distinct foreign fields from ≤ 3 objects (from PMD `LawOfDemeter` positions) |
| Evolution | PyDriller 2.12 + `git log -M --follow` | Churn, ownership, Bus Factor, temporal coupling; renames followed for whole-history ownership |
| Test coverage (3.3) | JaCoCo 0.8.14 | Added by a Gradle init script (`stage3/jacoco-init.gradle`) because JabRef's own set-up is switched off; default `test` task of `jablib`, `jabgui`, `jabls` |
| Analysis and charts | Python 3 (pandas, matplotlib), Mermaid | Every threshold is in a script (`PARAMS` in `stage2/analyze_stage2.py`); every decision is logged in `stage2/stage2_decisions.json` |

### <span class="num">2.3</span> Data rules

- **Bots excluded** (Dependabot 1,170 commits, Renovate 167, GitHub Actions and other `[bot]` accounts). They only change version numbers. One logical-coupling pair turned out to be Renovate rewriting two scripts' headers; it disappeared.
- **Author aliases merged** on the same GitHub login or the same full name (46 people use several e-mail addresses). JabRef has no `.mailmap`.
- **Bulk commits ignored for coupling and ownership**: 57 commits that touch more than 30 Java files make up 7,908 of the 14,447 Java file changes. They change many files for one mechanical reason.
- **Hotspot score M1** = (0.5·n(Cognitive sum) + 0.3·n(SLOC) + 0.2·n(CBO)) × n(commits) × 100, with n(x) = log(1+x) / log(1+max). Robustness check against 5 alternative definitions (equal weights, 12-month window, raw Cognitive × commits, SLOC × commits, percentile product): a file is robust if it is in the top 10 of at least 5 of the 6.
- **Only causes active at the baseline are reported**; history serves as their evidence. A finished series of 29 per-group reset/import fixes to the preferences hub, which the project ended on 2026-06-30 (#16101), is excluded from the churn evidence; without it the top 5 hotspots are the same files.

### <span class="num">2.4</span> Limitations

- **Root causes are probable.** Each carries an evidence label; process causes rest on commit data alone.
- **Coverage counts unit tests only.** The tagged suites that need network or a database are not run; covered means executed by a test. One test (`LocalizationConsistencyTest`) was excluded because it deadlocked on the audit machine; 12 failing tests lie outside the code the refactorings change.
- **Feature Envy and Shotgun Surgery are derived detectors** built from the data of the toolchain with the detection strategies of Lanza & Marinescu.
- **CK fan-in is per module** and misses references through interfaces from other modules.
- **Prioritisation scores are ordinal.** Cost is measured in files and pull requests; impact is judged against written rules ([section 5.1](#51-method)).

## <span class="num">3</span> Results of the analysis

### <span class="num">3.1</span> Static metrics and code smells (Tasks 1.1, 1.2)

<figure id="fig-1" data-title="Code smells by rule and module; files with the most findings">

![Code smell distribution](./charts/02_code_smell_distribution.png)

<figcaption><strong>Figure 1.</strong> Code smells in production code. A: PMD findings per rule, stacked by module, and the two derived detectors (hatched). B: the 12 files with the most findings.</figcaption>
</figure>

- **3,007 PMD findings** ([Figure 1A](#fig-1)). The largest rule, `LawOfDemeter` (896), is mostly static look-ups (342) and call chains (192); only 341 are accesses to another object's fields. Feature Envy comes from the derived detector: 7 methods, 5 of them true positives, all outside the hotspots.
- **God Class / Blob: 108** files; **Long Method** (`NcssCount`): 46 methods and constructors; **Duplicated Code**: 28 clone groups, two of them between `PanelStep` and `TooltipStep` (52 and 44 lines, [issue #3](#43-issue-3-orphaned-features-knowledge-loss)); **Shotgun Surgery** (hatched in [Figure 1A](#fig-1)): 15 files, 5 of them in the preferences subsystem ([issue #1](#41-issue-1-preferences-subsystem-cost-of-change)).
- **Complexity is concentrated in parsing and formatting.** The highest Cognitive Complexity per file: `MedlineImporter` 504, `BracketedPattern` 375, `RisImporter` 304 (in a single method), `BibtexParser` 296. The most coupled classes: `JabRefCliPreferences` (CBO 104), `LibraryTab` (102), `MainMenu` (89).

<figure id="fig-2" data-title="Modules compared: size, smell density, coupling">

![Module comparison](./charts/04_module_health_overview.png)

<figcaption><strong>Figure 2.</strong> Modules compared: size, PMD findings per 1,000 SLOC with God classes, and mean coupling. <code>jablib</code> has the most God classes (74), the small <code>jabkit</code> the highest density; <code>jabgui</code> classes are the most coupled.</figcaption>
</figure>

### <span class="num">3.2</span> Hotspots: complexity and change frequency (Task 2.1)

<figure id="fig-3" data-title="Hotspot matrix: complexity and change frequency">

![Hotspot matrix](./charts/01_hotspot_matrix.png)

<figcaption><strong>Figure 3.</strong> Hotspot matrix of the 2,291 production files (log scales, 90th-percentile quadrants). 116 files are hotspots, 120 latent debt, 166 change often without being complex, 1,889 are stable and simple.</figcaption>
</figure>

<p class="table-caption" id="tab-4" data-title="Top 5 hotspots"><strong>Table 4.</strong> The five most critical hotspots of JabRef, ranked by the hotspot score M1. All five lie in the hotspot quadrant of <a href="#fig-3">Figure 3</a> and stay in the top 10 under alternative score definitions.</p>

| Rank | File | Module | Commits | Authors | SLOC | Cognitive sum | CBO | Top 10 in k of 6 definitions |
| :---: | :--- | :---: | ---: | ---: | ---: | ---: | ---: | :---: |
| 1 | `JabRefCliPreferences` | `jablib` | 119 | 45 | 2,246 | 218 | 104 | 6/6 |
| 2 | `LibraryTab` | `jabgui` | 65 | 19 | 1,217 | 137 | 102 | 6/6 |
| 3 | `JabRefGuiPreferences` | `jabgui` | 69 | 33 | 1,130 | 118 | 46 | 6/6 |
| 4 | `JabRefFrame` | `jabgui` | 63 | 31 | 833 | 114 | 78 | 6/6 |
| 5 | `CitationRelationsTab` | `jabgui` | 53 | 31 | 911 | 96 | 71 | 5/6 |

- The top 5 ([Table 4](#tab-4)) are at or above the 98th percentile for commits, authors, SLOC, WMC, CBO and Cognitive sum. Except `LibraryTab` (58 dependents) they have a fan-in of 1–2: features land *in* them.
- The runner-up `ImportHandler` (#6, robust 6/6, a method with Cognitive Complexity 72) and the latent debt in legacy parsers (`RTFChars`, `LayoutEntry`, `BstNameFormatter`) are noted in [section 4.4](#44-other-findings).

### <span class="num">3.3</span> Logical coupling (Task 2.2)

<figure id="fig-4" data-title="Co-change pairs above 70% confidence">

![Coupling pairs](./charts/08_coupling_pairs.png)

<figcaption><strong>Figure 4.</strong> All 21 production pairs with more than 70% co-change and at least 5 shared commits, with confidence in both directions. 10 have no direct static dependency (hidden coupling).</figcaption>
</figure>

- **Funnel:** 24,979 co-changed pairs → 303 with ≥ 5 shared commits → 50 above 70% → 26 production pairs → 21 without build manifests → **10 without a direct dependency** ([Figure 4](#fig-4)). A threshold grid confirmed the setting is stable (> 80% leaves 1 pair; > 60% adds 9 weaker ones).
- **6 of the 10 pairs are the Git integration** (`GitPullAction`, `GitPushAction`, `GitHandler`, `GitStatusChecker`, `GitRevisionLocator`), 4 of them across the `jabgui` ↔ `jablib` boundary. Each pair is linked through an intermediary class, which carries the hidden contract. [Issue #2](#42-issue-2-git-integration-hidden-coupling).

### <span class="num">3.4</span> Knowledge loss (Task 2.3)

<figure id="fig-5" data-title="Knowledge-loss funnel and Bus Factor 1 packages">

![Knowledge loss](./charts/09_knowledge_loss.png)

<figcaption><strong>Figure 5.</strong> Left: file-level funnel to the 9 complex files whose only knowledgeable author has been inactive for more than 6 months. Right: the 28 packages with component Bus Factor 1.</figcaption>
</figure>

- **Funnel:** 2,291 files → 604 with ≥ 100 SLOC → 558 complex → 146 with one author ≥ 80% of the commits → 63 confirmed over the whole history (renames followed) → **9 with that owner inactive** ([Figure 5](#fig-5), left).
- **7 of the 9 files belong to two features**: the guided walkthrough and welcome tab (one author, last commit 2025-10-20) and the language server `jabls` (one author, last commit 2026-03-10). At package level the same two features give 6 of the 28 packages with Bus Factor 1 ([Figure 5](#fig-5), right). [Issue #3](#43-issue-3-orphaned-features-knowledge-loss).
- **Bus Factor 1 with an active owner** is a future risk: e.g. the OpenOffice integration (`gui.openoffice`, `logic.openoffice.style`), where one or two people own UI and logic.

### <span class="num">3.5</span> Test coverage (Task 3.3 input)

<figure id="fig-6" data-title="Coverage of the issue areas and of the refactored code">

![Coverage and risk](./charts/13_coverage_risk.png)

<figcaption><strong>Figure 6.</strong> A: line coverage of the code behind the three issues, against the module averages. B: coverage of the classes each refactoring changes; it sets the risk score of <a href="#5-prioritised-roadmap">section 5</a>.</figcaption>
</figure>

- `jablib` 64.5% (12,486 tests), `jabgui` 41.0% (2,116 tests), `jabls` 5.8% (3 tests).
- **Each issue is weakest where the change has to happen** ([Figure 6A](#fig-6)). Git logic 78% but Git UI 26% (`GitPullAction` 0%); preferences hubs 19%; walkthrough 17%, welcome tab 11%, `jabls` 6%.

### <span class="num">3.6</span> From signals to issues (selection for Stage 3)

<figure id="fig-7" data-title="Evidence matrix: candidate areas and Stage 2 signals">

![Evidence matrix](./charts/10_stage3_evidence_matrix.png)

<figcaption><strong>Figure 7.</strong> Nine candidate areas against the five Stage 2 signals (hotspot, change coupling, design smell, knowledge loss, duplication).</figcaption>
</figure>

The three issues of [section 4](#4-diagnostic-cards) were chosen from the nine candidate areas of [Figure 7](#fig-7) with three rules: at least two independent Stage 2 signals each; together they cover all three Stage 2 analyses; within each risk type, the strongest case by evidence, then by change frequency. The other hotspots (`LibraryTab`, `JabRefFrame`, `CitationRelationsTab`) share the symptoms of [issue #1](#41-issue-1-preferences-subsystem-cost-of-change); whether they share its cause was tested separately ([section 4.4](#44-other-findings)).

