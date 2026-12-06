"""Every number reported in the paper, and a checker that compares a run to them.

Each target records where the number appears, the value exactly as printed,
the rounding unit implied by the printed precision, and how to compute it
from the model or from a results folder.

Status codes:
    MATCH       reproduced value rounds to the printed value.
    CONSISTENT  differs from the printed value but within 3 * sqrt(2) Monte
                Carlo SEs (two independent estimates of the same mean), or
                within 20% for printed standard errors. Expected only when
                package versions differ from the pinned ones.
    MISMATCH    neither of the above.
    SKIPPED     simulation targets in quick mode (different protocol).

Figure targets use the full-precision coordinates embedded in the paper's
TikZ source, so they test the plotted data to about ten significant digits.
"""

import json
import math
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Callable, Optional

import numpy as np

from .catalog import symmetric_laws
from .search import GumbelSearchEnvironment, analytical_comparisons, ein, exact_review_quantities
from .utils import read_csv, write_csv


@dataclass(frozen=True)
class Target:
    """One reported number.

    Attributes:
        key: short identifier.
        location: where it appears in the paper.
        printed: the value as printed (string, without LaTeX thousands commas).
        compute: function(ResultSet) -> (value, se or None), in printed units.
        kind: "exact" (deterministic), "sim" (Monte Carlo mean), "se"
            (a printed standard error) or "below" (printed as an upper bound).
        unit: rounding unit; defaults to the printed number of decimals.
    """

    key: str
    location: str
    printed: str
    compute: Callable
    kind: str = "exact"
    unit: Optional[float] = None

    @property
    def value(self):
        """Printed value as a float."""
        return float(self.printed)

    @property
    def rounding_unit(self):
        """Explicit unit or 10^-(printed decimals)."""
        if self.unit is not None:
            return self.unit
        text = self.printed.lower().split("e")[0]
        decimals = len(text.split(".")[1]) if "." in text else 0
        exponent = int(self.printed.lower().split("e")[1]) if "e" in self.printed.lower() else 0
        return 10.0 ** (exponent - decimals)


class ResultSet:
    """Lazy, cached access to the CSV/JSON outputs of one run folder."""

    def __init__(self, data_dir):
        """Point at a folder with two_item/, cost_comparison/ and many_items/."""
        self.data_dir = Path(data_dir)
        self._cache = {}

    def _rows(self, relative):
        """Read and cache one CSV file."""
        if relative not in self._cache:
            self._cache[relative] = read_csv(self.data_dir / relative)
        return self._cache[relative]

    def two_item(self, policy, metric, scale=1.0):
        """Final-round (mean, SE) of a two-item metric."""
        for row in self._rows("two_item/main_summary.csv"):
            if row["policy"] == policy and row["metric"] == metric:
                return scale * float(row["mean"]), scale * float(row["se"])
        raise KeyError((policy, metric))

    def cost(self, case, policy, field, scale=1.0):
        """(value, SE) of a Table 2 summary field; SE from ``<field>_se`` if present."""
        for row in self._rows("cost_comparison/summary.csv"):
            if row["case"] == case and row["policy"] == policy:
                stem = field.removesuffix("_mean")
                se = row.get(f"{stem}_se")
                return scale * float(row[field]), (scale * float(se) if se else None)
        raise KeyError((case, policy))

    def static(self, family, n, field):
        """A field of the many-item static results."""
        for row in self._rows("many_items/static.csv"):
            if row["family"] == family and int(row["n"]) == n:
                return float(row[field])
        raise KeyError((family, n))

    def online(self, family, n, policy, field, scale=1.0):
        """(value, SE) of a many-item online summary field."""
        for row in self._rows("many_items/online.csv"):
            if row["family"] == family and int(row["n"]) == n and row["policy"] == policy:
                se_field = {"regret": "regret_se", "average_gap": "average_gap_se"}.get(
                    field, "wrong_estimate_se" if field == "wrong_estimate_fraction" else None
                )
                se = float(row[se_field]) * scale if se_field and row[se_field] else None
                return scale * float(row[field]), se
        raise KeyError((family, n, policy))


