"""Figures 1-3 of the paper, drawn with Matplotlib from saved simulation outputs.

Each function writes a vector PDF and a 300-dpi PNG. Values are identical to
the paper's; typography differs from its TikZ/PGFPlots rendering.
"""

import json
import math
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyBboxPatch

from .search import GumbelSearchEnvironment
from .utils import read_csv

FIGURE_STYLE = {
    "font.family": "DejaVu Sans",
    "font.size": 9,
    "axes.titlesize": 9,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "pdf.fonttype": 42,  # embed TrueType fonts so PDFs stay editable
}
FIGURE_FILES = {
    1: "feedback_loop",
    2: "paper_review_overview",
    3: "many_items",
}


def save_figure(figure, output_dir, name):
    """Save ``name``.pdf and ``name``.png (300 dpi), then free the figure."""
    for extension in ("pdf", "png"):
        figure.savefig(Path(output_dir) / f"{name}.{extension}", dpi=300, bbox_inches="tight")
    plt.close(figure)


def feedback_loop(output_dir):
    """Figure 1: the feedback loop, with choice shares computed from the model."""
    probabilities = GumbelSearchEnvironment().choice_probabilities(1)
    figure, axis = plt.subplots(figsize=(9.4, 2.5))
    axis.set(xlim=(0, 10), ylim=(0, 2.5))
    axis.axis("off")
    ink, accent = "#293745", "#a34a3d"
    labels = [
        "Display BA\nrank costs",
        "Optimal search\nconsideration",
        "Observed\nchoices",
        "MNL fit\nignores display",
        "Sort fitted\nscores",
    ]
    centers = np.linspace(1, 9, 5)
    for index, (center, label) in enumerate(zip(centers, labels)):
        color = ["#edf2f6", "#eef5f1", "#eef5f1", "#faefec", "#faefec"][index]
        axis.add_patch(
            FancyBboxPatch((center - 0.8, 1), 1.6, 0.7, boxstyle="round,pad=.03", ec=ink, fc=color)
        )
        axis.text(center, 1.35, label, ha="center", va="center", fontsize=9, color=ink)
        if index < 4:
            axis.annotate(
                "",
                (center + 1.18, 1.35),
                (center + 0.82, 1.35),
                arrowprops={"arrowstyle": "->", "color": ink},
            )
    axis.text(4, 2.2, "Latent preferences: A > B", ha="center", color="#376783")
    for center in (3, 5):
        axis.annotate(
            "",
            (center, 1.75),
            (4, 2.05),
            arrowprops={"arrowstyle": "->", "linestyle": "--", "color": "#376783"},
        )
    axis.text(3, 0.72, "A rarely inspected", ha="center", color=accent, fontsize=8)
    axis.text(
        5.25,
        0.72,
        f"A: {100 * probabilities[0]:.1f}%; B: {100 * probabilities[1]:.1f}%",
        ha="center",
        color=accent,
        fontsize=8,
    )
    axis.plot([9, 9, 1, 1], [0.97, 0.27, 0.27, 0.85], color=accent, lw=1.2)
    axis.annotate("", (1, 0.97), (1, 0.82), arrowprops={"arrowstyle": "->", "color": accent})
    axis.text(
        5,
        0.27,
        "Fitted scores keep A in the costly second position",
        ha="center",
        va="center",
        color=accent,
        fontsize=9,
        bbox={"fc": "white", "ec": "none", "pad": 3},
    )
    save_figure(figure, output_dir, FIGURE_FILES[1])


