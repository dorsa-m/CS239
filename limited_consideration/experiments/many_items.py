"""Many-item extension (Section 6.2, Figure 3, Appendices D-E).

One premium item has weight 4 ("fixed_gap") or 2n ("fixed_share"); the other
n-1 items have weight 1. The first position costs 0.01 and every lower
position Ein(4), so the only effective action is the choice of first item.
Full protocol: n in {2, 4, 8, 16, 32, 64}, 500,000 paired static consumers
and 1,000 online runs of 20,000 rounds per case; master seed 20261208.
"""

import json
import time
from pathlib import Path

import numpy as np

from ..catalog import sample_feedback, simulate_search, symmetric_laws
from ..config import SEED_MANY_ITEMS, environment_record
from ..policies import choose_max, update_structural
from ..search import ein
from ..utils import mean_and_se, validate_count, write_csv

FAMILIES = ("fixed_gap", "fixed_share")
ONLINE_POLICIES = ("mnl_neutral", "mnl_forced_06", "conversion_ucb1", "search_aware_mle", "uniform")


def premium_weight(family, n):
    """Weight of the premium item: 4 (fixed gap) or 2n (fixed 2/3 share)."""
    if family not in FAMILIES:
        raise ValueError(f"Unknown family {family!r}; use one of {FAMILIES}.")
    return 4.0 if family == "fixed_gap" else float(2 * n)


def static_simulation(n, premium, samples, seed, batch_size=25000):
    """Monte Carlo welfare gap from ranking an ordinary item first (Figure 3a).

    Each simulated consumer searches under both displays with the same
    utilities (paired draws), so the SE is that of per-consumer differences.
    The function also checks the simulated gap and choice shares against the
    closed-form laws (6-SE tolerance) and raises if they disagree.
    """
    rng = np.random.default_rng(seed)
    weights = np.r_[premium, np.ones(n - 1)]
    laws = symmetric_laws(n, premium)
    totals = np.zeros((2, 3))
    choice_counts = np.zeros((2, n + 1))
    diff_sum = np.zeros(3)
    diff_squared = np.zeros(3)
    for offset in range(0, samples, batch_size):  # batches bound memory use
        batch = min(batch_size, samples - offset)
        utilities = rng.gumbel(loc=np.log(np.r_[weights, 1.0]), size=(batch, n + 1))
        tie_priorities = rng.random((batch, n))
        outcomes = []
        for top in (0, 1):
            costs = np.full(n, ein(4))
            costs[top] = 0.01
            choices, match, cost = simulate_search(utilities, weights, costs, tie_priorities)
            observed = np.column_stack((match - cost, match, cost))
            totals[top] += observed.sum(axis=0)
            choice_counts[top] += np.bincount(choices, minlength=n + 1)
            outcomes.append(observed)
        diff = outcomes[0] - outcomes[1]
        diff_sum += diff.sum(axis=0)
        diff_squared += (diff**2).sum(axis=0)
    mean = diff_sum / samples
    se = np.sqrt(np.maximum(0, (diff_squared - diff_sum**2 / samples) / (samples - 1)) / samples)
    exact_gap = laws[0]["welfare"] - laws[1]["welfare"]
    if abs(mean[0] - exact_gap) > 6 * se[0] + 1e-8:
        raise AssertionError("Direct welfare simulation disagrees with integrated evaluation")
    for d in (0, 1):
        q = laws[d]["probabilities"]
        tol = 6 * np.sqrt(q * (1 - q) / samples) + 6 / samples
        if np.any(np.abs(choice_counts[d] / samples - q) > tol):
            raise AssertionError("Direct search choices disagree with integrated laws")
    return {
        "n": n,
        "premium_weight": premium,
        "samples": samples,
        "welfare_gap_mc": float(mean[0]),
        "welfare_gap_mc_se": float(se[0]),
        "match_gap_mc": float(mean[1]),
        "match_gap_mc_se": float(se[1]),
        "extra_cost_bad_mc": float(-mean[2]),
        "extra_cost_bad_mc_se": float(se[2]),
        "welfare_good_mc": float(totals[0, 0] / samples),
        "welfare_bad_mc": float(totals[1, 0] / samples),
        "welfare_gap_integrated": exact_gap,
        "conversion_good": float(1 - laws[0]["probabilities"][-1]),
        "conversion_bad": float(1 - laws[1]["probabilities"][-1]),
        "premium_choice_bad": float(laws[1]["probabilities"][0]),
        "top_choice_bad": float(laws[1]["probabilities"][1]),
    }


