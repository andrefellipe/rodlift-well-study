"""The tables of ``results/summary.md`` and of the README, from the results files."""

from __future__ import annotations

import statistics
from collections import defaultdict
from dataclasses import dataclass

from study import METHODS, RODLIFT_COMMIT
from study.compute import AZIZ_CASES, CHIERICI_CASES
from study.results import Rows
from study.wells import AzizWell, ChiericiWell, aziz, chierici

MINUS, DASH, DAGGER = "\u2212", "\u2013", "\u2020"  # the signs of the tables

PRINTED_AZIZ = {
    "aziz_govier_fogarasi": "Aziz et al.'s method",
    "orkiszewski": "Orkiszewski",
    "hagedorn_brown": "Hagedorn & Brown (Espanol's results)",
    "duns_ros": "Duns & Ros (Espanol's results)",
}


@dataclass(frozen=True)
class Stats:
    n: int
    mean: float
    mean_abs: float


def _stats(values: list[float]) -> Stats | None:
    if not values:
        return None
    return Stats(len(values), statistics.fmean(values), statistics.fmean(abs(v) for v in values))


def _signed(value: float) -> str:
    text = f"{value:+.1f}"
    return "0.0" if text in ("+0.0", "-0.0") else text.replace("-", MINUS)


def _pair(stats: Stats | None, of: int) -> str:
    if stats is None:
        return DASH
    text = f"{_signed(stats.mean)} / {stats.mean_abs:.1f}"
    return text if stats.n == of else f"{text} ({stats.n})"


class _Errors:
    """Errors by case, method and well, from the rows of a results file."""

    def __init__(self, rows: Rows, column: str) -> None:
        self.errors: dict[str, dict[str, dict[int, float]]] = defaultdict(lambda: defaultdict(dict))
        self.failed: dict[str, dict[str, dict[int, str]]] = defaultdict(lambda: defaultdict(dict))
        self.warned: dict[str, dict[str, set[int]]] = defaultdict(lambda: defaultdict(set))
        inclined: dict[str, set[str]] = defaultdict(set)
        for row in rows:
            case, method, well = row["case"], row["method"], int(row["well"])
            if row["status"] == "ok":
                self.errors[case][method][well] = float(row[column])
            else:
                self.failed[case][method][well] = row["status"]
            if "CorrelationRangeWarning" in row["warnings"]:
                self.warned[case][method].add(well)
            if row["status"] == "ok":
                inclined[method].add(row["outside_inclinations"])
        #: The methods for pipelines: rodlift warns, in every vertical well where they
        #: give a pressure, that the inclination is outside their range.
        self.pipelines = {m for m, flags in inclined.items() if flags == {"1"}}

    def name(self, method: str) -> str:
        return f"`{method}` {DAGGER}" if method in self.pipelines else f"`{method}`"

    def stats(self, case: str, method: str, wells: list[int]) -> Stats | None:
        found = self.errors[case][method]
        return _stats([found[w] for w in wells if w in found])

    def ranked(self, case: str, wells: list[int]) -> list[str]:
        """By mean absolute error; a method that gives no pressure in some wells, after."""

        def key(method: str) -> tuple[bool, float, str]:
            stats = self.stats(case, method, wells)
            if stats is None:
                return (True, float("inf"), method)
            return (stats.n < len(wells), stats.mean_abs, method)

        return sorted(METHODS, key=key)


def _aziz_subsets(wells: list[AzizWell]) -> dict[str, list[int]]:
    usable = [w.no for w in wells if not w.questioned]
    low = [w.no for w in wells if not w.questioned and w.p_top_psi <= 300.0]
    return {"usable": usable, "low": low}


def _chierici_subsets(wells: list[ChiericiWell]) -> dict[str, list[int]]:
    tubing = [w for w in wells if not w.annulus]
    slow = [w for w in tubing if w.qo_m3d < 150.0]
    return {
        "all": [w.case for w in tubing],
        "slow": [w.case for w in slow],
        "slow_light": [w.case for w in slow if w.api >= 20.0],
    }