def two_item_figure(data_dir, output_dir):
    """Figure 2: (a) cumulative regret with 1.96-SE bands, (b) fitted gap vs c2."""
    data_dir = Path(data_dir)
    records = read_csv(data_dir / "checkpoints.csv")
    sweep = read_csv(data_dir / "cost_sweep.csv")
    summary = json.loads((data_dir / "main_summary.json").read_text())
    horizon = summary["configuration"]["horizon"]
    figure, axes = plt.subplots(1, 2, figsize=(9.4, 3.6), layout="constrained")
    policies = [
        ("mnl_b_priority", "MNL sorter (B priority)", "#b33a32"),
        ("mnl_neutral_priority", "MNL sorter (neutral priority)", "#a96a32"),
        ("conversion_ucb1", "Conversion UCB1", "#287d86"),
        ("aware_finite_ml", "Search-aware MLE", "#36699a"),
        ("oracle", "Oracle", "#39745d"),
    ]
    for policy, label, color in policies:
        rows = [
            row for row in records if row["policy"] == policy and row["metric"] == "pseudo_regret"
        ]
        rounds, means, errors = (
            np.array([float(row[key]) for row in rows]) for key in ("t", "mean", "se")
        )
        axes[0].plot(rounds, means, label=label, color=color, lw=1.5)
        axes[0].fill_between(
            rounds, means - 1.96 * errors, means + 1.96 * errors, color=color, alpha=0.13
        )
    axes[0].set(
        xlim=(0, horizon),
        xlabel="Round",
        ylabel="Net-welfare regret",
        title="(a) Initialization and baselines",
    )
    axes[0].set_xticks([0, horizon / 2, horizon])
    axes[0].legend(loc="upper left", fontsize=7)
    threshold = summary["analytical_comparisons"]["bottom_cost_reversal_threshold"]
    axes[1].axvspan(threshold, 2.5, color="#b33a32", alpha=0.08)
    axes[1].plot(
        [float(row["bottom_cost"]) for row in sweep],
        [float(row["fitted_log_gap_BA"]) for row in sweep],
        color="#b33a32",
        lw=1.5,
        label="Choice-fit gap under BA",
    )
    axes[1].axhline(math.log(4), color="#333333", ls="--", label="True preference gap")
    axes[1].axhline(0, color="#777777", lw=0.7)
    axes[1].axvline(threshold, color="#777777", ls=":")
    axes[1].plot(
        summary["configuration"]["rank_costs"][1],
        summary["exact"]["BA"]["fitted_mnl_log_gap"],
        "o",
        color="#b33a32",
        ms=4,
    )
    axes[1].set(
        xlim=(0.01, 2.5),
        xlabel=r"Lower-position inspection cost $c_2$",
        ylabel="Estimated A - B utility gap",
        title="(b) When preference order reverses",
    )
    axes[1].legend(loc="lower left", fontsize=7)
    for axis in axes:
        axis.grid(alpha=0.15)
    save_figure(figure, output_dir, FIGURE_FILES[2])


def many_item_figure(data_dir, output_dir):
    """Figure 3: (a) static welfare gap by n, (b) average regret R_T/T by n."""
    data_dir = Path(data_dir)
    static = read_csv(data_dir / "static.csv")
    online = read_csv(data_dir / "online.csv")
    sizes = sorted({int(row["n"]) for row in static})
    static_lookup = {(row["family"], int(row["n"])): row for row in static}
    online_lookup = {(row["family"], int(row["n"]), row["policy"]): row for row in online}
    figure, axes = plt.subplots(1, 2, figsize=(9.4, 4), layout="constrained")
    for family, label, color in [
        ("fixed_gap", "Fixed preference gap", "#a34332"),
        ("fixed_share", "Fixed full-information share", "#326993"),
    ]:
        rows = [static_lookup[family, size] for size in sizes]
        axes[0].errorbar(
            sizes,
            [float(row["welfare_gap_mc"]) for row in rows],
            yerr=[1.96 * float(row["welfare_gap_mc_se"]) for row in rows],
            marker="o",
            capsize=2,
            label=label,
            color=color,
        )
    axes[0].set(
        title="(a) Loss from a worse ranking", ylabel="Welfare gap per consumer", ylim=(0, 2.1)
    )
    axes[0].legend(loc="lower left", fontsize=7)
    for policy, label, color in [
        ("mnl_neutral", "Pooled MNL", "#a34332"),
        ("mnl_forced_06", "MNL + 60% randomization", "#986438"),
        ("conversion_ucb1", "Conversion UCB1", "#25858a"),
        ("search_aware_mle", "Search-aware MLE", "#326993"),
    ]:
        rows = [online_lookup["fixed_gap", size, policy] for size in sizes]
        means = np.array([float(row["average_gap"]) for row in rows])
        errors = np.array([float(row["average_gap_se"]) for row in rows])
        axes[1].plot(sizes, means, "o-", label=label, color=color)
        axes[1].fill_between(
            sizes, means - 1.96 * errors, means + 1.96 * errors, color=color, alpha=0.13
        )
    axes[1].axhline(0, color="#666666", ls=":", label="Oracle")
    axes[1].set(
        title="(b) Learning loss: fixed preference gap", ylabel=r"Average welfare regret $R_T^W/T$"
    )
    axes[1].legend(
        loc="upper center", bbox_to_anchor=(0.5, -0.22), ncol=2, fontsize=7, frameon=False
    )
    for axis in axes:
        axis.set_xscale("log", base=2)
        axis.set_xticks(sizes, [str(size) for size in sizes])
        axis.set_xlabel("Number of items n")
        axis.grid(alpha=0.17)
    save_figure(figure, output_dir, FIGURE_FILES[3])


def make_figures(data_dir, output_dir):
    """Draw all three figures from a results folder into ``output_dir``."""
    data_dir, output_dir = Path(data_dir), Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    with plt.rc_context(FIGURE_STYLE):
        feedback_loop(output_dir)
        two_item_figure(data_dir / "two_item", output_dir)
        many_item_figure(data_dir / "many_items", output_dir)
