"""The tables of ``results/summary.md`` and of the README, from the results files."""

from __future__ import annotations

import math
import statistics
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass

from study import METHODS, RODLIFT_VERSION
from study.compute import AZIZ_CASES, AZIZ_LIMITS, CHIERICI_CASES, SEED
from study.results import Rows
from study.wells import AzizWell, ChiericiWell, aziz, chierici, espanol

MINUS, DASH, DAGGER = "\u2212", "\u2013", "\u2020"  # the signs of the tables

PRINTED_AZIZ = {
    "aziz_govier_fogarasi": "Aziz et al.'s method",
    "orkiszewski": "Orkiszewski",
    "hagedorn_brown": "Hagedorn & Brown (Espanol's results)",
    "duns_ros": "Duns & Ros (Espanol's results)",
}
#: The methods of rodlift that are set against each column of errors of Table 1 of Aziz
#: et al.: the method of that name and, where rodlift keeps one, its modified form.
AGAINST_PRINTED_AZIZ = {
    "aziz_govier_fogarasi": ("aziz_govier_fogarasi",),
    "orkiszewski": ("orkiszewski", "orkiszewski_modified"),
    "hagedorn_brown": ("hagedorn_brown_modified", "hagedorn_brown"),
    "duns_ros": ("duns_ros",),
}
PRINTED_CHIERICI = "Chierici et al.'s method"
#: The two errors of a well are close within this many points, and far apart beyond that many.
CLOSE, FAR = 2.0, 10.0


@dataclass(frozen=True)
class Stats:
    n: int
    mean: float
    mean_abs: float


def _some(values: list[float]) -> Stats:
    return Stats(len(values), statistics.fmean(values), statistics.fmean(abs(v) for v in values))


def _stats(values: list[float]) -> Stats | None:
    return _some(values) if values else None


@dataclass(frozen=True)
class Agreement:
    """The errors of a method of rodlift against those that a paper prints, well by well."""

    printed: Stats
    ours: Stats
    #: Median of the absolute difference of the two errors of a well, points of error.
    median: float
    #: Wells where the two errors are within ``CLOSE`` points, and more than ``FAR`` apart.
    close: int
    far: int


def agreement(printed: dict[int, float], ours: dict[int, float]) -> Agreement | None:
    """Over the wells that have both errors; ``None`` if there is none."""
    wells = sorted(printed.keys() & ours.keys())
    if not wells:
        return None
    apart = [abs(ours[w] - printed[w]) for w in wells]
    return Agreement(
        printed=_some([printed[w] for w in wells]),
        ours=_some([ours[w] for w in wells]),
        median=statistics.median(apart),
        close=sum(a <= CLOSE for a in apart),
        far=sum(a > FAR for a in apart),
    )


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


def quantile(values: Sequence[float], share: float) -> float:
    """The value that ``share`` of ``values`` are below, between two of them by a line."""
    ordered = sorted(values)
    place = (len(ordered) - 1) * share
    below = math.floor(place)
    above = min(below + 1, len(ordered) - 1)
    return ordered[below] + (place - below) * (ordered[above] - ordered[below])


@dataclass(frozen=True)
class OverDraws:
    """The mean absolute error of a method over the draws, %, and its place among the methods."""

    #: The draws where the method gives a pressure in every well; it has no place in another.
    draws: int
    #: The values that 5 %, half and 95 % of those draws are below.
    low: float
    median: float
    high: float
    #: The draws where the method is the closest of all, and among the three closest.
    first: int
    first_three: int
    #: Its best and its worst place in a draw.
    best: int
    worst: int


