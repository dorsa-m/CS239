"""End-to-end orchestration shared by the notebook and the command-line scripts.

Folder layout (relative to the repository root):

    results/<mode>/{two_item,cost_comparison,many_items}/   raw simulation outputs
    artifacts/<mode>/figures/                               Figures 1-3 (PDF, PNG)
    artifacts/<mode>/tables/                                Tables 1-2 (CSV, MD, TeX)
    artifacts/<mode>/paper_comparison.{md,csv}              every paper number checked
    reference/                                              pre-computed full results
"""

import csv
import json
import math
import platform
import time
from pathlib import Path

from .config import MODES, PROTOCOLS, SEED_COST_COMPARISON, SEED_MANY_ITEMS, SEED_TWO_ITEM
from .experiments.cost_comparison import run_cost_comparisons
from .experiments.many_items import run_many_items
from .experiments.two_item import run_two_item_experiments
from .figures import make_figures
from .paper_targets import compare_with_paper
from .search import GumbelSearchEnvironment, analytical_comparisons, exact_review_quantities
from .tables import make_tables

STAGES = ("two_item", "cost_comparison", "many_items")

# Files compared field by field with reference/ after a full run.
REFERENCE_FILES = (
    "two_item/main_summary.csv",
    "two_item/checkpoints.csv",
    "two_item/cost_sweep.csv",
    "two_item/initialization_summary.csv",
    "two_item/seed_results.csv",
    "cost_comparison/summary.csv",
    "cost_comparison/checkpoints.csv",
    "cost_comparison/static_outcomes.csv",
    "cost_comparison/conversion_cost_sweep.csv",
    "cost_comparison/seed_results.csv",
    "many_items/static.csv",
    "many_items/online.csv",
    "many_items/checkpoints.csv",
    "many_items/seed_results.csv",
)


def folders(mode, root="."):
    """Return (data_dir, artifacts_dir) for a mode; "saved" reads reference/."""
    if mode not in MODES:
        raise ValueError(f"mode must be one of {MODES}, got {mode!r}.")
    root = Path(root)
    data_dir = root / "reference" if mode == "saved" else root / "results" / mode
    return data_dir, root / "artifacts" / mode


def run_experiments(mode, data_dir, stages=STAGES):
    """Run the selected simulation studies with the protocol for ``mode``.

    Returns a dict of wall-clock seconds per stage.
    """
    if mode not in PROTOCOLS:
        raise ValueError(f"Experiments run in 'full' or 'quick' mode, not {mode!r}.")
    unknown = set(stages) - set(STAGES)
    if unknown:
        raise ValueError(f"Unknown stages {sorted(unknown)}; choose from {STAGES}.")
    protocol, data_dir = PROTOCOLS[mode], Path(data_dir)
    jobs = {
        "two_item": lambda: run_two_item_experiments(
            data_dir / "two_item", seed=SEED_TWO_ITEM, **protocol["two_item"]
        ),
        "cost_comparison": lambda: run_cost_comparisons(
            data_dir / "cost_comparison", seed=SEED_COST_COMPARISON, **protocol["cost_comparison"]
        ),
        "many_items": lambda: run_many_items(
            data_dir / "many_items", seed=SEED_MANY_ITEMS, **protocol["many_items"]
        ),
    }
    seconds = {}
    for name in STAGES:
        if name not in stages:
            continue
        started = time.perf_counter()
        print(f"Running {name} ({mode})...", flush=True)
        jobs[name]()
        seconds[name] = time.perf_counter() - started
        print(f"Finished {name} in {seconds[name]:.1f} s", flush=True)
    return seconds


def make_assets(data_dir, artifacts_dir):
    """Create Figures 1-3, Tables 1-2 and analytical_values.json from a run."""
    data_dir, artifacts_dir = Path(data_dir), Path(artifacts_dir)
    required = [
        "two_item/checkpoints.csv",
        "two_item/cost_sweep.csv",
        "two_item/main_summary.json",
        "many_items/static.csv",
        "many_items/online.csv",
        "cost_comparison/summary.csv",
    ]
    missing = [name for name in required if not (data_dir / name).is_file()]
    if missing:
        raise FileNotFoundError(
            f"Missing {', '.join(missing)} in {data_dir}. Run all three studies first "
            "(or use mode='saved' with the reference/ folder)."
        )
    make_figures(data_dir, artifacts_dir / "figures")
    make_tables(data_dir, artifacts_dir / "tables")
    model = GumbelSearchEnvironment()
    numbers = {**analytical_comparisons(model), **exact_review_quantities(model)}
    (artifacts_dir / "analytical_values.json").write_text(json.dumps(numbers, indent=2) + "\n")
    print(f"Wrote 3 figures and 2 tables to {artifacts_dir}", flush=True)


def verify_against_reference(actual_dir, reference_dir, rtol=1e-8, atol=1e-10):
    """Compare every row and field of the result CSVs with ``reference_dir``.

    With the pinned environment and default seeds a full run should reproduce
    the reference up to floating-point rounding. Raises ``ValueError`` at the
    first difference; returns a summary dict otherwise.
    """
    actual_dir, reference_dir = Path(actual_dir), Path(reference_dir)
    checked = 0
    for name in REFERENCE_FILES:
        with (reference_dir / name).open(newline="") as stream:
            expected = list(csv.DictReader(stream))
        with (actual_dir / name).open(newline="") as stream:
            obtained = list(csv.DictReader(stream))
        if len(obtained) != len(expected):
            raise ValueError(f"{name}: row count differs. Use mode='full' with the default seeds.")
        for index, (left, right) in enumerate(zip(expected, obtained), start=2):
            if left.keys() != right.keys():
                raise ValueError(f"{name}: columns differ.")
            for key in left:
                try:
                    first, second = float(left[key]), float(right[key])
                except ValueError:
                    matches = left[key] == right[key]
                else:
                    matches = math.isclose(first, second, rel_tol=rtol, abs_tol=atol)
                    checked += 1
                if not matches:
                    raise ValueError(
                        f"{name}, row {index}, {key}: expected {left[key]}, got {right[key]}."
                    )
    return {"status": "passed", "files": len(REFERENCE_FILES), "numeric_fields": checked, "rtol": rtol, "atol": atol}


def reproduce(mode="full", root=".", stages=STAGES):
    """Run experiments (unless ``mode='saved'``), build assets and check the paper.

    Returns a dict with timings, paper-comparison counts and, for full runs
    with a reference/ folder, the reference verification summary.
    """
    started = time.perf_counter()
    data_dir, artifacts_dir = folders(mode, root)
    if mode == "saved" and not data_dir.is_dir():
        raise FileNotFoundError(
            f"{data_dir} not found. Saved mode needs the reference/ folder; "
            "use mode='full' or 'quick' to generate data instead."
        )
    seconds = run_experiments(mode, data_dir, stages) if mode != "saved" else {}
    stage_started = time.perf_counter()
    make_assets(data_dir, artifacts_dir)
    seconds["figures_and_tables"] = time.perf_counter() - stage_started
    _, counts = compare_with_paper(data_dir, artifacts_dir, simulated_protocol=mode != "quick")
    report = {"mode": mode, "paper_comparison": counts}
    reference = Path(root) / "reference"
    if mode == "full" and reference.is_dir() and data_dir.resolve() != reference.resolve():
        report["reference_verification"] = verify_against_reference(data_dir, reference)
    report.update(
        python=platform.python_version(),
        platform=platform.platform(),
        stage_seconds=seconds,
        total_seconds=time.perf_counter() - started,
    )
    (artifacts_dir / "runtime.json").write_text(json.dumps(report, indent=2) + "\n")
    return report
