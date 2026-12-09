"""Stage 2 decision charts: every figure states the rule it visualises, so the report can show *why* a file,
pair or component was selected, not only *that* it was.

Figures (PROGRESS/charts/):
    01_hotspot_matrix.png                Task 2.1  complexity x change frequency, log axes, P90 quadrants
    05_hotspot_robustness.png            Task 2.1  rank of the top candidates under six hotspot definitions
    06_hotspot_profile.png               Task 2.1  percentile profile of the top 10 hotspots + package hotspots
    07_coupling_funnel_sensitivity.png   Task 2.2  selection funnel + threshold sensitivity grid
    08_coupling_pairs.png              Task 2.2  >70% co-change pairs with / without static dependency
    09_knowledge_loss.png                Task 2.3  selection funnel + component Bus Factor map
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
    d = {
        "hs": pd.read_csv(STAGE2_DIR / "stage2_hotspots_all.csv"),
        "robust": pd.read_csv(STAGE2_DIR / "stage2_hotspot_robustness.csv"),
        "pkg": pd.read_csv(STAGE2_DIR / "stage2_package_hotspots.csv"),
        "coupling": pd.read_csv(STAGE2_DIR / "stage2_logical_coupling_gt70.csv"),
        "grid": pd.read_csv(STAGE2_DIR / "stage2_coupling_sensitivity.csv"),
        "kl": pd.read_csv(STAGE2_DIR / "stage2_knowledge_loss_all.csv"),
        "comp": pd.read_csv(STAGE2_DIR / "stage2_component_bus_factor.csv"),
        "cand": pd.read_csv(STAGE2_DIR / "stage2_stage3_candidates.csv"),
        "dec": json.loads((STAGE2_DIR / "stage2_decisions.json").read_text(encoding="utf-8")),
    }
    return d


# ---------------------------------------------------------------------------------------------------------------
# Task 2.1
# ---------------------------------------------------------------------------------------------------------------
def hotspot_matrix(d: dict) -> plt.Figure:
    hs, dec = d["hs"], d["dec"]["task_2_1"]
    thr = dec["quadrant_thresholds"]
    cx, cy = thr["commits_24m_p90"], thr["cognitive_sum_p90"]
    fig, ax = plt.subplots(figsize=(12, 7.6))
    x = hs["commits_24m"]
    y = hs["pmd_cog_sum"] + 1
    top5 = hs.nsmallest(5, "hotspot_rank")
    rest = hs[~hs.index.isin(top5.index)]
    q_hot = rest["quadrant"] == "Hotspot"
    ax.scatter(rest.loc[~q_hot, "commits_24m"], rest.loc[~q_hot, "pmd_cog_sum"] + 1, s=10, c=CONTEXT, alpha=0.55, linewidths=0, zorder=2)
    ax.scatter(rest.loc[q_hot, "commits_24m"], rest.loc[q_hot, "pmd_cog_sum"] + 1, s=16, c="#84b9f3", alpha=0.9, linewidths=0, zorder=3)
    ax.scatter(top5["commits_24m"], top5["pmd_cog_sum"] + 1, s=90, c=BLUE, edgecolors="white", linewidths=2, zorder=5)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.axvline(cx, color=INK2, lw=1, ls=(0, (4, 3)), zorder=1)
    ax.axhline(cy + 1, color=INK2, lw=1, ls=(0, (4, 3)), zorder=1)
    ax.set_xlim(0.8, x.max() * 7.5)
    ax.set_ylim(0.4, y.max() * 2.2)
    counts = dec["quadrant_counts"]
    quad_text = {
        "Hotspot": (x.max() * 7.2, y.max() * 2.0, "right", "top", "HOTSPOT\ncomplex and frequently changed"),
        "Latent debt": (0.9, y.max() * 2.0, "left", "top", "LATENT DEBT\ncomplex but stable"),
        "Churn without complexity": (x.max() * 7.2, 0.45, "right", "bottom", "CHURN WITHOUT COMPLEXITY\nchanged often, simple"),
        "Stable & simple": (0.9, 0.45, "left", "bottom", "STABLE & SIMPLE"),
    }
    for q, (tx, ty, ha, va, label) in quad_text.items():
        ax.text(tx, ty, f"{label}\n{counts.get(q, 0):,} files", ha=ha, va=va, fontsize=9, color=INK if q == "Hotspot" else INK2,
                fontweight="bold" if q == "Hotspot" else "normal", zorder=6)
    # labels in the empty area right of the data, ordered like the points (top to bottom) so leader lines do not cross
    top5 = top5.sort_values("pmd_cog_sum", ascending=False)
    for r, ly in zip(top5.itertuples(), [290, 185, 118, 75, 47]):
        ax.annotate(
            f"#{r.hotspot_rank} {short(r.file_path)}\n{r.commits_24m} commits · Cog {int(r.pmd_cog_sum)} · {int(r.scc_sloc):,} SLOC",
            (r.commits_24m, r.pmd_cog_sum + 1), xytext=(x.max() * 1.45, ly), textcoords="data", fontsize=8.6, color=INK, va="center",
            bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85),
            arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8, shrinkA=0, shrinkB=4, relpos=(0, 0.5)), zorder=7,
        )
    latent = hs[hs["quadrant"] == "Latent debt"].nlargest(3, "pmd_cog_sum")
    for r, ly in zip(latent.itertuples(), [360, 265, 195]):
        ax.annotate(f"{short(r.file_path)} (Cog {int(r.pmd_cog_sum)}, {r.commits_24m} commits)", (r.commits_24m, r.pmd_cog_sum + 1),
                    xytext=(1.0, ly), textcoords="data", fontsize=8, color=INK2, va="center",
                    arrowprops=dict(arrowstyle="-", color=AXIS, lw=0.7, shrinkB=3, relpos=(1, 0.5)))
    ax.set_xlabel("Change frequency: human commits touching the file, last 24 months (log scale)")
    ax.set_ylabel("Cognitive Complexity, sum over methods + 1 (log scale)")
    fig.suptitle(f"Task 2.1 · Hotspot matrix: {len(hs):,} production Java files", fontsize=12.5, fontweight="bold", color=INK, y=0.985)
    subtitle(fig, f"Dashed lines = 90th percentiles (commits >= {cx:g}, Cognitive >= {cy:g}).  Blue = top 5 by hotspot score; "
                  f"light blue = other files in the hotspot quadrant; grey = rest.", y=0.945)
    legend = [
        Line2D([], [], marker="o", ls="", color=BLUE, markersize=8, label="Top 5 hotspots (score M1)"),
        Line2D([], [], marker="o", ls="", color="#84b9f3", markersize=6, label="Other files in hotspot quadrant"),
        Line2D([], [], marker="o", ls="", color=CONTEXT, markersize=6, label="All other files"),
    ]
    ax.legend(handles=legend, loc="lower center", bbox_to_anchor=(0.5, -0.17), ncol=3, fontsize=9)
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    return fig


def rank_color(r: float) -> tuple[str, str]:
    if r <= 5:
        return RANK_RAMP[0], "white"
    if r <= 10:
        return RANK_RAMP[1], "white"
    if r <= 25:
        return RANK_RAMP[2], "white"
    return "#eef3fa", INK


def hotspot_robustness(d: dict) -> plt.Figure:
    rb = d["robust"].sort_values("hotspot_rank").copy()
    methods = d["dec"]["task_2_1"]["methods"]
    keys = list(methods)
    n = len(rb)
    fig, ax = plt.subplots(figsize=(13, 0.42 * n + 2.6))
    ax.set_xlim(0, len(keys) + 1.6)
    ax.set_ylim(n, -0.9)
    ax.axis("off")
    for j, k in enumerate(keys):
        ax.text(j + 0.5, -0.45, k, ha="center", va="center", fontsize=10, fontweight="bold", color=INK)
    ax.text(len(keys) + 0.8, -0.45, "in top 10", ha="center", va="center", fontsize=10, fontweight="bold", color=INK)
    for i, r in enumerate(rb.itertuples()):
        name = f"#{r.hotspot_rank}  {short(r.file_path)}"
        ax.text(-0.08, i + 0.5, name, ha="right", va="center", fontsize=9.5, color=INK, fontweight="bold" if r.hotspot_rank <= 5 else "normal")
        for j, k in enumerate(keys):
            v = getattr(r, f"rank_{k}")
            bg, fg = rank_color(v)
            ax.add_patch(Rectangle((j + 0.04, i + 0.06), 0.92, 0.88, color=bg, lw=0))
            ax.text(j + 0.5, i + 0.5, f"{v}", ha="center", va="center", fontsize=9.5, color=fg)
        k10 = r.methods_in_top10
        ax.text(len(keys) + 0.8, i + 0.5, f"{k10}/6", ha="center", va="center", fontsize=10,
                color=INK if k10 >= 5 else INK2, fontweight="bold" if k10 >= 5 else "normal")
    ax.add_patch(Rectangle((-3.2, 0), len(keys) + 4.8, 5, fill=False, ec=INK, lw=1.2))
    fig.suptitle("Task 2.1 · Are the top 5 hotspots robust to how 'hotspot' is defined?", fontsize=12.5, fontweight="bold", color=INK, y=0.995)
    fig.text(0.5, 0.955, "Rank of each file (1 = most critical) under six definitions. Rows = every file that is in the top 10 of at least one definition.",
             ha="center", fontsize=9.5, color=INK2)
    fig.text(0.02, 0.012, "\n".join(f"{k}: {v.replace('  [primary]', ' (primary)')}" for k, v in methods.items()), fontsize=8.2, color=INK2, va="bottom")
    handles = [Patch(color=RANK_RAMP[0], label="rank 1-5"), Patch(color=RANK_RAMP[1], label="rank 6-10"),
               Patch(color=RANK_RAMP[2], label="rank 11-25"), Patch(color="#eef3fa", label="rank > 25")]
    fig.legend(handles=handles, loc="lower right", ncol=4, fontsize=9, bbox_to_anchor=(0.98, 0.01))
    fig.text(0.98, 0.075, "Decision rule: a top-5 file is robust if it is in the top 10 of >= 5 of the 6 definitions (boxed rows).",
             ha="right", fontsize=9, color=INK)
    fig.subplots_adjust(left=0.24, right=0.98, top=0.93, bottom=0.2)
    return fig


def hotspot_profile(d: dict) -> plt.Figure:
    hs = d["hs"]
    metrics = [
        ("commits_24m", "Commits\n24m"), ("commits_12m", "Commits\n12m"), ("distinct_authors_24m", "Authors\n24m"),
        ("pmd_cog_sum", "Cognitive\nsum"), ("pmd_cog_max", "Cognitive\nmax method"), ("scc_sloc", "SLOC"),
        ("ck_primary_wmc", "WMC"), ("ck_primary_cbo", "CBO"), ("static_fan_in", "Static\nfan-in"), ("pmd_total_smells", "PMD\nsmells"),
    ]
    pct = pd.DataFrame({c: hs[c].rank(pct=True) for c, _ in metrics})
    top = hs.nsmallest(10, "hotspot_rank")
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(16, 6.6), gridspec_kw={"width_ratios": [1.45, 1]})
    ax.set_xlim(0, len(metrics))
    ax.set_ylim(len(top), -0.9)
    ax.axis("off")
    for j, (_, lab) in enumerate(metrics):
        ax.text(j + 0.5, -0.45, lab, ha="center", va="center", fontsize=8.6, color=INK, fontweight="bold")
    for i, (idx, r) in enumerate(top.iterrows()):
        ax.text(-0.08, i + 0.5, f"#{int(r.hotspot_rank)} {short(r.file_path)}", ha="right", va="center", fontsize=9.5, color=INK)
        for j, (c, _) in enumerate(metrics):
            p = pct.loc[idx, c]
            k = 1 if p < 0.5 else 3 if p < 0.75 else 5 if p < 0.9 else 7
            bg = SEQ[k]
            fg = "white" if k >= 4 else INK
            ax.add_patch(Rectangle((j + 0.04, i + 0.06), 0.92, 0.88, color=bg, lw=0))
            v = r[c]
            ax.text(j + 0.5, i + 0.5, "-" if pd.isna(v) else f"{int(v):,}", ha="center", va="center", fontsize=8.8, color=fg)
    ax.set_title("Top 10 hotspots: raw value, shaded by percentile among 2,291 files", loc="left", fontsize=10.5, pad=2)
    handles = [Patch(color=SEQ[i], label=lab) for i, lab in [(1, "below median"), (3, "P50-P75"), (5, "P75-P90"), (7, ">= P90 (top 10%)")]]
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, 0.0), ncol=4, fontsize=8.5)

    pkg = d["pkg"].head(10).iloc[::-1]
    labels = [p.replace("org.jabref.", "") for p in pkg["package"]]
    ax2.barh(labels, pkg["package_score"], color=BLUE, height=0.62)
    ax2.set_axisbelow(True)
    for i, r in enumerate(pkg.itertuples()):
        ax2.text(r.package_score + 1, i, f"{r.distinct_commits_24m} commits · Cog {int(r.cog_sum):,} · {r.files} files", va="center", fontsize=8.4, color=INK2)
    ax2.set_xlim(0, 160)
    ax2.set_xticks([0, 25, 50, 75, 100])
    ax2.set_xlabel("Package hotspot score = pct(Cognitive sum) x pct(distinct commits) x 100")
    ax2.set_title("Package level: top 10 of packages with >= 3 files", loc="left", fontsize=10.5)
    ax2.grid(axis="y", visible=False)
    fig.suptitle("Task 2.1 · What makes the hotspots hot: per-metric profile and package view", fontsize=12.5, fontweight="bold", color=INK)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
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
    comp = d["comp"]
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(17, 9), gridspec_kw={"width_ratios": [1, 1.05], "wspace": 0.95})
    funnel = dec["funnel"]
    labels = [f["step"] for f in funnel][::-1]
    vals = [f["files"] for f in funnel][::-1]
    colors = [CRIT] + [BLUE] * (len(vals) - 1)
    ax.barh(range(len(vals)), vals, color=colors, height=0.6)
    ax.set_axisbelow(True)
    ax.set_xscale("log")
    ax.set_xlim(1, max(vals) * 25)
    ax.set_yticks(range(len(vals)))
    ax.set_yticklabels([f"{i}. {l}" for i, l in zip(range(len(vals), 0, -1), labels)], fontsize=9)
    for i, v in enumerate(vals):
        ax.text(v * 1.15, i, f"{v:,}", va="center", fontsize=10, color=INK, fontweight="bold")
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Production files (log scale)")
    ax.set_title("File level: selection funnel", loc="left", fontsize=10.5)
    names = sorted(f"{short(r['file_path'])} ({r['nb_owner_24m']})" for r in dec["inactive_owner_files"])
    lines = [", ".join(names[i:i + 3]) for i in range(0, len(names), 3)]
    bc = dec["bulk_filter_comparison_with_vs_without"]
    ax.text(0, -0.12, "Step 6 result (owner inactive > 6 months):\n" + "\n".join(lines), transform=ax.transAxes, fontsize=8.6, color=INK, va="top")
    ax.text(0, -0.31, f"Ownership counts non-bulk commits (<= 30 Java files). With bulk commits counted, steps 5-6\n"
            f"would give {bc['confirmed_all_time'][0]} / {bc['owner_inactive'][0]} files: mass refactorings by maintainers dilute the original\n"
            "author's share. The whole-history check (step 5) follows file renames.", transform=ax.transAxes, fontsize=8.4, color=INK2, va="top")

    bf = comp[comp["component_bus_factor"] == 1].sort_values("cog_sum", ascending=True).reset_index(drop=True)
    inact = ~bf["top_author_active_6m"]
    cols = np.where(inact, CRIT, BLUE)
    ax2.barh(range(len(bf)), bf["cog_sum"] + 1, color=cols, height=0.62)
    ax2.set_axisbelow(True)
    ax2.set_xscale("log")
    ax2.set_xlim(1, bf["cog_sum"].max() * 40)
    ax2.set_yticks(range(len(bf)))
    ax2.set_yticklabels([p.replace("org.jabref.", "") for p in bf["package"]], fontsize=8.6)
    for i, r in bf.iterrows():
        ax2.text(r.cog_sum + 1.6, i, f"{r.top_author} {r.top_author_share * 100:.0f}%" + ("  · inactive" if not r.top_author_active_6m else ""),
                 va="center", fontsize=8, color=CRIT if not r.top_author_active_6m else INK2,
                 bbox=dict(boxstyle="square,pad=0.05", fc="white", ec="none"), zorder=4)
    p75 = dec["thresholds"]["component_cognitive_sum_p75"]
    ax2.axvline(p75 + 1, color=INK2, lw=1, ls=(0, (4, 3)), zorder=1)
    ax2.grid(axis="y", visible=False)
    ax2.set_xlabel(f"Cognitive Complexity of the package (sum + 1, log scale); dashed line = complex-component threshold P75 = {p75:g}")
    ax2.set_title(f"Component level: {len(bf)} of {len(comp)} packages have Bus Factor = 1", loc="left", fontsize=10.5)
    handles = [Patch(color=CRIT, label=f"top author inactive > 6 months ({int(inact.sum())})"),
               Patch(color=BLUE, label=f"top author still active ({int((~inact).sum())})")]
    ax2.legend(handles=handles, loc="lower right", fontsize=8.6)
    fig.suptitle("Task 2.3 · Knowledge loss risk: complex code held by one person", fontsize=12.5, fontweight="bold", color=INK)
    fig.text(0.5, 0.935, "Component Bus Factor = smallest number of authors covering >= 50% of the package's non-bulk file changes in 24 months "
             f"(packages with >= {d['dec']['params']['component_min_files']} files, >= {d['dec']['params']['component_min_sloc']} SLOC, "
             f">= {d['dec']['params']['component_min_changes']} changes). Label = top author and their share.", ha="center", fontsize=9, color=INK2)
    fig.subplots_adjust(left=0.2, right=0.93, top=0.88, bottom=0.27)
    return fig


# ---------------------------------------------------------------------------------------------------------------
# Bridge
# ---------------------------------------------------------------------------------------------------------------
def evidence_matrix(d: dict) -> plt.Figure:
    cand = d["cand"]
    cols = [
        ("best_hotspot_rank", "Best\nhotspot rank", True), ("files_in_hotspot_quadrant", "Files in\nhotspot quadr.", False),
        ("distinct_commits_24m", "Commits\n24m", False), ("cog_sum", "Cognitive\nsum", False), ("max_method_cog", "Max method\nCognitive", False),
        ("god_classes", "God\nclasses", False), ("shotgun_surgery_files", "Shotgun\nSurgery files", False),
        ("hidden_coupling_pairs", "Hidden\ncoupling pairs", False), ("knowledge_loss_files", "Bus Factor 1\nfiles (confirmed)", False),
        ("inactive_owner_files", "Inactive-\nowner files", False), ("duplicated_lines", "Duplicated\nlines (CPD)", False),
        ("signals_hit", "Signals\nhit (of 5)", False),
    ]
    n = len(cand)
    fig, ax = plt.subplots(figsize=(16, 0.62 * n + 3))
    ax.set_xlim(0, len(cols))
    ax.set_ylim(n, -1.1)
    ax.axis("off")
    for j, (_, lab, _) in enumerate(cols):
        ax.text(j + 0.5, -0.55, lab, ha="center", va="center", fontsize=8.8, fontweight="bold", color=INK)
    for j, (c, _, invert) in enumerate(cols):
        vals = cand[c].astype(float)
        rank = (-vals if invert else vals).rank(pct=True, method="max")
        for i, v in enumerate(vals):
            if v == 0 and not invert:
                bg, fg = "#f7f7f7", INK2
            else:
                k = min(int(rank.iloc[i] * (len(SEQ) - 1)), len(SEQ) - 1)
                k = max(k, 1)
                bg, fg = SEQ[k], ("white" if k >= 4 else INK)
            ax.add_patch(Rectangle((j + 0.04, i + 0.06), 0.92, 0.88, color=bg, lw=0))
            ax.text(j + 0.5, i + 0.5, f"{int(v):,}", ha="center", va="center", fontsize=9.5, color=fg, fontweight="bold" if c == "signals_hit" else "normal")
    for i, r in enumerate(cand.itertuples()):
        ax.text(-0.08, i + 0.5, f"{r.area}  ({r.files} file{'s' if r.files != 1 else ''}, {r.sloc:,} SLOC)", ha="right", va="center", fontsize=9.5, color=INK)
    fig.suptitle("Stage 2 → 3 · Evidence matrix: which candidate areas are hit by which Stage 2 signals", fontsize=12.5, fontweight="bold", color=INK, y=0.985)
    fig.text(0.5, 0.925, "Cells show raw values, shaded by rank among the areas (darker = stronger signal; 'best hotspot rank': lower = darker; grey = zero).\n"
             "Signals: hotspot (rank <= 10) · change coupling (Shotgun Surgery or hidden pair) · design smell (God class or method Cognitive >= 25) · "
             "knowledge loss (confirmed BF 1 file) · duplication (CPD).", ha="center", fontsize=8.8, color=INK2, va="top")
    fig.subplots_adjust(left=0.24, right=0.99, top=0.87, bottom=0.03)
    return fig


FIGURES = [
    ("01_hotspot_matrix.png", hotspot_matrix),
    ("05_hotspot_robustness.png", hotspot_robustness),
    ("06_hotspot_profile.png", hotspot_profile),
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
