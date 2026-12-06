"""Experiment protocol: master seeds, run sizes for each mode, and pinned versions.

Every stochastic process in the package draws from a NumPy ``Generator`` that is
derived from one of the master seeds below (via ``SeedSequence.spawn``), so a
run is fully determined by its mode and these constants.
"""

import platform
import warnings
from importlib.metadata import PackageNotFoundError, version

# Master seeds (Appendices C, D and F of the paper).
SEED_TWO_ITEM = 20261207  # Section 6 two-item study, Figure 2.
SEED_MANY_ITEMS = 20261208  # Section 6.2 many-item study, Figure 3.
SEED_COST_COMPARISON = 20261209  # Table 2: moderate cost uses 20261209, main cost 20261210.

# Run sizes. "full" is the published protocol; "quick" keeps every method and
# output file but shrinks horizons, run counts and catalog sizes.
PROTOCOLS = {
    "full": {
        "two_item": {"horizon": 20000, "seeds": 1000},
        "cost_comparison": {"horizon": 20000, "runs": 1000},
        "many_items": {
            "sizes": (2, 4, 8, 16, 32, 64),
            "horizon": 20000,
            "runs": 1000,
            "samples": 500000,
        },
    },
    "quick": {
        "two_item": {"horizon": 2000, "seeds": 20},
        "cost_comparison": {"horizon": 1000, "runs": 30},
        "many_items": {"sizes": (2, 4, 8), "horizon": 1000, "runs": 100, "samples": 50000},
    },
}
MODES = ("full", "quick", "saved")

# Versions used to produce reference/ and the paper. Other versions should give
# statistically equivalent results, but bit-for-bit equality is only expected
# with these (NumPy's random streams are not guaranteed stable across releases).
PINNED_VERSIONS = {"numpy": "2.3.4", "scipy": "1.16.2", "matplotlib": "3.10.7"}


def check_environment(strict=False):
    """Compare installed package versions with the pinned ones.

    Returns a dict of mismatches ``{package: (installed, pinned)}``. With
    ``strict=True`` a mismatch raises ``RuntimeError``; otherwise it only warns,
    because results remain valid up to Monte Carlo error.
    """
    mismatches = {}
    for package, pinned in PINNED_VERSIONS.items():
        try:
            installed = version(package)
        except PackageNotFoundError as error:
            raise ImportError(
                f"{package} is not installed. Run: pip install -r requirements.txt"
            ) from error
        if installed != pinned:
            mismatches[package] = (installed, pinned)
    if mismatches:
        details = ", ".join(f"{p} {i} (pinned {w})" for p, (i, w) in mismatches.items())
        message = (
            f"Package versions differ from requirements.txt: {details}. Results should agree "
            "with the paper within Monte Carlo error, but not necessarily bit for bit."
        )
        if strict:
            raise RuntimeError(message)
        warnings.warn(message, stacklevel=2)
    return mismatches


def environment_record():
    """Return interpreter and package versions for the saved run metadata."""
    record = {"python": platform.python_version(), "platform": platform.platform()}
    for package in PINNED_VERSIONS:
        record[package] = version(package)
    return record
