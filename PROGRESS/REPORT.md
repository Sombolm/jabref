<div class="cover">
<div class="cover-hero">
<div class="cover-title">JabRef Maintainability Audit</div>
<div class="cover-authors">Miłosz Sobol, Adam Bednarek</div>
</div>
<p class="cover-purpose">This report assesses the maintainability of JabRef by combining static code analysis, code smell detection and an analysis of the project's Git history. It identifies the critical maintainability bottlenecks, explains their root causes and proposes a prioritised refactoring plan.</p>
</div>

<!-- toc:begin -->
<div class="toc">
<div class="toc-title">Contents</div>
<a class="toc-1" href="#glossary"><span class="n"></span><span class="t">Glossary</span><span class="p">1</span></a>
<a class="toc-1" href="#1-executive-summary"><span class="n">1</span><span class="t">Executive summary</span><span class="p">2</span></a>
<a class="toc-1" href="#2-methodology-and-setup"><span class="n">2</span><span class="t">Methodology and setup</span><span class="p">2</span></a>
<a class="toc-1" href="#3-results-of-the-analysis"><span class="n">3</span><span class="t">Results of the analysis</span><span class="p">4</span></a>
<a class="toc-1" href="#4-diagnostic-cards-tasks-31-32"><span class="n">4</span><span class="t">Diagnostic cards (Tasks 3.1, 3.2)</span><span class="p">8</span></a>
<a class="toc-1" href="#5-prioritised-roadmap-task-33"><span class="n">5</span><span class="t">Prioritised roadmap (Task 3.3)</span><span class="p">12</span></a>
<a class="toc-1" href="#appendix-a-artifacts-and-reproduction"><span class="n">A</span><span class="t">Artifacts and reproduction</span><span class="p">15</span></a>
</div>
<!-- toc:end -->

## Glossary

<p class="glossary-intro">Terms this report uses in a narrower sense than usual, or coins for this audit. Standard metrics (LOC, SLOC, Cyclomatic and Cognitive Complexity, DIT, CBO, fan-in) keep their usual meaning and are not listed.</p>

<div class="glossary">