class Draws:
    """The errors of the draws, by draw, method and well, from the rows of their file."""

    def __init__(self, rows: Rows) -> None:
        self.errors: dict[int, dict[str, dict[int, float]]] = defaultdict(lambda: defaultdict(dict))
        self.wells: set[int] = set()
        for row in rows:
            draw, well = int(row["draw"]), int(row["well"])
            self.wells.add(well)
            for method in METHODS:
                if row[method]:
                    self.errors[draw][method][well] = float(row[method])

    def mean_abs(self) -> dict[int, dict[str, float]]:
        """By draw, the mean absolute error of each method that gives a pressure in every well."""
        return {
            draw: {
                method: statistics.fmean(abs(error) for error in errors.values())
                for method, errors in by_method.items()
                if len(errors) == len(self.wells)
            }
            for draw, by_method in sorted(self.errors.items())
        }

    def over(self) -> dict[str, OverDraws]:
        """Each method over the draws; a method that has a place in none is left out.

        The place of a method in a draw is 1 for the smallest mean absolute error among the
        methods that give a pressure in every well; two methods of one error share a place.
        """
        errors: dict[str, list[float]] = defaultdict(list)
        places: dict[str, list[int]] = defaultdict(list)
        for by_method in self.mean_abs().values():
            for method, error in by_method.items():
                errors[method].append(error)
                places[method].append(1 + sum(other < error for other in by_method.values()))
        return {
            method: OverDraws(
                draws=len(errors[method]),
                low=quantile(errors[method], 0.05),
                median=quantile(errors[method], 0.5),
                high=quantile(errors[method], 0.95),
                first=sum(place == 1 for place in places[method]),
                first_three=sum(place <= 3 for place in places[method]),
                best=min(places[method]),
                worst=max(places[method]),
            )
            for method in METHODS
            if method in errors
        }

    def spread(self, methods: Sequence[str]) -> tuple[float, float, float]:
        """How the spread of the errors of a well splits: the methods, the draws, the rest.

        For each well, the errors of ``methods`` in the draws make a table. Its sum of
        squares about its mean is that of the means of the methods, plus that of the means
        of the draws, plus a rest where the two act together. The three shares are those of
        the sums over the wells. Each method gives a pressure in every well of every draw.
        """
        between_methods = between_draws = whole = 0.0
        draws = sorted(self.errors)
        for well in sorted(self.wells):
            table = [[self.errors[draw][method][well] for draw in draws] for method in methods]
            mean = statistics.fmean(error for row in table for error in row)
            of_methods = [statistics.fmean(row) for row in table]
            of_draws = [statistics.fmean(column) for column in zip(*table, strict=True)]
            between_methods += len(draws) * math.fsum((m - mean) ** 2 for m in of_methods)
            between_draws += len(methods) * math.fsum((d - mean) ** 2 for d in of_draws)
            whole += math.fsum((error - mean) ** 2 for row in table for error in row)
        rest = whole - between_methods - between_draws
        return between_methods / whole, between_draws / whole, rest / whole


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


def _limits(name: str, digits: int) -> str:
    low, high = AZIZ_LIMITS[name]
    return f"{low:.{digits}f} to {high:.{digits}f}"


def _draws_table(
    errors: _Errors, draws: Draws, wells: list[int], methods: list[str], count: int
) -> list[str]:
    """One row for each of ``methods``: its error in the base case and over the draws."""
    over = draws.over()
    lines = [
        f"| Method | Base case | Half of the draws below | 90 % of the draws between "
        f"| The closest, draws of {count} | Among the three closest | Places |",
        "|---|--:|--:|--:|--:|--:|--:|",
    ]
    for method in methods:
        base = errors.stats(AZIZ_CASES[0].name, method, wells)
        cell = DASH if base is None else f"{base.mean_abs:.1f}"
        if base is not None and base.n != len(wells):
            cell += f" ({base.n})"
        found = over.get(method)
        if found is None:
            lines.append(f"| {errors.name(method)} | {cell} " + f"| {DASH} " * 5 + "|")
            continue
        places = (
            f"{found.best}" if found.best == found.worst else f"{found.best}{DASH}{found.worst}"
        )
        some = "" if found.draws == count else f" ({found.draws})"
        lines.append(
            f"| {errors.name(method)} | {cell} | {found.median:.1f}{some} "
            f"| {found.low:.1f}{DASH}{found.high:.1f} "
            f"| {found.first} | {found.first_three} | {places} |"
        )
    return lines


def _spread_table(draws: Draws) -> list[str]:
    """The shares of the spread, for every method with a place and for those ever the closest."""
    over = draws.over()
    count = len(draws.errors)
    whole = [method for method, found in over.items() if found.draws == count]
    closest = [method for method in whole if over[method].first]
    lines = [
        "| Methods | Between the methods, % | Between the draws, % | The two together, % |",
        "|---|--:|--:|--:|",
    ]
    for label, methods in (
        (f"The {len(whole)} that give a pressure in every well of every draw", whole),
        (f"The {len(closest)} that are the closest in at least one draw", closest),
    ):
        if len(methods) > 1:
            shares = " | ".join(f"{100.0 * share:.1f}" for share in draws.spread(methods))
            lines.append(f"| {label} | {shares} |")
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


#: A column of printed errors: its label, the error of each well, the methods of rodlift.
Printed = tuple[str, dict[int, float], tuple[str, ...]]


def _printed_aziz(wells: list[AzizWell]) -> list[Printed]:
    """The four columns of errors of Table 1, over the wells that the paper does not question."""
    out: list[Printed] = []
    for method, methods in AGAINST_PRINTED_AZIZ.items():
        errors = {w.no: w.printed[method] for w in wells if not w.questioned}
        printed = {no: error for no, error in errors.items() if error is not None}
        out.append((PRINTED_AZIZ[method], printed, methods))
    return out


def _printed_chierici(wells: list[ChiericiWell]) -> list[Printed]:
    printed = {w.case: w.err_dp_pct for w in wells if not w.annulus}
    return [(PRINTED_CHIERICI, printed, ("chierici",))]