# ---------------------------------------------------------------------------
# Deterministic quantities (no simulation output needed).
# ---------------------------------------------------------------------------


@lru_cache(maxsize=None)
def _main():
    """Exact statistics, analytical comparisons and review quantities, main cost."""
    env = GumbelSearchEnvironment()
    return env, analytical_comparisons(env), exact_review_quantities(env)


@lru_cache(maxsize=None)
def _moderate():
    """Exact statistics at c2 = 0.30."""
    env = GumbelSearchEnvironment(rank_costs=(0.01, 0.3))
    return env.exact_statistics(0), env.exact_statistics(1)


def _exact(fn):
    """Wrap a zero-argument calculation as a target computation (no SE)."""
    return lambda results: (fn(), None)


def _table_1_targets():
    """Table 1: 5 rows x 7 numeric columns."""
    rows = [
        ("(0,0)", (0.0, 0.0), 0, ["0.667", "0.167", "0.167", "1.39", "2.369", "0.000", "2.369"]),
        ("(.01,.30) AB", (0.01, 0.3), 0, ["0.737", "0.078", "0.184", "2.24", "2.277", "0.069", "2.208"]),
        ("(.01,.30) BA", (0.01, 0.3), 1, ["0.645", "0.177", "0.177", "1.29", "2.346", "0.265", "2.082"]),
        ("(.01,1.97) AB", (0.01, ein(4)), 0, ["0.800", "1e-8", "0.200", "19.79", "2.187", "0.010", "2.177"]),
        ("(.01,1.97) BA", (0.01, ein(4)), 1, ["0.135", "0.433", "0.433", "-1.17", "1.585", "0.276", "1.309"]),
    ]
    columns = ["P(A)", "P(B)", "P(0)", "fitted gap", "match", "cost", "welfare"]
    targets = []
    for label, costs, display, printed in rows:
        env = GumbelSearchEnvironment(rank_costs=costs)

        def value(column, env=env, display=display):
            s = env.exact_statistics(display)
            return {
                "P(A)": s["choice_probabilities"][0],
                "P(B)": s["choice_probabilities"][1],
                "P(0)": s["choice_probabilities"][2],
                "fitted gap": s["fitted_mnl_log_gap"],
                "match": s["gross_utility"],
                "cost": s["search_cost"],
                "welfare": s["welfare"],
            }[column]

        for column, text in zip(columns, printed):
            kind = "below" if text == "1e-8" else "exact"
            targets.append(
                Target(
                    f"table1 {label} {column}",
                    "Table 1",
                    text,
                    (lambda results, c=column, f=value: (f(c), None)),
                    kind,
                )
            )
    return targets


