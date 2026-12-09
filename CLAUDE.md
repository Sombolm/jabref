# System Maintainability Audit & Refactoring Plan — JabRef

> **SYNC & RESULTS RULES:**
> 1. **SYNC RULE (`CLAUDE.md` <-> `GEMINI.md`):** Whenever you update progress, complete a task, record findings, or adjust the plan, you MUST update **BOTH** `CLAUDE.md` and `GEMINI.md` so they remain synchronized.
> 2. **CENTRAL RESULTS RULE:** All key results, summary tables, top findings, and stage takeaways MUST be written in ONE central, easy-to-read place: **[`PROGRESS/SUMMARY.md`](./PROGRESS/SUMMARY.md)**. Raw exports (`csv`/`json`), scripts, and charts go into `PROGRESS/stage1/`, `PROGRESS/stage2/`, `PROGRESS/stage3/`, and `PROGRESS/charts/`.
> 3. **GIT WORKFLOW:** Commit and push progress regularly to our audit fork (`Sombolm/jabref`, branch `main`). Never commit `.audit-tools/` or `.venv/`, and never submit audit commits upstream to `JabRef/jabref`.

---

## 1. Selected Scope & Toolchain

- **Target Repository:** `JabRef/jabref` (Java) — Fork: `https://github.com/Sombolm/jabref` (branch `main`)
- **Baseline Analyzed Commit:** `454ee663981cf6c51b5fc3f190fb0ed0fcdf799b` (`2026-11-18`, excludes audit setup commits)
- **Central Readable Results:** [`PROGRESS/SUMMARY.md`](./PROGRESS/SUMMARY.md)
- **Toolchain (1 primary tool per category):**
  1. **Size Metrics:** `scc` (LOC, SLOC, files, language breakdown)
  2. **Complexity Analysis:** `PMD` (Cyclomatic Complexity & Cognitive Complexity)
  3. **Dependency & Coupling Analysis:** `CK` (`mauricioaniche/ck` — LOC, WMC, DIT, CBO, LCOM, RFC)
  4. **Code Smells & Duplication Detection:** `PMD` + `PMD CPD` (God Class, Long Method, Coupling smells, Copy/Paste Detector); Shotgun Surgery & Feature Envy derived from PyDriller/CK/PMD data (`detect_missing_smells.py`)
  5. **Evolutionary & Behavioral Analysis:** `PyDriller` + `git log` (12–24 months commit history: Churn, Ownership/Bus Factor, Temporal Coupling)

---

## 2. Assignment Specification (Hierarchical)

### Objective
Conduct a comprehensive internal quality assessment of `JabRef/jabref` combining **static code analysis**, **code smell detection**, and **evolutionary (behavioral) code analysis** to identify critical maintainability bottlenecks (hotspots), determine their root causes, and propose a prioritized refactoring plan.

### Stage 1: Data Collection
Analyze the current state of `main` and Git history, extracting raw metrics across three dimensions:

- **Task 1.1: Static Code Metrics**
  - Target branch: current state of `main` (at baseline `454ee66398`)
  - Granularity: file / class level
  - Required metrics: `LOC`, `Cyclomatic Complexity`, `Cognitive Complexity`, `DIT`, `CBO`
- **Task 1.2: Code Smells Detection**
  - Scan the codebase for maintainability issues
  - Export most frequent & most severe smells (God Class / Blob, Long Method, Feature Envy / excessive coupling, Duplicated Code, Shotgun Surgery)
- **Task 1.3: Repository Evolution Metrics**
  - Time window: last **12 to 24 months** of Git commit history
  - Required metrics: **Change Frequency (Churn)**, **Code Ownership** (distinct authors & % main author), **Temporal (Logical) Coupling**

### Stage 2: Data Correlation & Hotspot Analysis
- **Task 2.1: Hotspot Identification** — Overlay Complexity (`Cognitive Complexity` / `LOC`) with `Change Frequency`; identify **top 5 critical hotspots**
- **Task 2.2: Logical Coupling Analysis** — Pairs with high co-change (`> 70%` shared commits) lacking direct architectural dependency
- **Task 2.3: Knowledge Loss Risk** — Complex core components with `Bus Factor = 1` (especially inactive authors)

### Stage 3: Root Cause Analysis (RCA) & Action Plan
Select **top 3 to 5 most critical issues** from Stage 2:
- **Task 3.1: Symptoms vs. Root Causes** — Quantitative evidence + structural/process root causes
- **Task 3.2: Refactoring Solutions** — Concrete architectural/code refactorings
- **Task 3.3: Prioritization** — Rank by Cost & Risk (unit test coverage) and Business & Technical Impact

### Deliverable: Final Audit Report
1. Executive Summary (1–5 rating + justification)
2. Methodology & Setup (URL, commit range, repo size, tool configs)
3. Data Visualizations (Complexity vs. Churn Hotspot Matrix, Code Smell distribution)
4. Diagnostic Cards (Top 3–5 Issues)
5. Prioritized Roadmap (Quick Wins vs. Strategic Refactoring)