def _method_table(
    errors: _Errors, case: str, wells: list[int], printed: list[tuple[str, Stats | None]]
) -> list[str]:
    lines = [
        "| Method | Wells | Mean error, % | Mean absolute error, % | Wells with a range warning |",
        "|---|--:|--:|--:|--:|",
    ]
    for method in errors.ranked(case, wells):
        stats = errors.stats(case, method, wells)
        warned = len(errors.warned[case][method] & set(wells))
        if stats is None:
            lines.append(f"| {errors.name(method)} | 0 | {DASH} | {DASH} | {warned} |")
            continue
        lines.append(
            f"| {errors.name(method)} | {stats.n} | {_signed(stats.mean)} "
            f"| {stats.mean_abs:.1f} | {warned} |"
        )
    for label, stats in printed:
        if stats is not None:
            lines.append(
                f"| *printed: {label}* | {stats.n} | {_signed(stats.mean)} "
                f"| {stats.mean_abs:.1f} | |"
            )
    return lines


def _failures(errors: _Errors, case: str, wells: list[int]) -> list[str]:
    lines = []
    for method in METHODS:
        by_status: dict[str, list[int]] = defaultdict(list)
        for well, status in sorted(errors.failed[case][method].items()):
            if well in wells:
                by_status[status].append(well)
        for status, failed in sorted(by_status.items()):
            listed = ", ".join(str(w) for w in failed)
            lines.append(
                f"- `{method}` gives no pressure in {len(failed)} "
                f"well{'s' if len(failed) > 1 else ''}, with the status "
                f"`{status}`: {listed}."
            )
    return lines


