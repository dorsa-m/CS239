"""Moderate-cost and grid-learner comparisons (Section 6.1, Table 2, Appendix F).

Two cost settings, c2 = 0.30 ("moderate", seed 20261209) and c2 = Ein(4)
("main", seed 20261210), each with 1,000 runs of 20,000 consumers. Five
policies share consumer utilities: MNL with neutral priority, conversion UCB1,
uniform displays, the two-candidate search-aware MLE and the penalized grid MLE.
"""

import json
import math
import time
from pathlib import Path

import numpy as np
from scipy.optimize import brentq

from ..config import SEED_COST_COMPARISON, environment_record
from ..policies import (
    AwareFiniteML,
    ConversionUCB1,
    GridSearchAware,
    InitializationMNL,
    UniformRank,
)
from ..search import GumbelSearchEnvironment, ein
from ..utils import mean_se_record, validate_count, write_csv

COST_CASES = (("moderate", 0.3), ("main", None))  # None means the main cost Ein(4)


def static_comparisons():
    """Exact outcomes behind Table 1 and the purchase-versus-welfare sweep.

    Returns ``(records, threshold, sweep)``: exact statistics at
    c2 in {0, 0.3, Ein(4)}, the c2 at which both displays convert equally,
    and the 501-point sweep of welfare and conversion advantages of AB.
    """
    records = []
    for cost in (0.0, 0.3, ein(4)):
        env = GumbelSearchEnvironment(rank_costs=(0.0, 0.0) if cost == 0 else (0.01, cost))
        for d in (0, 1):
            s = env.exact_statistics(d)
            records.append(
                dict(
                    c1=env.rank_costs[0],
                    c2=cost,
                    display=["AB", "BA"][d],
                    p_A=s["choice_probabilities"][0],
                    p_B=s["choice_probabilities"][1],
                    p_outside=s["choice_probabilities"][2],
                    fitted_gap=s["fitted_mnl_log_gap"],
                    match=s["gross_utility"],
                    cost=s["search_cost"],
                    welfare=s["welfare"],
                    inspect_A=s["inspection_probabilities"][0],
                    inspect_B=s["inspection_probabilities"][1],
                )
            )

    def advantage(c):
        """AB purchase advantage P_BA(outside) - P_AB(outside), for root finding."""
        e = GumbelSearchEnvironment(rank_costs=(0.01, c))
        return e.choice_probabilities(1)[2] - e.choice_probabilities(0)[2]

    threshold = brentq(advantage, 0.1, 0.8, xtol=1e-12)
    sweep = []
    for cost in np.linspace(0.01, 2.5, 501):
        env = GumbelSearchEnvironment(rank_costs=(0.01, float(cost)))
        ab, ba = [env.exact_statistics(d) for d in (0, 1)]
        sweep.append(
            dict(
                c2=cost,
                welfare_advantage_AB=ab["welfare"] - ba["welfare"],
                conversion_advantage_AB=ba["choice_probabilities"][2]
                - ab["choice_probabilities"][2],
            )
        )
    return records, threshold, sweep


