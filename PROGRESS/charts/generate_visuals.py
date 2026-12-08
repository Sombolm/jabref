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

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Patch

import generate_stage2_charts
import generate_stage3_charts

REPO_ROOT = Path(__file__).resolve().parents[2]
STAGE1_DIR = REPO_ROOT / "PROGRESS" / "stage1"
STAGE2_DIR = REPO_ROOT / "PROGRESS" / "stage2"
CHARTS_DIR = Path(__file__).resolve().parent

sns.set_theme(style="whitegrid", context="notebook")
plt.rcParams["figure.dpi"] = 150
plt.rcParams["savefig.dpi"] = 200
plt.rcParams["font.sans-serif"] = ["DejaVu Sans", "Arial", "Segoe UI"]


def short_name(path: str) -> str:
    return Path(path).stem


def make_code_smells_chart(smells_raw: pd.DataFrame, derived: pd.DataFrame | None = None) -> plt.Figure:
    """Left: PMD rules plus the two derived detectors (hatched); right: smell-densest files (PMD only).

    derived has columns Rule, file_path: one row per Shotgun Surgery file / Feature Envy method
    (see PROGRESS/stage1/detect_missing_smells.py)."""
    smells = smells_raw.copy()
    smells["file_path"] = smells["File"].astype(str).str.replace("\\", "/")
    smells["module"] = smells["file_path"].str.extract(r"^(?:.*/)?(jab[a-z-]+)/src/")[0].fillna("other")
    smells["module_grp"] = smells["module"].where(smells["module"].isin(["jablib", "jabgui"]), "other (jabkit/jabls/jabsrv)")

    rule_counts = smells["Rule"].value_counts()
    pivot = pd.crosstab(smells["Rule"], smells["module_grp"]).loc[rule_counts.index[::-1]]
    n_derived = 0
    if derived is not None and not derived.empty:
        d = derived.copy()
        d["module"] = d["file_path"].str.split("/").str[0]
        d["module_grp"] = d["module"].where(d["module"].isin(["jablib", "jabgui"]), "other (jabkit/jabls/jabsrv)")
        d_pivot = pd.crosstab(d["Rule"], d["module_grp"])
        n_derived = len(d_pivot)
        pivot = pd.concat([d_pivot, pivot]).fillna(0)
    cols_order = [c for c in ["jablib", "jabgui", "other (jabkit/jabls/jabsrv)"] if c in pivot.columns]
    pivot = pivot[cols_order]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 7), gridspec_kw={"width_ratios": [1.5, 1.0]})

    pivot.plot(
        kind="barh",
        stacked=True,
        ax=ax1,
        color=["#2b5c8f", "#e07b39", "#6ba368"][: len(cols_order)],
        edgecolor="white",
        linewidth=0.5,
    )
    for i, total in enumerate(pivot.sum(axis=1)):
        ax1.text(total + 12, i, f"{int(total)}", va="center", fontsize=8.5, fontweight="bold")
    for container in ax1.containers:
        for i in range(n_derived):
            container[i].set_hatch("///")
            container[i].set_edgecolor("#333333")
    if n_derived:
        ax1.axhline(n_derived - 0.5, color="#555555", linewidth=0.8, linestyle=":")
    ax1.set_title(
        "Code Smells by Rule & Module (PMD total = 3,007)\nhatched = derived detectors (Shotgun Surgery: files, Feature Envy: methods)",
        fontsize=11,
        fontweight="bold",
    )
    ax1.set_xlabel("Violation Count", fontsize=10)
    ax1.set_ylabel("")
    ax1.set_xlim(0, pivot.sum(axis=1).max() * 1.15)
    # Explicit handles: the default ones copy the first (hatched, derived) bar of each module
    module_colors = ["#2b5c8f", "#e07b39", "#6ba368"][: len(cols_order)]
    handles = [Patch(facecolor=c, edgecolor="white", label=m) for c, m in zip(module_colors, cols_order)]
    ax1.legend(handles=handles, title="Module", loc="center right")

    # Right panel: Top 12 smell-densest files
    top_files = smells.groupby("file_path")["Rule"].count().sort_values(ascending=False).head(12)
    labels = [f"{short_name(p)} ({p.split('/')[-2] if '/' in p else ''})" for p in top_files.index][::-1]
    # Better labels with module prefix
    labels = []
    for p in top_files.index[::-1]:
        mod = "jablib" if p.startswith("jablib/") or "/jablib/" in p else ("jabgui" if p.startswith("jabgui/") or "/jabgui/" in p else "other")
        labels.append(f"[{mod}] {short_name(p)}")
    vals = top_files.values[::-1]
    bars = ax2.barh(labels, vals, color="#b03a2e", alpha=0.88)
    for bar, v in zip(bars, vals):
        ax2.text(v + 1.5, bar.get_y() + bar.get_height() / 2, f"{int(v)}", va="center", fontsize=8.5, fontweight="bold")
    ax2.set_title("Top 12 Files by Total PMD Smell Count", fontsize=11.5, fontweight="bold")
    ax2.set_xlabel("Total Smells in File", fontsize=10)
    ax2.set_xlim(0, max(vals) * 1.15)

    fig.suptitle("JabRef Code Smells Distribution (Production Java Sources)", fontsize=13, fontweight="bold", y=0.99)
    fig.tight_layout()
    return fig


