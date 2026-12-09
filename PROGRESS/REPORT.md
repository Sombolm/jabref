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