def espanol_errors(wells: list[AzizWell]) -> dict[str, dict[int, float]]:
    """The errors of the program of Espanol, Holmes & Brown (1969), by method and well.

    They are errors of the bottom-hole pressure, over the wells of Espanol that Aziz et al.
    do not question, under the numbers that Aziz et al. give them.
    """
    table = {w.no: w for w in espanol()}
    out: dict[str, dict[int, float]] = defaultdict(dict)
    for well in wells:
        if well.ident.startswith("E") and not well.questioned:
            source = table[int(well.ident[1:])]
            for method in source.dp_calc_psi:
                out[method][well.no] = source.bhp_error(method)
    return dict(out)


def _two_programs(errors: _Errors, case: str, wells: list[AzizWell]) -> list[str]:
    """The method of Orkiszewski in two programs of the time, and in rodlift."""
    theirs = espanol_errors(wells)["orkiszewski"]
    printed = {w.no: w.printed["orkiszewski"] for w in wells if w.no in theirs}
    aziz_program = {no: error for no, error in printed.items() if error is not None}
    pairs = [("The program of Espanol et al. and that of Aziz et al.", theirs, aziz_program)]
    for method in AGAINST_PRINTED_AZIZ["orkiszewski"]:
        ours = {no: e for no, e in errors.errors[case][method].items() if no in theirs}
        pairs.append((f"`{method}` and the program of Aziz et al.", ours, aziz_program))
        pairs.append((f"`{method}` and the program of Espanol et al.", ours, theirs))
    lines = [
        f"| The two that are compared | Wells | Median difference, points "
        f"| Wells within {CLOSE:g} points | Wells more than {FAR:g} points apart |",
        "|---|--:|--:|--:|--:|",
    ]
    for label, one, other in pairs:
        found = agreement(other, one)
        if found is not None:
            lines.append(
                f"| {label} | {found.ours.n} | {found.median:.1f} | {found.close} | {found.far} |"
            )
    return lines


def _against_printed(
    errors: _Errors, case: str, columns: list[Printed], paper: str | None = None
) -> list[str]:
    """One row for each method of rodlift that is set against a column of printed errors."""
    head = "" if paper is None else "| Paper "
    lines = [
        f"{head}| Errors printed for | rodlift's method | Wells | Printed, % | rodlift, % "
        f"| Median difference, points | Wells within {CLOSE:g} points "
        f"| Wells more than {FAR:g} points apart |",
        ("" if paper is None else "|---") + "|---|---|--:|--:|--:|--:|--:|--:|",
    ]
    for label, printed, methods in columns:
        for method in methods:
            found = agreement(printed, errors.errors[case][method])
            if found is None:
                continue
            lines.append(
                ("" if paper is None else f"| {paper} ")
                + f"| {label} | `{method}` | {found.ours.n} "
                f"| {_signed(found.printed.mean)} / {found.printed.mean_abs:.1f} "
                f"| {_signed(found.ours.mean)} / {found.ours.mean_abs:.1f} "
                f"| {found.median:.1f} | {found.close} | {found.far} |"
            )
    return lines


