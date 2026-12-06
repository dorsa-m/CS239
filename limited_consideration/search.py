"""Two-item consumer search model and its exact evaluation (Sections 2-5, App. A-B).

Utilities are U_j = theta_j + eps_j with independent standard Gumbel shocks;
the outside option (location 0) is observed for free. A display assigns rank
costs (c1 <= c2) to positions; consumers search optimally with free recall
(Weitzman's rule). Displays are coded ``0 = AB`` (A first) and ``1 = BA``.

Weights are w_j = exp(theta_j); the main example is w = (4, 1, 1) with
c = (0.01, Ein(4) ~ 1.967).
"""

import math
from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from scipy.integrate import quad
from scipy.optimize import brentq
from scipy.special import exp1

GAMMA = float(np.euler_gamma)
NAMES = ("A", "B", "outside")
DISPLAY_NAMES = ("AB", "BA")


def ein(x):
    """Return Ein(x) = integral_0^x (1 - exp(-t)) / t dt, stable near zero.

    For a Gumbel item with weight w, E[(U - z)_+] = Ein(w * exp(-z)), so Ein
    links inspection costs to reservation values.
    """
    if not math.isfinite(x) or x < 0:
        raise ValueError(f"Ein requires a finite nonnegative argument, got {x!r}.")
    if x < 0.1:
        # Power series: Ein(x) = sum_{k>=1} (-1)^(k+1) x^k / (k * k!).
        term, result = float(x), float(x)
        for k in range(1, 40):
            term *= -x * k / (k + 1) ** 2
            result += term
            if abs(term) < 1e-17 * max(abs(result), 1e-300):
                break
        return result
    return float(GAMMA + math.log(x) + exp1(x))


@lru_cache(maxsize=128)
def inverse_ein(cost):
    """Solve Ein(x) = cost for x >= 0 (x = w * exp(-z) at the reservation value).

    Zero cost returns 0, i.e. an infinite reservation value.
    """
    if not math.isfinite(cost) or cost < 0:
        raise ValueError(f"Inspection cost must be finite and nonnegative, got {cost!r}.")
    if cost == 0:
        return 0.0
    upper = max(1.0, cost)
    while ein(upper) < cost:  # Ein is increasing and unbounded: bracket the root.
        upper *= 2
    return float(brentq(lambda x: ein(x) - cost, 0.0, upper, xtol=1e-14, rtol=1e-14))


def _e1_difference(a, b, x):
    """Evaluate E1(a*x) - E1(b*x), using its finite limit log(b/a) at x = 0."""
    return math.log(b / a) if x == 0 else float(exp1(a * x) - exp1(b * x))


