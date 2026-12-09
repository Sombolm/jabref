# Method review: scientific basis of every formula and concept

*Status 2026-12-09: review done, re-run not started. Requirement (authors): every formula, threshold and concept in the report must rest on a scientific source; where it does not, the method is replaced and the analysis re-run, even if the findings change.*

Legend for **Basis**:
- **sourced**: the method is taken from the cited work and only needs the citation in the report.
- **partial**: the concept is sourced, but our operationalisation or threshold is our own.
- **none**: our own construction; it has to be replaced.

`[verified]` marks references checked against a publisher record or a preprint during this review. Others are standard references that still need to be checked against the full text before they go into the report.

## 1. What M1 and "robust" are, in scientific terms

**M1 is not a scientific concept.** It is a *composite indicator* in the sense of the OECD/JRC handbook: several normalised metrics (Cognitive Complexity, SLOC, CBO) combined with weights (0.5 / 0.3 / 0.2) and multiplied by normalised change frequency.
- The handbook treats each of these steps (normalisation, weighting, aggregation) as a modelling choice. It requires that choice to be justified and its influence to be tested.
- The weights have no source. They are our expert judgement.
- The scientific concept behind M1 is the **hotspot**: code that is both complex and changed often. This idea comes from Tornhill (books 2015, 2018) and CodeScene's peer-reviewed work (Tornhill & Borg 2022).
- It also rests on defect-prediction research showing that change frequency (Graves et al. 2000; Nagappan & Ball 2005) and complexity (Shin et al. 2011) predict problem files.
- Tornhill ranks hotspots primarily by change frequency, the "interest" on technical debt. Complexity serves as the second dimension (approximated by LOC). He does not use a weighted sum.

**"Robust" (top 10 in at least 5 of 6 definitions) is not a scientific rule.** The scientific concept is the **uncertainty and sensitivity analysis of a composite indicator** (Saisana, Saltelli & Tarantola 2005; OECD/JRC 2008):
- Every uncertain modelling choice (metric, weights, normalisation, time window, threshold) is sampled, typically by Monte Carlo.
- The ranking is recomputed for each sample.
- The result is reported per unit as a rank distribution (median rank and a 5–95% interval) and as the average rank shift against the reference ranking.

Our check is a crude one-at-a-time version with 6 hand-picked variants and an invented cut-off ("5 of 6").

## 2. Inventory

### 2.1 Data preparation

| Concept / rule in the report | Basis | Source | Change |
| :--- | :--- | :--- | :--- |
| Bot commits excluded (`[bot]` accounts, Dependabot, Renovate) | sourced | Dey et al. 2020, BIMAN `[verified]`: account name is one of its bot indicators | cite |
| Author aliases merged by login / full name | sourced | Goeminne & Mens 2013 `[verified]` compare identity-merge algorithms; ours is the simple name/login variant | cite and name the algorithm |
| Bulk commits > 30 files ignored for coupling and ownership | sourced | Zimmermann et al. 2004/2005 `[verified]`: ROSE ignores transactions touching > 30 entities as infrastructure noise; Hindle, German & Holt 2008 `[verified]` on what large commits contain | cite both |

### 2.2 Static metrics (Task 1.1)

| Concept | Basis | Source | Change |
| :--- | :--- | :--- | :--- |
| SLOC | sourced | Park 1992 (SEI counting framework) | cite |
| Cyclomatic Complexity | sourced | McCabe 1976 | cite |
| Cognitive Complexity | sourced | Campbell 2018 (SonarSource white paper, definition); Muñoz Barón, Wyrich & Wagner 2020 `[verified]` (validation against understandability) | cite both |
| Cognitive Complexity threshold 15 | partial | PMD / Sonar tool default, no study behind the value | state it as the tool default; or derive a threshold from benchmark data (Alves, Ypma & Visser 2010 `[verified]`) |
| DIT, CBO, WMC, RFC, LCOM | sourced | Chidamber & Kemerer 1994; validated as fault predictors by Basili, Briand & Melo 1996 and Gyimóthy, Ferenc & Siket 2005 | cite |
| LCOM* | sourced | Henderson-Sellers 1996 | cite |
| Fan-in / fan-out | sourced | Henry & Kafura 1981 | cite |
| CBO > 20, DIT ≥ 4 as "high" | partial | PMD default (CBO); DIT cut-off ours | use benchmark-derived thresholds (Alves et al. 2010) or report distributions only |

### 2.3 Code smells (Task 1.2)

