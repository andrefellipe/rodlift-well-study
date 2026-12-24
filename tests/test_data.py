"""The transcribed tables agree with themselves, and the study runs every method of rodlift.

Each table prints a quantity twice: Aziz et al. the measured bottom-hole pressure and the
calculated one with its error, Chierici et al. the wellhead and bottom-hole pressures with
their difference, and the calculated drop with its error, Espanol et al. the two pressures
with their difference, and each calculated drop with its error. A wrong digit in one of
those columns breaks the agreement.
"""

from __future__ import annotations

import collections
import typing

import rodlift
from rodlift.flow import CorrelationMethod

from study import METHODS, RODLIFT_VERSION
from study.results import FILES, Rows, differences
from study.wells import aziz, chierici, espanol


def test_the_results_name_the_rodlift_that_computes_them() -> None:
    """The version that results/summary.md gives is the one that pyproject.toml pins."""
    assert rodlift.__version__ == RODLIFT_VERSION


def test_aziz_has_the_48_wells_of_table_1() -> None:
    wells = aziz()
    assert [w.no for w in wells] == list(range(1, 49))
    sources = collections.Counter("".join(c for c in w.ident if c.isalpha()) for w in wells)
    # p. 41: 38 wells of Espanol, 8 of the ERCB, 1 of Orkiszewski, 1 of Poettmann & Carpenter
    assert sources == {"E": 38, "CB": 8, "O": 1, "P": 1}
    assert sum(w.questioned for w in wells) == 4


def test_aziz_measured_pressure_is_the_calculated_over_one_plus_the_error() -> None:
    # The error is printed to 0.1 % and the pressure to 1 psi: they agree to 0.05 %.
    for well in aziz():
        error = well.printed["aziz_govier_fogarasi"]
        assert error is not None
        measured = well.calc_bhp_proposed_psi / (1.0 + error / 100.0)
        assert abs(measured / well.p_bottom_psi - 1.0) < 5e-4, well.no


def test_aziz_pressure_rises_down_the_well() -> None:
    for well in aziz():
        assert well.p_bottom_psi > well.p_top_psi, well.no
        assert well.wor >= 0.0 and well.oil_bpd > 0.0 and well.gor_scf_bbl > 0.0, well.no


def test_chierici_has_the_31_cases_of_tables_1_and_2() -> None:
    wells = chierici()
    assert [w.case for w in wells] == list(range(1, 32))
    assert [w.case for w in wells if w.annulus] == [26, 27, 28, 29]
    assert {w.tubing_in for w in wells if not w.annulus} == {"2.875", "3.5", "5"}


def test_chierici_drop_is_the_bottom_less_the_wellhead_pressure() -> None:
    for well in chierici():
        assert abs(well.bhp_kgcm2a - well.pwh_kgcm2a - well.dp_meas) < 1e-9, well.case


def test_chierici_error_is_that_of_the_calculated_drop() -> None:
    # The calculated drop is printed to 0.1 or 1 kgf/cm², the error to 0.01 to 0.1 %.
    for well in chierici():
        error = (well.dp_calc / well.dp_meas - 1.0) * 100.0
        assert abs(error - well.err_dp_pct) < 0.07, well.case


def test_chierici_oil_at_its_bubble_point_holds_gas() -> None:
    for well in chierici():
        assert well.bo_pb > 1.0 and well.rs_pb > 0.0 and well.pb_kgcm2a > 1.0, well.case


def test_espanol_has_the_44_wells_of_table_2() -> None:
    wells = espanol()
    assert [w.no for w in wells] == list(range(1, 45))
    # The text counts the wells by depth (fourth page): 25 deeper than 10,000 ft, 5 from
    # 9,000 to 10,000, 6 from 8,000 to 9,000, 4 from 7,000 to 8,000, the others 3,800 or more.
    bands = ((10000, 99999), (9000, 10000), (8000, 9000), (7000, 8000), (3800, 7000))
    counts = [sum(low < w.depth_ft <= high for w in wells) for low, high in bands]
    assert counts == [25, 5, 6, 4, 4]


def test_espanol_drop_is_the_bottom_less_the_wellhead_pressure() -> None:
    for well in espanol():
        assert well.p_bottom_psia - well.p_top_psia == well.dp_measured_psi, well.no


def test_espanol_errors_are_those_of_the_calculated_drops() -> None:
    # The drops are printed to 1 psi and the errors to 0.1 %. The table does not always
    # agree with itself: in seven places the error is not that of the drop beside it,
    # twice by its sign (the Duns & Ros of wells 10 and 15).
    printed_otherwise = {
        (2, "orkiszewski"),
        (7, "orkiszewski"),
        (10, "hagedorn_brown"),
        (10, "duns_ros"),
        (15, "duns_ros"),
        (36, "orkiszewski"),
        (41, "orkiszewski"),
    }
    found = set()
    for well in espanol():
        for method, printed in well.printed.items():
            if printed is None:
                assert (well.no, method) == (44, "duns_ros")  # cut off on the scan
                continue
            error = (1.0 - well.dp_calc_psi[method] / well.dp_measured_psi) * 100.0
            if abs(error - printed) > 0.3:
                found.add((well.no, method))
    assert found == printed_otherwise


def test_the_methods_are_those_of_rodlift() -> None:
    literal = typing.get_args(CorrelationMethod)[0]
    assert typing.get_args(literal) == METHODS


def test_a_difference_in_the_last_digits_is_not_a_change() -> None:
    row = {"case": "base", "well": "1", "method": "duns_ros", "status": "ok", "warnings": ""}
    old: dict[str, Rows] = {name: [] for name in FILES}
    old["aziz"] = [{**row, "bhp_psi": "1000.000", "error_pct": "1.0000"}]
    # as macOS and Linux differ: 6e-5 of the pressure
    same = {**old, "aziz": [{**row, "bhp_psi": "1000.060", "error_pct": "1.0060"}]}
    moved = {**old, "aziz": [{**row, "bhp_psi": "1001.000", "error_pct": "1.3000"}]}
    assert list(differences(same, old)) == []
    assert len(list(differences(moved, old))) == 2
