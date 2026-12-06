"""Consumer search model: closed forms vs quadrature and simulation (Secs. 2-5)."""

import math
import unittest

import numpy as np

from tests import _paths  # noqa: F401
from limited_consideration.experiments.two_item import run_two_item_experiments
from limited_consideration.policies import AwareFiniteML, BiasLaplaceMNL, BiasMNLBonus
from limited_consideration.search import (
    GumbelSearchEnvironment,
    analytical_comparisons,
    ein,
    inverse_ein,
)


class SearchModelTests(unittest.TestCase):
    """Check the consumer search model and the distinct learning objectives."""

    def test_exact_main_values_and_preference_reversal(self):
        env = GumbelSearchEnvironment()
        ab, ba = env.exact_statistics(0), env.exact_statistics(1)
        np.testing.assert_allclose(
            ab["choice_probabilities"],
            [0.799987498391488, 2.0296941679e-9, 0.200012499578818],
            rtol=1e-10,
            atol=1e-13,
        )
        np.testing.assert_allclose(
            ba["choice_probabilities"],
            [0.134509032511057, 0.432695733570339, 0.432795233918604],
            atol=1e-12,
        )
        self.assertAlmostEqual(ab["gross_utility"], 2.186641060621455, places=11)
        self.assertAlmostEqual(ba["gross_utility"], 1.585097105726447, places=11)
        self.assertLess(ba["fitted_mnl_log_gap"], 0)
        comparison = analytical_comparisons(env)
        self.assertAlmostEqual(comparison["net_welfare_gap"], 0.867712897510643, places=11)
        self.assertAlmostEqual(
            comparison["gross_utility_gap"] + comparison["excess_search_cost_BA"],
            comparison["net_welfare_gap"],
            places=12,
        )

    def test_direct_quadrature_matches_closed_forms(self):
        for weights in ((4, 1, 1), (1, 4, 1), (2, 3, 0.7)):
            for costs in ((0.01, ein(4)), (0.1, 0.2), (0, 0)):
                env = GumbelSearchEnvironment(weights=weights, rank_costs=costs)
                for display in (0, 1):
                    exact = env.exact_statistics(display)
                    integrated = env.quadrature_statistics(display)
                    np.testing.assert_allclose(
                        exact["choice_probabilities"], integrated["choice_probabilities"], atol=2e-10, rtol=0
                    )
                    self.assertAlmostEqual(exact["gross_utility"], integrated["gross_utility"], places=9)
                    self.assertAlmostEqual(exact["welfare"], integrated["welfare"], places=9)

    def test_simulated_paths_against_exact_integrals(self):
        env, n = GumbelSearchEnvironment(), 250000
        utilities = np.random.default_rng(8102).gumbel(loc=np.log(env.weights), size=(n, 3))
        for display in (0, 1):
            realized = env.simulate_outcomes(np.full(n, display), utilities)
            exact = env.exact_statistics(display)
            for item, probability in enumerate(exact["choice_probabilities"]):
                empirical = np.mean(realized["choice"] == item)
                self.assertLessEqual(
                    abs(empirical - probability), 6 * math.sqrt(probability * (1 - probability) / n) + 3 / n
                )
            for metric in ("gross_utility", "search_cost", "welfare"):
                se = np.std(realized[metric], ddof=1) / math.sqrt(n)
                self.assertLessEqual(abs(np.mean(realized[metric]) - exact[metric]), 6 * se + 1e-7)

    def test_zero_cost_is_exact_full_consideration_mnl(self):
        env = GumbelSearchEnvironment(rank_costs=(0, 0))
        for display in (0, 1):
            exact = env.exact_statistics(display)
            np.testing.assert_allclose(exact["choice_probabilities"], [2 / 3, 1 / 6, 1 / 6], atol=1e-15)
            self.assertAlmostEqual(exact["gross_utility"], np.euler_gamma + math.log(6), places=13)
            self.assertEqual(exact["search_cost"], 0)
        draws = np.array([[2, 4, 1], [-1, -2, -3], [0, 1, 5]], dtype=float)
        for display in (0, 1):
            outcome = env.simulate_outcomes(np.full(3, display), draws)
            np.testing.assert_array_equal(outcome["choice"], np.argmax(draws, axis=1))

    def test_free_search_can_start_at_bottom_and_can_skip_both(self):
        env = GumbelSearchEnvironment(rank_costs=(0.1, 0.2))
        self.assertEqual(env.search_order(1)[0], 0)
        result = env.simulate_outcomes(np.array([1, 1]), np.array([[10, 20, 0], [1, 2, 100.0]]))
        self.assertEqual(result["choice"][0], 0)
        self.assertEqual(result["inspections"][0], 1)
        self.assertEqual(result["inspections"][1], 0)
        self.assertEqual(result["choice"][1], 2)

    def test_reservation_equation_and_cost_zero(self):
        for cost in (0, 1e-6, 0.01, 0.2, ein(4)):
            self.assertAlmostEqual(ein(inverse_ein(cost)), cost, places=12)
        self.assertAlmostEqual(GumbelSearchEnvironment().reservation_values(1)[0], 0, places=12)

    def test_hypothesis_symmetry_and_hellinger_bound(self):
        true, other = GumbelSearchEnvironment(), GumbelSearchEnvironment(weights=(1, 4, 1))
        np.testing.assert_allclose(true.choice_probabilities(0), other.choice_probabilities(1)[[1, 0, 2]])
        result = analytical_comparisons(true)
        np.testing.assert_allclose(result["rankwise_hellinger_affinities"], [0.8825810429400064] * 2, atol=1e-12)
        self.assertAlmostEqual(result["greedy_lock_probability"], 0.6891371417019262, places=11)
        self.assertLess(result["aware_expected_net_regret_upper_bound"], 7.4)

    def test_aware_updates_only_choice_likelihood_and_uses_structural_gap(self):
        env, other = GumbelSearchEnvironment(), GumbelSearchEnvironment(weights=(1, 4, 1))
        learner = AwareFiniteML(2, [env, other])
        np.testing.assert_array_equal(learner.select(1), [1, 1])
        learner.update(np.array([0, 1]), np.array([1, 1]))
        expected = np.log(np.array([env.choice_probabilities(1)[[0, 1]], other.choice_probabilities(1)[[0, 1]]])).T
        np.testing.assert_allclose(learner.log_likelihood, expected)
        np.testing.assert_allclose(abs(learner.estimated_log_gap()), math.log(4))

    def test_same_class_oblivious_posterior_equals_count_sorter(self):
        learner = BiasLaplaceMNL(100)
        learner.counts[:] = np.random.default_rng(12).integers(0, 20, (100, 3))
        true, other = np.array([2 / 3, 1 / 6, 1 / 6]), np.array([1 / 6, 2 / 3, 1 / 6])
        odds = learner.counts @ (np.log(true) - np.log(other))
        np.testing.assert_allclose(odds, (learner.counts[:, 0] - learner.counts[:, 1]) * math.log(4), atol=1e-13)
        np.testing.assert_array_equal(learner.select(1), (learner.counts[:, 0] <= learner.counts[:, 1]).astype(int))
        self.assertEqual(BiasLaplaceMNL(1).select(1)[0], 1)
        self.assertEqual(BiasMNLBonus(1).select(1)[0], 1)

    def test_welfare_is_unbounded_so_no_welfare_ucb_is_used(self):
        # Realized welfare can be arbitrarily large, so bounded-reward UCB1 on
        # welfare would be invalid; the study uses conversion UCB1 only.
        self.assertNotIn("WelfareUCB1", run_two_item_experiments.__code__.co_names)
        result = GumbelSearchEnvironment().simulate_outcomes(np.array([0]), np.array([[1, 2, 1000.0]]))
        self.assertEqual(result["welfare"][0], 1000)

    def test_invalid_inputs(self):
        for kwargs in ({"weights": (0, 1, 1)}, {"rank_costs": (0.2, 0.1)}, {"rank_costs": (-1, 2)}, {"weights": (4, 1)}):
            with self.assertRaises(ValueError):
                GumbelSearchEnvironment(**kwargs)
        with self.assertRaises(TypeError):
            run_two_item_experiments("unused", horizon=2.5)


if __name__ == "__main__":
    unittest.main()