---

## 3. Progress Tracker

- [x] **Setup:** Fork `JabRef/jabref` -> `Sombolm/jabref`, clone locally, create `PROGRESS/`, `PROGRESS/SUMMARY.md`, and synchronized `GEMINI.md` / `CLAUDE.md`
- [x] **Stage 1: Data Collection** *(completed — raw exports in `PROGRESS/stage1/`, consolidated summary in [`PROGRESS/SUMMARY.md`](./PROGRESS/SUMMARY.md))*
  - [x] Task 1.1: Static Code Metrics (`scc` v4.1.0, `CK` 0.7.0, `PMD` 7.29.0)
  - [x] Task 1.2: Code Smells & Duplication Detection (`PMD` 3,007 smells, `PMD CPD` 28 clone groups, derived detectors: `15` Shotgun Surgery files, `7` Feature Envy methods — all 5 smells named in the assignment covered)
  - [x] Task 1.3: Repository Evolution Metrics (`PyDriller` 2.12 — 4,330 non-merge commits over 24m; 1,352 bot commits excluded and e-mail aliases merged via `git_identity.py` → 2,978 human commits, 360 authors)
- [x] **Stage 2: Data Correlation & Hotspot Analysis** *(completed and reworked for reporting — `PROGRESS/stage2/analyze_stage2.py` (all thresholds in `PARAMS`, decision log `stage2_decisions.json`), decision charts `01`, `05`–`10` via `PROGRESS/charts/generate_stage2_charts.py` (all in `jabref_audit_charts.pdf`), `PROGRESS/dashboard.html` incl. Decision Lab tab (live re-run of the Stage 2 rules), summary in [`PROGRESS/SUMMARY.md`](./PROGRESS/SUMMARY.md))*
  - [x] Task 2.1: Hotspot Identification (Top 5 by M1: `JabRefCliPreferences`, `LibraryTab`, `JabRefGuiPreferences`, `JabRefFrame`, `CitationRelationsTab`; all robust, in top 10 of >= 5/6 alternative definitions; runner-up `ImportHandler` 6/6; P90 quadrants: 116 hotspots / 120 latent debt)
  - [x] Task 2.2: Logical Coupling Analysis (funnel 24,979 -> 303 -> 50 -> 26 -> 21 -> `10` hidden pairs, support >= 5 + confidence > 70%, sensitivity grid; 6 of 10 are the Git cluster, 6 cross a module boundary, each has an indirect mediator; bot-driven `JournalListMvGenerator`/`LtwaListMvGenerator` pair removed)
  - [x] Task 2.3: Knowledge Loss Risk (non-bulk, rename-following ownership; funnel 2,291 -> 604 -> 558 -> 146 -> 63 -> `9` files whose same >= 80% owner is inactive > 6m: walkthrough/welcome (Yubo Cao) and `jabls` (Philip); component Bus Factor: 28 of 110 packages = 1, 6 with inactive owner; earlier `Authors.java` / lead-maintainer BF=1 claims corrected)
  - [x] Bridge: Stage 3 candidate matrix (`stage2_stage3_candidates.csv`, 9 areas x 5 signals; Preferences subsystem and Citation relations tab hit 4/5)
