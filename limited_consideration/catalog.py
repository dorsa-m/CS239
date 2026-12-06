"""Optimal search over any number of items (Section 6.2 and Appendix E).

Closed-form choice probabilities and welfare for a fixed display, a direct
search simulator used for validation, and a sampler for the exact final-choice
law used to generate online feedback in the many-item experiments.
"""

import math

import numpy as np
from scipy.special import exp1

from .search import ein, inverse_ein


def ordered_statistics(weights, costs, outside=1.0):
    """Evaluate Eqs. (E.1)-(E.2) for items with given weights and costs.

    Choice probabilities integrate over each possible stopping interval;
    welfare uses the capped-reward identity, as in the two-item code.
    Deterministic reservation ties are used here; :func:`symmetric_laws`
    averages tied items, equivalent to uniform random inspection ties.

    Returns a dict with ``probabilities`` (items then outside), ``welfare``,
    ``cost`` (expected inspection cost), ``match`` and ``inspections``.
    """
    weights, costs = np.asarray(weights, float), np.asarray(costs, float)
    if weights.ndim != 1 or not len(weights) or costs.shape != weights.shape:
        raise ValueError("Weights and costs must be matching nonempty vectors.")
    if (
        not np.isfinite(weights).all()
        or not np.isfinite(costs).all()
        or not math.isfinite(outside)
        or np.any(weights <= 0)
        or np.any(costs < 0)
        or outside <= 0
    ):
        raise ValueError("Require finite positive weights and finite nonnegative costs.")
    a = np.array([inverse_ein(float(c)) for c in costs]) / weights  # tau_j = exp(-z_j)
    order = np.argsort(a, kind="stable")  # inspection order: increasing tau
    w, c, a = weights[order], costs[order], a[order]
    previous = outside + np.r_[0.0, np.cumsum(w[:-1])]  # R_{j-1}
    total = previous + w  # R_j
    next_a = np.r_[a[1:], np.inf]
    # Stable difference of successive CDF values, also valid when a = 0.
    intervals = np.exp(-total * a) * (-np.expm1(-total * (next_a - a))) / total
    remaining = np.cumsum(intervals[::-1])[::-1]
    probability = np.exp(-previous * a) * (-np.expm1(-w * a)) + w * remaining
    q = np.empty(len(w) + 1)
    q[order] = probability
    q[-1] = -math.expm1(-outside * a[0]) + outside * intervals.sum()
    if not np.isclose(q.sum(), 1.0, atol=1e-12):
        raise AssertionError(f"Choice probabilities sum to {q.sum()}")
    q /= q.sum()
    inspection = np.exp(-previous * a)
    expense = float(np.dot(c, inspection))
    gains = np.log(total / previous)  # zero-cost limit of the E1 difference
    positive = a > 0
    gains[positive] = exp1(previous[positive] * a[positive]) - exp1(total[positive] * a[positive])
    welfare = float(np.euler_gamma + math.log(outside) + gains.sum())
    return {
        "probabilities": q,
        "welfare": welfare,
        "cost": expense,
        "match": welfare + expense,
        "inspections": float(inspection.sum()),
    }


def symmetric_laws(n, premium, cheap=0.01, expensive=None):
    """Exact laws when the premium item (index 0) or an ordinary item is first.

    Item 0 has weight ``premium``; the other n-1 items have weight 1. The first
    position costs ``cheap`` and every other position ``expensive`` (default
    Ein(4)). Returns ``[law_if_premium_first, law_if_item_1_first]``.
    """
    expensive = ein(4) if expensive is None else expensive
    weights = np.r_[premium, np.ones(n - 1)]
    result = []
    for top in (0, 1):
        costs = np.full(n, expensive)
        costs[top] = cheap
        stats = ordered_statistics(weights, costs)
        others = np.array([j for j in range(n) if j not in (0, top)])
        if len(others):
            # Equal-reservation ordinary items are inspected in random order.
            stats["probabilities"][others] = stats["probabilities"][others].mean()
        result.append(stats)
    return result


def simulate_search(utilities, weights, costs, tie_priorities):
    """Run unrestricted optimal search on realized utilities (last column = outside).

    The outside utility is observed for free. Random inspection priorities
    break reservation ties independently of utilities. This simulator only
    validates the integrated laws; no learner sees utilities or costs paid.

    Returns (choice, match utility, inspection cost) per consumer.
    """
    count, columns = utilities.shape
    n = columns - 1
    reservations = np.array(
        [
            math.inf if c == 0 else math.log(w / inverse_ein(float(c)))
            for w, c in zip(weights, costs)
        ]
    )
    # Sort by decreasing reservation value, breaking ties by random priority.
    order = np.lexsort((tie_priorities, np.broadcast_to(-reservations, (count, n))), axis=1)
    rows = np.arange(count)
    best = utilities[:, -1].copy()
    choice = np.full(count, n, dtype=int)
    spent = np.zeros(count)
    for k in range(n):
        item = order[:, k]
        inspect = best < reservations[item]
        if not np.any(inspect):
            break
        spent += inspect * costs[item]
        improve = inspect & (utilities[rows, item] > best)
        best[improve] = utilities[rows, item][improve]
        choice[improve] = item[improve]
    return choice, best, spent


def sample_feedback(actions, laws, u, v, n):
    """Sample final choices from the exact law given the first-ranked item.

    ``actions`` is the first-ranked item per run (0 = premium). ``u`` and ``v``
    are uniforms shared across policies, so policies face common randomness.
    Returns choices in 0..n, where n is the outside option.
    """
    correct = actions == 0
    good, bad = laws[0]["probabilities"], laws[1]["probabilities"]
    high = np.where(correct, good[0], bad[0])  # P(premium chosen)
    top = np.where(correct, 0.0, bad[1])  # P(ordinary top item chosen)
    outside = np.where(correct, good[-1], bad[-1])
    choice = np.full(len(actions), n, dtype=int)
    choice[u < high] = 0
    is_top = (u >= high) & (u < high + top)
    choice[is_top] = actions[is_top]
    other = (u >= high + top) & (u < 1 - outside)
    good_other = other & correct
    choice[good_other] = 1 + (v[good_other] * (n - 1)).astype(int)
    bad_other = other & ~correct
    if n > 2:
        # Uniform over ordinary items other than the displayed top item.
        indices = 1 + (v[bad_other] * (n - 2)).astype(int)
        choice[bad_other] = indices + (indices >= actions[bad_other])
    elif np.any(bad_other):
        raise AssertionError("No remaining ordinary item when n=2")
    return choice
