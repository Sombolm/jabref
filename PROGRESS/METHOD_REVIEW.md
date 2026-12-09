# Method review: scientific basis of every formula and concept

*Status 2026-12-09: review and plan done, re-run not started. Requirement (authors): every formula, threshold and concept in the report rests on a scientific source. Where one does not, the method is replaced and the analysis re-run, even if the findings change.*

Legend:
- **Basis: sourced** means the method is taken from the cited work and only needs the citation.
- **Basis: partial** means the concept is sourced, but our operationalisation or threshold is not.
- **Basis: none** means it is our own construction and is replaced.
- `[read]` means the value was read in the full text during this review.
- `[record]` means only the bibliographic record was checked.

## 1. M1 and "robust" in scientific terms

**M1 is a composite indicator in the sense of OECD/JRC (2008), not a scientific concept of its own.** The handbook accepts weights only from a documented procedure: equal weights, statistical weights (e.g. PCA), regression on an outcome, or a structured expert procedure.
- Our weights (0.5 / 0.3 / 0.2) come from none of these.
- The choice of components is also unjustified. Size and complexity correlate strongly, and CBO is not a complexity measure.
- The scientific concept behind M1 is the **hotspot** of Tornhill (2015, 2018; Tornhill & Borg 2022 `[record]`): code that is complex and changed often.
- Tornhill ranks hotspots by change frequency, the "interest" of technical debt, and uses complexity as the second dimension. There are no weights.

**"Robust" (top 10 in at least 5 of 6 definitions) is not a scientific rule.** The scientific concept is the **uncertainty and sensitivity analysis of a composite indicator** (Saisana, Saltelli & Tarantola 2005 `[record]`; OECD/JRC 2008):
- every uncertain modelling choice is varied;
- the ranking is recomputed for each combination;
- the rank distribution of each unit is reported.

Our version used six hand-picked variants and an invented cut-off.

## 2. Inventory with decisions

### 2.1 Data preparation (no change to results)

| Concept | Basis | Source | Action |
| :--- | :--- | :--- | :--- |
| Bot commits excluded | sourced | Dey et al. 2020 `[record]` (account name is a BIMAN indicator) | cite |
| Author aliases merged by login / full name | sourced | Goeminne & Mens 2013 `[record]` | cite, name the algorithm |
| Commits touching > 30 files ignored | sourced | Zimmermann et al. 2004 `[read]`: "ignoring all changes that affect more than 30 entities"; Hindle et al. 2008 `[record]` | cite |

### 2.2 Static metrics and thresholds (Task 1.1)

| Concept | Basis | Source | Action |
| :--- | :--- | :--- | :--- |
| SLOC, Cyclomatic, Cognitive Complexity, CK metrics, LCOM*, fan-in | sourced | Park 1992; McCabe 1976; Campbell 2018 + Muñoz Barón et al. 2020 `[record]`; Chidamber & Kemerer 1994; Henderson-Sellers 1996; Henry & Kafura 1981 | cite |
| Thresholds: Cognitive 15, CBO > 20, DIT ≥ 4 | none | tool defaults or ours | **replace** with the benchmark thresholds of Alves, Ypma & Visser 2010 `[read]`, Table IV: unit complexity (McCabe) 6 / 8 / 14, unit size (LOC per method) 30 / 44 / 74, file fan-in 10 / 22 / 56, quantiles 70 / 80 / 90%. CBO and DIT are reported as distributions without a "high" cut-off. |

### 2.3 Code smells (Task 1.2)

| Concept | Basis | Source | Action |
| :--- | :--- | :--- | :--- |
| God Class (PMD) | sourced | Lanza & Marinescu 2006 detection strategy, implemented by PMD | cite |
| Long Method (PMD `NcssCount`, tool default) | partial | concept: Fowler 1999 | **replace** with unit size > 74 LOC (very-high risk, Alves et al. 2010 `[read]`) |
| Duplicated code (CPD, 100 tokens) | partial | tool default | **replace** with the SIG duplication measure: exact blocks of at least 6 lines, leading spaces ignored (Heitlager et al. 2007 `[read]`). CPD stays only to name the clone pairs. |
| Shotgun Surgery (own heuristic) | none | — | **replace** with HIST (Palomba et al. 2013 `[read]`, TSE 2015 `[record]`): association rules over commits with support ≥ 0.008·T and confidence ≥ 0.70 (Apriori); a class is flagged if one of its methods co-changes with methods in more than δ = 3 other classes |
| Feature Envy (≥ 4 foreign fields, no LAA) | partial | — | **replace** with HIST: a method is flagged if it is involved in commits with methods of another class β = 80% more often than with methods of its own class |