- [x] **Stage 3: Root Cause Analysis (RCA) & Action Plan**
  - [x] 3.0: Issue selection (3 issues, one per risk type: #1 Preferences subsystem (2.1), #2 Git integration hidden coupling (2.2), #3 orphaned features walkthrough/welcome + `jabls` (2.3); GUI hotspots `LibraryTab` / `JabRefFrame` / `CitationRelationsTab` get a pattern check after deep-dive #1, since same symptoms do not prove the same cause)
  - [x] Task 3.1: Symptoms vs. Root Causes (`PROGRESS/stage3/rca_evidence.py` + `rca_*.csv`; validated against the task text: per-issue static symptoms (`rca_static_symptoms.csv`, only metrics that bear on each cause), causes labelled probable with evidence strength [strong/moderate/hypothesis], violated principles named where they describe a measured mechanism (#1 OCP/SRP + ISP confirmed by `rca_issue1_isp_consumers.csv`: 304 consumers read a median of 1 of 56 groups, 87 read none; #2 layering violation, structural DRY; #3 process causes, no forced principle); only causes active at the baseline are reported (rule: history is evidence, not subject; resolved causes only correct churn numbers); #1 preferences: central settings registry (91% of hub commits are other features' work, 427 co-changed files, finished per-group reset/import series of 29 commits excluded: generic mechanism since 2026-06-30 #16101, 0 such fixes since, Stage 2 top 5 unchanged without it), split by inheritance instead of by feature + ISP, no extension point; #2 initial-build burst turned into a data note, not a cause; #2 Git: use case orchestrated in UI actions, cross-cutting concerns threaded through layers, parallel pull/push without abstraction, built in a one-month burst (4 of 10 shared commits) but coupling persisted; #3 orphaned features: one-off contributions (78–95% of lines by one author), no hand-over, few tests/docs, duplication; pattern check: `JabRefFrame` same pattern, `LibraryTab` partly (hub, fan-in 58), `CitationRelationsTab` partly (redesigns of a young feature))
  - [x] Task 3.2: Refactoring Solutions (`PROGRESS/stage3/refactoring_scope.py` -> `refactoring_catalog.csv` + `refactoring_*.csv/json`, charts `11`, `12`; 11 refactorings, each tied to a 3.1 cause with a measured scope and a re-measurable success check, built on existing JabRef mechanisms (binding registry, narrow injection in logic, `GitConflictResolverStrategy`, ArchUnit): #1 R1.1 per-feature preference groups + registry (strangler, keys unchanged; also replaces the hand-kept `initializeAll()` lists), R1.2 inject groups not the locator (229 of 304 consumers read <= 2 groups; GUI 201 whole vs 115 group), R1.3 delegation instead of GUI-extends-CLI; #2 R2.1 `GitSyncService.pull(strategy)` (pull assembled in 3 UI flows in different order, incl. `GitAutoSync` 2026-09), R2.2 one failure mapping (5 handlers), R2.3 precondition helper (5 copies), R2.4 ArchUnit rule (6 violations); #3 R3.1 named owners + CODEOWNERS, R3.2 characterisation tests + jabls how-to, R3.3 PanelStep/TooltipStep clone (326 lines), R3.4 PR checklist for new features; no ranking — that is 3.3)
  - [x] Task 3.3: Prioritization (`PROGRESS/stage3/prioritization.py` + `jacoco-init.gradle` -> `coverage_*.csv`, `prioritization.csv/json`, charts `13`, `14`; unit-test coverage measured with JaCoCo 0.8.14 via a Gradle init script (JabRef's own JaCoCo set-up is disabled; build files unchanged): jablib 64.5%, jabgui 41.0%, jabls 5.8%; `LocalizationConsistencyTest` excluded (JavaFX class-init deadlock); issue areas: preference hubs 19%, gui.git 26% vs logic.git 78%, walkthrough 17%, welcome 11%, jabls 6%; risk = coverage of the changed classes, cost/impact = 1-3 judgements against written rules with reasons + one-step sensitivity; Quick wins R3.1, R3.4, R2.4 (frozen ArchUnit rule), R2.2; Strategic R2.1, R1.1 (both high risk, 19-24%), R3.2, R1.2; Fill-ins R2.3, R3.3; Later R1.3; roadmap in 4 waves: quick wins -> safety nets (pull service tests, preference round-trip tests, R3.2) -> strategic -> follow-ups)
- [x] **Deliverable: Final Audit Report** *([`PROGRESS/REPORT.md`](./PROGRESS/REPORT.md), exported with the VS Code "Markdown PDF" extension: style `PROGRESS/report/report.css`, page set-up in `.vscode/settings.json`; Mermaid diagrams pre-rendered to SVG/PNG by `PROGRESS/report/render_mermaid.py` from `PROGRESS/report/diagrams/*.mmd`; numbering: sections 1–5 + Appendix A, Figures 1–13, Tables 1–14; jabls counted as 18 application files (module/package descriptors excluded); cause #3.5 added: coverage not tracked since 2025-04-27, all three orphaned features merged after; R3.4 extended with switching the existing coverage job back on; charts 02/04 restyled and all chart titles prefixed with their task; v2 layout: compact title block (title, authors, purpose) followed by the contents (sections only) on page 1, with page numbers (`PROGRESS/report/build_toc.py`, reads Chrome's named destinations from an exported PDF), clickable cross-references to sections, figures, tables, issues and refactorings (R1.1 ...), modern style with bundled Inter / JetBrains Mono (OFL, `PROGRESS/report/fonts/`), status pills, evidence labels and KPI tiles per issue card; executive summary rewritten as a one-page brief justification ("We estimate the maintainability of JabRef as 3 out of 5"), no rating tile, Tables 1–2 reduced to short reasons, opening paragraph self-contained; "not X but Y" phrasing removed throughout (R1.2 "Inject only the needed group", R1.3 "by delegation" also in data, SUMMARY and chart 14); alternate Inter glyphs (cv11/ss03) switched off because some PDF viewers showed them as boxes; terms box at the start of section 2; 22 pages)*
  - [x] 1. Executive Summary (overall 3/5 "adequate" set by the authors; Table 1 gives per-area scores 1–5 suggested by an AI assistant (Claude) from the measurements)
  - [x] 2. Methodology & Setup
  - [x] 3. Data Visualizations
  - [x] 4. Diagnostic Cards (Top 3–5 Issues)
  - [x] 5. Prioritized Roadmap
