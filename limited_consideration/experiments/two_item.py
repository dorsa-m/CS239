"""Two-item study: tie rules and baselines at the main cost (Section 6, Figure 2).

Full protocol: 1,000 runs of T = 20,000 consumers, master seed 20261207. All
policies face the same latent consumers in each run and round (paired
randomness); each randomized policy has its own random stream. Regret is
evaluated with exact expected welfare, so realized-utility noise does not
enter decision regret. The 501-point cost sweep (Figure 2b) is deterministic.
"""

import json
import math
import time
from pathlib import Path

import numpy as np

from ..config import SEED_TWO_ITEM, environment_record
from ..policies import (
    AwareFiniteML,
    BiasMNLBonus,
    ConversionUCB1,
    ForcedRandomMNL,
    InitializationMNL,
    OracleRank,
    UniformRank,
)
from ..search import GumbelSearchEnvironment, ein, exact_review_quantities
from ..utils import summarize_runs, validate_count, write_csv


def cost_sweep(output_dir, points=501):
    """Solve both displays on c2 in [0.01, 2.5] with c1 = 0.01 (Figure 2b).

    Writes ``cost_sweep.csv`` with fitted MNL gaps, choice shares, welfare and
    search-order information at each grid point and returns the records.
    """
    validate_count("points", points, 2)
    records = []
    for c2 in np.linspace(0.01, 2.5, points):
        env = GumbelSearchEnvironment(rank_costs=(0.01, float(c2)))
        ab, ba = env.exact_statistics(0), env.exact_statistics(1)
        a, b = ba["choice_probabilities"][:2]
        records.append(
            {
                "top_cost": 0.01,
                "bottom_cost": float(c2),
                "true_log_gap": math.log(4),
                "fitted_log_gap_AB": ab["fitted_mnl_log_gap"],
                "fitted_log_gap_BA": ba["fitted_mnl_log_gap"],
                "BA_A_choice": a,
                "BA_B_choice": b,
                "BA_outside_choice": ba["choice_probabilities"][2],
                "AB_A_choice": ab["choice_probabilities"][0],
                "AB_B_choice": ab["choice_probabilities"][1],
                "welfare_AB": ab["welfare"],
                "welfare_BA": ba["welfare"],
                "net_gap_AB_minus_BA": ab["welfare"] - ba["welfare"],
                "gross_gap_AB_minus_BA": ab["gross_utility"] - ba["gross_utility"],
                "excess_search_cost_BA": ba["search_cost"] - ab["search_cost"],
                "BA_B_minus_A_choice_drift": b - a,
                "B_priority_never_leave_BA_probability": max(0.0, 1 - a / b),
                "first_inspected_AB": ab["inspection_order"][0],
                "first_inspected_BA": ba["inspection_order"][0],
            }
        )
    write_csv(Path(output_dir) / "cost_sweep.csv", records)
    return records


def build_policies(seeds, rngs, environment):
    """Construct the ten compared policies; ``rngs`` holds four independent streams."""
    alternative = GumbelSearchEnvironment(weights=(1, 4, 1), rank_costs=environment.rank_costs)
    return [
        InitializationMNL(seeds, "B"),
        InitializationMNL(seeds, "A"),
        InitializationMNL(seeds, "neutral", rngs[0]),
        InitializationMNL(seeds, "coin", rngs[1]),
        BiasMNLBonus(seeds),
        ForcedRandomMNL(seeds, 0.6, rngs[2]),
        ConversionUCB1(seeds),
        UniformRank(seeds, rng=rngs[3]),
        AwareFiniteML(seeds, [environment, alternative]),
        OracleRank(seeds, best_order=0),
    ]


