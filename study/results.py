"""The results files: computed, written, read back and compared."""

from __future__ import annotations

import csv
import math
import multiprocessing
from collections.abc import Callable, Iterable, Iterator
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from study import METHODS
from study.compute import (
    AZIZ_CASES,
    AZIZ_LIMITS,
    CHIERICI_CASES,
    DRAWS,
    aziz_bottom_pressure,
    aziz_draws,
    aziz_error,
    chierici_bottom_pressure,
    chierici_fluid_check,
)
from study.wells import aziz, chierici

RESULTS = Path(__file__).resolve().parent.parent / "results"

Rows = list[dict[str, str]]

_COMMON = ("case", "well", "method", "status")
_WARNINGS = ("warnings", "outside_inclinations")
AZIZ_FIELDS = (*_COMMON, "bhp_psi", "error_pct", *_WARNINGS)
CHIERICI_FIELDS = (*_COMMON, "bhp_kgcm2a", "dp_error_pct", *_WARNINGS)
FLUID_FIELDS = (
    "well",
    "pb_measured_kgcm2a",
    "pb_rodlift_kgcm2a",
    "rs_measured",
    "rs_rodlift",
    "bo_measured",
    "bo_rodlift",
    "muo_measured_cp",
    "muo_rodlift_cp",
)
#: What each draw takes for the three things that Table 1 does not give.
DRAW_FIELDS = ("draw", *AZIZ_LIMITS)
#: The error of each method in a well with the assumptions of a draw, %; empty where the
#: method gives no pressure. A row is one well of one draw.
DRAW_ERROR_FIELDS = ("draw", "well", *METHODS)
FILES = {
    "aziz": AZIZ_FIELDS,
    "chierici": CHIERICI_FIELDS,
    "fluids": FLUID_FIELDS,
    "aziz_draws": DRAW_FIELDS,
    "aziz_draw_errors": DRAW_ERROR_FIELDS,
}
#: Columns compared as numbers, with the largest difference that is not a change. A
#: traverse is accurate to its steps, whose error rodlift estimates at 1e-4 of the
#: pressure: the same traverse on two platforms agrees to about 1e-4, not to the last
#: digit (6e-5 between macOS and Linux). Pressures are compared to 5e-4 of their value;
#: the errors, which follow from them, to 0.2 point; the fluids, which take no steps, to
#: the digits that they are written with.
RELATIVE = {"bhp_psi": 5e-4, "bhp_kgcm2a": 5e-4}
ABSOLUTE = {
    "error_pct": 0.2,
    "dp_error_pct": 0.2,
    "pb_rodlift_kgcm2a": 2e-4,
    "rs_rodlift": 2e-4,
    "bo_rodlift": 2e-6,
    "muo_rodlift_cp": 2e-6,
    # the errors of the draws, a column for each method
    **dict.fromkeys(METHODS, 0.2),
}


def _number(value: float, digits: int) -> str:
    return "" if math.isnan(value) else f"{value:.{digits}f}"


def _aziz_rows(case_number: int) -> Rows:
    """Every well of Aziz et al. by every method, with one case of the assumptions."""
    case = AZIZ_CASES[case_number]
    rows: Rows = []
    for well in aziz():
        for method in METHODS:
            outcome = aziz_bottom_pressure(well, method, case)
            error = (outcome.pressure / well.p_bottom_psi - 1.0) * 100.0
            rows.append(
                {
                    "case": case.name,
                    "well": str(well.no),
                    "method": method,
                    "status": outcome.status,
                    "bhp_psi": _number(outcome.pressure, 3),
                    "error_pct": _number(error, 4),
                    "warnings": outcome.warnings,
                    "outside_inclinations": str(int(outcome.outside_inclinations)),
                }
            )
    return rows


def _chierici_rows(case_number: int) -> Rows:
    """Every well of Chierici et al. that flows up the tubing, by every method."""
    case = CHIERICI_CASES[case_number]
    rows: Rows = []
    for well in chierici():
        if well.annulus:
            continue
        for method in METHODS:
            outcome = chierici_bottom_pressure(well, method, case)
            drop = outcome.pressure - well.pwh_kgcm2a
            error = (drop / well.dp_meas - 1.0) * 100.0
            rows.append(
                {
                    "case": case.name,
                    "well": str(well.case),
                    "method": method,
                    "status": outcome.status,
                    "bhp_kgcm2a": _number(outcome.pressure, 4),
                    "dp_error_pct": _number(error, 4),
                    "warnings": outcome.warnings,
                    "outside_inclinations": str(int(outcome.outside_inclinations)),
                }
            )
    return rows


def _draw_rows(number: int) -> Rows:
    """The errors of one draw: a row for each well that Aziz et al. do not question."""
    case = aziz_draws(number)[-1]
    rows: Rows = []
    for well in aziz():
        if well.questioned:
            continue
        errors = {method: _number(aziz_error(well, method, case), 4) for method in METHODS}
        rows.append({"draw": str(number), "well": str(well.no), **errors})
    return rows