HIST works at method level. This requires re-mining the 24 months with PyDriller's changed methods per file; the current history is at file level.

### 2.4 Evolution, hotspots, coupling, knowledge (Tasks 1.3, 2.1–2.3)

| Concept | Basis | Source | Action |
| :--- | :--- | :--- | :--- |
| Change frequency | sourced | Graves et al. 2000; Nagappan & Ball 2005 | cite |
| Hotspot score M1 | none | — | **replace** with Tornhill's hotspot: files above the complexity threshold, ranked by change frequency |
| "Robust" | none | — | **replace** with a full-factorial uncertainty analysis (Saisana et al. 2005; OECD/JRC 2008): 3 complexity measures (Cyclomatic, Cognitive, LOC) × 3 thresholds (70 / 80 / 90% quantiles, as in Alves et al. 2010) × 2 windows (12 / 24 months) = 18 rankings. Each file is reported with its rank range and the number of rankings that put it in the top 5 / top 10. |
| Logical coupling: support / confidence | sourced | Zimmermann et al. 2004 `[read]` evaluated minimum support 1, 3 and 5 and confidence thresholds up to 0.9. Our support ≥ 5 is the most conservative of these. The > 70% confidence is set by the assignment and matches the confidence HIST calibrated (0.70) `[read]`. | cite; no change |
| Hidden coupling (co-change without static dependency) | sourced | Ajienka & Capiluppi 2017 `[record]` | cite |
| Ownership | sourced | Bird et al. 2011 `[record]` | cite |
| Owner = ≥ 80% of commits; package Bus Factor = authors covering 50% of changes | none | — | **replace** with authorship by Degree of Authorship and the truck-factor algorithm of Avelino et al. 2016 `[read]`. DOA = 3.293 + 1.098·FA + 0.164·DL − 0.321·ln(1 + AC); a developer is an author of a file if normalised DOA > 0.75 and DOA ≥ 3.293; authors are removed greedily until they cover < 50% of the files. This needs the full per-file history (first author, changes by each developer). |
| Inactive = no commit for 6 months | none | — | **replace** with Avelino et al. 2019 `[read]`: a developer has abandoned a project if their last commit is at least one year before the most recent commit. The authors tested 3, 6, 12, 18 and 24 months; one year had the best trade-off. |
| Core component = fan-in ≥ P90 | partial | fan-in: Henry & Kafura 1981 | **replace** the percentile with Alves et al. 2010 `[read]`: file fan-in > 22 (high risk) |

### 2.5 Stage 3 and the rating

| Concept | Basis | Source | Action |
| :--- | :--- | :--- | :--- |
| SRP, OCP, ISP; layering; refactorings; characterisation tests | sourced (books) | Martin 2002; Buschmann et al. 1996; Fowler 1999; Feathers 2004 | cite |
| "Strangler" migration | partial | practitioner article (Fowler 2004) | drop the term; describe it as migrating one group at a time |
| Evidence labels strong / moderate / hypothesis | none | — | **drop**; each cause states its evidence instead |
| Coverage risk bands < 30% / 30–60% / ≥ 60% | none | — | **replace** with the unit-test bands of Heitlager et al. 2007 `[read]`: ++ 95–100%, + 80–95%, o 60–80%, − 20–60%, −− 0–20%. Risk: high below 60%, medium 60–80%, low from 80% or for a process / test-only change. 60% is also Google's lowest coverage level (Ivanković et al. 2019 `[read]`, Table 2: levels at 60 / 75 / 90%). |
| Technical impact bands (< 24 / 24–103 / ≥ 104 commits) and value = T + B | partial | change frequency as the interest of technical debt: Tornhill 2018; cost-benefit prioritisation: Seaman & Guo 2011 | **replace** the additive score with principal (cost of the fix) against interest (commits to the code in 24 months), as in TD cost-benefit prioritisation. Business impact ("how much it slows feature delivery", from the assignment) stays a stated reason, not a number. Quick win = low principal and low risk, as the assignment defines it. |
| Overall rating 3/5 and Table 1 (AI-suggested) | none | — | **replace** with the SIG maintainability model (Heitlager et al. 2007 `[read]`; see below) |