def render(rows: dict[str, Rows]) -> str:
    """The whole of ``results/summary.md``."""
    azw, chw = aziz(), chierici()
    az, ch = _Errors(rows["aziz"], "error_pct"), _Errors(rows["chierici"], "dp_error_pct")
    a_sets, c_sets = _aziz_subsets(azw), _chierici_subsets(chw)
    by_no = {w.no: w for w in azw}
    by_case = {w.case: w for w in chw}
    base, c_base = AZIZ_CASES[0].name, CHIERICI_CASES[0].name

    def printed_aziz(wells: list[int]) -> list[tuple[str, Stats | None]]:
        out = []
        for method, label in PRINTED_AZIZ.items():
            values = [by_no[w].printed[method] for w in wells]
            out.append((label, _stats([v for v in values if v is not None])))
        return out

    def printed_chierici(wells: list[int]) -> list[tuple[str, Stats | None]]:
        return [("Chierici et al.'s method", _stats([by_case[w].err_dp_pct for w in wells]))]

    out = [
        "# Results",
        "",
        "Generated by `uv run python -m study run` from the files of this directory; do not",
        f"edit by hand. rodlift at commit `{RODLIFT_COMMIT[:7]}`.",
        "",
        "The error of a method in a well is (calculated - measured) / measured, in per cent: of",
        "the bottom-hole pressure for the wells of Aziz et al., and of the pressure drop from",
        "the wellhead to the bottom for those of Chierici et al., as each paper gives it.",
        '"Printed" rows are the errors that the paper gives, over the same wells. A method',
        "that gives no pressure in a well leaves it out of its means; the *Wells* column says",
        "how many it was computed in. *Wells with a range warning* counts the wells where",
        "the method gave a `CorrelationRangeWarning`: an input outside the range of its data.",
        "Methods are ranked by their mean absolute error, those that give no pressure in some",
        f"wells after the others. {DAGGER} marks a method developed for pipelines: rodlift warns",
        "in every well that a vertical pipe is outside its range of inclinations.",
        "",
        "## Aziz, Govier & Fogarasi (1972)",
        "",
        f"### The {len(a_sets['usable'])} wells that the paper does not question, base case",
        "",
        *_method_table(az, base, a_sets["usable"], printed_aziz(a_sets["usable"])),
        "",
        *_failures(az, base, a_sets["usable"]),
        "",
        f"### The {len(a_sets['low'])} of them with 300 psi or less at the wellhead, base case",
        "",
        *_method_table(az, base, a_sets["low"], printed_aziz(a_sets["low"])),
        "",
        f"### Mean absolute error in each case, %, over the {len(a_sets['usable'])} wells",
        "",
        "| Method | " + " | ".join(c.name for c in AZIZ_CASES) + " |",
        "|---|" + "--:|" * len(AZIZ_CASES),
    ]
    for method in az.ranked(base, a_sets["usable"]):
        cells = []
        for case in AZIZ_CASES:
            stats = az.stats(case.name, method, a_sets["usable"])
            cell = DASH if stats is None else f"{stats.mean_abs:.1f}"
            if stats is not None and stats.n != len(a_sets["usable"]):
                cell += f" ({stats.n})"
            cells.append(cell)
        out.append(f"| {az.name(method)} | " + " | ".join(cells) + " |")
    out.append(
        "| *closest* | "
        + " | ".join(f"`{az.ranked(c.name, a_sets['usable'])[0]}`" for c in AZIZ_CASES)
        + " |"
    )
    out += [
        "",
        "## Chierici, Ciucci & Sclocchi (1974)",
        "",
        f"### The {len(c_sets['all'])} wells that flow up the tubing, {c_base}",
        "",
        *_method_table(ch, c_base, c_sets["all"], printed_chierici(c_sets["all"])),
        "",
        *_failures(ch, c_base, c_sets["all"]),
        "",
        f"### The {len(c_sets['slow'])} of them with less than 150 m³/d of oil, {c_base}",
        "",
        *_method_table(ch, c_base, c_sets["slow"], printed_chierici(c_sets["slow"])),
        "",
        f"### The {len(c_sets['slow_light'])} of those with an oil of 20 °API or more, {c_base}",
        "",
        *_method_table(ch, c_base, c_sets["slow_light"], printed_chierici(c_sets["slow_light"])),
        "",
        f"### Mean absolute error with each assumption of the inside diameters, %, "
        f"over the {len(c_sets['all'])} wells",
        "",
        "| Method | " + " | ".join(c.name for c in CHIERICI_CASES) + " |",
        "|---|" + "--:|" * len(CHIERICI_CASES),
    ]
    for method in ch.ranked(c_base, c_sets["all"]):
        cells = []
        for chierici_case in CHIERICI_CASES:
            stats = ch.stats(chierici_case.name, method, c_sets["all"])
            cell = DASH if stats is None else f"{stats.mean_abs:.1f}"
            if stats is not None and stats.n != len(c_sets["all"]):
                cell += f" ({stats.n})"
            cells.append(cell)
        out.append(f"| {ch.name(method)} | " + " | ".join(cells) + " |")
    out += [
        "",
        "### rodlift's correlations against the measured oils",
        "",
        "The fluid of each well is rodlift's `BlackOil` of the API gravity, separator gas",
        "gravity, GOR and water cut of the tables, with its default correlations: it is not",
        "fitted to the measured bubble point, formation volume factor and viscosity of",
        "Table 1. Here are both, at the bottom-hole temperature, for an oil with the measured",
        "solution GOR at the bubble point: the bubble point, then the formation volume",
        "factor and the viscosity at the measured bubble point.",
        "",
        "| Well | Bubble point, kgf/cm², measured | rodlift | Bo, measured | rodlift "
        "| Viscosity, cP, measured | rodlift |",
        "|--:|--:|--:|--:|--:|--:|--:|",
    ]
    for row in rows["fluids"]:
        out.append(
            f"| {row['well']} | {row['pb_measured_kgcm2a']} "
            f"| {float(row['pb_rodlift_kgcm2a']):.0f} "
            f"| {row['bo_measured']} | {float(row['bo_rodlift']):.3f} "
            f"| {row['muo_measured_cp']} | {float(row['muo_rodlift_cp']):.2f} |"
        )
    return "\n".join(out).replace("\n\n\n", "\n\n") + "\n"


def readme_table(rows: dict[str, Rows]) -> str:
    """The table of the README: each method in the four groups of wells, base cases."""
    az, ch = _Errors(rows["aziz"], "error_pct"), _Errors(rows["chierici"], "dp_error_pct")
    a_sets, c_sets = _aziz_subsets(aziz()), _chierici_subsets(chierici())
    base, c_base = AZIZ_CASES[0].name, CHIERICI_CASES[0].name
    groups = (
        (az, base, a_sets["usable"]),
        (az, base, a_sets["low"]),
        (ch, c_base, c_sets["all"]),
        (ch, c_base, c_sets["slow"]),
    )
    lines = [
        f"| Method | Aziz et al., {len(a_sets['usable'])} wells "
        f"| Aziz et al., {len(a_sets['low'])} wells at 300 psi or less at the wellhead "
        f"| Chierici et al., {len(c_sets['all'])} wells "
        f"| Chierici et al., {len(c_sets['slow'])} wells under 150 m³/d |",
        "|---|--:|--:|--:|--:|",
    ]
    for method in az.ranked(base, a_sets["usable"]):
        cells = [_pair(e.stats(c, method, w), len(w)) for e, c, w in groups]
        lines.append(f"| {az.name(method)} | " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"
