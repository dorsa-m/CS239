"""Seed replay, prediction-regret bound, exports and input validation."""

import itertools
import math
import os
import tempfile
import unittest
from pathlib import Path

import numpy as np

from tests import _paths  # noqa: F401
from limited_consideration.catalog import ordered_statistics
from limited_consideration.experiments.many_items import run_many_items, run_online
from limited_consideration.paper_targets import compare_with_paper
from limited_consideration.policies import GridSearchAware, Policy
from limited_consideration.search import inverse_ein
from limited_consideration.tables import make_tables
from limited_consideration.utils import read_csv

# Results folder for the export test: $LC_DATA_DIR, else the shipped reference/.
DATA_DIR = Path(os.environ.get("LC_DATA_DIR", _paths.ROOT / "reference"))


class ReproductionTests(unittest.TestCase):
    """Ensure exported results and seeded execution remain independently usable."""

    def test_prediction_regret_bound_for_all_short_sequences(self):
        horizon = 6
        for sequence in itertools.product(range(3), repeat=horizon):
            policy, loss = Policy(1), 0.0
            for choice in sequence:
                loss -= math.log(policy.predictions()[0, choice])
                policy.update(np.array([choice]), np.array([0]))
            positive = policy.counts[0][policy.counts[0] > 0]
            best_fixed_loss = -sum(positive * np.log(positive / horizon))
            self.assertLessEqual(loss - best_fixed_loss, math.log(math.comb(horizon + 2, 2)) + 1e-12)

    def test_seed_replays_online_choices_and_metrics(self):
        first = run_online(4, 4.0, 30, 20, 123, "fixed_gap")
        self.assertEqual(first, run_online(4, 4.0, 30, 20, 123, "fixed_gap"))
        self.assertNotEqual(first[1], run_online(4, 4.0, 30, 20, 124, "fixed_gap")[1])

    def test_all_deterministic_paper_numbers(self):
        rows, _ = compare_with_paper(DATA_DIR, simulated_protocol=False)
        failed = [r for r in rows if r["kind"] in ("exact", "below") and r["status"] != "MATCH"]
        self.assertEqual(failed, [], msg=str(failed[:3]))

    @unittest.skipUnless((DATA_DIR / "cost_comparison" / "summary.csv").is_file(), "no results folder")
    def test_exported_tables_match_results_and_welfare_identity(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            make_tables(DATA_DIR, output)
            exact = read_csv(output / "table_1.csv")
            self.assertEqual(len(exact), 5)
            for row in exact:
                self.assertAlmostEqual(float(row["match"]) - float(row["cost"]), float(row["welfare"]), places=12)
                self.assertAlmostEqual(sum(float(row[k]) for k in ("p_A", "p_B", "p_outside")), 1.0, places=12)
            observed = {row["policy"]: row for row in read_csv(output / "table_2.csv")}
            for row in read_csv(DATA_DIR / "cost_comparison" / "summary.csv"):
                self.assertEqual(float(observed[row["policy"]][row["case"] + "_mean"]), float(row["regret_mean"]))
                self.assertEqual(float(observed[row["policy"]][row["case"] + "_se"]), float(row["regret_se"]))

    def test_invalid_simulation_counts_fail_before_running(self):
        for kwargs in ({"runs": 1}, {"samples": 0}, {"sizes": (1,)}, {"seed": -1}):
            with self.assertRaises(ValueError):
                run_many_items("unused", **kwargs)
        with self.assertRaises(TypeError):
            run_many_items("unused", horizon=2.5)
        with self.assertRaises(ValueError):
            GridSearchAware(2, 0.3, grid=[])
        for cost in (-1, np.inf, np.nan):
            with self.assertRaises(ValueError):
                inverse_ein(cost)
        with self.assertRaises(ValueError):
            ordered_statistics([4, np.nan], [0.01, 0.3])
        self.assertFalse(Path("unused").exists())


if __name__ == "__main__":
    unittest.main()