**SIG model** (Heitlager et al. 2007, with the thresholds of Alves et al. 2010):

| Property | Measure | Rating thresholds |
| :--- | :--- | :--- |
| Volume | LOC; Java: ++ < 66 K, + 66–246 K, o 246–665 K, − 655 K–1.31 M, −− > 1.31 M (as printed in the paper) | Heitlager 2007 |
| Complexity per unit | share of LOC in methods of moderate / high / very-high risk. Max shares per rating: ++ 25 / 0 / 0%, + 30 / 5 / 0%, o 40 / 10 / 0%, − 50 / 15 / 5% | Heitlager 2007; risk bands 6 / 8 / 14 (Alves 2010) or 10 / 20 / 50 (SEI, as in Heitlager 2007) |
| Duplication | % of code in exact ≥ 6-line blocks: ++ 0–3, + 3–5, o 5–10, − 10–20, −− 20–100 | Heitlager 2007 |
| Unit size | share of LOC in methods above 30 / 44 / 74 LOC, profile table as for complexity | Alves 2010 thresholds; Heitlager 2007 profile method ("similar ... except that the threshold values are different") |
| Unit testing | line coverage, bands above | Heitlager 2007 |

The properties map onto analysability, changeability, stability and testability (Heitlager 2007, Fig. 3), which become the rows of Table 1.

## 3. Expected effect (checked on the existing data where possible)

| Change | Effect on results | Effect on the issues |
| :--- | :--- | :--- |
| Hotspots by Tornhill + 18-variant analysis | **Top 4 identical in all 18 variants:** `JabRefCliPreferences`, `JabRefGuiPreferences`, `JabRefGUI`, `LibraryTab`. Fifth place: `JabRefFrame` (24-month window) or `CitationRelationsTab` (12 months). The threshold and the complexity measure make no difference. | #1 stronger (the hubs are #1 and #2). `JabRefGUI` needs a row in the pattern check (4.4). |
| Coupling | no change; the support and confidence used are sourced | #2 unchanged |
| Inactivity one year (instead of 6 months) | 9 → **4 files**, all of author A (walkthrough, welcome tab). Author B (`jabls`, CAYW picker; 252 days inactive) and two single files drop out. | **#3 shrinks to two features of one author.** It remains an issue, but card 3, R3.1–R3.4 and the ranking have to be rewritten. DOA authorship may change the file list again. |
| Core component by fan-in > 22 | `EntryEditorTabModel` (fan-in 19) is no longer core | "no core component affected" still holds |
| Shotgun Surgery, Feature Envy by HIST | counts unknown until re-mined at method level | the Shotgun Surgery evidence of #1 (5 of 15 files in the preferences subsystem) has to be re-checked |
| Long Method, duplication, static thresholds by Alves / SIG | counts change; the PanelStep / TooltipStep clone stays (163 identical lines per file) | R3.3 unchanged in substance |
| Coverage risk by Heitlager bands | R2.3 (37%) and R1.2 (33%) move from medium to high risk; process items unchanged | quick wins unchanged |
| Prioritisation as principal vs. interest | the order of the refactorings may change; the issue ranking has to be redone, also because #3 shrinks | Table 10–12, section 5 rewritten |
| SIG rating | Volume: production code 208 K SLOC = **+** (whole Java incl. tests 322 K = **o**). Unit testing: 53.1% line coverage over the measured modules = **−**. Complexity, unit size and duplication need method-level LOC (CK method export) and the 6-line duplication scan. | Table 1 and the "3 out of 5" rating are replaced by the model's result |

## 4. Re-run plan

