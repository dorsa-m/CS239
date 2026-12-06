"""Tables 1 and 2 of the paper as CSV (unrounded), Markdown and LaTeX (rounded)."""

from pathlib import Path

from .search import GumbelSearchEnvironment, ein
from .utils import read_csv, write_csv

TABLE_2_POLICIES = (
    ("mnl_neutral_priority", "MNL: neutral priority"),
    ("conversion_ucb1", "Conversion UCB1"),
    ("uniform_rank", "Uniform displays"),
    ("aware_finite_ml", "Search-aware: two candidates"),
    ("search_aware_grid", "Search-aware: penalized grid"),
)


def write_table(path, headers, rows):
    """Write formatted cells to ``path``.md (Markdown) and ``path``.tex (booktabs)."""
    path = Path(path)
    markdown = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    markdown += ["| " + " | ".join(row) + " |" for row in rows]
    path.with_suffix(".md").write_text("\n".join(markdown) + "\n", encoding="utf-8")
    tex = [
        r"\begin{tabular}{" + "l" + "r" * (len(headers) - 1) + "}",
        r"\toprule",
        " & ".join(headers) + r" \\",
        r"\midrule",
    ]
    tex += [" & ".join(row) + r" \\" for row in rows]
    tex += [r"\bottomrule", r"\end{tabular}"]
    path.with_suffix(".tex").write_text("\n".join(tex) + "\n", encoding="utf-8")


def make_table_1(output_dir):
    """Table 1: exact choice probabilities and welfare (deterministic)."""
    output_dir = Path(output_dir)
    exact_rows, display_rows = [], []
    for cost in (0.0, 0.3, ein(4)):
        model = GumbelSearchEnvironment(rank_costs=(0.0, 0.0) if cost == 0 else (0.01, cost))
        for display in [0] if cost == 0 else [0, 1]:
            values = model.exact_statistics(display)
            label = "Either" if cost == 0 else ["AB", "BA"][display]
            probabilities = values["choice_probabilities"]
            exact_rows.append(
                dict(
                    c1=model.rank_costs[0],
                    c2=cost,
                    display=label,
                    p_A=probabilities[0],
                    p_B=probabilities[1],
                    p_outside=probabilities[2],
                    fitted_gap=values["fitted_mnl_log_gap"],
                    match=values["gross_utility"],
                    cost=values["search_cost"],
                    welfare=values["welfare"],
                )
            )
            shares = [
                f"{probability:.3f}" if probability >= 1e-8 else r"$<10^{-8}$"
                for probability in probabilities
            ]
            display_rows.append(
                [f"({model.rank_costs[0]:.2f}, {cost:.2f})", label]
                + shares
                + [f"{values['fitted_mnl_log_gap']:.2f}"]
                + [f"{values[key]:.3f}" for key in ("gross_utility", "search_cost", "welfare")]
            )
    write_csv(output_dir / "table_1.csv", exact_rows)
    headers = ["Costs", "Display", "$P(A)$", "$P(B)$", "$P(0)$", "Fitted gap", "Match", "Cost", "Welfare"]
    write_table(output_dir / "table_1", headers, display_rows)
    return exact_rows


def make_table_2(data_dir, output_dir):
    """Table 2: mean welfare regret (SE) at the main and moderate costs."""
    records = read_csv(Path(data_dir) / "cost_comparison" / "summary.csv")
    lookup = {(row["case"], row["policy"]): row for row in records}
    table_rows, formatted = [], []
    for policy, label in TABLE_2_POLICIES:
        row = {"policy": policy}
        cells = [label]
        for case in ("main", "moderate"):
            values = [float(lookup[case, policy][key]) for key in ("regret_mean", "regret_se")]
            row.update({f"{case}_mean": values[0], f"{case}_se": values[1]})
            mean, error = [f"{value:,.0f}" if value >= 100 else f"{value:.2f}" for value in values]
            cells.append(f"{mean} ({error})")
        table_rows.append(row)
        formatted.append(cells)
    write_csv(Path(output_dir) / "table_2.csv", table_rows)
    write_table(Path(output_dir) / "table_2", ["Policy", "Main cost", "Moderate cost"], formatted)
    return table_rows


def make_tables(data_dir, output_dir):
    """Write both tables into ``output_dir``."""
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    make_table_1(output_dir)
    make_table_2(data_dir, output_dir)
