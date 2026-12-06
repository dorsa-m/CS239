"""Learning policies (Sections 2 and 5, Appendices C and F).

Every policy is vectorized over independent simulation runs (rows) and sees
only the display it chose and the consumer's final choice. ``select(t)``
returns one display per run for round ``t`` (1-based; 0 = AB, 1 = BA) and
``update(choices, orders)`` records the feedback. Only the search-aware
learners use the search model and costs; only the simulator evaluates welfare.

Baselines: the MNL sorter with each tie rule, a score-bonus heuristic,
persistent 60% randomization, conversion UCB1 (Auer et al., 2002, applied to
purchase indicators), uniform displays, and the welfare oracle.
"""

import math

import numpy as np

from .catalog import ordered_statistics
from .search import log_choice_probabilities
from .utils import validate_count


class Policy:
    """Base class: Laplace-smoothed choice counts for each simulation run."""

    name = "base"

    def __init__(self, seeds, rng=None, **kwargs):
        """Allocate one categorical choice history (A, B, outside) per run."""
        self.seeds = seeds
        self.rows = np.arange(seeds)
        self.counts = np.zeros((seeds, 3), dtype=np.int64)
        self.rng = rng

    def predictions(self):
        """Dirichlet(1,1,1) posterior predictive, i.e. Eq. (4) of the paper."""
        return (self.counts + 1) / (self.counts.sum(axis=1, keepdims=True) + 3)

    def update(self, choices, orders, rewards=None):
        """Record only final choices; displays and welfare do not enter counts."""
        self.counts[self.rows, choices] += 1


class UniformRank(Policy):
    """Show either ranking with probability 1/2 in every round."""

    name = "uniform_rank"

    def select(self, t):
        """Draw independent fair displays across runs."""
        return self.rng.integers(0, 2, size=self.seeds, dtype=np.int8)


class OracleRank(Policy):
    """Always show the welfare-maximizing display (zero-regret benchmark)."""

    name = "oracle"

    def __init__(self, seeds, best_order, **kwargs):
        """Store the optimal display computed from the exact environment."""
        super().__init__(seeds, **kwargs)
        self.best_order = best_order

    def select(self, t):
        """Return the optimal display for every run and round."""
        return np.full(self.seeds, self.best_order, dtype=np.int8)


class BiasLaplaceMNL(Policy):
    """MNL sorter (pooled Laplace counts) with B-favoring ties."""

    name = "laplace_mnl"

    def select(self, t):
        """Put B first whenever its smoothed score is at least A's."""
        return (self.counts[:, 1] >= self.counts[:, 0]).astype(np.int8)


class BiasMNLBonus(Policy):
    """Score-bonus heuristic: fitted score + sqrt(2 log(t+1)/(N_j+1)), B ties.

    This is a specified heuristic and carries no published UCB guarantee.
    """

    name = "mnl_ucb_heuristic"

    def select(self, t):
        """Sort smoothed log-count plus count bonus, with B-favoring ties."""
        score = np.log(self.counts[:, :2] + 1) + np.sqrt(
            2 * np.log(t + 1) / (self.counts[:, :2] + 1)
        )
        return (score[:, 1] >= score[:, 0]).astype(np.int8)


class AwareFiniteML(Policy):
    """Search-aware MLE over two known preference hypotheses (Proposition 1).

    Uses only (display, final choice) and the hypotheses' exact choice laws;
    likelihood ties select the B-high hypothesis.
    """

    name = "aware_finite_ml"

    def __init__(self, seeds, environments):
        """Precompute each hypothesis' log choice laws and optimal display."""
        super().__init__(seeds)
        self.environments = environments
        self.log_likelihood = np.zeros((seeds, 2))
        # Shape (hypothesis, display, choice).
        self.log_probabilities = np.log(
            np.array([[e.choice_probabilities(d) for d in (0, 1)] for e in environments])
        )
        self.best_displays = np.array(
            [
                int(e.exact_statistics(1)["welfare"] >= e.exact_statistics(0)["welfare"])
                for e in environments
            ]
        )
        self.gaps = np.array([math.log(e.weights[0] / e.weights[1]) for e in environments])

    def selected_hypotheses(self):
        """Index of the maximum-likelihood hypothesis; ties choose index 1 (B high)."""
        return (self.log_likelihood[:, 1] >= self.log_likelihood[:, 0]).astype(np.int8)

    def select(self, t):
        """Show the welfare-optimal display under the selected hypothesis."""
        return self.best_displays[self.selected_hypotheses()]

    def update(self, choices, orders, rewards=None):
        """Add the display-conditioned log likelihood of each observed choice."""
        self.log_likelihood += self.log_probabilities[:, orders, choices].T
        super().update(choices, orders)

    def estimated_log_gap(self):
        """Structural utility gap theta_A - theta_B of the selected hypothesis."""
        return self.gaps[self.selected_hypotheses()]