def _analytical_targets():
    """Numbers in Sections 1, 4, 5 and Appendices A-B and E."""
    env, comp, rev = _main()
    ab, ba = env.exact_statistics(0), env.exact_statistics(1)
    m_ab, m_ba = _moderate()
    rho = max(comp["rankwise_hellinger_affinities"])
    x = [
        ("intro P_BA(A) %", "Sec. 1", "13.5", lambda: 100 * ba["choice_probabilities"][0]),
        ("intro P_BA(B) %", "Sec. 1", "43.3", lambda: 100 * ba["choice_probabilities"][1]),
        ("main cost c2 = Ein(4)", "Eq. (6)", "1.97", lambda: ein(4)),
        ("main cost c2 (Sec. 6.2)", "Sec. 6.2", "1.9673", lambda: ein(4)),
        ("fitted gap log(a/b)", "Sec. 4", "-1.17", lambda: ba["fitted_mnl_log_gap"]),
        ("true gap log 4", "Sec. 4", "1.39", lambda: math.log(4)),
        ("match gain M(AB)-M(BA)", "Eq. (8)", ".602", lambda: comp["gross_utility_gap"]),
        ("cost saving K(BA)-K(AB)", "Eq. (8)", ".266", lambda: comp["excess_search_cost_BA"]),
        ("welfare gap Delta", "Eq. (8)", ".868", lambda: comp["net_welfare_gap"]),
        ("share of loss from match %", "Sec. 4", "69.3", lambda: 100 * comp["gross_utility_gap"] / comp["net_welfare_gap"]),
        ("kappa (B priority lock-in)", "Sec. 4", ".689", lambda: comp["greedy_lock_probability"]),
        ("kappa/2 (neutral)", "Sec. 4", ".345", lambda: rev["neutral_priority_never_leave_BA_probability"]),
        ("lower bound slope, B priority", "Sec. 4", ".598", lambda: comp["greedy_expected_net_regret_linear_lower_bound"]),
        ("lower bound slope, neutral", "Sec. 4", ".299", lambda: comp["greedy_expected_net_regret_linear_lower_bound"] / 2),
        ("conversion AB", "Sec. 5", ".800", lambda: rev["conversion_probabilities_AB_BA"][0]),
        ("conversion BA", "Sec. 5", ".567", lambda: rev["conversion_probabilities_AB_BA"][1]),
        ("c2=.30 conversion BA %", "Sec. 5", "82.3", lambda: 100 * (1 - m_ba["choice_probabilities"][2])),
        ("c2=.30 conversion AB %", "Sec. 5", "81.6", lambda: 100 * (1 - m_ab["choice_probabilities"][2])),
        ("c2=.30 welfare advantage of AB", "Sec. 5", ".126", lambda: m_ab["welfare"] - m_ba["welfare"]),
        ("c2=.30 added inspection cost of BA", "Sec. 5", ".196", lambda: m_ba["search_cost"] - m_ab["search_cost"]),
        ("c2=.30 match gain of BA", "Sec. 5", ".070", lambda: m_ba["gross_utility"] - m_ab["gross_utility"]),
        ("Hellinger affinity rho", "Prop. 1", ".883", lambda: rho),
        ("search-aware regret bound", "Prop. 1", "7.39", lambda: comp["aware_expected_net_regret_upper_bound"]),
        ("AB exposure threshold alpha", "Sec. 5", ".272", lambda: rev["pooled_AB_exposure_threshold"]),
        ("AB exposure threshold alpha", "App. B", ".27153", lambda: rev["pooled_AB_exposure_threshold"]),
        ("min. count drift, eps=.6", "App. B", ".0313", lambda: rev["minimum_choice_drift_under_forced_random"]),
        ("inspection-order switch Ein(4x)", "App. A", ".0397", lambda: rev["inspection_order_switch_cost"]),
        ("reversal threshold", "App. A", "1.36817", lambda: rev["bottom_cost_reversal_threshold"]),
        ("reversal threshold", "Sec. 6", "1.37", lambda: rev["bottom_cost_reversal_threshold"]),
        ("fresh-coin P_bad(1/2)", "App. B", ".242", lambda: rev["fresh_tie_coin_eventual_bad_probability"]),
        ("P(inspect B | AB), main cost", "Sec. 6.1", "2.06e-9", lambda: ab["inspection_probabilities"][1]),
        ("prediction-regret bound log C(T+2,2)", "Sec. 6", "19.1", lambda: math.log(math.comb(20002, 2))),
    ]
    targets = [Target(k, loc, p, _exact(f)) for k, loc, p, f in x]
    for n in (2, 4, 8, 16, 32, 64):
        targets.append(
            Target(
                f"wrong-first-item welfare gap, n={n}",
                "App. E",
                ".867713",
                _exact(lambda n=n: (lambda L: L[0]["welfare"] - L[1]["welfare"])(symmetric_laws(n, 4.0))),
            )
        )
    return targets