@dataclass(frozen=True)
class GumbelSearchEnvironment:
    """Two items A, B plus an outside option with Gumbel utilities and rank costs.

    Attributes:
        weights: (w_A, w_B, w_0) = exp of the utility locations.
        rank_costs: (c1, c2), the inspection cost of the first/second position.
    """

    weights: tuple = (4.0, 1.0, 1.0)
    rank_costs: tuple = (0.01, 1.9672893784312724)  # c2 = Ein(4)

    def __post_init__(self):
        """Validate finite positive weights and finite nondecreasing costs."""
        object.__setattr__(self, "weights", tuple(float(x) for x in self.weights))
        object.__setattr__(self, "rank_costs", tuple(float(x) for x in self.rank_costs))
        if len(self.weights) != 3 or len(self.rank_costs) != 2:
            raise ValueError("Provide three weights (A, B, outside) and two rank costs.")
        if any(not math.isfinite(x) or x <= 0 for x in self.weights):
            raise ValueError("Gumbel weights must be finite and strictly positive.")
        if any(not math.isfinite(x) or x < 0 for x in self.rank_costs):
            raise ValueError("Inspection costs must be finite and nonnegative.")
        if self.rank_costs[0] > self.rank_costs[1]:
            raise ValueError("Inspection costs must be nondecreasing in display rank.")

    def item_costs(self, display):
        """Return (cost of A, cost of B); costs belong to positions, not items."""
        if display not in (0, 1):
            raise ValueError("Display must be 0 (AB) or 1 (BA).")
        return self.rank_costs if display == 0 else self.rank_costs[::-1]

    @lru_cache(maxsize=None)  # instances are frozen and hashable; caching is intentional
    def reservation_values(self, display):
        """Solve E[(U_j - z_j)_+] = cost_j for each item (inf for zero cost)."""
        return tuple(
            math.inf if cost == 0 else math.log(self.weights[j] / inverse_ein(cost))
            for j, cost in enumerate(self.item_costs(display))
        )

    def search_order(self, display):
        """Inspect the higher reservation value first; ties favor item A."""
        z = self.reservation_values(display)
        return (1, 0) if z[1] > z[0] else (0, 1)

    def full_information_statistics(self):
        """Costless full consideration is exactly MNL with the true weights."""
        total = sum(self.weights)
        return {
            "choice_probabilities": [w / total for w in self.weights],
            "gross_utility": GAMMA + math.log(total),
            "search_cost": 0.0,
            "welfare": GAMMA + math.log(total),
            "utility_locations": [math.log(w) for w in self.weights],
        }

    @lru_cache(maxsize=None)  # called millions of times inside the grid learner and sweeps
    def exact_statistics(self, display):
        """Closed-form choice shares, match utility, search cost and net welfare.

        If i is inspected before j, write a = exp(-z_i), b = exp(-z_j) and
        m = w_0 + w_i. The second item is inspected with probability exp(-m b).
        Net welfare follows the capped-reward identity (Appendix E); match
        ("gross") utility is net welfare plus expected inspection expenditure.
        """
        first, second = self.search_order(display)
        costs, z = self.item_costs(display), self.reservation_values(display)
        wi, w0 = self.weights[first], self.weights[2]
        m, total = w0 + wi, sum(self.weights)
        a, b = math.exp(-z[first]), math.exp(-z[second])
        qsecond = math.exp(-m * b) - m / total * math.exp(-total * b)
        qfirst = (
            wi / total * math.exp(-total * b)
            + wi / m * math.exp(-m * a) * (-math.expm1(-m * (b - a)))
            + math.exp(-w0 * a) * (-math.expm1(-wi * a))
        )
        probabilities = [0.0, 0.0, max(0.0, 1 - qfirst - qsecond)]
        probabilities[first], probabilities[second] = qfirst, qsecond
        inspection_probabilities = [0.0, 0.0]
        inspection_probabilities[first] = math.exp(-w0 * a)
        inspection_probabilities[second] = math.exp(-m * b)
        expenditure = sum(p * c for p, c in zip(inspection_probabilities, costs))
        welfare = GAMMA + math.log(w0) + _e1_difference(w0, m, a) + _e1_difference(m, total, b)
        theta = [math.log(probabilities[j] / probabilities[2]) for j in (0, 1)]
        return {
            "choice_probabilities": probabilities,
            "gross_utility": welfare + expenditure,
            "search_cost": expenditure,
            "welfare": welfare,
            "reservation_values": [x if math.isfinite(x) else None for x in z],
            "reservation_value_convention": "null denotes positive infinity for a zero inspection cost",
            "inspection_order": [NAMES[first], NAMES[second]],
            "inspection_probabilities": inspection_probabilities,
            "expected_inspections": sum(inspection_probabilities),
            "entry_probability": inspection_probabilities[first],
            "fitted_mnl_utilities": theta,
            "fitted_mnl_log_gap": theta[0] - theta[1],
        }

    def choice_probabilities(self, display):
        """Return final-choice probabilities in order (A, B, outside)."""
        return np.array(self.exact_statistics(display)["choice_probabilities"])

    def quadrature_statistics(self, display):
        """Independently integrate realized gross improvements and choice events.

        This check does not use the capped-reward welfare identity. With
        t = exp(-u), Gumbel densities become exponential densities, allowing
        accurate one-dimensional integration on [threshold, infinity).
        """
        first, second = self.search_order(display)
        wi, wj, w0 = self.weights[first], self.weights[second], self.weights[2]
        z, costs = self.reservation_values(display), self.item_costs(display)
        a, b, m, total = math.exp(-z[first]), math.exp(-z[second]), w0 + wi, sum(self.weights)
        options = {"epsabs": 1e-11, "epsrel": 1e-11}
        gain1 = quad(lambda t: w0 * math.exp(-w0 * t) * ein(wi * t), a, np.inf, **options)[0]
        gain2 = quad(lambda t: m * math.exp(-m * t) * ein(wj * t), b, np.inf, **options)[0]
        qsecond = quad(
            lambda t: m * math.exp(-m * t) * (-math.expm1(-wj * t)), b, np.inf, **options
        )[0]
        qfirst = (
            quad(lambda t: wi * math.exp(-total * t), b, np.inf, **options)[0]
            + quad(lambda t: wi * math.exp(-m * t), a, b, **options)[0]
            + quad(lambda t: wi * math.exp(-wi * t - w0 * a), 0, a, **options)[0]
        )
        probabilities = [0.0, 0.0, 1 - qfirst - qsecond]
        probabilities[first], probabilities[second] = qfirst, qsecond
        expenditure = costs[first] * math.exp(-w0 * a) + costs[second] * math.exp(-m * b)
        gross = GAMMA + math.log(w0) + gain1 + gain2
        return {
            "choice_probabilities": probabilities,
            "gross_utility": gross,
            "search_cost": expenditure,
            "welfare": gross - expenditure,
        }

    def simulate_outcomes(self, displays, utilities):
        """Run optimal search on realized utilities (columns A, B, outside).

        Returns per-consumer choice, match utility, search cost, welfare and
        number of inspections. Used for validation and to generate feedback in
        the two-item online experiments.
        """
        displays, utilities = np.asarray(displays), np.asarray(utilities)
        if utilities.shape != (len(displays), 3):
            raise ValueError("Utilities must have shape (number of displays, 3).")
        rows = np.arange(len(displays))
        order = np.array([self.search_order(d) for d in (0, 1)])[displays]
        z = np.array([self.reservation_values(d) for d in (0, 1)])[displays]
        costs = np.array([self.item_costs(d) for d in (0, 1)])[displays]
        incumbent, choice = utilities[:, 2].copy(), np.full(len(displays), 2, dtype=int)
        expenditure, inspections = np.zeros(len(displays)), np.zeros(len(displays), dtype=int)
        for position in (0, 1):
            item = order[:, position]
            inspect = incumbent < z[rows, item]
            # Remaining reservations are lower, so not entering at the first
            # item also skips the second; inspected items are distinct.
            expenditure += inspect * costs[rows, item]
            inspections += inspect
            improves = inspect & (utilities[rows, item] > incumbent)
            incumbent[improves] = utilities[rows, item][improves]
            choice[improves] = item[improves]
        return {
            "choice": choice,
            "gross_utility": incumbent,
            "search_cost": expenditure,
            "welfare": incumbent - expenditure,
            "inspections": inspections,
        }


