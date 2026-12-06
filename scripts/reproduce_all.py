"""Reproduce every simulation, figure and table in the paper, then check all numbers.

Usage (from the repository root):
    python scripts/reproduce_all.py            # full protocol, ~5 min on 4 cores
    python scripts/reproduce_all.py --quick    # small-scale smoke run, ~15 s
    python scripts/reproduce_all.py --saved    # figures/tables from reference/ only
"""

import argparse
import json
import sys

import _bootstrap  # noqa: F401  (sets sys.path before the package import)

from limited_consideration.config import check_environment
from limited_consideration.pipeline import reproduce


def main(argv=None):
    """Parse arguments, run the pipeline and exit nonzero on any paper mismatch."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--quick", action="store_true", help="small-scale version of every experiment")
    group.add_argument("--saved", action="store_true", help="rebuild outputs from reference/ without simulating")
    args = parser.parse_args(argv)
    mode = "quick" if args.quick else "saved" if args.saved else "full"
    check_environment()
    report = reproduce(mode, root=_bootstrap.ROOT)
    print(json.dumps(report, indent=2))
    mismatches = report["paper_comparison"]["MISMATCH"]
    if mismatches:
        print(f"{mismatches} paper numbers were not reproduced; see artifacts/{mode}/paper_comparison.md")
        return 1
    print(f"All checked paper numbers reproduced; see artifacts/{mode}/paper_comparison.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