def run_online(n, premium, horizon, runs, seed, family):
    """Online learning of the first item for five policies plus the oracle.

    Feedback is sampled from the exact final-choice law with uniforms shared
    across policies. Returns ``(summaries, per_run_rows, trajectories)``.
    """
    laws = symmetric_laws(n, premium)
    gap = laws[0]["welfare"] - laws[1]["welfare"]
    if gap < -1e-10 or laws[0]["probabilities"][-1] > laws[1]["probabilities"][-1] + 1e-10:
        raise AssertionError("Check oracle and conversion alignment before using this family")
    feedback_rng, priority_rng, forced_rng, uniform_rng = [
        np.random.default_rng(s) for s in np.random.SeedSequence(seed).spawn(4)
    ]
    priorities = priority_rng.random((runs, n))  # neutral item priorities per run
    initialization = np.argsort(-priorities, axis=1)  # UCB1 initial trial order
    names = list(ONLINE_POLICIES)
    counts = {name: np.zeros((runs, n + 1), dtype=np.int64) for name in names[:2]}
    pulls = np.zeros((runs, n), dtype=np.int64)
    purchases = np.zeros((runs, n), dtype=np.int64)
    likelihood = np.zeros((runs, n))
    wrong = {name: np.zeros(runs, dtype=int) for name in names}  # rounds with wrong top item
    tail = {name: np.zeros(runs, dtype=int) for name in names}  # same, last 20% of rounds
    rows = np.arange(runs)
    tail_start = horizon * 4 // 5
    checkpoints = set(np.unique(np.rint(np.geomspace(1, horizon, 60)).astype(int)))
    trajectories = []
    actions = {}
    for t in range(1, horizon + 1):
        u, v = feedback_rng.random((2, runs))
        actions["mnl_neutral"] = choose_max(counts["mnl_neutral"][:, :n], priorities)
        greedy = choose_max(counts["mnl_forced_06"][:, :n], priorities)
        explore = forced_rng.random(runs) < 0.6
        actions["mnl_forced_06"] = np.where(explore, forced_rng.integers(n, size=runs), greedy)
        actions["conversion_ucb1"] = (
            initialization[:, t - 1]
            if t <= n
            else choose_max(purchases / pulls + np.sqrt(2 * np.log(t) / pulls), priorities)
        )
        actions["search_aware_mle"] = choose_max(likelihood, priorities)
        actions["uniform"] = uniform_rng.integers(n, size=runs)
        for name, a in actions.items():
            y = sample_feedback(a, laws, u, v, n)
            wrong[name] += a != 0
            if t > tail_start:
                tail[name] += a != 0
            if name in counts:
                counts[name][rows, y] += 1
            elif name == "conversion_ucb1":
                pulls[rows, a] += 1
                purchases[rows, a] += y != n
            elif name == "search_aware_mle":
                update_structural(likelihood, a, y, laws)
            if t in checkpoints:
                mean, se = mean_and_se(gap * wrong[name])
                trajectories.append(dict(family=family, n=n, policy=name, t=t, regret=mean, se=se))
    summaries, seed_rows = [], []
    for name in names + ["oracle"]:
        regret = gap * wrong[name] if name != "oracle" else np.zeros(runs)
        late = gap * tail[name] / (horizon - tail_start) if name != "oracle" else np.zeros(runs)
        mean, se = mean_and_se(regret)
        late_mean, late_se = mean_and_se(late)
        if name in counts:
            estimated_wrong = choose_max(counts[name][:, :n], priorities) != 0
        elif name == "search_aware_mle":
            estimated_wrong = choose_max(likelihood, priorities) != 0
        else:
            estimated_wrong = None  # UCB1, uniform and oracle estimate no preferences
        summary = dict(
            family=family,
            n=n,
            premium_weight=premium,
            policy=name,
            horizon=horizon,
            runs=runs,
            regret=mean,
            regret_se=se,
            average_gap=mean / horizon,
            average_gap_se=se / horizon,
            late_gap=late_mean,
            late_gap_se=late_se,
            wrong_estimate_fraction=(
                float(estimated_wrong.mean()) if estimated_wrong is not None else None
            ),
            wrong_estimate_se=(
                mean_and_se(estimated_wrong)[1] if estimated_wrong is not None else None
            ),
        )
        summaries.append(summary)
        for r in range(runs):
            seed_rows.append(
                dict(
                    family=family,
                    n=n,
                    policy=name,
                    run=r,
                    regret=float(regret[r]),
                    late_gap=float(late[r]),
                    wrong_estimate=int(estimated_wrong[r]) if estimated_wrong is not None else "",
                )
            )
    return summaries, seed_rows, trajectories