def log_choice_probabilities(weights, costs):
    """Exact two-item log choice probabilities (A, B, outside), underflow-safe.

    ``weights`` are (w_A, w_B) with outside weight 1; ``costs`` are the item
    costs under the display. Used by the grid learner, whose extreme grid points
    give probabilities far below double-precision range in linear space.
    """
    thresholds = np.array([inverse_ein(float(c)) / w for c, w in zip(costs, weights)])
    first, second = np.argsort(thresholds, kind="stable")
    a, b = thresholds[[first, second]]
    wi, wj = weights[[first, second]]
    m, total = 1 + wi, 1 + wi + wj
    logdiff = math.log(-math.expm1(-m * (b - a))) if b > a else -math.inf
    q = np.empty(3)
    q[first] = np.logaddexp.reduce(
        [
            math.log(wi / total) - total * b,
            math.log(wi / m) - m * a + logdiff,
            -a + math.log(-math.expm1(-wi * a)),
        ]
    )
    q[second] = -m * b + math.log1p(-m / total * math.exp(-wj * b))
    q[2] = np.logaddexp.reduce(
        [math.log(-math.expm1(-a)), -math.log(m) - m * a + logdiff, -math.log(total) - total * b]
    )
    return q


def analytical_comparisons(environment):
    """Lock-in probability, welfare decomposition and regret bounds (Sec. 3-5).

    Returns the net/gross welfare gaps, the greedy lock-in probability
    kappa = 1 - a/b, the linear lower bounds kappa * Delta, the rank-wise
    Hellinger affinities rho and the search-aware bound Delta / (1 - rho).
    """
    exact = [environment.exact_statistics(d) for d in (0, 1)]
    mirrored = GumbelSearchEnvironment(weights=(1, 4, 1), rank_costs=environment.rank_costs)
    affinities = [
        float(np.sqrt(environment.choice_probabilities(d) * mirrored.choice_probabilities(d)).sum())
        for d in (0, 1)
    ]
    a, b = exact[1]["choice_probabilities"][:2]
    lock = 1 - a / b
    net_gap = exact[0]["welfare"] - exact[1]["welfare"]
    gross_gap = exact[0]["gross_utility"] - exact[1]["gross_utility"]
    null = GumbelSearchEnvironment(weights=environment.weights, rank_costs=(0, 0))
    return {
        "net_welfare_gap": net_gap,
        "gross_utility_gap": gross_gap,
        "excess_search_cost_BA": exact[1]["search_cost"] - exact[0]["search_cost"],
        "greedy_lock_probability": lock,
        "greedy_expected_net_regret_linear_lower_bound": lock * net_gap,
        "greedy_expected_gross_regret_linear_lower_bound": lock * gross_gap,
        "rankwise_hellinger_affinities": affinities,
        "aware_expected_net_regret_upper_bound": net_gap / (1 - max(affinities)),
        "aware_expected_gross_regret_upper_bound": gross_gap / (1 - max(affinities)),
        "full_information": environment.full_information_statistics(),
        "zero_cost_null": {DISPLAY_NAMES[d]: null.exact_statistics(d) for d in (0, 1)},
    }


