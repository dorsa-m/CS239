"""Reproduction code for "Limited User Consideration" (search-aware ranking).

The package is organised by concern:

* ``utils``            - CSV I/O, Monte Carlo summaries, input validation.
* ``search``           - two-item Gumbel search model: reservation values,
                         exact choice probabilities, welfare, analytical bounds.
* ``catalog``          - closed-form evaluation and direct simulation of optimal
                         search for any number of items (Appendix E).
* ``policies``         - learning policies (MNL sorter variants, conversion UCB1,
                         uniform, search-aware MLEs, oracle).
* ``experiments``      - the three simulation studies of Section 6.
* ``figures``/``tables`` - Figures 1-3 and Tables 1-2.
* ``paper_targets``    - every number printed in the paper and a checker.
* ``pipeline``         - one-call orchestration used by the notebook and scripts.
"""

import os

# Many small likelihood products run faster with a single BLAS thread. This must
# be set before NumPy is first imported; users can still override it.
for _name in ("OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_name, "1")

__version__ = "1.0.0"
