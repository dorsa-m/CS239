"""Build the standalone notebook from the package modules and tests.

The notebook ``Limited_Consideration.ipynb`` contains the same code as
``limited_consideration/`` (one section per module) so that it runs on its
own, without importing this repository. Edit the modules, then run:

    python tools/build_notebook.py

``tests/test_notebook_sync.py`` fails if the notebook is out of date.
"""

import ast
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "limited_consideration"
NOTEBOOK = ROOT / "Limited_Consideration.ipynb"

# (section title, module path) in execution order.
SECTIONS = [
    ("Protocol: seeds, run sizes and versions", PACKAGE / "config.py"),
    ("Shared data utilities", PACKAGE / "utils.py"),
    ("Two-item consumer search model", PACKAGE / "search.py"),
    ("Search over many items", PACKAGE / "catalog.py"),
    ("Learning policies and baselines", PACKAGE / "policies.py"),
    ("Experiment 1: two-item study (Figure 2)", PACKAGE / "experiments" / "two_item.py"),
    ("Experiment 2: moderate cost and grid learner (Table 2)", PACKAGE / "experiments" / "cost_comparison.py"),
    ("Experiment 3: many items (Figure 3)", PACKAGE / "experiments" / "many_items.py"),
    ("Figures 1-3", PACKAGE / "figures.py"),
    ("Tables 1-2", PACKAGE / "tables.py"),
    ("Every number in the paper", PACKAGE / "paper_targets.py"),
    ("Pipeline", PACKAGE / "pipeline.py"),
]
TESTS = [
    ROOT / "tests" / "test_search_model.py",
    ROOT / "tests" / "test_policies.py",
    ROOT / "tests" / "test_many_items.py",
    ROOT / "tests" / "test_cost_comparison.py",
    ROOT / "tests" / "test_reproducibility.py",
]

INTRO = """# Limited User Consideration: complete reproduction

This notebook regenerates **every simulation, figure and table** in the paper
*Limited User Consideration* from scratch. It is standalone: all model,
learning, experiment, plotting and test code is below, and it needs only the
packages in `requirements.txt`. All data are synthetic, so nothing is downloaded.

**How to run.** Install `requirements.txt`, open this notebook from the
repository folder (outputs are written next to it), choose `MODE` in the
first code cell, then *Restart Kernel and Run All Cells*.

| `MODE` | What it does | Time (4-core laptop) |
|---|---|---|
| `"full"` (default) | Published protocol: 1,000 runs x 20,000 rounds per setting | about 6 minutes |
| `"quick"` | Same methods, smaller runs, catalogs n <= 8 | about 15 seconds |
| `"saved"` | Rebuilds figures and tables from the pre-computed `reference/` folder | about 10 seconds |

**What produces what.**

| Paper item | Section below | Output |
|---|---|---|
| Figure 1 (feedback loop) | Figures 1-3 | `artifacts/<mode>/figures/feedback_loop.{pdf,png}` |
| Figure 2, Section 6 two-item results | Experiment 1 | `results/<mode>/two_item/`, `artifacts/<mode>/figures/paper_review_overview.*` |
| Table 1, Sections 1, 4-5, Appendices A-B | Search model (exact) | `artifacts/<mode>/tables/table_1.*`, `analytical_values.json` |
| Table 2, Section 6.1, Appendix F | Experiment 2 | `results/<mode>/cost_comparison/`, `artifacts/<mode>/tables/table_2.*` |
| Figure 3, Section 6.2, Appendices D-E | Experiment 3 | `results/<mode>/many_items/`, `artifacts/<mode>/figures/many_items.*` |
| All of the above, number by number | Every number in the paper | `artifacts/<mode>/paper_comparison.md` |

Learners observe only the display and the final choice; the search-aware
learners additionally know the search model and costs. Online SEs are across
independent runs; static SEs use paired consumer outcomes.

*This notebook is generated from the `limited_consideration/` package by
`tools/build_notebook.py`; the package and the notebook contain the same code.*"""

