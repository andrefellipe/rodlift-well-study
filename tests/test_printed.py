"""rodlift against the errors that the papers print, and what the README says of it."""

from __future__ import annotations

import statistics

import pytest

from study import METHODS, results, summary
from study.compute import AZIZ_CASES, aziz_bottom_pressure
from study.wells import aziz


def test_agreement_is_over_the_wells_that_have_both_errors() -> None:
    printed = {1: 0.0, 2: -10.0, 3: 5.0, 4: 1.0}
    ours = {1: 1.5, 2: -22.0, 3: 8.0, 5: 0.0}
    found = summary.agreement(printed, ours)
    assert found is not None
    assert (found.printed.n, found.ours.n) == (3, 3)
    assert found.printed.mean == pytest.approx(-5.0 / 3.0)
    assert found.printed.mean_abs == pytest.approx(5.0)
    assert found.ours.mean == pytest.approx(-12.5 / 3.0)
    assert found.ours.mean_abs == pytest.approx(10.5)
    assert found.median == 3.0  # the differences are 1.5, 12.0 and 3.0
    assert (found.close, found.far) == (1, 1)
    assert summary.agreement(printed, {9: 0.0}) is None


def test_the_limits_count_as_the_table_heads_them() -> None:
    # "within 2 points" takes a difference of 2, "more than 10 points apart" not one of 10
    found = summary.agreement({1: 0.0, 2: 0.0}, {1: summary.CLOSE, 2: summary.FAR})
    assert found is not None
    assert (found.close, found.far) == (1, 0)


def test_the_printed_errors_average_to_those_of_the_text() -> None:
    # Aziz et al., p. 44: "The average absolute errors in the calculated bottom hole
    # pressures are 8.9, 8.9, 20.5 and 11.1 per cent, respectively, for the proposed method
    # and the methods of Orkiszewski, Hagedorn and Brown, and Duns and Ros."
    text = {
        "aziz_govier_fogarasi": 8.9,
        "orkiszewski": 8.9,
        "hagedorn_brown": 20.5,
        "duns_ros": 11.1,
    }
    wells = [w for w in aziz() if not w.questioned]
    for method, average in text.items():
        errors = [w.printed[method] for w in wells]
        mean = statistics.fmean(abs(e) for e in errors if e is not None)
        assert round(mean, 1) == average, method


def test_each_column_of_printed_errors_is_set_against_a_method_of_rodlift() -> None:
    table = summary.readme_printed(results.read()).splitlines()
    methods = [line.split("|")[3].strip().strip("`") for line in table[2:]]
    assert methods == [
        "aziz_govier_fogarasi",
        "orkiszewski",
        "orkiszewski_modified",
        "hagedorn_brown_modified",
        "hagedorn_brown",
        "duns_ros",
        "chierici",
    ]
    assert set(methods) <= set(METHODS)
    assert set(summary.AGAINST_PRINTED_AZIZ) == set(summary.PRINTED_AZIZ)
    # every row is over the wells where the paper prints an error and rodlift gives a pressure
    assert [int(line.split("|")[4]) for line in table[2:]] == [44, 43, 43, 35, 35, 35, 27]


def test_hagedorn_brown_as_published_warns_of_a_holdup_below_the_no_slip_one() -> None:
    # README: "In 43 of the 44 wells rodlift warns that the liquid holdup that the method
    # reads from its charts is below the no-slip holdup"; the modified method warns in none.
    wells = [w for w in aziz() if not w.questioned]

    def warned(method: str) -> list[int]:
        return [
            w.no
            for w in wells
            if any(
                "below the no-slip holdup" in message
                for message in aziz_bottom_pressure(w, method, AZIZ_CASES[0]).messages
            )
        ]

    assert len(wells) == 44
    assert sorted({w.no for w in wells} - set(warned("hagedorn_brown"))) == [44]
    assert warned("hagedorn_brown_modified") == []
