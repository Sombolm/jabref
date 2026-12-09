"""Generate all report charts (PNG) and the combined PDF for the JabRef Maintainability Audit.

Outputs (saved in PROGRESS/charts/):
- 02_code_smell_distribution.png         Stage 1 smell distribution (sourced rules, Table 4 of the report)
- 04_module_health_overview.png          Stage 1 module comparison
- 01, 05, 07-10 (Stage 2 charts)            produced by generate_stage2_charts.py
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


SMELL_COLORS = {"Complex method": "#0e3d7e", "Long Method": "#338ced", "God Class": "#f47230", "Duplicated code": "#00b894"}


def smell_data() -> tuple[pd.DataFrame, pd.DataFrame, int]:
    """Smells with sourced rules: complex method (cyclomatic > 14) and Long Method (> 74 LOC), Alves et al. 2010;
    God Class (PMD, Lanza & Marinescu); duplicated code (blocks of >= 6 lines, Heitlager et al. 2007);
    Shotgun Surgery and Feature Envy (HIST, Palomba et al. 2013).
    Returns (per smell and module: instances and affected LOC), (per file: instances by smell), total LOC."""
    units = pd.read_csv(STAGE1_DIR / "units_main.csv")
    units = units[units["end_line"].notna()]
    loc = pd.read_csv(STAGE1_DIR / "file_loc_main.csv")
    master = pd.read_csv(STAGE1_DIR / "stage1_master_java_metrics.csv")
    dup = pd.read_csv(STAGE1_DIR / "sig_duplication_files.csv")
    blocks = pd.read_csv(STAGE1_DIR / "sig_duplication_blocks.csv")
    hist = json.loads((STAGE1_DIR / "hist_smells.json").read_text())
    total = int(loc["loc"].sum())

    cx = units[units["mccabe"] > 14]
    lm = units[units["loc"] > 74]
    gc = master[master["smell_GodClass"] > 0][["file_path", "smell_GodClass"]].merge(loc, on="file_path")  # 2 files hold 2
    # duplicated runs: maximal stretches of consecutive duplicated code lines in a file (windows cover 6 lines)
    runs = []
    for f, g in blocks.groupby("file_path"):
        lines = sorted({i + k for i in g["code_line_index"] for k in range(6)})
        n = 1 + sum(1 for a, b in zip(lines, lines[1:]) if b != a + 1)
        runs.append((f, n))
    runs = pd.DataFrame(runs, columns=["file_path", "instances"])

    rows = []
    def add(name, unit, df, inst, affected):
        for mod, g in df.assign(module=df["file_path"].map(module_of)).groupby("module"):
            rows.append({"smell": name, "unit": unit, "module": mod, "instances": int(g[inst].sum()) if inst else len(g),
                         "loc": int(g[affected].sum())})
    add("Complex method", "methods", cx, None, "loc")
    add("Long Method", "methods", lm, None, "loc")
    add("God Class", "classes", gc, "smell_GodClass", "loc")
    add("Duplicated code", "blocks", dup.merge(runs, on="file_path", how="left").fillna({"instances": 0}), "instances", "duplicated_lines")
    for name, key in (("Shotgun Surgery", "shotgun_surgery_classes"), ("Feature Envy", "feature_envy_methods")):
        rows.append({"smell": name, "unit": "classes" if "Shotgun" in name else "methods", "module": "jablib",
                     "instances": int(hist.get(key, 0)), "loc": 0})
    per_smell = pd.DataFrame(rows)

    per_file = pd.concat([
        cx.assign(smell="Complex method")[["file_path", "smell"]],
        lm.assign(smell="Long Method")[["file_path", "smell"]],
        gc.assign(smell="God Class")[["file_path", "smell"]],
        runs.loc[runs.index.repeat(runs["instances"])].assign(smell="Duplicated code")[["file_path", "smell"]],
    ])
    per_file = pd.crosstab(per_file["file_path"], per_file["smell"])
    return per_smell, per_file, total


def make_code_smells_chart() -> plt.Figure:
    """A: share of the production code each smell affects, stacked by module, with the number of instances;
    B: the 12 files with the most smell instances, stacked by smell."""
    S2.style()
    per_smell, per_file, total = smell_data()
    order = ["Complex method", "Long Method", "God Class", "Duplicated code", "Shotgun Surgery", "Feature Envy"]
    rule = {"Complex method": "cyclomatic > 14", "Long Method": "> 74 lines", "God Class": "PMD GodClass",
            "Duplicated code": ">= 6 identical lines", "Shotgun Surgery": "HIST", "Feature Envy": "HIST"}
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6.2), gridspec_kw={"width_ratios": [1.2, 1.0], "wspace": 0.62})
    y = np.arange(len(order))
    left = np.zeros(len(order))
    for mod, colr in MODULE_COLORS.items():
        vals = np.array([per_smell[(per_smell.smell == s) & (per_smell.module == mod)]["loc"].sum() / total * 100 for s in order])
        ax1.barh(y, vals, left=left, color=colr, height=0.62, edgecolor="white", linewidth=1.2, label=mod)
        left += vals
    for i, s in enumerate(order):
        g = per_smell[per_smell.smell == s]
        n, unit = int(g["instances"].sum()), g["unit"].iloc[0]
        txt = f"{left[i]:.1f}% · {n:,} {unit}" if n else "0 found (see 2.9)"
        ax1.text(left[i] + 0.12, i, txt, va="center", fontsize=9, color=S2.INK2 if not n else S2.INK)
    ax1.set_yticks(y, [f"{s}\n({rule[s]})" for s in order], fontsize=9.2)
    ax1.set_ylim(len(order) - 0.4, -0.6)
    ax1.set_xlim(0, left.max() * 1.55)
    ax1.grid(axis="y", visible=False)
    ax1.set_axisbelow(True)
    ax1.set_xlabel(f"Share of the production code ({total:,} lines) inside the smell")
    ax1.set_title("A · How much code each smell affects", loc="left")
    ax1.legend(loc="lower right", title="Module", title_fontsize=9, fontsize=8.8)

    smells = [s for s in SMELL_COLORS if s in per_file.columns]
    per_file["total"] = per_file[smells].sum(axis=1)
    top = per_file.sort_values("total", ascending=False).head(12)
    yy = np.arange(len(top))
    lft = np.zeros(len(top))
    for s in smells:
        ax2.barh(yy, top[s].values, left=lft, color=SMELL_COLORS[s], height=0.62, edgecolor="white", linewidth=1.2, label=s)
        lft += top[s].values
    for i, v in enumerate(lft):
        ax2.text(v + 0.2, i, f"{int(v)}", va="center", fontsize=9, color=S2.INK)
    ax2.set_yticks(yy, [short_name(f) for f in top.index], fontsize=9.2)
    ax2.set_ylim(len(top) - 0.4, -0.6)
    ax2.set_xlim(0, lft.max() * 1.15)
    ax2.grid(axis="y", visible=False)
    ax2.set_axisbelow(True)
    ax2.set_xlabel("Smell instances in the file")
    ax2.set_title("B · The 12 files with the most smell instances", loc="left")
    ax2.legend(loc="lower right", fontsize=8.8)
    fig.suptitle("Task 1.2 · Code smells in production Java code: how much code they affect and where",
                 fontsize=12.5, fontweight="bold", color=S2.INK, y=0.995)
    fig.text(0.5, 0.945, "Every rule taken from a published study (Table 4). Colour in A = module.", ha="center", fontsize=9.5, color=S2.INK2)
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
    # Stage 1 overview charts (this module) + Stage 2 decision charts + Stage 3.2 refactoring evidence charts.
    figs = [
        ("02_code_smell_distribution.png", make_code_smells_chart()),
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
