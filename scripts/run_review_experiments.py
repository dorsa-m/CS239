"""Two-item study (Section 6, Figure 2): 1,000 runs x 20,000 rounds; --quick uses 20 runs x 2,000 rounds.

Usage (from the repository root):
    python scripts/run_review_experiments.py [--quick]

Writes results/<mode>/two_item/. Run scripts/make_figures.py afterwards (or
scripts/reproduce_all.py for everything) to regenerate figures and tables.
"""

import argparse

import _bootstrap  # noqa: F401  (sets sys.path before the package import)

from limited_consideration.config import check_environment
from limited_consideration.pipeline import folders, run_experiments


def main(argv=None):
    """Run the two_item study in full or quick mode."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--quick", action="store_true", help="small-scale version with separate outputs")
    mode = "quick" if parser.parse_args(argv).quick else "full"
    check_environment()
    data_dir, _ = folders(mode, _bootstrap.ROOT)
    run_experiments(mode, data_dir, stages=("two_item",))


if __name__ == "__main__":
    main()