| Step | Work | Depends on | Effort |
| :---: | :--- | :--- | :--- |
| 1 | **Data:** <ul><li>re-mine the 24 months at method level with PyDriller (changed methods per file);</li><li>full per-file history for DOA (first author, changes per developer, renames followed);</li><li>CK method-level export (LOC, McCabe per method);</li><li>6-line duplication scan</li></ul> | – | largest step: new mining script and long runs |
| 2 | **Stage 1:** <ul><li>static thresholds from Alves 2010;</li><li>Long Method by unit size;</li><li>Shotgun Surgery and Feature Envy by HIST;</li><li>re-run `build_stage1_metrics.py`</li></ul> | 1 | medium |
| 3 | **SIG rating:** the five properties, the four sub-characteristics, overall rating | 1 | small–medium |
| 4 | **Stage 2:** <ul><li>hotspots by Tornhill with the 18-variant analysis;</li><li>DOA authorship and the Avelino truck factor;</li><li>one-year inactivity;</li><li>core = fan-in > 22;</li><li>coupling unchanged</li></ul> | 1, 2 | medium |
| 5 | **Stage 3:** <ul><li>re-check the issue selection and the pattern check (add `JabRefGUI`);</li><li>rewrite card 3 for the smaller orphaned scope;</li><li>drop the evidence labels;</li><li>coverage risk by Heitlager bands;</li><li>prioritisation as principal vs. interest</li></ul> | 3, 4 | medium |
| 6 | **Report:** <ul><li>References section;</li><li>a citation at every formula, threshold and concept;</li><li>rewrite every section whose numbers change (2.3, 3.1–3.6, 4, 5, executive summary, glossary);</li><li>new charts;</li><li>SUMMARY, CLAUDE, GEMINI, README</li></ul> | 5 | large |

Each step is committed separately (data and scripts, then the report per section).

## 4a. Re-run progress

**Step 1 (data), done 2026-12-09.** New inputs and first results:

| Input | Script | Result |
| :--- | :--- | :--- |
| Method-level history, 24 months | `stage1/mine_method_history.py` | 1,268 change sets (humans, ≤ 30 production files), 14,094 method changes, 9,490 distinct methods |
| Full per-file history | `stage1/mine_file_history.py` | 41,911 (commit, file) rows over 11,975 commits; all 2,292 production files covered |
| Unit LOC and McCabe | `stage1/extract_units.py` | 17,127 units, 207,739 LOC (non-blank, non-comment); PMD could not parse 2 files (547 LOC) |
| 6-line duplication | `stage1/scan_duplication.py` | 7.32% (o); 6.04% without package/import lines (o) |
| SIG rating | `stage1/sig_model.py` | volume +, complexity per unit −, duplication o, unit size −, unit testing − (53.1%); analysability o, changeability o, stability −, testability −; **overall o (mean 2.5, on the border to −; 2.31 from unrounded sub-characteristics)**. Alves complexity bands give the same ratings. |
| HIST smells | `stage1/detect_hist_smells.py` | support ≥ 0.008·T (≥ 11 commits), confidence ≥ 0.70: 9 rules, all within one class; **0 Shotgun Surgery, 0 Feature Envy**. Also 0 at the lowest support HIST tested (0.004, 40 rules). |
| DOA authorship | `stage2/doa_authorship.py` | system truck factor 9; 1,561 files with one author; 711 files whose authors all left (≥ 1 year); 187 of 361 packages with truck factor 1, 42 of them with a departed developer (top by 24-month commits: OpenOffice model `uno` / `style` (antalk2, left 2022), `gui.walkthrough` (Yubo Cao, left 2025-10), `gui.autocompleter` (Tobias Diez, left 2023)); `jabls` keeps an active author (Philip) |

Decisions of the authors (2026-12-09, after step 1):
- **Overall rating stays the authors' judgement.** The SIG model is not used for the rating in section 1; its output (`stage1/sig_model.json`) stays as a data file only. At the end of the re-run, Table 1 and the overall rating are re-checked against the new data. From the SIG model the report keeps only the 6-line duplication measure, the coverage bands for refactoring risk and the McCabe > 20 high-risk level.
- **Smells named in the assignment are examples, not a list to fill.** The audit reports the smells it finds; a smell that a sourced detector does not find (Shotgun Surgery and Feature Envy by HIST) is reported as not found, not searched for with other means.

