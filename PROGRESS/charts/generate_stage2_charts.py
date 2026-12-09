"""Stage 2 decision charts: every figure states the rule it visualises, so the report can show *why* a file,
pair or component was selected, not only *that* it was.

Figures (PROGRESS/charts/):
    01_complexity_vs_change.png          Task 2.1  complexity x change frequency, log axes, complexity thresholds
    05_hotspot_matrix.png                Task 2.1  rank of the leading files in each of the 18 hotspot rankings
    07_coupling_funnel_sensitivity.png   Task 2.2  selection funnel + threshold sensitivity grid
    08_coupling_pairs.png              Task 2.2  >70% co-change pairs with / without static dependency
    09_knowledge_loss.png                Task 2.3  author vs maintainer funnel + code whose only author left
    10_stage3_evidence_matrix.png        Bridge    candidate issue areas x Stage 2 signals

Palette: validated with the dataviz skill validator (light mode). Emphasis = blue #257de0, context = grey,
risk = critical red #dc3c3d (always with a text label), rank classes = one-hue ordinal blue ramp.
Every figure has a table twin in PROGRESS/stage2/*.csv and PROGRESS/SUMMARY.md.
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker  # noqa: E402
import networkx as nx  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch, Rectangle  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[2]
STAGE1_DIR = REPO_ROOT / "PROGRESS" / "stage1"
STAGE2_DIR = REPO_ROOT / "PROGRESS" / "stage2"
CHARTS_DIR = REPO_ROOT / "PROGRESS" / "charts"

INK, INK2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
BLUE, ORANGE, AQUA, CRIT = "#257de0", "#f47230", "#00b894", "#dc3c3d"
CONTEXT = "#bdbdbd"
RANK_RAMP = ["#0e3d7e", "#1b64be", "#338ced", "#84b9f3"]  # top5, top10, top25, other (ordinal, validated)
SEQ = ["#f4f8fe", "#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]


def style() -> None:
    plt.rcParams.update(
        {
            "font.family": ["Segoe UI", "DejaVu Sans", "sans-serif"],
            "font.size": 10,
            "axes.edgecolor": AXIS,
            "axes.labelcolor": INK2,
            "axes.titlecolor": INK,
            "axes.titleweight": "bold",
            "axes.titlesize": 11.5,
            "axes.grid": True,
            "grid.color": GRID,
            "grid.linewidth": 0.8,
            "grid.linestyle": "-",
            "xtick.color": INK2,
            "ytick.color": INK2,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "figure.dpi": 150,
            "savefig.dpi": 200,
            "legend.frameon": False,
        }
    )


def subtitle(fig: plt.Figure, text: str, y: float = 0.935) -> None:
    fig.text(0.5, y, text, ha="center", va="top", fontsize=9.5, color=INK2)


def short(p: str) -> str:
    return Path(p).stem


def load() -> dict:
    return {
        "hs": pd.read_csv(STAGE2_DIR / "stage2_hotspots_all.csv"),
        "variants": pd.read_csv(STAGE2_DIR / "stage2_hotspot_variants.csv"),
        "coupling": pd.read_csv(STAGE2_DIR / "stage2_logical_coupling_gt70.csv"),
        "grid": pd.read_csv(STAGE2_DIR / "stage2_coupling_sensitivity.csv"),
        "kl": pd.read_csv(STAGE2_DIR / "stage2_knowledge_loss_all.csv"),
        "kl_pk": pd.read_csv(STAGE2_DIR / "stage2_knowledge_loss_packages.csv"),
        "kl_dev": pd.read_csv(STAGE2_DIR / "stage2_knowledge_loss_developers.csv"),
        "cand": pd.read_csv(STAGE2_DIR / "stage2_stage3_candidates.csv"),
        "dec": json.loads((STAGE2_DIR / "stage2_decisions.json").read_text(encoding="utf-8")),
    }


# ---------------------------------------------------------------------------------------------------------------
# Task 2.1
# ---------------------------------------------------------------------------------------------------------------
MEASURE_LABEL = {"cyclomatic_sum": "Cyclomatic", "cognitive_sum": "Cognitive", "loc": "LOC"}


def top_hotspots(hs: pd.DataFrame) -> pd.DataFrame:
    return hs[hs["hotspot_top5"]].sort_values(["median_rank", "commits_24m"], ascending=[True, False])


def complexity_vs_change(d: dict) -> plt.Figure:
    """Scatter of all production files: commits in 24 months against the summed cyclomatic complexity, with the
    three complexity thresholds of the 18 rankings and the top hotspots labelled."""
    hs, var = d["hs"], d["variants"]
    thr = var[(var["measure"] == "cyclomatic_sum") & (var["window"] == "commits_24m")].set_index("quantile")["threshold"]
    x, y = hs["commits_24m"], hs["cyclomatic_sum"] + 1
    complex80 = hs["cyclomatic_sum"] > thr[0.8]
    top = top_hotspots(hs)
    fig, ax = plt.subplots(figsize=(12, 6.6))
    rng = np.random.default_rng(7)
    jitter = lambda s: s * np.exp(rng.uniform(-0.06, 0.06, len(s)))  # noqa: E731  (integer commits overlap)
    rest = ~complex80 & ~hs["hotspot_top5"]
    ax.scatter(jitter(x[rest]), y[rest], s=9, color=CONTEXT, alpha=0.55, lw=0, zorder=2, label="Other files")
    sel = complex80 & ~hs["hotspot_top5"]
    ax.scatter(jitter(x[sel]), y[sel], s=16, color="#84b9f3", lw=0, zorder=3, label="Complex files (above the 80% threshold)")
    ax.scatter(top["commits_24m"], top["cyclomatic_sum"] + 1, s=70, color=BLUE, edgecolor="white", lw=1, zorder=5,
               label="Top hotspots (median rank over 18 rankings)")
    for q, ls in ((0.7, (0, (1, 2))), (0.8, (0, (5, 3))), (0.9, (0, (1, 2)))):
        ax.axhline(thr[q] + 1, color=INK2, lw=1, ls=ls, zorder=1)
        ax.text(1.02, thr[q] + 1, f"{int(q * 100)}%: {thr[q]:g}", transform=ax.get_yaxis_transform(), va="center",
                fontsize=8.5, color=INK2)
    ax.text(1.02, thr[0.9] * 1.6, "Complexity threshold\n(quantile: value)", transform=ax.get_yaxis_transform(), va="bottom", fontsize=8.5, color=INK2)
    lines = []
    for i, r in enumerate(top.itertuples()):
        tie = (top["median_rank"] == r.median_rank).sum() > 1
        tag = f"{'=' if tie else ''}{r.hotspot_rank}"
        ax.annotate(tag, (r.commits_24m, r.cyclomatic_sum + 1), xytext=(-9, 0), textcoords="offset points", ha="right",
                    va="center", fontsize=9, fontweight="bold", color=INK,
                    bbox=dict(boxstyle="square,pad=0.08", fc="white", ec="none"), zorder=6)
        lines.append(f"{tag:>3}  {short(r.file_path)}: {r.commits_24m} commits, cyclomatic {r.cyclomatic_sum:g}")
    ax.text(0.6, 0.36, "Top hotspots (position by median rank)\n" + "\n".join(lines), transform=ax.transAxes,
            fontsize=8.8, color=INK, va="top", linespacing=1.5,
            bbox=dict(boxstyle="round,pad=0.5", fc="white", ec=AXIS), zorder=7)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(0.8, x.max() * 1.6)
    ax.set_xlabel("Change frequency: commits touching the file in the last 24 months (log scale)")
    ax.set_ylabel("Cyclomatic complexity, sum over the file's methods + 1 (log scale)")
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:g}"))
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:g}"))
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=3, fontsize=9)
    fig.suptitle("Task 2.1 · Complexity against change frequency of the 2,291 production files", fontsize=12.5,
                 fontweight="bold", color=INK)
    subtitle(fig, "A hotspot is a complex file that changes often: files above a complexity threshold are ranked by commits.", y=0.94)
    fig.subplots_adjust(top=0.88, right=0.88, bottom=0.2)
    return fig


def hotspot_ranking_matrix(d: dict, n: int = 15) -> plt.Figure:
    """Hotspot matrix: rank of the leading files in each of the 18 rankings (3 measures x 3 thresholds x 2 windows)."""
    hs, var = d["hs"], d["variants"]
    rows = hs.sort_values(["median_rank", "rankings_in_top5", "commits_24m"], ascending=[True, False, False]).head(n)
    order = [(m, w, q) for m in MEASURE_LABEL for w in ("commits_24m", "commits_12m") for q in (0.7, 0.8, 0.9)]
    cols = [f"rank_{m}_q{int(q * 100)}_{w.split('_')[1]}" for m, w, q in order]
    fig, ax = plt.subplots(figsize=(13, 0.42 * n + 2.2))
    ax.set_xlim(-0.1, len(cols) + 2.6)
    ax.set_ylim(n, -1.6)
    ax.axis("off")

    def color(r: float) -> tuple[str, str]:
        if np.isnan(r):
            return "#f3f3f3", INK2
        if r <= 5:
            return RANK_RAMP[0], "white"
        if r <= 10:
            return RANK_RAMP[2], "white"
        if r <= 25:
            return "#cce3fd", INK
        return "#f4f8fe", INK

    for j, (m, w, q) in enumerate(order):
        ax.text(j + 0.5, -0.35, f"{int(q * 100)}%", ha="center", va="center", fontsize=8.2, color=INK2)
    for k, m in enumerate(MEASURE_LABEL):
        for wi, w in enumerate(("24 months", "12 months")):
            c0 = k * 6 + wi * 3
            ax.text(c0 + 1.5, -0.85, w, ha="center", va="center", fontsize=8.6, color=INK)
        ax.text(k * 6 + 3, -1.35, f"Complexity = {MEASURE_LABEL[m]}{' sum' if m != 'loc' else ''}", ha="center",
                va="center", fontsize=9.2, fontweight="bold", color=INK)
        if k:
            ax.plot([k * 6, k * 6], [-1.1, n], color=AXIS, lw=1)
    for i, r in enumerate(rows.itertuples()):
        ax.text(-0.15, i + 0.5, short(r.file_path), ha="right", va="center", fontsize=9.2, color=INK)
        for j, c in enumerate(cols):
            v = getattr(r, c)
            bg, fg = color(v)
            ax.add_patch(Rectangle((j + 0.05, i + 0.08), 0.9, 0.84, color=bg, lw=0))
            ax.text(j + 0.5, i + 0.5, "–" if np.isnan(v) else f"{int(v)}", ha="center", va="center", fontsize=8.4, color=fg)
        med = f"{r.median_rank:g}".replace("inf", "–")
        span = f"{r.best_rank:g} / –" if np.isinf(r.worst_rank) else f"{r.best_rank:g}–{r.worst_rank:g}"
        ax.text(len(cols) + 0.8, i + 0.5, med, ha="center", va="center", fontsize=9.2, fontweight="bold", color=INK)
        ax.text(len(cols) + 2.0, i + 0.5, span, ha="center", va="center", fontsize=8.8, color=INK2)
    ax.text(len(cols) + 0.8, -0.6, "Median\nrank", ha="center", va="center", fontsize=8.8, fontweight="bold", color=INK)
    ax.text(len(cols) + 2.0, -0.6, "Best–\nworst", ha="center", va="center", fontsize=8.8, fontweight="bold", color=INK)
    cut = int((rows["hotspot_top5"]).sum())
    ax.plot([-3.2, len(cols) + 2.6], [cut, cut], color=INK, lw=1.2, clip_on=False)
    ax.text(-3.2, cut - 0.06, "top 5 (tie for 5th)", ha="left", va="bottom", fontsize=8.2, color=INK)
    handles = [Patch(color=RANK_RAMP[0], label="rank 1–5"), Patch(color=RANK_RAMP[2], label="6–10"),
               Patch(color="#cce3fd", label="11–25"), Patch(color="#f4f8fe", label="> 25"),
               Patch(color="#f3f3f3", label="– below the complexity threshold")]
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.45, 0.0), ncol=5, fontsize=8.6)
    fig.suptitle("Task 2.1 · Hotspot matrix: rank of each file in the 18 rankings", fontsize=12.5, fontweight="bold", color=INK)
    subtitle(fig, "Column = complexity measure × commit window × complexity threshold (quantile of production files).", y=0.95)
    fig.subplots_adjust(left=0.17, right=0.99, top=0.9, bottom=0.08)
    return fig

# ---------------------------------------------------------------------------------------------------------------
# Task 2.2
# ---------------------------------------------------------------------------------------------------------------
def coupling_funnel_sensitivity(d: dict) -> plt.Figure:
    dec = d["dec"]["task_2_2"]
    p = d["dec"]["params"]
    funnel = dec["funnel"]
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(16, 6.2), gridspec_kw={"width_ratios": [1.25, 1]})
    labels = [f["step"] for f in funnel][::-1]
    vals = [f["pairs"] for f in funnel][::-1]
    colors = [RANK_RAMP[0]] + [BLUE] * (len(vals) - 1)
    ax.barh(range(len(vals)), vals, color=colors, height=0.6)
    ax.set_axisbelow(True)
    ax.set_xscale("log")
    ax.set_xlim(1, max(vals) * 30)
    ax.set_yticks(range(len(vals)))
    ax.set_yticklabels([f"{i}. {l}" for i, l in zip(range(len(vals), 0, -1), labels)], fontsize=9.2)
    for i, v in enumerate(vals):
        ax.text(v * 1.15, i, f"{v:,}", va="center", fontsize=10, color=INK, fontweight="bold")
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("File pairs (log scale)")
    ws = dec["why_support_filter"]
    ax.set_title("Selection funnel: from co-changed pairs to hidden coupling", loc="left", fontsize=10.5)
    ax.text(0.0, -0.2, f"Why support >= {p['coupling_min_shared']}: {ws['pairs_conf_gt70_with_lt5_shared']:,} pairs reach >70% confidence with fewer shared commits, "
            f"{ws['of_which_one_or_two_shared']:,} of them\nwith only 1-2 (two files created in the same commit already score 100%). "
            f"Removed later: {dec['excluded_test_pairs']} test pairs, {dec['excluded_manifest_pairs']} manifest pairs, "
            f"{len(dec['excluded_with_direct_dependency'])} pairs with a direct dependency.",
            transform=ax.transAxes, fontsize=8.6, color=INK2, va="top")

    g = d["grid"].pivot(index="min_shared", columns="min_confidence", values="pairs_without_direct_dep")
    vmax = g.values.max()
    ax2.set_xlim(0, g.shape[1])
    ax2.set_ylim(g.shape[0], 0)
    ax2.axis("off")
    for j, c in enumerate(g.columns):
        ax2.text(j + 0.5, -0.25, f"> {int(c * 100)}%", ha="center", fontsize=9.5, color=INK, fontweight="bold")
    for i, s in enumerate(g.index):
        ax2.text(-0.1, i + 0.5, f">= {s} shared", ha="right", va="center", fontsize=9.5, color=INK, fontweight="bold")
        for j, c in enumerate(g.columns):
            v = g.loc[s, c]
            k = 0 if v == 0 else min(1 + int(np.log1p(v) / np.log1p(vmax) * (len(SEQ) - 2)), len(SEQ) - 1)
            ax2.add_patch(Rectangle((j + 0.04, i + 0.06), 0.92, 0.88, color=SEQ[k], lw=0))
            ax2.text(j + 0.5, i + 0.5, f"{v}", ha="center", va="center", fontsize=10.5, color="white" if k >= 4 else INK)
    si = list(g.index).index(p["coupling_min_shared"])
    cj = list(g.columns).index(p["coupling_min_confidence"])
    ax2.add_patch(Rectangle((cj, si), 1, 1, fill=False, ec=CRIT, lw=2.4))
    ax2.text(g.shape[1] / 2, -0.75, "Sensitivity: hidden-coupling pairs for each threshold pair", ha="center", fontsize=10.5, fontweight="bold", color=INK)
    ax2.text(g.shape[1] / 2, g.shape[0] + 0.45, "columns = co-change confidence in at least one direction   ·   red box = chosen setting\n"
             "Low support (>= 3) inflates the count with brand-new files; above 80% almost nothing is left.",
             ha="center", va="top", fontsize=8.8, color=INK2)
    fig.suptitle("Task 2.2 · Logical coupling: how the 10 hidden-coupling pairs were selected", fontsize=12.5, fontweight="bold", color=INK)
    fig.tight_layout(rect=(0, 0.02, 1, 0.95))
    return fig


def coupling_pairs(d: dict, hidden_only: bool = False) -> plt.Figure:
    """Dumbbell per pair: confidence in both directions vs the 70% rule; hidden pairs first.
    hidden_only: the report version, which shows the 10 reported pairs only."""
    c = d["coupling"]
    c = c[~c["is_module_info"]].copy()
    c["lo"] = c[["confidence_a_to_b", "confidence_b_to_a"]].min(axis=1)
    c["hi"] = c[["confidence_a_to_b", "confidence_b_to_a"]].max(axis=1)
    c["hidden"] = ~c["has_direct_dep"]
    n_all = len(c)
    if hidden_only:
        c = c[c["hidden"]]
    c = c.sort_values(["hidden", "shared_commits", "hi"], ascending=[False, False, False]).reset_index(drop=True)
    n_hidden = int(c["hidden"].sum())
    rows = []
    for i, r in c.iterrows():
        rows.append(i + (1.2 if not r.hidden else 0))  # gap between the two groups
    fig, ax = plt.subplots(figsize=(15, 0.42 * len(c) + 2.6))
    ax.set_ylim(max(rows) + 0.8, -1.6)
    ax.set_xlim(0, 1.0)
    ax.axvline(0.7, color=CRIT, lw=1.3, zorder=1)
    ax.text(0.705, -1.25, "70% threshold", color=CRIT, fontsize=9, va="center")
    for y, r in zip(rows, c.itertuples()):
        col = BLUE if r.hidden else CONTEXT
        ax.plot([r.lo, r.hi], [y, y], color=col, lw=2, zorder=2, solid_capstyle="round")
        ax.scatter([r.lo], [y], s=45, facecolors="white", edgecolors=col, linewidths=2, zorder=3)
        ax.scatter([r.hi], [y], s=70, c=col, edgecolors="white", linewidths=1.5, zorder=4)
        ma, mb = r.file_a.split("/")[0], r.file_b.split("/")[0]
        mods = ma if ma == mb else f"{ma} ↔ {mb}"
        ax.text(-0.015, y, f"{short(r.file_a)}  ↔  {short(r.file_b)}", ha="right", va="center", fontsize=9.3,
                color=INK, fontweight="bold" if r.hidden else "normal", transform=ax.get_yaxis_transform())
        ax.text(-0.015, y + 0.32, mods, ha="right", va="center", fontsize=7.6, color=INK2 if ma == mb else ORANGE,
                transform=ax.get_yaxis_transform())
        if r.hidden:
            why = f"{r.shared_commits} shared · no direct dependency · indirect: {r.indirect_link}"
        else:
            why = f"{r.shared_commits} shared · direct: " + r.dep_reason.split(";")[0].replace(" (", ", ").rstrip(")")
        ax.text(1.015, y, why, ha="left", va="center", fontsize=8.5, color=INK if r.hidden else INK2, transform=ax.get_yaxis_transform())
    ax.text(-0.015, -0.9, f"HIDDEN COUPLING ({n_hidden} pairs): reported", ha="right", fontsize=9.5, fontweight="bold", color=BLUE,
            transform=ax.get_yaxis_transform())
    if not hidden_only:
        ax.text(-0.015, n_hidden + 0.35, f"EXPLAINED BY A DIRECT DEPENDENCY ({len(c) - n_hidden} pairs): excluded", ha="right",
                fontsize=9.5, fontweight="bold", color=INK2, transform=ax.get_yaxis_transform())
        ax.axhline(n_hidden + 0.1, color=AXIS, lw=0.8)
    ax.set_yticks([])
    ax.grid(axis="y", visible=False)
    ax.spines["left"].set_visible(False)
    ax.set_xticks([0, 0.2, 0.4, 0.6, 0.7, 0.8, 1.0])
    ax.set_xticklabels(["0%", "20%", "40%", "60%", "70%", "80%", "100%"])
    ax.set_xlabel("Co-change confidence = shared commits / commits of the file  (filled dot = stronger direction, hollow = weaker)")
    dec = d["dec"]["task_2_2"]
    fig.suptitle(f"Task 2.2 · All {n_all} production pairs with > 70% co-change (>= 5 shared commits): {n_hidden} have no direct static dependency",
                 fontsize=12.5, fontweight="bold", color=INK)
    fig.text(0.5, 0.945, f"A pair qualifies when either direction exceeds 70%. {dec['cross_module_hidden_pairs']} hidden pairs cross a module "
             "boundary (orange tag). Indirect link = two-hop static path or shared dependency, found in the import graph.",
             ha="center", fontsize=9.3, color=INK2)
    fig.subplots_adjust(left=0.27, right=0.68, top=0.9, bottom=0.09)
    return fig


# ---------------------------------------------------------------------------------------------------------------
# Task 2.3
# ---------------------------------------------------------------------------------------------------------------
def knowledge_loss(d: dict) -> plt.Figure:
    dec = d["dec"]["task_2_3"]
    dev = d["kl_dev"].head(12).iloc[::-1].reset_index(drop=True)
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(14, 5.8), gridspec_kw={"width_ratios": [1, 1.1], "wspace": 0.55})
    fa, fm = dec["funnel_authorship"], dec["funnel_maintenance"]
    rows = [("Production code files", fa[0]["files"], None), ("Complex: a method above 14", fa[1]["files"], None),
            ("Core: more than 22 files\ndepend on it", fa[2]["files"], None),
            ("One person", fa[3]["files"], fm[4]["files"]), ("That person has left", fa[4]["files"], fm[5]["files"])]
    for i, (label, a, mnt) in enumerate(rows):
        if mnt is None:
            ax.barh(i, a, height=0.55, color=CONTEXT)
            ax.text(a * 1.15, i, f"{a:,}", va="center", fontsize=10, fontweight="bold", color=INK)
        else:
            for off, v, col in ((-0.15, a, BLUE), (0.15, mnt, ORANGE)):
                ax.barh(i + off, max(v, 0.001), height=0.28, color=col)
                ax.text(max(v, 0.85) * 1.15, i + off, f"{v}", va="center", fontsize=10, fontweight="bold", color=INK)
    ax.set_xscale("log")
    ax.set_xlim(0.8, 2291 * 12)
    ax.set_ylim(len(rows) - 0.5, -0.5)
    ax.set_yticks(range(len(rows)), [r[0] for r in rows], fontsize=9.2)
    ax.grid(axis="y", visible=False)
    ax.set_axisbelow(True)
    ax.set_xlabel("Production files (log scale)")
    ax.set_title("A · Task 2.3: complex core files with one person", loc="left", fontsize=10.5)
    ax.legend(handles=[Patch(color=BLUE, label="author (whole history, DOA)"),
                       Patch(color=ORANGE, label="maintainer (changes of the last 24 months)")],
              loc="upper center", bbox_to_anchor=(0.4, -0.14), ncol=1, fontsize=8.8)

    ax2.barh(range(len(dev)), dev["loc"], color=CRIT, height=0.62)
    ax2.set_yticks(range(len(dev)), [f"{r.developer} (left {str(r.last_commit)[:4]})" for r in dev.itertuples()], fontsize=9)
    for i, r in dev.iterrows():
        ax2.text(r["loc"] + 150, i, f"{r.files} files · {r.core_files} core · changed by {r.maintainers_24m} people",
                 va="center", fontsize=8.3, color=INK2)
    ax2.set_xlim(0, dev["loc"].max() * 1.9)
    ax2.grid(axis="y", visible=False)
    ax2.set_axisbelow(True)
    ax2.set_xlabel("Lines of code whose only author has left")
    o = dec["bus_factor_1_overall"]
    ax2.set_title(f"B · Code whose only author has left: {o['one_author_left']} files, {o['one_author_left_loc_pct']:g}% of the code "
                  "(12 largest authors)", loc="left", fontsize=10.5)
    fig.suptitle("Task 2.3 · Knowledge loss: who knows the code and who maintains it now", fontsize=12.5, fontweight="bold", color=INK)
    subtitle(fig, "Author = Degree of Authorship over the whole history; maintainer = person who changed the file in the last 24 months; "
             "left = no commit in the last year.", y=0.95)
    fig.subplots_adjust(left=0.17, right=0.98, top=0.86, bottom=0.24)
    return fig


# ---------------------------------------------------------------------------------------------------------------
# Bridge
# ---------------------------------------------------------------------------------------------------------------
def evidence_matrix(d: dict) -> plt.Figure:
    cand = d["cand"]
    cols = [
        ("best_median_rank", "Best hotspot\nmedian rank", True), ("distinct_commits_24m", "Commits\n24m", False),
        ("god_classes", "God\nClasses", False), ("long_methods", "Long\nMethods", False),
        ("hidden_coupling_pairs", "Hidden\ncoupling pairs", False), ("files_one_author_left", "Files, one author\nwho has left", False),
        ("tf1_packages_developer_left", "TF-1 packages,\ndeveloper left", False), ("duplicated_lines", "Duplicated\nlines", False),
        ("signals_hit", "Signals\n(of 5)", False),
    ]
    n = len(cand)
    fig, ax = plt.subplots(figsize=(14, 0.5 * n + 2.2))
    ax.set_xlim(0, len(cols))
    ax.set_ylim(n, -1.1)
    ax.axis("off")
    for j, (_, lab, _) in enumerate(cols):
        ax.text(j + 0.5, -0.55, lab, ha="center", va="center", fontsize=8.8, fontweight="bold", color=INK)
    for j, (c, _, invert) in enumerate(cols):
        vals = cand[c].astype(float)
        finite = vals.replace(np.inf, np.nan)
        rank = (-finite if invert else finite).rank(pct=True, method="max")
        for i, v in enumerate(vals):
            if (v == 0 and not invert) or np.isinf(v):
                bg, fg = "#f7f7f7", INK2
            else:
                k = max(min(int(rank.iloc[i] * (len(SEQ) - 1)), len(SEQ) - 1), 1)
                bg, fg = SEQ[k], ("white" if k >= 4 else INK)
            ax.add_patch(Rectangle((j + 0.04, i + 0.06), 0.92, 0.88, color=bg, lw=0))
            txt = "–" if np.isinf(v) else f"{v:,.1f}".rstrip("0").rstrip(".") if invert else f"{int(v):,}"
            ax.text(j + 0.5, i + 0.5, txt, ha="center", va="center", fontsize=9.3, color=fg,
                    fontweight="bold" if c == "signals_hit" else "normal")
    for i, r in enumerate(cand.itertuples()):
        ax.text(-0.08, i + 0.5, f"{r.area}  ({r.files} file{'s' if r.files != 1 else ''}, {r.loc:,} LOC)", ha="right",
                va="center", fontsize=9.3, color=INK)
    fig.suptitle("Stage 2 → 3 · Evidence matrix: candidate areas and the signals of Stage 2", fontsize=12.5,
                 fontweight="bold", color=INK, y=0.99)
    fig.text(0.5, 0.93, "Shading = rank among the areas (darker = stronger; grey = none). Signals: hotspot (top 5) · change "
             "coupling (hidden pair) · design smell (God Class or Long Method) · knowledge loss (TF-1 package, developer left) · duplication.",
             ha="center", fontsize=8.6, color=INK2, va="top")
    fig.subplots_adjust(left=0.27, right=0.99, top=0.86, bottom=0.02)
    return fig


FIGURES = [
    ("01_complexity_vs_change.png", complexity_vs_change),
    ("05_hotspot_matrix.png", hotspot_ranking_matrix),
    ("07_coupling_funnel_sensitivity.png", coupling_funnel_sensitivity),
    ("08_coupling_pairs.png", coupling_pairs),
    ("09_knowledge_loss.png", knowledge_loss),
    ("10_stage3_evidence_matrix.png", evidence_matrix),
]


def build_all() -> list[tuple[str, plt.Figure]]:
    style()
    d = load()
    return [(name, fn(d)) for name, fn in FIGURES]


def build_report_only() -> list[tuple[str, plt.Figure]]:
    """Figures that the report shows in a shorter form than the chart collection."""
    style()
    return [("08_coupling_pairs.png", coupling_pairs(load(), hidden_only=True))]


def main() -> None:
    for name, fig in build_all():
        fig.savefig(CHARTS_DIR / name, bbox_inches="tight", facecolor="white")
        plt.close(fig)
        print("Saved", CHARTS_DIR / name)


if __name__ == "__main__":
    main()