def _against_printed_by_case(
    errors: _Errors, cases: list[str], columns: list[Printed]
) -> list[str]:
    """The median difference from the printed errors with each set of assumptions."""
    lines = [
        "| Errors printed for | rodlift's method | " + " | ".join(cases) + " |",
        "|---|---|" + "--:|" * len(cases),
    ]
    for label, printed, methods in columns:
        for method in methods:
            cells = []
            for case in cases:
                found = agreement(printed, errors.errors[case][method])
                cells.append(DASH if found is None else f"{found.median:.1f}")
            lines.append(f"| {label} | `{method}` | " + " | ".join(cells) + " |")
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
        f"edit by hand. rodlift {RODLIFT_VERSION}.",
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
    drawn = Draws(rows["aziz_draw_errors"])
    count, in_wells = len(drawn.errors), len(a_sets["usable"])
    gravity, top = _limits("gas_sg", 2), _limits("top_f", 0)
    gradient, surface = _limits("gradient_f_per_100ft", 1), f"{AZIZ_CASES[0].surface_f:.0f}"
    out += [
        "",
        f"### What the paper does not give, drawn {count} times",
        "",
        "The cases above change one assumption at a time. Here the three that are numbers",
        f"change together, {count} times. Each draw takes a gas gravity of {gravity}, a wellhead",
        f"temperature of {top} °F and a temperature gradient of {gradient} °F per 100 ft,",
        "each as likely anywhere between its two ends, and independent of the other two. The",
        f"ends are those of the variations above, and {surface} °F is the temperature that the",
        "study takes for the surface. The pressures stay absolute. What each draw takes is in",
        f"`aziz_draws.csv`: the numbers of NumPy's PCG64 generator with the seed {SEED}.",
        "",
        f"In each draw, the mean absolute error of a method is that of the {in_wells} wells, and",
        "the methods that give a pressure in every well are ranked by it. The table gives that",
        "error in the base case, the value that half of the draws are below, and the two that",
        "5 % and 95 % of them are below; then the draws where the method is the closest of all",
        "and among the three closest, and its best and worst place in a draw. In brackets:",
        "after the base case, the wells in which the method gave a pressure, where it gave none",
        "in some; after the middle value, the draws in which it has a place, where it has none",
        "in some. The error of each well in each draw is in `aziz_draw_errors.csv`.",
        "",
        *_draws_table(az, drawn, a_sets["usable"], az.ranked(base, a_sets["usable"]), count),
        "",
        "How much do the methods differ in a well, and how much do the assumptions move them?",
        "For each well, the errors of the methods in the draws make a table, a row for each",
        "method and a column for each draw. The sum of the squares of its distances from its",
        "mean splits in three: what the means of the rows have, what the means of the columns",
        "have, and a rest, where a method answers to a draw otherwise than the others do. The",
        f"shares below are those of the sums over the {in_wells} wells.",
        "",
        *_spread_table(drawn),
    ]
    out += [
        "",
        "### rodlift against the errors that the paper prints, base case",
        "",
        "Table 1 prints, for each well, the error of four methods: the authors' own, that of",
        "Orkiszewski, and those of Hagedorn & Brown and of Duns & Ros, whose results the paper",
        "takes from Espanol, Holmes & Brown (1969) (p. 42). Those two columns are the errors of",
        "the bottom-hole pressure that follow from the pressure drops of Table 2 of that paper",
        '(`data/espanol1969_table2.csv`), whose Hagedorn & Brown "was modified in two ways"',
        "(its third page): they are the errors of a modified form of the method. Each column is",
        "set here against the method of rodlift of the same name, and against its modified form",
        "where rodlift keeps one, over the wells that the paper does not question, where it",
        "prints an error and rodlift gives a pressure. *Printed* and *rodlift* are the mean",
        "error / the mean absolute error. *Median difference* is the median, over the wells, of",
        "the absolute difference between the two errors of a well, in points of error.",
        "",
        *_against_printed(az, base, _printed_aziz(azw)),
        "",
        "### Median difference from the printed errors in each case, points",
        "",
        "The same median with each variation of what the paper does not give.",
        "",
        *_against_printed_by_case(az, [c.name for c in AZIZ_CASES], _printed_aziz(azw)),
        "",
        "### Two programs of the method of Orkiszewski, base case",
        "",
        "Espanol et al. also ran the method of Orkiszewski, which Aziz et al. programmed",
        "themselves. Over the wells of Espanol that Aziz et al. do not question, the errors of",
        "the bottom-hole pressure of the two programs of the time are set against each other,",
        "and those of rodlift against each: how far apart two programs of one published method",
        "were in these wells.",
        "",
        *_two_programs(az, base, azw),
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
        f"### rodlift against the errors that the paper prints, {c_base}",
        "",
        "Table 2 prints the error of the authors' own method in each well. It is set here",
        "against rodlift's `chierici`, whose fluid is that of rodlift's correlations (below),",
        "as in the wells of Aziz et al.; then the median difference with each assumption of",
        "the inside diameters.",
        "",
        *_against_printed(ch, c_base, _printed_chierici(chw)),
        "",
        *_against_printed_by_case(ch, [c.name for c in CHIERICI_CASES], _printed_chierici(chw)),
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


def readme_printed(rows: dict[str, Rows]) -> str:
    """The table of the README against the errors that the two papers print, base cases."""
    az, ch = _Errors(rows["aziz"], "error_pct"), _Errors(rows["chierici"], "dp_error_pct")
    lines = _against_printed(az, AZIZ_CASES[0].name, _printed_aziz(aziz()), "Aziz et al.")
    lines += _against_printed(
        ch, CHIERICI_CASES[0].name, _printed_chierici(chierici()), "Chierici et al."
    )[2:]
    return "\n".join(lines) + "\n"


#: How many methods the table of the draws of the README has: the closest in the base case.
README_DRAWS = 10


def readme_draws(rows: dict[str, Rows]) -> str:
    """The table of the README over the draws: the ten closest methods of the base case."""
    az, drawn = _Errors(rows["aziz"], "error_pct"), Draws(rows["aziz_draw_errors"])
    wells = _aziz_subsets(aziz())["usable"]
    methods = az.ranked(AZIZ_CASES[0].name, wells)[:README_DRAWS]
    return "\n".join(_draws_table(az, drawn, wells, methods, len(drawn.errors))) + "\n"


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
