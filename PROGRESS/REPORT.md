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
<a class="toc-1" href="#3-data-visualizations"><span class="n">3</span><span class="t">Data visualizations</span><span class="p">5</span></a>
<a class="toc-1" href="#4-diagnostic-cards-tasks-31-32"><span class="n">4</span><span class="t">Diagnostic cards (Tasks 3.1, 3.2)</span><span class="p">11</span></a>
<a class="toc-1" href="#5-prioritised-roadmap-task-33"><span class="n">5</span><span class="t">Prioritised roadmap (Task 3.3)</span><span class="p">16</span></a>
<a class="toc-1" href="#references"><span class="n"></span><span class="t">References</span><span class="p">19</span></a>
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

<p class="table-caption" id="tab-1" data-title="Maintainability scores by area"><strong>Table 1.</strong> Maintainability of JabRef by area, from 1 (poor) to 5 (very good), with the measurements of <a href="#3-data-visualizations">section 3</a> and <a href="#4-diagnostic-cards-tasks-31-32">section 4</a> behind each score.</p>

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

Sections 3–5 follow the Stage and Task numbering of the assignment (Tasks 1.1–3.3). Thresholds and selection rules come from published studies; they are cited by number in square brackets and listed under [References](#references).

### <span class="num">2.1</span> Scope

The audit covers the public JabRef repository (`github.com/JabRef/jabref`) as it stood on **18 November 2026**, at commit `454ee66`. Every static measurement in this report describes this version of the code, and every root cause is checked against it. 

The repository holds 4,073 files with 446,248 lines of source code (SLOC, counted by `scc`), 72% of them Java. The analysis concentrates on the **production code: 2,291 Java files with 208,262 SLOC**. Almost all of it lies in two of the 7 Gradle modules: `jablib`, the logic and data model, and `jabgui`, the user interface. The tests add 966 files and 112,603 SLOC, about half a line of test code for every line of production code.

The analysis of change frequency and coupling covers the **two years before that version, from 18 November 2024 to 18 November 2026**. In that period 4,330 commits were made, merges not counted. Bots wrote 1,352 of them and are excluded, which leaves **2,978 commits by 360 people**.

Authorship is the exception. Who knows a file depends on who created it, so it is computed from the whole history of every file.

### <span class="num">2.2</span> Toolchain and configuration

We chose one primary tool for each analysis category the assignment requires and ran all of them ourselves on the analysed version. Table 3 lists what each tool measured and every setting we chose or changed. Our Python scripts then apply the rules of sections 2.4–2.8 to these outputs.

<p class="table-caption" id="tab-3" data-title="Toolchain and configuration"><strong>Table 3.</strong> The tool used for each analysis category, its version, and what we measured with it and how.</p>

| Category | Tool | Configuration |
| :--- | :--- | :--- |
| Size | `scc` 4.1.0 | Whole repository, per-file Java export; lines of code per method counted by our script (lines that are neither blank nor comment) |
| Complexity | PMD 7.29.0 | Cyclomatic and Cognitive Complexity for each of the 17,127 methods and constructors |
| Dependencies and coupling | CK 0.7.0 | Class level: LOC, WMC, DIT, CBO, LCOM*, RFC, fan-in / fan-out; `jablib-examples` (3 files) excluded after a parser crash |
| Smells and duplication | PMD 7.29.0 + CPD | 18 design and dead-code rules, among them `GodClass`; duplicated blocks of 6 or more lines found by our script, with CPD naming the clone pairs |
| Evolution | PyDriller 2.12 + `git log -M` | Commits per file in 12 and 24 months; methods changed in each commit; whole history of each file, renames followed |
| Test coverage | JaCoCo 0.8.14 | Added by a Gradle init script because JabRef's own set-up is switched off; default `test` task of `jablib`, `jabgui`, `jabls` |

### <span class="num">2.3</span> Data rules

Commits by bots (Dependabot 1,170, Renovate 167 and other `[bot]` accounts) only change version numbers and are excluded. Authors who appear under several e-mail addresses are merged by GitHub login or full name, which affects 46 people. The co-change analyses (sections 2.5 and 2.7) also ignore the 57 bulk commits that touch more than 30 Java files at once: each was made for one mechanical reason, such as a formatter run or the 2025 module split, yet together they account for 7,908 of the 14,447 Java file changes.

### <span class="num">2.4</span> Thresholds and their sources

Most results in this report are produced in two steps. First a tool measures something for every method, file or commit. Then a rule decides which of the measured values count as a problem.

Cyclomatic complexity shows how this works. It counts the independent paths through a method: a method without branches has 1, and each `if`, loop or `case` adds one. The number alone does not say whether a method is too complex. For that we need a **threshold**, a value above which the method is reported.

The threshold decides the result as much as the measurement does. A threshold of 10 reports many more methods than a threshold of 50. So we did not set any threshold ourselves; each one is taken from a published study.

Most thresholds come from Alves et al. [2]. They measured 100 Java and C# systems and, for each metric, set three thresholds: the values below which 70%, 80% and 90% of the code of those systems lies. For cyclomatic complexity these are 6, 8 and 14. A method above 14 is therefore more complex than the methods that make up 90% of the code in comparable software.

Two more rules come from the maintainability model of the Software Improvement Group [1]. Duplicated code is counted as in that model: identical blocks of at least 6 lines, compared without leading spaces. The same model grades unit-test coverage, and we use its bands for the risk of a refactoring in Task 3.3: below 60% coverage the risk is high, from 60% to 80% medium, and from 80% low.

Some results need more than one threshold, and for those the studies describe a whole procedure. Sections 2.5–2.8 explain these procedures in the order of the tasks. Table 4 lists every rule used in the report, with its source and the section that explains it.

<p class="table-caption" id="tab-4" data-title="Rules and their sources"><strong>Table 4.</strong> The rule behind each result of the report and its source; the last column points to the explanation.</p>

| Result | Rule | Source | Explained in |
| :--- | :--- | :---: | :---: |
| Complex method (Task 1.1) | Cyclomatic complexity above 6, 8 or 14 (three risk levels) | [2] | 2.4 |
| Long Method (Task 1.2) | More than 74 lines | [2] | 2.4 |
| Duplicated code (Task 1.2) | Identical blocks of at least 6 lines | [1] | 2.4 |
| Shotgun Surgery, Feature Envy (Task 1.2) | Methods that keep changing together across classes | [3] | [2.5](#25-code-smells-in-the-change-history) |
| Hotspot (Task 2.1) | The most changed of the complex files | [4–6] | [2.6](#26-hotspots) |
| Hidden coupling (Task 2.2) | Files that keep changing together without using each other | [7] | [2.7](#27-logical-coupling) |
| Knowledge at risk (Task 2.3) | Complex central files with one author, who has left | [2, 8, 9] | [2.8](#28-knowledge-loss) |
| Risk of a refactoring (Task 3.3) | Unit-test coverage below 60% high, 60–80% medium, 80% and above low | [1] | 2.4 |

### <span class="num">2.5</span> Code smells in the change history

Most code smells can be seen in a single version of the code, and PMD finds them with its rules (Table 3). Some smells only show in how the code changes over time. Shotgun Surgery means that one change forces small changes in many classes. Feature Envy means that a method changes together with another class more than with its own. To look for such smells we use HIST [3], which reads them from the commit history.

HIST looks at pairs of methods that are changed in the same commit. It keeps a pair only if it is both frequent and reliable:
- **support:** the pair is changed together in at least 0.8% of all commits;
- **confidence:** when the first method changes, the second changes too in at least 70% of cases.

A class has Shotgun Surgery if one of its methods forms such pairs with methods of more than 3 other classes. A method has Feature Envy if it changes together with another class at least 80% more often than with its own class.

### <span class="num">2.6</span> Hotspots

Task 2.1 asks for code that is both complex and changed often. Tornhill [4] calls such code a hotspot and finds it in two steps: select the complex files, then rank them by how often they changed, counted in commits.

Three choices in this procedure are left open:
- how to measure the complexity of a file: the sum of the cyclomatic complexity of its methods, the sum of their cognitive complexity, or its lines of code;
- where "complex" starts: above 70%, 80% or 90% of the production files;
- which commits to count: those of the last 12 or of the last 24 months.

Each choice can change the ranking. Rather than pick one combination, we compute all 3 × 3 × 2 = 18 rankings and see how far each file moves between them. This is the standard check for a ranking that rests on open choices [5, 6].

A file's place in the final top 5 is its median rank: the rank it reaches or beats in half of the 18 rankings. Each file is shown with the best and the worst rank it took.

### <span class="num">2.7</span> Logical coupling

Task 2.2 looks for files that change together although neither uses the other. Support and confidence, introduced in [section 2.5](#25-code-smells-in-the-change-history), are used here for files instead of methods.

Two files count as coupled if both conditions hold:
- they were changed together in at least 5 commits, the strictest setting Zimmermann et al. [7] tested;
- one of them was changed in more than 70% of the commits that changed the other, the limit the assignment sets.

A coupled pair is hidden if no import or reference in the code connects the two files.

### <span class="num">2.8</span> Knowledge loss

Task 2.3 asks which complex, central parts of the code depend on a single person. To answer it we must first decide who knows a file. We use the Degree of Authorship (DOA) of Avelino et al. [8]. It gives every developer a score for each file:

<p class="formula">DOA = 3.293 + 1.098·FA + 0.164·DL − 0.321·ln(1 + AC)</p>

FA is 1 for the developer who created the file and 0 for everyone else. DL counts the developer's own changes to the file, and AC the changes made by everyone else. The score grows with creating the file and with every own change, and it falls as others change the file.

A developer is an **author** of a file if their score is at least 3.293 and above 75% of the highest score for that file. The number of authors is the file's **Bus Factor**: a file with one author depends on one person.

The **truck factor** applies the same idea to a package or the whole system. It counts how many developers would have to leave before more than half of the files have no author left. Following [8], it is found by removing the developer with the most files, then the next, until that point is reached.

A developer counts as having **left** the project if their last commit is at least one year older than the newest commit in the repository. Avelino et al. [9] compared periods from 3 to 24 months and found one year the most reliable.

Task 2.3 itself asks about complex core components with a Bus Factor of 1. A file counts as complex if one of its methods has a cyclomatic complexity above 14, the highest of the thresholds in [section 2.4](#24-thresholds-and-their-sources). It counts as core if more than 22 other files depend on it, the 80% threshold for fan-in in [2].

### <span class="num">2.9</span> Limitations

- The root causes are probable rather than proven. The process causes rest on commit data alone.
- PMD could not parse 2 of the 2,291 production files (`NetworkTab`, `BindingsHelper`, 547 lines). Their methods are missing from the method-level measurements.
- HIST judges each pair of methods on its own. A method that changes with many classes, but with each of them only a few times, forms no pair that reaches the thresholds, so HIST misses this form of Shotgun Surgery. JabRef has such a case: the constructor of `JabRefCliPreferences` changed in 51 commits together with 202 other classes, but with none of them more than 9 times.
- HIST identifies a method by its signature, so a renamed method starts a new history.
- Authorship leaves out only bot commits and keeps bulk commits. JabRef merges every pull request as one commit, so a large commit is often a whole feature, and leaving it out would erase its authors. In return, whoever made a mechanical bulk commit, such as a formatter run, gains some authorship of every file it touched.
- DOA favours the developer who created a file. In files that have existed for many years, an early author who made many of the first changes can stay the only author after others have done most of the recent work. `LibraryTab` is such a file.
- A developer who stopped committing but still reviews pull requests or answers issues counts as having left.
- Fan-in counts the files that name a class in their source code. A class used only through its interface, such as `JabRefCliPreferences` through `CliPreferences`, therefore has a low fan-in.
- Coverage counts unit tests of `jablib`, `jabgui` and `jabls` only. Suites that need a network or a database were not run, and `LocalizationConsistencyTest` was excluded after it deadlocked on the audit machine.
- Cost and business impact are judgements, scored against written rules ([section 5.1](#51-method)).

## <span class="num">3</span> Data visualizations

This section shows the results of Stages 1 and 2 as charts, in the order of the tasks. The three charts the assignment asks for come first: the distribution of code smells ([Figure 1](#fig-1)), complexity against change frequency ([Figure 2](#fig-2)) and the hotspot matrix ([Figure 3](#fig-3)).

### <span class="num">3.1</span> Code smell distribution (Tasks 1.1, 1.2)

<figure id="fig-1" data-title="Code smell distribution">

![Code smell distribution](./charts/report/02_code_smell_distribution.png)

<figcaption><strong>Figure 1.</strong> Code smells in production code, each found by the rule of Table 4. A: share of the code inside each smell, by module, with the number of instances. B: the 12 files with the most smell instances.</figcaption>
</figure>

The typical production file is small: half of the files have at most 50 lines of code, 90% at most 203. The same holds for methods. The median method has a cyclomatic complexity of 1 and a cognitive complexity of 2.

Only 137 methods exceed a cyclomatic complexity of 14, and together they hold 4.8% of the code. In the benchmark behind this threshold they hold 10% [2], so JabRef's methods are simpler than those of comparable systems. The exceptions are parsers and converters: `RTFChars.transformSpecialCharacter` has a cyclomatic complexity of 148, and `RisImporter.importDatabase` a cognitive complexity of 304.

Inheritance is shallow: the mean depth (DIT) is 1.4, and only 34 classes are 4 or more levels deep. Coupling varies more. The median class is coupled to 7 others (CBO), 90% to at most 19, and the three most coupled classes are `JabRefCliPreferences` (104), `LibraryTab` (102) and `MainMenu` (89). No published thresholds exist for DIT and CBO, so they are reported as distributions.

Of the smells, God Class covers the most code ([Figure 1](#fig-1) A). The 108 God Classes sit in 106 files that hold 24.2% of the production code. Long Methods, the 92 methods above 74 lines, hold 5.0%, half the share of the benchmark [2]. Duplicated blocks of 6 or more lines make up 7.3% of the code, or 6.0% without package and import lines.

Shotgun Surgery and Feature Envy were not found: HIST reports no method pair that changes together often enough ([section 2.9](#29-limitations)).

The smells concentrate in importers and in the OpenOffice integration ([Figure 1](#fig-1) B). `MedlineImporter` alone has 39 instances, most of them duplicated blocks, followed by `CitaviXmlImporter` and `SearchToSqlVisitor`. None of the hotspots of [section 3.2](#32-complexity-and-change-frequency-tasks-13-21) is among these 12 files.

### <span class="num">3.2</span> Complexity and change frequency (Tasks 1.3, 2.1)

In the analysed two years 2,978 commits were made by 360 people. Half of the production files changed at most 3 times, 90% at most 9 times. The most changed file, `JabRefCliPreferences`, changed 119 times. A file had a median of 2 authors in that period, and its main author made a median of 60% of its commits. How files change together is shown in [section 3.3](#33-logical-coupling-task-22).

<figure id="fig-2" data-title="Complexity against change frequency">

![Complexity against change frequency](./charts/report/01_complexity_vs_change.png)

<figcaption><strong>Figure 2.</strong> Complexity against change frequency of the 2,291 production files (log scales). Each point is a file. The dashed line marks the 80% complexity threshold, the dotted lines the 70% and 90% thresholds; numbers mark the top hotspots of Table 5.</figcaption>
</figure>

Complexity and change frequency are strongly related ([Figure 2](#fig-2)): the rank correlation (Spearman) between them is 0.54, and Cohen [10] counts a correlation of 0.50 or more as large. More complex files thus tend to change more often. Many files depart from this trend, however. 438 files lie above the 80% complexity threshold, and 139 of them changed at most 5 times. The file with the highest total complexity, `MedlineImporter` (cyclomatic sum 339), changed 13 times. Complex code of this kind costs little while nobody has to change it.

The hotspots are the complex files that change most often, at the right of the chart. [Figure 3](#fig-3) shows how stable their order is when the open choices of [section 2.6](#26-hotspots) change.

<figure id="fig-3" data-title="Hotspot matrix">

![Hotspot matrix](./charts/report/05_hotspot_matrix.png)

<figcaption><strong>Figure 3.</strong> Hotspot matrix: rank of the 15 leading files in each of the 18 rankings. A column combines a complexity measure, a commit window and a complexity threshold; "–" means the file is below that threshold.</figcaption>
</figure>

The first four files hold the same places in all 18 rankings. `JabRefFrame` and `CitationRelationsTab` share fifth place: `JabRefFrame` is fifth when commits of 24 months are counted, `CitationRelationsTab` when those of 12 months are counted. Both are therefore reported (Table 5). The next files, `MainTable`, `ImportHandler` and `GroupTreeViewModel`, never reach the top 5.

<p class="table-caption" id="tab-5" data-title="Top hotspots"><strong>Table 5.</strong> The top hotspots by median rank over the 18 rankings; the two files at position 5 are tied.</p>

| Position | File | Module | Commits 24 / 12 months | Cyclomatic sum | LOC | Median rank | Best–worst |
| :---: | :--- | :---: | :---: | ---: | ---: | :---: | :---: |
| 1 | `JabRefCliPreferences` | `jablib` | 119 / 79 | 287 | 2,246 | 1 | 1–1 |
| 2 | `JabRefGuiPreferences` | `jabgui` | 69 / 52 | 133 | 1,130 | 2 | 2–2 |
| 3 | `JabRefGUI` | `jabgui` | 68 / 41 | 44 | 530 | 3.5 | 3–4 |
| 3 | `LibraryTab` | `jabgui` | 65 / 47 | 192 | 1,217 | 3.5 | 3–4 |
| 5 | `JabRefFrame` | `jabgui` | 63 / 35 | 92 | 833 | 5.5 | 5–6 |
| 5 | `CitationRelationsTab` | `jabgui` | 53 / 38 | 74 | 911 | 5.5 | 5–7 |

Two of the six files hold the preferences of the whole application. The other four are the entry point and the main windows of the GUI. `JabRefGUI` is the least complex of them (cyclomatic sum 44) and enters only because it changes so often.

### <span class="num">3.3</span> Logical coupling (Task 2.2)

<figure id="fig-4" data-title="Hidden-coupling pairs">

![Coupling pairs](./charts/report/08_coupling_pairs.png)

<figcaption><strong>Figure 4.</strong> The 10 production pairs with more than 70% co-change (≥ 5 shared commits) and no direct static dependency, with the confidence in both directions. Another 11 pairs above the threshold are explained by a direct dependency.</figcaption>
</figure>

Of 24,979 co-changed file pairs, 303 share at least 5 commits, and 50 of those change together in more than 70% of the commits of one file. 26 of them are production pairs, 21 remain once build manifests are removed, and **10 have no direct dependency**. The result is stable: a threshold of 80% leaves 1 pair, one of 60% adds 9 weaker ones.

**6 of the 10 pairs belong to the Git integration** (`GitPullAction`, `GitPushAction`, `GitHandler`, `GitStatusChecker`, `GitRevisionLocator`), 4 of them across the `jabgui` ↔ `jablib` boundary. Each pair is linked through an intermediary class, which carries the hidden contract.

### <span class="num">3.4</span> Knowledge loss (Task 2.3)

<figure id="fig-5" data-title="Knowledge loss: authors and maintainers">

![Knowledge loss](./charts/report/09_knowledge_loss.png)

<figcaption><strong>Figure 5.</strong> A: the files that answer Task 2.3, read once by authorship over the whole history and once by the changes of the last two years. B: code whose only author has left, by that author, with the number of people who changed it in the last two years.</figcaption>
</figure>

Task 2.3 asks for complex core components that are maintained almost exclusively by one developer, especially if that developer is no longer active. "Maintained by one developer" can be read in two ways, and we check both:
- **author:** who knows the file, by the Degree of Authorship over its whole history ([section 2.8](#28-knowledge-loss));
- **maintainer:** who changed the file in the last two years.

"Especially if no longer active" decides which cases come first. It does not exclude the others.

Of the 2,291 production files, 114 contain a method with a cyclomatic complexity above 14, and 10 of them are core: more than 22 other files depend on each. Table 6 shows these ten files under both readings.

<p class="table-caption" id="tab-6" data-title="Complex core files: authors and maintainers"><strong>Table 6.</strong> The 10 complex core files: their authors over the whole history and the people who changed them in the last two years. * = has left the project.</p>

| File | Most complex method | Files depending on it | Authors (whole history) | People who changed it in 2 years | Most active of them |
| :--- | :---: | ---: | :--- | :---: | :--- |
| `NativeDesktop` | 22 | 56 | Oliver Kopp | 3 | Oliver Kopp, 50% |
| `LibraryTab` | 15 | 58 | mortenalver* | 16 | Oliver Kopp, 33% |
| `Date` | 18 | 25 | Tobias Diez* | 4 | jadegold55, 25% |
| `Author` | 24 | 33 | Oliver Kopp, Tobias Diez* | 1 | Oliver Kopp, 100% |
| `Month` | 26 | 23 | Oliver Kopp, Tobias Diez* | 3 | Prasanth, 33% |
| `ViewModelListCellFactory` | 15 | 39 | Tobias Boceck*, Tobias Diez* | 4 | Skyhawkcoder30, 25% |
| `URLDownload` | 18 | 45 | Oliver Kopp, Simon Harrer*, Stefan Kolb* | 7 | Oliver Kopp, 33% |
| `StringUtil` | 16 | 232 | Oliver Kopp, Oscar Gustafsson* | 9 | Oliver Kopp, 39% |
| `BibtexParser` | 21 | 29 | Oliver Kopp and 3 others* | 9 | Oliver Kopp, 35% |
| `BibEntry` | 80 | 634 | Oliver Kopp, Tobias Diez* | 13 | Oliver Kopp, 38% |

By authorship, three of the ten files have a single author, and two of these authors have left: `LibraryTab` (mortenalver, last commit in 2011) and `Date` (Tobias Diez, last commit in 2023).

By maintenance the picture turns around. In the last two years 16 people changed `LibraryTab` and 4 changed `Date`. Their only author created the file long ago, and the Degree of Authorship weighs creating a file heavily ([section 2.9](#29-limitations)); other people maintain these files today. Only `Author` was changed by a single person, Oliver Kopp, who is active, and he changed it once.

**No complex core file of JabRef is maintained by a single developer today.** Single ownership is common, but not in the complex core. 1,560 files have one author, and 694 of the 1,436 files changed in the last two years were changed by one person only. Almost all of them are simple or used by few other files.

The knowledge that has left the project lies elsewhere ([Figure 5](#fig-5) B). In 659 files, holding 23.6% of the code, the only author has left. These files fall into two groups:
- **Code that others have taken over.** The 145 files of Tobias Diez were changed by 98 people in the last two years, the 46 files of mortenalver by 81. Their knowledge has passed to new people through this work.
- **Recent features that few people touch.** The 63 files of Yubo Cao, the guided walkthrough and the welcome tab (5,828 lines), were changed by 13 people; the 51 files of antalk2 in the OpenOffice integration by 6. Little other code uses them: no file of Yubo Cao has more than 15 dependants. A fault stays inside the feature, but the feature has no one who knows it well.

Across the whole system, 9 developers would have to leave before more than half of the files lose their last author (truck factor 9).

### <span class="num">3.5</span> Test coverage (input to Task 3.3)

<figure id="fig-6" data-title="Coverage of the code behind the three issues">

![Coverage of the issue areas](./charts/report/13_coverage_risk.png)

<figcaption><strong>Figure 6.</strong> Line coverage by unit tests of the code behind the three issues; dashed lines: module averages.</figcaption>
</figure>

Line coverage is 64.5% in `jablib` (12,486 tests), 41.0% in `jabgui` (2,116 tests) and 5.8% in `jabls` (3 tests). Each issue is weakest where the change has to happen: the Git logic is 78% covered but the Git UI only 26% (`GitPullAction` 0%), the preference hubs 19%, the walkthrough 17%, the welcome tab 11% and `jabls` 6%. The coverage of the classes each refactoring changes sets its risk ([section 5](#5-prioritised-roadmap-task-33)).

### <span class="num">3.6</span> From signals to issues

<figure id="fig-7" data-title="Evidence matrix: candidate areas and signals">

![Evidence matrix](./charts/report/10_stage3_evidence_matrix.png)

<figcaption><strong>Figure 7.</strong> Thirteen candidate areas against the signals of Stages 1 and 2: hotspot (top 5), change coupling (hidden pair), design smell (God Class or Long Method), knowledge loss (truck-factor-1 package whose developer has left) and duplication.</figcaption>
</figure>

[Figure 7](#fig-7) collects, for every area that a result above points to, how many signals it shows. The preferences subsystem is the only area with all five. The OpenOffice integration follows with four: it holds 13 God Classes, 770 duplicated lines and 58 files whose only author has left, but none of its files is a top hotspot.

Five areas show three signals: `LibraryTab`, the main window, the citation relations tab, the Git integration and the guided walkthrough. Duplication occurs in 12 of the 13 areas and therefore separates them least. The issues of [section 4](#4-diagnostic-cards-tasks-31-32) are chosen from this matrix.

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

<p class="table-caption" id="tab-7" data-title="Symptoms of issue #1"><strong>Table 7.</strong> Measured symptoms of issue #1 and the root causes (below) they point to.</p>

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

<figure id="fig-8" data-title="Preferences: today and proposed">

![Preferences today and proposed](./report/diagrams/preferences_today_vs_proposed.svg)

<figcaption><strong>Figure 8.</strong> Preferences today (one registry that every consumer reaches through one object) and proposed (each feature owns and registers its group; consumers receive only the group they read).</figcaption>
</figure>

**Refactorings.**
- <a id="r1-1"></a>**R1.1 Move each settings group out of the hub into its feature** (Extract Class per group + registry, Strangler migration; [Figure 8](#fig-8)). 1,825 of 2,943 CLI-hub lines and 1,146 of 1,465 GUI-hub lines are in feature regions. Each group becomes a small `XxxPreferencesGroup` class next to its `XxxPreferences` model, with its keys, defaults and `bind*` calls; stored key names stay unchanged (47 migration references move along). The hub keeps the store, the `bind*` primitives and the list of groups, which also replaces the two hand-kept `initializeAll()` lists. *Success check:* hub commits that are other features' work 91% → ≈ 0 for migrated groups.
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

<p class="table-caption" id="tab-8" data-title="Symptoms of issue #2"><strong>Table 8.</strong> Measured symptoms of issue #2 and the root causes (below) they point to.</p>

| Symptom | Evidence | Cause |
| :--- | :--- | :---: |
| Hidden coupling | 6 of the 10 hidden pairs; 4 cross the module boundary, although the UI is meant to reach Git only through `GitSyncService` / `GitStatusViewModel` | 1, 2 |
| Changes cross modules | 10 commits changed ≥ 2 cluster files, typically in both modules (e.g. 15 `jabgui` + 11 `jablib` files for the access-token configuration) | 1, 2 |
| Invisible to static analysis | Small classes (60–425 SLOC); one complexity smell on the UI side (`GitPullAction.execute()`, Cognitive 18), none in `GitPushAction` | 3 |
| The flaw is spreading | `GitAutoSync` (2026-09-06) assembles the pull protocol twice more, in a different order from the manual pull ([Figure 9](#fig-9)) | 1 |
| Different results for the user | Cancelling a manual pull leaves the automatic changes in the library; both automatic flows ask about conflicts first | 1 |

**Root causes.**
1. **The use case is orchestrated in the UI action.** <span class="ev ev-strong">strong</span><br>`GitPullAction` runs the pull protocol itself (prepare merge → apply automatic plan → conflict dialog → apply resolved → write file → finalise → refresh) and imports 10 types from `logic.git` to do it. The service offers only the individual steps, so every protocol change is made on both sides of the module boundary: a **layering violation**, application logic in the presentation layer.
2. **Cross-cutting concerns threaded through every layer.** <span class="ev ev-moderate">moderate</span><br>Errors, authentication, repository detection and file synchronisation have no single home. 4 of the 6 shared commits after the feature's first month were such concerns (e.g. "Allow configuration of git PAT", "Gracefully handle JGit errors"); the 4 commits of the initial build (2025-08, one contributor) are not counted.
3. **Two parallel actions without a shared abstraction.** <span class="ev ev-moderate">moderate</span><br>Pull and push repeat the same skeleton (13 shared dependencies, no shared code), so changes are mirrored by hand: a structural DRY violation that CPD cannot see.

<figure id="fig-9" data-title="The pull protocol in three UI flows">

![Git pull protocol](./charts/report/12_git_pull_protocol.png)

<figcaption><strong>Figure 9.</strong> The pull protocol as assembled in three UI flows; numbers give the order of the steps. The manual pull applies the automatic changes <em>before</em> asking about conflicts, the automatic flows ask first.</figcaption>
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

<p class="table-caption" id="tab-9" data-title="Symptoms of issue #3"><strong>Table 9.</strong> Measured symptoms of issue #3 (application code files only). The owner's share counts added lines; ownership in section 2 counts commits, so two features show 78% here.</p>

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

<p class="table-caption" id="tab-10" data-title="Pattern check of the GUI hotspots"><strong>Table 10.</strong> The other GUI hotspots checked for cause 1 of <a href="#41-issue-1-preferences-subsystem-cost-of-change">issue #1</a> (non-bulk commits, finished reset/import series excluded; commit type from the commit message).</p>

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

Each of the 11 refactorings gets a cost, a risk and an impact score ([Table 11](#tab-11)), following the two criteria of the assignment. **Measured:** risk (unit-test line coverage of the classes the refactoring changes) and technical impact (how often the team touches that code). **Judged** against the written rules: cost and business impact (how much the code slows down feature delivery); every reason is recorded in `stage3/prioritization.csv`.

<p class="table-caption" id="tab-11" data-title="Scoring rules"><strong>Table 11.</strong> Rules for scoring cost, risk and impact.</p>

| Score | 1 | 2 | 3 |
| :--- | :--- | :--- | :--- |
| **Cost** | S: ≤ 5 production files, one pull request | M: 6–30 files, an API change between modules, or a new test suite for ~10 classes | L: > 30 files or many pull requests |
| **Risk** (measured) | low: process or test-only change, or ≥ 60% coverage | medium: 30–60%, or a user-visible behaviour must be decided | high: < 30% |
| **Technical impact**: how often the team touches the code (measured) | less than monthly: < 24 commits in 24 months to the code the item changes or protects | monthly to weekly: 24–103 commits | weekly or more: ≥ 104 commits |
| **Business impact**: how much it slows feature delivery | does not slow feature work | some feature changes need extra work: the same change in two places or modules, no knowledgeable reviewer, or behaviour to be worked out first | most feature work in the area has to edit this code (≥ 50% of its commits are other features' work) |

**Value** = technical + business impact (2–6). **Quick win** = cost S, risk low and value ≥ 3 (low risk, immediate value); **Strategic** = value ≥ 4 otherwise; **Fill-in** = cost S, value 3 or not low-risk (done in the pull request that touches the same code); **Later** = cost M/L and value ≤ 3.

### <span class="num">5.2</span> Issues ranked

<p class="table-caption" id="tab-12" data-title="Issues ranked"><strong>Table 12.</strong> The three issues ranked by the value of their best refactoring, then by how often the team touches the area (commits in 24 months). Coverage: where the change happens; fix cost: of the strategic refactoring.</p>

| Priority | Issue | Commits 24m | Slows delivery because | Coverage | Fix cost | Value |
| :---: | :--- | ---: | :--- | :---: | :---: | :---: |
| 1 | [#1 Preferences subsystem](#41-issue-1-preferences-subsystem-cost-of-change) | 258 | 91% of hub commits are other features' work: a new setting means editing the hub, in two modules | 19% | L | 6 |
| 2 | [#3 Orphaned features](#43-issue-3-orphaned-features-knowledge-loss) | 97 | changes have no knowledgeable reviewer; changes by others stay small | 14% | M | 4 |
| 3 | [#2 Git integration](#42-issue-2-git-integration-hidden-coupling) | 50 | a pull-protocol change is made in 3 UI flows and across the module boundary | 26% | M | 4 |

Issue #1 comes first on both criteria: its code is touched weekly and most of that work belongs to other features. Issues #3 and #2 tie on value; #3 ranks higher because the team touches it twice as often and its first steps are cheap and safe. Issue #2 carries the only user-visible defect (a cancelled manual pull leaves changes in the library); a team that weighs this higher can swap ranks 2 and 3 without changing the waves.

### <span class="num">5.3</span> Refactorings ranked

<figure id="fig-10" data-title="Prioritisation matrix: cost, value and risk">

![Prioritisation matrix](./charts/report/14_prioritization_matrix.png)

<figcaption><strong>Figure 10.</strong> The 11 refactorings by cost and value; the colour gives the risk from the coverage of the changed code, stars mark the quick wins.</figcaption>
</figure>

<p class="table-caption" id="tab-13" data-title="Prioritised refactorings"><strong>Table 13.</strong> The 11 refactorings ranked by value, then cost, then risk. T / B = technical / business impact.</p>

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

The rank says what is worth most; the waves say what can safely go first. Every success check is a number that can be measured again on a later version of the code, so the team can see whether the causes are going away.

<p class="table-caption" id="tab-14" data-title="Waves, entry conditions and exit criteria"><strong>Table 14.</strong> The four roadmap waves, with the condition for starting each wave and the criteria for finishing it (success checks from <a href="#4-diagnostic-cards-tasks-31-32">section 4</a>).</p>

| Wave | Items | Starts when | Done when |
| :---: | :--- | :--- | :--- |
| <span class="wave">1</span> Quick wins | [R3.1](#r3-1), [R3.4](#r3-4), [R2.4](#r2-4) (frozen) | now | 4 of 4 orphaned features have a named maintainer; coverage reported on pull requests; new `gui.git` → `logic.git.merge` / `io` imports fail the build |
| <span class="wave">2</span> Safety nets | [R3.2](#r3-2); service-level pull tests; one round-trip test per preference group | owners named (for [R3.2](#r3-2)) | the five pull cases pass at service level; every group about to move has a round-trip test; the five classes of [R3.2](#r3-2) are tested |
| <span class="wave">3</span> Strategic | [R1.1](#r1-1) one group at a time, its consumers taking the group; [R2.1](#r2-1) with [R2.2](#r2-2) and [R2.3](#r2-3) | its wave-2 tests exist; the pull step order is decided | migrated groups no longer change the hub; pull assembled in 1 place (today 3); Git failures mapped in 1 place; 1 precondition helper |
| <span class="wave">4</span> Follow-ups | [R2.4](#r2-4) strict, [R1.2](#r1-2) for the rest, [R1.3](#r1-3), [R3.3](#r3-3) | the item it depends on is done | 0 frozen violations; no whole-object consumer reading ≤ 2 groups; GUI preferences compose the CLI ones; 0 duplicated lines in the walkthrough |

## References

<div class="references">

- [1] Heitlager, I., Kuipers, T., & Visser, J. (2007). A practical model for measuring maintainability. *Proceedings of QUATIC 2007*, 30–39.
- [2] Alves, T. L., Ypma, C., & Visser, J. (2010). Deriving metric thresholds from benchmark data. *Proceedings of ICSM 2010*, 1–10.
- [3] Palomba, F., Bavota, G., Di Penta, M., Oliveto, R., De Lucia, A., & Poshyvanyk, D. (2013). Detecting bad smells in source code using change history information. *Proceedings of ASE 2013*, 268–278.
- [4] Tornhill, A. (2015). *Your Code as a Crime Scene*. Pragmatic Bookshelf.
- [5] Saisana, M., Saltelli, A., & Tarantola, S. (2005). Uncertainty and sensitivity analysis techniques as tools for the quality assessment of composite indicators. *Journal of the Royal Statistical Society: Series A*, 168(2), 307–323.
- [6] OECD & JRC (2008). *Handbook on Constructing Composite Indicators: Methodology and User Guide*. OECD Publishing.
- [7] Zimmermann, T., Weißgerber, P., Diehl, S., & Zeller, A. (2004). Mining version histories to guide software changes. *Proceedings of ICSE 2004*, 563–572.
- [8] Avelino, G., Passos, L., Hora, A., & Valente, M. T. (2016). A novel approach for estimating truck factors. *Proceedings of ICPC 2016*, 1–10.
- [9] Avelino, G., Constantinou, E., Valente, M. T., & Serebrenik, A. (2019). On the abandonment and survival of open source projects: An empirical investigation. *Proceedings of ESEM 2019*, 1–12.
- [10] Cohen, J. (1988). *Statistical Power Analysis for the Behavioral Sciences* (2nd ed.). Lawrence Erlbaum Associates.

</div>