Limitations checked against the new methods (2026-12-09):
- HIST now leaves out the same 57 bulk commits (> 30 Java files, tests included) as the coupling analysis; 14 of them were still in the method history. T = 1,254; still 9 rules, 0 Shotgun Surgery, 0 Feature Envy.
- DOA counts every commit, as the model does. Without the 383 bulk commits of the whole history (45% of the file-change rows) the author list of 1,081 of 2,292 files changes and 1,747 instead of 1,561 files have one author; the system truck factor stays 9. Reported as a limitation; report 2.3 now says only the co-change analyses ignore bulk commits. Checked further on the authors' request to leave bulk commits out of DOA as well: over the whole history the 383 commits with > 30 Java files include whole features merged as one pull request (walkthrough infrastructure #13182, Git pull/push #13518, AI refactoring #15688 with 115 new files, auto-completion rework #2965); leaving them out leaves 442 files without any author (28 of 42 walkthrough files). Leaving out only the 233 bulk commits that add no file was considered (506 files change authors, truck factor 8). **Decision of the authors: authorship excludes bot commits only.**
- Core components use the import-based fan-in of `stage2/analyze_stage2.py`, not CK's; the CK limitation was replaced by the interface limitation (`JabRefCliPreferences` fan-in 10, used through `CliPreferences`).
- New limitations: 2 files PMD could not parse (547 lines), HIST thresholds set on other projects, abandonment measured by commits only.

Consequences for the next steps:
- Shotgun Surgery and Feature Envy: HIST finds none, so the Shotgun Surgery evidence of issue #1 cannot be kept in its old form. A static Feature Envy check by the Lanza & Marinescu strategy (ATFD, LAA, FDP) is the sourced alternative for Task 1.2.
- Knowledge loss: DOA widens issue #3 from the walkthrough/welcome tab to all packages whose only author has left and that are still changed (OpenOffice integration first). `jabls` and the CAYW picker drop out.
- Rating: the SIG model gives 3/5 like the old rating, but for other reasons (complexity, unit size and tests), and only just.

**Steps 2 and 4 (Stage 1 and Stage 2), done 2026-12-09.** `stage1/summarize_sourced_metrics.py` (Alves thresholds, Long Method > 74 LOC, smell counts) and a rewritten `stage2/analyze_stage2.py` (Tornhill hotspots with 18 rankings, coupling unchanged, DOA knowledge loss, Stage 3 bridge with 13 areas). Results in [`SUMMARY.md`](./SUMMARY.md), section "Re-run with sourced methods". Open for Stage 3: the choice of issue #3 (walkthrough/welcome tab vs. OpenOffice integration, which now has 4 of 5 signals), the evidence of issue #1 without Shotgun Surgery, and a pattern check for `JabRefGUI`. Charts (`charts/generate_stage2_charts.py`, `generate_visuals.py`) and the dashboard still read the old columns and are redone with the report.

