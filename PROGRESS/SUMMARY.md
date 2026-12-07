# JabRef Maintainability Audit — Consolidated Results & Findings

> This is the **single central readable summary** of all key metrics, findings, and conclusions across Stages 1–3 of the audit of `JabRef/jabref` (baseline commit `454ee663981cf6c51b5fc3f190fb0ed0fcdf799b` on `main`, `2026-11-18`).
> Raw datasets, scripts, and charts are stored in `PROGRESS/stage1/`, `PROGRESS/stage2/`, `PROGRESS/stage3/`, and `PROGRESS/charts/`.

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
  - Second largest: `PanelStep.java` <-> `TooltipStep.java` (`52` lines, `212` tokens + second `44`-line/`154`-token clone!)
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

**Status:** Completed (`PROGRESS/stage2/` + interactive explorer [`PROGRESS/dashboard.html`](./dashboard.html) + visual PDF [`PROGRESS/charts/jabref_audit_charts.pdf`](./charts/jabref_audit_charts.pdf)).

### 2.1 Top 5 Critical Hotspots (Complexity × Change Frequency)
*(Composite Hotspot Score combines log-normalized Cognitive Complexity [50%], SLOC [30%], and CBO [20%] multiplied by log-normalized 24-month commit churn, excluding `module-info.java` / `package-info.java` manifests.)*

| Rank | File | Module | Hotspot Score | 24m (12m) Commits | SLOC | Cog. Sum (Max) | CK WMC | CK CBO | CK DIT | PMD Smells | Authors |
| :---: | :--- | :---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **#1** | `org/jabref/logic/preferences/JabRefCliPreferences.java` | `jablib` | **93.29** | **119** (79) | **2,246** | **218** (12) | 302 | **104** | 1 | 12 | 45 |
| **#2** | `org/jabref/gui/LibraryTab.java` | `jabgui` | **76.24** | **65** (47) | **1,217** | **137** (15) | 188 | **102** | 3 | **21** (`GodClass`) | 19 |
| **#3** | `org/jabref/gui/preferences/JabRefGuiPreferences.java` | `jabgui` | **73.00** | **69** (52) | **1,130** | **118** (13) | 126 | 46 | 2 | 10 | 33 |
| **#4** | `org/jabref/gui/frame/JabRefFrame.java` | `jabgui` | **72.14** | **63** (35) | **833** | **114** (23) | 98 | **78** | **6** | 11 (`GodClass`) | 31 |
| **#5** | `org/jabref/gui/entryeditor/citationrelationtab/CitationRelationsTab.java` | `jabgui` | **68.01** | **53** (38) | **911** | **96** (20) | 106 | **71** | 2 | 14 | 31 |
| *#6* | `org/jabref/gui/externalfiles/ImportHandler.java` *(runner-up)* | `jabgui` | *67.80* | *43* (29) | *738* | ***205*** *(72)* | *105* | *55* | *1* | *14* | *22* |

**Key Takeaway:** Four of the top 5 hotspots live in `jabgui`, while #1 (`JabRefCliPreferences`) is the central global preferences hub in `jablib` — acting as a change magnet (`119` commits, `45` authors, `CBO = 104`) coupled tightly with `#3 JabRefGuiPreferences` (`69` commits). Meanwhile, extreme static-complexity outliers such as `MedlineImporter.java` (Cog `504`, `13` commits) and `RisImporter.java` (Cog `304`, `9` commits) represent *latent* technical debt rather than active daily bottlenecks.

---

### 2.2 Logical Coupling Analysis (>70% Co-Change Without Direct Dependency)
- Out of `303` Java co-change pairs (`>= 5` shared human commits), `26` production pairs exceed `70%` co-change confidence.
- After checking `import` declarations, same-package symbol references, and `module-info.java` manifests, **`10` non-manifest production pairs** show **`> 70%` co-change with ZERO direct architectural dependency**:

