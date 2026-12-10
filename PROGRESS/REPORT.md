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

We rate the maintainability of JabRef **3 out of 5 (adequate)**. Most of the code is simple and stable, has little duplication, and the logic layer is well tested (64.5% line coverage). The debt is concentrated: 116 of the 2,291 production files (5%) are both complex and changed often. A 4 would require changes that stay local, which the three issues of [section 4](#4-diagnostic-cards-tasks-31-32) prevent; a 2 would mean debt spread across the code base. The fixes can build on what is there (a registry for preference bindings, an interface for resolving Git conflicts, architecture tests), and 135 of the 360 contributors of the last 24 months are still active.

## <span class="num">2</span> Methodology and setup

Sections 3–5 follow the Stage and Task numbering of the assignment (Tasks 1.1–3.3). Thresholds and selection rules come from published studies; they are cited by number in square brackets and listed under [References](#references).

### <span class="num">2.1</span> Scope

The audit covers the public JabRef repository (`github.com/JabRef/jabref`) as it stood on **18 November 2026**, at commit `454ee66`. Every static measurement in this report describes this version of the code, and every root cause is checked against it. 

The repository holds 4,073 files with 446,248 lines of source code (SLOC, counted by `scc`), 72% of them Java. The analysis concentrates on the **production code: 2,291 Java files with 208,262 SLOC**. Almost all of it lies in two of the 7 Gradle modules: `jablib`, the logic and data model, and `jabgui`, the user interface. The tests add 966 files and 112,603 SLOC, about half a line of test code for every line of production code.

The analysis of change frequency and coupling covers the **two years before that version, from 18 November 2024 to 18 November 2026**. In that period 4,330 commits were made, merges not counted. Bots wrote 1,352 of them and are excluded, which leaves **2,978 commits by 360 people**.

Authorship is the exception. Who knows a file depends on who created it, so it is computed from the whole history of every file.

### <span class="num">2.2</span> Toolchain and configuration

We chose one primary tool for each analysis category the assignment requires and ran all of them ourselves on the analysed version. Table 2 lists what each tool measured and every setting we chose or changed. Our Python scripts then apply the rules of sections 2.4–2.8 to these outputs.

<p class="table-caption" id="tab-2" data-title="Toolchain and configuration"><strong>Table 2.</strong> The tool used for each analysis category, its version, and what we measured with it and how.</p>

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

Some results need more than one threshold, and for those the studies describe a whole procedure. Sections 2.5–2.8 explain these procedures in the order of the tasks. Table 3 lists every rule used in the report, with its source and the section that explains it.

<p class="table-caption" id="tab-3" data-title="Rules and their sources"><strong>Table 3.</strong> The rule behind each result of the report and its source; the last column points to the explanation.</p>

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

Most code smells can be seen in a single version of the code, and PMD finds them with its rules (Table 2). Some smells only show in how the code changes over time. Shotgun Surgery means that one change forces small changes in many classes. Feature Envy means that a method changes together with another class more than with its own. To look for such smells we use HIST [3], which reads them from the commit history.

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

<figcaption><strong>Figure 1.</strong> Code smells in production code, each found by the rule of Table 3. A: share of the code inside each smell, by module, with the number of instances. B: the 12 files with the most smell instances.</figcaption>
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

<figcaption><strong>Figure 2.</strong> Complexity against change frequency of the 2,291 production files (log scales). Each point is a file. The dashed line marks the 80% complexity threshold, the dotted lines the 70% and 90% thresholds; numbers mark the top hotspots of Table 4.</figcaption>
</figure>

Complexity and change frequency are strongly related ([Figure 2](#fig-2)): the rank correlation (Spearman) between them is 0.54, and Cohen [10] counts a correlation of 0.50 or more as large. More complex files thus tend to change more often. Many files depart from this trend, however. 438 files lie above the 80% complexity threshold, and 139 of them changed at most 5 times. The file with the highest total complexity, `MedlineImporter` (cyclomatic sum 339), changed 13 times. Complex code of this kind costs little while nobody has to change it.

The hotspots are the complex files that change most often, at the right of the chart. [Figure 3](#fig-3) shows how stable their order is when the open choices of [section 2.6](#26-hotspots) change.

<figure id="fig-3" data-title="Hotspot matrix">

![Hotspot matrix](./charts/report/05_hotspot_matrix.png)

<figcaption><strong>Figure 3.</strong> Hotspot matrix: rank of the 15 leading files in each of the 18 rankings. A column combines a complexity measure, a commit window and a complexity threshold; "–" means the file is below that threshold.</figcaption>
</figure>

The first four files hold the same places in all 18 rankings. `JabRefFrame` and `CitationRelationsTab` share fifth place: `JabRefFrame` is fifth when commits of 24 months are counted, `CitationRelationsTab` when those of 12 months are counted. Both are therefore reported (Table 4). The next files, `MainTable`, `ImportHandler` and `GroupTreeViewModel`, never reach the top 5.

<p class="table-caption" id="tab-4" data-title="Top hotspots"><strong>Table 4.</strong> The top hotspots by median rank over the 18 rankings; the two files at position 5 are tied.</p>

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

Of the 2,291 production files, 114 contain a method with a cyclomatic complexity above 14, and 10 of them are core: more than 22 other files depend on each. Table 5 shows these ten files under both readings.

<p class="table-caption" id="tab-5" data-title="Complex core files: authors and maintainers"><strong>Table 5.</strong> The 10 complex core files: their authors over the whole history and the people who changed them in the last two years. * = has left the project.</p>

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

The three issues come from the evidence matrix of [section 3.6](#36-from-signals-to-issues): the areas with the most signals, and among equals the one changed most often.

<p class="table-caption" id="tab-6" data-title="The three most critical issues"><strong>Table 6.</strong> The three most critical issues: signals of the evidence matrix (of 5), changes in the last 24 months and the main finding.</p>

| # | Issue | Signals | Commits (24 m) | Main finding |
| :---: | :--- | :---: | ---: | :--- |
| 1 | [Preferences subsystem](#41-issue-1-preferences-subsystem) | 5 | 253 | Hotspots #1 and #2; every feature that needs a setting has to edit them |
| 2 | [OpenOffice integration](#42-issue-2-openoffice-integration) | 4 | 108 | Three citation engines built side by side; 13 God Classes; 25% covered; the author of half its files has left |
| 3 | [Main window](#43-issue-3-main-window) | 3 | 149 | Three of the top five hotspots (`JabRefGUI`, `LibraryTab`, `JabRefFrame`); new features are wired in by hand |

A few remarks on the selection:
- Issues #1 and #3 have the same mechanism: central classes that every new feature must edit. The cards treat them apart because the code and the fixes differ.
- Five areas show three signals. Two of them, `LibraryTab` and `JabRefFrame`, form issue #3 together with `JabRefGUI`, because they share one cause. The other three change less often: the citation relations tab (57 commits), whose growth comes from redesigns of a young feature; the Git integration (51 commits), which holds 6 of the 10 hidden-coupling pairs of [section 3.3](#33-logical-coupling-task-22); and the guided walkthrough (33 commits), whose only author has left.
- Task 2.3 found no complex core file maintained by one person ([section 3.4](#34-knowledge-loss-task-23)). Knowledge loss therefore appears inside issue #2, which holds the largest block of code whose only author has left, and not as an issue of its own.

Each card gives the measured symptoms, the root causes, the refactoring proposals and the risk of carrying them out. A root cause is a property of the code or of the way it is developed that produces the symptoms through a mechanism we can show in the data. Only causes still at work in the analysed version are reported, and each one states the evidence it rests on. The risk of a refactoring follows from the unit-test coverage of the code it changes, in the bands of [section 2.4](#24-thresholds-and-their-sources): high below 60%, medium from 60% to 80%, low from 80% or for a change that touches no production code.

<div class="card">

### <span class="num">4.1</span> Issue #1: Preferences subsystem

<div class="kpis">
<div class="kpi"><span class="kv">#1, #2</span><span class="kl">hotspot ranks of the two central classes</span></div>
<div class="kpi"><span class="kv">91%</span><span class="kl">of their commits are other features' work</span></div>
<div class="kpi"><span class="kv">304</span><span class="kl">files receive the whole preferences object</span></div>
</div>

`JabRefCliPreferences` (`jablib`) and `JabRefGuiPreferences` (`jabgui`) store the settings of the whole application; the interfaces `CliPreferences` and `GuiPreferences` give access to them. Below they are called the central classes.

#### Symptoms

<p class="table-caption" id="tab-7" data-title="Symptoms of issue #1"><strong>Table 7.</strong> Measured symptoms of issue #1 and the root causes they point to.</p>

| Symptom | Evidence | Cause |
| :--- | :--- | :---: |
| Changed very often, by many people | `JabRefCliPreferences` 119 commits by 45 people, `JabRefGuiPreferences` 69 by 33: hotspots #1 and #2 | 1, 3 |
| Large and incoherent | 2,246 + 1,130 lines of code; coupling (CBO) 104 + 46; God Class in both | 1, 2 |
| Wide, not deep | 182 methods and constructors, none with a complexity above 14 (the highest is 13): the classes are hard to change because of how much they hold, not because of difficult logic | 1 |
| Every change spreads | Median 10 files per commit; 427 other production files changed together with them, in 163 packages; 92% of the commits also change another package | 1 |
| Keeps growing | 3,459 → 4,408 lines in the 24 months (CLI class +31%, GUI class +20%) | 1, 3 |
| Broad dependency | 304 production files receive the whole preferences object | 2 |

The detector for scattered changes (HIST, [section 2.5](#25-code-smells-in-the-change-history)) finds no Shotgun Surgery here, because each of the 427 partner files changes with the central classes only a few times ([section 2.9](#29-limitations)). The spread is visible in the commit counts above.

#### Root causes

1. **One central place for every feature's settings.** The keys, default values and bindings of all settings live in the central classes (118 public keys, 29 groups of settings), so no feature can add a setting without editing them. Of the 76 commits to `JabRefCliPreferences` (bulk commits and a finished clean-up series left out), 69 (91%) are other features' work by 34 people: OCR, AI, OpenOffice, fetchers and others. They also change the feature's own code (80%), its settings model (72%) and a preferences tab (46%). This breaks the Open/Closed principle (every new setting modifies the class) and the Single Responsibility principle (each feature is a reason to change it).
2. **Split by layer through inheritance, not by feature.** `JabRefGuiPreferences` extends `JabRefCliPreferences`. This cut the central place in two without removing it: 12% of the commits change both classes. One object gives access to 56 groups of settings and is passed to 304 production files. The median consumer reads 1 group; 229 files read at most 2, and 87 read none and only pass the object on. This breaks the Interface Segregation principle.
3. **No place for a feature to keep its own settings.** The code offers no way for a feature to register settings itself, so the convention is to add them to the central classes. Clean-up work by the maintainers made the classes consistent (28 of the 29 groups follow one pattern), while the CLI class grew by 704 lines.

<figure id="fig-8" data-title="Preferences: today and proposed">

![Preferences today and proposed](./report/diagrams/preferences_today_vs_proposed.svg)

<figcaption><strong>Figure 8.</strong> Preferences today (one central place that every consumer reaches through one object) and proposed (each feature owns and registers its group of settings; consumers receive only the group they read).</figcaption>
</figure>

#### Refactoring proposals

<p class="table-caption" id="tab-8" data-title="Refactoring proposals for issue #1"><strong>Table 8.</strong> Refactoring proposals for issue #1: the root cause each one removes, how its success is measured, and its risk from the unit-test coverage of the code it changes.</p>

| Refactoring | Cause | Measure of success | Today → goal | Coverage of the changed code | Risk |
| :--- | :---: | :--- | :---: | :---: | :---: |
| <a id="r1-1"></a>**R1.1 Move each group of settings into its feature.** Extract Class per group plus a registry, one group at a time ([Figure 8](#fig-8)). Each group becomes a small class next to the feature's settings model, with its keys, defaults and bindings; stored key names stay unchanged. 1,825 of the 2,943 lines of `JabRefCliPreferences` and 1,146 of the 1,465 lines of `JabRefGuiPreferences` belong to single features. | 1, 3 | Commits to the central classes that are other features' work | 91% → about 0 for moved groups  | 19% | high |
| <a id="r1-2"></a>**R1.2 Pass a class only the group it reads** (Interface Segregation). The logic layer already works this way (215 of 224 files take only a group). First the 87 classes that only pass the object on, then the 142 that read one or two groups. | 2 | Files that receive the whole object but read at most 2 groups | 229 → 0  | 33% (229 files) | high |
| <a id="r1-3"></a>**R1.3 Combine the GUI and CLI settings by delegation instead of inheritance**, after [R1.1](#r1-1). | 2 | Commits that change both central classes | 12% → shared storage code only  | 19% | high |

#### Risk assessment

All three refactorings change code covered below 60% and carry a high risk. Before [R1.1](#r1-1) moves a group of settings, a test that saves and reloads that group is needed; the stored key names stay unchanged, so the users' settings survive. Of the files [R1.2](#r1-2) changes, 40 receive the preferences by injection. For these a group that was not registered shows up only when the application runs, not when it is compiled.

</div>

<div class="card">

### <span class="num">4.2</span> Issue #2: OpenOffice integration

<div class="kpis">
<div class="kpi"><span class="kv">40</span><span class="kl">checks of the citation-style type, in 9 files</span></div>
<div class="kpi"><span class="kv">8.7%</span><span class="kl">test coverage of the code that calls LibreOffice</span></div>
<div class="kpi"><span class="kv">51 of 92</span><span class="kl">files of the core whose only author has left</span></div>
</div>

The integration inserts citations and bibliographies into LibreOffice documents: 140 files and 15,008 lines (7% of the production code) in `gui/openoffice`, `logic/openoffice` and `model/openoffice`. It formats citations with three engines: JStyle (since 2011, rebuilt in a layered design by antalk2 in 2021), CSL (2024) and BST (July 2026).

#### Symptoms

<p class="table-caption" id="tab-9" data-title="Symptoms of issue #2"><strong>Table 9.</strong> Measured symptoms of issue #2 and the root causes they point to.</p>

| Symptom | Evidence | Cause |
| :--- | :--- | :---: |
| Many large classes | 13 God Classes, more than any other area; the largest are `OOBibBase` (958 lines), `JStyle`, `CSLReferenceMarkManager` | 1, 2 |
| Changed often | 108 commits in 24 months; `OOBibBase` and `OpenOfficePanel` rank 14th among all files | 1 |
| Duplicated code | 770 duplicated lines; `BSTReferenceMarkManager` shares 51 blocks with `CSLReferenceMarkManager` | 2 |
| Hidden coupling | `OOBibBase` and `BSTReferenceMarkManager` change together (5 shared commits) without a direct dependency | 1, 2 |
| Poorly tested | 25% line coverage; the GUI part 3.6% | 3 |
| Knowledge has left | 58 files (3,415 lines) whose only author has left, 51 of them by antalk2 (last commit 2022) | 4 |

#### Root causes

1. **The engines share no interface for their work.** The common interface `OOStyle` has three methods: name, path and whether the style is built in. Every operation that differs between engines (insert a citation, update the bibliography, check the document, show the style dialog) therefore asks which engine is active: 40 such checks in 9 files, 11 each in `OOBibBase` and `OpenOfficePanel`. Adding the BST engine in July 2026 created 11 new files and also had to change 11 existing ones, among them `OOBibBase`, `OpenOfficePanel`, the style dialog (view and view model) and `JabRefCliPreferences`; the follow-up a month later changed `OOBibBase` and the style dialog again. This breaks the Open/Closed principle: each new engine modifies the classes that dispatch to the engines.
2. **A new engine is built by copying the previous one.** The BST classes mirror the CSL classes one to one (`BSTCitationOOAdapter`, `BSTReferenceMark`, `BSTReferenceMarkManager`, `BstUpdateBibliography`), and the two reference-mark managers share 51 duplicated blocks (131 and 123 duplicated lines). The CSL and BST engines also bypass the layered core that the JStyle engine uses: none of their files imports its `backend`, `frontend` or `action` packages. The integration thus holds two designs for the same job.
3. **No test seam for the document.** 62 of the 140 files call the LibreOffice API directly. These files are 8.7% covered, the other 78 files 47.1%. Without an interface that a test can replace, code that talks to the document can be tested only with LibreOffice running.
4. **The layered core lost its author.** antalk2 wrote the layered core in 2021–2022 and left in March 2022. 51 of its 92 files have no other author. In the last 24 months 11 people changed the core in 23 commits, while new work went into the CSL and BST engines (37 commits).

#### Refactoring proposals

<p class="table-caption" id="tab-10" data-title="Refactoring proposals for issue #2"><strong>Table 10.</strong> Refactoring proposals for issue #2: the root cause each one removes, how its success is measured, and its risk from the unit-test coverage of the code it changes.</p>

| Refactoring | Cause | Measure of success | Today → goal | Coverage of the changed code | Risk |
| :--- | :---: | :--- | :---: | :---: | :---: |
| <a id="r2-1"></a>**R2.1 Give the engines one interface for their work** (Replace Conditional with Polymorphism). The interface holds the operations that today check the style type; JStyle, CSL and BST each implement it, and `OOBibBase` and `OpenOfficePanel` call the active engine instead of asking which one it is. | 1 | Checks of the style type | 40 in 9 files → 1, where the engine is chosen  | 5.1% (9 files) | high |
| <a id="r2-2"></a>**R2.2 Merge the CSL and BST reference-mark managers** (Extract Superclass). The shared logic moves into one class; the engines keep only their differences. | 2 | Duplicated lines in the two managers | 254 → 0  | 4.2% | high |
| <a id="r2-3"></a>**R2.3 Put document access behind an interface**: a port with a LibreOffice adapter and an in-memory fake for tests. It starts with the operations the engines use: reference marks, text insertion, the bibliography section. | 3 | Test coverage of the code that calls LibreOffice | 8.7% → at least 60%  | 8.7% (62 files) | high |
| <a id="r2-4"></a>**R2.4 Name a maintainer for the layered core** (process). The repository has no `CODEOWNERS` file. The maintainer also decides whether the JStyle engine stays on the layered core or moves to the interface of [R2.1](#r2-1). | 4 | Active maintainer of the layered core | none → named  | none changed | low |

#### Risk assessment

[R2.1](#r2-1) to [R2.3](#r2-3) change code covered below 60% and carry a high risk; [R2.4](#r2-4) changes no code. [R2.3](#r2-3) comes first and proceeds one operation at a time: it lets the reference-mark managers of [R2.2](#r2-2) be tested without LibreOffice. [R2.1](#r2-1) changes mainly `OOBibBase` and `OpenOfficePanel`, which [R2.3](#r2-3) does not make testable; they need tests of their own first.

</div>

<div class="card">

### <span class="num">4.3</span> Issue #3: Main window

<div class="kpis">
<div class="kpi"><span class="kv">3 of 5</span><span class="kl">top hotspots are main-window classes</span></div>
<div class="kpi"><span class="kv">57–67%</span><span class="kl">of their commits are feature work</span></div>
<div class="kpi"><span class="kv">2 of 52</span><span class="kl"><code>LibraryTab</code> methods used by the median consumer</span></div>
</div>

Three classes of `jabgui` hold the application window together: `JabRefGUI` starts the application and creates its services, `JabRefFrame` lays out the window and manages its tabs, and `LibraryTab` is the tab of one open library.

#### Symptoms

<p class="table-caption" id="tab-11" data-title="Symptoms of issue #3"><strong>Table 11.</strong> Measured symptoms of issue #3 and the root causes they point to (commits: non-bulk commits of the 24 months).</p>

| Symptom | `JabRefGUI` | `JabRefFrame` | `LibraryTab` | Cause |
| :--- | :---: | :---: | :---: | :---: |
| Hotspot rank (median of 18 rankings) | 3.5 | 5.5 | 3.5 | 1 |
| Commits / people in 24 months | 44 / 18 | 47 / 28 | 48 / 16 | 1 |
| Commits that are feature work | 66% | 57% | 67% | 1 |
| Commits that also change other packages | 86% | 74% | 83% | 1 |
| Growth in 24 months (lines) | +68% | +55% | +35% | 1, 3 |
| Coupling (CBO) | 52 | 78 | 102 | 1, 2 |
| Files that depend on it | 1 | 2 | 58 | 2 |
| God Class | no | yes | yes | 1, 3 |
| Line coverage | 0% | 6.5% | 34% | — |

The three classes rarely change together (19 of 118 commits change more than one of them), so this is not hidden coupling but the same pattern in three places. `LibraryTab` and `JabRefFrame` were written by mortenalver, who left in 2011, but 16 and 28 people changed them in the last 24 months: they are not at risk of knowledge loss.

#### Root causes

1. **Features are wired into the window by hand.** `JabRefGUI` creates the application's services itself, keeps 19 of them in static fields and registers 22 for injection. A feature that needs a service (AI, the language server, the HTTP server, OAuth, Git, the walkthrough) therefore edits `JabRefGUI`: 29 of its 44 commits are feature work, and its commits changed 113 other packages. `JabRefFrame` and `LibraryTab` show the same share of feature work. This is the mechanism of [issue #1](#41-issue-1-preferences-subsystem) in another place: there is no way for a feature to plug itself in.
2. **`LibraryTab` is a wide central interface.** The 59 files that use it (found by a search of the source) call a median of 2 of its 52 public methods, and 48 call at most 3. The most used are the library's data (`getBibDatabaseContext`, 19 files), its undo manager (19) and the selected entries (12). Every change to the tab reaches files that need only one of these. This breaks the Interface Segregation principle, as in issue #1.
3. **Feature logic inside the window classes.** `JabRefFrame` also reconnects lost shared-database sessions (41 lines mention the shared database; the retry was added in October 2026) and executes commands passed in from the command line. These are responsibilities of their features, not of the window, and they break the Single Responsibility principle.

#### Refactoring proposals

<p class="table-caption" id="tab-12" data-title="Refactoring proposals for issue #3"><strong>Table 12.</strong> Refactoring proposals for issue #3: the root cause each one removes, how its success is measured, and its risk from the unit-test coverage of the code it changes.</p>

| Refactoring | Cause | Measure of success | Today → goal | Coverage of the changed code | Risk |
| :--- | :---: | :--- | :---: | :---: | :---: |
| <a id="r3-1"></a>**R3.1 Let features register their own services.** One module per feature creates, registers and stops its services; `JabRefGUI` only runs the list of modules. | 1 | `JabRefGUI` commits that are feature work | 66% → about 0 for moved services  | 0% | high |
| <a id="r3-2"></a>**R3.2 Pass consumers what they use, not the tab** (Interface Segregation, as [R1.2](#r1-2)). Most consumers need only the library context, the undo manager or the selected entries; they receive those objects or a small interface. | 2 | Files that receive the whole tab but call at most 3 of its methods | 48 → 0  | 35.8% (48 files) | high |
| <a id="r3-3"></a>**R3.3 Move feature logic out of `JabRefFrame`** (Extract Class): shared-database reconnection and command handling into classes of their own. | 3 | Lines of `JabRefFrame` that deal with the shared database | 41 → 0  | 6.5% | high |

#### Risk assessment

All three refactorings change code covered below 60% and carry a high risk. `JabRefGUI` has no unit tests, so [R3.1](#r3-1) can today be checked only by starting the application, and moving the creation of services can change the order in which they start. [R3.3](#r3-3) needs tests of the shared-database reconnection first.

</div>

## <span class="num">5</span> Prioritised roadmap (Task 3.3)

### <span class="num">5.1</span> Method

Each of the 11 refactorings gets a cost, a risk and an impact score ([Table 13](#tab-13)), following the two criteria of the assignment. **Measured:** risk (unit-test line coverage of the classes the refactoring changes) and technical impact (how often the team touches that code). **Judged** against the written rules: cost and business impact (how much the code slows down feature delivery).

<p class="table-caption" id="tab-13" data-title="Scoring rules"><strong>Table 13.</strong> Rules for scoring cost, risk and impact.</p>

| Score | 1 | 2 | 3 |
| :--- | :--- | :--- | :--- |
| **Cost** | S: ≤ 5 production files, one pull request | M: 6–30 files, an API change between modules, or a new test suite for ~10 classes | L: > 30 files or many pull requests |
| **Risk** (measured) | low: process or test-only change, or ≥ 60% coverage | medium: 30–60%, or a user-visible behaviour must be decided | high: < 30% |
| **Technical impact**: how often the team touches the code (measured) | less than monthly: < 24 commits in 24 months to the code the item changes or protects | monthly to weekly: 24–103 commits | weekly or more: ≥ 104 commits |
| **Business impact**: how much it slows feature delivery | does not slow feature work | some feature changes need extra work: the same change in two places or modules, no knowledgeable reviewer, or behaviour to be worked out first | most feature work in the area has to edit this code (≥ 50% of its commits are other features' work) |

**Value** = technical + business impact (2–6). **Quick win** = cost S, risk low and value ≥ 3 (low risk, immediate value); **Strategic** = value ≥ 4 otherwise; **Fill-in** = cost S, value 3 or not low-risk (done in the pull request that touches the same code); **Later** = cost M/L and value ≤ 3.

### <span class="num">5.2</span> Issues ranked

<p class="table-caption" id="tab-14" data-title="Issues ranked"><strong>Table 14.</strong> The three issues ranked by the value of their best refactoring, then by how often the team touches the area (commits in 24 months). Coverage: where the change happens; fix cost: of the strategic refactoring.</p>

| Priority | Issue | Commits 24m | Slows delivery because | Coverage | Fix cost | Value |
| :---: | :--- | ---: | :--- | :---: | :---: | :---: |
| 1 | [#1 Preferences subsystem](#41-issue-1-preferences-subsystem) | 258 | 91% of hub commits are other features' work: a new setting means editing the hub, in two modules | 19% | L | 6 |
| 2 | [#3 Orphaned features](#43-issue-3-main-window) | 97 | changes have no knowledgeable reviewer; changes by others stay small | 14% | M | 4 |
| 3 | [#2 Git integration](#42-issue-2-openoffice-integration) | 50 | a pull-protocol change is made in 3 UI flows and across the module boundary | 26% | M | 4 |

Issue #1 comes first on both criteria: its code is touched weekly and most of that work belongs to other features. Issues #3 and #2 tie on value; #3 ranks higher because the team touches it twice as often and its first steps are cheap and safe. Issue #2 carries the only user-visible defect (a cancelled manual pull leaves changes in the library); a team that weighs this higher can swap ranks 2 and 3 without changing the waves.

### <span class="num">5.3</span> Refactorings ranked

<figure id="fig-9" data-title="Prioritisation matrix: cost, value and risk">

![Prioritisation matrix](./charts/report/14_prioritization_matrix.png)

<figcaption><strong>Figure 9.</strong> The 11 refactorings by cost and value; the colour gives the risk from the coverage of the changed code, stars mark the quick wins.</figcaption>
</figure>

<p class="table-caption" id="tab-15" data-title="Prioritised refactorings"><strong>Table 15.</strong> The 11 refactorings ranked by value, then cost, then risk. T / B = technical / business impact.</p>

| Rank | ID | Refactoring | Cost | Risk (coverage) | Commits 24m | T / B | Value | Quadrant | Wave |
| ---: | :--- | :--- | :---: | :--- | ---: | :---: | :---: | :--- | :---: |
| 1 | [R1.1](#r1-1) | Preference groups move to their features | <span class="size">L</span> | <span class="risk risk-high">high</span> (19%) | 161 | 3 / 3 | **6** | <span class="pill pill-strat">Strategic</span> | <span class="wave">3</span> |
| 2 | [R3.1](#r3-1) | Named owners + `CODEOWNERS` | <span class="size">S</span> | <span class="risk risk-low">low</span> (process) | 97 | 2 / 2 | **4** | <span class="pill pill-qw">Quick win</span> | <span class="wave">1</span> |
| 3 | R3.4 | PR checklist + coverage in CI | <span class="size">S</span> | <span class="risk risk-low">low</span> (process) | 97 | 2 / 2 | **4** | <span class="pill pill-qw">Quick win</span> | <span class="wave">1</span> |
| 4 | [R3.2](#r3-2) | Characterisation tests + how-to | <span class="size">M</span> | <span class="risk risk-low">low</span> (adds tests) | 57 | 2 / 2 | **4** | <span class="pill pill-strat">Strategic</span> | <span class="wave">2</span> |
| 5 | [R2.1](#r2-1) | Pull use case in the logic layer | <span class="size">M</span> | <span class="risk risk-high">high</span> (24%) | 24 | 2 / 2 | **4** | <span class="pill pill-strat">Strategic</span> | <span class="wave">3</span> |
| 6 | [R2.4](#r2-4) | ArchUnit rule for `gui.git` | <span class="size">S</span> | <span class="risk risk-low">low</span> (test rule) | 50 | 2 / 1 | 3 | <span class="pill pill-qw">Quick win</span> | <span class="wave">1</span> |
| 7 | [R2.3](#r2-3) | Shared action preconditions | <span class="size">S</span> | <span class="risk risk-medium">medium</span> (37%) | 20 | 1 / 2 | 3 | <span class="pill pill-fill">Fill-in</span> | <span class="wave">3</span> |
| 8 | [R2.2](#r2-2) | One Git failure mapping | <span class="size">S</span> | <span class="risk risk-high">high</span> (5%) | 11 | 1 / 2 | 3 | <span class="pill pill-fill">Fill-in</span> | <span class="wave">3</span> |
| 9 | [R3.3](#r3-3) | Remove the `PanelStep` / `TooltipStep` clone | <span class="size">S</span> | <span class="risk risk-high">high</span> (0%) | 2 | 1 / 2 | 3 | <span class="pill pill-fill">Fill-in</span> | <span class="wave">4</span> |
| 10 | [R1.3](#r1-3) | GUI preferences by delegation | <span class="size">M</span> | <span class="risk risk-high">high</span> (19%) | 27 | 2 / 1 | 3 | <span class="pill pill-later">Later</span> | <span class="wave">4</span> |
| 11 | [R1.2](#r1-2) | Inject only the needed group | <span class="size">L</span> | <span class="risk risk-medium">medium</span> (33%) | 88 | 2 / 1 | 3 | <span class="pill pill-later">Later</span> | <span class="wave">4</span> |

- **Quick wins ([R3.1](#r3-1), R3.4, [R2.4](#r2-4))** are cheap, low-risk and change no production code. [R3.1](#r3-1) leads them: every month without an owner moves the knowledge further away.
- **Strategic refactoring ([R1.1](#r1-1), [R3.2](#r3-2), [R2.1](#r2-1)).** [R1.1](#r1-1) has the highest value but also high risk, so it starts only behind round-trip tests. [R2.1](#r2-1) needs its service-level tests and a decision on the step order. [R3.2](#r3-2) is itself the safety net of issue #3.
- **Fill-ins and Later.** [R2.3](#r2-3) and [R2.2](#r2-2) go into the pull requests of [R2.1](#r2-1), [R3.3](#r3-3) follows [R3.2](#r3-2). [R1.3](#r1-3) and [R1.2](#r1-2) follow [R1.1](#r1-1); the consumers of a migrated group switch to the group in the same pull request.
- **How firm is the result?** Moving one score by one step: [R1.1](#r1-1) stays Strategic in every case; [R3.1](#r3-1) and R3.4 would become Strategic at cost M. [R2.1](#r2-1) and [R3.2](#r3-2) drop to Later if either impact drops a step; [R2.1](#r2-1) sits exactly at the monthly threshold (24 commits).

### <span class="num">5.4</span> Roadmap in waves

The rank says what is worth most; the waves say what can safely go first. Every success check is a number that can be measured again on a later version of the code, so the team can see whether the causes are going away.

<p class="table-caption" id="tab-16" data-title="Waves, entry conditions and exit criteria"><strong>Table 16.</strong> The four roadmap waves, with the condition for starting each wave and the criteria for finishing it (success checks from <a href="#4-diagnostic-cards-tasks-31-32">section 4</a>).</p>

| Wave | Items | Starts when | Done when |
| :---: | :--- | :--- | :--- |
| <span class="wave">1</span> Quick wins | [R3.1](#r3-1), R3.4, [R2.4](#r2-4) (frozen) | now | 4 of 4 orphaned features have a named maintainer; coverage reported on pull requests; new `gui.git` → `logic.git.merge` / `io` imports fail the build |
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