def make_module_health_chart(master: pd.DataFrame) -> plt.Figure:
    df = master[
        master["module"].isin(["jablib", "jabgui", "jabsrv", "jabkit", "jabls"])
        & ~master["file_path"].str.endswith("module-info.java")
        & ~master["file_path"].str.endswith("package-info.java")
    ].copy()

    grp = (
        df.groupby("module", as_index=False)
        .agg(
            files=("file_path", "count"),
            sloc=("scc_sloc", "sum"),
            smells=("pmd_total_smells", "sum"),
            god_classes=("smell_GodClass", "sum"),
            mean_cbo=("ck_primary_cbo", "mean"),
            mean_cog=("pmd_cog_sum", "mean"),
            total_commits=("commits_24m", "sum"),
        )
        .sort_values("sloc", ascending=False)
    )
    grp["smells_per_1k_sloc"] = (grp["smells"] / grp["sloc"]) * 1000.0

    fig, axes = plt.subplots(1, 3, figsize=(14, 5))
    palette = ["#2b5c8f", "#e07b39", "#5c9e58", "#8e44ad", "#16a085"]

    axes[0].bar(grp["module"], grp["sloc"], color=palette)
    for i, v in enumerate(grp["sloc"]):
        axes[0].text(i, v + 2000, f"{int(v):,}", ha="center", fontsize=8.5, fontweight="bold")
    axes[0].set_title("Production SLOC by Module", fontsize=11, fontweight="bold")
    axes[0].set_ylabel("SLOC")
    axes[0].set_ylim(0, grp["sloc"].max() * 1.15)

    axes[1].bar(grp["module"], grp["smells_per_1k_sloc"], color=palette)
    for i, (v, gc) in enumerate(zip(grp["smells_per_1k_sloc"], grp["god_classes"])):
        axes[1].text(i, v + 0.4, f"{v:.1f}\n({int(gc)} God)", ha="center", fontsize=8, fontweight="bold")
    axes[1].set_title("Smell Density (per 1k SLOC) & God Classes", fontsize=11, fontweight="bold")
    axes[1].set_ylabel("PMD Smells / 1,000 SLOC")
    axes[1].set_ylim(0, grp["smells_per_1k_sloc"].max() * 1.25)

    axes[2].bar(grp["module"], grp["mean_cbo"], color=palette)
    for i, v in enumerate(grp["mean_cbo"]):
        axes[2].text(i, v + 0.3, f"{v:.2f}", ha="center", fontsize=8.5, fontweight="bold")
    axes[2].set_title("Mean Coupling Between Objects (CBO)", fontsize=11, fontweight="bold")
    axes[2].set_ylabel("Mean CK CBO")
    axes[2].set_ylim(0, grp["mean_cbo"].max() * 1.2)

    fig.suptitle("JabRef Module-Level Maintainability Comparison (Production Java)", fontsize=13, fontweight="bold")
    fig.tight_layout()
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
    with PdfPages(pdf_path) as pdf:
        for fname, fig in figs:
            out_png = CHARTS_DIR / fname
            fig.savefig(out_png, bbox_inches="tight", facecolor="white")
            pdf.savefig(fig, bbox_inches="tight", facecolor="white")
            plt.close(fig)
            print(f"Saved {out_png}")

    print(f"Saved combined PDF: {pdf_path} ({len(figs)} pages)")


if __name__ == "__main__":
    main()
