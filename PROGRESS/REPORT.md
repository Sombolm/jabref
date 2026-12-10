<script>document.title = "JabRef Maintainability Audit";</script>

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
<a class="toc-1" href="#3-data-visualisations"><span class="n">3</span><span class="t">Data visualisations</span><span class="p">6</span></a>
<a class="toc-1" href="#4-diagnostic-cards-tasks-31-32"><span class="n">4</span><span class="t">Diagnostic cards (Tasks 3.1, 3.2)</span><span class="p">11</span></a>
<a class="toc-1" href="#5-prioritised-roadmap-task-33"><span class="n">5</span><span class="t">Prioritised roadmap (Task 3.3)</span><span class="p">16</span></a>
<a class="toc-1" href="#references"><span class="n"></span><span class="t">References</span><span class="p">17</span></a>
</div>
<!-- toc:end -->

## Glossary

<p class="glossary-intro">Terms this report uses in a narrower sense than usual, or coins for this audit. Standard metrics (LOC, SLOC, Cyclomatic and Cognitive Complexity, DIT, CBO, fan-in) keep their usual meaning and are not listed.</p>

<div class="glossary">

| Term | Meaning |
| :--- | :--- |
| Production code | The Java source files of the application modules, without tests and module descriptors. |
| Commit | A non-merge commit made by a person in the analysed 24-month window; bot commits are excluded and the e-mail aliases of one person count as one author. |
| Bulk commit | A commit that changes more than 30 Java files, mostly for one mechanical reason such as a formatter run or a module split. Left out of the co-change analyses and of the count of who changed a file; kept for authorship. |
| Hotspot | A file that is both complex and changed often. |
| Hidden coupling | Two files that usually change together although neither depends on the other directly. |
| Author | A developer who knows a file well by the Degree of Authorship [8]: mostly the one who created it or made many of its changes. A file with one author has a Bus Factor of 1. |
| Maintainer | A person who changed a file in the last two years, bulk commits not counted. |
| Left (the project) | No commit in the last year of the analysed history [9]. |
| Truck factor | The number of developers who would have to leave before more than half of the files lose their last author [8]. |
| Core file | A file that more than 22 other files depend on, the 80% threshold for fan-in in [2]. |
| Signal | One of five findings of Stages 1 and 2 that an area of the code can show: top hotspot, hidden coupling, design smell, knowledge loss, duplication. |
| Risk | The risk of a refactoring, measured as how little of the code it changes is covered by unit tests. |
| Measure of success | A number that can be measured again on a later version of the code to show that a refactoring has removed its cause. |
| Quick win | A roadmap step that is cheap, carries a low risk and pays off at once. |
| Strategic refactoring | A larger change to the structure of the code whose benefit lasts; it starts once the tests it needs exist. |

</div>

## <span class="num">1</span> Executive summary

<p class="table-caption" id="tab-1" data-title="Maintainability scores by area"><strong>Table 1.</strong> Maintainability of JabRef by area, from 1 (poor) to 5 (very good), with the measurements of sections <a href="#2-methodology-and-setup">2</a>–<a href="#4-diagnostic-cards-tasks-31-32">4</a> behind each score. The scores are a judgement of these measurements, not the result of a formula.</p>

| Area | Score | Main reason |
| :--- | :---: | :--- |
| Size and modularity | 4 | Two modules hold 96% of the production code, logic and user interface; 17 architecture rules, among them the layer rules, run as tests |
| Complexity | 4 | Methods are simpler than in a benchmark of 100 systems [2]: 4.8% of the code lies in methods above complexity 14, against 10% there |
| Code smells and duplication | 3 | Duplication 7.3%, the middle band (5–10%) of [1]; 108 God Classes hold 24% of the code |
| Coupling and architecture | 2 | One preferences object reaches 304 files and `LibraryTab` 59; new features have to edit central classes; hidden coupling is rare (10 pairs) |
| Change and knowledge | 3 | Truck factor 9 and no complex core file in the hands of one person; the only author of 24% of the code has left, and other people now change much of it |
| Tests | 3 | Logic 64.5% covered, user interface 41.0%, the main classes of the three issues 0–34%; coverage is not tracked in the build |