**Cut-off check (2026-12-09, on the authors' question whether the new zeros come from too strict cut-offs):**

| Result | Cut-off | What the data shows | Verdict |
| :--- | :--- | :--- | :--- |
| Shotgun Surgery 0, Feature Envy 0 (HIST) | support ≥ 0.8% of 1,254 commits = 11 shared commits | Of 9,001 methods changed in 24 months only 22 changed in ≥ 11 commits; the most frequent cross-class method pair changed together 9 times (30 pairs ≥ 5). At the lowest support HIST tested (0.4%, 5 commits) still 0. JabRef merges each pull request as one commit, so the work of a PR counts once. HIST's thresholds were calibrated on one system (Xerces). | **Artefact of the cut-off on this history: the rule cannot fire, so 0 means "not detectable with HIST here", not "absent".** |
| Knowledge loss: 0 complex core files at risk | complex = a method with McCabe > 20 (SIG high risk), core = fan-in > 22 | Only 5 files pass both cuts. With the Alves complexity levels used everywhere else in the report: McCabe > 14 → 10 complex core files, 2 with one author who has left (`LibraryTab`, mortenalver; `Date`, Tobias Diez); McCabe > 8 → 20 / 5. | **Sensitive to the complexity cut; McCabe > 20 is also the only SIG value left in Stage 2 while Task 1.1 uses Alves. Proposal: use Alves > 14.** |
| Packages with truck factor 1 whose developer left | left = no commit for 12 months | 6 / 12 / 24 months → 57 / 44 / 27 packages (Avelino et al. tested 3–24 months and chose 12) | Moderately sensitive; keep the sourced 12 months and report the range. |
| Hotspots | quantile 70 / 80 / 90%, 2 windows, 3 measures | Top 4 identical in all 18 rankings. `JabRefGUI` (68 commits) enters because Tornhill ranks complex files by commits, not because of a cut-off; under M1 it was 7th (CBO and weights held it back). | Not a cut-off effect. |
| Coupling | support 5, confidence 0.70 | unchanged; sensitivity grid kept | — |

**Scale check (2026-12-09, on the authors' question whether the thresholds fail because JabRef is developed at a different scale than the systems of the studies):** JabRef's numbers placed against the systems each threshold was derived on.

JabRef: 2,292 production Java files, 207,739 LOC; full history 2003–2026 with 8,667 human commits to production Java and 834 authors. In the 24-month window: 4,329 non-merge commits, 88% of them squash-merged pull requests (subject ends in "(#n)"), only 14 merge commits; 1,376 non-bulk Java change sets (about 1.9 a day, median 3 files, mean 4.75); 1,254 method-level change sets; 314 authors, of whom 211 made one commit, while the 5 most active made 48% of the commits. System truck factor 9.

| Study (rule used) | Systems the rule was derived or tested on | JabRef | Within range? |
| :--- | :--- | :--- | :--- |
| Alves et al. 2010 (McCabe 6/8/14, method size 30/44/74, fan-in 10/22/56) | 100 Java and C# systems, proprietary and open source, 3K to about 800K LOC, about 12 million LOC in all; thresholds weighted by code volume, shown to resist the influence of large systems | 208K LOC Java | Yes; static thresholds, not tied to development activity |
| Heitlager et al. 2007 (McCabe > 20, 6-line duplication) | Risk bands taken from the SEI; no calibration set reported | — | Not applicable |
| Zimmermann et al. 2004 (support ≥ 5) | 8 CVS projects with 2,024 to 47,424 transactions of history, 2.9 to 56 a day, 2.6 to 4.5 files per transaction | 1,376 change sets, 1.9 a day, 3 files (median) | Yes; closest to jEdit (2,024 transactions, 2.9 a day) |
| Palomba et al. 2013, HIST (support 0.008, confidence 0.70, δ = 3, β = 80%) | 8 systems of 59 to 770 KLOC, history windows from 2 months to 6.5 years (Tomcat: 1,976 commits); parameters calibrated on one further system, Xerces | 208 KLOC, 1,254 change sets | Yes |
| Avelino et al. 2016 (DOA, truck factor) | 133 popular GitHub systems after removing the lowest quartile of developers, commits and files: on average about 15,700 commits, 475 developers, 2,800 files; truck factor quartiles 1 / 2 / 4, maximum 57; DOA thresholds tuned on 120 files of six large systems (d3, django, rails, linux, elasticsearch, composer) | 8,667 commits, 834 authors, 2,292 files, TF 9 | Yes; upper part of the sample |
| Avelino et al. 2019 (left = no commit for 1 year) | 1,932 popular GitHub projects with at least two years of activity; 1 year chosen from the commit gaps of truck-factor developers (precision 0.82, best balance of the tested 3 months to 2 years) | 23 years, very active | Yes; rule does not depend on project size |
| Tornhill 2015 (hotspots) | No calibrated thresholds; the quantile levels are ours (from Alves) | — | Not applicable |

Findings:
- **Scale is not the reason.** JabRef lies inside the range of every study in size, history length, change-set volume and files per change set.
- **Shotgun Surgery and Feature Envy are rare in HIST's own data too.** The manually built oracle of the study held 4 Shotgun Surgery instances in 8 systems (4 systems had none) and 42 Feature Envy methods in 5 of 8 systems. A result of 0 for one system is therefore not out of line with the study.
- **What HIST cannot see is a hub with many rare partners.** The preferences constructor `JabRefCliPreferences::JabRefCliPreferences` changed in 51 of the 1,254 change sets, together with 202 other classes, but with no single class more than 9 times (6 classes 5 or more times). HIST's rules are pairwise: each pair would need at least 11 shared change sets and a confidence of 0.70 (36 of 51). The spread over many partners, a consequence of the number of features that keep their settings in the hub, is the cause, not the size of the code. This is a limitation of the detection rule and goes into section 2.9; the hub's co-change spread can be shown in Stage 3 as a symptom (descriptive count, no threshold).
- **Development process differs, but does not explain the zero.** JabRef squash-merges pull requests (one change set per PR), whereas Zimmermann and three of the HIST systems used CVS/SVN developer commits. Support is relative to the number of change sets, so splitting PRs into more commits would raise both the counts and T.
- The knowledge-loss zero is a cut-off effect (McCabe > 20, see the cut-off check above), not a scale effect.

**Decision (2026-12-09, authors):** complex in Task 2.3 = a method with cyclomatic complexity > 14 (Alves 90% threshold, the level of Task 1.1) instead of > 20 (SIG). Result: 114 complex → 10 core → 3 with one author → 2 whose author left (`LibraryTab`, `Date`). The HIST zero stays and is reported as a limitation of the pairwise rule (report 2.9), together with the DOA bias towards creators of long-lived files. Report updated: Table 4 sources, 2.8, 2.9.

**Correlation wording (2026-12-09, authors):** report 3.2 labels the complexity–change correlation (Spearman ρ = 0.54 for cyclomatic sum, 0.50 cognitive sum, 0.62 LOC) by Cohen (1988): 0.10 small, 0.30 medium, 0.50 large, so 'strongly related'. Other scales would call 0.54 moderate (Evans 1996: 0.40–0.59) or low-moderate (Hinkle et al. 2003: 0.50–0.70 moderate); Cohen is used because it is the convention the authors' check pointed to and it is cited as [10].

**Task 2.3 reading (2026-12-10, authors):** the assignment asks for components 'maintained almost exclusively by a single developer'. DOA measures authorship (creation weighs heavily) and does not show who maintains a file now. Stage 2 therefore reads the condition twice: one DOA author (sourced) and one person making all non-bulk human changes in the last 24 months (literal reading of 'exclusively', no threshold). 'Especially if no longer active' ranks the cases instead of filtering them. The package-level truck factor (our extension of Avelino's system-level measure) is no longer used to size the risk in the report; it only feeds the knowledge-loss signal of the Stage 3 evidence matrix. Code whose only author has left is counted in files and lines, grouped by that author.

**Stage 3 re-run (2026-12-10):** issues chosen from the evidence matrix by number of signals, then by commits in 24 months (top 3: Preferences, OpenOffice, Main window). Evidence labels dropped: each cause states what it rests on. Root-cause rule in the section 4 intro in plain words: a property of the code or process that produces the symptoms through a mechanism shown in the data, still at work in the analysed version. Refactoring risk by the Heitlager unit-test bands (high < 60%, medium 60–80%, low >= 80% or no production code changed).

## 5. References

Read in full text during this review (values quoted above):
- Alves, T. L., Ypma, C., Visser, J. (2010). Deriving metric thresholds from benchmark data. *ICSM 2010*, 1–10.
- Avelino, G., Passos, L., Hora, A., Valente, M. T. (2016). A novel approach for estimating truck factors. *ICPC 2016*, 1–10.
- Avelino, G., Constantinou, E., Valente, M. T., Serebrenik, A. (2019). On the abandonment and survival of open source projects: an empirical investigation. *ESEM 2019*. doi:10.1109/ESEM.2019.8870181
- Heitlager, I., Kuipers, T., Visser, J. (2007). A practical model for measuring maintainability. *QUATIC 2007*, 30–39.
- Ivanković, M., Petrović, G., Just, R., Fraser, G. (2019). Code coverage at Google. *ESEC/FSE 2019*, 955–963. doi:10.1145/3338906.3340459
- Palomba, F., Bavota, G., Di Penta, M., Oliveto, R., De Lucia, A., Poshyvanyk, D. (2013). Detecting bad smells in source code using change history information. *ASE 2013*. Journal version: *IEEE TSE* 41(5), 462–489 (2015), doi:10.1109/TSE.2014.2372760
- Zimmermann, T., Weißgerber, P., Diehl, S., Zeller, A. (2004). Mining version histories to guide software changes. *ICSE 2004*. Journal version: *IEEE TSE* 31(6) (2005).

Bibliographic record checked:
- Ajienka, N., Capiluppi, A. (2017). Understanding the interplay between the logical and structural coupling of software classes. *JSS* 134, 120–137. doi:10.1016/j.jss.2017.08.042
- Bird, C., Nagappan, N., Murphy, B., Gall, H., Devanbu, P. (2011). Don't touch my code! *ESEC/FSE 2011*, 4–14. doi:10.1145/2025113.2025119
- Cosentino, V., Cánovas Izquierdo, J. L., Cabot, J. (2015). Assessing the bus factor of Git repositories. *SANER 2015*, 499–503.
- Dey, T. et al. (2020). Detecting and characterizing bots that commit code. *MSR 2020*. doi:10.1145/3379597.3387478
- Goeminne, M., Mens, T. (2013). A comparison of identity merge algorithms for software repositories. *Sci. Comput. Program.* 78(8), 971–986.
- Hindle, A., German, D. M., Holt, R. C. (2008). What do large commits tell us? *MSR 2008*, 99–108. doi:10.1145/1370750.1370773
- Muñoz Barón, M., Wyrich, M., Wagner, S. (2020). An empirical validation of Cognitive Complexity as a measure of source code understandability. *ESEM 2020*. doi:10.1145/3382494.3410636
- OECD/JRC (2008). *Handbook on Constructing Composite Indicators: Methodology and User Guide*. ISBN 978-92-64-04345-9
- Saisana, M., Saltelli, A., Tarantola, S. (2005). Uncertainty and sensitivity analysis techniques as tools for the quality assessment of composite indicators. *J. R. Stat. Soc. A* 168(2), 307–323. doi:10.1111/j.1467-985X.2005.00350.x
- Shin, Y., Meneely, A., Williams, L., Osborne, J. A. (2011). Evaluating complexity, code churn, and developer activity metrics as indicators of software vulnerabilities. *IEEE TSE* 37(6). doi:10.1109/TSE.2010.81
- Tornhill, A., Borg, M. (2022). Code Red: the business impact of code quality. *TechDebt 2022*, 11–20. doi:10.1145/3524843.3528091

Standard references, to be checked before they go into the report:
- Buschmann, F. et al. (1996). *Pattern-Oriented Software Architecture, Vol. 1*. Wiley.
- Campbell, G. A. (2018). *Cognitive Complexity*. SonarSource white paper.
- Chidamber, S. R., Kemerer, C. F. (1994). A metrics suite for object oriented design. *IEEE TSE* 20(6).
- Feathers, M. (2004). *Working Effectively with Legacy Code*. Prentice Hall.
- Fowler, M. (1999). *Refactoring*. Addison-Wesley.
- Graves, T. L., Karr, A. F., Marron, J. S., Siy, H. (2000). Predicting fault incidence using software change history. *IEEE TSE* 26(7).
- Henderson-Sellers, B. (1996). *Object-Oriented Metrics: Measures of Complexity*. Prentice Hall.
- Henry, S., Kafura, D. (1981). Software structure metrics based on information flow. *IEEE TSE* SE-7(5).
- Lanza, M., Marinescu, R. (2006). *Object-Oriented Metrics in Practice*. Springer.
- Martin, R. C. (2002). *Agile Software Development: Principles, Patterns, and Practices*. Prentice Hall.
- McCabe, T. J. (1976). A complexity measure. *IEEE TSE* SE-2(4).
- Nagappan, N., Ball, T. (2005). Use of relative code churn measures to predict system defect density. *ICSE 2005*.
- Park, R. E. (1992). *Software Size Measurement*. CMU/SEI-92-TR-020.
- Seaman, C., Guo, Y. (2011). Measuring and monitoring technical debt. *Advances in Computers* 82.
- Tornhill, A. (2015). *Your Code as a Crime Scene*; (2018). *Software Design X-Rays*. Pragmatic Bookshelf.
