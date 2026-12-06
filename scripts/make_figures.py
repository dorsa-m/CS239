"""Regenerate Figures 1-3, Tables 1-2 and the paper comparison from saved results.

Usage (from the repository root):
    python scripts/make_figures.py [--mode full|quick|saved]

"saved" reads the pre-computed reference/ folder, so no simulation is needed.
"""

import argparse

import _bootstrap  # noqa: F401  (sets sys.path before the package import)

from limited_consideration.paper_targets import compare_with_paper
from limited_consideration.pipeline import folders, make_assets


def main(argv=None):
    """Build all figures and tables for the chosen results folder."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--mode", choices=("full", "quick", "saved"), default="full")
    mode = parser.parse_args(argv).mode
    data_dir, artifacts_dir = folders(mode, _bootstrap.ROOT)
    make_assets(data_dir, artifacts_dir)
    _, counts = compare_with_paper(data_dir, artifacts_dir, simulated_protocol=mode != "quick")
    print("Paper comparison:", counts)


if __name__ == "__main__":
    main()
