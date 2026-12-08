"""Stage 3.2 charts: the evidence behind two refactoring proposals, drawn from PROGRESS/stage3/.

11_preferences_injection.png   R1.2: how classes receive preferences per layer, and how many groups a consumer reads
12_git_pull_protocol.png       R2.1: the pull protocol is assembled in three UI places, not in the same order

Style and palette are shared with generate_stage2_charts.py (validated palette, no dual axes, direct labels).
Run:  .venv/Scripts/python PROGRESS/charts/generate_stage3_charts.py   (also called by generate_visuals.py)
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

from generate_stage2_charts import AXIS, BLUE, CONTEXT, GRID, INK, INK2, ORANGE, RANK_RAMP, style  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[2]
STAGE3_DIR = REPO_ROOT / "PROGRESS" / "stage3"
CHARTS_DIR = REPO_ROOT / "PROGRESS" / "charts"
LIGHT_BLUE = RANK_RAMP[3]


def load() -> dict:
    return {
        "scope": json.loads((STAGE3_DIR / "refactoring_scope.json").read_text(encoding="utf-8")),
        "steps": pd.read_csv(STAGE3_DIR / "refactoring_git_pull_steps.csv"),
    }


def preferences_injection(d: dict) -> plt.Figure:
    p = d["scope"]["issue1_preferences"]
    inj, cons = p["injection_by_layer"], p["consumers"]
    fig, (a, b) = plt.subplots(1, 2, figsize=(15, 5.4), gridspec_kw={"width_ratios": [1.15, 1], "wspace": 0.28})

    # A: per layer, how classes receive preferences (one stacked bar per layer, share of files, counts labelled)
    layers = ["logic", "gui", "other modules"]
    kinds = [("group only", "a settings group (e.g. FilePreferences)", BLUE),
             ("both", "of both kinds (in different methods)", LIGHT_BLUE),
             ("whole object only", "the whole CliPreferences / GuiPreferences", ORANGE)]
    for i, layer in enumerate(layers):
        row = inj[layer]
        total = sum(row.get(k, 0) for k, _, _ in kinds)
        left = 0.0
        for k, _, col in kinds:
            v = row.get(k, 0)
            w = v / total
            a.barh(i, w, left=left, color=col, height=0.56, edgecolor="white", linewidth=2)
            if w > 0.05:
                a.text(left + w / 2, i, f"{v}", ha="center", va="center", color="white" if col != LIGHT_BLUE else INK, fontsize=10, fontweight="bold")
            left += w
        a.text(1.015, i, f"{total} files", va="center", fontsize=9.5, color=INK2)
    a.set_yticks(range(len(layers)), [{"logic": "Logic layer", "gui": "GUI layer"}.get(layer, "Other modules") for layer in layers], fontsize=10.5)
    a.invert_yaxis()
    a.set_xlim(0, 1)
    a.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    a.grid(axis="y", visible=False)
    a.set_axisbelow(True)
    a.set_xlabel("Share of files with a constructor or method parameter of a preferences type")
    a.set_title("A · How classes receive preferences, by layer", loc="left")
    handles = [Rectangle((0, 0), 1, 1, color=c) for _, _, c in kinds]
    a.legend(handles, [f"Parameter is {lab}" for _, lab, _ in kinds], loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=1, fontsize=9)

    # B: how many of the 56 groups each consumer reads
    dist = cons["distribution"]
    xs = list(dist.keys())
    vals = [dist[x] for x in xs]
    cols = [ORANGE if x == "0" else BLUE if x in ("1", "2") else CONTEXT for x in xs]
    bars = b.bar(range(len(xs)), vals, color=cols, width=0.62, edgecolor="white", linewidth=2)
    for r, v in zip(bars, vals):
        b.text(r.get_x() + r.get_width() / 2, v + 1.5, str(v), ha="center", va="bottom", fontsize=10, color=INK)
    b.set_xticks(range(len(xs)), [x if x != "6" else "6+" for x in xs])
    b.set_xlabel(f"Settings groups the class actually reads (of {d['scope']['issue1_preferences']['consumers'].get('groups_offered', 56)})")
    b.set_ylabel("Consumer files")
    b.set_ylim(0, max(vals) * 1.25)
    b.grid(axis="x", visible=False)
    b.set_axisbelow(True)
    b.set_title(f"B · {cons['files']} classes depend on the whole object; most read one group", loc="left")
    b.annotate("reads nothing:\nonly passes it on", xy=(-0.1, vals[0] + 6), xytext=(-0.45, max(vals) * 1.12), fontsize=9, color=INK2,
               arrowprops={"arrowstyle": "-", "color": AXIS, "lw": 1})
    b.annotate("composition roots\n(JabRefGUI, LibraryTab, ...)", xy=(6, vals[-1] + 7), xytext=(4.75, max(vals) * 0.5), fontsize=9, color=INK2,
               arrowprops={"arrowstyle": "-", "color": AXIS, "lw": 1})

    fig.suptitle("R1.2 · The logic layer already injects settings groups; the GUI passes the whole preferences object around",
                 fontsize=12.5, fontweight="bold", color=INK, y=1.02)
    fig.text(0.5, 0.955, f"Median consumer reads 1 group; {cons['read_0_groups'] + cons['read_1_or_2_groups']} of {cons['files']} read at most 2. "
             "Reads are counted by method name, so the numbers are an upper bound.", ha="center", fontsize=9.5, color=INK2)
    return fig


STEP_ORDER = [
    "Fetch and compute the merge plan",
    "Apply automatic changes to the library",
    "Handle conflicts (dialog or skip)",
    "Apply the user's resolutions",
    "Write the .bib file",
    "Create the merge commit",
    "Report the merge result",
    "Push to the remote",
]
SITE_ORDER = ["GitPullAction (manual pull)", "GitAutoSync (sync: pull, then push)", "GitAutoSync (scheduled pull)"]


def git_pull_protocol(d: dict) -> plt.Figure:
    piv = d["steps"].pivot(index="step", columns="call_site", values="order").reindex(index=STEP_ORDER, columns=SITE_ORDER)
    lines = d["steps"].groupby("call_site").starts_at_line.first()
    fig, ax = plt.subplots(figsize=(11.5, 6.2))
    ax.set_xlim(-1.9, len(SITE_ORDER))
    ax.set_ylim(len(STEP_ORDER), -1.2)
    ax.axis("off")
    divergent = {"Apply automatic changes to the library", "Handle conflicts (dialog or skip)"}
    for j, site in enumerate(SITE_ORDER):
        name, _, kind = site.partition(" (")
        ax.text(j + 0.5, -0.85, name, ha="center", va="center", fontsize=10.5, fontweight="bold", color=INK)
        ax.text(j + 0.5, -0.45, f"{kind.rstrip(')')} · line {lines[site]}", ha="center", va="center", fontsize=9, color=INK2)
    for i, step in enumerate(STEP_ORDER):
        ax.add_patch(Rectangle((-1.9, i + 0.04), 1.9 + len(SITE_ORDER), 0.92, color="#f7f7f7" if i % 2 == 0 else "white", lw=0, zorder=0))
        ax.text(-1.84, i + 0.5, step, ha="left", va="center", fontsize=10, color=INK)
        for j, site in enumerate(SITE_ORDER):
            v = piv.loc[step, site]
            if pd.isna(v):
                ax.text(j + 0.5, i + 0.5, "—", ha="center", va="center", fontsize=11, color=CONTEXT)
                continue
            col = ORANGE if step in divergent else BLUE
            ax.scatter([j + 0.5], [i + 0.5], s=620, color=col, zorder=2, linewidths=0)
            ax.text(j + 0.5, i + 0.5, f"{int(v)}", ha="center", va="center", fontsize=10.5, color="white", fontweight="bold", zorder=3)
    ax.plot([-1.9, len(SITE_ORDER)], [-0.15, -0.15], color=GRID, lw=1)
    fig.suptitle("R2.1 · The pull protocol is assembled three times in the UI layer, and not in the same order",
                 fontsize=12.5, fontweight="bold", color=INK, y=0.995)
    fig.text(0.5, 0.935,
             "Numbers give the order in which each flow runs the step (helper methods inlined at their call). Orange: the manual pull applies the\n"
             "automatic changes before asking about conflicts, the automatic flows ask first. Cancelling therefore leaves different library states.",
             ha="center", va="top", fontsize=9.5, color=INK2)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.86, bottom=0.02)
    return fig


FIGURES = [
    ("11_preferences_injection.png", preferences_injection),
    ("12_git_pull_protocol.png", git_pull_protocol),
]


def build_all() -> list[tuple[str, plt.Figure]]:
    style()
    d = load()
    return [(name, fn(d)) for name, fn in FIGURES]


def main() -> None:
    for name, fig in build_all():
        fig.savefig(CHARTS_DIR / name, bbox_inches="tight", facecolor="white")
        plt.close(fig)
        print("Saved", CHARTS_DIR / name)


if __name__ == "__main__":
    main()