class InitializationMNL(Policy):
    """MNL sorter with a declared tie rule.

    Tie rules: ``"A"`` / ``"B"`` (fixed priority item), ``"neutral"`` (fair coin
    drawn once per run, reused at every tie) and ``"coin"`` (fresh fair coin at
    every tie).
    """

    def __init__(self, seeds, tie_rule="B", rng=None):
        """Draw neutral priorities once, independently of item quality."""
        super().__init__(seeds, rng=rng)
        if tie_rule not in ("A", "B", "neutral", "coin"):
            raise ValueError(f"Tie rule must be A, B, neutral, or coin, got {tie_rule!r}.")
        if tie_rule in ("neutral", "coin") and rng is None:
            raise ValueError("Randomized tie rules require an independent RNG.")
        self.tie_rule = tie_rule
        self.name = {
            "A": "mnl_a_priority",
            "B": "mnl_b_priority",
            "neutral": "mnl_neutral_priority",
            "coin": "mnl_random_ties",
        }[tie_rule]
        self.fixed_priority = (
            rng.integers(0, 2, size=seeds, dtype=np.int8)
            if tie_rule == "neutral"
            else np.full(seeds, {"A": 0, "B": 1, "coin": -1}.get(tie_rule), dtype=np.int8)
        )

    def select(self, t):
        """Sort counts; the "coin" rule resamples at every count tie."""
        orders = (self.counts[:, 1] > self.counts[:, 0]).astype(np.int8)
        ties = self.counts[:, 1] == self.counts[:, 0]
        orders[ties] = (
            self.rng.integers(0, 2, size=int(ties.sum()), dtype=np.int8)
            if self.tie_rule == "coin"
            else self.fixed_priority[ties]
        )
        return orders


class ForcedRandomMNL(InitializationMNL):
    """MNL sorter that shows a uniform random display with probability epsilon.

    A persistent-randomization control (Section 5), not a no-regret schedule.
    """

    def __init__(self, seeds, epsilon=0.6, rng=None):
        """Replace the sorted display by a fair one with probability epsilon."""
        super().__init__(seeds, "B", rng)
        if rng is None or not 0 <= epsilon <= 1:
            raise ValueError("Require an RNG and epsilon in [0, 1].")
        self.epsilon, self.name = epsilon, "mnl_forced_random_06"
        self.last_forced = np.zeros(seeds, dtype=bool)

    def select(self, t):
        """Randomize independently of the fitted preferences."""
        orders = super().select(t)
        self.last_forced = self.rng.random(self.seeds) < self.epsilon
        orders[self.last_forced] = self.rng.integers(
            0, 2, size=int(self.last_forced.sum()), dtype=np.int8
        )
        return orders


class ConversionUCB1(Policy):
    """UCB1 over the two displays with binary purchase (conversion) rewards."""

    name = "conversion_ucb1"

    def __init__(self, seeds):
        """Initialize per-display pull and purchase counts."""
        super().__init__(seeds)
        self.pulls = np.zeros((seeds, 2), dtype=np.int64)
        self.purchases = np.zeros((seeds, 2))

    def select(self, t):
        """Try BA then AB; then maximize rate + sqrt(2 log t / pulls), BA ties."""
        if t <= 2:
            return np.full(self.seeds, 2 - t, dtype=np.int8)
        scores = self.purchases / self.pulls + np.sqrt(2 * np.log(t) / self.pulls)
        return (scores[:, 1] >= scores[:, 0]).astype(np.int8)

    def update(self, choices, orders, rewards=None):
        """Use only the purchase indicator; any ``rewards`` argument is ignored."""
        self.pulls[self.rows, orders] += 1
        self.purchases[self.rows, orders] += np.asarray(choices) != 2
        super().update(choices, orders)