def exact_review_quantities(environment):
    """Reversal threshold, exposure threshold and initialization probabilities.

    Implements Appendices A-B: the bottom cost at which the BA choice drift
    changes sign, the AB exposure share that makes pooled MNL choices correct,
    eventual-bad-branch probabilities for each tie rule, and the
    conversion/forced-randomization quantities of Section 5.
    """
    q_ab, q_ba = (environment.choice_probabilities(d) for d in (0, 1))
    u, v = q_ab[:2]
    a, b = q_ba[:2]
    d_ab, d_ba = u - v, a - b
    k_b, k_a = 1 - a / b, 1 - v / u
    fixed_b = b * k_b / (b * k_b + a * k_a)
    fixed_a = v * k_b / (v * k_b + u * k_a)
    p_up, p_down = (b + v) / 2, (a + u) / 2
    fresh_coin = p_up * k_b / (p_up * k_b + p_down * k_a)
    top = environment.rank_costs[0]

    def drift(cost):
        """Return the BA choice drift P(A) - P(B); its zero marks reversal."""
        q = GumbelSearchEnvironment(
            weights=environment.weights, rank_costs=(top, cost)
        ).choice_probabilities(1)
        return q[1] - q[0]

    threshold = float(brentq(drift, top, 2.5, xtol=1e-12))
    delta = environment.exact_statistics(0)["welfare"] - environment.exact_statistics(1)["welfare"]
    conversion = [float(1 - q[2]) for q in (q_ab, q_ba)]
    return {
        "bottom_cost_reversal_threshold": threshold,
        "threshold_divided_by_true_log_gap": threshold
        / math.log(environment.weights[0] / environment.weights[1]),
        "inspection_order_switch_cost": ein(4 * inverse_ein(top)) if top > 0 else 0.0,
        "pooled_AB_exposure_threshold": float(-d_ba / (d_ab - d_ba)),
        "BA_A_minus_B_choice_drift": float(d_ba),
        "AB_A_minus_B_choice_drift": float(d_ab),
        "B_priority_never_leave_BA_probability": float(k_b),
        "neutral_priority_never_leave_BA_probability": float(0.5 * k_b),
        "B_priority_eventual_bad_probability": float(fixed_b),
        "A_priority_eventual_bad_probability": float(fixed_a),
        "neutral_priority_eventual_bad_probability": float((fixed_b + fixed_a) / 2),
        "fresh_tie_coin_eventual_bad_probability": float(fresh_coin),
        "initialization_probability_note": "Eventual bad-branch probability and never leaving BA from the first round are different events.",
        "conversion_probabilities_AB_BA": conversion,
        "conversion_gap": conversion[0] - conversion[1],
        "net_welfare_gap": delta,
        "welfare_to_conversion_regret_ratio": delta / (conversion[0] - conversion[1]),
        "forced_random_epsilon": 0.6,
        "minimum_AB_exposure_under_forced_random": 0.3,
        "minimum_choice_drift_under_forced_random": float(0.3 * d_ab + 0.7 * d_ba),
        "forced_random_asymptotic_BA_fraction": 0.3,
        "forced_random_asymptotic_net_regret_rate": 0.3 * delta,
        "forced_random_interpretation": "Persistent randomization repairs the fitted ordering here but retains linear welfare regret from continued exploration.",
    }