SETUP = '''# Configuration. Choose the mode here (or set the LC_MODE environment variable).
import os

MODE = os.environ.get("LC_MODE", "full")  # "full", "quick" or "saved"

# Many small likelihood products run faster with one BLAS thread (set before NumPy loads).
for _name in ("OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_name, "1")

{imports}

from IPython.display import Image, Markdown, display

if MODE not in ("full", "quick", "saved"):
    raise ValueError(f"MODE must be 'full', 'quick' or 'saved', not {{MODE!r}}.")
ROOT = Path.cwd()  # outputs go to ROOT/results, ROOT/artifacts; saved mode reads ROOT/reference'''

RUN = '''# Run the experiments for MODE, build all figures and tables, and check every paper number.
check_environment()  # warns if package versions differ from requirements.txt
DATA, ARTIFACTS = folders(MODE, ROOT)
report = reproduce(MODE, root=ROOT)
print(json.dumps(report, indent=2))'''

TEST_RUN = '''# Run the numerical checks against the outputs of this run.
test_classes = [SearchModelTests, PolicyTests, ManyItemTests, CostComparisonTests, ReproductionTests]
suite = unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromTestCase(c) for c in test_classes)
test_log = io.StringIO()
outcome = unittest.TextTestRunner(stream=test_log, verbosity=1).run(suite)
if not outcome.wasSuccessful():
    raise AssertionError(test_log.getvalue())
print(f"{outcome.testsRun} numerical checks passed ({len(outcome.skipped)} skipped).")'''

COMPARE = '''# Paper numbers: counts by status, then any value that was not an exact match.
rows = read_csv(ARTIFACTS / "paper_comparison.csv")
counts = report["paper_comparison"]
print(", ".join(f"{status}: {count}" for status, count in counts.items()))
if MODE == "quick":
    print("Quick mode: simulation targets are SKIPPED (different protocol); exact targets are checked.")
others = [r for r in rows if r["status"] not in ("MATCH", "SKIPPED")]
if others:
    display(Markdown("\\n".join(["| Target | Paper | Reproduced | Status |", "|---|---|---|---|"]
        + [f"| {r['key']} | {r['paper']} | {float(r['reproduced']):.6g} | {r['status']} |" for r in others])))
if counts["MISMATCH"]:
    raise AssertionError(f"{counts['MISMATCH']} paper numbers were not reproduced; see paper_comparison.md")
print(f"Full table: {(ARTIFACTS / 'paper_comparison.md').relative_to(ROOT)}")'''

SHOW = '''# Display both tables and all three figures.
for number, title in [(1, "Exact choice probabilities and welfare"), (2, "Mean welfare regret at T (SE)")]:
    display(Markdown(f"### Table {number}: {title}"))
    display(Markdown((ARTIFACTS / "tables" / f"table_{number}.md").read_text()))
for number, name in FIGURE_FILES.items():
    display(Markdown(f"### Figure {number}"))
    display(Image(filename=str(ARTIFACTS / "figures" / f"{name}.png"), width=900))'''


def split_module(path):
    """Return (docstring, absolute import lines, body without imports/docstring/main guard)."""
    source = path.read_text(encoding="utf-8")
    tree = ast.parse(source)
    lines = source.splitlines()
    drop, imports = set(), []
    docstring = ast.get_docstring(tree) or ""
    body = tree.body
    if body and isinstance(body[0], ast.Expr) and isinstance(getattr(body[0], "value", None), ast.Constant):
        drop.update(range(body[0].lineno - 1, body[0].end_lineno))
    for node in body:
        is_import = isinstance(node, (ast.Import, ast.ImportFrom))
        is_main = isinstance(node, ast.If) and "__main__" in ast.unparse(node.test)
        if is_import or is_main:
            drop.update(range(node.lineno - 1, node.end_lineno))
        if isinstance(node, ast.Import) or (isinstance(node, ast.ImportFrom) and node.level == 0 and node.module != "tests"):
            imports.append(ast.unparse(node))
    kept = [line for i, line in enumerate(lines) if i not in drop]
    text = "\n".join(kept).strip("\n")
    while "\n\n\n\n" in text:
        text = text.replace("\n\n\n\n", "\n\n\n")
    return docstring, imports, text


