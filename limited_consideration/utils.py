"""Shared data utilities: CSV I/O, Monte Carlo summaries, and input validation.

CSV files keep unrounded values. Summary functions compute means, across-run
standard errors (SE), and the normal 1.96-SE intervals used in the paper; no
records are ever filtered.
"""

import csv
import math
from numbers import Integral
from pathlib import Path

import numpy as np


def write_csv(path, records):
    """Write records (dicts with identical keys) to ``path``; skip empty input."""
    records = list(records)
    if not records:
        return
    with Path(path).open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)


def read_csv(path):
    """Read a CSV written by :func:`write_csv` as a list of string-valued dicts."""
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"Missing result file {path}. Run the experiments first.")
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def summarize_runs(values):
    """Return the mean, across-run SD and SE, 95% normal interval, and q10/q90."""
    mean = float(np.mean(values))
    sd = float(np.std(values, ddof=1)) if len(values) > 1 else 0.0
    se = sd / np.sqrt(len(values))
    return {
        "mean": mean,
        "sd": sd,
        "se": float(se),
        "ci95_lower": mean - 1.96 * se,
        "ci95_upper": mean + 1.96 * se,
        "q10": float(np.quantile(values, 0.1)),
        "q90": float(np.quantile(values, 0.9)),
    }


def validate_count(name, value, minimum=1):
    """Reject non-integer or too-small simulation sizes before expensive work."""
    if isinstance(value, bool) or not isinstance(value, Integral):
        raise TypeError(f"{name} must be an integer, got {value!r}.")
    if value < minimum:
        raise ValueError(f"{name} must be at least {minimum}, got {value}.")


def mean_and_se(values):
    """Return the across-run mean and its Monte Carlo standard error."""
    values = np.asarray(values, float)
    return float(values.mean()), float(values.std(ddof=1) / math.sqrt(len(values)))


def mean_se_record(values):
    """Return ``{"mean", "se"}`` for one learning checkpoint."""
    mean, standard_error = mean_and_se(values)
    return {"mean": mean, "se": standard_error}
