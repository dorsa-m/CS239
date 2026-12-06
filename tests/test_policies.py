"""Tie conventions, persistent exploration and conversion alignment (Secs. 3, 5)."""

import unittest

import numpy as np

from tests import _paths  # noqa: F401
from limited_consideration.policies import ConversionUCB1, ForcedRandomMNL, InitializationMNL
from limited_consideration.search import GumbelSearchEnvironment, exact_review_quantities


class PolicyTests(unittest.TestCase):
    """Separate tie conventions, persistent exploration, and conversion alignment."""

    def test_fixed_ties_and_neutral_priority(self):
        a, b = InitializationMNL(1000, "A"), InitializationMNL(1000, "B")
        np.testing.assert_array_equal(a.select(1), np.zeros(1000))
        np.testing.assert_array_equal(b.select(1), np.ones(1000))
        neutral = InitializationMNL(1000, "neutral", np.random.default_rng(810))
        first = neutral.select(1)
        np.testing.assert_array_equal(first, neutral.select(100))
        self.assertGreater(first.mean(), 0.44)
        self.assertLess(first.mean(), 0.56)
        neutral.counts[:, 0] = 2
        np.testing.assert_array_equal(neutral.select(101), np.zeros(1000))

    def test_fresh_coins_are_not_fixed_priorities(self):
        policy = InitializationMNL(1000, "coin", np.random.default_rng(812))
        first, second = policy.select(1), policy.select(2)
        self.assertGreater(np.count_nonzero(first != second), 400)
        self.assertLess(np.count_nonzero(first != second), 600)

    def test_conversion_uses_only_purchase_indicators(self):
        policy = ConversionUCB1(3)
        np.testing.assert_array_equal(policy.select(1), [1, 1, 1])
        policy.update(np.array([0, 1, 2]), np.array([1, 1, 1]), rewards=np.array([-1000, 1000, 42]))
        np.testing.assert_array_equal(policy.purchases[:, 1], [1, 1, 0])
        np.testing.assert_array_equal(policy.select(2), [0, 0, 0])
        policy.update(np.array([2, 0, 1]), np.array([0, 0, 0]))
        self.assertEqual(policy.select(3).shape, (3,))
        self.assertTrue(np.all(policy.purchases <= policy.pulls))

    def test_conversion_and_welfare_optima_align_here(self):
        exact = exact_review_quantities(GumbelSearchEnvironment())
        self.assertGreater(exact["conversion_gap"], 0.23)
        self.assertGreater(exact["net_welfare_gap"], 0)
        for n in (0, 1, 100, 20000):
            self.assertAlmostEqual(
                exact["net_welfare_gap"] * n,
                exact["welfare_to_conversion_regret_ratio"] * exact["conversion_gap"] * n,
                places=9,
            )

    def test_reversal_threshold_and_exposure(self):
        env = GumbelSearchEnvironment()
        exact = exact_review_quantities(env)
        threshold = exact["bottom_cost_reversal_threshold"]
        self.assertGreater(threshold, 1.3)
        self.assertLess(threshold, 1.4)
        below = GumbelSearchEnvironment(rank_costs=(0.01, threshold - 1e-4)).choice_probabilities(1)
        above = GumbelSearchEnvironment(rank_costs=(0.01, threshold + 1e-4)).choice_probabilities(1)
        self.assertGreater(below[0], below[1])
        self.assertLess(above[0], above[1])
        exposure = exact["pooled_AB_exposure_threshold"]
        pooled = exposure * env.choice_probabilities(0) + (1 - exposure) * env.choice_probabilities(1)
        self.assertAlmostEqual(pooled[0], pooled[1], places=13)
        self.assertGreater(exact["minimum_choice_drift_under_forced_random"], 0)
        self.assertGreater(exact["forced_random_asymptotic_net_regret_rate"], 0.26)

    def test_persistent_exploration_has_AB_floor(self):
        policy = ForcedRandomMNL(100000, 0.6, np.random.default_rng(809))
        policy.counts[:, 1] = 100
        orders = policy.select(1)
        self.assertAlmostEqual(np.mean(orders == 0), 0.3, delta=0.006)
        self.assertAlmostEqual(policy.last_forced.mean(), 0.6, delta=0.006)
        policy.counts[:, 0] = 1000
        self.assertAlmostEqual(np.mean(policy.select(2) == 1), 0.3, delta=0.006)

    def test_initialization_probabilities_have_distinct_scopes(self):
        exact = exact_review_quantities(GumbelSearchEnvironment())
        self.assertAlmostEqual(
            exact["neutral_priority_never_leave_BA_probability"],
            0.5 * exact["B_priority_never_leave_BA_probability"],
            places=14,
        )
        self.assertAlmostEqual(exact["fresh_tie_coin_eventual_bad_probability"], 0.24190051017294556, places=12)
        self.assertLess(exact["A_priority_eventual_bad_probability"], 2e-9)
        self.assertGreater(
            exact["neutral_priority_eventual_bad_probability"],
            exact["neutral_priority_never_leave_BA_probability"],
        )

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            InitializationMNL(1, "invalid")
        with self.assertRaises(ValueError):
            InitializationMNL(1, "neutral")  # randomized ties need an RNG
        with self.assertRaises(ValueError):
            ForcedRandomMNL(1, 1.1, np.random.default_rng(0))


if __name__ == "__main__":
    unittest.main()
