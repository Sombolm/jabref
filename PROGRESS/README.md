# PROGRESS — Maintainability Audit Outputs

This directory stores all raw data, analysis scripts, intermediate artifacts, visualizations, and final report files for the **System Maintainability Audit & Refactoring Plan** on `JabRef/jabref`.

## Structure

- `REPORT.md` — **Final Audit Report** (export to PDF with the VS Code "Markdown PDF" extension; settings in `.vscode/settings.json`; after an export run `python PROGRESS/report/build_toc.py --pdf PROGRESS/REPORT.pdf` and export again to refresh the page numbers)
- `SUMMARY.md` — Consolidated results of all stages
- `stage1/` — Raw metrics exports (`scc`, `CK`, `PMD`, `PMD CPD`, `PyDriller` CSV/JSON outputs)
- `stage2/` — Correlated datasets (Hotspot matrix, Logical Coupling pairs, Bus Factor / Knowledge Loss analysis)
- `stage3/` — Root Cause Analysis evidence, refactoring scope, coverage measurement (`jacoco-init.gradle`) and prioritisation
- `charts/` — Visualizations (charts `01`–`14`, combined `jabref_audit_charts.pdf`)
- `report/` — Report assets: PDF stylesheet (`report.css`), Mermaid sources and rendered diagrams (`diagrams/`, built by `render_mermaid.py`), contents generator with page numbers (`build_toc.py`), fonts (`fonts/`, SIL OFL)
- `dashboard.html` — Interactive dashboard incl. the Stage 2 Decision Lab
