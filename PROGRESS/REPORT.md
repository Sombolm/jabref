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
<a class="toc-1" href="#1-executive-summary"><span class="n">1</span><span class="t">Executive summary</span><span class="p">1</span></a>
<a class="toc-1" href="#2-methodology-and-setup"><span class="n">2</span><span class="t">Methodology and setup</span><span class="p">1</span></a>
<a class="toc-1" href="#3-results-of-the-analysis"><span class="n">3</span><span class="t">Results of the analysis</span><span class="p">3</span></a>
<a class="toc-1" href="#4-diagnostic-cards-tasks-31-32"><span class="n">4</span><span class="t">Diagnostic cards (Tasks 3.1, 3.2)</span><span class="p">7</span></a>
<a class="toc-1" href="#5-prioritised-roadmap-task-33"><span class="n">5</span><span class="t">Prioritised roadmap (Task 3.3)</span><span class="p">11</span></a>
<a class="toc-1" href="#appendix-a-artifacts-and-reproduction"><span class="n">A</span><span class="t">Artifacts and reproduction</span><span class="p">14</span></a>
</div>
<!-- toc:end -->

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

<div class="terms">
<div class="terms-title">Terms used throughout</div>

- **Production code**: the 2,291 Java files under `*/src/main/java`, without `module-info.java` and `package-info.java`.
- **Commits**: non-merge commits by humans in the 24-month window (bots excluded, author aliases merged). *Non-bulk* also leaves out the 57 bulk commits ([section 2.3](#23-data-rules)).
- **Hotspot**: a file that is both complex (Cognitive Complexity) and changed often, ranked by the score M1 ([section 2.3](#23-data-rules)).
- **Hidden coupling**: two files that change together in more than 70% of the commits of one of them (at least 5 shared commits) without a direct static dependency.
- **Orphaned feature**: a feature whose files are owned by one author (≥ 80% of the commits over the whole history) who has been inactive for more than 6 months (no commit since 2026-05-20).
- **Coverage**: line coverage by the default unit-test task, measured with JaCoCo.
- **Evidence labels** on root causes: <span class="ev ev-strong">strong</span> measured over all relevant commits or code; <span class="ev ev-moderate">moderate</span> inferred from several indicators; <span class="ev ev-hypothesis">hypothesis</span> plausible, unverified.

</div>

### <span class="num">2.1</span> Scope

<p class="table-caption" id="tab-3" data-title="Audited code base"><strong>Table 3.</strong> Repository, baseline commit, analysed history and size of the code base.</p>

| Item | Value |
| :--- | :--- |
| Repository | `https://github.com/JabRef/jabref` (fork `https://github.com/Sombolm/jabref`, branch `main`) |
| Baseline commit | `454ee663981cf6c51b5fc3f190fb0ed0fcdf799b`, 2026-11-18; the audit commits add only `PROGRESS/` and configuration files |
| History window | 2024-11-18 → 2026-11-18: 4,330 non-merge commits, of which 1,352 by bots (excluded) → **2,978 human commits** by 360 authors |
| Repository size (`scc`) | 4,073 files, 446,248 SLOC; Java 3,289 files, 321,742 SLOC (72%) |
| Production code | 2,291 Java files, 208,262 SLOC, 7 Gradle modules (`jablib`, `jabgui`, `jabsrv`, `jabkit`, `jabls`, …) |
| Test code | 966 files, 112,603 SLOC (0.54 test SLOC per production SLOC) |

### <span class="num">2.2</span> Toolchain and configuration

<p class="table-caption" id="tab-4" data-title="Toolchain and configuration"><strong>Table 4.</strong> Tools per analysis category, with versions and configuration.</p>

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

- **Bots excluded** (Dependabot 1,170 commits, Renovate 167, other `[bot]` accounts): they only change version numbers.
- **Author aliases merged** on the same GitHub login or the same full name (46 people use several e-mail addresses).
- **Bulk commits ignored for coupling and ownership**: the 57 commits that touch more than 30 Java files make up 7,908 of the 14,447 Java file changes, each for one mechanical reason (formatter runs, the 2025 module split).
- **Hotspot score M1** = (0.5·n(Cognitive sum) + 0.3·n(SLOC) + 0.2·n(CBO)) × n(commits) × 100, with n(x) = log(1+x) / log(1+max). A top file is *robust* if it stays in the top 10 under at least 5 of 6 definitions (M1, equal weights, 12-month window, raw Cognitive × commits, SLOC × commits, percentile product).
- **Only causes active at the baseline are reported**; history serves as their evidence. A finished series of 29 per-group reset/import fixes to the preferences hub, which the project ended on 2026-06-30 (#16101), is left out of the churn evidence; without it the top 5 hotspots are the same files.

### <span class="num">2.4</span> Limitations

<div class="cols2">

- **Root causes are probable.** Each carries an evidence label; process causes rest on commit data alone.
- **Coverage counts unit tests only.** Suites that need network or a database are not run. `LocalizationConsistencyTest` was excluded (it deadlocked on the audit machine); 12 failing tests lie outside the code the refactorings change.
- **Feature Envy and Shotgun Surgery are derived detectors**, built from the toolchain's data with the detection strategies of Lanza & Marinescu.
- **CK fan-in is per module** and misses references through interfaces from other modules.
- **Cost and business impact are judgements**, scored against written rules ([section 5.1](#51-method)).
- **The area scores of Table 1** were suggested by an AI assistant (Claude) from the measurements and reviewed by the authors; the overall rating is the authors'.

</div>

## <span class="num">3</span> Results of the analysis

### <span class="num">3.1</span> Static metrics and code smells (Tasks 1.1, 1.2)

<figure id="fig-1" data-title="Code smells by rule and module; files with the most findings">

![Code smell distribution](./charts/report/02_code_smell_distribution.png)

<figcaption><strong>Figure 1.</strong> Code smells in production code. A: PMD findings per rule, stacked by module, and the two derived detectors (hatched). B: the 12 files with the most findings.</figcaption>
</figure>

- **Size and complexity.** The median production file has 50 SLOC (P90: 203). 297 methods in 198 files reach the Cognitive Complexity threshold of 15. The extremes are parsers and formatters: one `RisImporter` method has Cognitive Complexity 304, one `RTFChars` method Cyclomatic Complexity 148; per file, `MedlineImporter` (504), `BracketedPattern` (375) and `BibtexParser` (296) lead.
- **Inheritance is shallow, coupling is not.** Mean DIT is 1.4 and only 34 files reach DIT ≥ 4 (maximum 8). The one inheritance link that matters is `JabRefGuiPreferences extends JabRefCliPreferences` ([issue #1](#41-issue-1-preferences-subsystem-cost-of-change)). 191 files have CBO > 20, led by `JabRefCliPreferences` (104), `LibraryTab` (102) and `MainMenu` (89).
- **3,007 PMD findings** ([Figure 1](#fig-1)). The largest rule, `LawOfDemeter` (896), is mostly static look-ups and call chains, not Feature Envy. **God Class**: 108 files; **Long Method**: 46 methods; **Duplicated Code**: 28 clone groups, 4 of them between `PanelStep` and `TooltipStep` ([issue #3](#43-issue-3-orphaned-features-knowledge-loss)); **Shotgun Surgery**: 15 files, 5 in the preferences subsystem ([issue #1](#41-issue-1-preferences-subsystem-cost-of-change)); **Feature Envy**: 7 methods, 5 true positives, none in a hotspot (a Move Method when the code is touched).

### <span class="num">3.2</span> Evolution and hotspots (Tasks 1.3, 2.1)

- **Evolution.** 2,978 human commits by 360 authors; 135 were active in the last six months. The median production file has 3 commits (P90: 9) and 2 authors; in 785 files one author made ≥ 80% of the commits. The most changed files are the two preference hubs (119 and 69 commits), `JabRefGUI` (68), `LibraryTab` (65) and `JabRefFrame` (63). 303 file pairs share at least 5 commits ([section 3.3](#33-logical-coupling-task-22)).

<figure id="fig-2" data-title="Hotspot matrix: complexity and change frequency">

![Hotspot matrix](./charts/report/01_hotspot_matrix.png)

<figcaption><strong>Figure 2.</strong> Hotspot matrix of the 2,291 production files (log scales, 90th-percentile quadrants): 116 hotspots, 120 latent debt, 166 changed often without being complex, 1,889 stable and simple.</figcaption>
</figure>

<p class="table-caption" id="tab-5" data-title="Top 5 hotspots"><strong>Table 5.</strong> The five most critical hotspots, ranked by M1; k of 6 = in how many of the six hotspot definitions the file stays in the top 10.</p>

| Rank | File | Module | Commits | Authors | SLOC | Cognitive sum | CBO | k of 6 |
| :---: | :--- | :---: | ---: | ---: | ---: | ---: | ---: | :---: |
| 1 | `JabRefCliPreferences` | `jablib` | 119 | 45 | 2,246 | 218 | 104 | 6 |
| 2 | `LibraryTab` | `jabgui` | 65 | 19 | 1,217 | 137 | 102 | 6 |
| 3 | `JabRefGuiPreferences` | `jabgui` | 69 | 33 | 1,130 | 118 | 46 | 6 |
| 4 | `JabRefFrame` | `jabgui` | 63 | 31 | 833 | 114 | 78 | 6 |
| 5 | `CitationRelationsTab` | `jabgui` | 53 | 31 | 911 | 96 | 71 | 5 |

- The top 5 are at or above the 98th percentile for commits, authors, SLOC, WMC, CBO and Cognitive sum. Few classes depend on them directly (static fan-in 1–2 for the GUI classes, 10 for `JabRefCliPreferences`, which 304 files reach through its interface): features are added *into* them. `LibraryTab`, with 58 dependents, is the exception ([section 4.4](#44-other-findings)).

### <span class="num">3.3</span> Logical coupling (Task 2.2)

<figure id="fig-3" data-title="Hidden-coupling pairs">

![Coupling pairs](./charts/report/08_coupling_pairs.png)

<figcaption><strong>Figure 3.</strong> The 10 production pairs with more than 70% co-change (≥ 5 shared commits) and no direct static dependency, with the confidence in both directions. Another 11 pairs above the threshold are explained by a direct dependency.</figcaption>
</figure>

- **Funnel:** 24,979 co-changed pairs → 303 with ≥ 5 shared commits → 50 above 70% → 26 production pairs → 21 without build manifests → **10 without a direct dependency**. The setting is stable: > 80% leaves 1 pair, > 60% adds 9 weaker ones.
- **6 of the 10 pairs are the Git integration** (`GitPullAction`, `GitPushAction`, `GitHandler`, `GitStatusChecker`, `GitRevisionLocator`), 4 of them across the `jabgui` ↔ `jablib` boundary. Each pair is linked through an intermediary class, which carries the hidden contract ([issue #2](#42-issue-2-git-integration-hidden-coupling)).

### <span class="num">3.4</span> Knowledge loss (Task 2.3)

<figure id="fig-4" data-title="Knowledge-loss funnel and Bus Factor 1 packages">

![Knowledge loss](./charts/report/09_knowledge_loss.png)

<figcaption><strong>Figure 4.</strong> Left: file-level funnel to the 9 complex files whose only knowledgeable author has been inactive for more than 6 months. Right: the 28 packages with component Bus Factor 1.</figcaption>
</figure>

- **Funnel:** 2,291 files → 604 with ≥ 100 SLOC → 558 complex → 146 with one author ≥ 80% of the commits → 63 confirmed over the whole history → **9 with that owner inactive**.
- **7 of the 9 files belong to features of two authors**, inactive since 2025-10-20 (author A: guided walkthrough and welcome tab) and 2026-03-10 (author B: language server `jabls`; also the CAYW picker GUI in `jabsrv`). They also make up 6 of the 28 packages with Bus Factor 1 ([issue #3](#43-issue-3-orphaned-features-knowledge-loss)).
- **No core component is affected.** Of the 63 confirmed files, only `EntryEditorTabModel` is a core file (static fan-in ≥ 10, the 90th percentile), and its owner is active. The knowledge-loss risk sits in user-facing features (the walkthrough and welcome tab are every new user's first run), not in the core.

### <span class="num">3.5</span> Test coverage (input to Task 3.3)

<figure id="fig-5" data-title="Coverage of the code behind the three issues">

![Coverage of the issue areas](./charts/report/13_coverage_risk.png)

<figcaption><strong>Figure 5.</strong> Line coverage by unit tests of the code behind the three issues; dashed lines: module averages.</figcaption>
</figure>

- `jablib` 64.5% (12,486 tests), `jabgui` 41.0% (2,116 tests), `jabls` 5.8% (3 tests).
- **Each issue is weakest where the change has to happen**: Git logic 78% but Git UI 26% (`GitPullAction` 0%); preference hubs 19%; walkthrough 17%, welcome tab 11%, `jabls` 6%. Coverage of the classes each refactoring changes sets its risk ([section 5](#5-prioritised-roadmap-task-33)).

### <span class="num">3.6</span> From signals to issues

<figure id="fig-6" data-title="Evidence matrix: candidate areas and signals">

![Evidence matrix](./charts/report/10_stage3_evidence_matrix.png)

<figcaption><strong>Figure 6.</strong> Nine candidate areas against the five signals of Tasks 2.1–2.3 (hotspot, change coupling, design smell, knowledge loss, duplication).</figcaption>
</figure>

The three issues of [section 4](#4-diagnostic-cards-tasks-31-32) were chosen from the nine areas of [Figure 6](#fig-6) with three rules: each rests on at least two independent signals; together they cover the three analyses of Tasks 2.1–2.3; within each risk type, the strongest case by evidence, then by change frequency. `jabls` shows only the knowledge-loss signal; it joins issue #3 because it has the same cause as the walkthrough (3 signals). Whether the other GUI hotspots share the cause of issue #1 is checked in [section 4.4](#44-other-findings).

## <span class="num">4</span> Diagnostic cards

Each card separates the **symptoms** (what the metrics show) from the **root causes** (the structural or process reasons that produce them) and links each cause to the refactorings that remove it. Refactoring IDs ([R1.1](#r1-1) …) are used again in [section 5](#5-prioritised-roadmap).

<div class="card">

### <span class="num">4.1</span> Issue #1: Preferences subsystem (cost of change)

<div class="kpis">
<div class="kpi"><span class="kv">91%</span><span class="kl">of hub commits are other features' work</span></div>
<div class="kpi"><span class="kv">304</span><span class="kl">files depend on the whole preferences object</span></div>
<div class="kpi"><span class="kv">#1, #3</span><span class="kl">hotspot ranks of the two hubs</span></div>
<div class="kpi"><span class="kv">19%</span><span class="kl">line coverage of the hubs</span></div>
</div>

**Location.** `jablib/…/logic/preferences/JabRefCliPreferences.java`, `jabgui/…/gui/preferences/JabRefGuiPreferences.java` and their interfaces `CliPreferences` / `GuiPreferences` ("the hubs"). **Coverage:** 19% (CLI 24%, GUI 8%).

<p class="table-caption" id="tab-5" data-title="Symptoms of issue #1"><strong>Table 5.</strong> Measured symptoms of issue #1, the preferences subsystem.</p>

| Symptom | Evidence |
| :--- | :--- |
| Changes very often, by many people | CLI hub: 119 commits / 45 authors in 24 months (hotspot #1); GUI hub: 69 / 33 (hotspot #3). 1,143 commits over the class's life since 2003 |
| Large and incoherent | 2,943 + 1,465 lines; CBO 104 + 46; LCOM* 0.99; PMD `GodClass`, `TooManyMethods`, `TooManyFields`, `ExcessiveImports` (134 / 79), `CouplingBetweenObjects` in both |
| Complexity is spread wide | Cognitive 218 + 118 in total, no method above 16: the classes are hard to change because of *how many* simple members they have |
| Every change spreads (Shotgun Surgery) | A median of 10 files per commit; 427 co-changed production files in 163 packages; 92% of commits also touch another package |
| Keeps growing | 3,459 → 4,408 lines in 2 years after the 2024 split (CLI +31%, GUI +20%) |

**Root causes.**
1. **A central settings registry.** <span class="ev ev-strong">strong</span><br>The keys, defaults and property bindings of *every* feature's settings live in the hub: 118 key constants, 29 group getters. A feature cannot add a setting without editing it. **69 of 76 commits (91%) are other features' work** (34 authors: OCR, AI, OpenOffice, fetchers, …), and they also touch the feature's code (80%), its `*Preferences` model (72%) and a preferences tab (46%). Still active: 28 such commits after the project's own clean-up of 2026-06-30. Violates **Open/Closed** (every new setting is a modification) and **Single Responsibility** (one reason to change per feature group).
2. **Split by layer through inheritance.** <span class="ev ev-strong">strong</span><br>`JabRefGuiPreferences extends JabRefCliPreferences` cut the registry in two without removing it (12% of CLI-hub commits change both). The interfaces act as a service locator: one object exposes **56 preference groups** and is passed to **304 production files**. **Interface Segregation check:** the median consumer reads **1** group; 229 files read at most 2; 87 read none and only pass the object on.
3. **No extension point, so the convention is "add it to the hub".** <span class="ev ev-moderate">moderate</span><br>Nothing offers a feature-local alternative, and maintainer series made the hub *consistent* (28 of 29 getters use one pattern) while the CLI class grew by 704 lines in 24 months.

*Symptom → cause:* churn and authors ← 1, 3; size, smells and LCOM ← 1, 2; Shotgun Surgery ← 1; 304 broad dependencies ← 2.

<figure id="fig-8" data-title="Preferences: today and proposed">

![Preferences today and proposed](./report/diagrams/preferences_today_vs_proposed.svg)

<figcaption><strong>Figure 8.</strong> Preferences today (one registry that every consumer reaches through one object) and proposed (each feature owns and registers its group; consumers receive only the group they read).</figcaption>
</figure>

**Refactorings.**
- <a id="r1-1"></a>**R1.1 Move each settings group out of the hub into its feature** (Extract Class per group + registry, Strangler migration; [Figure 8](#fig-8)). 1,825 of 2,943 CLI-hub lines and 1,146 of 1,465 GUI-hub lines are in feature regions. Stored key names stay unchanged (47 migration references move with them). The hub keeps the store, the `bind*` primitives and the list of groups; this also replaces the two hand-kept `initializeAll()` lists. *Safety net:* a save/load round-trip test per group before it moves. *Success check:* hub commits that are other features' work 91% → ≈ 0 for migrated groups.
- <a id="r1-2"></a>**R1.2 Inject only the group a class needs** (Interface Segregation; scope in [Figure 9](#fig-9)). The logic layer already does it (215 files take a group, 7 the whole object); the GUI does not (115 vs 201). First the 87 pass-through classes, then the 142 one- or two-group readers; 18 composition roots keep the object. *Success check:* 229 of 304 → 0.
- <a id="r1-3"></a>**R1.3 Compose GUI and CLI preferences by delegation** (Replace Inheritance with Delegation), after [R1.1](#r1-1). *Success check:* commits changing both hubs limited to the shared store code.

```java
// R1.1: the feature owns its keys, defaults and bindings (jablib, next to DOIPreferences).
// PreferenceStore = the hub's existing get/put/bind* code; bind* keeps reset and import working.
public final class DOIPreferencesGroup implements PreferenceGroup<DOIPreferences> {
    static final String USE_CUSTOM_URI = "useCustomDOIURI"; // stored name unchanged

    public DOIPreferences create(PreferenceStore store) {
        DOIPreferences d = DOIPreferences.getDefault();
        DOIPreferences p = new DOIPreferences(
                store.getBoolean(USE_CUSTOM_URI, d.shouldUseCustom()), …);
        store.bindBoolean(p.useCustomProperty(), USE_CUSTOM_URI, d.shouldUseCustom());
        return p;
    }
}
```

<figure id="fig-9" data-title="R1.2 scope: how classes receive preferences">

![Preferences injection](./charts/11_preferences_injection.png)

<figcaption><strong>Figure 9.</strong> <a href="#r1-2">R1.2</a> scope: how classes receive preferences per layer, and how many groups each whole-object consumer reads.</figcaption>
</figure>

</div>

<div class="card">

### <span class="num">4.2</span> Issue #2: Git integration (hidden coupling)

<div class="kpis">
<div class="kpi"><span class="kv">6 of 10</span><span class="kl">hidden-coupling pairs are Git files</span></div>
<div class="kpi"><span class="kv">3</span><span class="kl">UI flows assemble the pull protocol</span></div>
<div class="kpi"><span class="kv">6</span><span class="kl">imports break the intended layering</span></div>
<div class="kpi"><span class="kv">26%</span><span class="kl">coverage of the Git UI (logic 78%)</span></div>
</div>

**Location.** `jabgui/…/gui/git/` (`GitPullAction`, `GitPushAction`, `GitAutoSync`) and `jablib/…/logic/git/` (`GitHandler`, `GitStatusChecker`, `GitRevisionLocator`, `GitSyncService`). **Coverage:** logic 78%, UI 26% (`GitPullAction` 0%, `GitPushAction` 0%, `GitAutoSync` 14%).

<p class="table-caption" id="tab-6" data-title="Symptoms of issue #2"><strong>Table 6.</strong> Measured symptoms of issue #2, the Git integration.</p>

| Symptom | Evidence |
| :--- | :--- |
| Hidden coupling | 6 of the 10 hidden-coupling pairs; 4 cross the module boundary although the UI is meant to reach Git only through `GitSyncService` / `GitStatusViewModel` |
| Changes cross modules | 10 commits changed ≥ 2 cluster files, typically in both modules (e.g. 15 `jabgui` + 11 `jablib` files for the access-token configuration) |
| Invisible to static analysis | Small classes (60–425 SLOC); one complexity smell on the UI side (`GitPullAction.execute()`, Cognitive 18); `GitPushAction` has none. Only the history shows the problem |
| The flaw is spreading | `GitAutoSync` (2026-09-06) assembles the pull protocol twice more, in a different order from the manual pull ([Figure 10](#fig-10)) |

**Root causes.**
1. **The use case is orchestrated in the UI action.** <span class="ev ev-strong">strong</span><br>`GitPullAction` runs the pull protocol itself (prepare merge → apply automatic plan → conflict dialog → apply resolved → write file → finalise → refresh) and imports 10 types from `logic.git` to do it. The service offers only the individual steps, so every protocol change is made on both sides of the module boundary. A **layering violation**: application logic in the presentation layer.
2. **Cross-cutting concerns threaded through every layer.** <span class="ev ev-moderate">moderate</span> <span class="ev-note">4 of 6 commits</span><br>Errors, authentication, repository detection and file synchronisation have no single home; 4 of the 6 shared commits after the initial build were such concerns (e.g. "Allow configuration of git PAT", "Gracefully handle JGit errors").
3. **Two parallel actions without a shared abstraction.** <span class="ev ev-moderate">moderate</span><br>Pull and push repeat the same skeleton (13 shared dependencies, no shared code), so changes are mirrored by hand: a structural DRY violation that CPD cannot see.

*Note on the data:* 4 of the 10 shared commits fall in the first 30 days of the feature (2025-08, one contributor). We treat them as the normal cost of building a feature and count only the other 6, by 5 authors over a year, as evidence.

<figure id="fig-10" data-title="The pull protocol in three UI flows">

![Git pull protocol](./charts/12_git_pull_protocol.png)

<figcaption><strong>Figure 10.</strong> The pull protocol is assembled in three UI flows. The manual pull applies automatic changes <em>before</em> asking about conflicts, so cancelling leaves them in the library; both automatic flows ask first.</figcaption>
</figure>

<figure id="fig-11" data-title="Git pull: today and proposed">

![Git pull today and proposed](./report/diagrams/git_pull_today_vs_proposed.svg)

<figcaption><strong>Figure 11.</strong> Git pull today (three UI flows call the merge internals) and proposed (one use case in <code>jablib</code>, called with a conflict strategy and options).</figcaption>
</figure>

**Refactorings.**
- <a id="r2-1"></a>**R2.1 Run the pull use case in the logic layer** (application-service method; [Figure 11](#fig-11)). `GitSyncService.pull(…)` runs the whole protocol and takes the existing `GitConflictResolverStrategy` port (GUI dialog, the unused CLI implementation, or "skip"); `GitAutoSync`'s guards become options. The step order must be decided once, in one place. *Safety net:* service-level tests (up to date, fast-forward, merge, conflicts resolved, cancelled). *Success check:* 3 places that assemble the protocol → 1.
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

</div>

<div class="card">

### <span class="num">4.3</span> Issue #3: Orphaned features (knowledge loss)

<div class="kpis">
<div class="kpi"><span class="kv">7 of 9</span><span class="kl">orphaned complex files belong to these features</span></div>
<div class="kpi"><span class="kv">78–95%</span><span class="kl">of the lines by one author</span></div>
<div class="kpi"><span class="kv">0 of 3</span><span class="kl">features have a named maintainer</span></div>
<div class="kpi"><span class="kv">6–17%</span><span class="kl">coverage (jabgui average 41%)</span></div>
</div>

**Location.** Guided walkthrough (`jabgui/…/gui/walkthrough/`), welcome tab and quick settings (`jabgui/…/gui/welcome/`), language server (`jabls`), and the smaller CAYW picker GUI (`jabsrv`). **Coverage:** walkthrough 17%, welcome tab 11%, `jabls` 6% (`jabgui` average 41%).

<p class="table-caption" id="tab-7" data-title="Symptoms of issue #3"><strong>Table 7.</strong> Measured symptoms of issue #3, the orphaned features (application code files only).</p>

| Feature | Production / test files | Owner's share of added lines | Owner's commits to the feature | Share of the two largest commits | After the owner left |
| :--- | :---: | :---: | :--- | :---: | :--- |
| Guided walkthrough | 42 / 10 | 90% | 2025-07 → 2025-08 | 79% | 26 commits, +715 lines, median 3.5 |
| Welcome tab | 18 / 3 | 78% | → 2025-10 | 74% | 34 commits, +563 lines, median 7 |
| `jabls` | 18 / 2 | 95% | 2025-08 → 2025-12 | 51% | 12 commits, +69 lines, median 5 |
| CAYW picker GUI | 7 / 3 | 78% | 2025-07 | 82% | 6 commits, +127 lines, median 3.5 |

- None of the 85 files is in the hotspot quadrant. The risk is **code without an owner**: almost 4,000 SLOC in the walkthrough, and two `jabls` methods above the Cognitive threshold next to 2 test files.
- The only static smell that bears on a cause is duplication: 326 duplicated lines in the walkthrough.

**Root causes.**
1. **Features arrive as large one-off contributions (process).** <span class="ev ev-strong">strong</span> <span class="ev-note">for authorship and commit sizes</span><br>One person wrote 78–95% of each feature in a few large commits (the walkthrough: 2,461 and 3,409 lines); both authors stopped 4 and 6 months after their first commit. That these were time-boxed programme contributions is a <span class="ev ev-hypothesis">hypothesis</span>.
2. **No ownership hand-over (process).** <span class="ev ev-moderate">moderate</span><br>Later commits by others are small and mechanical (typo checks, recipes, theme sweeps): for `jabls`, 69 lines in 11 months. The walkthrough is the exception: a maintainer improvement batch started in 2026-09.
3. **Little encoded knowledge (structural).** <span class="ev ev-strong">strong</span><br>`jabls` has 2 test files for 18 application files and no developer documentation; the walkthrough has 10 test files and a how-to, but 17% coverage.
4. **Duplication raises the entry cost (structural).** <span class="ev ev-moderate">moderate</span><br>`PanelStep` / `TooltipStep` share 4 clones (163 lines in each file).
5. **Test coverage is not tracked (process).** <span class="ev ev-strong">strong</span> <span class="ev-note">for the set-up; the effect is inferred from timing</span><br>The JaCoCo set-up in `jablib/build.gradle.kts` is commented out and the CI job `codecoverage` has `if: false`, both since the multi-project migration (#12990, 2025-04-27). All three features were merged afterwards (2025-07/08); nobody could see that the new code was 6–17% covered.

**Refactorings.**
- <a id="r3-1"></a>**R3.1 Hand over ownership** (process): a named active maintainer per feature, recorded in a `CODEOWNERS` file (the repository has none). For `jabls`, if nobody volunteers, decide whether it stays an experimental feature. *Success check:* 0 → 3 of 3 features with a named maintainer.
- <a id="r3-2"></a>**R3.2 Write down the absent authors' knowledge**: characterisation tests for the most complex untested classes (`jabls`: `DefinitionProvider`, `LspConsistencyCheck`, `LspLauncher`; walkthrough: `Trigger`, `WindowOverlay`) and a `jabls` how-to modelled on `walkthrough.md`.
- <a id="r3-3"></a>**R3.3 Remove the `PanelStep` / `TooltipStep` clone**: the 13 shared record components move into a `StepContent` record, a generic builder holds the shared setters. *Success check:* 326 duplicated lines → 0.
- <a id="r3-4"></a>**R3.4 Make feature contributions ready for hand-over** (process): a pull-request checklist for new features (how-to, tests for core classes, a second owner in `CODEOWNERS`, delivery in reviewable steps), and the existing `codecoverage` job switched back on with the unit tests in reporting mode. *Success check:* coverage of the changed code visible on every pull request.

</div>

### <span class="num">4.4</span> Other findings

<p class="table-caption" id="tab-8" data-title="Pattern check of the GUI hotspots"><strong>Table 8.</strong> The other GUI hotspots checked for cause 1 of <a href="#41-issue-1-preferences-subsystem-cost-of-change">issue #1</a>, the central settings registry. The finished reset/import series is excluded.</p>

| File | Feature / fix commits | Commits touching other packages | Lines 2024-11 → 2026-11 | Top 3 commits' share of growth | Fan-in | Verdict |
| :--- | :---: | :---: | :--- | :---: | :---: | :--- |
| `JabRefCliPreferences` | 71% / 17% | 92% | 2,239 → 2,943 | 51% | 10 | reference case |
| `JabRefFrame` | 57% / 28% | 74% | 655 → 1,014 | 35% | 2 | **same pattern** |
| `LibraryTab` | 67% / 23% | 83% | 1,192 → 1,607 | 29% | **58** | **partly**: also a central API |
| `CitationRelationsTab` | 71% / 18% | 74% | 570 → 1,149 | 38% | 1 | **partly**: planned redesign of a young feature |

- **Same symptoms, partly different causes** ([Table 8](#tab-8)). `JabRefFrame` accretes features like the preferences hub; [R1.1](#r1-1)'s idea (features register, the central class iterates) carries over to menus and actions. `LibraryTab` also needs narrower interfaces for its 58 consumers ([R1.2](#r1-2)'s idea). `CitationRelationsTab` needs no refactoring now.
- **Latent debt in the import path:** `ImportHandler` (hotspot #6, a method with Cognitive 72) and legacy parsers (`RisImporter`: one method with Cognitive 304; `RTFChars`, `BstNameFormatter`). They change rarely, so they are Fill-ins: refactor when a change touches them.
- **Feature Envy is rare and local** (5 methods, e.g. `MSBibConverter.convert` reads 21 fields of a data class): a Move Method when the code is touched.

## <span class="num">5</span> Prioritised roadmap

### <span class="num">5.1</span> Method

Each of the 11 refactorings gets a cost, a risk and an impact score ([Table 9](#tab-9)). **Risk is measured**: the unit-test line coverage of the classes the refactoring changes. **Cost and impact are judgements** against the written rules; every reason is recorded in `stage3/prioritization.csv`.

<p class="table-caption" id="tab-9" data-title="Scoring rules"><strong>Table 9.</strong> Rules for scoring the cost, risk and impact of each refactoring.</p>

| Score | 1 | 2 | 3 |
| :--- | :--- | :--- | :--- |
| **Cost** | S: ≤ 5 production files, one pull request | M: 6–30 files, an API change between modules, or a new test suite for ~10 classes | L: > 30 files or many pull requests |
| **Risk** (measured) | low: process or test-only change, or ≥ 60% coverage | medium: 30–60%, or a user-visible behaviour must be decided | high: < 30% |
| **Technical impact** | local: one class or duplicate | removes a cause behind a Stage 2 signal | removes the cause of most of the #1 hotspot's commits |
| **Business impact** | internal only | user-visible: messages, consistent behaviour, safe evolution of a visible feature | user data correctness or every new user's first run |

**Quadrants** use impact = max(technical, business): **Quick win** = cost S and impact ≥ 2; **Strategic** = cost M/L and impact ≥ 2; **Fill-in** = cost S and impact 1 (do when touching the code); **Later** = cost M/L and impact 1. Risk decides what has to exist before the change, and so the wave.

### <span class="num">5.2</span> Result

[Figure 12](#fig-12) places the 11 refactorings in the quadrants of [section 5.1](#51-method); [Table 10](#tab-10) ranks them.

<figure id="fig-12" data-title="Prioritisation matrix: cost, impact and risk">

![Prioritisation matrix](./charts/14_prioritization_matrix.png)

<figcaption><strong>Figure 12.</strong> Cost × impact quadrants; the colour gives the risk from the coverage of the changed code.</figcaption>
</figure>

<p class="table-caption" id="tab-10" data-title="Prioritised refactorings"><strong>Table 10.</strong> The 11 refactorings ranked by impact, then cost, then risk, with their quadrant and roadmap wave.</p>

| Rank | ID | Refactoring | Cost | Risk (coverage) | Impact T / B | Quadrant | Wave |
| ---: | :--- | :--- | :---: | :--- | :---: | :--- | :---: |
| 1 | [R3.1](#r3-1) | Named owners + `CODEOWNERS` | <span class="size">S</span> | <span class="risk risk-low">low</span> (process) | 2 / **3** | <span class="pill pill-qw">Quick win</span> | <span class="wave">1</span> |
| 2 | [R2.1](#r2-1) | Pull use case in the logic layer | <span class="size">M</span> | <span class="risk risk-high">high</span> (24%) + order decision | 2 / **3** | <span class="pill pill-strat">Strategic</span> | <span class="wave">3</span> |
| 3 | [R1.1](#r1-1) | Preference groups move to their features | <span class="size">L</span> | <span class="risk risk-high">high</span> (19%) | **3** / 1 | <span class="pill pill-strat">Strategic</span> | <span class="wave">3</span> |
| 4 | [R2.4](#r2-4) | ArchUnit rule for `gui.git` | <span class="size">S</span> | <span class="risk risk-low">low</span> (test rule) | 2 / 1 | <span class="pill pill-qw">Quick win</span> | <span class="wave">1</span> |
| 5 | [R3.4](#r3-4) | PR checklist + coverage in CI | <span class="size">S</span> | <span class="risk risk-low">low</span> (process) | 2 / 1 | <span class="pill pill-qw">Quick win</span> | <span class="wave">1</span> |
| 6 | [R2.2](#r2-2) | One Git failure mapping | <span class="size">S</span> | <span class="risk risk-high">high</span> (5%) | 1 / 2 | <span class="pill pill-qw">Quick win</span> | <span class="wave">1</span> |
| 7 | [R3.2](#r3-2) | Characterisation tests + how-to | <span class="size">M</span> | <span class="risk risk-low">low</span> (adds tests) | 2 / 2 | <span class="pill pill-strat">Strategic</span> | <span class="wave">2</span> |
| 8 | [R1.2](#r1-2) | Inject only the needed group | <span class="size">L</span> | <span class="risk risk-medium">medium</span> (33%) | 2 / 1 | <span class="pill pill-strat">Strategic</span> | <span class="wave">3</span> |
| 9 | [R2.3](#r2-3) | Shared action preconditions | <span class="size">S</span> | <span class="risk risk-medium">medium</span> (37%) | 1 / 1 | <span class="pill pill-fill">Fill-in</span> | <span class="wave">4</span> |
| 10 | [R3.3](#r3-3) | Remove the `PanelStep` / `TooltipStep` clone | <span class="size">S</span> | <span class="risk risk-high">high</span> (0%) | 1 / 1 | <span class="pill pill-fill">Fill-in</span> | <span class="wave">4</span> |
| 11 | [R1.3](#r1-3) | GUI preferences by delegation | <span class="size">M</span> | <span class="risk risk-high">high</span> (19%) | 1 / 1 | <span class="pill pill-later">Later</span> | <span class="wave">4</span> |

<p class="note">T / B = technical / business impact. Business impact 3: <a href="#r3-1">R3.1</a> (walkthrough and welcome tab are every new user's first run), <a href="#r2-1">R2.1</a> (manual and automatic pull leave different library states on cancel). Technical impact 3: <a href="#r1-1">R1.1</a> (removes the reason for 91% of hub commits).</p>

**Quick wins vs. strategic refactoring.**
- **Quick wins ([R3.1](#r3-1), [R3.4](#r3-4), [R2.4](#r2-4), [R2.2](#r2-2)).** Three change no production code. [R3.1](#r3-1) ranks first: it is cheap, and the risk it addresses grows while nothing is done. [R2.2](#r2-2) is cheap but its code has 5% coverage, so the new mapping class comes with its own unit test.
- **Strategic refactoring ([R2.1](#r2-1), [R1.1](#r1-1), [R3.2](#r3-2), [R1.2](#r1-2)).** The two with the highest impact are also high risk: the code they move is 19–24% covered. Neither starts before its tests exist; [R3.2](#r3-2) is the safety net of [issue #3](#43-issue-3-orphaned-features-knowledge-loss).
- **Fill-ins and Later ([R2.3](#r2-3), [R3.3](#r3-3), [R1.3](#r1-3))** go with the work they depend on.

**How firm is the result?** Moving one judged score by one step: [R3.1](#r3-1), [R2.1](#r2-1) and [R1.1](#r1-1) stay in the plan in every case (impact 3). [R2.4](#r2-4), [R3.4](#r3-4), [R2.2](#r2-2) and [R1.2](#r1-2) depend on one judgement each (they would become Fill-in or Later). A cost change only swaps Quick win and Strategic.

### <span class="num">5.3</span> Roadmap in waves

The rank says what is worth most; the waves say what can safely go first. [Figure 13](#fig-13) shows the dependencies, [Table 11](#tab-11) the entry and exit criteria.

<figure id="fig-13" data-title="Roadmap in four waves">

![Roadmap in four waves](./report/diagrams/roadmap_waves.svg)

<figcaption><strong>Figure 13.</strong> Roadmap in four waves; arrows are dependencies. Wave 2 holds the safety nets that the strategic items of wave 3 require.</figcaption>
</figure>

<p class="table-caption" id="tab-11" data-title="Waves, entry conditions and exit criteria"><strong>Table 11.</strong> The four roadmap waves, with the condition for starting each wave and the criteria for finishing it (success checks from <a href="#4-diagnostic-cards">section 4</a>).</p>

| Wave | Items | Starts when | Done when |
| :---: | :--- | :--- | :--- |
| <span class="wave">1</span> Quick wins | [R3.1](#r3-1), [R3.4](#r3-4), [R2.4](#r2-4) (frozen), [R2.2](#r2-2) | now | 3 of 3 orphaned features have a named maintainer; coverage reported on pull requests; new `gui.git` → `logic.git.merge` / `io` imports fail the build; Git failures mapped in 1 place |
| <span class="wave">2</span> Safety nets | [R3.2](#r3-2); service-level pull tests; one round-trip test per preference group | owners named (for [R3.2](#r3-2)) | the five pull cases pass at service level; every group about to move has a round-trip test; the top 5 untested `jabls` classes are tested |
| <span class="wave">3</span> Strategic | [R2.1](#r2-1); [R1.1](#r1-1) with [R1.2](#r1-2), one group at a time | its wave-2 tests exist; the pull step order is decided | pull assembled in 1 place (today 3); migrated groups no longer change the hub; their consumers take the group |
| <span class="wave">4</span> Follow-ups | [R2.4](#r2-4) strict, [R2.3](#r2-3), [R1.3](#r1-3), [R3.3](#r3-3) | the item it depends on is done | 0 frozen violations; 1 precondition helper; GUI preferences compose the CLI ones; 0 duplicated lines in the walkthrough |

**Re-measuring progress.** Every success check is a number the audit scripts produce. Re-running them on a later commit ([Appendix A](#appendix-a-artifacts-and-reproduction)) shows whether the causes are going away: hub commits that are other features' work, places that assemble the pull protocol, orphaned features without a maintainer, coverage of the issue areas.

## <span class="num">Appendix A</span> Artifacts and reproduction

<p class="table-caption" id="tab-12" data-title="Where the evidence is"><strong>Table 12.</strong> Scripts and main output files of each audit stage.</p>

| Stage | Scripts | Main outputs |
| :--- | :--- | :--- |
| 1 Data collection | `stage1/mine_git_history.py`, `git_identity.py`, `build_stage1_metrics.py`, `detect_missing_smells.py`; PMD rulesets `stage1/*.xml` | `stage1_master_java_metrics.csv` (all metrics per file), `pmd_*.csv`, `ck_*.csv`, `scc_*`, `git_*_24m.csv` |
| 2 Correlation | `stage2/analyze_stage2.py` (all thresholds in `PARAMS`) | `stage2_hotspots_all.csv`, `stage2_logical_coupling_gt70.csv`, `stage2_knowledge_loss_all.csv`, `stage2_decisions.json` |
| 3.1 Root causes | `stage3/rca_evidence.py` | `rca_*.csv`, `rca_evidence.json` |
| 3.2 Refactorings | `stage3/refactoring_scope.py` | `refactoring_catalog.csv`, `refactoring_scope.json` |
| 3.3 Prioritisation | `stage3/jacoco-init.gradle`, `stage3/prioritization.py` | `coverage_*.csv`, `prioritization.csv`, `prioritization.json` |
| Figures | `charts/generate_visuals.py` (+ `generate_stage2_charts.py`, `generate_stage3_charts.py`), `report/render_mermaid.py` | `charts/01`–`14` (all in `jabref_audit_charts.pdf`), `report/diagrams/*.svg`; interactive `dashboard.html` |

<p class="table-caption" id="tab-13" data-title="Figures and their source files"><strong>Table 13.</strong> Source file of each figure in this report.</p>

| Figure | File |
| :---: | :--- |
| [1](#fig-1), [2](#fig-2) | `charts/02_code_smell_distribution.png`, `charts/04_module_health_overview.png` |
| [3](#fig-3) | `charts/01_hotspot_matrix.png` (robustness and profile: `charts/05`, `06`) |
| [4](#fig-4) | `charts/08_coupling_pairs.png` (funnel and threshold grid: `charts/07`) |
| [5](#fig-5), [6](#fig-6), [7](#fig-7) | `charts/09_knowledge_loss.png`, `charts/13_coverage_risk.png`, `charts/10_stage3_evidence_matrix.png` |
| [8](#fig-8), [11](#fig-11), [13](#fig-13) | `report/diagrams/*.svg` (sources `*.mmd`) |
| [9](#fig-9), [10](#fig-10), [12](#fig-12) | `charts/11_preferences_injection.png`, `charts/12_git_pull_protocol.png`, `charts/14_prioritization_matrix.png` |

**Reproduction** (repository root, Python environment in `.venv`):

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
python PROGRESS/report/render_mermaid.py
python PROGRESS/report/build_toc.py --pdf PROGRESS/REPORT.pdf    # after an export: page numbers
```

The PDF of this report is produced with the VS Code extension *Markdown PDF* (yzane.markdown-pdf) using `PROGRESS/report/report.css` (fonts Inter and JetBrains Mono under the SIL Open Font License in `report/fonts/`); the settings are in `.vscode/settings.json`. `report/build_toc.py` writes the contents with page numbers, which it reads from an exported PDF, and checks that every cross-reference has a target.
