"""Generate all report charts (PNG) and the combined PDF for the JabRef Maintainability Audit.

Outputs (saved in PROGRESS/charts/):
- 02_code_smell_distribution.png         Stage 1 smell distribution (PMD + derived Shotgun Surgery / Feature Envy)
- 04_module_health_overview.png          Stage 1 module comparison
- 01, 05-10 (Stage 2 decision charts)    produced by generate_stage2_charts.py
- 11-14 (Stage 3.2 refactoring evidence, 3.3 coverage and prioritisation) produced by generate_stage3_charts.py
- jabref_audit_charts.pdf                all of the above, in file-name order
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
import matplotlib.ticker
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.backends.backend_pdf import PdfPages

import generate_stage2_charts
import generate_stage3_charts

REPO_ROOT = Path(__file__).resolve().parents[2]
STAGE1_DIR = REPO_ROOT / "PROGRESS" / "stage1"
STAGE2_DIR = REPO_ROOT / "PROGRESS" / "stage2"
CHARTS_DIR = Path(__file__).resolve().parent
REPORT_DIR = CHARTS_DIR / "report"  # chart variants without title block, used by REPORT.md



def short_name(path: str) -> str:
    return Path(path).stem


S2 = generate_stage2_charts
MODULE_COLORS = {"jablib": S2.BLUE, "jabgui": S2.ORANGE, "other (jabkit, jabls, jabsrv)": S2.AQUA}


def module_of(path: str) -> str:
    m = path.replace("\\", "/").split("/src/")[0].split("/")[-1]
    return m if m in ("jablib", "jabgui") else "other (jabkit, jabls, jabsrv)"


def make_code_smells_chart(smells_raw: pd.DataFrame, derived: pd.DataFrame | None = None) -> plt.Figure:
    """Left: PMD rules plus the two derived detectors (hatched), stacked by module; right: smell-densest files.

    derived has columns Rule, file_path: one row per Shotgun Surgery file / Feature Envy method
    (see PROGRESS/stage1/detect_missing_smells.py)."""
    S2.style()
    smells = smells_raw.copy()
    smells["file_path"] = smells["File"].astype(str).str.replace("\\", "/")
    smells["module_grp"] = smells["file_path"].map(module_of)
    rule_counts = smells["Rule"].value_counts()
    pivot = pd.crosstab(smells["Rule"], smells["module_grp"]).loc[rule_counts.index]
    n_pmd = len(pivot)
    if derived is not None and not derived.empty:
        d = derived.copy()
        d["module_grp"] = d["file_path"].map(module_of)
        pivot = pd.concat([pivot, pd.crosstab(d["Rule"], d["module_grp"])]).fillna(0)
    cols = [c for c in MODULE_COLORS if c in pivot.columns]
    pivot = pivot[cols]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 7.6), gridspec_kw={"width_ratios": [1.45, 1.0], "wspace": 0.55})
    y = np.arange(len(pivot))
    left = np.zeros(len(pivot))
    for c in cols:
        bars = ax1.barh(y, pivot[c].values, left=left, color=MODULE_COLORS[c], height=0.66, edgecolor="white", linewidth=1.2, label=c)
        for i in range(n_pmd, len(pivot)):
            bars[i].set_hatch("////")
        left += pivot[c].values
    for i, total in enumerate(left):
        ax1.text(total + 10, i, f"{int(total):,}", va="center", fontsize=9, color=S2.INK)
    ax1.set_yticks(y, [r.replace("*", "") for r in pivot.index])
    ax1.set_ylim(len(pivot) - 0.4, -0.6)
    ax1.axhline(n_pmd - 0.5, color=S2.AXIS, lw=1, ls="--")
    ax1.text(left.max() * 1.12, n_pmd - 0.35, "derived detectors (1.3a):\nShotgun Surgery = files,\nFeature Envy = methods",
             fontsize=8.5, color=S2.INK2, va="top", ha="right")
    ax1.set_xlim(0, left.max() * 1.14)
    ax1.grid(axis="y", visible=False)
    ax1.set_axisbelow(True)
    ax1.set_xlabel("Findings")
    ax1.set_title(f"A · Findings per rule, stacked by module (PMD: {len(smells):,})", loc="left")
    ax1.legend(loc="lower right", bbox_to_anchor=(1.0, 0.12), title="Module", title_fontsize=9)

    top = smells.groupby("file_path")["Rule"].count().sort_values(ascending=False).head(12)
    yy = np.arange(len(top))
    ax2.barh(yy, top.values, color=[MODULE_COLORS[module_of(f)] for f in top.index], height=0.66, edgecolor="white", linewidth=1.2)
    for i, v in enumerate(top.values):
        ax2.text(v + 1.5, i, f"{int(v)}", va="center", fontsize=9, color=S2.INK)
    ax2.set_yticks(yy, [short_name(f) for f in top.index])
    ax2.set_ylim(len(top) - 0.4, -0.6)
    ax2.set_xlim(0, top.max() * 1.15)
    ax2.grid(axis="y", visible=False)
    ax2.set_axisbelow(True)
    ax2.set_xlabel("PMD findings in the file")
    ax2.set_title("B · The 12 files with the most findings", loc="left")

    fig.suptitle("Task 1.2 · Code smells in production Java code: what PMD finds and where",
                 fontsize=12.5, fontweight="bold", color=S2.INK, y=0.995)
    fig.text(0.5, 0.945, "LawOfDemeter counts static look-ups and call chains, not Feature Envy (1.3a). "
             "Colour = module; the same colours in both panels.", ha="center", fontsize=9.5, color=S2.INK2)
    fig.subplots_adjust(top=0.86)
    return fig


def make_module_health_chart(master: pd.DataFrame) -> plt.Figure:
    S2.style()
    df = master[
        master["module"].isin(["jablib", "jabgui", "jabsrv", "jabkit", "jabls"])
        & ~master["file_path"].str.endswith("module-info.java")
        & ~master["file_path"].str.endswith("package-info.java")
    ].copy()
    grp = (
        df.groupby("module", as_index=False)
        .agg(files=("file_path", "count"), sloc=("scc_sloc", "sum"), smells=("pmd_total_smells", "sum"),
             god_classes=("smell_GodClass", "sum"), mean_cbo=("ck_primary_cbo", "mean"))
        .sort_values("sloc", ascending=False)
    )
    grp["smells_per_1k_sloc"] = grp["smells"] / grp["sloc"] * 1000.0
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.8), gridspec_kw={"wspace": 0.3})
    panels = [
        ("A · Size: production SLOC", "sloc", lambda r: f"{int(r.sloc):,}\n{int(r.files):,} files"),
        ("B · PMD findings per 1,000 SLOC", "smells_per_1k_sloc", lambda r: f"{r.smells_per_1k_sloc:.1f}\n{int(r.god_classes)} God class{'es' if int(r.god_classes) != 1 else ''}"),
        ("C · Mean coupling (CK CBO per class)", "mean_cbo", lambda r: f"{r.mean_cbo:.1f}"),
    ]
    x = np.arange(len(grp))
    for ax, (title, col, label) in zip(axes, panels):
        ax.bar(x, grp[col], color=S2.BLUE, width=0.62, edgecolor="white", linewidth=1.2)
        for i, r in enumerate(grp.itertuples()):
            ax.text(i, getattr(r, col) * 1.02, label(r), ha="center", va="bottom", fontsize=8.5, color=S2.INK)
        ax.set_xticks(x, grp["module"])
        ax.set_ylim(0, grp[col].max() * 1.28)
        ax.grid(axis="x", visible=False)
        ax.set_axisbelow(True)
        ax.set_title(title, loc="left")
        ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    share = (grp.sloc.iloc[0] + grp.sloc.iloc[1]) / grp.sloc.sum()
    fig.suptitle(f"Task 1.1 · Modules compared: jablib and jabgui hold {share:.0%} of the code; GUI classes are the most coupled",
                 fontsize=12.5, fontweight="bold", color=S2.INK, y=1.02)
    return fig


def main() -> None:
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    master = pd.read_csv(STAGE1_DIR / "stage1_master_java_metrics.csv")
    smells_raw = pd.read_csv(STAGE1_DIR / "pmd_smells_main.csv")
    ss = pd.read_csv(STAGE1_DIR / "shotgun_surgery_candidates.csv")
    fe = pd.read_csv(STAGE1_DIR / "feature_envy_candidates.csv")
    derived = pd.concat(
        [
            pd.DataFrame({"Rule": "Shotgun Surgery* (files)", "file_path": ss["file_path"]}),
            pd.DataFrame({"Rule": "Feature Envy* (methods)", "file_path": fe["file_path"]}),
        ]
    )

    # Stage 1 overview charts (this module) + Stage 2 decision charts + Stage 3.2 refactoring evidence charts.
    figs = [
        ("02_code_smell_distribution.png", make_code_smells_chart(smells_raw, derived)),
        ("04_module_health_overview.png", make_module_health_chart(master)),
    ]
    figs += generate_stage2_charts.build_all()
    figs += generate_stage3_charts.build_all()
    order = {name: i for i, name in enumerate(sorted(name for name, _ in figs))}
    figs.sort(key=lambda nf: order[nf[0]])

    pdf_path = CHARTS_DIR / "jabref_audit_charts.pdf"
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    report_only = dict(generate_stage2_charts.build_report_only() + generate_stage3_charts.build_report_only())
    with PdfPages(pdf_path) as pdf:
        for fname, fig in figs:
            out_png = CHARTS_DIR / fname
            fig.savefig(out_png, bbox_inches="tight", facecolor="white")
            pdf.savefig(fig, bbox_inches="tight", facecolor="white")
            save_report_variant(report_only.pop(fname, fig), REPORT_DIR / fname)
            plt.close(fig)
            print(f"Saved {out_png}")

    print(f"Saved combined PDF: {pdf_path} ({len(figs)} pages); report variants in {REPORT_DIR}")


def save_report_variant(fig: plt.Figure, path: Path) -> None:
    """Save the figure for REPORT.md without its title block: the report's caption carries the title, and
    'bbox_inches=tight' then crops the space the title took. Texts below the axes (legends, notes) stay."""
    top = max((ax.get_position().y1 for ax in fig.axes), default=1.0)
    hidden = [fig._suptitle] if fig._suptitle is not None and fig._suptitle.get_visible() else []
    hidden += [t for t in fig.texts if t.get_visible() and t.get_position()[1] > top]
    for t in hidden:
        t.set_visible(False)
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    for t in hidden:
        t.set_visible(True)
    plt.close(fig)


if __name__ == "__main__":
    main()