| Concept | Basis | Source | Change |
| :--- | :--- | :--- | :--- |
| God Class (PMD `GodClass`) | sourced | Lanza & Marinescu 2006 detection strategy (WMC, ATFD, TCC), implemented by PMD | cite |
| Long Method (PMD `NcssCount`) | partial | concept: Fowler 1999; threshold: PMD default | cite concept; state the tool threshold or derive one from benchmark data |
| Duplicated code (CPD, 100 tokens) | partial | token-based clone detection, Roy, Cordy & Koschke 2009; 100 tokens is the tool default | cite; state the default |
| Feature Envy (≥ 4 foreign fields from ≤ 3 objects) | partial | Lanza & Marinescu 2006: ATFD > FEW, LAA < 1/3, FDP ≤ FEW; we lack LAA | add LAA and use the published rule, or use the history-based HIST rule (Palomba et al. 2015 `[verified]`) |
| Shotgun Surgery (co-change partners ≥ P90, cross-module share, fan-in) | **none** | own heuristic "in the spirit of" Lanza & Marinescu | replace with HIST (Palomba et al. 2015 `[verified]`), which detects Shotgun Surgery from co-change association rules (the data we already mine) |

### 2.4 Evolution, hotspots, coupling, knowledge (Tasks 1.3, 2.1–2.3)