# ---------------------------------------------------------------------------
# Simulation outputs.
# ---------------------------------------------------------------------------


def _two_item_targets():
    """Two-item results paragraph, LaTeX macros, and Figure 2 coordinates."""
    T = Target
    pct = 100.0
    return [
        T("neutral MNL wrong order %", "Sec. 6", "36.6", lambda r: r.two_item("mnl_neutral_priority", "wrong_preference_fraction", pct), "sim"),
        T("neutral MNL wrong order SE %", "Sec. 6", "1.52", lambda r: (r.two_item("mnl_neutral_priority", "wrong_preference_fraction", pct)[1], None), "se"),
        T("neutral MNL regret", "Sec. 6", "6350", lambda r: r.two_item("mnl_neutral_priority", "pseudo_regret"), "sim", 10),
        T("neutral MNL regret SE", "Sec. 6", "264", lambda r: (r.two_item("mnl_neutral_priority", "pseudo_regret")[1], None), "se"),
        T("B-priority MNL wrong order %", "Sec. 6", "70.9", lambda r: r.two_item("mnl_b_priority", "wrong_preference_fraction", pct), "sim"),
        T("A-priority MNL wrong order %", "Sec. 6", "0", lambda r: r.two_item("mnl_a_priority", "wrong_preference_fraction", pct), "sim", 1e-9),
        T("B-priority prediction regret (nats)", "Sec. 6", "10.6", lambda r: r.two_item("mnl_b_priority", "prediction_regret"), "sim"),
        T("conversion UCB1 regret", "Sec. 6", "245", lambda r: r.two_item("conversion_ucb1", "pseudo_regret"), "sim"),
        T("conversion UCB1 regret SE", "Sec. 6", "1.77", lambda r: (r.two_item("conversion_ucb1", "pseudo_regret")[1], None), "se"),
        T("search-aware MLE regret", "Sec. 6", "2.58", lambda r: r.two_item("aware_finite_ml", "pseudo_regret"), "sim"),
        T("search-aware MLE regret SE", "Sec. 6", ".10", lambda r: (r.two_item("aware_finite_ml", "pseudo_regret")[1], None), "se"),
        T("forced-random regret", "Sec. 6", "5220", lambda r: r.two_item("mnl_forced_random_06", "pseudo_regret"), "sim", 10),
        T("forced-random regret SE", "Sec. 6", "2.14", lambda r: (r.two_item("mnl_forced_random_06", "pseudo_regret")[1], None), "se"),
        T("forced-random wrong order %", "Sec. 6", "0", lambda r: r.two_item("mnl_forced_random_06", "wrong_preference_fraction", pct), "sim", 1e-9),
        T("fresh-coin wrong order % (macro)", "tex macro", "23.3", lambda r: r.two_item("mnl_random_ties", "wrong_preference_fraction", pct), "sim"),
        T("fresh-coin never left BA % (macro)", "tex macro", "19.4", lambda r: r.two_item("mnl_random_ties", "never_left_BA", pct), "sim"),
        T("A-priority fitted gap (macro)", "tex macro", "9.68", lambda r: r.two_item("mnl_a_priority", "mnl_log_gap"), "sim"),
        T("Fig. 2a B priority, t=T", "Fig. 2a", "12305.10688", lambda r: r.two_item("mnl_b_priority", "pseudo_regret"), "sim"),
        T("Fig. 2a neutral priority, t=T", "Fig. 2a", "6352.131313", lambda r: r.two_item("mnl_neutral_priority", "pseudo_regret"), "sim"),
        T("Fig. 2a conversion UCB1, t=T", "Fig. 2a", "244.6733443", lambda r: r.two_item("conversion_ucb1", "pseudo_regret"), "sim"),
        T("Fig. 2a search-aware MLE, t=T", "Fig. 2a", "2.582313583", lambda r: r.two_item("aware_finite_ml", "pseudo_regret"), "sim"),
        T("Fig. 2a oracle, t=T", "Fig. 2a", "0", lambda r: r.two_item("oracle", "pseudo_regret"), "sim", 1e-9),
        T("Fig. 2b main-example dot", "Fig. 2b", "-1.168403434", _exact(lambda: _main()[0].exact_statistics(1)["fitted_mnl_log_gap"])),
    ]