def validate_grid(policy, cost):
    """Check cached grid likelihoods against quadrature and a direct objective loop."""
    checks = []
    targets = [(-3.0, -3.0), (4.0, 4.0), (1.4, 0.0), (0.0, 1.4), (-1.2, 2.3)]
    for a, b in targets:
        k = int(np.argmin(((policy.theta - [a, b]) ** 2).sum(axis=1)))
        e = GumbelSearchEnvironment(weights=(math.exp(a), math.exp(b), 1), rank_costs=(0.01, cost))
        for d in (0, 1):
            q = e.quadrature_statistics(d)
            error = float(np.max(np.abs(q["choice_probabilities"] - policy.probabilities[k, d])))
            if error > 1e-10 or abs(q["welfare"] - policy.welfare[k, d]) > 1e-9:
                raise AssertionError("Grid likelihood disagrees with quadrature")
            checks.append(dict(theta=[a, b], display=d, probability_max_abs_error=error))
    # Independent, unvectorized objective on a few nontrivial count histories.
    test = np.array([[0, 0, 0, 1, 1, 2], [25, 0, 5, 3, 8, 7], [13, 5, 9, 4, 1, 8]])
    fast = test @ policy.logp - policy.penalty
    slow = np.array(
        [
            [
                sum(
                    test[r, d * 3 + j] * policy.logp[d * 3 + j, k]
                    for d in (0, 1)
                    for j in (0, 1, 2)
                )
                - policy.penalty[k]
                for k in range(len(policy.theta))
            ]
            for r in range(len(test))
        ]
    )
    np.testing.assert_allclose(fast, slow, atol=1e-10, rtol=1e-12)
    np.testing.assert_array_equal(np.argmax(fast, axis=1), np.argmax(slow, axis=1))
    return checks