| Concept | Basis | Source | Change |
| :--- | :--- | :--- | :--- |
| Change frequency (commits per file) | sourced | Graves et al. 2000; Nagappan & Ball 2005 | cite |
| **Hotspot score M1** | **none** | weights and aggregation are ours | replace with Tornhill's hotspot: files above the complexity threshold, ranked by change frequency (Tornhill 2015, 2018; Tornhill & Borg 2022 `[verified]`) |
| Quadrants at the 90th percentile | partial | percentile thresholds: Alves et al. 2010 (derived from a benchmark of systems, ours from one system) | cite and state the deviation, or justify the percentile |
| **"Robust" = top 10 in ≥ 5 of 6 definitions** | **none** | own rule | replace with Monte Carlo uncertainty analysis; report median rank, 5–95% rank interval and average rank shift (Saisana et al. 2005 `[verified]`; OECD/JRC 2008 `[verified]`) |
| Logical coupling: support and confidence | sourced | Zimmermann et al. 2005 `[verified]`; Gall, Hajek & Jazayeri 1998 | cite |
| Confidence > 70%, support ≥ 5 | partial | 70% set by the assignment; support 5 ours | keep 70% as the assignment's; cite the support threshold or justify it with the existing sensitivity grid |
| Hidden coupling = co-change without structural dependency | sourced | Ajienka & Capiluppi 2017 `[verified]` | cite |
| Ownership = share of the top contributor | sourced | Bird et al. 2011 `[verified]` | cite |
| Owner = ≥ 80% of commits | **none** | own threshold | replace with authorship by Degree of Authorship (Fritz et al. 2014), as used for truck factors |
| Component Bus Factor (authors covering 50% of a package's changes) | **none** | own construction | replace with the truck-factor algorithm of Avelino et al. 2016 `[verified]` (DOA-based authorship, greedy removal until > 50% of files are orphaned); cross-check with Cosentino et al. 2015 `[verified]` |
| Inactive author = no commit for 6 months | **none** | own threshold | take the threshold from the abandonment literature (Avelino et al. 2019 `[verified]` paper; the exact inactivity period still has to be read from the full text) |
| Core component = fan-in ≥ P90 | partial | fan-in: Henry & Kafura 1981; P90 ours | cite; justify the percentile as above |

### 2.5 Root causes, refactorings, prioritisation (Stage 3)

| Concept | Basis | Source | Change |
| :--- | :--- | :--- | :--- |
| Evidence labels strong / moderate / hypothesis | **none** | own scale | drop the labels and state the evidence itself, or adopt a published scale |
| SRP, OCP, ISP | sourced | Martin 2002 (book) | cite |
| Layering violation | sourced | Buschmann et al. 1996, *Pattern-Oriented Software Architecture* (book) | cite |
| Refactorings (Extract Class, Move Method, Replace Inheritance with Delegation) | sourced | Fowler 1999 (book) | cite |
| Strangler migration | partial | Fowler 2004 (practitioner article) | cite as practitioner source, or replace with incremental migration from the literature |
| Characterisation tests | sourced | Feathers 2004 (book) | cite |
| Line coverage as test-adequacy measure | sourced | Mockus, Nagappan & Dinh-Trong 2009 (coverage vs. defects) | cite |
| Risk bands < 30% / 30–60% / ≥ 60% coverage | **none** | own thresholds | justify from a source or report coverage as a continuous value and rank by it |
| Technical impact = commits (< 24 / 24–103 / ≥ 104) | partial | change frequency as the "interest" of technical debt: Tornhill 2018; Seaman & Guo 2011; the bands (monthly, weekly) are ours | frame as TD interest (Cunningham 1992; Avgeriou et al. 2016); keep frequency continuous or justify the bands |
| Business impact, value = T + B, Quick win | partial | criteria set by the assignment; cost-benefit TD prioritisation: Seaman & Guo 2011; Lenarduzzi et al. 2021 (survey) | state that the criteria come from the assignment; use principal (cost) vs. interest (frequency) as in the TD literature instead of the additive score |
| Overall rating 3/5 and the area scores of Table 1 | **none** | suggested by an AI assistant | replace with the SIG maintainability model, 1–5 stars from volume, duplication, unit size, unit complexity and unit testing (Heitlager, Kuipers & Visser 2007 `[verified]`) |

## 3. Expected effect of re-running with sourced methods

Checked on the existing data where possible:

- **Hotspots (Tornhill ranking: complex files by change frequency).** The top 5 become `JabRefCliPreferences` (119 commits), `JabRefGuiPreferences` (69), `JabRefGUI` (68), `LibraryTab` (65) and `JabRefFrame` (63).
  - `CitationRelationsTab` (53) falls to 6th place.
  - Issue #1 (preferences) is unaffected; it is still both of the top-2 files.
- **Orphaned features.** A one-year inactivity threshold would still cover author A: the walkthrough and welcome tab, inactive for 13 months.
  - It would no longer cover author B: `jabls` and the CAYW picker, inactive for 8 months. Issue #3 would shrink to two features.
  - Moving to DOA-based authorship can change the file list itself.
- **Shotgun Surgery and Feature Envy (HIST and the full Lanza & Marinescu rule).** Counts will change, and the 15 / 7 findings have to be recomputed.
- **Rating.** The SIG model can produce a different overall score than 3/5.
- **Prioritisation.** Principal vs. interest replaces the additive value. The order of the three issues may change.

## 4. Re-run plan

1. **Stage 1:**
   - Shotgun Surgery by HIST.
   - Feature Envy by the full Lanza & Marinescu rule (add LAA) or HIST.
   - Thresholds for the static metrics either as tool defaults stated as such or derived from benchmark data.
2. **Stage 2:**
   - Hotspots by Tornhill's definition.
   - Monte Carlo uncertainty analysis in place of "robust".
   - DOA authorship and the Avelino truck factor in place of the 80% owner and the package Bus Factor.
   - Inactivity threshold from the literature.
   - Logical coupling unchanged (already sourced), with the citations added.
3. **Rating:** compute the SIG model and replace Table 1 and the 3/5 rating with its result.
4. **Stage 3:**
   - Re-check the issue selection against the new Stage 2 results.
   - Drop or replace the evidence labels.
   - Re-score prioritisation as principal vs. interest with coverage as the risk measure.
5. **Report:**
   - Add a References section.
   - Cite every formula and concept where it is used.
   - Rewrite every section whose numbers change.
   - Re-sync SUMMARY, CLAUDE and GEMINI.

## 5. References

Verified during this review:
- Ajienka, N., Capiluppi, A. (2017). Understanding the interplay between the logical and structural coupling of software classes. *Journal of Systems and Software* 134, 120–137. doi:10.1016/j.jss.2017.08.042
- Alves, T. L., Ypma, C., Visser, J. (2010). Deriving metric thresholds from benchmark data. *ICSM 2010*, 1–10.
- Avelino, G., Passos, L., Hora, A., Valente, M. T. (2016). A novel approach for estimating truck factors. *ICPC 2016*, 1–10.
- Avelino, G., Constantinou, E., Valente, M. T., Serebrenik, A. (2019). On the abandonment and survival of open source projects: an empirical investigation. *ESEM 2019*. doi:10.1109/ESEM.2019.8870181
- Bird, C., Nagappan, N., Murphy, B., Gall, H., Devanbu, P. (2011). Don't touch my code! Examining the effects of ownership on software quality. *ESEC/FSE 2011*, 4–14. doi:10.1145/2025113.2025119
- Cosentino, V., Cánovas Izquierdo, J. L., Cabot, J. (2015). Assessing the bus factor of Git repositories. *SANER 2015*, 499–503.
- Dey, T., Mousavi, S., Ponce, E., Fry, T., Vasilescu, B., Filippova, A., Mockus, A. (2020). Detecting and characterizing bots that commit code. *MSR 2020*. doi:10.1145/3379597.3387478
- Goeminne, M., Mens, T. (2013). A comparison of identity merge algorithms for software repositories. *Science of Computer Programming* 78(8), 971–986.
- Heitlager, I., Kuipers, T., Visser, J. (2007). A practical model for measuring maintainability. *QUATIC 2007*, 30–39.
- Hindle, A., German, D. M., Holt, R. C. (2008). What do large commits tell us? A taxonomical study of large commits. *MSR 2008*, 99–108. doi:10.1145/1370750.1370773
- Muñoz Barón, M., Wyrich, M., Wagner, S. (2020). An empirical validation of Cognitive Complexity as a measure of source code understandability. *ESEM 2020*. doi:10.1145/3382494.3410636
- OECD/JRC (2008). *Handbook on Constructing Composite Indicators: Methodology and User Guide*. OECD Publishing. ISBN 978-92-64-04345-9
- Palomba, F., Bavota, G., Di Penta, M., Oliveto, R., Poshyvanyk, D., De Lucia, A. (2015). Mining version histories for detecting code smells. *IEEE TSE* 41(5), 462–489. doi:10.1109/TSE.2014.2372760
- Saisana, M., Saltelli, A., Tarantola, S. (2005). Uncertainty and sensitivity analysis techniques as tools for the quality assessment of composite indicators. *J. Royal Statistical Society A* 168(2), 307–323. doi:10.1111/j.1467-985X.2005.00350.x
- Shin, Y., Meneely, A., Williams, L., Osborne, J. A. (2011). Evaluating complexity, code churn, and developer activity metrics as indicators of software vulnerabilities. *IEEE TSE* 37(6). doi:10.1109/TSE.2010.81
- Tornhill, A., Borg, M. (2022). Code Red: the business impact of code quality. *TechDebt 2022*, 11–20. doi:10.1145/3524843.3528091
- Zimmermann, T., Weißgerber, P., Diehl, S., Zeller, A. (2004/2005). Mining version histories to guide software changes. *ICSE 2004*; *IEEE TSE* 31(6).

To be checked against the full text before use:
- Avgeriou, P., Kruchten, P., Ozkaya, I., Seaman, C. (2016). Managing technical debt in software engineering (Dagstuhl Seminar 16162). *Dagstuhl Reports* 6(4).
- Basili, V. R., Briand, L. C., Melo, W. L. (1996). A validation of object-oriented design metrics as quality indicators. *IEEE TSE* 22(10).
- Buschmann, F. et al. (1996). *Pattern-Oriented Software Architecture, Vol. 1*. Wiley.
- Campbell, G. A. (2018). *Cognitive Complexity: a new way of measuring understandability*. SonarSource white paper.
- Chidamber, S. R., Kemerer, C. F. (1994). A metrics suite for object oriented design. *IEEE TSE* 20(6).
- Cunningham, W. (1992). The WyCash portfolio management system. *OOPSLA '92 Experience Report*.
- Feathers, M. (2004). *Working Effectively with Legacy Code*. Prentice Hall.
- Fowler, M. (1999). *Refactoring: Improving the Design of Existing Code*. Addison-Wesley.
- Fritz, T., Murphy, G. C., Murphy-Hill, E., Ou, J., Hill, E. (2014). Degree-of-knowledge: modeling a developer's knowledge of code. *ACM TOSEM* 23(2).
- Gall, H., Hajek, K., Jazayeri, M. (1998). Detection of logical coupling based on product release history. *ICSM 1998*.
- Graves, T. L., Karr, A. F., Marron, J. S., Siy, H. (2000). Predicting fault incidence using software change history. *IEEE TSE* 26(7).
- Gyimóthy, T., Ferenc, R., Siket, I. (2005). Empirical validation of object-oriented metrics on open source software for fault prediction. *IEEE TSE* 31(10).
- Henderson-Sellers, B. (1996). *Object-Oriented Metrics: Measures of Complexity*. Prentice Hall.
- Henry, S., Kafura, D. (1981). Software structure metrics based on information flow. *IEEE TSE* SE-7(5).
- Lanza, M., Marinescu, R. (2006). *Object-Oriented Metrics in Practice*. Springer.
- Lenarduzzi, V., Besker, T., Taibi, D., Martini, A., Arcelli Fontana, F. (2021). A systematic literature review on technical debt prioritization. *Journal of Systems and Software* 171.
- Martin, R. C. (2002). *Agile Software Development: Principles, Patterns, and Practices*. Prentice Hall.
- McCabe, T. J. (1976). A complexity measure. *IEEE TSE* SE-2(4).
- Mockus, A., Nagappan, N., Dinh-Trong, T. T. (2009). Test coverage and post-verification defects: a multiple case study. *ESEM 2009*.
- Nagappan, N., Ball, T. (2005). Use of relative code churn measures to predict system defect density. *ICSE 2005*.
- Park, R. E. (1992). *Software Size Measurement: A Framework for Counting Source Statements*. CMU/SEI-92-TR-020.
- Roy, C. K., Cordy, J. R., Koschke, R. (2009). Comparison and evaluation of code clone detection techniques and tools: a qualitative approach. *Science of Computer Programming* 74(7).
- Seaman, C., Guo, Y. (2011). Measuring and monitoring technical debt. *Advances in Computers* 82.
- Tornhill, A. (2015). *Your Code as a Crime Scene*. Pragmatic Bookshelf. Tornhill, A. (2018). *Software Design X-Rays*. Pragmatic Bookshelf.