def run_two_item_experiments(
    output_dir, horizon=20000, seeds=1000, seed=SEED_TWO_ITEM, sweep_points=501
):
    """Simulate all ten policies and save per-run metrics and checkpoint summaries.

    Outputs in ``output_dir``: ``checkpoints.csv`` (mean/SE of every metric at
    ~120 log-spaced rounds), ``main_summary.csv`` (final round),
    ``seed_results.csv`` (per run), ``initialization_summary.csv``,
    ``cost_sweep.csv`` and ``main_summary.json`` (configuration, exact values,
    analytical quantities and versions).
    """
    validate_count("horizon", horizon, 2)
    validate_count("seeds", seeds, 1)
    started = time.perf_counter()
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    env = GumbelSearchEnvironment(rank_costs=(0.01, ein(4)))
    exact = [env.exact_statistics(d) for d in (0, 1)]
    analytical = exact_review_quantities(env)
    gaps = {
        "pseudo_regret": exact[0]["welfare"] - exact[1]["welfare"],
        "gross_regret": exact[0]["gross_utility"] - exact[1]["gross_utility"],
        "excess_cost": exact[1]["search_cost"] - exact[0]["search_cost"],
    }
    # Stream 0: consumers; 1-4: neutral priorities, tie coins, forced displays, uniform.
    rngs = [np.random.default_rng(s) for s in np.random.SeedSequence(seed).spawn(5)]
    policies = build_policies(seeds, rngs[1:], env)
    tracks = {
        p.name: {
            k: np.zeros(seeds)
            for k in ("BA", "log_loss", "gross_utility", "search_cost", "forced_rounds")
        }
        for p in policies
    }
    stayed = {p.name: np.ones(seeds, dtype=bool) for p in policies}
    first_orders = {}
    checkpoints = set(np.unique(np.rint(np.geomspace(1, horizon, 120)).astype(int))) | {
        1,
        2,
        horizon,
    }
    records, final_arrays, rows = [], {}, np.arange(seeds)
    disagreements = 0
    for t in range(1, horizon + 1):
        # One consumer per run and round, shared by all policies; outcomes are
        # computed for both displays and each policy reads off its own.
        utilities = rngs[0].gumbel(loc=np.log(env.weights), scale=1, size=(seeds, 3))
        outcomes = [env.simulate_outcomes(np.full(seeds, d), utilities) for d in (0, 1)]
        tables = {key: np.stack([o[key] for o in outcomes]) for key in outcomes[0]}
        b_orders = None
        for policy in policies:
            orders = policy.select(t)
            if policy.name == "mnl_b_priority":
                b_orders = orders.copy()
            elif policy.name == "mnl_ucb_heuristic":
                disagreements += int(np.count_nonzero(orders != b_orders))
            if t == 1:
                first_orders[policy.name] = orders.copy()
            choices = tables["choice"][orders, rows]
            track = tracks[policy.name]
            # Laplace log loss: -log((N_j + 1) / (t + 2)) before the update.
            track["log_loss"] += math.log(t + 2) - np.log(policy.counts[rows, choices] + 1)
            track["gross_utility"] += tables["gross_utility"][orders, rows]
            track["search_cost"] += tables["search_cost"][orders, rows]
            track["BA"] += orders
            if isinstance(policy, ForcedRandomMNL):
                track["forced_rounds"] += policy.last_forced
            stayed[policy.name] &= orders == 1
            policy.update(choices, orders)
            if t in checkpoints:
                # Log likelihood of the best fixed categorical fit in hindsight.
                mle_ll = np.sum(
                    np.where(
                        policy.counts > 0,
                        policy.counts * np.log(np.maximum(policy.counts, 1) / t),
                        0,
                    ),
                    axis=1,
                )
                fitted_gap = np.log((policy.counts[:, 0] + 1) / (policy.counts[:, 1] + 1))
                gap = (
                    policy.estimated_log_gap()
                    if isinstance(policy, AwareFiniteML)
                    else np.full(seeds, math.log(4)) if policy.name == "oracle" else fitted_gap
                )
                metrics = {
                    "pseudo_regret": gaps["pseudo_regret"] * track["BA"],
                    "average_regret": gaps["pseudo_regret"] * track["BA"] / t,
                    "gross_regret": gaps["gross_regret"] * track["BA"],
                    "excess_cost": gaps["excess_cost"] * track["BA"],
                    "prediction_regret": track["log_loss"] + mle_ll,
                    "mean_gross_utility": track["gross_utility"] / t,
                    "mean_search_cost": track["search_cost"] / t,
                    "mean_welfare": (track["gross_utility"] - track["search_cost"]) / t,
                    "share_BA": track["BA"] / t,
                    "mnl_log_gap": fitted_gap,
                    "preference_log_gap": gap,
                    "wrong_preference_fraction": (gap < 0).astype(float),
                    "nonpositive_preference_fraction": (gap <= 0).astype(float),
                    "never_left_BA": stayed[policy.name].astype(float),
                    "terminal_AB": (orders == 0).astype(float),
                    "initial_BA": first_orders[policy.name].astype(float),
                    "forced_random_fraction": track["forced_rounds"] / t,
                }
                for metric, values in metrics.items():
                    records.append(
                        {"policy": policy.name, "t": t, "metric": metric, **summarize_runs(values)}
                    )
                if t == horizon:
                    final_arrays[policy.name] = metrics
    write_csv(output_dir / "checkpoints.csv", records)
    write_csv(output_dir / "main_summary.csv", [r for r in records if r["t"] == horizon])
    seed_records = []
    for policy in policies:
        priority = getattr(policy, "fixed_priority", np.full(seeds, -1))
        for index in range(seeds):
            seed_records.append(
                {
                    "policy": policy.name,
                    "seed_index": index,
                    "fixed_tie_priority": int(priority[index]),
                    **{
                        key: float(values[index])
                        for key, values in final_arrays[policy.name].items()
                    },
                    "choices_A": int(policy.counts[index, 0]),
                    "choices_B": int(policy.counts[index, 1]),
                    "choices_outside": int(policy.counts[index, 2]),
                }
            )
    write_csv(output_dir / "seed_results.csv", seed_records)
    initialization = []
    for name in ("mnl_b_priority", "mnl_a_priority", "mnl_neutral_priority", "mnl_random_ties"):
        metrics = final_arrays[name]
        initialization.append(
            {
                "policy": name,
                **{
                    f"{key}_{stat}": summarize_runs(metrics[key])[stat]
                    for key in (
                        "pseudo_regret",
                        "wrong_preference_fraction",
                        "never_left_BA",
                        "initial_BA",
                        "terminal_AB",
                    )
                    for stat in ("mean", "se")
                },
            }
        )
    write_csv(output_dir / "initialization_summary.csv", initialization)
    cost_sweep(output_dir, sweep_points)
    summary = {
        "configuration": {
            "horizon": horizon,
            "seeds": seeds,
            "master_seed": seed,
            "weights": list(env.weights),
            "rank_costs": list(env.rank_costs),
            "gumbel_scale": 1,
            "feedback": "Display and final choice only. Conversion UCB uses the purchase indicator; only aware finite MLE uses the search model.",
            "neutral_initialization": "Fair priority sampled once per seed, independent of preferences, reused at every count tie.",
            "fresh_tie_initialization": "Fresh independent fair coin at every count tie, including ties after outside choices.",
            "random_streams": "SeedSequence(master_seed).spawn(5): consumers, neutral priorities, fresh tie coins, forced random displays, uniform displays.",
            "conversion_ucb": "Binary purchases; initialize BA then AB; empirical purchase rate + sqrt(2 log(t)/pulls), BA ties.",
            "forced_random_epsilon": 0.6,
            "forced_random_rule": "With probability .6 display a uniform random order; otherwise count-sort with B ties.",
            "score_bonus_status": "Specified heuristic sqrt(2 log(t+1)/(choice_count_j+1)); no published MNL-UCB guarantee.",
            "aware_hypotheses": [[4, 1, 1], [1, 4, 1]],
            "prediction_regret_definition": "Auxiliary Laplace log-loss regret against best fixed categorical/MNL on each policy's choices, not the aware structural likelihood's loss.",
            "preference_metrics": "Structural gap for aware MLE and truth for oracle; auxiliary MNL odds elsewhere. Conversion and uniform do not use that fit for actions.",
            "uncertainty": "Independent Monte Carlo seeds; means, SE, approximate mean +/-1.96 SE intervals and q10/q90 saved.",
            "paired_randomness": "All policies share latent consumers within a seed and round.",
            "cost_sweep": {
                "top_cost": 0.01,
                "bottom_cost_interval": [0.01, 2.5],
                "points": sweep_points,
            },
        },
        "versions": environment_record(),
        "exact": {"AB": exact[0], "BA": exact[1]},
        "analytical_comparisons": analytical,
        "policies": {
            name: {k: summarize_runs(v) for k, v in metrics.items()}
            for name, metrics in final_arrays.items()
        },
        "mnl_B_priority_vs_bonus_rank_disagreements": disagreements,
        "initialization_summary": initialization,
    }
    summary["execution_seconds"] = time.perf_counter() - started
    (output_dir / "main_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    return summary
