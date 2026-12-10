# JabRef Maintainability Audit — Consolidated Results & Findings

> This is the **single central readable summary** of all key metrics, findings, and conclusions across Stages 1–3 of the audit of `JabRef/jabref` (baseline commit `454ee663981cf6c51b5fc3f190fb0ed0fcdf799b` on `main`, `2026-11-18`).
> Raw datasets, scripts, and charts are stored in `PROGRESS/stage1/`, `PROGRESS/stage2/`, `PROGRESS/stage3/`, and `PROGRESS/charts/`.
>
> **Final audit report:** [`PROGRESS/REPORT.md`](./REPORT.md) (14 pages incl. a glossary; overall rating **3 / 5**, three diagnostic cards, issue ranking and prioritised roadmap). Export it to PDF with the VS Code "Markdown PDF" extension; the stylesheet (`report/report.css`) and page set-up are already configured in `.vscode/settings.json`.

---

## Re-run with sourced methods (2026-12-09) — current results

> Every threshold and selection rule now comes from a published study (inventory and decisions in [`METHOD_REVIEW.md`](./METHOD_REVIEW.md)). **Where this section and the older sections below disagree, this section is current**; Stage 3 and the report are being rewritten on these numbers.

**Stage 1 (Tasks 1.1, 1.2)** — `stage1/summarize_sourced_metrics.py` → `stage1_sourced_summary.json`; 17,127 methods, 207,739 LOC of production code.

| Threshold (Alves et al. 2010, 70 / 80 / 90%) | Above it | Share of the code |
| :--- | :--- | :--- |
| Cyclomatic complexity per method > 6 / 8 / 14 | 704 / 406 / 137 methods | 13.6 / 9.6 / 4.8% (benchmark: 30 / 20 / 10%) |
| Method size > 30 / 44 / 74 LOC | 772 / 344 / 92 methods | 19.1 / 11.6 / 5.0% |
| File fan-in > 10 / 22 / 56 | 228 / 107 / 40 files | — |

- CBO (primary class): median 7, P90 19, max 104; DIT: median 1, P90 2, 34 files with DIT ≥ 4 (no published thresholds; reported as distributions).
- Smells: **God Class 108** (PMD), **Long Method 92** methods in 77 files (> 74 LOC), **duplication 7.32%** of the code in identical blocks of ≥ 6 lines (6.04% without package/import lines), **Shotgun Surgery 0, Feature Envy 0** by HIST (support ≥ 0.8% of 1,254 commits, confidence ≥ 0.70; also 0 at the lowest support HIST tested). HIST compares method pairs one by one and misses a hub that changes with many classes rarely each: the `JabRefCliPreferences` constructor changed in 51 change sets with 202 classes, at most 9 times with any one. The old derived detectors (15 Shotgun Surgery files, 7 Feature Envy methods) are retired.

**Task 2.1 hotspots** (Tornhill; 18 rankings = 3 complexity measures × 3 quantiles × 2 windows; median rank):

| Position | File | Median rank | Best–worst | In top 5 of 18 | Commits 24m / 12m |
| :---: | :--- | :---: | :---: | :---: | :---: |
| 1 | `JabRefCliPreferences` | 1 | 1–1 | 18 | 119 / 79 |
| 2 | `JabRefGuiPreferences` | 2 | 2–2 | 18 | 69 / 52 |
| 3 | `JabRefGUI` | 3.5 | 3–4 | 18 | 68 / 41 |
| 3 | `LibraryTab` | 3.5 | 3–4 | 18 | 65 / 47 |
| 5 | `JabRefFrame` | 5.5 | 5–6 | 9 | 63 / 35 |
| 5 | `CitationRelationsTab` | 5.5 | 5–7 | 9 | 53 / 38 |

The top 4 are the same in all 18 rankings; `JabRefFrame` (24-month window) and `CitationRelationsTab` (12-month window) tie for fifth. Change from M1: `JabRefGUI` enters; the old top 5 all stay within the top 6.

**Task 2.2 logical coupling** — unchanged: 24,979 → 303 → 50 → 26 → 21 → **10 hidden pairs**, 6 of them in the Git integration.

**Task 2.3 knowledge loss** (DOA authorship and truck factor, Avelino et al. 2016; left = last commit ≥ 1 year before the newest, Avelino et al. 2019; bot commits excluded, bulk commits kept):
- File funnel: 2,291 production files → 114 complex (a method with cyclomatic complexity > 14, the Alves level of Task 1.1) → 10 core (fan-in > 22) → 3 with one author → **2 whose author has left: `LibraryTab` (mortenalver) and `Date` (Tobias Diez)**; the third, `NativeDesktop` (Oliver Kopp), has an active author. `LibraryTab`'s single author comes from DOA favouring the creator of a long-lived file (mortenalver created it in 2003 and made 246 changes; Tobias Diez, 139 changes, reaches 56% of the top score). With McCabe > 20 (SIG high risk, used first) the funnel ended at 0.
- System truck factor **9**; 187 of 361 packages have truck factor 1, **42 of them with a developer who has left**. Most changed in 24 months: `gui.walkthrough` (Yubo Cao, left 2025-10, 22 commits), `gui.preferences.keybindings` (Tobias Boceck, 2017, 18), `gui.welcome.components` (Yubo Cao, 16), `logic.citation` (Alexandre Crémieux, 2025-06, 15), `gui.documentviewer` (Tobias Diez, 2023, 14), `logic.openoffice.action` (antalk2, 2022, 13), `gui.autocompleter` (Tobias Diez, 12). `jabls` drops out (its author Philip is active).

**Charts (report section 3 rewritten 2026-12-09):** `02_code_smell_distribution.png` (share of code in each sourced smell + 12 files with most instances), `01_complexity_vs_change.png` (all files, cyclomatic sum × commits 24m, 70/80/90% thresholds), `05_hotspot_matrix.png` (rank of the 15 leading files in each of the 18 rankings), `09_knowledge_loss.png` (DOA funnel + TF-1 packages whose developer left), `10_stage3_evidence_matrix.png` (13 areas). The old `05_hotspot_robustness` / `06_hotspot_profile` charts (M1–M6) are removed. Smell concentration: God Classes hold 24.2% of the code, Long Methods 5.0%, complex methods 4.8%; most instances sit in importers and the OpenOffice integration (`MedlineImporter` 39), none in a hotspot. Of the 438 files above the 80% complexity threshold, 139 changed at most 5 times in 24 months.

**Task 2.3 answer (revised 2026-12-10, authorship vs maintenance):** the task's 'maintained almost exclusively by a single developer' is read two ways. Authorship (DOA, whole history): 10 complex core files → 3 with one author → 2 whose author left (`LibraryTab`, `Date`). Maintenance (non-bulk human changes in 24 months): the same 10 files → 1 changed by one person (`Author`, Oliver Kopp, once, active) → 0 whose maintainer left; `LibraryTab` was changed by 16 people, `Date` by 4. **No complex core file is maintained by a single developer today.** Single ownership is common elsewhere: 1,560 files with one author, 694 of 1,436 changed files with one person in 24 months. Code whose only author has left: 659 files, 23.6% of the code; taken over by others (Tobias Diez 145 files, changed by 98 people; mortenalver 46 / 81) vs. recent features few people touch (Yubo Cao 63 files, walkthrough + welcome tab, 13 people; antalk2 51 OpenOffice files, 6 people). Report 3.4 rewritten with Table 6 (later tables renumbered 7–14), Figure 5 redrawn; `stage2_knowledge_loss_developers.csv` new.

**Stage 3 re-run: issue selection and cards (2026-12-10).** Top 3 from the evidence matrix (signals, then commits): #1 Preferences subsystem (5/5, 253 commits), #2 OpenOffice integration (4/5, 108; new), #3 Main window = `JabRefGUI` + `LibraryTab` + `JabRefFrame` (3/5, 149; earlier only a pattern check). Dropped from the cards: Git integration (51 commits, 6 of 10 hidden pairs) and orphaned features (walkthrough 33 commits; `jabls` / CAYW no longer count as abandoned under the one-year rule); citation relations tab (57) has its growth from redesigns. Evidence for #2/#3 in `stage3/rca_new_issues.py` -> `rca_new_issues.json`, `rca_issue2_*.csv`, `rca_issue3_*.csv`:
- #2 OpenOffice: three citation engines (JStyle 2011 / layered core 2021 by antalk2, CSL 2024, BST 2026-07) share an interface `OOStyle` with only name/path/internal; 40 style-type checks in 9 files (11 each in `OOBibBase`, `OpenOfficePanel`); adding BST created 11 files and changed 11 existing ones; `BSTReferenceMarkManager` copies `CSLReferenceMarkManager` (51 shared 6-line blocks, 131 + 123 duplicated lines); CSL/BST bypass the layered core; 62 files call the LibreOffice API directly, 8.7% covered vs 47.1% for the other 78; 51 of 92 core files have only antalk2 as author (left 2022-03). Refactorings R2.1 engine interface, R2.2 merge reference-mark managers, R2.3 document port + in-memory fake, R2.4 named maintainer.
- #3 Main window: 57–67% of non-bulk commits are feature work, 74–86% also change other packages, growth +68% / +55% / +35%; `JabRefGUI` creates services itself (19 static fields, 22 injector registrations); `LibraryTab` used by 59 files that call a median of 2 of its 52 public methods (48 call at most 3); `JabRefFrame` holds shared-database reconnection and command handling; only 19 of 118 commits change more than one of the three; coverage 0% / 6.5% / 34%. Refactorings R3.1 feature modules register services, R3.2 pass consumers what they use, R3.3 extract feature logic from the frame.
- #1 Preferences: same causes as before; Shotgun Surgery label dropped (HIST finds none, the spread is shown by commit counts); hotspot ranks now #1 and #2.
Refactoring risk per refactoring (`rca_refactoring_risk.csv`, Heitlager bands on the line coverage of the code it changes): R1.1 / R1.3 19%, R1.2 33% (229 files; 40 of them get the preferences by `@Inject`, so a missing group fails only at run time), R2.1 5.1% (9 files), R2.2 4.2%, R2.3 8.7% (62 files), R3.1 0%, R3.2 35.8% (48 files), R3.3 6.5% → all high; R2.4 low (no code). Report tables show coverage and risk per refactoring; risk paragraphs keep only the order of steps and verified preconditions (unverified claims such as 'largest change', 'checked by the compiler' removed). The report no longer names audit result files.
Report: section 4 rewritten (Table 6 top 3, remarks, cards with Symptoms / Root causes / Refactoring proposals / Risk assessment by Heitlager coverage bands; evidence labels dropped); Table 2 (issues) removed from section 1; tables renumbered 1–13, Git Figure 9 removed. Section 5 still describes the old issues.

**Stage 3.3 roadmap simplified (2026-12-10).** Section 5 = intro (cost S <= 5 / M 6–30 / L > 30 changed production files; risk from coverage; impact = commits in 24 months to the changed code), issues by impact #1 preferences 253, #3 main window 149, #2 OpenOffice 108; 5.1 Quick wins (save-and-reload tests per preference group, 161 commits; tests of the shared-database reconnection in `JabRefFrame`, 63; R2.4 maintainer + `CODEOWNERS`, 36) and 5.2 Strategic refactoring in 9 ordered steps (R1.1 -> R1.2 -> R1.3, R3.1, R3.2, R3.3, R2.3 -> R2.2 -> R2.1) with cost, risk, commits and prerequisite. Dropped: scoring rules, value / quadrants / fill-ins, waves table, prioritisation matrix chart, coverage chart (3.5 now text with the coverage of the three issues). Glossary: Pull protocol, Evidence label, Wave removed; Measure of success and Strategic refactoring added. Figures 1–7, tables 1–14.

**Section 1 re-checked (2026-12-10).** Table 1: Complexity 3 -> 4 (13.6 / 9.6 / 4.8% of the code in methods above McCabe 6 / 8 / 14, against 30 / 20 / 10% in the Alves benchmark); Code smells 3 (duplication 7.3% = SIG 'o'; 108 God Classes hold 24% of the code; the earlier 'little duplication' and 'concentrated in a few places' dropped); Coupling 2 (preferences object in 304 files, `LibraryTab` in 59, hidden coupling rare: 10 pairs; earlier 'reaches most of the code' was wrong); Change and knowledge 3 (truck factor 9, no complex core file with one person, 24% of the code with an only author who left); Tests 3 (64.5 / 41.0%, issue code 0–34%, coverage not tracked: JaCoCo commented out in `jablib/build.gradle.kts`, CI job `codecoverage` `if: false`, unchanged at the baseline). Overall rating stays 3/5 (authors); paragraph rewritten without the old '116 files in the hotspot quadrant' and Git examples; active contributors by the one-year rule: 237 of 360. Caption says the scores are a judgement, not a formula. Glossary: Owner -> Author (DOA), Truck factor and Core file (fan-in > 22) added, Orphaned feature and Preference hubs removed.

**External review applied (2026-12-10).** Content, cheap variants: hotspot counts include bulk commits, now stated in 2.3 / 2.9 with the check without them in 3.2 (same six files, order CliPrefs, GuiPrefs, LibraryTab, JabRefGUI 4–6, JabRefFrame, CitationRelationsTab, ties gone; JabRefGUI has 23 of 68 bulk); business impact added to section 5 (judged, intro + column in Tables 13–14, same issue order as commits); 3.2 'same places in all 18 rankings' corrected (GUI / LibraryTab swap 3–4); median definition (mean of 9th and 10th rank); 3.4 thesis names the `Author` exception; antalk2 group renamed 'code that few people touch'; 3.6 notes the two weak preference signals (OCR pair, one package; without them 3 signals, behind OpenOffice, still in the top 3) and the package vs file level of knowledge loss; HIST: 9 rules all within one class, calibration on Xerces in 2.9; Table 1 modularity backed in 2.1 (jablib + jabgui 96% of production code, 17 ArchUnit rules); maintainer reading added to 2.8 and Table 3. Consistency: commit base labelled (Tables 6/13/14 all commits, card text non-bulk where so), R1.3 12% = 9 of 76 CLI commits, LibraryTab 59 (source search) vs 58 (CK), coupling funnel '26 pairs outside tests, 21 without module-info', 7 pairs linked by a third class + 3 by shared classes, Table 1 coverage 'main classes', Table 5 sorted with '(left)' and McCabe label, every table and figure referenced and linked, 'Commits, 24 months' headers, PDF title set, British spelling (visualisations), sentences no longer start with digits.