def _table_2_targets():
    """Table 2 cells, grid estimates, and the ends-wrong LaTeX macros."""
    printed = {
        ("main", "mnl_neutral_priority"): ("6265", "264", 1, 1),
        ("main", "conversion_ucb1"): ("247", "1.75", 1, None),
        ("main", "uniform_rank"): ("8678", "1.93", 1, None),
        ("main", "aware_finite_ml"): ("2.63", "0.10", None, None),
        ("main", "search_aware_grid"): ("3.45", "0.14", None, None),
        ("moderate", "mnl_neutral_priority"): ("0.16", "0.01", None, None),
        ("moderate", "conversion_ucb1"): ("1454", "4.72", 1, None),
        ("moderate", "uniform_rank"): ("1260", "0.28", 1, None),
        ("moderate", "aware_finite_ml"): ("0.23", "0.01", None, None),
        ("moderate", "search_aware_grid"): ("0.23", "0.01", None, None),
    }
    targets = []
    for (case, policy), (mean, se, unit, se_unit) in printed.items():
        targets.append(Target(f"table2 {case} {policy}", "Table 2", mean, lambda r, c=case, p=policy: r.cost(c, p, "regret_mean"), "sim", unit))
        targets.append(Target(f"table2 {case} {policy} SE", "Table 2", se, lambda r, c=case, p=policy: (r.cost(c, p, "regret_mean")[1], None), "se", se_unit))
    for case, a, b in (("main", "1.40", "-0.62"), ("moderate", "1.40", "0.00")):
        targets.append(Target(f"grid theta_A mean, {case}", "Sec. 6.1", a, lambda r, c=case: r.cost(c, "search_aware_grid", "theta_A_mean"), "sim"))
        targets.append(Target(f"grid theta_B mean, {case}", "Sec. 6.1", b, lambda r, c=case: r.cost(c, "search_aware_grid", "theta_B_mean"), "sim"))
    ends = {
        ("main", "mnl_neutral_priority"): "36.1", ("main", "conversion_ucb1"): "0.0",
        ("main", "uniform_rank"): "51.6", ("main", "aware_finite_ml"): "0.0",
        ("main", "search_aware_grid"): "0.0", ("moderate", "mnl_neutral_priority"): "0.0",
        ("moderate", "conversion_ucb1"): "72.8", ("moderate", "uniform_rank"): "47.7",
        ("moderate", "aware_finite_ml"): "0.0", ("moderate", "search_aware_grid"): "0.0",
    }
    for (case, policy), text in ends.items():
        targets.append(Target(f"ends wrong % {case} {policy} (macro)", "tex macro", text, lambda r, c=case, p=policy: r.cost(c, p, "ends_wrong_mean", 100.0), "sim"))
    return targets


