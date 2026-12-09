# PROGRESS — Maintainability Audit Outputs

This directory stores all raw data, analysis scripts, intermediate artifacts, visualizations, and final report files for the **System Maintainability Audit & Refactoring Plan** on `JabRef/jabref`.

## Structure

- `REPORT.md` — **Final Audit Report** (export to PDF with the VS Code "Markdown PDF" extension; settings in `.vscode/settings.json`; after an export run `python PROGRESS/report/build_toc.py --pdf PROGRESS/REPORT.pdf` and export again to refresh the page numbers)
- `SUMMARY.md` — Consolidated results of all stages
- `stage1/` — Raw metrics exports (`scc`, `CK`, `PMD`, `PMD CPD`, `PyDriller` CSV/JSON outputs)
- `stage2/` — Correlated datasets (Hotspot matrix, Logical Coupling pairs, Bus Factor / Knowledge Loss analysis)
- `stage3/` — Root Cause Analysis evidence, refactoring scope, coverage measurement (`jacoco-init.gradle`) and prioritisation
- `charts/` — Visualizations (charts `01`–`14`, combined `jabref_audit_charts.pdf`); `charts/report/` holds the versions used in `REPORT.md` (no title block, since the report caption carries it; chart 08 shows the hidden pairs only, chart 13 panel A only)
- `report/` — Report assets: PDF stylesheet (`report.css`), Mermaid sources and rendered diagrams (`diagrams/`, built by `render_mermaid.py`), contents generator with page numbers (`build_toc.py`), fonts (`fonts/`, SIL OFL)
- `dashboard.html` — Interactive dashboard incl. the Stage 2 Decision Lab

## Reproduction

From the repository root, with the Python environment in `.venv`:

```text
python PROGRESS/stage1/build_stage1_metrics.py    # after the PMD / CK / scc / PyDriller exports
python PROGRESS/stage1/mine_method_history.py     # method-level 24-month history (HIST input), long run
python PROGRESS/stage1/mine_file_history.py       # full per-file history (Degree of Authorship input)
python PROGRESS/stage1/extract_units.py           # PMD unit complexity + unit LOC (SIG model input)
python PROGRESS/stage1/scan_duplication.py        # SIG duplication: exact blocks of >= 6 code lines
python PROGRESS/stage1/detect_hist_smells.py      # Shotgun Surgery / Feature Envy by HIST (Palomba et al. 2013)
python PROGRESS/stage1/sig_model.py               # SIG maintainability rating (Heitlager et al. 2007); needs stage3 coverage
python PROGRESS/stage2/doa_authorship.py          # Degree of Authorship, truck factors, abandonment (Avelino 2016/2019)
python PROGRESS/stage2/analyze_stage2.py
python PROGRESS/stage3/rca_evidence.py
python PROGRESS/stage3/refactoring_scope.py
./gradlew --init-script PROGRESS/stage3/jacoco-init.gradle --continue     :jabls:test  :jabls:jacocoTestReport     :jablib:test :jablib:jacocoTestReport     :jabgui:test :jabgui:jacocoTestReport
python PROGRESS/stage3/prioritization.py
python PROGRESS/charts/generate_visuals.py
```

## Report figures and their source

| Report figure | File |
| :--- | :--- |
| 1 Code smells | `charts/report/02_code_smell_distribution.png` |
| 2 Complexity against change frequency | `charts/report/01_complexity_vs_change.png` |
| 3 Hotspot matrix (18 rankings) | `charts/report/05_hotspot_matrix.png` |
| 4 Hidden coupling | `charts/report/08_coupling_pairs.png` (all 21 pairs: `charts/08`; funnel and threshold grid: `charts/07`) |
| 5 Knowledge loss | `charts/report/09_knowledge_loss.png` |
| 6 Coverage | `charts/report/13_coverage_risk.png` (both panels: `charts/13`) |
| 7 Evidence matrix | `charts/report/10_stage3_evidence_matrix.png` |
| 8 Preferences today / proposed | `report/diagrams/preferences_today_vs_proposed.svg` (source `.mmd`) |
| 9 Git pull protocol | `charts/report/12_git_pull_protocol.png` |
| 10 Prioritisation matrix | `charts/report/14_prioritization_matrix.png` |

## PDF export

The PDF is produced with the VS Code extension *Markdown PDF* (yzane.markdown-pdf) using `report/report.css` (fonts Inter and JetBrains Mono under the SIL Open Font License in `report/fonts/`); the page set-up is in `.vscode/settings.json`. After an export, `python PROGRESS/report/build_toc.py --pdf PROGRESS/REPORT.pdf` writes the page numbers of the contents (sections only) and checks that every cross-reference has a target; export again afterwards.
