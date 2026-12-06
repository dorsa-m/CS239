"""Many-item closed forms, direct search and likelihood updates (App. D-E)."""

import math
import unittest

import numpy as np

from tests import _paths  # noqa: F401
from limited_consideration.catalog import ordered_statistics, sample_feedback, simulate_search, symmetric_laws
from limited_consideration.experiments.many_items import static_simulation
from limited_consideration.policies import choose_max, update_structural
from limited_consideration.search import GumbelSearchEnvironment, ein


class ManyItemTests(unittest.TestCase):
    def test_two_item_reduces_to_original(self):
        for weights in [(4, 1), (1, 4), (2, 3)]:
            for costs in [(0.01, ein(4)), (0.1, 0.2), (0, 0)]:
                old = GumbelSearchEnvironment(weights=(*weights, 1), rank_costs=costs)
                for d in (0, 1):
                    new = ordered_statistics(weights, costs if d == 0 else costs[::-1])
                    expected = old.exact_statistics(d)
                    np.testing.assert_allclose(new["probabilities"], expected["choice_probabilities"], atol=1e-12)
                    self.assertAlmostEqual(new["welfare"], expected["welfare"], places=11)
                    self.assertAlmostEqual(new["cost"], expected["search_cost"], places=11)

    def test_zero_cost_recovers_full_information(self):
        w = np.array([4.0, 3.0, 2.0, 1.0])
        result = ordered_statistics(w, np.zeros(4))
        np.testing.assert_allclose(result["probabilities"], np.r_[w, 1] / 11, atol=1e-14)
        self.assertAlmostEqual(result["welfare"], np.euler_gamma + np.log(11), places=12)
        rng = np.random.default_rng(15)
        u = rng.gumbel(size=(100, 5)) + np.log(np.r_[w, 1])
        y, m, c = simulate_search(u, w, np.zeros(4), rng.random((100, 4)))
        np.testing.assert_array_equal(y, np.argmax(u, axis=1))
        np.testing.assert_allclose(m, np.max(u, axis=1))
        np.testing.assert_array_equal(c, 0)

    def test_equal_costs_remove_ranking_effect(self):
        laws = symmetric_laws(8, 4, cheap=0.2, expensive=0.2)
        self.assertAlmostEqual(laws[0]["welfare"], laws[1]["welfare"], places=12)

    def test_fixed_gap_ranking_loss_is_constant_in_n(self):
        for n in (2, 4, 8, 16, 32, 64):
            laws = symmetric_laws(n, 4.0)
            self.assertAlmostEqual(laws[0]["welfare"] - laws[1]["welfare"], 0.867713, places=6)

    def test_generalized_paths_match_integrated_laws(self):
        for n, w in [(4, 4), (8, 16)]:
            static_simulation(n, w, 100000, 700 + n)  # raises on disagreement

    def test_sparse_mle_update_equals_full_likelihood(self):
        for n in [2, 4, 16]:
            laws = symmetric_laws(n, 4)
            scores = np.zeros((n * (n + 1), n))
            actions = np.repeat(np.arange(n), n + 1)
            choices = np.tile(np.arange(n + 1), n)
            update_structural(scores, actions, choices, laws)
            expected = np.zeros_like(scores)
            for row, (a, y) in enumerate(zip(actions, choices)):
                for h in range(n):
                    if h == a:
                        q = laws[0]["probabilities"][0 if y == h else -1 if y == n else 1]
                    else:
                        q = laws[1]["probabilities"][0 if y == h else 1 if y == a else -1 if y == n else 2]
                    expected[row, h] = math.log(q)
            np.testing.assert_allclose(scores - scores[:, :1], expected - expected[:, :1], atol=1e-11)

    def test_feedback_laws_and_neutral_priorities(self):
        rng = np.random.default_rng(842)
        for n in [2, 8]:
            laws = symmetric_laws(n, 4)
            u, v = rng.random((2, 100000))
            for top in [0, 1]:
                y = sample_feedback(np.full(len(u), top), laws, u, v, n)
                q = laws[top]["probabilities"]
                empirical = np.bincount(y, minlength=n + 1) / len(y)
                self.assertTrue(np.all(abs(empirical - q) < 6 * np.sqrt(q * (1 - q) / len(y)) + 6 / len(y)))
            priority = rng.random((10000, n))
            picked = choose_max(np.zeros_like(priority), priority)
            self.assertLess(abs(np.mean(picked == 0) - 1 / n), 0.02)


if __name__ == "__main__":
    unittest.main()
