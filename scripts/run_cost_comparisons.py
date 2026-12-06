"""Moderate-cost and grid-learner comparisons (Section 6.1, Table 2, Appendix F).

Usage (from the repository root):
    python scripts/run_cost_comparisons.py [--quick]

Writes results/<mode>/cost_comparison/. Run scripts/make_figures.py afterwards (or
scripts/reproduce_all.py for everything) to regenerate figures and tables.
"""

import argparse

import _bootstrap  # noqa: F401  (sets sys.path before the package import)

from limited_consideration.config import check_environment
from limited_consideration.pipeline import folders, run_experiments


def main(argv=None):
    """Run the cost_comparison study in full or quick mode."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--quick", action="store_true", help="small-scale version with separate outputs")
    mode = "quick" if parser.parse_args(argv).quick else "full"
    check_environment()
    data_dir, _ = folders(mode, _bootstrap.ROOT)
    run_experiments(mode, data_dir, stages=("cost_comparison",))


if __name__ == "__main__":
    main()