**Consistency pass over the whole report (2026-12-10).** Fixed: glossary 'Bulk commit' (was 'left out of ownership', but authorship keeps bulk commits); 2.4 'no threshold set by us' (bulk size and cost classes are our practical cut-offs); 3.2 'authors' -> people who changed a file (author = DOA only); 3.6 / Figure 6 area 'Main window (JabRefFrame)' renamed 'Window frame (JabRefFrame)' (clash with issue #3); Table 6 'author of half its files has left' -> 58 of 140; 'largest block of code whose only author has left' (false: walkthrough is larger) removed; card 1 KPI and R1.1 measure 91% refer to `JabRefCliPreferences` only; 'incoherent' backed by LCOM* 0.99 / 0.98; LOC vs total lines labelled; 29 vs 56 groups explained; card 2 core: antalk2 is the only author of 49 of its 92 files (51 in the whole integration, 2 outside the core: `OOError`, `NoDocumentFoundException`); all core mentions now use 49; 'top five' -> 'six top hotspots' (tie); roadmap step names match the cards. Glossary: Maintainer, Left, Signal added. Repetitions removed: truck-factor definition in 3.4, refactoring-table captions, risk-band text in the section 4 intro and the 'all three ... high risk' openings (replaced by a short verdict pointing at the table).

**Bridge to Stage 3** (`stage2_stage3_candidates.csv`, 13 areas × 5 signals): Preferences subsystem 5/5; **OpenOffice integration 4/5** (new: 140 files, 108 commits in 24 months, 13 God Classes, 58 files whose only author has left, 4 truck-factor-1 packages of antalk2); LibraryTab, JabRefFrame, Citation relations tab, Git integration, Guided walkthrough 3/5. The duplication signal fires for 12 of 13 areas and does not discriminate.

---

## Stage 1: Data Collection Summary

**Analyzed Scope:** `JabRef/jabref` (`main` at `454ee66398`), focusing static metrics & smell scans on production Java sources (`*/src/main/java`) while capturing full-repo size (`scc`) and 24-month Git history (`PyDriller`).

### 1.1 Repository Size (`scc` v4.1.0)
- **Entire Repository:** `4,073` files | `567,826` total lines | **`446,248` SLOC** | `32,335` comments | `89,243` blanks
- **Java Overall:** `3,289` files | `412,407` total lines | **`321,742` SLOC** (`72.1%` of repo SLOC)
- **Production vs. Test Java Split:**
  - Production (`*/src/main/java`): **`2,311` files**, **`208,262` SLOC**
  - Tests (`*/src/test/**`): **`966` files**, **`112,603` SLOC** (strong test footprint: ~0.54 test SLOC per main SLOC)
- Other notable file types: Properties (`36,767` SLOC — l10n bundles), JSON (`21,626` SLOC), Markdown (`16,018` SLOC), XML (`15,793` SLOC), FXML (`5,300` SLOC).

### 1.2 Static Code Metrics (`CK` 0.7.0 + `PMD` 7.29.0)
*(Extracted across `2,509` classes in `2,152` main Java files via `CK` across the 7 core modules, plus `25,098` method/class complexity records via `PMD` across `2,298` main Java files. Note: `jablib-examples` [3 files] was excluded from CK due to an Eclipse JDT `SwitchExpression` parser crash.)*

- **Aggregate CK Metrics (Class-level):**
  - **DIT (Depth of Inheritance Tree):** mean `1.40`, max **`8`**
  - **CBO (Coupling Between Objects):** mean `8.23`, max **`104`** (`JabRefCliPreferences`), followed by `LibraryTab` (`102`), `MainMenu` (`89`), `JabRefFrame` (`78`), `CitationRelationsTab` (`71`)
  - **WMC (Weighted Methods per Class):** mean `13.62`, max **`341`** (`MedlineImporter`), followed by `JabRefCliPreferences` (`302`), `BibtexParser` (`259`), `BracketedPattern` (`255`)
- **Aggregate PMD Complexity:**
  - **Total Cognitive Complexity (sum across main methods):** **`26,315`**; **max single-method Cognitive Complexity = `304`** (`RisImporter`), followed by `BracketedPattern` (`124`), `RTFChars` (`115`), `PdfContentImporter` (`98`), `AuthorListParser` (`88`), `ImportHandler` (`72`)
  - **Max single-method Cyclomatic Complexity = `148`**

#### Top 10 Production Java Files by SLOC & Static Complexity

| File | SLOC | CK WMC | CK CBO | CK DIT | PMD Cog. Sum | PMD Smells | 24m Commits |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `jablib/.../preferences/JabRefCliPreferences.java` | **2,246** | 302 | **104** | 1 | 218 | 12 | **119** |
| `jabgui/.../gui/LibraryTab.java` | **1,217** | 188 | **102** | 3 | 137 | 21 | **65** |
| `jabgui/.../preferences/JabRefGuiPreferences.java` | **1,130** | 126 | 46 | 2 | 118 | 10 | **69** |
| `jablib/.../fileformat/MedlineImporter.java` | **1,109** | **341** | 19 | 2 | **504** | **86** | 13 |
| `jablib/.../fileformat/BibtexParser.java` | 967 | 259 | 36 | 4 | 296 | 26 | 31 |
| `jabgui/.../openoffice/OOBibBase.java` | 958 | 132 | 34 | 1 | 139 | 15 | 33 |
| `jablib/.../citationkeypattern/BracketedPattern.java` | 916 | 255 | 17 | 1 | **375** | 19 | 18 |
| `jabgui/.../citationrelationtab/CitationRelationsTab.java` | 911 | 106 | 71 | 2 | 96 | 14 | **53** |
| `jablib/.../shared/DBMSSynchronizer.java` | 871 | 174 | 47 | 1 | 169 | 8 | 13 |
| `jabgui/.../frame/JabRefFrame.java` | 833 | 98 | 78 | **6** | 114 | 11 | **63** |

#### Top 5 Files by Cognitive Complexity (Sum / Peak Method)
1. `MedlineImporter.java`: sum **`504`**, max method `45`, Cyclomatic class total `339`
2. `BracketedPattern.java`: sum **`375`**, max method `124`, Cyclomatic class total `255`
3. `RisImporter.java`: sum **`304`**, max method **`304`** (single monolithic method!)
4. `BibtexParser.java`: sum **`296`**, max method `29`, Cyclomatic class total `263`
5. `ModsImporter.java`: sum **`281`**, max method `39`, Cyclomatic class total `216`

---

### 1.3 Code Smells & Duplication (`PMD` 7.29.0 + `PMD CPD`)
*(Scanned `2,298` main Java files; `3,007` violations detected across 18 design & dead-code rules.)*

| Code Smell / Rule | Count | Category |
| :--- | ---: | :--- |
| `LawOfDemeter` | 896 | Coupling: static look-ups, call chains & foreign field access (raw input for Feature Envy, see 1.3a) |
| `CyclomaticComplexity` | 377 | High Complexity |
| `CognitiveComplexity` | 297 | High Cognitive Load |
| `TooManyMethods` | 245 | Bloat / SRP Violation |
| `AvoidDeeplyNestedIfStmts` | 241 | Deep Nesting / Readability |
| `ExcessiveImports` | 204 | High Efferent Coupling |
| `CouplingBetweenObjects` | 141 | High CBO (>20) |
| `UnusedPrivateMethod` | 109 | Dead Code |
| **`GodClass`** | **108** | **Architecture / Blob** |
| `NPathComplexity` | 76 | Path Explosion |
| `UnusedFormalParameter` | 71 | Dead Code |
| `UnusedPrivateField` | 63 | Dead Code |
| `NcssCount` | 46 | **Long Method** (all 46 are method/constructor-level: 42 methods + 4 constructors) |
| `DataClass` | 43 | Anemic Domain / Data Class |
| `ExcessiveParameterList` | 43 | Long Parameter List |
| `ExcessivePublicCount` | 20 | Bloated Public API |
| `TooManyFields` | 18 | State Bloat |
| `UnusedLocalVariable` | 9 | Dead Code |

- **Top Smell-Dense Files:** `BstFunctions.java` (`115` smells, incl. `66` `LawOfDemeter`), `MedlineImporter.java` (`86`, incl. `GodClass` + `14` `CognitiveComplexity`), `ModsImporter.java` (`73`, incl. `GodClass`), `MSBibConverter.java` (`36`), `InMemoryChatHistoryCache.java` (`32`, incl. `GodClass`), `CffImporter.java` (`32`), `BibtexParser.java` (`26`, incl. `GodClass`).
- **Code Duplication (`PMD CPD`, minimum 100 tokens):** **`28` clone groups** across main Java sources:
  - Largest clone: `AllFieldsTab.java` <-> `CitationEntryReviewDialog.java` (`47` lines, `251` tokens)
  - Second largest: `PanelStep.java` <-> `TooltipStep.java` (`52` lines, `212` tokens); the two files share 4 clones in all (52 + 44 + 41 + 26 = 163 lines in each file, 326 duplicated lines)
  - `ChatHistoryMigrationV1.java` <-> `SummariesMigrationV1.java` (`39` lines, `178` tokens)
  - `GetCitedWorks.java` <-> `GetCitingWorks.java` (`49` lines, `161` tokens)

#### Coverage of the smells named in Task 1.2

| Smell named in the assignment | How it is detected | Type |
| :--- | :--- | :--- |
| God Class / Blob | PMD `GodClass` (Marinescu: WMC, ATFD, TCC) + `TooManyMethods` / `TooManyFields` | Direct |
| Long Method | PMD `NcssCount` (method-level) + `CognitiveComplexity` / `CyclomaticComplexity` | Direct |
| Duplicated Code | PMD CPD (>= 100 tokens) | Direct |
| **Shotgun Surgery** | Derived: PyDriller co-change spread + CK fan-in (1.3a) | **Derived detector** |
| **Feature Envy** | Derived: PMD `LawOfDemeter` XML report aggregated per method into ATFD / FDP (1.3a) | **Derived heuristic** |

---

### 1.3a Derived Smells: Shotgun Surgery & Feature Envy
*(PMD and CK have no rule for these two smells. Both are built as metric-based detection strategies after Lanza & Marinescu, "Object-Oriented Metrics in Practice" (2006), from data of the existing toolchain only. Script: `stage1/detect_missing_smells.py`; thresholds and counts: `stage1/missing_smells_summary.json`.)*

#### Shotgun Surgery — `15` files
*One change forces many small edits spread across other classes.*

- **Evolutionary evidence (PyDriller):** `mine_git_history.py` also exports `git_commit_files_24m.csv` (one row per human commit × baseline Java file; same 24-month window, bots excluded as described in 1.4). For each production file: `ss_distinct_partners` (distinct production files changed in the same commits), `ss_avg_partners_per_commit`, `ss_cross_module_share` (share of its commits that also touch another Gradle module). Bulk commits touching > 30 Java files are ignored, as in the temporal coupling analysis.
- **Structural evidence (CK):** `ck_fanin_max` (classes depending on the file), standing in for Marinescu's ChC; CK has no method-level call graph for CM.
- **Rule:** `commits_24m >= 10` (224 eligible files) **AND** `ss_distinct_partners >= 87` (P90 of eligible files) **AND** (`ss_cross_module_share >= 0.5` **OR** `ck_fanin_max >= 4` (P90 of all production files)).

| File | 24m Commits | Co-change Partners | Partners / Commit | Cross-module Share | Fan-in | Evidence |
| :--- | ---: | ---: | ---: | ---: | ---: | :--- |
| **`JabRefCliPreferences.java`** *(hotspot #1)* | 119 | **470** | 8.2 | **88.7%** | 2 | cross-module |
| `JabRefGUI.java` | 68 | 268 | 8.8 | 62.2% | 1 | cross-module |
| **`LibraryTab.java`** *(hotspot #2)* | 65 | 156 | 4.8 | 35.4% | 6 | high fan-in |
| `BibEntry.java` | 31 | 139 | 8.1 | 57.1% | **107** | both |
| `StringUtil.java` | 27 | 136 | 8.5 | 61.1% | 40 | both |
| `PreferencesMigrations.java` | 35 | 128 | 6.2 | 63.0% | 1 | cross-module |
| `GeneralTabViewModel.java` | 31 | 115 | 8.8 | 76.2% | 1 | cross-module |
| `ImportHandler.java` *(hotspot #6)* | 43 | 109 | 6.3 | 65.5% | 2 | cross-module |
| `BibtexParser.java` | 31 | 105 | 6.4 | 60.0% | 11 | both |
| `OOBibBase.java` | 33 | 95 | 7.4 | 74.1% | 4 | both |
| `MetaData.java` | 22 | 94 | 10.2 | 66.7% | 9 | both |
| `WebSearchTabViewModel.java` | 16 | 92 | 10.2 | **91.7%** | 2 | cross-module |
| `WebFetchers.java` | 25 | 89 | 5.8 | 38.1% | 4 | high fan-in |
| `FileUtil.java` | 27 | 88 | 7.4 | 83.3% | 9 | both |
| `CliPreferences.java` | 17 | 87 | 11.0 | **100.0%** | 5 | both |

- **Key finding — the preferences subsystem is the textbook case.** 5 of the 15 files belong to it (`JabRefCliPreferences`, `CliPreferences`, `PreferencesMigrations`, `GeneralTabViewModel`, `WebSearchTabViewModel`). Manual check of the 97 non-bulk commits of `JabRefCliPreferences`: **72%** also change another `*Preferences` class, **54%** change a GUI preference tab (`gui/preferences/**`), and 12 change `PreferencesMigrations`. Adding one preference means editing the feature's `*Preferences` class, `JabRefCliPreferences` (key, default, getter), `JabRefGuiPreferences`, a tab view model and often a migration, across `jablib` and `jabgui`. `JabRefGuiPreferences` itself (178 partners) narrowly misses the rule (cross-module share 47%, fan-in 1).
- **Second group — high fan-in model/util classes** (`BibEntry`, `StringUtil`, `MetaData`, `FileUtil`): central types whose changes ripple into many dependants. Here the spread partly reflects their role as core types rather than a design flaw. (`BibDatabaseContext` was flagged before bot filtering and now falls just below the partner threshold: 82 < 87.)
- **Limitations:** CK fan-in is computed per module and does not see references from other modules or through interfaces (hence fan-in 2 for `JabRefCliPreferences`, which is used through `CliPreferences`). Co-change partners grow with commit count, so the P90 threshold is taken among files with >= 10 commits only.

#### Feature Envy — `7` methods in `5` files
*A method uses another object's data more than its own class's.*

- **Input:** PMD `LawOfDemeter` re-run with the XML report (`stage1/pmd_lod_main.xml`, ruleset `stage1/pmd-feature-envy-ruleset.xml`). It reproduces the original scan exactly (**896** violations, same single parse error in `BindingsHelper.java`) and names the enclosing method of every violation.
- **What the 896 LawOfDemeter violations really are:** `342` static/enum/type look-ups (`IconTheme.JabRefIcons.X`), `192` call chains (Message Chains, e.g. `pdf.argumentProcessor.cliPreferences`), `21` field initializers outside methods, and only **`341` direct accesses to fields of a foreign object**. LawOfDemeter is therefore *not* a Feature Envy count by itself.
- **Rule (per method):** `fe_atfd_proxy >= 4` distinct foreign fields (ATFD > FEW, FEW = 3) **AND** `fe_fdp_proxy <= 3` distinct foreign objects (FDP <= FEW). LAA is not available from PMD, so this is a heuristic.
- **Validation:** a first version counted raw violations (`>= 5`) and gave 20 methods. Hand-checking them showed systematic false positives: one `stream().map()...` chain is reported 4–8 times (`ModsImporter`, `BibEntryTypesManager`), JavaFX API calls (`CustomEntryTypesTab`), picocli parent navigation (`PdfUpdate`), comparators (`RangeSortVisual`). Counting *distinct foreign fields* (as Marinescu's ATFD does) removed them:

| Method | Foreign fields (ATFD) | Objects (FDP) | Envied object | Verdict |
| :--- | ---: | ---: | :--- | :--- |
| `MSBibConverter.convert` | **21** | 1 | `result` (`MSBibEntry`, public-field data class) | **True positive** — logic belongs on `MSBibEntry` (Feature Envy + Data Class pair) |
| `ZoteroReferenceMark.buildReferenceMark` | 9 | 3 | `citationItem`, `citation`, `itemData` (Zotero JSON DTOs) | Borderline — mapper reading DTOs |
| `InMemoryChatHistoryCache.resolveIdentifier` | 5 | 1 | `cached` (private inner class `CachedChat`) | True positive — behaviour belongs on `CachedChat` |
| `InMemoryChatHistoryCache.load` | 4 | 1 | `cached` (`CachedChat`) | True positive |
| `EditMerge.addToCurrentGroup` | 5 | 1 | `state` (private `ScanState`) | True positive — move into `ScanState` |
| `EditMerge.checkAddToGroup` | 4 | 2 | `state` (`ScanState`) | True positive |
| `ArgumentProcessor.processArguments` | 4 | 1 | `guiCli` (picocli options holder) | Borderline — framework convention |

- **Key finding:** Feature Envy is **rare and local** in JabRef (5 true positives, all in files outside the top-5 hotspots). The coupling problem shown by the 896 LawOfDemeter violations is mostly static look-ups and message chains, not methods living in the wrong class. Feature Envy is therefore a Quick Win (Move Method) rather than a Stage 3 priority.

---

### 1.4 Repository Evolution (`PyDriller` 2.12 — 24-Month Window)
*(Window: `2024-11-18` to `2026-11-18`, ending at baseline `454ee66398`; `4,330` non-merge commits, of which **`1,352` bot commits are excluded** → **`2,978` human commits analyzed**.)*

- **Data cleaning (author identities, `stage1/git_identity.py`):** JabRef has no `.mailmap`, so raw Git e-mails split people and count bots as authors.
  - **Bots excluded** from churn, ownership and coupling: Dependabot (`1,170` commits), Renovate (`167`), GitHub Actions and other `[bot]` apps. They bump dependency versions and say nothing about human maintenance; e.g. Renovate rewrites the `//DEPS` headers of the JBang scripts in `build-support/`.
  - **Aliases merged** (union-find on the same GitHub login or the same full name of >= 2 words): `46` people use several e-mails in the full history, `15` of them among the 24-month authors (e.g. Carl Christian Snethlage: 3 addresses, one of which looked inactive). Display name = GitHub profile name.
  - **Effect:** top-5 hotspots, top churn ranking and Stage 2 knowledge-loss owners unchanged; author counts drop slightly (`JabRefCliPreferences`: 47 → 45); one >70% logical-coupling pair (`JournalListMvGenerator` <-> `LtwaListMvGenerator`) turned out to be bot-driven (see 2.2).

- **Contributor Activity:** `360` distinct human authors over 24 months; `135` active in the last 6 months (`>= 2026-05-20`).
- **Scope Touched:** `4,732` baseline files modified (`3,289` Java files; all `2,311` production Java files had >=1 commit in the 24m window).
- **Top Churn Production Files (24m / 12m commits):**
  1. `JabRefCliPreferences.java`: **`119`** (24m) / **`79`** (12m), `45` authors (main share `20.2%`)
  2. `JabRefGuiPreferences.java`: **`69`** (24m) / **`52`** (12m), `33` authors (`20.3%`)
  3. `JabRefGUI.java`: **`68`** (24m) / **`41`** (12m), `22` authors (`30.9%`)
  4. `LibraryTab.java`: **`65`** (24m) / **`47`** (12m), `19` authors (`30.8%`)
  5. `JabRefFrame.java`: **`63`** (24m) / **`35`** (12m), `31` authors (`27.0%`)
  6. `jablib/src/main/java/module-info.java`: **`59`** (24m) / **`33`** (12m), `23` authors
  7. `StandardActions.java`: **`54`** (24m) / **`28`** (12m), `33` authors
  8. `CitationRelationsTab.java`: **`53`** (24m) / **`38`** (12m), `31` authors
- **Ownership & Bus Factor Signals (24m):**
  - Median distinct authors per main Java file: `2.0` (max `45` in `JabRefCliPreferences.java`).
  - **`755`** main Java files have `Bus Factor = 1` (single distinct human author in 24m); **`795`** have main author share `>= 80%`.
  - **`157`** main Java files have a main author who has been **inactive for the last 6 months** (notably the `walkthrough/` subsystem authored primarily by `Yubo Cao`, including `PanelStep.java` and `TooltipStep.java` which also contain duplicated clones).
- **Temporal Coupling Signals:** `303` Java file pairs with `>= 5` shared commits (excluding `57` bulk commits touching `> 30` Java files). Strongest pairs already exceeding `70%` co-change include:
  - `OcrTabViewModel.java` <-> `OcrPreferences.java` (`5` shared, `71.4%` / `83.3%`)
  - `OcrTab.java` <-> `OcrTabViewModel.java` (`5` shared, `83.3%` / `71.4%`)
  - `Convert.java` <-> `GenerateBibFromAux.java` (`7` shared, `53.8%` / `77.8%`)
  - `jabsrv-cli/module-info.java` <-> `jabsrv/module-info.java` (`11` shared, `100%` of `jabsrv-cli` commits)

### Stage 1 Artifacts (`PROGRESS/stage1/`)
- `scc_summary.txt`, `scc_summary.json`, `scc_java_files.csv`
- `ck_class_metrics.csv`, `ck_file_metrics.csv`
- `pmd_smells_main.csv`, `pmd_file_smells.csv`, `pmd-smells-ruleset.xml`
- `pmd_complexity_main.csv`, `pmd_file_complexity.csv`, `pmd-metrics-ruleset.xml`
- `pmd_cpd_main.csv`
- `git_file_evolution_24m.csv`, `git_temporal_coupling_24m.csv`, `git_author_activity_24m.csv`, `git_commit_files_24m.csv`, `git_evolution_meta.json`
- Derived smells (1.3a): `shotgun_surgery_metrics.csv`, `shotgun_surgery_candidates.csv`, `feature_envy_methods.csv`, `feature_envy_candidates.csv`, `missing_smells_summary.json`, `pmd_lod_main.xml`, `pmd-feature-envy-ruleset.xml`
- `stage1_master_java_metrics.csv` (incl. `ss_*` / `fe_*` columns), `stage1_summary_stats.json`
- Scripts: `mine_git_history.py` (uses `git_identity.py` for bot filtering and alias merging), `build_stage1_metrics.py` (`--refresh-evolution` re-merges Git columns only), `detect_missing_smells.py` (run after `build_stage1_metrics.py`)

---

## Stage 2: Data Correlation & Hotspot Analysis

**Status:** Completed. Every selection in this section is produced by one script, [`stage2/analyze_stage2.py`](./stage2/analyze_stage2.py) (all thresholds in its `PARAMS` block). Every decision it takes (thresholds, funnel counts, exclusions, robustness and sensitivity results) is written to [`stage2/stage2_decisions.json`](./stage2/stage2_decisions.json).

**How to check a decision.** Each claim below has three things behind it:
- a figure that states its rule (`charts/01`, `05`–`10`, all in [`charts/jabref_audit_charts.pdf`](./charts/jabref_audit_charts.pdf));
- a table twin in `stage2/*.csv`;
- a live control in the **Decision Lab** tab of [`dashboard.html`](./dashboard.html), which re-applies the same rules in the browser. On the report setting the Lab reproduces every count below; moving a slider shows what would change.

**Data basis.** All Stage 2 numbers use the cleaned Stage 1 history (1.4), with three rules:
- **Human commits only.** Bot commits are excluded and author aliases are merged.
- **Bulk commits ignored.** Commits touching more than 30 Java files are excluded from coupling and ownership: `57` commits in 24 months (e.g. the 2025 module split and formatter runs), which make up `7,908` of the `14,447` Java file changes. They change many files for one mechanical reason, so they say nothing about which files evolve together or who knows them.
- **Population:** the `2,291` production Java files (`module-info.java` / `package-info.java` excluded).

### 2.1 Hotspot Identification (Complexity × Change Frequency)

**Method.**
- **Hotspot score (M1):** `(0.5·n(Cognitive sum) + 0.3·n(SLOC) + 0.2·n(CBO)) × n(commits 24m) × 100`, where `n(x) = log(1+x) / log(1+max)`.
  - Cognitive Complexity carries the most weight because it measures how hard code is to understand.
  - SLOC and CBO add size and coupling.
  - The log scale stops a few huge files from flattening everyone else.
- **Quadrants:** at the 90th percentile of each axis: commits `>= 9`, Cognitive sum `>= 29`.
- **Robustness:** the ranking is recomputed with five alternative definitions:
  - M2: equal weights;
  - M3: 12-month window;
  - M4: raw Cognitive × commits;
  - M5: SLOC × commits (Tornhill);
  - M6: product of percentiles.

  Decision rule: a top-5 file is **robust** if it is in the top 10 of at least 5 of the 6 definitions.

**Result: the top 5 hotspots (all in the Hotspot quadrant, all robust).** Figures: `01_hotspot_matrix.png`, `05_hotspot_robustness.png`, `06_hotspot_profile.png`.

| Rank | File | Module | Score M1 | Commits 24m (12m) | Authors | SLOC | Cog. sum (max method) | WMC | CBO | PMD smells | Top 10 in k of 6 definitions |
| :---: | :--- | :---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: |
| **#1** | `logic/preferences/JabRefCliPreferences.java` | `jablib` | **93.29** | **119** (79) | 45 | **2,246** | **218** (12) | 302 | **104** | 12 | **6/6** |
| **#2** | `gui/LibraryTab.java` | `jabgui` | **76.24** | **65** (47) | 19 | 1,217 | 137 (23) | 188 | **102** | 21 (`GodClass`) | **6/6** |
| **#3** | `gui/preferences/JabRefGuiPreferences.java` | `jabgui` | **73.00** | **69** (52) | 33 | 1,130 | 118 (16) | 126 | 46 | 10 | **6/6** |
| **#4** | `gui/frame/JabRefFrame.java` | `jabgui` | **72.14** | **63** (35) | 31 | 833 | 114 (23) | 98 | 78 | 11 (`GodClass`) | **6/6** |
| **#5** | `gui/entryeditor/citationrelationtab/CitationRelationsTab.java` | `jabgui` | **68.01** | **53** (38) | 31 | 911 | 96 (22) | 106 | 71 | 14 | **5/6** |
| *#6* | *`gui/externalfiles/ImportHandler.java`* | `jabgui` | *67.80* | *43* (29) | *22* | *738* | ***205*** *(**72**)* | *105* | *55* | *14* | ***6/6*** |

- **Robustness.** #1–#4 are in the top 10 under every definition. #5 `CitationRelationsTab` drops to rank 14 only under M6, which rewards extreme Cognitive Complexity.
  - The runner-up `ImportHandler` (#6) is also robust (6/6) and has the highest single-method Cognitive Complexity in the top 10 (`72`), so it is carried into Stage 3 as a candidate.
  - `BibtexParser` (#8) is robust as well (5/6, rank 2–3 under M4/M6).
  - The definitions disagree only on files that are large but simple (favoured by M5) or complex but rarely changed (favoured by M4/M6).
- **What makes them hot** (`06_hotspot_profile.png`):
  - The top 5 sit at or above the 98th percentile on commits, authors, SLOC, WMC, CBO and Cognitive sum.
  - The exception is static fan-in: `JabRefGuiPreferences`, `JabRefFrame` and `CitationRelationsTab` are used by only 1–2 other classes. They are change *sinks*, not widely used APIs: features land in them, not through them.
- **Quadrants** (`01_hotspot_matrix.png`):
  - `116` hotspots (complex and changing);
  - `120` latent debt (complex but stable);
  - `166` churn without complexity;
  - `1,889` stable and simple.

  The largest latent debt is in `jablib` formatting and legacy parsing: `RTFChars` (Cog `210`, 6 commits), `LayoutEntry` (`174`, 7), `BstNameFormatter` (`174`, 5), `PicaXmlParser` (`166`, 5), `BiblioscapeImporter` (`157`, 6). `MedlineImporter` (Cog `504`, the most complex file) just crosses into the hotspot quadrant with 13 commits (rank #26).
- **Package level** (`stage2_package_hotspots.csv`, packages with ≥ 3 files, score = pct(Cognitive) × pct(distinct commits)):

  | # | Package | Files | Cog. sum | Distinct commits 24m | God classes |
  | :---: | :--- | ---: | ---: | ---: | ---: |
  | 1 | `logic.importer.fetcher` | 63 | 1,207 | 101 | 8 |
  | 2 | `logic.importer.fileformat` | 26 | 3,032 | 72 | 17 |
  | 3 | `gui.groups` | 13 | 563 | 80 | 4 |
  | 4 | `gui.util` | 45 | 729 | 77 | 1 |
  | 5 | `gui.fieldeditors` | 44 | 424 | 86 | 0 |

  At package level the importer layer stands out: individually it has few top-5 files, but together it has the most complexity and steady change.
- **Data caveat:** PMD could not parse `gui/util/BindingsHelper.java`, so its Cognitive Complexity is recorded as 0. This is missing data, not simple code.

---

### 2.2 Logical Coupling (> 70% Co-Change Without a Direct Dependency)

**Method.**
- **Confidence** of a pair A, B = shared commits / commits of A (and of B). A pair qualifies if either direction is above 70%.
- **Direct dependency** is checked in both directions on the baseline source, after stripping comments and string literals:
  - `import` (including static and wildcard);
  - simple-name references to classes of the same package;
  - fully qualified references.
- **Pairs without a direct dependency** were searched for an indirect link in the same import graph: a two-hop path (A → X → B), shared dependencies, or common dependents.

**Selection funnel** (`07_coupling_funnel_sensitivity.png`, `stage2_logical_coupling_gt70.csv`):

| Step | Rule | Pairs |
| :---: | :--- | ---: |
| 1 | Java file pairs changed together in ≥ 1 non-bulk human commit | 24,979 |
| 2 | Support: ≥ 5 shared commits | 303 |
| 3 | Confidence > 70% in at least one direction | 50 |
| 4 | Both files production code (24 test pairs removed) | 26 |
| 5 | No build manifests (5 `module-info` pairs removed) | 21 |
| 6 | **No direct static dependency in either direction** | **10** |

- **Why support ≥ 5.** Without it the 70% rule is meaningless: `3,996` pairs reach > 70% with fewer than 5 shared commits, `3,818` of them with only 1–2. For example, two files created in the same commit and never touched again score 100%.
- **Sensitivity** (hidden pairs for each threshold combination, `stage2_coupling_sensitivity.csv`):
  - At 5 shared commits the count goes 35 / 19 / **10** / 1 / 0 for confidence > 50 / 60 / **70** / 80 / 90%.
  - At 3 shared commits it rises to 60 at 70%, added by pairs with only 3–4 shared commits (weaker evidence).

  The chosen setting is in the stable middle: tightening to > 80% leaves a single pair, and loosening to > 60% adds 9 pairs with weaker evidence.
- **The 10 hidden-coupling pairs** (`08_coupling_pairs.png`):

| File A | File B | Modules | Shared | Commits A / B | A→B | B→A | Indirect link found in the import graph |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | :--- |
| `jabkit/…/Convert` | `jabkit/…/GenerateBibFromAux` | jabkit | 7 | 13 / 9 | 54% | **78%** | both registered in `JabKit` (two-hop path); 9 shared dependencies |
| `jabgui/…/GitPullAction` | `jablib/…/GitHandler` | jabgui ↔ jablib | 6 | 8 / 19 | **75%** | 32% | via `GitSyncService`, `GitStatusViewModel`, `GitHandlerRegistry` |
| `jabgui/…/GitPullAction` | `jablib/…/GitStatusChecker` | jabgui ↔ jablib | 6 | 8 / 12 | **75%** | 50% | via `GitSyncService`, `GitStatusViewModel` |
| `jablib/…/GitHandler` | `jablib/…/GitRevisionLocator` | jablib | 5 | 19 / 6 | 26% | **83%** | both used by `GitSyncService`, `MergeBookkeeper` |
| `jabgui/…/GitPullAction` | `jabgui/…/GitPushAction` | jabgui | 5 | 8 / 7 | 63% | **71%** | 13 shared dependencies (same structure, no shared base class) |
| `jabgui/…/GitPushAction` | `jablib/…/GitHandler` | jabgui ↔ jablib | 5 | 7 / 19 | **71%** | 26% | via `GitSyncService`, `GitStatusViewModel`, `GitHandlerRegistry` |
| `jabgui/…/GitPushAction` | `jablib/…/GitStatusChecker` | jabgui ↔ jablib | 5 | 7 / 12 | **71%** | 42% | via `GitSyncService`, `GitStatusViewModel` |
| `jabgui/…/OcrTabViewModel` | `jablib/…/OcrMyPdfEngine` | jabgui ↔ jablib | 5 | 7 / 8 | **71%** | 63% | shared `OcrPreferences`, `OcrLanguage` |
| `jabgui/…/OOBibBase` | `jablib/…/BSTReferenceMarkManager` | jabgui ↔ jablib | 5 | 33 / 7 | 15% | **71%** | via `BSTCitationOOAdapter` |
| `jabsrv/…/CAYWResource` | `jabsrv/…/BibLatexFormatter` | jabsrv | 5 | 19 / 7 | 26% | **71%** | via `FormatterService` |

**Interpretation.**
- None of the 10 pairs is an unexplained "action at a distance". Each is coupled through an intermediary or a shared data structure, and a change to that shared contract has to be repeated on both sides.
- **6 of the 10 pairs cross a module boundary.**
- **Git integration: 6 of the 10 pairs.** The cluster is `GitPullAction`, `GitPushAction`, `GitHandler`, `GitStatusChecker` and `GitRevisionLocator`.
  - The UI actions and the low-level Git classes change together although the UI is supposed to talk only to `GitSyncService` / `GitStatusViewModel`.
  - Pull and push are two near-copies that evolve in step.
- **Excluded pairs.** The other 11 pairs above 70% are explained by a direct dependency and are not reported as hidden. Examples: `JabRefCliPreferences` → `OpenOfficePreferences`, and `OcrTab` → `OcrTabViewModel`.
- **Removed by bot filtering.** `JournalListMvGenerator` ↔ `LtwaListMvGenerator` was previously the strongest pair (22 shared commits). However, 15 of those commits were Renovate bumping the duplicated `//DEPS` headers of these JBang scripts. With human commits only it falls to 7 shared commits and 64% / 44%.

---

### 2.3 Knowledge Loss Risk (Bus Factor = 1 and Inactive Owners)

**Method.** Two levels.

*File level:* a funnel where each step is one explicit criterion (`09_knowledge_loss.png`, `stage2_knowledge_loss_all.csv` has a flag column `c_*` per step).
- **Ownership** = share of the file's non-bulk human commits in the last 24 months. Files whose 24m history consists only of bulk commits fall back to all commits (`855` files, see `ownership_basis`).
- **Whole-history confirmation** follows renames (`git log -M`). This matters because the 2025 split into `jablib` / `jabgui` / … moved every file, and a path-only history would make every file look young and single-authored.
- **Inactive** = no commit in the last 182 days before the baseline (since `2026-05-20`).

| Step | Rule | Files | With bulk commits counted |
| :---: | :--- | ---: | ---: |
| 1 | Production code files | 2,291 | 2,291 |
| 2 | Substantial: SLOC ≥ 100 | 604 | 604 |
| 3 | Complex: Cognitive sum ≥ 10 or CBO ≥ 11 (both P75) | 558 | 558 |
| 4 | Concentrated: one author ≥ 80% of the 24m commits | 146 | 49 |
| 5 | Confirmed: the **same** author ≥ 80% of the whole history | 63 | 39 |
| 6 | **That owner inactive > 6 months** | **9** | 6 |

- The last column shows why bulk commits are removed. Mass refactorings by maintainers (`4,749` of Oliver Kopp's `6,359` Java file changes in 24 months come from bulk commits) would make him the "co-author" of hundreds of files he did not design. With them excluded, three more files with genuinely single-author knowledge appear: `WalkthroughResolver`, `CitationKeyPatternSuggestionCell` and `BibtexTextDocumentService`.
- **The 9 files whose only knowledgeable author is inactive** (sorted by `risk_score` = complexity × size × inactive / core bonus):

| File | Module | SLOC | Cog | CBO | Owner (whole history) | Last commit of owner |
| :--- | :---: | ---: | ---: | ---: | :--- | :--- |
| `gui/walkthrough/utils/WalkthroughResolver` | jabgui | 165 | 25 | 17 | Yubo Cao 100% (1 author) | 2025-10-20 |
| `languageserver/util/definition/DefinitionProvider` | jabls | 118 | **32** | 12 | Philip 100% (1 author) | 2026-03-10 |
| `gui/walkthrough/declarative/sideeffect/SideEffectExecutor` | jabgui | 120 | 18 | 11 | Yubo Cao 100% (1 author) | 2025-10-20 |
| `gui/commonfxcontrols/CitationKeyPatternSuggestionCell` | jabgui | 157 | 25 | 3 | Priyanshu gupta 100% (1 author) | 2026-03-12 |
| `gui/fieldeditors/contextmenu/MoveFileSubmenuFactory` | jabgui | 135 | 13 | 12 | Ganesh 100% (1 author) | 2026-05-18 |
| `gui/walkthrough/declarative/step/TooltipStep` | jabgui | 180 | 3 | 14 | Yubo Cao 100% (1 author) | 2025-10-20 |
| `gui/welcome/quicksettings/viewmodel/OnlineServicesDialogViewModel` | jabgui | 100 | 3 | 11 | Yubo Cao 100% (1 author) | 2025-10-20 |
| `languageserver/BibtexTextDocumentService` | jabls | 107 | 5 | **23** | Philip 80% (2 authors) | 2026-03-10 |
| `languageserver/util/LspDiagnosticHandler` | jabls | 103 | 5 | 15 | Philip 80% (2 authors) | 2026-03-10 |

- 7 of the 9 files belong to **two orphaned features**:
  - the **guided walkthrough / welcome screen** of Yubo Cao (4 files; `TooltipStep` also shares two CPD clones with `PanelStep`);
  - the **language server `jabls`** of Philip (3 files).
- Only `1` file at the confirmed step is also a core file (static fan-in ≥ P90 = 10): `gui/entryeditor/EntryEditorTabModel` (fan-in 19, Oliver Kopp 100%, active).
- **Bus factor 1 with an active owner** is still a risk if that person leaves. Examples at the confirmed step: single-commit feature drops such as
  - `CitationEntryReviewDialog` (491 SLOC, Cog 49, yquanjun);
  - `BibframeImporter` (417 SLOC, Cog 59) and `BibframeExporter` (363 SLOC, Cog 39, both by Christoph);
  - `MarkdownPublicationExporter` (427 SLOC, Ujjwal Surabhi);

  and the shared-database classes `DBMSConnectionUrl` (Cog 76) and `OfflineChanges` (Oliver Kopp). The Decision Lab lists all 63.

*Component level (package):*
- **Component Bus Factor** = the smallest number of authors who together made ≥ 50% of the package's non-bulk file changes in 24 months. It is computed for `110` packages with ≥ 3 files, ≥ 300 SLOC and ≥ 10 changes (`stage2_component_bus_factor.csv`, right panel of figure 09).
- **`28` of the `110` packages have Bus Factor = 1.**
  - **`6` of them have an inactive top author:** `gui.walkthrough.declarative`, `gui.welcome.quicksettings`, `gui.welcome.components` (Yubo Cao), and `languageserver`, `languageserver.util`, `http.server.cayw.gui` (Philip). This is the same two features as at file level, now confirmed at package level.
  - **Complex packages** (Cognitive sum ≥ P75 = 200) **with Bus Factor = 1 and an active owner:**
    - `gui.openoffice` (Cog 465, Subhramit Basu Bhowmick 54%);
    - `logic.openoffice.style` (430, same author 68%);
    - `logic.shared` (358, Oliver Kopp 77%);
    - `gui.util.component` (295, Oliver Kopp 64%);
    - `logic.openoffice` (201, Hancong Zhang 61%).

    The OpenOffice/LibreOffice integration therefore depends on one or two people in both its UI and its logic.

**Corrections to the earlier version of this section.** The first Stage 2 pass used path-only history, counted bulk commits, and mixed thresholds (65% share in the summary, 80% in the script). The following earlier claims do not hold:
- `Authors.java` (Cog 120) is **not** a bus factor 1 file. It has 7 authors over its whole history; the top author has 32%, and Oliver Kopp's 100% is only the 24-month view.
- `SharedDatabasePreferences.java` has 6 authors over its whole history (top author 30%).
- `PanelStep.java` does not pass the complexity step (Cog 8, CBO < 11).
- `Walkthrough.java` has a 50% / 50% 24-month ownership.

The single-commit feature drops listed earlier are confirmed as bus factor 1, but with **active** owners.

---

### 2.4 Bridge to Stage 3: Candidate Issue Areas

Each Stage 2 signal was mapped onto 9 candidate areas, defined as file groups in `CANDIDATE_AREAS` of the script (`stage2_stage3_candidates.csv`, `10_stage3_evidence_matrix.png`). An area hits a signal if:
- **hotspot:** a file ranks ≤ 10;
- **change coupling:** a Shotgun Surgery file or a hidden pair;
- **design smell:** a God class or a method with Cog ≥ 25;
- **knowledge loss:** a confirmed bus factor 1 file;
- **duplication:** a CPD clone.

| Area | Files | SLOC | Best hotspot rank | Commits 24m | God classes | Shotgun Surgery files | Hidden pairs | BF 1 files (inactive) | Dup. lines | Signals (of 5) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: | ---: | :---: |
| Preferences subsystem | 100 | 16,451 | **1** | **253** | **8** | **5** | 1 | 1 (0) | 0 | **4** |
| Citation relations tab | 7 | 1,921 | 5 | 57 | 3 | 0 | 0 | 1 (0) | 47 | **4** |
| LibraryTab | 1 | 1,217 | 2 | 65 | 1 | 1 | 0 | 0 | 0 | 3 |
| External file import (`ImportHandler`) | 1 | 738 | 6 | 43 | 1 | 1 | 0 | 0 | 0 | 3 |
| Legacy import parsers | 5 | 3,914 | 8 | 54 | 5 | 1 | 0 | 0 | 0 | 3 |
| Git integration | 61 | 4,459 | 43 | 51 | 1 | 0 | **6** | 2 (0) | 0 | 3 |
| Guided walkthrough | 42 | 3,968 | 141 | 33 | 0 | 0 | 0 | **5 (3)** | **326** | 3 |
| Main window (`JabRefFrame`) | 2 | 1,307 | 4 | 76 | 1 | 0 | 0 | 0 | 0 | 2 |
| Language server (`jabls`) | 18 | 1,201 | 309 | 23 | 0 | 0 | 0 | 3 (3) | 0 | 1 |

This matrix is the input to Stage 3, where the 3–5 issues are chosen. The **Preferences subsystem** is the strongest candidate: rank #1 and #3 hotspots, 8 God classes, 5 Shotgun Surgery files, and 253 commits in 24 months.

### Stage 2 Artifacts, Figures & Tools
- **Script:** `stage2/analyze_stage2.py` (about 15 s; all thresholds in `PARAMS`).
- **Decision log:** `stage2/stage2_decisions.json` (parameters, funnels, exclusions, robustness, sensitivity, bulk comparison) and `stage2/stage2_summary.json`.
- **Data, Task 2.1:** `stage2_hotspots_all.csv` (all 2,291 files with M1–M6 ranks and quadrant), `stage2_hotspots_top25.csv`, `stage2_hotspot_robustness.csv`, `stage2_package_hotspots.csv`.
- **Data, Task 2.2:** `stage2_logical_coupling_gt70.csv` (21 production pairs above the thresholds, with dependency and mediator evidence), `stage2_coupling_candidates.csv` (456 pairs for what-if analysis), `stage2_coupling_sensitivity.csv`.
- **Data, Task 2.3:** `stage2_knowledge_loss_all.csv` (every file with every criterion flag), `stage2_knowledge_loss_risk.csv` (the 146 files passing step 4), `stage2_component_bus_factor.csv`.
- **Bridge to Stage 3:** `stage2_stage3_candidates.csv`.
- **Figures** (`charts/`, generated by `generate_visuals.py`, which calls `generate_stage2_charts.py`; all in `jabref_audit_charts.pdf`):

  | Figure | Shows | Task |
  | :--- | :--- | :---: |
  | `01_hotspot_matrix.png` | Complexity × change frequency, log axes, P90 quadrants, top 5 labelled | 2.1 |
  | `02_code_smell_distribution.png` | PMD + derived smell distribution | 1.2 |
  | `04_module_health_overview.png` | Module comparison | 1.x |
  | `05_hotspot_robustness.png` | Rank of every top-10 candidate under M1–M6 | 2.1 |
  | `06_hotspot_profile.png` | Percentile profile of the top 10 + package hotspots | 2.1 |
  | `07_coupling_funnel_sensitivity.png` | Selection funnel + threshold grid with the chosen cell | 2.2 |
  | `08_coupling_pairs.png` | All 21 pairs: confidence in both directions vs. 70%, dependency status | 2.2 |
  | `09_knowledge_loss.png` | File-level funnel + the 28 packages with Bus Factor 1 | 2.3 |
  | `10_stage3_evidence_matrix.png` | Candidate areas × signals | 2.4 |
  | `11_preferences_injection.png` | How classes receive preferences per layer; groups read per consumer | 3.2 (R1.2) |
  | `12_git_pull_protocol.png` | Order of the pull steps in the three UI flows that assemble it | 3.2 (R2.1) |
  | `13_coverage_risk.png` | Unit-test coverage of the issue areas and of the code each refactoring changes | 3.3 |
  | `14_prioritization_matrix.png` | Cost × value (technical + business impact), coloured by risk; stars mark quick wins | 3.3 |

- **Interactive explorer:** [`dashboard.html`](./dashboard.html) (open directly in any browser). Its tabs:
  - **Hotspot Matrix:** Hotspot score taken from Stage 2.
  - **All Classes Explorer:** all `2,291` files.
  - **Logical Coupling.**
  - **Knowledge Loss:** steps 4–6 of the 2.3 funnel, with whole-history and inactive filters.
  - **Code Smells & CPD.**
  - **3D Explorer:** any of 30 per-file metrics on X, Y, Z, colour and size, with presets and a per-class detail view. Spearman rho is recomputed live.
  - **Metric Correlations:** Spearman heatmap of the 30 metrics. Change frequency follows size and coupling: rho(commits 24m, SLOC) = 0.62, rho(commits 24m, CBO) = 0.54. Ownership concentration falls as files grow: rho(main author share, SLOC) = −0.51.
  - **Decision Lab:** live re-computation of the three Stage 2 decisions:
    - hotspot weights and window, with rank changes against M1;
    - coupling support and confidence, with funnel and pair list;
    - knowledge-loss criteria (SLOC, Cognitive, CBO, owner share, whole-history confirmation, inactive owner), with funnel and file list.

    A green / amber box shows whether the controls are on the report setting.
  - *Note:* the 3D Explorer and Metric Correlations tabs load Plotly.js 2.35.2 from the jsDelivr CDN and need an internet connection; all other tabs, including the Decision Lab, work offline. Sources: `charts/generate_dashboard.py`, `charts/explorer3d_panel.html` + `explorer3d.js`, `charts/decision_lab_panel.html` + `decision_lab.js`.

---

## Stage 3: Root Cause Analysis & Refactoring Plan

*Status: done. 3.0 (issue selection), 3.1 (symptoms vs. root causes, pattern check), 3.2 (refactoring proposals) and 3.3 (test coverage, prioritisation, roadmap in waves). Next: the final audit report.*

### 3.0 Selection of the Issues for the Deep-Dive

**Decision: 3 issues, one per type of risk found in Stage 2.** The assignment allows 3–5 issues. Three issues of different types give deeper analyses and recommendations that do not repeat each other.

**Selection criteria:**
1. **Converging evidence:** each issue is backed by ≥ 2 independent Stage 2 signals (`stage2_stage3_candidates.csv`).
2. **Coverage:** together the issues cover all three Stage 2 analyses (2.1 hotspots, 2.2 hidden coupling, 2.3 knowledge loss).
3. **Within each type, the strongest case:** ranked by evidence first, then by change frequency, since frequent change means the cost is paid most often.

| # | Type of risk | Issue | Why this one represents its type |
| :---: | :--- | :--- | :--- |
| **1** | Cost of change (hotspot, 2.1) | **Preferences subsystem**: `JabRefCliPreferences`, `JabRefGuiPreferences`, `PreferencesMigrations` | Hotspots #1 and #3 under all 6 definitions; 253 distinct commits in 24 months; 8 God classes; 5 Shotgun Surgery files; 4 of 5 signals |
| **2** | Hidden coupling (2.2) | **Git integration** (`jabgui` ↔ `jablib`) | 6 of the 10 hidden-coupling pairs; the only cluster rather than a single pair; 4 of its pairs cross the module boundary despite the `GitSyncService` layer |
| **3** | Knowledge loss (2.3) | **Orphaned features**: guided walkthrough / welcome screen (Yubo Cao) and language server `jabls` (Philip) | 7 of the 9 files whose only owner has been inactive > 6 months; confirmed at package level (6 packages with Bus Factor 1 and an inactive owner); 326 duplicated lines in the walkthrough |

**Not deep-dived, but kept in the report:**

| Area | Stage 2 evidence | Handling |
| :--- | :--- | :--- |
| `LibraryTab` (#2), `JabRefFrame` (#4), `CitationRelationsTab` (#5) | Same symptoms as issue #1: God class, high churn, many authors | **Pattern check** after deep-dive #1 (see below); own roadmap items |
| Import path: `ImportHandler` (#6, robust 6/6), legacy parsers | Method Cognitive 72 (`ImportHandler`) and 304 (`RisImporter`, one method); importer packages are #1 and #2 at package level | Roadmap item (latent debt / complexity) |
| OpenOffice integration | Complex packages with Bus Factor 1 and **active** owners | Note under issue #3 (future, not current, risk) |

**Same symptoms ≠ same cause.**
- The three GUI hotspots share the *measured symptoms* of issue #1: God class, high churn, many authors, LCOM* ≥ 0.88.
- That they share its *root cause* is a **hypothesis, not a finding**. The data already shows one difference: `LibraryTab` is used by **58** classes (static fan-in), whereas `JabRefGuiPreferences`, `JabRefFrame` and `CitationRelationsTab` are used by 1–2. `LibraryTab` may therefore be a central API / coupling hub rather than a class that features are appended to.
- **Planned check:** the evidence that identifies the root cause in deep-dive #1 will be measured on the three GUI classes with the same indicators. Each class then gets one of three verdicts: *same pattern confirmed*, *partly*, or *different cause*.

| File | Hotspot rank | Commits 24m | Authors | SLOC | Cog. sum | WMC | CBO | Static fan-in | Static fan-out | LCOM* |
| :--- | :---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `JabRefCliPreferences` | 1 | 119 | 45 | 2,246 | 218 | 302 | 104 | 10 | 84 | 0.99 |
| `JabRefGuiPreferences` | 3 | 69 | 33 | 1,130 | 118 | 126 | 46 | 2 | 56 | 0.98 |
| `LibraryTab` | 2 | 65 | 19 | 1,217 | 137 | 188 | 102 | **58** | 92 | 0.94 |
| `JabRefFrame` | 4 | 63 | 31 | 833 | 114 | 98 | 78 | 2 | 54 | 0.88 |
| `CitationRelationsTab` | 5 | 53 | 31 | 911 | 96 | 106 | 71 | 1 | 50 | 0.89 |

**Order of work:**
1. 3.1 symptoms vs. root causes for issues #1–#3, plus the pattern check.
2. 3.2 refactoring proposals.
3. 3.3 prioritisation, including test coverage of the selected code.

Test coverage is used only for ranking by cost and risk, so it is measured last.


---

### 3.1 Symptoms vs. Root Causes

**How to read this section.**
- A **symptom** is what the metrics show.
- A **root cause** is the structural or process reason that produces the symptom.
- Every root cause cites the evidence that supports it.
- Root causes are **probable**, not proven. Each carries an evidence label:
  - **[strong]** measured over all relevant commits or all relevant code;
  - **[moderate]** inferred from several indicators or from a small sample;
  - **[hypothesis]** plausible, not verified.
- Symptoms combine the Stage 1 static metrics (PMD, CK, CPD) with the Git history. Each issue shows only the static metrics that bear on its causes (`rca_static_symptoms.csv`).
- **Only causes that are active at the baseline are reported.** The audit describes the current code; history is used as evidence, not as a subject:
  - a cause found in the history must also be visible in the baseline code;
  - if the project has already removed a cause, it is not listed. The commits it produced are only used to correct the churn numbers, and the correction is stated where those numbers appear.

**Data and method.**
- Script: [`stage3/rca_evidence.py`](./stage3/rca_evidence.py) (about 40 s).
- Outputs: `stage3/rca_*.csv` and `rca_evidence.json`.
- Basis: human, non-bulk commits of the 24-month window, file histories followed across renames, and the baseline source tree.
- **Commit classification:**
  - commits touching the preferences hubs are classified by keywords in their subjects (rules in the script);
  - every classified commit is listed in `rca_issue1_hub_commits.csv`, so the classification can be checked row by row.

#### Issue #1: Preferences subsystem (cost of change)

**Symptoms (measured).**

| Symptom | Evidence |
| :--- | :--- |
| Changes very often, by many people | `JabRefCliPreferences`: 119 commits / 45 authors in 24 months (97 non-bulk). `JabRefGuiPreferences`: 69 / 33. Over its whole life (renames followed back to `JabRefPreferences`, 2003) the class has **1,143 commits**. *Correction:* 29 of the non-bulk hub commits were a finished series of per-group reset/import fixes (2025-11-20 → 2026-06-15), which ended when a generic mechanism was introduced (2026-06-30, #16101; 0 such fixes since). They are not evidence of a current cause. Without them the Stage 2 top 5 contains the same files (`JabRefGuiPreferences` and `JabRefFrame` swap places 3 and 4). |
| Large and incoherent | 2,943 + 1,465 lines (SLOC 2,246 + 1,130); CBO 104 + 46; LCOM* 0.99 (methods share almost no fields). PMD reports the same class-level size and coupling smells in both classes: `GodClass`, `TooManyMethods`, `TooManyFields`, `ExcessiveImports` (134 / 79 imports), `CouplingBetweenObjects`; the CLI class also `ExcessivePublicCount` (58 public members). |
| Complexity is wide, not deep | Cyclomatic 287 + 133 and Cognitive 218 + 118 in total, but the most complex method reaches only Cognitive 12 / cyclomatic 8 in the CLI class (`convertStringToList`) and Cognitive 16 in the GUI class (`parseCustomTabs`, its only method-level complexity smell). The classes are hard to change because of *how many* simple members they have, not because any single method is hard to understand. |
| Every change spreads (Shotgun Surgery) | Without the finished reset/import series, its 76 non-bulk commits touch a median of **10 files**. In 24 months it changed together with **427 production files in 163 packages**, and 92% of its commits also touch another package. |
| Keeps growing | Monolith 2,053 lines (2019) → 3,002 (2024). The 2024 split into CLI + GUI classes did not stop growth: 3,459 → **4,408** lines in 2 years (CLI +31%, GUI +20%). |

**Probable root causes.**

1. **A central settings registry (structural) [strong].** The persistence of *every* feature's settings lives in one class:
   - 101 + 17 key constants;
   - 29 group getters that build each feature's `*Preferences` object;
   - the code that binds every property to the backing store.

   A feature cannot add a setting without editing the hub, the hub's interface, its own `*Preferences` model and usually a preferences UI tab. That is the Shotgun Surgery pattern by construction. In design-principle terms:
   - the hub violates the **Open/Closed Principle**: it is never closed for modification, because each new feature setting is a modification of it;
   - it violates the **Single Responsibility Principle**: it has as many reasons to change as there are feature groups.

   *Evidence:*
   - **69 of the 76 commits (91%) are feature work in other areas** that needed a setting, by 34 different authors (OCR, AI, OpenOffice, shared database, fetchers, …). The 76 exclude the finished reset/import series; counted over all 97 commits the share is 71%.
   - These commits also touch the feature's code (80%), its `*Preferences` model (72%) and a preferences UI tab (46%).
   - The hub changes because the rest of the program changes, not because of its own logic.
   - The cause is still active at the baseline: after the generic reset/import mechanism was introduced (2026-06-30), feature work still produced 28 hub commits, the same pattern as before.
2. **Split by layer through inheritance instead of by feature (structural) [strong].**
   - In 2024 the monolith was split into `JabRefCliPreferences` and `JabRefGuiPreferences extends JabRefCliPreferences`. The registry was not removed, only cut in two:
     - 12% of CLI-hub commits (9 of 76, series excluded) also change the GUI hub;
     - both keep growing.
   - The interfaces act as a service locator and violate the **Interface Segregation Principle**. One object exposes **34 + 22 = 56 preference groups** and is passed to **304 production files**. Any class that receives it can read any setting, so a class's real settings dependencies cannot be seen in its constructor.
   - **ISP check** (`rca_issue1_isp_consumers.csv`): for every consumer we counted the groups it actually reads.
     - The **median consumer reads 1** of the 56 groups; 229 files (75%) read at most 2.
     - **87 files (29%) read none**. They receive the object as a constructor parameter or `@Inject` field without reading any group themselves; in the files we sampled, it is only handed on to another class.
     - Only 18 files read 6 or more. They are the wiring points (`JabRefGUI` 19; `LibraryTab`, `ImportHandler`, `JabRefFrameViewModel` 10 each) and the general preferences tab, where a broad dependency is expected.
     - The counts are an upper bound: a call to a method of the same name on another object also counts as a read.
3. **No extension point, so the convention is "add it to the hub" (process) [moderate].** The missing extension point is a fact; that contributors copy the hub pattern because of it is inferred from the indicators below.
   - New contributors follow the existing pattern (34 authors in 24 months), and nothing in the architecture offers a feature-local alternative.
   - The maintainers work on the hub: series of changes such as "Observable Preferences", the per-group reset/import fixes and "Introduce PreferencesBinding" made it *consistent*, not *smaller*. 28 of 29 getters now use the same `getDefault()` + binding pattern, while the CLI class grew by 704 lines over the 24 months.

**Symptom → cause.**
- Churn and many authors come from causes 1 and 3 (after removing the finished reset/import series, see the correction above).
- Size, the class-level PMD smells and LCOM come from causes 1 and 2.
- The "wide, not deep" complexity comes from cause 1: one small getter and binding block per group.
- The co-change spread (Shotgun Surgery) comes from cause 1.
- The broad, mostly unused dependency of 304 files on the interfaces comes from cause 2.

#### Issue #2: Git integration (hidden coupling)

**Symptoms (measured).**
- 6 of the 10 hidden-coupling pairs from Stage 2 involve 5 files: `GitPullAction`, `GitPushAction` (jabgui), `GitHandler`, `GitStatusChecker`, `GitRevisionLocator` (jablib).
- 10 commits changed ≥ 2 of these files; they typically touch both modules (e.g. 15 jabgui + 11 jablib files for the PAT configuration).
- 4 of the 6 hidden pairs cross the module boundary, although the UI is meant to reach Git through `GitSyncService` / `GitStatusViewModel`.
- **Static analysis barely sees the problem** (`rca_static_symptoms.csv`):
  - The five classes are small to mid-sized (60–425 SLOC).
  - On the UI side the only complexity smell is `GitPullAction.execute()`: Cognitive Complexity 18 of the class's 22. This is the method that runs the pull protocol (cause 1).
  - Its mirror `GitPushAction` has no PMD smell at all (SLOC 118, Cognitive 7).
  - `GitHandler` carries the most smells (cyclomatic 92; `TooManyMethods`, `ExcessiveImports`, `CouplingBetweenObjects`, 3 × `CyclomaticComplexity`, e.g. `initAndCommit` with 14). These reflect its role as the general JGit wrapper rather than the pull/push contract.
  - The coupling is therefore visible only in the history. A purely static audit would not flag this issue.

**Probable root causes.**

1. **The use case is orchestrated in the UI action, not in the service (structural) [strong].**
   - `GitPullAction` runs the whole pull protocol itself: `GitSyncService.prepareMerge` → `GitMergeApplier.applyAutoPlan` → conflict dialog → `applyResolved` → `GitFileWriter.write` → `finalizeMerge` → status refresh.
   - To do this it imports **10 types (2 static) from `logic.git`**: plans, conflicts, bookkeeping results, the writer and the registry.
   - The service exposes steps, not the use case, so any change to the merge protocol must be made on both sides of the module boundary. That is the hidden contract behind the co-change.
   - Still active at the baseline: `GitAutoSync` (2026-09-06) assembles the pull protocol twice more in the UI layer, and not in the same order (3.2, figure `12`).
   - In design terms this is a **layering violation**: application logic (the order of the pull steps and their failure handling) lives in the presentation layer, and the logic layer offers no single entry point for the use case.
2. **Cross-cutting concerns are threaded through every layer (structural) [moderate: 4 of 6 commits, a small sample].** Error handling, authentication, repository detection and file synchronisation have no single home.
   - `GitPullAction` and `GitPushAction` each have their own error dispatch (3 exception branches each, the same dialogs).
   - **4 of the 6 shared commits after the initial build were such concerns:**
     - "No exception if file is not within a git repository";
     - "Allow configuration of git PAT";
     - "Fix external file modification warnings during Git merge";
     - "Gracefully handle JGit errors".

     Each changed UI actions and library classes together.
3. **Two parallel actions without a shared abstraction (structural) [moderate: the shared skeleton is read from the code, its effect rests on 5 commits].**
   - Pull and push repeat the same skeleton: check the open library and file path, create `GitStatusViewModel`, create `GitSyncService`, run a `BackgroundTask`, show error dialogs.
   - They share 13 dependencies and no base class, so changes are mirrored by hand (5 shared commits, 63% / 71%). The same skeleton is maintained twice (a DRY violation at the level of structure, not of copied lines: CPD finds no clone).
**Note on the data: the initial build is not counted as evidence.**
- 7 of the 8 cluster classes were created between **2025-08-01 and 2025-08-29** by one contributor (Wanling); the 2021 `GitHandler`, originally for systematic literature reviews, was extended for the new use cases.
- 4 of the 10 shared commits fall in these first 30 days. Co-changes while a feature is being built are its normal cost, not a cause that is active today.
- The other 6 commits (2025-09 → 2026-09, 5 different authors) show that **the coupling persisted after the feature stabilised**. They carry the evidence for causes 1–3.

#### Issue #3: Orphaned features (knowledge loss)

**Symptoms (measured).**

| Feature | Prod. / test files¹ | Owner, share of added lines | Owner active | Two largest commits, share of all added lines | After the owner left: commits by others, lines added, median lines/commit |
| :--- | :---: | :--- | :--- | :---: | :--- |
| Guided walkthrough | 42 / 10 | Yubo Cao, **90%** | 2025-07-03 → 2025-08-30 | 79% | 26 commits, +715 lines, median 3.5 |
| Welcome tab / quick settings | 18 / 3 | Yubo Cao, **78%** | → 2025-10-20 | 74% | 34 commits, +563 lines, median 7 |
| Language server `jabls` | 18 / **2** | Philip, **95%** | 2025-08-01 → 2025-12-24 | 51% | 12 commits, **+69 lines**, median 5 |
| CAYW picker GUI (`jabsrv`) | 7 / 3 | Philip, 78% | 2025-07-01 → 2025-07-11 | 82% | 6 commits, +127 lines, median 3.5 |

¹ Application code only: `module-info.java` and `package-info.java` are not counted, the same rule as in Stage 1.

**Static view per feature** (`rca_static_symptoms.csv`):

| Feature | SLOC | Most complex method (Cognitive / cyclomatic) | Methods over the Cognitive threshold (15) | CPD duplicated lines |
| :--- | ---: | :--- | ---: | ---: |
| Guided walkthrough | 3,968 | `NodeResolver.action()` 25 / 1 | 3 | **326** |
| Welcome tab / quick settings | 1,617 | `EntryTableConfigurationDialogViewModel.saveSettings()` 6 / 5 | 0 | 0 |
| Language server `jabls` | 1,217 | `BibDefinitionProvider.provideDefinition()` 24 / 11 | 2 | 0 |
| CAYW picker GUI (`jabsrv`) | 374 | `SelectedItemsContainer.setup()` 8 / 1 | 0 | 0 |

- The code is not unusually complex. A few methods exceed the Cognitive threshold, and none of the 85 files falls in the Stage 2 hotspot quadrant: 74 are stable & simple, 6 are latent debt, 5 change often without being complex.
- The risk is **code without an owner**:
  - the walkthrough is almost 4,000 SLOC;
  - in `jabls`, two methods above the Cognitive threshold sit next to only 2 test files.
- The only static smell that bears on a cause is the walkthrough's duplication (cause 4).

**Probable root causes.**

1. **Features arrive as large one-off contributions (process) [strong for authorship and commit sizes; the explanation by student programmes is a hypothesis].**
   - Each feature was written almost entirely by one person (78–95% of all added lines) in a few large commits; the two largest carry 51–82% of the code. For example, the walkthrough's "Implementation of walkthrough infrastructure" added 2,461 lines and "Walkthrough fixes" 3,409 lines in 37 files.
   - Both authors stopped contributing about **4 months (Yubo Cao) and 6 months (Philip) after their first commit**.
   - The pattern is typical of time-boxed contributions such as student programmes; we did not verify the authors' affiliation.
2. **No ownership hand-over after the author leaves (process) [moderate: the later commits are measured, the missing working knowledge is inferred from them].**
   - The later commits by others are small and mostly mechanical: typo checks, OpenRewrite recipes, theme and CSS sweeps, single bug fixes. For `jabls` that is 12 commits and 69 lines in 11 months.
   - Nobody has built up working knowledge of the feature's design, so the code is maintained but not owned.
   - **Exception:** in September 2026 several maintainers started a walkthrough improvement batch (Christoph, Carl Christian Snethlage, Oliver Kopp, Marius Hanl). This is the beginning of a hand-over for the walkthrough, but not for `jabls`.
3. **Little encoded knowledge to fall back on (structural) [strong].**
   - `jabls` has 2 test files for 18 application code files and no developer documentation in `docs/`.
   - The walkthrough has more: 10 test files and a 75-line how-to (`docs/code-howtos/walkthrough.md`). Its measured line coverage is still low.
   - Measured line coverage (3.3): walkthrough 17%, welcome tab 11%, `jabls` 6%, against a `jabgui` average of 41%.
   - Tests and docs are the only form in which an absent author's knowledge survives.
4. **Duplication raises the entry cost (structural, walkthrough) [moderate: the clones are measured, the higher entry cost is inferred].** 326 duplicated lines (CPD), e.g. `PanelStep` / `TooltipStep` share two clones, so a newcomer has to understand and change several near-copies.
5. **Test coverage is not tracked (process) [strong for the set-up; that it let the features in with few tests is inferred from timing].**
   - JabRef has no coverage measurement. The JaCoCo configuration in `jablib/build.gradle.kts` is commented out, and the CI job `codecoverage` in `.github/workflows/tests-code.yml` has `if: false`.
   - Both were switched off in the multi-project build migration (#12990, 2025-04-27) and are still off at the baseline, 19 months later.
   - All three orphaned features were merged after that date (July–August 2025). Neither the author nor a reviewer could see that the new code was 6–17% covered.

#### Pattern check: do the GUI hotspots share the cause of issue #1?

The indicators that identified cause 1 of issue #1 were measured on the three GUI hotspots (`rca_pattern_check.csv`):
- where changes come from;
- whether the class grows by many small additions;
- whether it is a sink or a hub.

| File | Non-bulk commits | Commits touching other packages | Co-changed packages | Feature / fix commits | Lines 2024-11 → 2026-11 | Top 3 commits' share of growth | Static fan-in | Verdict |
| :--- | ---: | ---: | ---: | :---: | :--- | ---: | ---: | :--- |
| `JabRefCliPreferences` | 76 | 92% | 162 | 71% / 17% | 2,239 → 2,943 (+31%) | 51% | 10 | reference case |
| `JabRefGuiPreferences` | 38 | 89% | 74 | 61% / 13% | 1,220 → 1,465 (+20%) | 58% | 2 | same pattern (part of #1) |
| `LibraryTab` | 48 | 83% | 78 | 67% / 23% | 1,192 → 1,607 (+35%) | 29% | **58** | **partly** |
| `JabRefFrame` | 47 | 74% | 71 | 57% / 28% | 655 → 1,014 (+55%) | 35% | 2 | **same pattern confirmed** |
| `CitationRelationsTab` | 34 | 74% | 58 | 71% / 18% | 570 → 1,149 (+102%) | 38% | 1 | **partly** |

- *Reading the reference rows:* all rows leave out the finished reset/import series. Without it, the largest remaining commits of the two preferences hubs are restructurings that rewrite existing lines (e.g. "Migrate JabRefGuiPreferences to PreferenceBindings", 459 lines added and 476 removed), so the growth column says little about the hubs themselves. For them the decisive indicator is the share of feature work.
- **Shared by all three:** they change mainly for feature work elsewhere (57–71% of commits), most commits also touch other packages (74–83%), and they grow by many small additions (the 3 largest commits explain only 29–38% of the growth). This is the *accretion* cause of issue #1.
- **`JabRefFrame`** shows the same pattern. As the main window it is where features are wired in (menus, dialogs, shared-database reconnection, key bindings), and it is a sink (fan-in 2).
- **`LibraryTab`** differs in one important way: **58 classes depend on it**. It is also a central API, so changes ripple *outwards*, not only in. The refactoring has to handle its consumers (e.g. narrower interfaces), not only split the class.
- **`CitationRelationsTab`** doubled in two years mainly through product decisions about a young feature: it merged with "Citation information" (+212 lines), went through a "Rework Citations Tab" and gained DOI lookup and caching. Part of its churn is planned redesign, not uncontrolled accretion.

**Artifacts (`PROGRESS/stage3/`):** `rca_evidence.py`, `rca_evidence.json`, `rca_static_symptoms.csv`, `rca_issue1_isp_consumers.csv`, `rca_issue1_hub_commits.csv`, `rca_issue1_size_history.csv`, `rca_issue2_git_shared_commits.csv`, `rca_issue3_feature_history.csv`, `rca_pattern_check.csv`.

### 3.2 Refactoring Solutions

**How to read this section.**
- Each refactoring removes one numbered root cause from 3.1 and names the technique it uses.
- Scope and baselines are measured on the baseline code by [`stage3/refactoring_scope.py`](./stage3/refactoring_scope.py); the full catalog is `refactoring_catalog.csv`.
- Each refactoring has a **success check**: a metric that the audit scripts can measure again after the change.
- This section does not rank. Cost, risk (test coverage) and order are decided in 3.3.

**Design rule: build on what JabRef already has.** Before proposing anything we looked for existing mechanisms in the code. Four exist, and the proposals reuse them instead of introducing new ones:

| Existing mechanism | Where | Reused by |
| :--- | :--- | :--- |
| Generic reset / import over registered property bindings (`bindCustom`, `allBindings`), introduced 2026-06-30 (#16101) | `JabRefCliPreferences` | R1.1 |
| Injecting a single settings group (e.g. `FilePreferences`) instead of the whole preferences object. This is already the norm in the logic layer: 215 files take a group, 7 the whole object | logic layer | R1.2 |
| A conflict-resolution port `GitConflictResolverStrategy` with a GUI and a CLI implementation; the CLI one is used nowhere | `logic.git.conflicts` | R2.1 |
| ArchUnit layer rules (`doNotUseGuiInLogic`, …) in 3 architecture test classes | `test-support`, `jablib`, `jabgui`, `jabsrv` | R1.2, R2.4 |

#### Overview

| ID | Refactoring | Technique | Removes cause (3.1) | Success check: baseline → target |
| :--- | :--- | :--- | :---: | :--- |
| **R1.1** | Move each settings group out of the hub into its feature | Extract Class per group + registry | #1: 1, 3 | Hub commits that are other features' work: **91% → ≈ 0** for migrated groups |
| **R1.2** | Inject the group a class needs, not the whole preferences object | Interface Segregation: narrow constructor parameters | #1: 2 | Whole-object consumers reading ≤ 2 groups: **229 of 304 → 0** (18 composition roots keep it) |
| **R1.3** | Compose GUI and CLI preferences by delegation | Replace Inheritance with Delegation | #1: 2 | Commits changing both hubs: **12% → only store infrastructure** |
| **R2.1** | Run the pull use case in the logic layer | Application-service method `GitSyncService.pull(…)` using the existing strategy port | #2: 1 | Places that assemble the pull protocol: **3 → 1** |
| **R2.2** | Turn Git failures into user messages in one place | Extract Class (one failure mapping) | #2: 2 | Places that map a Git failure to a message: **5 → 1** |
| **R2.3** | Share the action preconditions by composition | Extract helper object (no new base class) | #2: 3 | Copies of the "No library open" check: **5 → 1** |
| **R2.4** | Guard the layer boundary with an architecture rule | ArchUnit rule | #2: lasting cause | `gui.git` imports of `logic.git.merge` / `logic.git.io`: **6 → 0** |
| **R3.1** | Hand over ownership of each orphaned feature | Process: named maintainer + `CODEOWNERS` | #3: 2 | Orphaned features with a named active maintainer: **0 of 4 → 4 of 4** |
| **R3.2** | Write down the absent author's knowledge | Characterisation tests + developer how-to | #3: 3 | `jabls`: Cognitive Complexity in classes without a test: **119 of 144 → top 5 classes covered** |
| **R3.3** | Remove the `PanelStep` / `TooltipStep` clone | Extract shared step content (composition) + generic builder | #3: 4 | CPD duplicated lines in the walkthrough: **326 → 0** |
| **R3.4** | Make large feature contributions ready for hand-over | Process: PR checklist for new features + coverage in CI | #3: 1, 5 | Features with a how-to and a second owner: **1 of 4 / 0 of 4 → all new features** |

#### Issue #1: Preferences subsystem

**Today and proposed** (R1.1–R1.3):

![Preferences: today and proposed (R1.1–R1.3)](./report/diagrams/preferences_today_vs_proposed.svg)

*Diagram source: [`report/diagrams/preferences_today_vs_proposed.mmd`](./report/diagrams/preferences_today_vs_proposed.mmd), rendered by `report/render_mermaid.py`.*

**R1.1 Move each settings group out of the hub into its feature.**
- *Change.*
  - Each group's `// region` block (key constants, the getter that reads the defaults and binds the properties) moves into a small `XxxPreferencesGroup` class next to the feature's `XxxPreferences` model.
  - The hub keeps only the backing-store access, the `bind*` primitives and the list of registered groups, so it becomes a registry.
- *Scope.* 1,825 of the 2,943 CLI-hub lines (62%) and 1,146 of the 1,465 GUI-hub lines (78%) are in regions named after a feature. The largest are `CitationKeyPatternPreferences` (187 lines), `ImporterPreferences` (155) and `ExportPreferences` (152).
- *Constraint.* The stored key names must not change, otherwise users lose their settings. 47 references from migrations (`PreferencesMigrations`, `GrobidUrlMigration`, `PreviewPreferences`) move with the keys.
- *Migration (Strangler).*
  - One group per pull request, starting with small leaf groups (DOI, Owner, Timestamp) and ending with the large ones.
  - The hub and the registry coexist until the last group has moved, so every step can ship.
- *Side effect.* The registry also replaces the two lists that name every group by hand today (`initializeAll()`: 29 + 20 groups) and the 2 groups handled as special cases in `clear()` / `importPreferences()` (CiteDrive, SharedDatabase).
- *Safety net.* One round-trip test per group, written before the move: store → import → equal, and reset → defaults.
- *Success check.* The share of hub commits that are other features' work, 91% today (finished reset/import series excluded), falls to ≈ 0 for migrated groups. A new setting then touches the feature and its preferences tab, not the hub.

```java
// jablib, next to DOIPreferences: the feature owns its keys, defaults and bindings
public final class DOIPreferencesGroup implements PreferenceGroup<DOIPreferences> {
    static final String USE_CUSTOM_URI = "useCustomDOIURI"; // stored name unchanged
    static final String BASE_URI = "baseDOIURI";

    @Override
    public DOIPreferences create(PreferenceStore store) {   // PreferenceStore = the hub's existing get/put/bind* code
        DOIPreferences defaults = DOIPreferences.getDefault();
        DOIPreferences prefs = new DOIPreferences(
                store.getBoolean(USE_CUSTOM_URI, defaults.shouldUseCustom()),
                store.get(BASE_URI, defaults.getDefaultBaseURI()));
        store.bindBoolean(prefs.useCustomProperty(), USE_CUSTOM_URI, defaults.shouldUseCustom());
        store.bindString(prefs.defaultBaseURIProperty(), BASE_URI, defaults.getDefaultBaseURI());
        return prefs;   // reset / import keep working: bind* registers the property as it does today
    }
}
```

**R1.2 Inject the group a class needs, not the whole preferences object.**
- *Change.*
  - A class's constructor takes the `XxxPreferences` it reads instead of `CliPreferences` / `GuiPreferences`.
  - A class that only passes the object on stops receiving it; its children get their group from the place that creates them.
- *Scope* (figure `11`):
  - 87 consumers read no group at all (79 of them in the GUI);
  - 142 read one or two;
  - only 18 read six or more. These are composition roots and the general preferences tab, and they keep the whole object.
- *Feasibility.*
  - The logic layer already works this way (215 files take a group, 7 the whole object). The GUI does not (115 vs 201).
  - Views that use field injection (`@Inject`) need the injector to provide the group. `JabRefGUI` already registers objects taken from the preferences this way (e.g. `KeyBindingRepository`).
- *Order.* Independent of R1.1, so it can start at once, class by class: first the 87 pass-through classes, then the 142 one- or two-group readers.
- *Guard.* An ArchUnit rule that allows the whole object only in the composition roots, with today's violations listed as known exceptions and removed as the work proceeds.
- *Success check.* Whole-object consumers that read ≤ 2 groups: 229 of 304 → 0.

**R1.3 Compose GUI and CLI preferences by delegation.**
- *Change.* After R1.1, `JabRefGuiPreferences` no longer needs to extend `JabRefCliPreferences`:
  - the GUI module registers its groups in the same registry;
  - `GuiPreferences` keeps its getters as a thin facade for the composition roots.
- *Success check.* Commits that change both hubs (12% of CLI-hub commits today, series excluded) are limited to the shared store code.

**Not proposed for #1:**
- *A big-bang rewrite or a new persistence library.* The hub works and is consistent, so moving one group at a time keeps every step shippable.
- *A plugin mechanism (`ServiceLoader`) for the groups.* Explicit registration in the two composition roots is enough and keeps the start-up order visible.

#### Issue #2: Git integration

**New evidence found while designing the fix: the cause is still active.**
- `GitAutoSync` (added 2026-09-06, "Add auto-commit, push & pull features for Git") assembles the pull protocol twice more in the UI layer: once for "pull, then push" and once for a scheduled pull.
- The three flows do not run the steps in the same order (figure `12`, `refactoring_git_pull_steps.csv`):
  - the manual pull (`GitPullAction`) applies the automatic changes to the open library *before* asking about conflicts, so cancelling leaves them in the library;
  - both automatic flows ask first.
- Whether either order is intended is not documented. R2.1 forces one decision, in one place.

![Git pull: today and proposed (R2.1)](./report/diagrams/git_pull_today_vs_proposed.svg)

*Diagram source: [`report/diagrams/git_pull_today_vs_proposed.mmd`](./report/diagrams/git_pull_today_vs_proposed.mmd), rendered by `report/render_mermaid.py`.*

**R2.1 Run the pull use case in the logic layer.**
- *Change.*
  - `GitSyncService` gets one `pull(…)` method that runs the protocol: fetch, plan, apply, resolve, write, commit.
  - It takes the existing `GitConflictResolverStrategy` port: the GUI passes the dialog, the CLI the unused `CliGitConflictResolverStrategy`, and the scheduled pull a "skip on conflicts" strategy.
  - It returns an outcome that the UI only displays.
  - `push(…)` already works this way. Pull is the exception, because it is split into `prepareMerge` and `finalizeMerge` with the steps in between done by the UI.
- *Constraints.*
  - The library model is changed on the JavaFX thread today (`applyAutoPlan` runs in `onSuccess`), so the method receives where to run model updates.
  - `GitAutoSync`'s extra guards (skip if there are uncommitted changes; check again for unsaved edits after the fetch) become options of the call, not a fourth copy.
- *Safety net.* `GitSyncServiceTest` and `GitAutoSyncTest` exist. Before the move, add service-level cases with a stub strategy: up to date, fast-forward, automatic merge, conflicts resolved, cancelled.
- *Success check.* The pull protocol is assembled in 1 place instead of 3, and `GitPullAction` no longer imports merge or IO internals.

```java
// jablib: one entry point; the caller supplies how conflicts are resolved and where the model may be changed
public PullOutcome pull(BibDatabaseContext library, Path bibFile,
                        GitConflictResolverStrategy resolver,       // existing port: GUI dialog, CLI, or "skip"
                        Consumer<Runnable> onModelThread,            // GUI: UiTaskExecutor::runInJavaFXThread
                        PullOptions options)                         // e.g. abort if unsaved edits appeared
        throws GitOperationException;

public sealed interface PullOutcome {
    record UpToDate() implements PullOutcome {}
    record FastForwarded() implements PullOutcome {}
    record Merged(int added, int modified, int deleted, int resolved) implements PullOutcome {}
    record Cancelled() implements PullOutcome {}
}

// jabgui: the action only starts the use case and shows the outcome
BackgroundTask.wrap(() -> gitSyncService.pull(library, bibFile, guiResolver, UiTaskExecutor::runInJavaFXThread, PullOptions.manual()))
              .onSuccess(this::showOutcome)
              .onFailure(gitFailures::show)
              .executeWith(taskExecutor);
```

**R2.2 Turn Git failures into user messages in one place.**
- *Today.* 5 handlers do this:
  - `GitPullAction` and `GitPushAction` each dispatch on the exception type (3 branches each);
  - `GitAutoSync` shows the raw message.
- *Change.*
  - The logic layer wraps JGit and I/O exceptions into one `GitOperationException` with a kind (not a repository, authentication, conflict, I/O, unexpected) and a localised message.
  - One presenter in the GUI shows it as a dialog for actions the user started, or as a notification for automatic ones.
- *Success check.* 5 → 1.

**R2.3 Share the action preconditions by composition.**
- *Today.* The "No library open" check is written 5 times in 4 `gui.git` classes. Pull and push also repeat the file-path check and the set-up of the status view model.
- *Change.* A small helper (e.g. `ActiveLibraryFile.require(stateManager, dialogService, …)`) returns the library and its path or shows the dialog.
- *Why not a base class (Template Method).* The actions already extend `SimpleCommand`, and the shared part is small. A common base class would tie pull, push and commit together again.

**R2.4 Guard the layer boundary with an architecture rule.**
- *Change.* A rule in the existing ArchUnit suite: classes in `org.jabref.gui.git..` must not depend on `org.jabref.logic.git.merge..` or `org.jabref.logic.git.io..`.
- *Today* it would flag 6 imports in 2 files: `GitPullAction` and `GitAutoSync`, exactly the pull flows.
- *When.* It can be added now with the 6 current violations frozen (ArchUnit's `FreezingArchRule` records them and fails only on new ones), and made strict after R2.1. It keeps the pattern from returning, which `GitAutoSync` shows can happen.

#### Issue #3: Orphaned features

The causes of #3 are mostly about process, so two of the four proposals change process, not code.

**R3.1 Hand over ownership of each orphaned feature (process).**
- *Change.*
  - Name an active maintainer for the walkthrough, the welcome tab, `jabls` and the CAYW picker GUI.
  - Record them in a `CODEOWNERS` file, so that pull requests reach them for review. The repository has none today.
- *Starting points.*
  - Walkthrough: the September 2026 improvement batch by several maintainers.
  - `jabls`: nobody has started. If no maintainer volunteers, the maintainers have to decide whether to keep it as an experimental feature.
- *Success check.* 0 of 4 → 4 of 4 features with a named maintainer. 7 of the 9 inactive-owner files of Stage 2.3 are in these features. That Git-based measure falls only as the new owners work on the code, so it lags behind the hand-over.

**R3.2 Write down the absent author's knowledge: characterisation tests and a developer how-to.**
- *Change.*
  - Characterisation tests pin the current behaviour of the most complex classes that have no test class of the same name (`refactoring_test_gaps.csv`). The name match is a proxy; measured coverage follows in 3.3.
  - Add a how-to for `jabls` in `docs/code-howtos/`, modelled on the existing `walkthrough.md`.
- *Targets:*

  | Feature | Classes with a name-matched test | Cognitive Complexity in classes without one | Top untested classes (Cognitive) |
  | :--- | :---: | :---: | :--- |
  | `jabls` | 2 of 18 | 119 of 144 | `DefinitionProvider` 32, `LspConsistencyCheck` 21, `LspLauncher` 17, `LspRangeUtil` 12, `LspIntegrityCheck` 6 |
  | Walkthrough | 10 of 42 | 291 of 455 | `Trigger` 62, `WindowOverlay` 55, `WalkthroughHighlighter` 29, `WalkthroughResolver` 25, `WalkthroughUtils` 19 |
  | Welcome tab | 3 of 18 | 73 of 86 | `WelcomeTab` 18, `PushApplicationDialogViewModel` 9, … |

- *Note.* The walkthrough's untested classes are mostly JavaFX overlay code, which is more expensive to test than `jabls`'s text processing. 3.3 weighs this.

**R3.3 Remove the `PanelStep` / `TooltipStep` clone.**
- *Today.* Both are records with near-identical builders: 4 clones, 163 lines in each file. They differ only in:
  - the position type (`PanelPosition` vs `TooltipPosition`);
  - whether the node resolver is optional;
  - a default width;
  - the validation in `build()`.
- *Change.* Records cannot inherit, so:
  - the 13 shared record components (all except `position`) move into a `StepContent` record that both steps contain;
  - a generic builder base holds the shared setters;
  - each step keeps only its position and its validation.
- *Success check.* CPD duplicated lines in the walkthrough: 326 → 0.

**R3.4 Make large feature contributions ready for hand-over (process).**
- *Today.*
  - The PR template asks for JUnit tests only "if applicable" and asks for neither developer documentation nor a co-owner.
  - The features examined in 3.1 arrived in a few very large commits, e.g. 2,461 and 3,409 lines for the walkthrough.
  - Coverage is not measured, so nobody sees how much of a new feature is tested (cause 5).
- *Change.* A checklist for pull requests that add a feature or module:
  - a developer how-to;
  - tests for the core classes;
  - a second reviewer who is named in `CODEOWNERS` and stays after the author leaves;
  - large features delivered in several reviewable pull requests.
- *Change (CI).* Switch the existing `codecoverage` job back on, with the default unit tests and without the database service. That is the set-up this audit used in 3.3 (`stage3/jacoco-init.gradle`). The job reports coverage; it does not need to block merges.
- *Success check.*
  - New features are merged with a how-to and a second owner. Today 1 of the 4 examined has a how-to (the walkthrough) and none has a second owner.
  - Coverage of the changed code is visible on every pull request. Today it is not measured.

**Not proposed for #3:** larger refactorings of the walkthrough or `jabls`. Until they have an owner (R3.1) and tests (R3.2), changing them is the riskiest option.

#### Follow-ups for the GUI hotspots from the pattern check (not designed here)

- **`JabRefFrame`** shows the same accretion as the preferences hub. R1.1's idea (features register, the central class iterates) carries over to menus and actions, but it needs its own deep-dive.
- **`LibraryTab`** has 58 dependents. R1.2's idea (narrow interfaces for consumers) carries over.
- **`CitationRelationsTab`**: no refactoring is proposed, because its churn is mostly planned redesign of a young feature.

**Artifacts (`PROGRESS/stage3/`):** `refactoring_scope.py`, `refactoring_scope.json`, `refactoring_catalog.csv` (all 11 refactorings with scope, success check and safety net), `refactoring_git_pull_steps.csv`, `refactoring_test_gaps.csv`. **Figures:** `charts/11_preferences_injection.png`, `charts/12_git_pull_protocol.png` (also in `jabref_audit_charts.pdf`; generated by `charts/generate_stage3_charts.py`).


### 3.3 Prioritization

**How to read this section.**
- The assignment asks to rank the **issues** by cost & risk (unit-test coverage) and by business & technical impact (*how frequently the team touches the code* and *how much it slows down feature delivery*). We score each of the 11 refactorings from 3.2 on these criteria and rank the three issues by their best refactoring. Script: [`stage3/prioritization.py`](./stage3/prioritization.py); every score and its reason is in `prioritization.csv`, the issue ranking in `prioritization_issues.csv`.
- **Measured:** risk (unit-test line coverage of the classes the refactoring changes) and technical impact (commits in 24 months to the code the refactoring changes or protects).
- **Judged** on a 1–3 scale against written rules: cost and business impact. The reason for each score is given next to it, so each one can be checked or disputed.
- The scores decide the quadrant (Quick win, Strategic, Fill-in, Later). The order of the work (waves) also follows dependencies and one rule: **the safety net comes before the change.**
- *Revision 2026-12-09:* an earlier version scored impact as "removes a Stage 2 cause / user-visible" and let a Quick win carry high risk. Both differed from the assignment's definitions and were replaced; R2.2 moved from Quick win to Fill-in, R1.2 from Strategic to Later, and issue #3 now ranks above issue #2.

#### Measuring unit-test coverage

JabRef's own coverage set-up is switched off: JaCoCo is commented out in `jablib/build.gradle.kts` and the CI coverage job has `if: false`. We therefore measured coverage without changing the build. A Gradle init script ([`stage3/jacoco-init.gradle`](./stage3/jacoco-init.gradle)) adds JaCoCo 0.8.14 to `jablib`, `jabgui` and `jabls` and runs their default `test` task at the baseline commit.

| Module | Test classes | Tests (skipped) | Failed | Line coverage |
| :--- | ---: | ---: | ---: | ---: |
| `jablib` (logic, model) | 592 | 12,486 (39) | 1 | **64.5%** |
| `jabgui` (JavaFX UI) | 237 | 2,116 (32) | 11 | **41.0%** |
| `jabls` (language server) | 2 | 3 (0) | 0 | **5.8%** |

What the numbers include and what they do not:
- **Unit tests only.** The default task leaves out the tagged suites that need network or services: fetchers and databases, and in `jablib` also the converter tests. Code reached only by those suites is under-counted.
- **Line coverage.** A covered line was executed by a test. That does not mean an assertion checked its result.
- **One test excluded.** `LocalizationConsistencyTest` (`jablib`) deadlocked in JavaFX class initialisation on the audit machine and hung the run. It checks translation keys, not behaviour.
- **Failing tests.** The 12 failing tests (`RemoteCommunicationTest` in `jablib`; `BackupManagerTest`, the HTML and RTF copy-format handlers, `SourceTabTest`, `CodeAreaKeyBindingsTest` and `KeyBindingViewModelTest` in `jabgui`) lie outside the code the refactorings change. Coverage is recorded for failing tests too.
- **Modules not measured.** 13 of the 229 files that R1.2 changes are in `jabkit` / `jabsrv`, which were not measured. R1.2's coverage is over the other 216.

**Coverage of the code behind the three issues** (figure 13, panel A):

| Area | Executable lines | Line coverage | Files with no covered line |
| :--- | ---: | ---: | ---: |
| #1 Preferences hubs (`JabRefCliPreferences` + `JabRefGuiPreferences`) | 1,988 | **19%** (CLI 24%, GUI 8%) | 0 of 2 |
| #2 Git UI (`gui.git`) | 911 | **26%** | 9 of 15 |
| #2 Git logic (`logic.git`) | 1,200 | 78% | 3 of 41 |
| #3 Walkthrough | 2,295 | **17%** | 23 of 39 |
| #3 Welcome tab | 849 | **11%** | 14 of 18 |
| #3 `jabls` | 584 | **6%** | 16 of 18 |

- **Each issue is weakest where the change has to happen.** The Git logic is well tested (78%). The UI code that assembles the pull protocol is not: `GitPullAction` 0%, `GitAutoSync` 14%. The preference hubs hold the defaults of 60 feature regions at 19%.
- **The orphaned features are the least tested areas measured** (6–17%), far below their modules' averages (`jabgui` 41%). This turns the "few tests" part of issue #3's causes in 3.1 into a measurement.

#### Scoring rules

| Score | 1 | 2 | 3 |
| :--- | :--- | :--- | :--- |
| **Cost** | S: ≤ 5 production files, one pull request, no API change between modules | M: 6–30 files, or an API change between modules, or a new test suite for about 10 classes | L: > 30 files, or a migration in many pull requests |
| **Risk** (measured) | low: process or test-only change, or ≥ 60% line coverage of the changed code | medium: 30–60%, or a user-visible behaviour must be decided | high: < 30% |
| **Technical impact**: how often the team touches the code (measured) | less than monthly: < 24 commits in 24 months to the code the item changes or protects | monthly to weekly: 24–103 commits | weekly or more: ≥ 104 commits |
| **Business impact**: how much it slows feature delivery | does not slow feature work | some feature changes need extra work: the same change in two places or modules, no knowledgeable reviewer, or behaviour to be worked out first | most feature work in the area has to edit this code (≥ 50% of its commits are other features' work) |

- **Value** = technical + business impact (2–6).
- **Quadrants.**
  - **Quick win:** cost S, risk low and value ≥ 3 (the assignment's "low risk, immediate value").
  - **Strategic:** value ≥ 4 and not a quick win.
  - **Fill-in:** cost S, value 3 or not low-risk; done in the pull request that touches the same code.
  - **Later:** cost M or L and value ≤ 3.
- **Rank** sorts by value (high first), then cost (low first), then risk (low first).
- **Code counted for technical impact** (all human commits in the 24-month window, bulk included as in the hotspot table): R1.1 the two hubs (161); R1.2 commits that change a whole-object consumer and a preferences class (88); R1.3 commits that change both hubs (27); R2.1 the pull flows and the Git classes of the hidden pairs (24); R2.2 the three Git actions (11); R2.3 the four UI classes with the precondition (20); R2.4 `gui.git` + `logic.git` (50); R3.1 / R3.4 the four orphaned features (97); R3.2 `jabls` + walkthrough (57); R3.3 the two step classes (2).

#### Result: issues ranked

| Priority | Issue | Commits 24m to the area | Slows delivery because | Coverage where the change happens | Cost of the strategic fix | Best value |
| :---: | :--- | ---: | :--- | :---: | :---: | :---: |
| 1 | #1 Preferences subsystem | 258 | 91% of hub commits are other features' work: a new setting means editing the hub, in two modules | 19% | L | 6 |
| 2 | #3 Orphaned features | 97 | changes have no knowledgeable reviewer; changes by others stay small (median 3.5–7 lines per commit) | 14% | M | 4 |
| 3 | #2 Git integration | 50 | a pull-protocol change is made in 3 UI flows and across the module boundary | 26% | M | 4 |

- Issue #1 leads on both criteria: its code is touched weekly and most of that work belongs to other features.
- Issues #3 and #2 tie on value. #3 ranks higher because the team touches it twice as often and its first steps (R3.1, R3.4) are cheap and low-risk.
- Issue #2 carries the only user-visible defect (a cancelled manual pull leaves the automatic changes in the library). A team that weighs this higher can swap ranks 2 and 3; the waves stay the same.

#### Result: refactorings ranked

![Prioritisation matrix](./charts/14_prioritization_matrix.png)

| Rank | ID | Refactoring | Cost | Risk (coverage of changed code) | Commits 24m | T / B | Value | Quadrant | Wave |
| ---: | :--- | :--- | :---: | :--- | ---: | :---: | :---: | :--- | :---: |
| 1 | R1.1 | Preference groups move to their features | L | **high**: 19% | 161 | 3 / 3 | **6** | **Strategic** | 3 |
| 2 | R3.1 | Named owners + `CODEOWNERS` | S | low (process) | 97 | 2 / 2 | **4** | **Quick win** | 1 |
| 3 | R3.4 | PR checklist + coverage in CI | S | low (process) | 97 | 2 / 2 | **4** | **Quick win** | 1 |
| 4 | R3.2 | Characterisation tests + how-to | M | low (adds tests and docs) | 57 | 2 / 2 | **4** | **Strategic** | 2 |
| 5 | R2.1 | Pull use case in the logic layer | M | **high**: 24% (`GitPullAction` 0%, `GitAutoSync` 14%, `GitSyncService` 75%); the step order must be decided | 24 | 2 / 2 | **4** | **Strategic** | 3 |
| 6 | R2.4 | ArchUnit rule for `gui.git` | S | low (adds a test rule) | 50 | 2 / 1 | 3 | **Quick win** | 1 |
| 7 | R2.3 | Shared action preconditions | S | medium: 37% | 20 | 1 / 2 | 3 | Fill-in | 3 |
| 8 | R2.2 | One Git failure mapping | S | **high**: 5% | 11 | 1 / 2 | 3 | Fill-in | 3 |
| 9 | R3.3 | Remove the `PanelStep` / `TooltipStep` clone | S | **high**: 0% | 2 | 1 / 2 | 3 | Fill-in | 4 |
| 10 | R1.3 | GUI preferences by delegation | M | **high**: 19% | 27 | 2 / 1 | 3 | Later | 4 |
| 11 | R1.2 | Inject only the needed group | L | medium: 33% | 88 | 2 / 1 | 3 | Later | 4 |

*T / B = technical / business impact. Cost and business reasons, dependencies and mitigations for every row: `prioritization.csv`.*

![Coverage and risk](./charts/13_coverage_risk.png)

**What the result says.**
- **Quick wins (3): R3.1, R3.4, R2.4.** Cheap, low-risk, no production code. R3.1 leads: the owners have been inactive for over 6 months, and each further month moves the knowledge further away.
- **Strategic (3): R1.1, R3.2, R2.1.**
  - R1.1 has the highest value (the hubs are touched weekly, 91% of that by other features) and high risk (19%); it starts only behind round-trip tests.
  - R2.1 needs service-level pull tests and a decision on the step order (24% covered).
  - R3.2 is itself the safety net of issue #3.
- **Fill-ins (R2.3, R2.2, R3.3)** go into the pull requests that change the same code: R2.2 and R2.3 with R2.1 (R2.2's code is 5% covered, so it needs R2.1's tests), R3.3 after R3.2.
- **Later (R1.3, R1.2)** follow R1.1; the consumers of a migrated group switch to the group in the same pull request.

**How firm the quadrants are** (`quadrant_changes_if_one_score_moves` in `prioritization.csv`; one score moved by one step):
- *Firm.* R1.1 stays Strategic whatever single score moves.
- *Cost boundary.* R3.1 and R3.4 would become Strategic at cost M; R2.4 would become Later.
- *Depend on one step.* R2.1 and R3.2 drop to Later if either impact drops a step; R2.1 sits exactly at the monthly threshold (24 commits). R2.2, R2.3, R3.3, R1.3 and R1.2 would become Strategic if either impact rose a step.

#### Roadmap in waves

The rank says what is worth most. The waves say what can safely go first: a high-ranked item whose code is untested starts only after its tests exist.

| Wave | Items | Starts when | Done when (success checks from 3.2) |
| :---: | :--- | :--- | :--- |
| **1** | R3.1, R3.4, R2.4 (frozen) | now | 4 of 4 orphaned features have a named active maintainer; coverage is reported on pull requests; new `gui.git` → `logic.git.merge` / `io` imports fail the build |
| **2** | R3.2; the test prerequisites of R2.1 and R1.1 | owners named (R3.1) for R3.2 | service-level pull cases (up to date, fast-forward, merge, conflicts resolved, cancelled) pass; every group about to move has a round-trip test; the five classes of R3.2 are tested |
| **3** | R1.1 group by group, its consumers taking the group; R2.1 with R2.2 and R2.3 | its wave-2 tests exist; the pull step order is decided | migrated groups no longer change the hub; pull assembled in 1 place instead of 3; Git failures mapped in 1 place; 1 precondition helper |
| **4** | R2.4 strict, R1.2 for the remaining consumers, R1.3, R3.3 | the item it depends on is done | 0 frozen violations; no whole-object consumer reading ≤ 2 groups; GUI preferences compose the CLI ones; 0 duplicated lines in the walkthrough |

**Limits of this prioritisation.**
- **Ordinal scores, not estimates.** Cost is measured in files and pull requests, not in person-days: the audit has no data on team capacity. Business impact is a judgement against the rules above; technical impact depends on which code is counted (listed above). The sensitivity check shows which scores the result depends on.
- **Coverage describes today's code.** New code written by a refactoring has to bring its own tests. The success checks in 3.2 can be re-measured; coverage can be re-measured with the same init script.
- **Business impact is inferred from the code and the issues it affects.** No usage data or user survey exists.

**Artifacts (`PROGRESS/stage3/`):**
- Scripts: `jacoco-init.gradle`, `prioritization.py`.
- Data:
  - `coverage_classes.csv`: line and branch coverage of every production class;
  - `coverage_touched.csv`: coverage of the code each refactoring changes, per file;
  - `prioritization.csv` and `prioritization.json`: scores, reasons, quadrants, waves, dependencies, mitigations and sensitivity, plus module and area coverage;
  - `prioritization_issues.csv`: the three issues ranked (commits to the area, delivery slowdown, coverage, cost, value).
- Figures: `charts/13_coverage_risk.png`, `charts/14_prioritization_matrix.png`, also in `jabref_audit_charts.pdf`.