# LaTeX macros \Many<Family><N><Quantity> for N in {Two, SixtyFour}.
_MANY_MACROS = {
    ("fixed_gap", 2): dict(Static="0.868", StaticSE="0.0020", ConversionGap="0.233", MNLRegret="5675", MNLAverage="0.284", MNLWrong="32.7", ForcedRegret="5214", ForcedAverage="0.261", ForcedWrong="0.0", UCBRegret="244", UCBAverage="0.012", AwareRegret="1.75", AwareAverage="0.000", AwareWrong="0.0"),
    ("fixed_gap", 64): dict(Static="0.867", StaticSE="0.0020", ConversionGap="0.233", MNLRegret="11750", MNLAverage="0.587", MNLWrong="67.7", ForcedRegret="12042", ForcedAverage="0.602", ForcedWrong="25.7", UCBRegret="12602", UCBAverage="0.630", AwareRegret="6.12", AwareAverage="0.000", AwareWrong="0.0"),
    ("fixed_share", 2): dict(Static="0.870", StaticSE="0.0020", ConversionGap="0.233", MNLRegret="5970", MNLAverage="0.299", MNLWrong="34.4", ForcedRegret="5213", ForcedAverage="0.261", ForcedWrong="0.0", UCBRegret="246", UCBAverage="0.012", AwareRegret="2.11", AwareAverage="0.000", AwareWrong="0.0"),
    ("fixed_share", 64): dict(Static="1.913", StaticSE="0.0006", ConversionGap="0.023", MNLRegret="2.06", MNLAverage="0.000", MNLWrong="0.0", ForcedRegret="22605", ForcedAverage="1.130", ForcedWrong="0.0", UCBRegret="37545", UCBAverage="1.877", AwareRegret="1.99", AwareAverage="0.000", AwareWrong="0.0"),
}
_POLICY_OF = {"MNL": "mnl_neutral", "Forced": "mnl_forced_06", "UCB": "conversion_ucb1", "Aware": "search_aware_mle"}
# Figure 3 coordinates from the TikZ source.
_FIG3_STATIC = {
    "fixed_gap": ["0.8681593261", "0.8701912107", "0.8681206332", "0.8699031692", "0.8706403622", "0.8668654142"],
    "fixed_share": ["0.8702894792", "1.28610373", "1.583984752", "1.762208759", "1.860297285", "1.912706713"],
}
_FIG3_ONLINE = {
    "mnl_neutral": ["0.2837666304", "0.4781448187", "0.5345497581", "0.5857414783", "0.5831503141", "0.5874926965"],
    "mnl_forced_06": ["0.2607128436", "0.4014699326", "0.5029581103", "0.5615182316", "0.5885159903", "0.6020950898"],
    "conversion_ucb1": ["0.01219418628", "0.03659574807", "0.08490804985", "0.178869469", "0.3545498327", "0.630120264"],
    "search_aware_mle": ["8.7595617e-05", "0.0001947147742", "0.0002630037792", "0.000295282699", "0.0003106412173", "0.0003058687964"],
}


def _conversion_gap(family, n):
    """Exact purchase-probability advantage of ranking the premium item first."""
    premium = 4.0 if family == "fixed_gap" else float(2 * n)
    good, bad = symmetric_laws(n, premium)
    return bad["probabilities"][-1] - good["probabilities"][-1]


def _many_item_targets():
    """Section 6.2 text and macros, and every Figure 3 point."""
    targets = []
    for (family, n), macros in _MANY_MACROS.items():
        for name, text in macros.items():
            location = f"Sec. 6.2 / macro Many {family} n={n} {name}"
            if name == "Static":
                compute = lambda r, f=family, n=n: (r.static(f, n, "welfare_gap_mc"), r.static(f, n, "welfare_gap_mc_se"))
            elif name == "StaticSE":
                compute = lambda r, f=family, n=n: (r.static(f, n, "welfare_gap_mc_se"), None)
            elif name == "ConversionGap":
                compute = _exact(lambda f=family, n=n: _conversion_gap(f, n))
            else:
                policy = _POLICY_OF[next(p for p in _POLICY_OF if name.startswith(p))]
                quantity = name[len(next(p for p in _POLICY_OF if name.startswith(p))):]
                field, scale = {"Regret": ("regret", 1.0), "Average": ("average_gap", 1.0), "Wrong": ("wrong_estimate_fraction", 100.0)}[quantity]
                compute = lambda r, f=family, n=n, p=policy, fl=field, s=scale: r.online(f, n, p, fl, s)
            kind = "se" if name == "StaticSE" else ("exact" if name == "ConversionGap" else "sim")
            targets.append(Target(f"many {family} n={n} {name}", location, text, compute, kind))
    sizes = (2, 4, 8, 16, 32, 64)
    for family, values in _FIG3_STATIC.items():
        for n, text in zip(sizes, values):
            targets.append(Target(f"Fig. 3a {family} n={n}", "Fig. 3a", text, lambda r, f=family, n=n: (r.static(f, n, "welfare_gap_mc"), r.static(f, n, "welfare_gap_mc_se")), "sim"))
    for policy, values in _FIG3_ONLINE.items():
        for n, text in zip(sizes, values):
            targets.append(Target(f"Fig. 3b {policy} n={n}", "Fig. 3b", text, lambda r, p=policy, n=n: r.online("fixed_gap", n, p, "average_gap"), "sim"))
    return targets