def run_cost_comparisons(output_dir, runs=1000, horizon=20000, seed=SEED_COST_COMPARISON):
    """Run both cost settings with all five policies and save Table 2 inputs.

    Outputs in ``output_dir``: ``summary.csv`` (Table 2), ``seed_results.csv``,
    ``checkpoints.csv``, ``static_outcomes.csv``, ``conversion_cost_sweep.csv``
    and ``configuration.json``.
    """
    validate_count("horizon", horizon, 2)
    validate_count("runs", runs, 2)
    validate_count("seed", seed, 0)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    static, threshold, sweep = static_comparisons()
    write_csv(output_dir / "static_outcomes.csv", static)
    write_csv(output_dir / "conversion_cost_sweep.csv", sweep)
    records, run_records, tracks, validation = [], [], [], []
    configs = []
    for ci, (case, cost) in enumerate(COST_CASES):
        cost = ein(4) if cost is None else cost
        case_start = time.perf_counter()
        env = GumbelSearchEnvironment(rank_costs=(0.01, cost))
        mirror = GumbelSearchEnvironment(weights=(1, 4, 1), rank_costs=(0.01, cost))
        exact = [env.exact_statistics(d) for d in (0, 1)]
        gap = exact[0]["welfare"] - exact[1]["welfare"]
        # Streams: consumers, neutral priorities, uniform displays.
        rngs = [np.random.default_rng(s) for s in np.random.SeedSequence(seed + ci).spawn(3)]
        grid = GridSearchAware(runs, cost)
        validation.append(dict(case=case, quadrature=validate_grid(grid, cost)))
        policies = [
            InitializationMNL(runs, "neutral", rngs[1]),
            ConversionUCB1(runs),
            UniformRank(runs, rngs[2]),
            AwareFiniteML(runs, [env, mirror]),
            grid,
        ]
        counts = {p.name: np.zeros(runs, dtype=int) for p in policies}  # BA rounds
        tail = {p.name: np.zeros(runs, dtype=int) for p in policies}  # BA rounds in last 10%
        rows = np.arange(runs)
        checkpoint = set(np.unique(np.rint(np.geomspace(1, horizon, 100)).astype(int)))
        for t in range(1, horizon + 1):
            utilities = rngs[0].gumbel(loc=np.log(env.weights), size=(runs, 3))
            outcomes = np.stack(
                [env.simulate_outcomes(np.full(runs, d), utilities)["choice"] for d in (0, 1)]
            )
            for p in policies:
                d = p.select(t)
                y = outcomes[d, rows]
                counts[p.name] += d
                if t > horizon * 9 // 10:
                    tail[p.name] += d
                p.update(y, d)
                if t in checkpoint:
                    tracks.append(
                        dict(
                            case=case,
                            c2=cost,
                            policy=p.name,
                            t=t,
                            **mean_se_record(gap * counts[p.name]),
                        )
                    )
            if t % 5000 == 0:
                print(
                    json.dumps(
                        {
                            "case": case,
                            "round": t,
                            "seconds": round(time.perf_counter() - case_start, 1),
                        }
                    ),
                    flush=True,
                )
        # Final parameter report uses all observations; decisions above are unchanged.
        grid.refit(horizon)
        theta = grid.theta[grid.chosen]
        for p in policies:
            regret = gap * counts[p.name]
            ends_wrong = tail[p.name] > (horizon - horizon * 9 // 10) / 2
            if p is grid:
                wrong_parameter = theta[:, 0] < theta[:, 1]
            elif isinstance(p, AwareFiniteML):
                wrong_parameter = p.estimated_log_gap() < 0
            elif isinstance(p, InitializationMNL):
                wrong_parameter = p.counts[:, 0] < p.counts[:, 1]
            else:
                wrong_parameter = None  # UCB1 and uniform estimate no preferences
            regret_stats, ends_stats = mean_se_record(regret), mean_se_record(ends_wrong)
            summary = dict(
                case=case,
                c2=cost,
                policy=p.name,
                runs=runs,
                horizon=horizon,
                regret_mean=regret_stats["mean"],
                regret_se=regret_stats["se"],
                ends_wrong_mean=ends_stats["mean"],
                ends_wrong_se=ends_stats["se"],
                wrong_estimated_order=(
                    float(np.mean(wrong_parameter)) if wrong_parameter is not None else ""
                ),
                theta_A_mean=mean_se_record(theta[:, 0])["mean"] if p is grid else "",
                theta_A_se=mean_se_record(theta[:, 0])["se"] if p is grid else "",
                theta_B_mean=mean_se_record(theta[:, 1])["mean"] if p is grid else "",
                theta_B_se=mean_se_record(theta[:, 1])["se"] if p is grid else "",
            )
            records.append(summary)
            for r in range(runs):
                run_records.append(
                    dict(
                        case=case,
                        policy=p.name,
                        run=r,
                        regret=float(regret[r]),
                        wrong_rounds=int(counts[p.name][r]),
                        tail_wrong_rounds=int(tail[p.name][r]),
                        ends_wrong=int(ends_wrong[r]),
                        wrong_estimated_order=(
                            int(wrong_parameter[r]) if wrong_parameter is not None else ""
                        ),
                        theta_A=float(theta[r, 0]) if p is grid else "",
                        theta_B=float(theta[r, 1]) if p is grid else "",
                    )
                )
        configs.append(
            dict(
                case=case,
                c2=cost,
                refit_observation_counts=grid.fit_times,
                seconds=time.perf_counter() - case_start,
            )
        )
        # Save after each case so an interrupted run keeps completed results.
        write_csv(output_dir / "summary.csv", records)
        write_csv(output_dir / "seed_results.csv", run_records)
        write_csv(output_dir / "checkpoints.csv", tracks)
        print(
            json.dumps({"case": case, "seconds": round(time.perf_counter() - case_start, 1)}),
            flush=True,
        )
    config = dict(
        master_seed=seed,
        case_seeds=[seed, seed + 1],
        runs=runs,
        horizon=horizon,
        grid={
            "lower": -3.0,
            "upper": 4.0,
            "step": 0.1,
            "penalty": "(theta_A^2+theta_B^2)/18",
            "initial_display": "BA",
            "refits": "after each of first 200 observations, then after 5% more observations; terminal estimates refit on all data",
            "parameter_ties": "lexicographic smallest grid pair",
            "display_ties": "BA",
            "interpretation": "bounded grid penalized MLE, not unrestricted continuous MLE",
        },
        learner_feedback="display and final choice only",
        consumer_pairing="same realized utilities across all policies each round within each run",
        ends_wrong="BA shown in more than half of last 10% of rounds; distinct from final estimated preference order",
        conversion_equal_threshold=threshold,
        cases=configs,
        validation=validation,
        versions=environment_record(),
        total_seconds=time.perf_counter() - started,
    )
    (output_dir / "configuration.json").write_text(json.dumps(config, indent=2) + "\n")
    return config