| Term | Meaning |
| :--- | :--- |
| Production code | The Java source files of the application modules, without tests and module descriptors. |
| Commit | A non-merge commit made by a person in the analysed 24-month window; bot commits are excluded and the e-mail aliases of one person count as one author. |
| Bulk commit | A commit that changes many files for one mechanical reason, such as a formatter run or a module split. Left out of the coupling and ownership analyses. |
| Hotspot | A file that is both complex and changed often. |
| Hidden coupling | Two files that usually change together although neither depends on the other directly. |
| Owner | The author of nearly all commits to a file. A file or package with an owner has a Bus Factor of 1. |
| Orphaned feature | A feature whose owner has stopped contributing, so that no active developer knows its code. |
| Core component | A class that many other classes depend on. |
| Preference hubs | `JabRefCliPreferences` and `JabRefGuiPreferences`, the two classes that hold the settings of every feature. |
| Pull protocol | The steps that bring remote Git changes into the open library: merge, conflict resolution, saving and refresh. |
| Evidence label | How well a root cause is supported: <span class="ev ev-strong">strong</span> measured on all relevant data, <span class="ev ev-moderate">moderate</span> inferred from several indicators, <span class="ev ev-hypothesis">hypothesis</span> plausible but unverified. |
| Risk | The risk of a refactoring, measured as how little of the code it changes is covered by unit tests. |
| Success check | A number the audit scripts can measure again to show that a refactoring has removed its cause. |
| Quick win | A refactoring that is cheap, low-risk and of clear value. The other roadmap categories are defined in [section 5.1](#51-method). |
| Wave | A stage of the roadmap; a wave starts once the tests it relies on exist. |

</div>

## <span class="num">1</span> Executive summary

<p class="table-caption" id="tab-1" data-title="Maintainability scores by area"><strong>Table 1.</strong> Maintainability of JabRef by area, from 1 (poor) to 5 (very good), with the measurements of <a href="#3-results-of-the-analysis">section 3</a> and <a href="#4-diagnostic-cards-tasks-31-32">section 4</a> behind each score.</p>

| Area | Score | Main reason |
| :--- | :---: | :--- |
| Size and modularity | 4 | Clear split into modules; most layer rules are checked by tests |
| Complexity | 3 | Most files are simple; complexity sits in a few hotspots and old parsers |
| Code smells and duplication | 3 | Little duplication; large classes are concentrated in a few central places |
| Coupling and architecture | 2 | One preferences object reaches most of the code; the Git UI bypasses its service |
| Change and knowledge | 3 | Many active contributors; four features depend on two inactive authors |
| Tests | 3 | Logic well covered, user interface much less; coverage is not tracked |

We rate the maintainability of JabRef **3 out of 5 (adequate)**. Most of the code is simple and stable, has little duplication, and the logic layer is well tested (64.5% line coverage). The debt is concentrated: 116 of the 2,291 production files (5%) are both complex and changed often. A 4 would require changes that stay local, which the three issues below prevent; a 2 would mean debt spread across the code base. The fixes can build on what is there (a registry for preference bindings, an interface for resolving Git conflicts, architecture tests), and 135 of the 360 contributors of the last 24 months are still active.

<p class="table-caption" id="tab-2" data-title="The three issues and their first steps"><strong>Table 2.</strong> The three most critical issues in priority order (<a href="#52-issues-ranked">section 5.2</a>), what the data shows, and the first step and main fix of the roadmap.</p>

| Priority | Issue | What the data shows | First step → main fix |
| :---: | :--- | :--- | :--- |
| 1 | [#1 Preferences subsystem](#41-issue-1-preferences-subsystem-cost-of-change): cost of change | Hotspots #1 and #3; 91% of their commits are other features' work; 19% covered | Round-trip tests → [R1.1](#r1-1) move each settings group into its feature |
| 2 | [#3 Orphaned features](#43-issue-3-orphaned-features-knowledge-loss): knowledge loss | 4 features whose two authors are inactive; 6–17% covered; no coverage tracking | [R3.1](#r3-1) named owners, [R3.4](#r3-4) PR checklist and coverage in CI → [R3.2](#r3-2) tests |
| 3 | [#2 Git integration](#42-issue-2-git-integration-hidden-coupling): hidden coupling | 6 of the 10 hidden-coupling pairs; pull assembled in 3 UI flows; a cancelled manual pull leaves changes in the library | [R2.4](#r2-4) architecture rule → [R2.1](#r2-1) pull use case in the logic layer |

## <span class="num">2</span> Methodology and setup

Sections 3–5 follow the Stage and Task numbering of the assignment (Tasks 1.1–3.3).

### <span class="num">2.1</span> Scope

The audit covers the public JabRef repository (`github.com/JabRef/jabref`) as it stood on **18 November 2026**, at commit `454ee66`. Every static measurement in this report describes this version of the code, and every root cause is checked against it. 

The repository holds 4,073 files with 446,248 lines of source code (SLOC, counted by `scc`), 72% of them Java. The analysis concentrates on the **production code: 2,291 Java files with 208,262 SLOC**. Almost all of it lies in two of the 7 Gradle modules: `jablib`, the logic and data model, and `jabgui`, the user interface. The tests add 966 files and 112,603 SLOC, about half a line of test code for every line of production code.

The analysis of change frequency, ownership and coupling covers the **two years before that version, from 18 November 2024 to 18 November 2026**. In that period 4,330 commits were made, merges not counted. Bots wrote 1,352 of them and are excluded, which leaves **2,978 commits by 360 people**.

### <span class="num">2.2</span> Toolchain and configuration

We chose one primary tool for each analysis category the assignment requires (size, complexity, dependencies and coupling, code smells and duplication, evolution) and ran all of them ourselves on the analysed version. Two steps were added on top: our own detectors for Feature Envy and Shotgun Surgery, the two required smells that no tool in the chain reports, and a coverage measurement for the risk scores of Task 3.3. Every tool ran with its default settings unless Table 3 says otherwise; the last column lists what we measured with it and every setting we chose or changed. Python scripts combine the outputs and hold all thresholds, so each number in this report can be reproduced ([Appendix A](#appendix-a-artifacts-and-reproduction)).

<p class="table-caption" id="tab-3" data-title="Toolchain and configuration"><strong>Table 3.</strong> The tool used for each analysis category, its version, and what we measured with it and how.</p>

| Category | Tool | Configuration |
| :--- | :--- | :--- |
| Size | `scc` 4.1.0 | Whole repository; per-file Java export |
| Complexity | PMD 7.29.0 | Cyclomatic and Cognitive Complexity for every method; smell threshold for Cognitive Complexity 15 (PMD default) |
| Dependencies and coupling | CK 0.7.0 | Class level: LOC, WMC, DIT, CBO, LCOM*, RFC, fan-in / fan-out; `jablib-examples` (3 files) excluded after a parser crash |
| Smells and duplication | PMD 7.29.0 + CPD | 18 design and dead-code rules with PMD default thresholds (e.g. `GodClass`, `CouplingBetweenObjects` > 20, `NcssCount` for Long Method); CPD minimum 100 tokens |
| Derived smells | Python on the data above | Shotgun Surgery: ≥ 10 commits, ≥ 87 co-change partners (P90), and cross-module share ≥ 50% or fan-in ≥ 4. Feature Envy: ≥ 4 foreign fields from ≤ 3 objects (from PMD `LawOfDemeter` positions) |
| Evolution | PyDriller 2.12 + `git log -M --follow` | Churn, ownership, Bus Factor, temporal coupling; renames followed for whole-history ownership |
| Test coverage | JaCoCo 0.8.14 | Added by a Gradle init script because JabRef's own set-up is switched off; default `test` task of `jablib`, `jabgui`, `jabls` |
| Analysis and charts | Python 3 (pandas, matplotlib) | Every threshold in a script (`PARAMS` in `stage2/analyze_stage2.py`), every decision logged in `stage2/stage2_decisions.json` |

### <span class="num">2.3</span> Data rules

Commits by bots (Dependabot 1,170, Renovate 167 and other `[bot]` accounts) only change version numbers and are excluded. Authors who appear under several e-mail addresses are merged by GitHub login or full name, which affects 46 people. The coupling and ownership analyses also ignore the 57 bulk commits that touch more than 30 Java files at once: each was made for one mechanical reason, such as a formatter run or the 2025 module split, yet together they account for 7,908 of the 14,447 Java file changes.

Hotspots are ranked by the score M1 = (0.5·n(Cognitive sum) + 0.3·n(SLOC) + 0.2·n(CBO)) × n(commits) × 100, where n(x) = log(1+x) / log(1+max). A top file counts as *robust* if it stays in the top 10 under at least 5 of 6 definitions: M1, equal weights, a 12-month window, raw Cognitive × commits, SLOC × commits and a percentile product.

Root causes are reported only if they are still present in the analysed version; the history serves as their evidence. A finished series of 29 per-group reset/import fixes to the preferences hub, which the project ended on 2026-06-30 (#16101), is therefore left out of the churn evidence. Without it the top 5 hotspots are the same files.

### <span class="num">2.4</span> Limitations

The root causes in this report are probable rather than proven: each carries an evidence label, and the process causes rest on commit data alone. Coverage counts unit tests only, because suites that need a network or a database were not run; `LocalizationConsistencyTest` was also excluded after it deadlocked on the audit machine, and the 12 failing tests lie outside the code the refactorings change. Feature Envy and Shotgun Surgery are not reported by the tools directly but derived from their data with the detection strategies of Lanza & Marinescu. CK computes fan-in per module and so misses references through interfaces from other modules. Cost and business impact are judgements, scored against written rules ([section 5.1](#51-method)). The area scores of Table 1 were suggested by an AI assistant (Claude) from the measurements and reviewed by the authors; the overall rating is the authors' own.

## <span class="num">3</span> Results of the analysis

### <span class="num">3.1</span> Static metrics and code smells (Tasks 1.1, 1.2)

<figure id="fig-1" data-title="Code smells by rule and module; files with the most findings">

![Code smell distribution](./charts/report/02_code_smell_distribution.png)

<figcaption><strong>Figure 1.</strong> Code smells in production code. A: PMD findings per rule, stacked by module, and the two derived detectors (hatched). B: the 12 files with the most findings.</figcaption>
</figure>

The median production file has 50 SLOC (90th percentile: 203), and 297 methods in 198 files reach the Cognitive Complexity threshold of 15. The extremes are parsers and formatters: one `RisImporter` method has Cognitive Complexity 304 and one `RTFChars` method Cyclomatic Complexity 148; per file, `MedlineImporter` (504), `BracketedPattern` (375) and `BibtexParser` (296) lead. Inheritance is shallow: the mean DIT is 1.4, only 34 files reach DIT ≥ 4 (maximum 8), and the one inheritance link that matters is `JabRefGuiPreferences extends JabRefCliPreferences` ([issue #1](#41-issue-1-preferences-subsystem-cost-of-change)). Coupling is not: **191 files have CBO > 20**, led by `JabRefCliPreferences` (104), `LibraryTab` (102) and `MainMenu` (89).

PMD reports **3,007 findings** ([Figure 1](#fig-1)). The largest rule, `LawOfDemeter` (896), mostly flags static look-ups and call chains rather than Feature Envy. Of the smells named in the assignment, God Class affects 108 files and Long Method 46 methods. Duplicated code forms 28 clone groups, 4 of them between `PanelStep` and `TooltipStep` ([issue #3](#43-issue-3-orphaned-features-knowledge-loss)). Shotgun Surgery affects 15 files, 5 of them in the preferences subsystem ([issue #1](#41-issue-1-preferences-subsystem-cost-of-change)). Feature Envy appears in 7 methods, 5 of them true positives; none is in a hotspot, so each can be fixed with a Move Method when the code is next touched.

### <span class="num">3.2</span> Evolution and hotspots (Tasks 1.3, 2.1)

In the analysed two years **2,978 commits were made by 360 authors**, 135 of whom were active in the last six months. The median production file has 3 commits (90th percentile: 9) and 2 authors, and in 785 files one author made at least 80% of the commits. The most changed files are the two preference hubs (119 and 69 commits), `JabRefGUI` (68), `LibraryTab` (65) and `JabRefFrame` (63). 303 file pairs share at least 5 commits ([section 3.3](#33-logical-coupling-task-22)).

<figure id="fig-2" data-title="Hotspot matrix: complexity and change frequency">

![Hotspot matrix](./charts/report/01_hotspot_matrix.png)

<figcaption><strong>Figure 2.</strong> Hotspot matrix of the 2,291 production files (log scales, 90th-percentile quadrants): 116 hotspots, 120 latent debt, 166 changed often without being complex, 1,889 stable and simple.</figcaption>
</figure>

<p class="table-caption" id="tab-4" data-title="Top 5 hotspots"><strong>Table 4.</strong> The five most critical hotspots, ranked by M1; k of 6 = in how many of the six hotspot definitions the file stays in the top 10.</p>

| Rank | File | Module | Commits | Authors | SLOC | Cognitive sum | CBO | k of 6 |
| :---: | :--- | :---: | ---: | ---: | ---: | ---: | ---: | :---: |
| 1 | `JabRefCliPreferences` | `jablib` | 119 | 45 | 2,246 | 218 | 104 | 6 |
| 2 | `LibraryTab` | `jabgui` | 65 | 19 | 1,217 | 137 | 102 | 6 |
| 3 | `JabRefGuiPreferences` | `jabgui` | 69 | 33 | 1,130 | 118 | 46 | 6 |
| 4 | `JabRefFrame` | `jabgui` | 63 | 31 | 833 | 114 | 78 | 6 |
| 5 | `CitationRelationsTab` | `jabgui` | 53 | 31 | 911 | 96 | 71 | 5 |

The top 5 are at or above the 98th percentile for commits, authors, SLOC, WMC, CBO and Cognitive sum. Few classes depend on them directly: the static fan-in is 1–2 for the GUI classes and 10 for `JabRefCliPreferences`, which 304 files reach through its interface. New features are added *into* these classes rather than built on top of them. `LibraryTab`, with 58 dependents, is the exception ([section 4.4](#44-other-findings)).

### <span class="num">3.3</span> Logical coupling (Task 2.2)

<figure id="fig-3" data-title="Hidden-coupling pairs">

![Coupling pairs](./charts/report/08_coupling_pairs.png)

<figcaption><strong>Figure 3.</strong> The 10 production pairs with more than 70% co-change (≥ 5 shared commits) and no direct static dependency, with the confidence in both directions. Another 11 pairs above the threshold are explained by a direct dependency.</figcaption>
</figure>

Of 24,979 co-changed file pairs, 303 share at least 5 commits, and 50 of those change together in more than 70% of the commits of one file. 26 of them are production pairs, 21 remain once build manifests are removed, and **10 have no direct dependency**. The result is stable: a threshold of 80% leaves 1 pair, one of 60% adds 9 weaker ones. **6 of the 10 pairs belong to the Git integration** (`GitPullAction`, `GitPushAction`, `GitHandler`, `GitStatusChecker`, `GitRevisionLocator`), 4 of them across the `jabgui` ↔ `jablib` boundary. Each pair is linked through an intermediary class, which carries the hidden contract ([issue #2](#42-issue-2-git-integration-hidden-coupling)).

### <span class="num">3.4</span> Knowledge loss (Task 2.3)

<figure id="fig-4" data-title="Knowledge-loss funnel and Bus Factor 1 packages">

![Knowledge loss](./charts/report/09_knowledge_loss.png)

<figcaption><strong>Figure 4.</strong> Left: file-level funnel to the 9 complex files whose only knowledgeable author has been inactive for more than 6 months. Right: the 28 packages with component Bus Factor 1.</figcaption>
</figure>

Of the 2,291 production files, 604 have at least 100 SLOC and 558 of those are complex. In 146 of them one author made at least 80% of the commits, 63 are confirmed over the whole history, and in **9 that owner has been inactive for more than 6 months**. Seven of these nine files belong to features of two authors. Author A, inactive since 2025-10-20, wrote the guided walkthrough and the welcome tab; author B, inactive since 2026-03-10, wrote the language server `jabls` and the CAYW picker GUI in `jabsrv`. The same features make up 6 of the 28 packages with Bus Factor 1 ([issue #3](#43-issue-3-orphaned-features-knowledge-loss)).

No core component is affected. Of the 63 confirmed files only `EntryEditorTabModel` is a core file (static fan-in ≥ 10, the 90th percentile), and its owner is active. The knowledge-loss risk sits in user-facing features rather than in the core, although the walkthrough and the welcome tab are every new user's first run.

### <span class="num">3.5</span> Test coverage (input to Task 3.3)

<figure id="fig-5" data-title="Coverage of the code behind the three issues">

![Coverage of the issue areas](./charts/report/13_coverage_risk.png)

<figcaption><strong>Figure 5.</strong> Line coverage by unit tests of the code behind the three issues; dashed lines: module averages.</figcaption>
</figure>

Line coverage is 64.5% in `jablib` (12,486 tests), 41.0% in `jabgui` (2,116 tests) and 5.8% in `jabls` (3 tests). Each issue is weakest where the change has to happen: the Git logic is 78% covered but the Git UI only 26% (`GitPullAction` 0%), the preference hubs 19%, the walkthrough 17%, the welcome tab 11% and `jabls` 6%. The coverage of the classes each refactoring changes sets its risk ([section 5](#5-prioritised-roadmap-task-33)).

### <span class="num">3.6</span> From signals to issues

<figure id="fig-6" data-title="Evidence matrix: candidate areas and signals">

![Evidence matrix](./charts/report/10_stage3_evidence_matrix.png)

<figcaption><strong>Figure 6.</strong> Nine candidate areas against the five signals of Tasks 2.1–2.3 (hotspot, change coupling, design smell, knowledge loss, duplication).</figcaption>
</figure>

The three issues of [section 4](#4-diagnostic-cards-tasks-31-32) were chosen from the nine areas of [Figure 6](#fig-6) with three rules: each rests on at least two independent signals; together they cover the three analyses of Tasks 2.1–2.3; within each risk type, the strongest case by evidence, then by change frequency. `jabls` shows only the knowledge-loss signal; it joins issue #3 because it has the same cause as the walkthrough (3 signals). Whether the other GUI hotspots share the cause of issue #1 is checked in [section 4.4](#44-other-findings).

## <span class="num">4</span> Diagnostic cards (Tasks 3.1, 3.2)

Each card gives the measured symptoms with the cause they point to, the probable root causes, the refactorings that remove them (IDs [R1.1](#r1-1) … are used again in [section 5](#5-prioritised-roadmap-task-33)) and a risk assessment based on unit-test coverage.

<div class="card">

### <span class="num">4.1</span> Issue #1: Preferences subsystem (cost of change)

<div class="kpis">
<div class="kpi"><span class="kv">91%</span><span class="kl">of hub commits are other features' work</span></div>
<div class="kpi"><span class="kv">304</span><span class="kl">files depend on the whole preferences object</span></div>
<div class="kpi"><span class="kv">#1, #3</span><span class="kl">hotspot ranks of the two hubs</span></div>
</div>

**Location.** `jablib/…/logic/preferences/JabRefCliPreferences.java`, `jabgui/…/gui/preferences/JabRefGuiPreferences.java` and their interfaces `CliPreferences` / `GuiPreferences` ("the hubs").

<p class="table-caption" id="tab-5" data-title="Symptoms of issue #1"><strong>Table 5.</strong> Measured symptoms of issue #1 and the root causes (below) they point to.</p>

| Symptom | Evidence | Cause |
| :--- | :--- | :---: |
| Changes very often, by many people | CLI hub 119 commits / 45 authors (hotspot #1); GUI hub 69 / 33 (hotspot #3) | 1, 3 |
| Large and incoherent | 2,943 + 1,465 lines (2,246 + 1,130 SLOC); CBO 104 + 46; LCOM* 0.99; `GodClass`, `TooManyMethods`, `TooManyFields`, `ExcessiveImports`, `CouplingBetweenObjects` in both | 1, 2 |
| Wide, not deep | Cognitive 218 + 118 in total, one method above the threshold (16): hard to change because of *how many* simple members there are | 1 |
| Every change spreads (Shotgun Surgery) | Median 10 files per commit; 427 co-changed production files in 163 packages; 92% of commits also touch another package | 1 |
| Keeps growing | 3,459 → 4,408 lines in the 24-month window (CLI +31%, GUI +20%) | 1, 3 |
| Broad dependency | 304 production files receive the whole preferences object | 2 |

**Root causes.**
1. **A central settings registry.** <span class="ev ev-strong">strong</span><br>The keys, defaults and property bindings of *every* feature's settings live in the hub (118 public key constants, 29 group getters), so a feature cannot add a setting without editing it. Of the 76 non-bulk commits to the CLI hub outside the finished reset/import series, **69 (91%) are other features' work** by 34 authors (OCR, AI, OpenOffice, fetchers, …); they also touch the feature's code (80%), its `*Preferences` model (72%) and a preferences tab (46%). 28 of them came after the project's own clean-up of 2026-06-30. Violates **Open/Closed** (every new setting is a modification) and **Single Responsibility** (one reason to change per feature).
2. **Split by layer through inheritance.** <span class="ev ev-strong">strong</span><br>`JabRefGuiPreferences extends JabRefCliPreferences` cut the registry in two without removing it (12% of CLI-hub commits change both). The interfaces act as a service locator: one object exposes **56 preference groups** (34 + 22) and is passed to **304 production files**. **Interface Segregation check:** the median consumer reads **1** group; 229 files read at most 2; 87 read none and only pass the object on.
3. **No extension point, so the convention is "add it to the hub".** <span class="ev ev-moderate">moderate</span><br>Nothing offers a feature-local alternative. Maintainer series made the hub *consistent* (28 of 29 group getters use one pattern) while the CLI class grew by 704 lines.

<figure id="fig-7" data-title="Preferences: today and proposed">

![Preferences today and proposed](./report/diagrams/preferences_today_vs_proposed.svg)

<figcaption><strong>Figure 7.</strong> Preferences today (one registry that every consumer reaches through one object) and proposed (each feature owns and registers its group; consumers receive only the group they read).</figcaption>
</figure>

**Refactorings.**
- <a id="r1-1"></a>**R1.1 Move each settings group out of the hub into its feature** (Extract Class per group + registry, Strangler migration; [Figure 7](#fig-7)). 1,825 of 2,943 CLI-hub lines and 1,146 of 1,465 GUI-hub lines are in feature regions. Each group becomes a small `XxxPreferencesGroup` class next to its `XxxPreferences` model, with its keys, defaults and `bind*` calls; stored key names stay unchanged (47 migration references move along). The hub keeps the store, the `bind*` primitives and the list of groups, which also replaces the two hand-kept `initializeAll()` lists. *Success check:* hub commits that are other features' work 91% → ≈ 0 for migrated groups.
- <a id="r1-2"></a>**R1.2 Inject only the group a class needs** (Interface Segregation). The logic layer already does this (215 of 224 files take only a group). First the 87 pass-through classes, then the 142 one- or two-group readers; 18 composition roots keep the object. *Success check:* whole-object consumers reading ≤ 2 groups 229 → 0.
- <a id="r1-3"></a>**R1.3 Compose GUI and CLI preferences by delegation** (Replace Inheritance with Delegation), after [R1.1](#r1-1). *Success check:* commits changing both hubs limited to the shared store code.

**Risk assessment.** High. The hubs are 19% covered (CLI 24%, GUI 8%), and [R1.1](#r1-1) is the largest change (cost L, many pull requests). It is made safe by migrating one group at a time behind a save/load round-trip test, with key names unchanged so that stored user settings survive.

</div>

<div class="card">

### <span class="num">4.2</span> Issue #2: Git integration (hidden coupling)

<div class="kpis">
<div class="kpi"><span class="kv">6 of 10</span><span class="kl">hidden-coupling pairs are Git files</span></div>
<div class="kpi"><span class="kv">3</span><span class="kl">UI flows assemble the pull protocol</span></div>
<div class="kpi"><span class="kv">6</span><span class="kl">imports break the intended layering</span></div>
</div>

**Location.** `jabgui/…/gui/git/` (`GitPullAction`, `GitPushAction`, `GitAutoSync`) and `jablib/…/logic/git/` (`GitHandler`, `GitStatusChecker`, `GitRevisionLocator`, `GitSyncService`).

<p class="table-caption" id="tab-6" data-title="Symptoms of issue #2"><strong>Table 6.</strong> Measured symptoms of issue #2 and the root causes (below) they point to.</p>

| Symptom | Evidence | Cause |
| :--- | :--- | :---: |
| Hidden coupling | 6 of the 10 hidden pairs; 4 cross the module boundary, although the UI is meant to reach Git only through `GitSyncService` / `GitStatusViewModel` | 1, 2 |
| Changes cross modules | 10 commits changed ≥ 2 cluster files, typically in both modules (e.g. 15 `jabgui` + 11 `jablib` files for the access-token configuration) | 1, 2 |
| Invisible to static analysis | Small classes (60–425 SLOC); one complexity smell on the UI side (`GitPullAction.execute()`, Cognitive 18), none in `GitPushAction` | 3 |
| The flaw is spreading | `GitAutoSync` (2026-09-06) assembles the pull protocol twice more, in a different order from the manual pull ([Figure 8](#fig-8)) | 1 |
| Different results for the user | Cancelling a manual pull leaves the automatic changes in the library; both automatic flows ask about conflicts first | 1 |

**Root causes.**
1. **The use case is orchestrated in the UI action.** <span class="ev ev-strong">strong</span><br>`GitPullAction` runs the pull protocol itself (prepare merge → apply automatic plan → conflict dialog → apply resolved → write file → finalise → refresh) and imports 10 types from `logic.git` to do it. The service offers only the individual steps, so every protocol change is made on both sides of the module boundary: a **layering violation**, application logic in the presentation layer.
2. **Cross-cutting concerns threaded through every layer.** <span class="ev ev-moderate">moderate</span><br>Errors, authentication, repository detection and file synchronisation have no single home. 4 of the 6 shared commits after the feature's first month were such concerns (e.g. "Allow configuration of git PAT", "Gracefully handle JGit errors"); the 4 commits of the initial build (2025-08, one contributor) are not counted.
3. **Two parallel actions without a shared abstraction.** <span class="ev ev-moderate">moderate</span><br>Pull and push repeat the same skeleton (13 shared dependencies, no shared code), so changes are mirrored by hand: a structural DRY violation that CPD cannot see.

<figure id="fig-8" data-title="The pull protocol in three UI flows">

![Git pull protocol](./charts/report/12_git_pull_protocol.png)

<figcaption><strong>Figure 8.</strong> The pull protocol as assembled in three UI flows; numbers give the order of the steps. The manual pull applies the automatic changes <em>before</em> asking about conflicts, the automatic flows ask first.</figcaption>
</figure>

**Refactorings.**
- <a id="r2-1"></a>**R2.1 Run the pull use case in the logic layer** (application-service method). `GitSyncService.pull(…)` runs the whole protocol and takes the existing `GitConflictResolverStrategy` port (GUI dialog, the unused CLI implementation, or "skip"); `GitAutoSync`'s guards become options. The step order is decided once, in one place. *Success check:* 3 places that assemble the protocol → 1.
- <a id="r2-2"></a>**R2.2 Turn Git failures into user messages in one place** (Extract Class). *Success check:* 5 handlers → 1.
- <a id="r2-3"></a>**R2.3 Share the action preconditions by composition** (a helper object, since the actions already extend `SimpleCommand`). *Success check:* 5 copies of the "no library open" check → 1.
- <a id="r2-4"></a>**R2.4 Guard the layer boundary with an ArchUnit rule**: `gui.git` must not depend on `logic.git.merge` / `logic.git.io`. Today 6 violations in 2 files; frozen now (`FreezingArchRule`), strict after [R2.1](#r2-1).

```java
// R2.1: one entry point in jablib; the caller supplies conflict resolution and the model thread
public PullOutcome pull(BibDatabaseContext library, Path bibFile,
                        GitConflictResolverStrategy resolver,   // GUI dialog, CLI, or "skip"
                        Consumer<Runnable> onModelThread,       // GUI: run on the JavaFX thread
                        PullOptions options)                    // e.g. abort if unsaved edits appeared
        throws GitOperationException;
```

**Risk assessment.** High for [R2.1](#r2-1): the classes it changes are 24% covered (`GitPullAction` 0%, `GitAutoSync` 14%, `GitSyncService` 75%; Git logic overall 78%), and the step order is a behaviour decision. Service-level tests for the five cases (up to date, fast-forward, merge, conflicts resolved, cancelled) come first; [R2.2](#r2-2) and [R2.3](#r2-3) then go into the same pull requests. [R2.4](#r2-4) changes no production code.

</div>

<div class="card">

### <span class="num">4.3</span> Issue #3: Orphaned features (knowledge loss)

<div class="kpis">
<div class="kpi"><span class="kv">7 of 9</span><span class="kl">orphaned complex files belong to these features</span></div>
<div class="kpi"><span class="kv">78–95%</span><span class="kl">of the lines by one author</span></div>
<div class="kpi"><span class="kv">0 of 4</span><span class="kl">features have a named maintainer</span></div>
</div>

**Location.** Four features of two authors: the guided walkthrough (`jabgui/…/gui/walkthrough/`) and the welcome tab with quick settings (`jabgui/…/gui/welcome/`) by author A; the language server (`jabls`) and the CAYW picker GUI (`jabsrv`) by author B.

<p class="table-caption" id="tab-7" data-title="Symptoms of issue #3"><strong>Table 7.</strong> Measured symptoms of issue #3 (application code files only). The owner's share counts added lines; ownership in section 2 counts commits, so two features show 78% here.</p>

| Feature | Files: prod. / test | Owner's share of lines | Owner worked on it | Two largest commits' share | Later commits by others (lines, median per commit) |
| :--- | :---: | :---: | :--- | :---: | :--- |
| Guided walkthrough | 42 / 10 | 90% | 2025-07 → 2025-08 | 79% | 26 (+715, median 3.5) |
| Welcome tab | 18 / 3 | 78% | → 2025-10 | 74% | 34 (+563, median 7) |
| `jabls` | 18 / 2 | 95% | 2025-08 → 2025-12 | 51% | 12 (+69, median 5) |
| CAYW picker GUI | 7 / 3 | 78% | 2025-07 | 82% | 6 (+127, median 3.5) |

- None of the 85 files is in the hotspot quadrant. The risk is **code without an owner**: almost 4,000 SLOC in the walkthrough, and two `jabls` methods above the Cognitive threshold next to 2 test files.

**Root causes.**
1. **Features arrive as large one-off contributions (process).** <span class="ev ev-strong">strong</span> <span class="ev-note">for authorship and commit sizes</span><br>One person wrote 78–95% of each feature in a few large commits (the walkthrough: 2,461 and 3,409 lines). Author A worked on the features from 2025-07 to 2025-10, author B from 2025-07 to 2025-12; neither has committed since 2025-10-20 and 2026-03-10. That these were time-boxed programme contributions is a <span class="ev ev-hypothesis">hypothesis</span>.
2. **No ownership hand-over (process).** <span class="ev ev-moderate">moderate</span><br>Later commits by others are small and mechanical (typo checks, recipes, theme sweeps): for `jabls`, 69 lines in 11 months. The exception is the walkthrough, where a maintainer started an improvement batch in 2026-09; that maintainer is the natural owner in [R3.1](#r3-1).
3. **Little encoded knowledge (structural).** <span class="ev ev-strong">strong</span><br>`jabls` has 2 test files for 18 application files and no developer documentation; the walkthrough has 10 test files and a how-to.
4. **Duplication raises the entry cost (structural).** <span class="ev ev-moderate">moderate</span><br>`PanelStep` and `TooltipStep` share 4 clones (163 lines in each file).
5. **Test coverage is not tracked (process).** <span class="ev ev-strong">strong</span> <span class="ev-note">for the set-up; the effect is inferred from timing</span><br>The JaCoCo set-up in `jablib/build.gradle.kts` is commented out and the CI job `codecoverage` has `if: false`, both since the multi-project migration (#12990, 2025-04-27). All four features were built afterwards, so nobody could see that the new code was 6–17% covered.

**Refactorings.**
- <a id="r3-1"></a>**R3.1 Hand over ownership** (process): a named active maintainer per feature, recorded in a `CODEOWNERS` file (the repository has none). For `jabls`, if nobody volunteers, decide whether it stays an experimental feature. *Success check:* 0 → 4 of 4 features with a named maintainer.
- <a id="r3-2"></a>**R3.2 Write down the absent authors' knowledge**: characterisation tests for the most complex untested classes (`jabls`: `DefinitionProvider`, `LspConsistencyCheck`, `LspLauncher`; walkthrough: `Trigger`, `WindowOverlay`) and a `jabls` how-to modelled on `walkthrough.md`.
- <a id="r3-3"></a>**R3.3 Remove the `PanelStep` / `TooltipStep` clone**: the 13 shared record components move into a `StepContent` record, a generic builder holds the shared setters. *Success check:* 326 duplicated lines → 0.
- <a id="r3-4"></a>**R3.4 Make feature contributions ready for hand-over** (process): a pull-request checklist for new features (how-to, tests for core classes, a second owner in `CODEOWNERS`, delivery in reviewable steps), and the existing `codecoverage` job switched back on in reporting mode. *Success check:* coverage of the changed code visible on every pull request.

**Risk assessment.** Low for the first steps: [R3.1](#r3-1) and [R3.4](#r3-4) change no code and [R3.2](#r3-2) only adds tests. The features themselves are 6–17% covered (walkthrough 17%, welcome tab 11%, `jabls` 6%), so [R3.3](#r3-3) (0% covered) waits for the tests of [R3.2](#r3-2).

</div>

### <span class="num">4.4</span> Other findings

<p class="table-caption" id="tab-8" data-title="Pattern check of the GUI hotspots"><strong>Table 8.</strong> The other GUI hotspots checked for cause 1 of <a href="#41-issue-1-preferences-subsystem-cost-of-change">issue #1</a> (non-bulk commits, finished reset/import series excluded; commit type from the commit message).</p>

| File | Feature / fix commits | Touch other packages | Lines 2024-11 → 2026-11 | Top 3 commits' share of growth | Fan-in | Verdict |
| :--- | :---: | :---: | :--- | :---: | :---: | :--- |
| `JabRefCliPreferences` | 71% / 17% | 92% | 2,239 → 2,943 | 51% | 10 | reference case |
| `JabRefFrame` | 57% / 28% | 74% | 655 → 1,014 | 35% | 2 | **same pattern** |
| `LibraryTab` | 67% / 23% | 83% | 1,192 → 1,607 | 29% | **58** | **partly**: also a central API |
| `CitationRelationsTab` | 71% / 18% | 74% | 570 → 1,149 | 38% | 1 | **partly**: redesigns of a young feature |

- **Same symptoms, partly different causes.** `JabRefFrame` accretes features like the preferences hub, so the idea of [R1.1](#r1-1) (features register, the central class iterates) carries over to menus and actions. `LibraryTab` also needs narrower interfaces for its 58 consumers (the idea of [R1.2](#r1-2)). `CitationRelationsTab` needs no refactoring now.
- **Latent debt in the import path.** `ImportHandler` (hotspot #6, robust 6/6, a method with Cognitive 72) is the next candidate after the three issues. The legacy parsers (`RisImporter`, `RTFChars`, `BstNameFormatter`) are complex but change rarely (5–9 commits in 24 months): refactor them when a change touches them.

## <span class="num">5</span> Prioritised roadmap (Task 3.3)

### <span class="num">5.1</span> Method

Each of the 11 refactorings gets a cost, a risk and an impact score ([Table 9](#tab-9)), following the two criteria of the assignment. **Measured:** risk (unit-test line coverage of the classes the refactoring changes) and technical impact (how often the team touches that code). **Judged** against the written rules: cost and business impact (how much the code slows down feature delivery); every reason is recorded in `stage3/prioritization.csv`.

<p class="table-caption" id="tab-9" data-title="Scoring rules"><strong>Table 9.</strong> Rules for scoring cost, risk and impact.</p>

| Score | 1 | 2 | 3 |
| :--- | :--- | :--- | :--- |
| **Cost** | S: ≤ 5 production files, one pull request | M: 6–30 files, an API change between modules, or a new test suite for ~10 classes | L: > 30 files or many pull requests |
| **Risk** (measured) | low: process or test-only change, or ≥ 60% coverage | medium: 30–60%, or a user-visible behaviour must be decided | high: < 30% |
| **Technical impact**: how often the team touches the code (measured) | less than monthly: < 24 commits in 24 months to the code the item changes or protects | monthly to weekly: 24–103 commits | weekly or more: ≥ 104 commits |
| **Business impact**: how much it slows feature delivery | does not slow feature work | some feature changes need extra work: the same change in two places or modules, no knowledgeable reviewer, or behaviour to be worked out first | most feature work in the area has to edit this code (≥ 50% of its commits are other features' work) |

**Value** = technical + business impact (2–6). **Quick win** = cost S, risk low and value ≥ 3 (low risk, immediate value); **Strategic** = value ≥ 4 otherwise; **Fill-in** = cost S, value 3 or not low-risk (done in the pull request that touches the same code); **Later** = cost M/L and value ≤ 3.

### <span class="num">5.2</span> Issues ranked

<p class="table-caption" id="tab-10" data-title="Issues ranked"><strong>Table 10.</strong> The three issues ranked by the value of their best refactoring, then by how often the team touches the area (commits in 24 months). Coverage: where the change happens; fix cost: of the strategic refactoring.</p>

| Priority | Issue | Commits 24m | Slows delivery because | Coverage | Fix cost | Value |
| :---: | :--- | ---: | :--- | :---: | :---: | :---: |
| 1 | [#1 Preferences subsystem](#41-issue-1-preferences-subsystem-cost-of-change) | 258 | 91% of hub commits are other features' work: a new setting means editing the hub, in two modules | 19% | L | 6 |
| 2 | [#3 Orphaned features](#43-issue-3-orphaned-features-knowledge-loss) | 97 | changes have no knowledgeable reviewer; changes by others stay small | 14% | M | 4 |
| 3 | [#2 Git integration](#42-issue-2-git-integration-hidden-coupling) | 50 | a pull-protocol change is made in 3 UI flows and across the module boundary | 26% | M | 4 |

Issue #1 comes first on both criteria: its code is touched weekly and most of that work belongs to other features. Issues #3 and #2 tie on value; #3 ranks higher because the team touches it twice as often and its first steps are cheap and safe. Issue #2 carries the only user-visible defect (a cancelled manual pull leaves changes in the library); a team that weighs this higher can swap ranks 2 and 3 without changing the waves.

### <span class="num">5.3</span> Refactorings ranked

<figure id="fig-9" data-title="Prioritisation matrix: cost, value and risk">

![Prioritisation matrix](./charts/report/14_prioritization_matrix.png)

<figcaption><strong>Figure 9.</strong> The 11 refactorings by cost and value; the colour gives the risk from the coverage of the changed code, stars mark the quick wins.</figcaption>
</figure>

<p class="table-caption" id="tab-11" data-title="Prioritised refactorings"><strong>Table 11.</strong> The 11 refactorings ranked by value, then cost, then risk. T / B = technical / business impact.</p>

| Rank | ID | Refactoring | Cost | Risk (coverage) | Commits 24m | T / B | Value | Quadrant | Wave |
| ---: | :--- | :--- | :---: | :--- | ---: | :---: | :---: | :--- | :---: |
| 1 | [R1.1](#r1-1) | Preference groups move to their features | <span class="size">L</span> | <span class="risk risk-high">high</span> (19%) | 161 | 3 / 3 | **6** | <span class="pill pill-strat">Strategic</span> | <span class="wave">3</span> |
| 2 | [R3.1](#r3-1) | Named owners + `CODEOWNERS` | <span class="size">S</span> | <span class="risk risk-low">low</span> (process) | 97 | 2 / 2 | **4** | <span class="pill pill-qw">Quick win</span> | <span class="wave">1</span> |
| 3 | [R3.4](#r3-4) | PR checklist + coverage in CI | <span class="size">S</span> | <span class="risk risk-low">low</span> (process) | 97 | 2 / 2 | **4** | <span class="pill pill-qw">Quick win</span> | <span class="wave">1</span> |
| 4 | [R3.2](#r3-2) | Characterisation tests + how-to | <span class="size">M</span> | <span class="risk risk-low">low</span> (adds tests) | 57 | 2 / 2 | **4** | <span class="pill pill-strat">Strategic</span> | <span class="wave">2</span> |
| 5 | [R2.1](#r2-1) | Pull use case in the logic layer | <span class="size">M</span> | <span class="risk risk-high">high</span> (24%) | 24 | 2 / 2 | **4** | <span class="pill pill-strat">Strategic</span> | <span class="wave">3</span> |
| 6 | [R2.4](#r2-4) | ArchUnit rule for `gui.git` | <span class="size">S</span> | <span class="risk risk-low">low</span> (test rule) | 50 | 2 / 1 | 3 | <span class="pill pill-qw">Quick win</span> | <span class="wave">1</span> |
| 7 | [R2.3](#r2-3) | Shared action preconditions | <span class="size">S</span> | <span class="risk risk-medium">medium</span> (37%) | 20 | 1 / 2 | 3 | <span class="pill pill-fill">Fill-in</span> | <span class="wave">3</span> |
| 8 | [R2.2](#r2-2) | One Git failure mapping | <span class="size">S</span> | <span class="risk risk-high">high</span> (5%) | 11 | 1 / 2 | 3 | <span class="pill pill-fill">Fill-in</span> | <span class="wave">3</span> |
| 9 | [R3.3](#r3-3) | Remove the `PanelStep` / `TooltipStep` clone | <span class="size">S</span> | <span class="risk risk-high">high</span> (0%) | 2 | 1 / 2 | 3 | <span class="pill pill-fill">Fill-in</span> | <span class="wave">4</span> |
| 10 | [R1.3](#r1-3) | GUI preferences by delegation | <span class="size">M</span> | <span class="risk risk-high">high</span> (19%) | 27 | 2 / 1 | 3 | <span class="pill pill-later">Later</span> | <span class="wave">4</span> |
| 11 | [R1.2](#r1-2) | Inject only the needed group | <span class="size">L</span> | <span class="risk risk-medium">medium</span> (33%) | 88 | 2 / 1 | 3 | <span class="pill pill-later">Later</span> | <span class="wave">4</span> |

- **Quick wins ([R3.1](#r3-1), [R3.4](#r3-4), [R2.4](#r2-4))** are cheap, low-risk and change no production code. [R3.1](#r3-1) leads them: every month without an owner moves the knowledge further away.
- **Strategic refactoring ([R1.1](#r1-1), [R3.2](#r3-2), [R2.1](#r2-1)).** [R1.1](#r1-1) has the highest value but also high risk, so it starts only behind round-trip tests. [R2.1](#r2-1) needs its service-level tests and a decision on the step order. [R3.2](#r3-2) is itself the safety net of issue #3.
- **Fill-ins and Later.** [R2.3](#r2-3) and [R2.2](#r2-2) go into the pull requests of [R2.1](#r2-1), [R3.3](#r3-3) follows [R3.2](#r3-2). [R1.3](#r1-3) and [R1.2](#r1-2) follow [R1.1](#r1-1); the consumers of a migrated group switch to the group in the same pull request.
- **How firm is the result?** Moving one score by one step: [R1.1](#r1-1) stays Strategic in every case; [R3.1](#r3-1) and [R3.4](#r3-4) would become Strategic at cost M. [R2.1](#r2-1) and [R3.2](#r3-2) drop to Later if either impact drops a step; [R2.1](#r2-1) sits exactly at the monthly threshold (24 commits).

### <span class="num">5.4</span> Roadmap in waves

The rank says what is worth most; the waves say what can safely go first.

<p class="table-caption" id="tab-12" data-title="Waves, entry conditions and exit criteria"><strong>Table 12.</strong> The four roadmap waves, with the condition for starting each wave and the criteria for finishing it (success checks from <a href="#4-diagnostic-cards-tasks-31-32">section 4</a>).</p>

| Wave | Items | Starts when | Done when |
| :---: | :--- | :--- | :--- |
| <span class="wave">1</span> Quick wins | [R3.1](#r3-1), [R3.4](#r3-4), [R2.4](#r2-4) (frozen) | now | 4 of 4 orphaned features have a named maintainer; coverage reported on pull requests; new `gui.git` → `logic.git.merge` / `io` imports fail the build |
| <span class="wave">2</span> Safety nets | [R3.2](#r3-2); service-level pull tests; one round-trip test per preference group | owners named (for [R3.2](#r3-2)) | the five pull cases pass at service level; every group about to move has a round-trip test; the five classes of [R3.2](#r3-2) are tested |
| <span class="wave">3</span> Strategic | [R1.1](#r1-1) one group at a time, its consumers taking the group; [R2.1](#r2-1) with [R2.2](#r2-2) and [R2.3](#r2-3) | its wave-2 tests exist; the pull step order is decided | migrated groups no longer change the hub; pull assembled in 1 place (today 3); Git failures mapped in 1 place; 1 precondition helper |
| <span class="wave">4</span> Follow-ups | [R2.4](#r2-4) strict, [R1.2](#r1-2) for the rest, [R1.3](#r1-3), [R3.3](#r3-3) | the item it depends on is done | 0 frozen violations; no whole-object consumer reading ≤ 2 groups; GUI preferences compose the CLI ones; 0 duplicated lines in the walkthrough |

Every success check is a number the audit scripts produce, so re-running them on a later commit ([Appendix A](#appendix-a-artifacts-and-reproduction)) shows whether the causes are going away.

## <span class="num">Appendix A</span> Artifacts and reproduction

<p class="table-caption" id="tab-13" data-title="Where the evidence is"><strong>Table 13.</strong> Scripts and main outputs of each stage, under <code>PROGRESS/</code>.</p>

| Stage | Scripts | Main outputs |
| :--- | :--- | :--- |
| 1 Data collection | `stage1/mine_git_history.py`, `git_identity.py`, `build_stage1_metrics.py`, `detect_missing_smells.py`; PMD rulesets `stage1/*.xml` | `stage1_master_java_metrics.csv` (all metrics per file), `pmd_*.csv`, `ck_*.csv`, `scc_*`, `git_*_24m.csv` |
| 2 Correlation | `stage2/analyze_stage2.py` | `stage2_hotspots_all.csv`, `stage2_logical_coupling_gt70.csv`, `stage2_knowledge_loss_all.csv`, `stage2_decisions.json` |
| 3 Root causes, refactorings, prioritisation | `stage3/rca_evidence.py`, `refactoring_scope.py`, `jacoco-init.gradle`, `prioritization.py` | `rca_*.csv`, `refactoring_catalog.csv`, `coverage_*.csv`, `prioritization.csv`, `prioritization_issues.csv` |
| Figures | `charts/generate_visuals.py`, `report/render_mermaid.py` | `charts/01`–`14`, report versions in `charts/report/`, `report/diagrams/*.svg`; interactive `dashboard.html` |

**Reproduction** (repository root, Python environment in `.venv`; PDF export described in `PROGRESS/README.md`):

```text
python PROGRESS/stage1/build_stage1_metrics.py    # after the PMD / CK / scc / PyDriller exports
python PROGRESS/stage2/analyze_stage2.py
python PROGRESS/stage3/rca_evidence.py
python PROGRESS/stage3/refactoring_scope.py
./gradlew --init-script PROGRESS/stage3/jacoco-init.gradle --continue \
    :jabls:test  :jabls:jacocoTestReport \
    :jablib:test :jablib:jacocoTestReport \
    :jabgui:test :jabgui:jacocoTestReport
python PROGRESS/stage3/prioritization.py
python PROGRESS/charts/generate_visuals.py
```