def run_many_items(
    output_dir,
    sizes=(2, 4, 8, 16, 32, 64),
    horizon=20000,
    runs=1000,
    samples=500000,
    seed=SEED_MANY_ITEMS,
):
    """Run both preference families for every catalog size and save all outputs.

    Case seeds are ``seed + 100000 * family_index + 100 * n`` (static) and the
    same plus one (online). Outputs: ``static.csv``, ``online.csv``,
    ``seed_results.csv``, ``checkpoints.csv`` and ``configuration.json``.
    """
    for key, value, minimum in (
        ("horizon", horizon, 2),
        ("runs", runs, 2),
        ("samples", samples, 2),
        ("seed", seed, 0),
    ):
        validate_count(key, value, minimum)
    if not sizes:
        raise ValueError("Provide at least one catalog size.")
    for n in sizes:
        validate_count("catalog size", n, 2)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    statics, summaries, seeds, trajectories = [], [], [], []
    for fi, family in enumerate(FAMILIES):
        for n in sizes:
            premium = premium_weight(family, n)
            case_seed = seed + 100000 * fi + 100 * n
            s = dict(family=family, **static_simulation(n, premium, samples, case_seed))
            statics.append(s)
            summary, seed_rows, track = run_online(n, premium, horizon, runs, case_seed + 1, family)
            summaries.extend(summary)
            seeds.extend(seed_rows)
            trajectories.extend(track)
            # Save each completed case so an interrupted run retains its results.
            write_csv(output_dir / "static.csv", statics)
            write_csv(output_dir / "online.csv", summaries)
            write_csv(output_dir / "seed_results.csv", seeds)
            write_csv(output_dir / "checkpoints.csv", trajectories)
            print(
                json.dumps(
                    {
                        "family": family,
                        "n": n,
                        "gap": round(s["welfare_gap_mc"], 4),
                        "regret": {r["policy"]: round(r["regret"], 2) for r in summary},
                        "elapsed_seconds": round(time.perf_counter() - started, 1),
                    }
                ),
                flush=True,
            )
    config = {
        "sizes": list(sizes),
        "horizon": horizon,
        "runs": runs,
        "static_samples_per_case": samples,
        "master_seed": seed,
        "case_seed": "seed + 100000*family_index + 100*n; online adds 1",
        "families": {
            "fixed_gap": "one weight 4; n-1 weights 1; outside weight 1",
            "fixed_share": "one weight 2*n; n-1 weights 1; outside weight 1",
        },
        "costs": {"first": 0.01, "every_other_position": ein(4)},
        "consumer_ties": "uniform random among equal reservations, independent of utility draws",
        "learner_ties": "fixed uniform random item priorities per run, shared across policies",
        "feedback": "display and final choice only; UCB uses conversion only",
        "online_sampling": "integrated final-choice laws; common independent uniforms across policies per run and round",
        "static_sampling": "direct optimal search on paired Gumbel utility draws; independent from online feedback",
        "regret": "expected welfare of best display minus that of selected display, accumulated; no realized welfare learner feedback",
        "effective_actions": "n top-item choices; lower positions have equal costs and randomized inspection ties",
        "search_aware_candidates": "n possible identities of the single premium item; magnitude, costs and search model known",
        "uncertainty": "online SE across independent runs; static SE of paired per-consumer differences",
        "versions": environment_record(),
        "seconds": time.perf_counter() - started,
    }
    (output_dir / "configuration.json").write_text(json.dumps(config, indent=2) + "\n")
    return config