class GridSearchAware:
    """Penalized search-aware MLE on the 71 x 71 grid {-3, -2.9, ..., 4}^2 (App. F).

    Maximizes sum N_{pi,j} log mu_{pi,j}(theta) - |theta|^2 / 18, refitting
    after each of the first 200 observations and then after every 5% increase
    in sample size, and shows the estimated welfare-optimal display.
    """

    name = "search_aware_grid"

    def __init__(self, runs, cost, grid=None):
        """Cache display-conditioned log likelihoods and welfare for all candidates."""
        validate_count("runs", runs)
        if not math.isfinite(cost) or cost < 0.01:
            raise ValueError("The second-position cost must be finite and at least .01.")
        self.grid = np.round(np.arange(-3.0, 4.0001, 0.1), 10) if grid is None else np.asarray(grid)
        if self.grid.ndim != 1 or not len(self.grid) or not np.isfinite(self.grid).all():
            raise ValueError("The preference grid must be a nonempty finite vector.")
        self.theta = np.array([(a, b) for a in self.grid for b in self.grid])
        self.probabilities = np.empty((len(self.theta), 2, 3))
        log_probabilities = np.empty_like(self.probabilities)
        self.welfare = np.empty((len(self.theta), 2))
        for k, (a, b) in enumerate(self.theta):
            for d in (0, 1):
                weights = np.exp([a, b])
                costs = [0.01, cost] if d == 0 else [cost, 0.01]
                stats = ordered_statistics(weights, costs)
                log_probabilities[k, d] = log_choice_probabilities(weights, costs)
                self.probabilities[k, d] = np.exp(log_probabilities[k, d])
                self.welfare[k, d] = stats["welfare"]
        # Rows index the 6 (display, choice) cells; columns index candidates.
        self.logp = np.ascontiguousarray(log_probabilities.reshape(len(self.theta), 6).T)
        self.penalty = (self.theta**2).sum(axis=1) / 18.0  # N(0, 3^2) prior
        self.best_display = (self.welfare[:, 1] >= self.welfare[:, 0]).astype(np.int8)
        self.counts = np.zeros((runs, 6), dtype=np.int64)
        self.rows = np.arange(runs)
        self.chosen = np.zeros(runs, dtype=int)
        self.last_refit = 0
        self.fit_times = []

    def refit(self, n):
        """Maximize the penalized objective for every run at once."""
        # The 6 (display, choice) counts are sufficient statistics, so one
        # matrix product evaluates every candidate for every run.
        objective = self.counts @ self.logp - self.penalty
        self.chosen = np.argmax(objective, axis=1)  # ties: lexicographically smallest
        self.last_refit = n
        self.fit_times.append(n)

    def select(self, t):
        """Start with BA; refit on schedule and show the estimated best display."""
        if t == 1:
            return np.ones(len(self.rows), dtype=np.int8)
        observed = t - 1
        if observed <= 200 or observed >= math.ceil(1.05 * self.last_refit):
            self.refit(observed)
        return self.best_display[self.chosen]

    def update(self, choices, orders):
        """Count only the observed (display, final choice) pair."""
        self.counts[self.rows, 3 * orders + choices] += 1


def choose_max(scores, priority):
    """Row-wise argmax with ties broken by fixed random item priorities.

    Priorities are drawn independently of which item is truly premium.
    """
    return np.argmax(np.where(scores == scores.max(axis=1, keepdims=True), priority, -1.0), axis=1)


def update_structural(scores, actions, choices, laws):
    """Update the n-candidate log likelihoods of the many-item search-aware MLE.

    Candidate h means "item h is premium". Additive terms common to all
    candidates are dropped, so only the displayed top item's and the chosen
    item's scores change.
    """
    n = scores.shape[1]
    good, bad = laws[0]["probabilities"], laws[1]["probabilities"]
    outside = choices == n
    top_chosen = choices == actions
    other = ~outside & ~top_chosen
    rows = np.arange(len(actions))
    scores[rows[outside], actions[outside]] += math.log(good[-1] / bad[-1])
    scores[rows[top_chosen], actions[top_chosen]] += math.log(good[0] / bad[1])
    base = bad[2] if n > 2 else 1.0
    scores[rows[other], actions[other]] += math.log(good[1] / base)
    scores[rows[other], choices[other]] += math.log(bad[0] / base)