def all_targets():
    """Return every paper target in reading order."""
    return (
        _table_1_targets()
        + _analytical_targets()
        + _two_item_targets()
        + _table_2_targets()
        + _many_item_targets()
    )


def _status(target, value, se, simulated_protocol):
    """Classify one comparison (see module docstring)."""
    if target.kind in ("sim", "se") and not simulated_protocol:
        return "SKIPPED"
    if value is None or not np.isfinite(value):
        return "MISMATCH"
    if target.kind == "below":
        return "MATCH" if value < target.value else "MISMATCH"
    difference = abs(value - target.value)
    if difference <= 0.5 * target.rounding_unit * (1 + 1e-9) + 1e-15:
        return "MATCH"
    if target.kind == "sim" and se is not None and difference <= 3 * math.sqrt(2) * se:
        return "CONSISTENT"
    if target.kind == "se" and difference <= 0.2 * abs(target.value):
        return "CONSISTENT"
    return "MISMATCH"


def compare_with_paper(data_dir, output_dir=None, simulated_protocol=True):
    """Compare a results folder with every number in the paper.

    Args:
        data_dir: folder with ``two_item/``, ``cost_comparison/``, ``many_items/``.
        output_dir: if given, write ``paper_comparison.csv`` and ``.md`` there.
        simulated_protocol: False for quick runs, which skips simulation targets.

    Returns:
        (rows, counts): per-target records and a status -> count dict.
    """
    results = ResultSet(data_dir)
    rows = []
    for target in all_targets():
        try:
            value, se = target.compute(results)
        except (FileNotFoundError, KeyError) as error:
            if target.kind in ("sim", "se") and not simulated_protocol:
                value, se = None, None
            else:
                raise RuntimeError(f"Cannot compute {target.key}: {error}") from error
        status = _status(target, value, se, simulated_protocol)
        rows.append(
            {
                "key": target.key,
                "location": target.location,
                "kind": target.kind,
                "paper": target.printed,
                "reproduced": "" if value is None else repr(float(value)),
                "mc_se": "" if se is None else repr(float(se)),
                "status": status,
            }
        )
    counts = {s: sum(r["status"] == s for r in rows) for s in ("MATCH", "CONSISTENT", "MISMATCH", "SKIPPED")}
    if output_dir is not None:
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        write_csv(output_dir / "paper_comparison.csv", rows)
        lines = [
            "# Reproduced values versus the paper",
            "",
            "Counts: " + ", ".join(f"{k} {v}" for k, v in counts.items()),
            "",
            "| Target | Where | Paper | Reproduced | MC SE | Status |",
            "|---|---|---|---|---|---|",
        ]
        for r in rows:
            shown = "" if not r["reproduced"] else f"{float(r['reproduced']):.6g}"
            se = "" if not r["mc_se"] else f"{float(r['mc_se']):.3g}"
            paper = f"< {r['paper']}" if r["kind"] == "below" else r["paper"]
            lines.append(f"| {r['key']} | {r['location']} | {paper} | {shown} | {se} | {r['status']} |")
        (output_dir / "paper_comparison.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
        (output_dir / "paper_comparison_counts.json").write_text(json.dumps(counts, indent=2) + "\n")
    return rows, counts
