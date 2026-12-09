"""Stage 3.2 / 3.3 charts: the evidence behind two refactoring proposals, drawn from PROGRESS/stage3/.

11_preferences_injection.png   R1.2: how classes receive preferences per layer, and how many groups a consumer reads
12_git_pull_protocol.png       R2.1: the pull protocol is assembled in three UI places, not in the same order
13_coverage_risk.png           3.3: unit-test coverage of the issue areas and of the code each refactoring changes
14_prioritization_matrix.png   3.3: cost vs. impact, coloured by risk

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
RISK_COLORS = {1: RANK_RAMP[3], 2: RANK_RAMP[1], 3: RANK_RAMP[0]}  # ordinal: light = low risk, dark = high risk
RISK_NAMES = {1: "low", 2: "medium", 3: "high"}


def load() -> dict:
    d = {
        "scope": json.loads((STAGE3_DIR / "refactoring_scope.json").read_text(encoding="utf-8")),
        "steps": pd.read_csv(STAGE3_DIR / "refactoring_git_pull_steps.csv"),
    }
    if (STAGE3_DIR / "prioritization.csv").exists():
        d["prio"] = pd.read_csv(STAGE3_DIR / "prioritization.csv")
        d["prio_json"] = json.loads((STAGE3_DIR / "prioritization.json").read_text(encoding="utf-8"))
    return d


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

    fig.suptitle("Task 3.2 · R1.2: The logic layer already injects settings groups; the GUI passes the whole preferences object around",
                 fontsize=12.5, fontweight="bold", color=INK, y=1.02)
    fig.text(0.5, 0.955, f"Median consumer reads 1 group; {cons['read_0_groups'] + cons['read_1_or_2_groups']} of {cons['files']} read at most 2. "
             "Reads are counted by method name, so the numbers are an upper bound.", ha="center", fontsize=9.5, color=INK2)
    return fig


def coverage_risk(d: dict, panel_b: bool = True) -> plt.Figure:
    pr = d["prio"]
    areas = d["prio_json"]["area_line_coverage"]
    mods = d["prio_json"]["module_line_coverage"]
    if panel_b:
        fig, (a, b) = plt.subplots(1, 2, figsize=(15, 6), gridspec_kw={"width_ratios": [1, 1], "wspace": 0.62})
    else:  # report version: panel A only (panel B repeats the risk column of the ranking table)
        fig, a = plt.subplots(figsize=(9, 3.6))

    # A: coverage of the areas behind the three issues, with the module averages as reference
    names = list(areas.keys())
    vals = [areas[n]["line_coverage"] or 0 for n in names]
    lines = [areas[n]["executable_lines"] for n in names]
    y = range(len(names))
    a.barh(y, vals, color=BLUE, height=0.56, edgecolor="white", linewidth=2)
    for i, (v, n) in enumerate(zip(vals, lines)):
        a.text(v + 0.01, i, f"{v:.0%}  ({n:,} lines)", va="center", fontsize=9.5, color=INK)
    for m, v in mods.items():
        a.axvline(v, color=AXIS, lw=1, ls="--", zorder=0)
        a.text(v, -0.62, f"{m} {v:.0%}", ha="center", va="bottom", fontsize=8.5, color=INK2)
    a.set_yticks(list(y), names)
    a.set_ylim(len(names) - 0.5, -1)
    a.set_xlim(0, 1)
    a.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    a.grid(axis="y", visible=False)
    a.set_axisbelow(True)
    a.set_xlabel("Line coverage by unit tests (JaCoCo)")
    if panel_b:
        a.set_title("A · Coverage of the code behind the three issues\n(dashed: module averages)", loc="left")
    if not panel_b:
        return fig

    # B: coverage of the code each refactoring changes, against the risk thresholds
    sub = pr[pr.touched_line_coverage.notna()].sort_values("touched_line_coverage")
    yb = range(len(sub))
    cols = [RISK_COLORS[int(r)] for r in sub.risk]
    b.barh(yb, sub.touched_line_coverage, color=cols, height=0.56, edgecolor="white", linewidth=2)
    for i, r in enumerate(sub.itertuples()):
        b.text(r.touched_line_coverage + 0.01, i, f"{r.touched_line_coverage:.0%} · risk {RISK_NAMES[int(r.risk)]}", va="center", fontsize=9.5, color=INK)
    for x, lab in ((0.30, "30%"), (0.60, "60%")):
        b.axvline(x, color=AXIS, lw=1, ls="--", zorder=0)
        b.text(x, -0.75, lab, ha="center", fontsize=8.5, color=INK2)
    b.set_yticks(list(yb), [f"{r.id}  {r.short_name}" for r in sub.itertuples()])
    b.set_xlim(0, 1)
    b.set_ylim(len(sub) - 0.5, -1)
    b.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    b.grid(axis="y", visible=False)
    b.set_axisbelow(True)
    b.set_xlabel("Line coverage of the classes the refactoring changes")
    b.set_title("B · Risk: how well the changed code is protected\n(refactorings that change production code)", loc="left")
    fig.suptitle("Task 3.3 · Unit-test coverage decides the risk of each refactoring",
                 fontsize=12.5, fontweight="bold", color=INK, y=1.02)
    fig.text(0.5, 0.955, "Risk rule: high < 30% < medium < 60% <= low; a user-visible behaviour that must be decided raises risk to at least medium. "
             "Unit tests only (no fetcher / database suites).", ha="center", fontsize=9.5, color=INK2)
    return fig


def short_title(s: str, n: int = 46) -> str:
    return s if len(s) <= n else s[: n - 1].rstrip() + "…"


def prioritization_matrix(d: dict) -> plt.Figure:
    pr = d["prio"]
    fig, ax = plt.subplots(figsize=(12, 5.6))
    ax.set_xlim(0.5, 3.5)
    ax.set_ylim(2.5, 6.5)
    # value = technical (how often the code is touched) + business (how much it slows feature delivery), 2-6
    zones = [((0.5, 1.5), (2.5, 6.5), "COST S: QUICK WIN (low risk) or FILL-IN", "#eef6ff"),
             ((1.5, 3.5), (3.5, 6.5), "STRATEGIC (value >= 4)", "#f6f6f6"),
             ((1.5, 3.5), (2.5, 3.5), "LATER", "white")]
    for (x0, x1), (y0, y1), lab, col in zones:
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, color=col, zorder=0, lw=0))
        ax.text(x0 + 0.04, y1 - 0.08, lab, fontsize=9.5, fontweight="bold", color=INK2, va="top", zorder=1)
    ax.axvline(1.5, color=AXIS, lw=1)
    ax.plot([1.5, 3.5], [3.5, 3.5], color=AXIS, lw=1)
    cells = {}
    for r in pr.itertuples():
        cells.setdefault((r.cost, r.value), []).append(r)
    for (cx, cy), items in cells.items():
        n = len(items)
        for k, r in enumerate(sorted(items, key=lambda r: r.priority_rank)):
            dy = (k - (n - 1) / 2) * 0.2
            x, y = cx - 0.42, cy - dy - (0.12 if n == 1 else 0)
            qw = r.quadrant == "Quick win"
            ax.scatter([x], [y], s=330 if qw else 150, marker="*" if qw else "o", color=RISK_COLORS[int(r.risk)],
                       zorder=3, edgecolors="white", linewidths=1.0 if qw else 1.5)
            ax.text(x + 0.07, y, f"{r.id}  {r.short_name}", va="center", fontsize=9.2, color=INK, zorder=4,
                    fontweight="bold" if qw else "normal")
    ax.set_xticks([1, 2, 3], ["S\n<= 5 files, one PR", "M\n6-30 files or cross-module API", "L\n> 30 files, many PRs"])
    ax.set_yticks([3, 4, 5, 6], ["3", "4", "5", "6"])
    ax.set_xlabel("Cost (effort)")
    ax.set_ylabel("Value = technical + business impact\n(how often touched + how much it slows delivery)")
    ax.grid(False)
    handles = [plt.Line2D([], [], marker="o", ls="", markersize=10, color=RISK_COLORS[k]) for k in (1, 2, 3)]
    handles.append(plt.Line2D([], [], marker="*", ls="", markersize=15, color=RISK_COLORS[1]))
    ax.legend(handles, [f"risk {RISK_NAMES[k]}" for k in (1, 2, 3)] + ["quick win (cost S, risk low)"], loc="upper center",
              bbox_to_anchor=(0.5, -0.2), ncol=4)
    fig.suptitle("Task 3.3 · Prioritisation: cost vs. value, coloured by risk (unit-test coverage of the changed code)",
                 fontsize=12.5, fontweight="bold", color=INK, y=0.99)
    fig.text(0.5, 0.935, "Scores follow the written rules in prioritization.py / SUMMARY 3.3. Within a cell, items are ordered by priority rank.",
             ha="center", fontsize=9.5, color=INK2)
    fig.subplots_adjust(top=0.88, bottom=0.22, left=0.12, right=0.98)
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
    fig.suptitle("Task 3.2 · R2.1: The pull protocol is assembled three times in the UI layer, and not in the same order",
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
    ("13_coverage_risk.png", coverage_risk),
    ("14_prioritization_matrix.png", prioritization_matrix),
]


def build_all() -> list[tuple[str, plt.Figure]]:
    style()
    d = load()
    return [(name, fn(d)) for name, fn in FIGURES if "prio" in d or name < "13"]


def build_report_only() -> list[tuple[str, plt.Figure]]:
    """Figures that the report shows in a shorter form than the chart collection."""
    style()
    d = load()
    return [("13_coverage_risk.png", coverage_risk(d, panel_b=False))] if "prio" in d else []


def main() -> None:
    for name, fig in build_all():
        fig.savefig(CHARTS_DIR / name, bbox_inches="tight", facecolor="white")
        plt.close(fig)
        print("Saved", CHARTS_DIR / name)


if __name__ == "__main__":
    main()