def _fluid_rows() -> Rows:
    rows: Rows = []
    for well in chierici():
        check = chierici_fluid_check(well)
        rows.append(
            {
                "well": str(well.case),
                "pb_measured_kgcm2a": f"{well.pb_kgcm2a:g}",
                "pb_rodlift_kgcm2a": _number(check.bubble_point, 4),
                "rs_measured": f"{well.rs_pb:g}",
                "rs_rodlift": _number(check.rs, 4),
                "bo_measured": f"{well.bo_pb:g}",
                "bo_rodlift": _number(check.bo, 6),
                "muo_measured_cp": f"{well.muo_pb_cp:g}",
                "muo_rodlift_cp": _number(check.viscosity, 6),
            }
        )
    return rows


def drawn(count: int = DRAWS) -> Rows:
    """What each of the first ``count`` draws takes, written so that it reads back exactly."""
    return [
        {"draw": str(number), **{name: repr(getattr(case, name)) for name in AZIZ_LIMITS}}
        for number, case in enumerate(aziz_draws(count), start=1)
    ]


#: A part of the work that a process can take: the function of its rows and its number.
_Part = tuple[str, Callable[[int], Rows], int, str]


def _part(part: _Part) -> Rows:
    return part[1](part[2])


def _in_order(parts: list[_Part], processes: int | None) -> Iterator[Rows]:
    """The rows of each part, in the order of the parts, whatever computes them.

    A process of the pool starts anew, as on every platform it can: it shares nothing
    with this one but the part that it is given.
    """
    if processes == 1:
        yield from map(_part, parts)
        return
    fresh = multiprocessing.get_context("spawn")
    with ProcessPoolExecutor(max_workers=processes, mp_context=fresh) as pool:
        yield from pool.map(_part, parts)


def compute(
    progress: bool = False, *, draws: int = DRAWS, processes: int | None = None
) -> dict[str, Rows]:
    """Every traverse of the study, as the rows of its files.

    ``draws`` is how many of the draws are computed, from the first; the file of what the
    draws take always has them all. ``processes`` is how many processes share the work:
    as many as the machine has processors unless told, and none but this one for 1. The
    rows do not depend on it.
    """
    parts: list[_Part] = [
        *(("aziz", _aziz_rows, n, f"Aziz et al.: {c.name}") for n, c in enumerate(AZIZ_CASES)),
        *(
            ("chierici", _chierici_rows, n, f"Chierici et al.: {c.name}")
            for n, c in enumerate(CHIERICI_CASES)
        ),
        *(
            ("aziz_draw_errors", _draw_rows, number, f"Aziz et al.: draw {number} of {draws}")
            for number in range(1, draws + 1)
        ),
    ]
    rows: dict[str, Rows] = {name: [] for name in FILES}
    for part, found in zip(parts, _in_order(parts, processes), strict=True):
        rows[part[0]] += found
        if progress:
            print(part[3], flush=True)
    rows["fluids"] = _fluid_rows()
    rows["aziz_draws"] = drawn()
    return rows


def first_draws(rows: dict[str, Rows], count: int) -> dict[str, Rows]:
    """``rows`` with the errors of the first ``count`` draws only."""
    kept = [row for row in rows["aziz_draw_errors"] if int(row["draw"]) <= count]
    return {**rows, "aziz_draw_errors": kept}


def write(rows: dict[str, Rows], directory: Path = RESULTS) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    for name, fields in FILES.items():
        with (directory / f"{name}.csv").open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows[name])


def read(directory: Path = RESULTS) -> dict[str, Rows]:
    rows = {}
    for name in FILES:
        with (directory / f"{name}.csv").open(newline="", encoding="utf-8") as stream:
            rows[name] = list(csv.DictReader(stream))
    return rows


def _close(field: str, value: float, held: float) -> bool:
    if field in RELATIVE:
        return abs(value - held) <= RELATIVE[field] * abs(held)
    return field in ABSOLUTE and abs(value - held) <= ABSOLUTE[field]


def differences(new: dict[str, Rows], old: dict[str, Rows]) -> Iterable[str]:
    """What differs between two sets of results, beyond the rounding of the last digits."""
    for name in FILES:
        if len(new[name]) != len(old[name]):
            yield f"{name}.csv: {len(new[name])} rows, the file has {len(old[name])}"
            continue
        for line, (ours, theirs) in enumerate(zip(new[name], old[name], strict=True), start=2):
            for field, value in ours.items():
                held = theirs[field]
                if value == held:
                    continue
                if value and held and _close(field, float(value), float(held)):
                    continue
                yield f"{name}.csv, line {line}, {field}: {value!r}, the file has {held!r}"