We rate the maintainability of JabRef **3 out of 5 (adequate)**, from the area scores of [Table 1](#tab-1). Most of the code is simple: its methods are less complex than those of the benchmark systems, and the logic layer is 64.5% covered by unit tests. The debt is concentrated in a few central places. The same four files lead all 18 hotspot rankings, and each issue of [section 4](#4-diagnostic-cards-tasks-31-32) is a set of classes that new features have to edit. A 4 would require changes that stay local, which these issues prevent; a 2 would mean debt spread across the code base. The fixes can build on what is there: the logic layer already passes single groups of settings (215 of 224 files), the application has a mechanism for injecting services, and the citation engines share an interface that can be extended. Knowledge is spread over many people: of the 360 people who committed in the two analysed years, 237 also committed in the last of them.

## <span class="num">2</span> Methodology and setup

Sections 3–5 follow the Stage and Task numbering of the assignment (Tasks 1.1–3.3). Thresholds and selection rules come from published studies; they are cited by number in square brackets and listed under [References](#references).

### <span class="num">2.1</span> Scope

The audit covers the public JabRef repository (`github.com/JabRef/jabref`) as it stood on **18 November 2026**, at commit `454ee66`. Every static measurement in this report describes this version of the code, and every root cause is checked against it. 

The repository holds 4,073 files with 446,248 lines of source code (SLOC, counted by `scc`), 72% of these lines in Java. The analysis concentrates on the **production code: 2,291 Java files with 208,262 SLOC**. Two Gradle modules hold 96% of it: `jablib`, the logic and data model, and `jabgui`, the user interface. JabRef checks the boundaries between its layers with 17 architecture rules that run as unit tests (ArchUnit); one of them forbids the logic layer to use the user interface. The tests add 966 files and 112,603 SLOC, about half a line of test code for every line of production code.

The analysis of change frequency and coupling covers the **two years before that version, from 18 November 2024 to 18 November 2026**. In that period 4,330 commits were made, merges not counted. Bots wrote 1,352 of them and are excluded, which leaves **2,978 commits by 360 people**.

Authorship is the exception. Who knows a file depends on who created it, so it is computed from the whole history of every file.

### <span class="num">2.2</span> Toolchain and configuration

We chose one primary tool for each analysis category the assignment requires and ran all of them ourselves on the analysed version. [Table 2](#tab-2) lists what each tool measured and every setting we chose or changed. Our Python scripts then apply the rules of sections 2.4–2.8 to these outputs.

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

Commits by bots (Dependabot 1,170, Renovate 167 and other `[bot]` accounts) only change version numbers and are excluded. Authors who appear under several e-mail addresses are merged by GitHub login or full name, which affects 46 people. The co-change analyses (sections [2.5](#25-code-smells-in-the-change-history) and [2.7](#27-logical-coupling)) also ignore the 57 bulk commits that touch more than 30 Java files at once: each was made for one mechanical reason, such as a formatter run or the 2025 module split, yet together they account for 7,908 of the 14,447 Java file changes. The change counts of the hotspots and of the roadmap include them; where a count leaves them out, the text says so.

### <span class="num">2.4</span> Thresholds and their sources

Most results in this report are produced in two steps. First a tool measures something for every method, file or commit. Then a rule decides which of the measured values count as a problem.

Cyclomatic complexity shows how this works. It counts the independent paths through a method: a method without branches has 1, and each `if`, loop or `case` adds one. The number alone does not say whether a method is too complex. For that we need a **threshold**, a value above which the method is reported.

The threshold decides the result as much as the measurement does. A threshold of 10 reports many more methods than a threshold of 50. So every threshold that decides a finding is taken from a published study. Our own cut-offs are only practical ones: the size of a bulk commit ([section 2.3](#23-data-rules)) and the cost classes of the roadmap ([section 5](#5-prioritised-roadmap-task-33)).

Most thresholds come from Alves et al. [2]. They measured 100 Java and C# systems and, for each metric, set three thresholds: the values below which 70%, 80% and 90% of the code of those systems lies. For cyclomatic complexity these are 6, 8 and 14. A method above 14 is therefore more complex than the methods that make up 90% of the code in comparable software.

Two more rules come from the maintainability model of the Software Improvement Group [1]. Duplicated code is counted as in that model: identical blocks of at least 6 lines, compared without leading spaces. The model sorts systems into five bands of duplication, from below 3% to above 20%; 5–10% is the middle band. The same model grades unit-test coverage, and we use its bands for the risk of a refactoring in Task 3.3: below 60% coverage the risk is high, from 60% to 80% medium, and from 80% low.

Some results need more than one threshold, and for those the studies describe a whole procedure. Sections 2.5–2.8 explain these procedures in the order of the tasks. [Table 3](#tab-3) lists every rule used in the report, with its source and the section that explains it.

<p class="table-caption" id="tab-3" data-title="Rules and their sources"><strong>Table 3.</strong> The rule behind each result of the report and its source; the last column points to the explanation.</p>

| Result | Rule | Source | Explained in |
| :--- | :--- | :---: | :---: |
| Complex method (Task 1.1) | Cyclomatic complexity above 6, 8 or 14 (three risk levels) | [2] | [2.4](#24-thresholds-and-their-sources) |
| Long Method (Task 1.2) | More than 74 lines | [2] | [2.4](#24-thresholds-and-their-sources) |
| Duplicated code (Task 1.2) | Identical blocks of at least 6 lines | [1] | [2.4](#24-thresholds-and-their-sources) |
| Shotgun Surgery, Feature Envy (Task 1.2) | Methods that keep changing together across classes | [3] | [2.5](#25-code-smells-in-the-change-history) |
| Hotspot (Task 2.1) | The most changed of the complex files | [4–6] | [2.6](#26-hotspots) |
| Hidden coupling (Task 2.2) | Files that keep changing together without using each other | [7] | [2.7](#27-logical-coupling) |
| Knowledge at risk (Task 2.3) | Complex core files with one author or one maintainer; those whose person has left come first | [2, 8, 9] | [2.8](#28-knowledge-loss) |
| Risk of a refactoring (Task 3.3) | Unit-test coverage below 60% high, 60–80% medium, 80% and above low | [1] | [2.4](#24-thresholds-and-their-sources) |

### <span class="num">2.5</span> Code smells in the change history

Most code smells can be seen in a single version of the code, and PMD finds them with its rules ([Table 2](#tab-2)). Some smells only show in how the code changes over time. Shotgun Surgery means that one change forces small changes in many classes. Feature Envy means that a method changes together with another class more than with its own. To look for such smells we use HIST [3], which reads them from the commit history.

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

A file's place in the final ranking is its median rank over the 18 rankings: the mean of the 9th and 10th of its ranks, which gives values such as 3.5. Each file is shown with the best and the worst rank it took.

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

The task speaks of who *maintains* a file, which authorship over the whole history does not capture. We therefore also count the **maintainers** of each file: the people who changed it in the last two years, bulk commits not counted ([section 3.4](#34-knowledge-loss-task-23)).

### <span class="num">2.9</span> Limitations

- The root causes are probable rather than proven. The process causes rest on commit data alone.
- PMD could not parse 2 of the 2,291 production files (`NetworkTab`, `BindingsHelper`, 547 lines). Their methods are missing from the method-level measurements.
- HIST judges each pair of methods on its own. A method that changes with many classes, but with each of them only a few times, forms no pair that reaches the thresholds, so HIST misses this form of Shotgun Surgery. JabRef has such a case: the constructor of `JabRefCliPreferences` changed in 51 commits together with 202 other classes, but with none of them more than 9 times.
- HIST identifies a method by its signature, so a renamed method starts a new history.
- The thresholds of HIST were tuned on a single system, Xerces [3]. They may suit a history of JabRef's size less well.
- Authorship leaves out only bot commits and keeps bulk commits. JabRef merges every pull request as one commit, so a large commit is often a whole feature, and leaving it out would erase its authors. In return, whoever made a mechanical bulk commit, such as a formatter run, gains some authorship of every file it touched.
- DOA favours the developer who created a file. In files that have existed for many years, an early author who made many of the first changes can stay the only author after others have done most of the recent work. `LibraryTab` is such a file.
- A developer who stopped committing but still reviews pull requests or answers issues counts as having left.
- Fan-in counts the files that name a class in their source code. A class used only through its interface, such as `JabRefCliPreferences` through `CliPreferences`, therefore has a low fan-in.
- Coverage counts unit tests of `jablib`, `jabgui` and `jabls` only. Suites that need a network or a database were not run, and `LocalizationConsistencyTest` was excluded after it deadlocked on the audit machine.
- The hotspot rankings count bulk commits. Without them the same six files lead, in a slightly different order ([section 3.2](#32-complexity-and-change-frequency-tasks-13-21)).
- The cost of a refactoring is estimated from the number of files it changes, and the order of the strategic steps is our judgement ([section 5](#5-prioritised-roadmap-task-33)).

## <span class="num">3</span> Data visualisations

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

HIST found no Shotgun Surgery and no Feature Envy. It found 9 pairs of methods that change together often enough, but each pair lies within one class, and both smells need pairs across classes. This means that no pair reaches the thresholds of [3], not that the smells are absent ([section 2.9](#29-limitations)).

The smells concentrate in importers and in the OpenOffice integration ([Figure 1](#fig-1) B). `MedlineImporter` alone has 39 instances, most of them duplicated blocks, followed by `CitaviXmlImporter` and `SearchToSqlVisitor`. None of the hotspots of [section 3.2](#32-complexity-and-change-frequency-tasks-13-21) is among these 12 files.

### <span class="num">3.2</span> Complexity and change frequency (Tasks 1.3, 2.1)

In the analysed two years 2,978 commits were made by 360 people. Half of the production files changed at most 3 times, 90% at most 9 times. The most changed file, `JabRefCliPreferences`, changed 119 times. A file was changed by a median of 2 people in that period, and the most active of them made a median of 60% of its commits. How files change together is shown in [section 3.3](#33-logical-coupling-task-22).

<figure id="fig-2" data-title="Complexity against change frequency">

![Complexity against change frequency](./charts/report/01_complexity_vs_change.png)

<figcaption><strong>Figure 2.</strong> Complexity against change frequency of the 2,291 production files (log scales). Each point is a file. The dashed line marks the 80% complexity threshold, the dotted lines the 70% and 90% thresholds; numbers mark the top hotspots of Table 4.</figcaption>
</figure>

Complexity and change frequency are strongly related ([Figure 2](#fig-2)): the rank correlation (Spearman) between them is 0.54, and Cohen [10] counts a correlation of 0.50 or more as large. More complex files thus tend to change more often. Many files depart from this trend, however: of the 438 files above the 80% complexity threshold, 139 changed at most 5 times. The file with the highest total complexity, `MedlineImporter` (cyclomatic sum 339), changed 13 times. Complex code of this kind costs little while nobody has to change it.

The hotspots are the complex files that change most often, at the right of the chart. [Figure 3](#fig-3) shows how stable their order is when the open choices of [section 2.6](#26-hotspots) change.

<figure id="fig-3" data-title="Hotspot matrix">

![Hotspot matrix](./charts/report/05_hotspot_matrix.png)

<figcaption><strong>Figure 3.</strong> Hotspot matrix: rank of the 15 leading files in each of the 18 rankings. A column combines a complexity measure, a commit window and a complexity threshold; "–" means the file is below that threshold.</figcaption>
</figure>

The same four files take the first four places in all 18 rankings; only `JabRefGUI` and `LibraryTab` swap places 3 and 4 between the two commit windows. `JabRefFrame` and `CitationRelationsTab` share fifth place: `JabRefFrame` is fifth when commits of 24 months are counted, `CitationRelationsTab` when those of 12 months are counted. Both are therefore reported ([Table 4](#tab-4)). The next files, `MainTable`, `ImportHandler` and `GroupTreeViewModel`, never reach the top 5.

The rankings count all commits, bulk commits included. `JabRefGUI` has the largest share of them among the top files: 23 of its 68 commits. Without bulk commits the same six files lead and the ties disappear: `JabRefCliPreferences`, `JabRefGuiPreferences`, `LibraryTab`, `JabRefGUI`, `JabRefFrame`, `CitationRelationsTab`, with `JabRefGUI` between 4th and 6th place.

<p class="table-caption" id="tab-4" data-title="Top hotspots"><strong>Table 4.</strong> The top hotspots by median rank over the 18 rankings; the files at positions 3 and 5 are tied in pairs.</p>

| Position | File | Module | Commits 24 / 12 months | Cyclomatic sum | LOC | Median rank | Best–worst |
| :---: | :--- | :---: | :---: | ---: | ---: | :---: | :---: |
| 1 | `JabRefCliPreferences` | `jablib` | 119 / 79 | 287 | 2,246 | 1 | 1–1 |
| 2 | `JabRefGuiPreferences` | `jabgui` | 69 / 52 | 133 | 1,130 | 2 | 2–2 |
| 3 | `JabRefGUI` | `jabgui` | 68 / 41 | 44 | 530 | 3.5 | 3–4 |
| 3 | `LibraryTab` | `jabgui` | 65 / 47 | 192 | 1,217 | 3.5 | 3–4 |
| 5 | `JabRefFrame` | `jabgui` | 63 / 35 | 92 | 833 | 5.5 | 5–6 |
| 5 | `CitationRelationsTab` | `jabgui` | 53 / 38 | 74 | 911 | 5.5 | 5–7 |

Two of the six files hold the preferences of the whole application. The other four belong to the user interface: its entry point (`JabRefGUI`), the main window (`JabRefFrame`), the tab of an open library (`LibraryTab`) and the citation relations tab. `JabRefGUI` is the least complex of them (cyclomatic sum 44) and enters because it changes so often, partly through bulk commits.

### <span class="num">3.3</span> Logical coupling (Task 2.2)

<figure id="fig-4" data-title="Hidden-coupling pairs">

![Coupling pairs](./charts/report/08_coupling_pairs.png)

<figcaption><strong>Figure 4.</strong> The 10 production pairs with more than 70% co-change (≥ 5 shared commits) and no direct static dependency, with the confidence in both directions. Another 11 pairs above the threshold are explained by a direct dependency.</figcaption>
</figure>

Of 24,979 co-changed file pairs, 303 share at least 5 commits, and 50 of those change together in more than 70% of the commits of one file ([Figure 4](#fig-4)). Of these, 26 pair two Java files outside the tests, 21 remain once module descriptors (`module-info.java`) are removed, and **10 have no direct dependency**. The result is stable: a threshold of 80% leaves 1 pair, one of 60% adds 9 weaker ones.

**Six of the 10 pairs belong to the Git integration** (`GitPullAction`, `GitPushAction`, `GitHandler`, `GitStatusChecker`, `GitRevisionLocator`), 4 of them across the `jabgui` ↔ `jablib` boundary. In 7 pairs one file reaches the other through a third class: `GitPullAction`, for example, reaches `GitHandler` through `GitSyncService`. In the other 3 the two files share classes that use them or that they use. These classes carry the contract that makes the pair change together.

### <span class="num">3.4</span> Knowledge loss (Task 2.3)

<figure id="fig-5" data-title="Knowledge loss: authors and maintainers">

![Knowledge loss](./charts/report/09_knowledge_loss.png)

<figcaption><strong>Figure 5.</strong> A: the files that answer Task 2.3, read once by authorship over the whole history and once by the changes of the last two years. B: code whose only author has left, by that author, with the number of people who changed it in the last two years.</figcaption>
</figure>

Task 2.3 asks for complex core components that are maintained almost exclusively by one developer, especially if that developer is no longer active. "Maintained by one developer" can be read in two ways, and we check both:
- **author:** who knows the file, by the Degree of Authorship over its whole history ([section 2.8](#28-knowledge-loss));
- **maintainer:** who changed the file in the last two years.

"Especially if no longer active" decides which cases come first. It does not exclude the others.

Of the 2,291 production files, 114 contain a method with a cyclomatic complexity above 14, and 10 of them are core: more than 22 other files depend on each. [Table 5](#tab-5) shows these ten files under both readings.

<p class="table-caption" id="tab-5" data-title="Complex core files: authors and maintainers"><strong>Table 5.</strong> The 10 complex core files: their authors over the whole history and the people who changed them in the last two years, sorted by the number of authors and then by the files depending on them.</p>

| File | Most complex method (cyclomatic) | Files depending on it | Authors (whole history) | People who changed it in 2 years | Most active of them |
| :--- | :---: | ---: | :--- | :---: | :--- |
| `LibraryTab` | 15 | 58 | mortenalver (left) | 16 | Oliver Kopp, 33% |
| `NativeDesktop` | 22 | 56 | Oliver Kopp | 3 | Oliver Kopp, 50% |
| `Date` | 18 | 25 | Tobias Diez (left) | 4 | jadegold55, 25% |
| `BibEntry` | 80 | 634 | Oliver Kopp, Tobias Diez (left) | 13 | Oliver Kopp, 38% |
| `StringUtil` | 16 | 232 | Oliver Kopp, Oscar Gustafsson (left) | 9 | Oliver Kopp, 39% |
| `ViewModelListCellFactory` | 15 | 39 | Tobias Boceck (left), Tobias Diez (left) | 4 | Skyhawkcoder30, 25% |
| `Author` | 24 | 33 | Oliver Kopp, Tobias Diez (left) | 1 | Oliver Kopp, 100% |
| `Month` | 26 | 23 | Oliver Kopp, Tobias Diez (left) | 3 | Prasanth, 33% |
| `URLDownload` | 18 | 45 | Oliver Kopp, Simon Harrer (left), Stefan Kolb (left) | 7 | Oliver Kopp, 33% |
| `BibtexParser` | 21 | 29 | Oliver Kopp, Joerg Lenhard (left), mortenalver (left), Oscar Gustafsson (left) | 9 | Oliver Kopp, 35% |

By authorship, three of the ten files have a single author, and two of these authors have left: `LibraryTab` (mortenalver, last commit in 2011) and `Date` (Tobias Diez, last commit in 2023).

By maintenance the picture reverses. In the last two years 16 people changed `LibraryTab` and 4 changed `Date`. Their only author created the file long ago, and the Degree of Authorship weighs creating a file heavily ([section 2.9](#29-limitations)); other people maintain these files today.

**Apart from `Author`, which one active developer, Oliver Kopp, changed once in two years, no complex core file of JabRef is maintained by a single developer today.** Single authorship is common, but not in the complex core: 1,560 files have one author, and 694 of the 1,436 files changed in the last two years were changed by one person only. Almost all of them are simple or used by few other files.

The knowledge that has left the project lies elsewhere ([Figure 5](#fig-5) B). In 659 files, holding 23.6% of the code, the only author has left. These files fall into two groups:
- **Code that others have taken over.** The 145 files of Tobias Diez were changed by 98 people in the last two years, the 46 files of mortenalver by 81. Their knowledge has passed to new people through this work.
- **Code that few people touch.** The 63 files of Yubo Cao, the guided walkthrough and the welcome tab (5,828 lines), were changed by 13 people; the 51 files of antalk2 in the OpenOffice integration, most of them its layered core of 2021–2022, by 6. Little other code uses them: no file of Yubo Cao has more than 15 dependants. A fault stays inside the feature, but the feature has no one who knows it well.

For the whole system the truck factor is 9 ([section 2.8](#28-knowledge-loss)): knowledge is spread over many people.

### <span class="num">3.5</span> Test coverage (input to Task 3.3)

Line coverage by unit tests is 64.5% in `jablib` (12,486 tests), 41.0% in `jabgui` (2,116 tests) and 5.8% in `jabls` (3 tests). The three issues of [section 4](#4-diagnostic-cards-tasks-31-32) lie where coverage is low: the central preferences classes are 19% covered, the OpenOffice integration 25% (8.7% in the code that calls LibreOffice), and the main-window classes 0% (`JabRefGUI`), 6.5% (`JabRefFrame`) and 34% (`LibraryTab`). The coverage of the code each refactoring changes sets its risk ([section 4](#4-diagnostic-cards-tasks-31-32)).

### <span class="num">3.6</span> From signals to issues

<figure id="fig-6" data-title="Evidence matrix: candidate areas and signals">

![Evidence matrix](./charts/report/10_stage3_evidence_matrix.png)

<figcaption><strong>Figure 6.</strong> Thirteen candidate areas against the signals of Stages 1 and 2: hotspot (top 5), change coupling (hidden pair), design smell (God Class or Long Method), knowledge loss (a package with truck factor 1 whose developer has left; section 3.4 counts files instead) and duplication.</figcaption>
</figure>

[Figure 6](#fig-6) collects, for every area that a result above points to, how many signals it shows. The preferences subsystem is the only area with all five. The OpenOffice integration follows with four: it holds 13 God Classes, 770 duplicated lines and 58 files whose only author has left, but none of its files is a top hotspot.

Two of the five signals of the preferences subsystem are weak. Its hidden-coupling pair links two OCR classes (`OcrTabViewModel`, `OcrMyPdfEngine`), not the central classes, and its knowledge loss rests on a single package. Without them it would show three signals and rank behind the OpenOffice integration, but it would still be among the three issues of [section 4](#4-diagnostic-cards-tasks-31-32): it holds the two leading hotspots.

Five areas show three signals: `LibraryTab`, `JabRefFrame`, the citation relations tab, the Git integration and the guided walkthrough. Duplication occurs in 12 of the 13 areas and therefore separates them least. The issues of [section 4](#4-diagnostic-cards-tasks-31-32) are chosen from this matrix.

## <span class="num">4</span> Diagnostic cards (Tasks 3.1, 3.2)

The three issues of [Table 6](#tab-6) come from the evidence matrix of [section 3.6](#36-from-signals-to-issues): the areas with the most signals, and among equals the one changed most often.

<p class="table-caption" id="tab-6" data-title="The three most critical issues"><strong>Table 6.</strong> The three most critical issues: signals of the evidence matrix (of 5), all commits of the last 24 months and the main finding.</p>

| # | Issue | Signals | Commits, 24 months | Main finding |
| :---: | :--- | :---: | ---: | :--- |
| 1 | [Preferences subsystem](#41-issue-1-preferences-subsystem) | 5 | 253 | Hotspots #1 and #2; every feature that needs a setting has to edit them |
| 2 | [OpenOffice integration](#42-issue-2-openoffice-integration) | 4 | 108 | Three citation engines built side by side; 13 God Classes; 25% covered; the only author of 58 of its 140 files has left |
| 3 | [Main window](#43-issue-3-main-window) | 3 | 149 | Three of the six top hotspots (`JabRefGUI`, `LibraryTab`, `JabRefFrame`); new features are wired in by hand |

A few remarks on the selection:
- Issues #1 and #3 have the same mechanism: central classes that every new feature must edit. The cards treat them apart because the code and the fixes differ.
- Five areas show three signals. Two of them, `LibraryTab` and `JabRefFrame`, form issue #3 together with `JabRefGUI`, because they share one cause. The other three change less often: the citation relations tab (57 commits), whose growth comes from redesigns of a young feature; the Git integration (51 commits), which holds 6 of the 10 hidden-coupling pairs of [section 3.3](#33-logical-coupling-task-22); and the guided walkthrough (33 commits), whose only author has left.
- Task 2.3 found no complex core file maintained by one person ([section 3.4](#34-knowledge-loss-task-23)). Knowledge loss therefore appears inside issue #2, where antalk2, the only author of 49 files of the layered core, left in 2022, and not as an issue of its own.

Each card gives the measured symptoms (Tables [7](#tab-7), [9](#tab-9) and [11](#tab-11)), the root causes, the refactoring proposals (Tables [8](#tab-8), [10](#tab-10) and [12](#tab-12)) and the risk of carrying them out. A root cause is a property of the code or of the way it is developed that produces the symptoms through a mechanism we can show in the data. Only causes still at work in the analysed version are reported, and each one states the evidence it rests on. The risk of a refactoring follows from the unit-test coverage of the code it changes ([section 2.4](#24-thresholds-and-their-sources)); a change that touches no production code carries a low risk.

<div class="card">

### <span class="num">4.1</span> Issue #1: Preferences subsystem

<div class="kpis">
<div class="kpi"><span class="kv">#1, #2</span><span class="kl">hotspot ranks of the two central classes</span></div>
<div class="kpi"><span class="kv">91%</span><span class="kl">of 76 commits to the CLI class are other features' work</span></div>
<div class="kpi"><span class="kv">304</span><span class="kl">files receive the whole preferences object</span></div>
</div>

`JabRefCliPreferences` (`jablib`) and `JabRefGuiPreferences` (`jabgui`) store the settings of the whole application; the interfaces `CliPreferences` and `GuiPreferences` give access to them. Hereafter they are called the central classes.

#### Symptoms

<p class="table-caption" id="tab-7" data-title="Symptoms of issue #1"><strong>Table 7.</strong> Measured symptoms of issue #1 and the root causes they point to.</p>

| Symptom | Evidence | Cause |
| :--- | :--- | :---: |
| Changed very often, by many people | `JabRefCliPreferences` 119 commits by 45 people, `JabRefGuiPreferences` 69 by 33: hotspots #1 and #2 | 1, 3 |
| Large and loosely cohesive | 2,246 + 1,130 lines of code (2,943 + 1,465 lines in total); coupling (CBO) 104 + 46; cohesion (LCOM*) 0.99 and 0.98, where 1 means no cohesion; God Class in both | 1, 2 |
| Wide, not deep | 182 methods and constructors, none with a complexity above 14 (the highest is 13): the classes are hard to change because of how much they hold, not because of difficult logic | 1 |
| Every change spreads | Median 10 files per commit; 427 other production files changed together with them, in 163 packages; 92% of the commits also change another package | 1 |
| Keeps growing | 3,459 → 4,408 lines in total in the 24 months (CLI class +31%, GUI class +20%) | 1, 3 |
| Broad dependency | 304 production files receive the whole preferences object | 2 |

The detector for scattered changes (HIST, [section 2.5](#25-code-smells-in-the-change-history)) finds no Shotgun Surgery here, because each of the 427 partner files changes with the central classes only a few times ([section 2.9](#29-limitations)). The spread is visible in the commit counts above.

#### Root causes

1. **One central place for every feature's settings.** The keys, default values and bindings of all settings live in the central classes (118 public keys; 29 groups of settings are built there), so no feature can add a setting without editing them. Of the 76 commits to `JabRefCliPreferences` (bulk commits and a finished clean-up series left out), 69 (91%) are other features' work by 34 people: OCR, AI, OpenOffice, fetchers and others. They also change the feature's own code (80%), its settings model (72%) and a preferences tab (46%). This breaks the Open/Closed principle (every new setting modifies the class) and the Single Responsibility principle (each feature is a reason to change it).
2. **Split by layer through inheritance, not by feature.** `JabRefGuiPreferences` extends `JabRefCliPreferences`. This cut the central place in two without removing it: 9 of the 76 commits to the CLI class (12%) also change the GUI class. One object gives access to 56 groups of settings (34 through `CliPreferences`, 22 more through `GuiPreferences`) and is passed to 304 production files. The median consumer reads 1 group; 229 files read at most 2, and 87 read none and only pass the object on. This breaks the Interface Segregation principle.
3. **No place for a feature to keep its own settings.** The code offers no way for a feature to register settings itself, so the convention is to add them to the central classes. Clean-up work by the maintainers made the classes consistent (28 of the 29 groups follow one pattern), while the CLI class grew by 704 lines.

<figure id="fig-7" data-title="Preferences: today and proposed">

![Preferences today and proposed](./report/diagrams/preferences_today_vs_proposed.svg)

<figcaption><strong>Figure 7.</strong> Preferences today (one central place that every consumer reaches through one object) and proposed (each feature owns and registers its group of settings; consumers receive only the group they read).</figcaption>
</figure>

#### Refactoring proposals

<p class="table-caption" id="tab-8" data-title="Refactoring proposals for issue #1"><strong>Table 8.</strong> Refactoring proposals for issue #1: the root cause each one removes, how its success is measured, and its risk from the unit-test coverage of the code it changes.</p>

| Refactoring | Cause | Measure of success | Today → goal | Coverage of the changed code | Risk |
| :--- | :---: | :--- | :---: | :---: | :---: |
| <a id="r1-1"></a>**R1.1 Move each group of settings into its feature.** Extract Class per group plus a registry, one group at a time ([Figure 7](#fig-7)). Each group becomes a small class next to the feature's settings model, with its keys, defaults and bindings; stored key names stay unchanged. 1,825 of the 2,943 lines of `JabRefCliPreferences` and 1,146 of the 1,465 lines of `JabRefGuiPreferences` belong to single features. | 1, 3 | Commits to `JabRefCliPreferences` that are other features' work | 91% → about 0 for moved groups  | 19% | high |
| <a id="r1-2"></a>**R1.2 Pass a class only the group it reads** (Interface Segregation). The logic layer already works this way (215 of 224 files take only a group). First the 87 classes that only pass the object on, then the 142 that read one or two groups. | 2 | Files that receive the whole object but read at most 2 groups | 229 → 0  | 33% (229 files) | high |
| <a id="r1-3"></a>**R1.3 Combine the GUI and CLI settings by delegation instead of inheritance**, after [R1.1](#r1-1). | 2 | Commits to `JabRefCliPreferences` that also change `JabRefGuiPreferences` | 12% → shared storage code only  | 19% | high |

#### Risk assessment

High for all three refactorings ([Table 8](#tab-8)). Before [R1.1](#r1-1) moves a group of settings, a test that saves and reloads that group is needed; the stored key names stay unchanged, so the users' settings survive. Of the files [R1.2](#r1-2) changes, 40 receive the preferences by injection. For these a group that was not registered shows up only when the application runs, not when it is compiled.

</div>

<div class="card">

### <span class="num">4.2</span> Issue #2: OpenOffice integration

<div class="kpis">
<div class="kpi"><span class="kv">40</span><span class="kl">checks of the citation-style type, in 9 files</span></div>
<div class="kpi"><span class="kv">8.7%</span><span class="kl">test coverage of the code that calls LibreOffice</span></div>
<div class="kpi"><span class="kv">49 of 92</span><span class="kl">files of the core whose only author, antalk2, has left</span></div>
</div>

The integration inserts citations and bibliographies into LibreOffice documents: 140 files and 15,008 lines (7% of the production code) in `gui/openoffice`, `logic/openoffice` and `model/openoffice`. It formats citations with three engines: JStyle (since 2011, rebuilt in a layered design by antalk2 in 2021), CSL (2024) and BST (July 2026).

#### Symptoms

<p class="table-caption" id="tab-9" data-title="Symptoms of issue #2"><strong>Table 9.</strong> Measured symptoms of issue #2 and the root causes they point to.</p>

| Symptom | Evidence | Cause |
| :--- | :--- | :---: |
| Many large classes | 13 God Classes, more than any other area of the evidence matrix; the largest are `OOBibBase` (958 lines), `JStyle`, `CSLReferenceMarkManager` | 1, 2 |
| Changed often | 108 commits in 24 months; `OOBibBase` and `OpenOfficePanel` rank 14th among all files | 1 |
| Duplicated code | 770 duplicated lines; `BSTReferenceMarkManager` shares 51 blocks with `CSLReferenceMarkManager` | 2 |
| Hidden coupling | `OOBibBase` and `BSTReferenceMarkManager` change together (5 shared commits) without a direct dependency | 1, 2 |
| Poorly tested | 25% line coverage; the GUI part 3.6% | 3 |
| Knowledge has left | 58 files (3,415 lines) whose only author has left; antalk2 (last commit 2022) is the only author of 51 of them, 49 in the layered core | 4 |

#### Root causes

1. **The engines share no interface for their work.** The common interface `OOStyle` has three methods: name, path and whether the style is built in. Every operation that differs between engines (insert a citation, update the bibliography, check the document, show the style dialog) therefore asks which engine is active: 40 such checks in 9 files, 11 each in `OOBibBase` and `OpenOfficePanel`. Adding the BST engine in July 2026 created 11 new files and also had to change 11 existing ones, among them `OOBibBase`, `OpenOfficePanel`, the style dialog (view and view model) and `JabRefCliPreferences`; the follow-up a month later changed `OOBibBase` and the style dialog again. This breaks the Open/Closed principle: each new engine modifies the classes that dispatch to the engines.
2. **A new engine is built by copying the previous one.** The BST classes mirror the CSL classes one to one (`BSTCitationOOAdapter`, `BSTReferenceMark`, `BSTReferenceMarkManager`, `BstUpdateBibliography`), and the two reference-mark managers share 51 duplicated blocks (131 and 123 duplicated lines). The CSL and BST engines also bypass the layered core that the JStyle engine uses: none of their files imports its `backend`, `frontend` or `action` packages. The integration thus holds two designs for the same job.
3. **No test seam for the document.** Of the 140 files, 62 call the LibreOffice API directly. These files are 8.7% covered, the other 78 files 47.1%. Without an interface that a test can replace, code that talks to the document can be tested only with LibreOffice running.
4. **The layered core lost its author.** antalk2 wrote the layered core in 2021–2022 and left in March 2022. Of the 92 files of the core, 49 have antalk2 as their only author. In the last 24 months 11 people changed the core in 23 commits, while new work went into the CSL and BST engines (37 commits; bulk commits not counted in either).

#### Refactoring proposals

<p class="table-caption" id="tab-10" data-title="Refactoring proposals for issue #2"><strong>Table 10.</strong> Refactoring proposals for issue #2 (columns as in Table 8).</p>

| Refactoring | Cause | Measure of success | Today → goal | Coverage of the changed code | Risk |
| :--- | :---: | :--- | :---: | :---: | :---: |
| <a id="r2-1"></a>**R2.1 Give the engines one interface for their work** (Replace Conditional with Polymorphism). The interface holds the operations that today check the style type; JStyle, CSL and BST each implement it, and `OOBibBase` and `OpenOfficePanel` call the active engine instead of asking which one it is. | 1 | Checks of the style type | 40 in 9 files → 1, where the engine is chosen  | 5.1% (9 files) | high |
| <a id="r2-2"></a>**R2.2 Merge the CSL and BST reference-mark managers** (Extract Superclass). The shared logic moves into one class; the engines keep only their differences. | 2 | Duplicated lines in the two managers | 254 → 0  | 4.2% | high |
| <a id="r2-3"></a>**R2.3 Put document access behind an interface**: a port with a LibreOffice adapter and an in-memory fake for tests. It starts with the operations the engines use: reference marks, text insertion, the bibliography section. | 3 | Test coverage of the code that calls LibreOffice | 8.7% → at least 60%  | 8.7% (62 files) | high |
| <a id="r2-4"></a>**R2.4 Name a maintainer for the layered core** (process). The repository has no `CODEOWNERS` file. The maintainer also decides whether the JStyle engine stays on the layered core or moves to the interface of [R2.1](#r2-1). | 4 | Active maintainer of the layered core | none → named  | none changed | low |

#### Risk assessment

High for [R2.1](#r2-1) to [R2.3](#r2-3), low for [R2.4](#r2-4) ([Table 10](#tab-10)). [R2.3](#r2-3) comes first and proceeds one operation at a time: it lets the reference-mark managers of [R2.2](#r2-2) be tested without LibreOffice. [R2.1](#r2-1) changes mainly `OOBibBase` and `OpenOfficePanel`, which [R2.3](#r2-3) does not make testable; they need tests of their own first.

</div>

<div class="card">

### <span class="num">4.3</span> Issue #3: Main window

<div class="kpis">
<div class="kpi"><span class="kv">3 of 6</span><span class="kl">top hotspots are main-window classes</span></div>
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

The three classes rarely change together (19 of 118 commits change more than one of them), so this is not hidden coupling but the same pattern in three places. `LibraryTab` and `JabRefFrame` have one author, mortenalver, who left in 2011, but 16 and 28 people changed them in the last 24 months: they are not at risk of knowledge loss.

#### Root causes

1. **Features are wired into the window by hand.** `JabRefGUI` creates the application's services itself, keeps 19 of them in static fields and registers 22 for injection. A feature that needs a service (AI, the language server, the HTTP server, OAuth, Git, the walkthrough) therefore edits `JabRefGUI`: 29 of its 44 non-bulk commits are feature work, and its commits changed 113 other packages. `JabRefFrame` and `LibraryTab` show the same share of feature work. This is the mechanism of [issue #1](#41-issue-1-preferences-subsystem) in another place: there is no way for a feature to plug itself in.
2. **`LibraryTab` is a wide central interface.** The 59 files that use it (found by a search of the source; the dependency count of [Table 5](#tab-5) finds 58) call a median of 2 of its 52 public methods, and 48 call at most 3. The most used are the library's data (`getBibDatabaseContext`, 19 files), its undo manager (19) and the selected entries (12). Every change to the tab reaches files that need only one of these. This breaks the Interface Segregation principle, as in issue #1.
3. **Feature logic inside the window classes.** `JabRefFrame` also reconnects lost shared-database sessions (41 lines mention the shared database; the retry was added in October 2026) and executes commands passed in from the command line. These are responsibilities of their features, not of the window, and they break the Single Responsibility principle.

#### Refactoring proposals

<p class="table-caption" id="tab-12" data-title="Refactoring proposals for issue #3"><strong>Table 12.</strong> Refactoring proposals for issue #3 (columns as in Table 8).</p>

| Refactoring | Cause | Measure of success | Today → goal | Coverage of the changed code | Risk |
| :--- | :---: | :--- | :---: | :---: | :---: |
| <a id="r3-1"></a>**R3.1 Let features register their own services.** One module per feature creates, registers and stops its services; `JabRefGUI` only runs the list of modules. | 1 | `JabRefGUI` commits that are feature work | 66% → about 0 for moved services  | 0% | high |
| <a id="r3-2"></a>**R3.2 Pass consumers what they use, not the tab** (Interface Segregation, as [R1.2](#r1-2)). Most consumers need only the library context, the undo manager or the selected entries; they receive those objects or a small interface. | 2 | Files that receive the whole tab but call at most 3 of its methods | 48 → 0  | 36% (48 files) | high |
| <a id="r3-3"></a>**R3.3 Move feature logic out of `JabRefFrame`** (Extract Class): shared-database reconnection and command handling into classes of their own. | 3 | Lines of `JabRefFrame` that deal with the shared database | 41 → 0  | 6.5% | high |

#### Risk assessment

High for all three refactorings ([Table 12](#tab-12)). `JabRefGUI` has no unit tests, so [R3.1](#r3-1) can today be checked only by starting the application, and moving the creation of services can change the order in which they start. [R3.3](#r3-3) needs tests of the shared-database reconnection first.

</div>

## <span class="num">5</span> Prioritised roadmap (Task 3.3)

The roadmap orders the refactorings of [section 4](#4-diagnostic-cards-tasks-31-32) by cost, risk and impact. Cost is the number of production files a step changes: S up to 5, M 6 to 30, L more than 30. Risk comes from the test coverage of that code ([section 4](#4-diagnostic-cards-tasks-31-32)). Technical impact is how often the team works in that code: its commits in the last 24 months. Business impact is how much the code slows the delivery of features or affects users; it is our judgement, not a measurement.

Both kinds of impact rank the issues the same way. The preferences subsystem comes first (253 commits): every new feature with a setting has to edit it, and a fault in it reaches the settings of every user. The main window follows (149): every new service has to be wired into it, and a fault there can stop the application from starting. The OpenOffice integration (108) matters only to users who cite from LibreOffice, but each new citation engine has to change existing classes. All three carry a high risk, because the code that has to change is poorly tested. The plan therefore starts with steps that are safe and useful at once, and then tackles the issues in the order of their impact.

### <span class="num">5.1</span> Quick wins

Low-risk steps that pay off immediately ([Table 13](#tab-13)): they change no production code, and each one protects code the team changes often.

<p class="table-caption" id="tab-13" data-title="Quick wins"><strong>Table 13.</strong> Quick wins: cost, risk, the commits of the last 24 months in the code each step protects, and why the step pays off now.</p>

| Step | Cost | Risk | Commits, 24 months | Why now |
| :--- | :---: | :---: | ---: | :--- |
| Save-and-reload test for each group of settings | S per group | low (tests only) | 161 | Protects the settings of every user; the central classes are 19% covered, and these tests make [R1.1](#r1-1) safe |
| Tests of the shared-database reconnection in `JabRefFrame` | S | low (tests only) | 63 | Protects users of shared databases; `JabRefFrame` is 6.5% covered, and the tests are needed before [R3.3](#r3-3) |
| [R2.4](#r2-4) Name a maintainer for the layered OpenOffice core and add a `CODEOWNERS` file | S | low (no code) | 36 | Gives LibreOffice users someone who answers for the core; 49 of its 92 files have antalk2, who left in 2022, as their only author |

### <span class="num">5.2</span> Strategic refactoring

Larger changes to the structure, in the order of their issue's impact ([Table 14](#tab-14)). Within an issue, a step starts once the tests it needs exist.

<p class="table-caption" id="tab-14" data-title="Strategic refactoring"><strong>Table 14.</strong> Strategic refactorings in order: cost, risk (coverage of the changed code), the commits of the last 24 months in that code and the business impact.</p>

| Order | Step | Cost | Risk | Commits, 24 months | Business impact | Starts after |
| :---: | :--- | :---: | :---: | ---: | :--- | :--- |
| 1 | [R1.1](#r1-1) Move each group of settings into its feature | L | high (19%) | 161 | high: a new setting no longer edits the central classes | its save-and-reload test |
| 2 | [R1.2](#r1-2) Pass a class only the group it reads | L | high (33%) | 423 | medium: a settings change reaches fewer files | the group has moved ([R1.1](#r1-1)) |
| 3 | [R1.3](#r1-3) Combine the GUI and CLI settings by delegation | S | high (19%) | 161 | low: fewer changes that touch both classes | [R1.1](#r1-1) |
| 4 | [R3.1](#r3-1) Let features register their own services | M | high (0%) | 68 | high: a new service no longer edits `JabRefGUI` | — |
| 5 | [R3.2](#r3-2) Pass consumers what they use, not the tab | L | high (36%) | 196 | medium: a change to the tab reaches fewer files | — |
| 6 | [R3.3](#r3-3) Move feature logic out of `JabRefFrame` | S | high (6.5%) | 63 | low: shared-database users only | the reconnection tests |
| 7 | [R2.3](#r2-3) Put document access behind an interface | L | high (8.7%) | 79 | medium: fewer faults reach users' documents | — |
| 8 | [R2.2](#r2-2) Merge the CSL and BST reference-mark managers | S | high (4.2%) | 16 | low: one copy to fix instead of two | [R2.3](#r2-3) |
| 9 | [R2.1](#r2-1) Give the engines one interface for their work | M | high (5.1%) | 77 | medium: a new citation engine changes no existing class | tests of `OOBibBase` and `OpenOfficePanel` |

[R1.2](#r1-2) and [R3.2](#r3-2) touch the code the team changes most (423 and 196 commits). Each consumer can switch on its own, so both run in small steps: a file switches when a pull request touches it anyway. Each step is finished when its measure of success in [section 4](#4-diagnostic-cards-tasks-31-32) reaches the goal; the same measures, taken again on a later version, show whether the causes are going away.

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