| File A | File B | Shared | Commits (A / B) | Conf A→B | Conf B→A | Why Coupled (Hidden Contract) |
| :--- | :--- | ---: | ---: | ---: | ---: | :--- |
| `jabkit/.../commands/Convert.java` | `jabkit/.../commands/GenerateBibFromAux.java` | **7** | 13 / 9 | 53.8% | **77.8%** | Parallel CLI command wiring/conventions |
| `jabgui/.../git/GitPullAction.java` | `jablib/.../logic/git/status/GitStatusChecker.java` | **6** | 8 / 12 | **75.0%** | 50.0% | UI action & status checker co-evolve across service boundary (`GitSyncService`) |
| `jabgui/.../git/GitPullAction.java` | `jablib/.../logic/git/GitHandler.java` | **6** | 8 / 19 | **75.0%** | 31.6% | UI pull workflow & low-level git handler co-evolving across service boundary |
| `jablib/.../git/GitHandler.java` | `jablib/.../git/io/GitRevisionLocator.java` | **5** | 19 / 6 | 26.3% | **83.3%** | Split git plumbing conventions |
| `jabgui/.../preferences/ocr/OcrTabViewModel.java` | `jablib/.../logic/ocr/OcrMyPdfEngine.java` | **5** | 7 / 8 | **71.4%** | 62.5% | UI VM & OCR engine indirectly coupled via `OcrPreferences` |
| `jabgui/.../git/GitPullAction.java` | `jabgui/.../git/GitPushAction.java` | **5** | 8 / 7 | 62.5% | **71.4%** | Symmetric Git UI actions lacking shared template/coordinator |
| `jabgui/.../git/GitPushAction.java` | `jablib/.../logic/git/GitHandler.java` | **5** | 7 / 19 | **71.4%** | 26.3% | UI push workflow & low-level git handler |
| `jabgui/.../git/GitPushAction.java` | `jablib/.../logic/git/status/GitStatusChecker.java` | **5** | 7 / 12 | **71.4%** | 41.7% | UI push workflow & status checker |
| `jabgui/.../openoffice/OOBibBase.java` | `jablib/.../openoffice/oocsltext/BSTReferenceMarkManager.java` | **5** | 33 / 7 | 15.2% | **71.4%** | OpenOffice UI bridge & CSL/BST reference mark logic |
| `jabsrv/.../cayw/CAYWResource.java` | `jabsrv/.../cayw/format/BibLatexFormatter.java` | **5** | 19 / 7 | 26.3% | **71.4%** | HTTP endpoint & formatter contract |

- **Removed after bot filtering:** `JournalListMvGenerator.java` <-> `LtwaListMvGenerator.java` was the strongest pair before (`22` shared commits, `84.6%` / `71.0%`), but `15` of the `22` shared commits were Renovate bumping the duplicated `//DEPS` dependency headers of these JBang scripts. With human commits only it has `7` shared commits and `63.6%` / `43.8%` confidence, below the threshold. The real hidden coupling there is a **duplicated dependency list in build scripts** (build configuration), not a design dependency between the generators. The other 10 pairs had no bot commits and are unchanged.
- **Git integration cluster:** 5 of the 10 pairs (`GitPullAction`, `GitPushAction`, `GitHandler`, `GitStatusChecker`, `GitRevisionLocator`) form one cluster that crosses the `jabgui` / `jablib` boundary.

---

### 2.3 Knowledge Loss Risk (`Bus Factor = 1` & Inactive Maintainers)
Knowledge-loss risk in JabRef appears in **two distinct patterns**:

