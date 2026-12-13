"""The results files: computed, written, read back and compared."""

from __future__ import annotations

import csv
import math
from collections.abc import Iterable
from pathlib import Path

from study import METHODS
from study.compute import (
    AZIZ_CASES,
    CHIERICI_CASES,
    aziz_bottom_pressure,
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
FILES = {"aziz": AZIZ_FIELDS, "chierici": CHIERICI_FIELDS, "fluids": FLUID_FIELDS}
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
}


def _number(value: float, digits: int) -> str:
    return "" if math.isnan(value) else f"{value:.{digits}f}"


def compute(progress: bool = False) -> dict[str, Rows]:
    """Every traverse of the study, as the rows of the three files."""
    rows: dict[str, Rows] = {"aziz": [], "chierici": [], "fluids": []}
    for case in AZIZ_CASES:
        for well in aziz():
            for method in METHODS:
                outcome = aziz_bottom_pressure(well, method, case)
                error = (outcome.pressure / well.p_bottom_psi - 1.0) * 100.0
                rows["aziz"].append(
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
        if progress:
            print(f"Aziz et al.: {case.name}", flush=True)
    for chierici_case in CHIERICI_CASES:
        for chierici_well in chierici():
            if chierici_well.annulus:
                continue
            for method in METHODS:
                outcome = chierici_bottom_pressure(chierici_well, method, chierici_case)
                drop = outcome.pressure - chierici_well.pwh_kgcm2a
                error = (drop / chierici_well.dp_meas - 1.0) * 100.0
                rows["chierici"].append(
                    {
                        "case": chierici_case.name,
                        "well": str(chierici_well.case),
                        "method": method,
                        "status": outcome.status,
                        "bhp_kgcm2a": _number(outcome.pressure, 4),
                        "dp_error_pct": _number(error, 4),
                        "warnings": outcome.warnings,
                        "outside_inclinations": str(int(outcome.outside_inclinations)),
                    }
                )
        if progress:
            print(f"Chierici et al.: {chierici_case.name}", flush=True)
    for chierici_well in chierici():
        check = chierici_fluid_check(chierici_well)
        rows["fluids"].append(
            {
                "well": str(chierici_well.case),
                "pb_measured_kgcm2a": f"{chierici_well.pb_kgcm2a:g}",
                "pb_rodlift_kgcm2a": _number(check.bubble_point, 4),
                "rs_measured": f"{chierici_well.rs_pb:g}",
                "rs_rodlift": _number(check.rs, 4),
                "bo_measured": f"{chierici_well.bo_pb:g}",
                "bo_rodlift": _number(check.bo, 6),
                "muo_measured_cp": f"{chierici_well.muo_pb_cp:g}",
                "muo_rodlift_cp": _number(check.viscosity, 6),
            }
        )
    return rows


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
