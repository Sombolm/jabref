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
  - [x] Task 3.3: Prioritization (`PROGRESS/stage3/prioritization.py` + `jacoco-init.gradle` -> `coverage_*.csv`, `prioritization.csv/json`, `prioritization_issues.csv`, charts `13`, `14`; unit-test coverage measured with JaCoCo 0.8.14 via a Gradle init script (JabRef's own JaCoCo set-up is disabled; build files unchanged): jablib 64.5%, jabgui 41.0%, jabls 5.8%; `LocalizationConsistencyTest` excluded (JavaFX class-init deadlock); issue areas: preference hubs 19%, gui.git 26% vs logic.git 78%, walkthrough 17%, welcome 11%, jabls 6%; revised 2026-12-09 to the assignment's definitions: technical impact = how often the team touches the code (commits in 24m to the code an item changes or protects: < 24 / 24-103 / >= 104), business impact = how much it slows feature delivery (judged), value = T + B, Quick win = cost S + risk low + value >= 3; issues ranked (Task 3.3 asks for issues): 1 Preferences (258 commits, value 6), 2 Orphaned features (97, 4), 3 Git (50, 4; swap possible for its user-visible defect); refactorings: Quick wins R3.1, R3.4, R2.4; Strategic R1.1, R3.2, R2.1; Fill-ins R2.3, R2.2, R3.3; Later R1.3, R1.2; roadmap in 4 waves: quick wins -> safety nets (pull service tests, preference round-trip tests, R3.2) -> strategic with the fill-ins on the same code -> follow-ups)
- [x] **Deliverable: Final Audit Report** *([`PROGRESS/REPORT.md`](./PROGRESS/REPORT.md) -> `PROGRESS/REPORT.pdf`, exported with the VS Code "Markdown PDF" extension: style `PROGRESS/report/report.css`, page set-up in `.vscode/settings.json`; Mermaid diagrams pre-rendered by `PROGRESS/report/render_mermaid.py`; v3 compact layout (2026-12-09, 22 -> 14 pages): checked against the assignment (DIT / Cyclomatic and Task 1.3 results added, Task 2.3 'core component' answered: none affected, issue ranking added to Task 3.3, Risk assessment per card, Quick wins = low risk); numbering: sections 1-5, Figures 1-9, Tables 1-13; Appendix A (artifacts and reproduction) dropped 2026-12-09, since reviewers do not use the audit files (they stay documented in `PROGRESS/README.md`); sections 2.1–3.5 written as continuous prose without bold paragraph lead-ins (2.1 Scope analysed version, size, history window; no fork URL, no 'baseline commit' table), page footer names the code date and commit; executive summary with the three issues and first steps (Table 2); report charts without title block in `PROGRESS/charts/report/` (coverage chart panel A only, coupling chart hidden pairs only); dropped from the report: module comparison, R1.2 scope chart, Git today/proposed diagram, roadmap diagram, figure-file table, DOI code example; contents lists sections only (`build_toc.py`, also unnumbered sections); glossary as an unnumbered table before section 1 (15 terms used in a narrower sense than usual or coined for the audit, term + meaning only; replaces the terms box of section 2); no forced page breaks, denser type, 1.6 cm side margins; orphaned features counted as 4 (walkthrough, welcome tab, jabls, CAYW picker GUI) of two authors; CPD: 4 PanelStep/TooltipStep clones, 163 lines each; area scores of Table 1 suggested by an AI assistant (Claude), noted in 2.4)*
  - [x] 1. Executive Summary (overall 3/5 "adequate" set by the authors; Table 1 gives per-area scores 1–5 suggested by an AI assistant (Claude) from the measurements)
  - [x] 2. Methodology & Setup
  - [x] 3. Data Visualizations
  - [x] 4. Diagnostic Cards (Top 3–5 Issues)
  - [x] 5. Prioritized Roadmap
- [ ] **Method review: scientific basis for every formula** *(requested 2026-12-09: every formula, threshold and concept in the report must cite a scientific source; unsourced methods are replaced and the analysis re-run even if findings change; inventory, verified references, expected effects and re-run plan in [`PROGRESS/METHOD_REVIEW.md`](./PROGRESS/METHOD_REVIEW.md); unsourced today: M1 weights, the 'robust' rule, the Shotgun Surgery heuristic, the 80% owner, the package Bus Factor, the 6-month inactivity, evidence labels, coverage risk bands, the Table 1 / 3-of-5 rating; full re-run plan with thresholds read from the sources (Alves 2010, Heitlager 2007, Avelino 2016/2019, HIST 2013, Zimmermann 2004, Google 2019) and estimated effects: hotspot top 4 stable in 18 variants, coupling unchanged, one-year inactivity shrinks issue #3 to the walkthrough/welcome tab (4 files), SIG model replaces the 3/5 rating; go-ahead given 2026-12-09)*
  - [x] Step 1 data: method-level history (1,268 change sets), full file history, unit LOC/McCabe (17,127 units), 6-line duplication 7.32%, SIG rating o (2.5, border to −), HIST 0 Shotgun Surgery / 0 Feature Envy, DOA truck factor 9 with 42 TF-1 packages of departed developers (OpenOffice, walkthrough, autocompleter); see `PROGRESS/METHOD_REVIEW.md` 4a
  - [x] Report section 2 rewritten for the sourced methods, revised after review 2026-12-09: citations only where a threshold or rule comes from the study, numbered [n] style; 2.3 data rules back to the earlier text; new Table 4 (method, selection rule, source per result; later tables renumbered 5–13); short paragraphs, lists for the open hotspot choices and the limitations; DOA formula displayed; second revision for a reader new to the audit: 2.4 explains what a threshold is and where ours come from (Table 4 as a map to the explanations), one subsection per procedure (2.5 maintainability rating, 2.6 code smells in the change history, 2.7 hotspots, 2.8 logical coupling, 2.9 knowledge loss), 2.10 limitations; then the SIG rating section dropped (authors keep their own overall rating; Table 1 and the rating re-checked against the new data at the end), duplication and coverage-risk rules explained in 2.4, sections now 2.5 smells in the change history (smells of the assignment treated as examples), 2.6 hotspots, 2.7 logical coupling, 2.8 knowledge loss, 2.9 limitations; root-cause sentence removed from 2.3 (plain version goes to the section 4 intro); limitations (2.9) checked against the new methods: HIST aligned to the 57 bulk commits (result unchanged), 2.3 says only co-change analyses skip bulk commits; authorship (DOA) excludes bot commits only, by the authors' decision, because squash-merged feature PRs exceed 30 Java files (leaving all bulk commits out would leave 442 files without author), CK fan-in limitation replaced by the interface one, new items for PMD parse failures, HIST calibration and commit-based abandonment; unnumbered References section with 9 works (Heitlager, Alves, Palomba/HIST, Tornhill, Saisana, OECD/JRC, Zimmermann, Avelino 2016, Avelino 2019); sections 1 and 3–5 and the glossary still describe the old methods until steps 2–6 are done
  - [x] Steps 2 and 4: Stage 1 under Alves thresholds (704/406/137 methods above McCabe 6/8/14, 92 Long Methods > 74 LOC, God Class 108, duplication 7.32%, HIST 0/0) and Stage 2 rewritten (`analyze_stage2.py`): hotspots by Tornhill over 18 rankings (top 4 stable: JabRefCliPreferences, JabRefGuiPreferences, JabRefGUI, LibraryTab; JabRefFrame / CitationRelationsTab tie for 5th), coupling unchanged (10 hidden pairs), knowledge loss by DOA (0 complex core files at risk; 42 truck-factor-1 packages whose developer left, walkthrough first), Stage 3 bridge with 13 areas (Preferences 5/5, OpenOffice 4/5 new); results in `PROGRESS/SUMMARY.md` 'Re-run with sourced methods'
  - [x] Cut-off and scale checks: JabRef lies inside the calibration range of every study (size, history, change sets); HIST zero kept as a limitation (pairwise rule misses the preferences hub: 51 change sets, 202 partner classes, max 9 with one); Task 2.3 complex = McCabe > 14 (Alves) instead of > 20 (SIG) by the authors' decision -> 2 complex core files whose only author left (`LibraryTab`, `Date`); report 2.8/2.9 and Table 4 updated; details in `PROGRESS/METHOD_REVIEW.md`
  - [x] Report section 3 rewritten as 'Data visualizations' (2026-12-09): Figure 1 code smell distribution (sourced smells), Figure 2 complexity vs change frequency, Figure 3 hotspot matrix (18 rankings), Table 5 top hotspots with the tie for 5th, Figure 5 DOA knowledge loss, Figure 7 evidence matrix of 13 areas; later figures renumbered 8–10; charts regenerated (`generate_stage2_charts.py`, `generate_visuals.py`), old M1–M6 charts removed; awaiting the authors' review before section 4
  - [ ] Steps 5–6: Stage 3 (issue selection, cards, prioritisation) and the report (sections 1, 3–5, glossary, charts, Table 1 and the overall rating re-checked against the new data); step 3 (SIG rating) dropped by the authors' decision
