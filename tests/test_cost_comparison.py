"""Grid learner likelihoods and the purchase-versus-welfare conflict (App. F)."""

import unittest

import numpy as np

from tests import _paths  # noqa: F401
from limited_consideration.experiments.cost_comparison import static_comparisons
from limited_consideration.policies import GridSearchAware
from limited_consideration.search import GumbelSearchEnvironment, ein, log_choice_probabilities


class CostComparisonTests(unittest.TestCase):
    def test_stable_log_likelihood_matches_existing_probabilities(self):
        for weights in [(4, 1), (1, 4), (2, 3), (0.1, 0.3), (20, 20)]:
            for c2 in [0.03, 0.3, ein(4)]:
                e = GumbelSearchEnvironment(weights=(*weights, 1), rank_costs=(0.01, c2))
                for d in [0, 1]:
                    costs = np.array([0.01, c2]) if d == 0 else np.array([c2, 0.01])
                    logs = log_choice_probabilities(np.array(weights), costs)
                    np.testing.assert_allclose(np.exp(logs), e.choice_probabilities(d), atol=1e-12, rtol=1e-10)

    def test_extreme_grid_likelihood_remains_finite_without_probability_floor(self):
        for pair in [(-3, 4), (4, -3), (-3, -3), (4, 4)]:
            for costs in [[0.01, ein(4)], [ein(4), 0.01]]:
                logs = log_choice_probabilities(np.exp(pair), costs)
                self.assertTrue(np.isfinite(logs).all())
                self.assertAlmostEqual(float(np.exp(logs).sum()), 1.0, places=12)

    def test_conversion_and_welfare_conflict(self):
        records, threshold, _ = static_comparisons()
        ab, ba = [r for r in records if r["c2"] == 0.3]
        self.assertGreater(ab["welfare"], ba["welfare"])
        self.assertGreater(ab["p_outside"], ba["p_outside"])
        self.assertAlmostEqual(threshold, 0.4837689684953707, places=10)
        self.assertEqual(records[0]["c1"], 0.0)

    def test_grid_feedback_objective_and_refit_schedule(self):
        p = GridSearchAware(1, 0.3, grid=[0.0, 1.4])
        self.assertEqual(int(p.select(1)[0]), 1)
        p.update(np.array([0]), np.array([1]))
        self.assertEqual(p.counts[0, 3], 1)
        p.select(2)
        self.assertEqual(int(p.chosen[0]), int(np.argmax(p.logp[3] - p.penalty)))
        p.last_refit = 200
        before = len(p.fit_times)
        p.select(210)
        self.assertEqual(len(p.fit_times), before)
        p.select(211)
        self.assertEqual(p.last_refit, 210)


if __name__ == "__main__":
    unittest.main()