def markdown_cell(text):
    """Notebook markdown cell."""
    return {"cell_type": "markdown", "metadata": {}, "source": text.splitlines(keepends=True)}


def code_cell(text):
    """Notebook code cell without outputs."""
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": text.splitlines(keepends=True),
    }


def build():
    """Assemble the notebook dictionary."""
    module_cells, all_imports = [], ["import io", "import unittest"]
    for number, (title, path) in enumerate(SECTIONS, start=1):
        docstring, imports, body = split_module(path)
        all_imports += imports
        relative = path.relative_to(ROOT).as_posix()
        module_cells.append(markdown_cell(f"## {number}. {title}\n\n*Source: `{relative}`*\n\n{docstring}"))
        module_cells.append(code_cell(body))
    test_cells = []
    for path in TESTS:
        docstring, imports, body = split_module(path)
        all_imports += [i for i in imports if "limited_consideration" not in i]
        # The notebook sets DATA_DIR to the current run instead of reference/.
        body = "\n".join(
            "DATA_DIR = DATA  # results folder of this run" if line.startswith("DATA_DIR = ") else line
            for line in body.splitlines()
            if not line.startswith("# Results folder for the export test")
        )
        test_cells.append(code_cell(body.strip("\n")))
    imports = [i for i in dict.fromkeys(all_imports) if "limited_consideration" not in i and i != "import os"]
    stdlib = sorted(i for i in imports if i.split()[1].split(".")[0] not in {"numpy", "scipy", "matplotlib"})
    third = sorted(i for i in imports if i not in stdlib)
    setup = SETUP.format(imports="\n".join(stdlib) + "\n\n" + "\n".join(third))
    n = len(SECTIONS)
    cells = [markdown_cell(INTRO), code_cell(setup), *module_cells]
    cells += [
        markdown_cell(f"## {n + 1}. Run everything\n\nRuns the three studies for `MODE` (skipped in saved mode), writes figures and tables, and compares every reported number with the paper. Full mode prints progress every 5,000 rounds."),
        code_cell(RUN),
        markdown_cell(f"## {n + 2}. Numerical checks\n\nIndependent quadrature and simulated search, closed-form probabilities, feedback restrictions, likelihood updates, tie rules, the prediction-regret bound, seed replay, table exports and input validation (source: `tests/`)."),
        *test_cells,
        code_cell(TEST_RUN),
        markdown_cell(f"## {n + 3}. Comparison with the paper\n\n`MATCH` means the reproduced value rounds to the printed one. With the pinned package versions every target should match; other versions may give `CONSISTENT` (within Monte Carlo error)."),
        code_cell(COMPARE),
        markdown_cell(f"## {n + 4}. Tables and figures"),
        code_cell(SHOW),
    ]
    for index, cell in enumerate(cells):
        cell["id"] = f"cell-{index:02d}"  # stable ids (required by nbformat 4.5)
    return {
        "cells": cells,
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python", "pygments_lexer": "ipython3"},
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }


def code_signature(notebook):
    """Concatenated code-cell sources, used to test that the notebook is in sync."""
    return "\n".join("".join(c["source"]) for c in notebook["cells"] if c["cell_type"] == "code")


def main():
    """Write the notebook (or, with --check, exit 1 if it is out of date)."""
    notebook = build()
    if "--check" in sys.argv:
        current = json.loads(NOTEBOOK.read_text(encoding="utf-8"))
        same = code_signature(current) == code_signature(notebook)
        print("Notebook is up to date." if same else "Notebook is out of date: run tools/build_notebook.py")
        return 0 if same else 1
    NOTEBOOK.write_text(json.dumps(notebook, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {NOTEBOOK.relative_to(ROOT)} with {len(notebook['cells'])} cells.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