1. **Inactive Single/Dominant-Owner Subsystems (main author inactive > 6 months, `>= 100` SLOC, `>= 65%` share — `8` files):**
   - **Guided Walkthrough (`walkthrough/`, `Yubo Cao` — last commit Oct 2025, 5 of the 8 files):**
     - `PanelStep.java` (`182` SLOC, `100%` share, 24m BF=1) & `TooltipStep.java` (`180` SLOC, `CBO=14`, **all-time BF=1**). *Compounded risk:* both files share **two duplicated CPD clones** (`52` and `44` lines)!
     - `Walkthrough.java` (`173` SLOC, `Cog=18`, `66.7%` `Yubo Cao`), `SideEffectExecutor.java` (`120` SLOC, `Cog=18`, `100%`; enters the list after bot filtering), `OnlineServicesDialogViewModel.java` (`100` SLOC, `100%` `Yubo Cao`).
   - **Language Server (`jabls`, `Philip` — last commit Mar 2026):**
     - `DefinitionProvider.java` (`118` SLOC, **Cog `32`**, `100%` share, 24m BF=1) & `LspDiagnosticHandler.java` (`103` SLOC, `CBO=15`, `80%` share).
   - **Context Menu (`MoveFileSubmenuFactory.java`):** `135` SLOC, `Cog=13`, `100%` `Ganesh` (last commit May 2026).

2. **All-Time `Bus Factor = 1` Complex Components (even if author is currently active):**
   - **Single-PR Large Feature Drops:**
     - `CitationEntryReviewDialog.java` (`491` SLOC, Cog **`49`**, `CBO=51`, **1 all-time commit** by `yquanjun` — AND shares the #1 largest CPD clone [`47` lines / `251` tokens] with `AllFieldsTab.java`!)
     - `MarkdownPublicationExporter.java` (`427` SLOC, Cog `29`, `CBO=18`, `1` commit by `Ujjwal Surabhi`)
     - `BibframeImporter.java` (`417` SLOC, Cog **`59`**, `1` commit by `Christoph`) & `BibframeExporter.java` (`363` SLOC, Cog `39`, `Christoph`)
   - **Lead-Maintainer Concentration (`Oliver Kopp` = 100% all-time owner):**
     - `Authors.java` (`247` SLOC, Cog **`120`**), `DBMSConnectionUrl.java` (`179` SLOC, Cog **`76`**), `SharedDatabasePreferences.java` (`312` SLOC, Cog `36`), `OfflineChanges.java` (`243` SLOC, Cog `31`).

### Stage 2 Artifacts & Interactive Visuals
- Datasets (`PROGRESS/stage2/`): `stage2_hotspots_top25.csv`, `stage2_logical_coupling_gt70.csv`, `stage2_knowledge_loss_risk.csv`, `stage2_summary.json`, `analyze_stage2.py`
- Visuals (`PROGRESS/charts/`): `01_hotspot_matrix.png`, `02_code_smell_distribution.png`, `03_logical_coupling_and_bus_factor.png`, `04_module_health_overview.png`, `jabref_audit_charts.pdf`
- **Interactive Explorer:** [`PROGRESS/dashboard.html`](./dashboard.html) *(open directly in any browser — search, filter, sort all 2,298 production classes, coupling pairs, Bus Factor risks, smells & clones, or print to PDF)*
  - **3D Metric Explorer tab:** pick any of 30 per-file metrics (incl. Shotgun Surgery co-change partners / cross-module share and Feature Envy ATFD) (scc / CK / PMD / CPD / Git) for X, Y, Z, color and bubble size, with log axes, presets (hotspot, coupling, knowledge risk, cohesion, smells, size), module/GodClass/inactive-owner filters and class search; clicking a point (or a row in the class tables) shows all metrics of that class with percentiles, its >70% co-change partners, knowledge-loss flags and CPD clones. Spearman rho between the plotted axes is recomputed live for the filtered files.
  - **Metric Correlations tab:** Spearman correlation heatmap of all 30 metrics (click a cell to open the pair in 3D) + ranking of the strongest cross-family relationships. Notable: change frequency follows size and coupling (rho(commits 24m, SLOC) = 0.62, vs. CBO = 0.54, vs. fan-out = 0.55), and ownership concentration falls as files grow (rho(main author share, SLOC) = -0.51).
  - *Note:* these two tabs load Plotly.js 2.35.2 from the jsDelivr CDN, so they need an internet connection; the other tabs work offline. Source: `charts/generate_dashboard.py` + `charts/explorer3d_panel.html` + `charts/explorer3d.js`.

---

## Stage 3: Root Cause Analysis & Refactoring Plan

*Status: Pending*
