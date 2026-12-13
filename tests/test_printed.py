"""rodlift against the errors that the papers print, and what the README says of it."""

from __future__ import annotations

import statistics

import pytest

from study import METHODS, results, summary
from study.compute import AZIZ_CASES, aziz_bottom_pressure
from study.wells import aziz, espanol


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


def test_the_wells_that_aziz_codes_e_are_those_of_the_table_of_espanol() -> None:
    # The code of a well of Aziz et al. is its number in Table 2 of Espanol et al. (1969):
    # the two pressures and the depth are the same in the 38 wells, to the digit.
    table = {w.no: w for w in espanol()}
    wells = [w for w in aziz() if w.ident.startswith("E")]
    assert len(wells) == 38
    for well in wells:
        source = table[int(well.ident[1:])]
        ours = (well.p_top_psi, well.p_bottom_psi, well.depth_ft)
        assert ours == (source.p_top_psia, source.p_bottom_psia, source.depth_ft), well.no
    # the six that Aziz et al. leave out
    assert sorted(set(table) - {int(w.ident[1:]) for w in wells}) == [3, 5, 6, 7, 15, 41]


def test_the_errors_printed_for_two_methods_are_those_of_the_drops_of_espanol() -> None:
    # README: the errors that Aziz et al. print for Hagedorn & Brown and for Duns & Ros are
    # those of the bottom-hole pressure that follow from the pressure drops of Table 2 of
    # Espanol et al.: "72 of the 76 errors are the same to the 0.1 point that the table
    # prints, three are within 0.12 point, and the Hagedorn & Brown of well 16 is 0.4 point
    # away (+33.0 printed, +33.4 from the drop)".
    table = {w.no: w for w in espanol()}
    apart = []
    for well in aziz():
        if not well.ident.startswith("E"):
            assert well.printed["hagedorn_brown"] is None and well.printed["duns_ros"] is None
            continue
        source = table[int(well.ident[1:])]
        for method in ("hagedorn_brown", "duns_ros"):
            printed = well.printed[method]
            assert printed is not None, well.no
            error = source.bhp_error(method)
            apart.append((abs(error - printed), round(error, 1) == printed, well.no, method))
    assert len(apart) == 76
    assert sum(same for _, same, _, _ in apart) == 72
    assert sum(difference <= 0.12 for difference, _, _, _ in apart) == 75
    difference, _, well_no, method = max(apart)
    assert (well_no, method, round(difference, 1)) == (16, "hagedorn_brown", 0.4)
    assert round(table[8].bhp_error("hagedorn_brown"), 1) == 33.4  # well 16 is E8


def test_the_averages_of_the_text_are_those_of_the_drops_of_espanol() -> None:
    # Aziz et al., p. 44: 20.5 and 11.1 % for Hagedorn & Brown and for Duns & Ros. The drops
    # of Espanol et al. give them over the wells of Espanol that the paper does not question.
    theirs = summary.espanol_errors(aziz())
    assert {method: len(errors) for method, errors in theirs.items()} == {
        "hagedorn_brown": 35,
        "orkiszewski": 35,
        "duns_ros": 35,
    }
    for method, average in (("hagedorn_brown", 20.5), ("duns_ros", 11.1)):
        mean = statistics.fmean(abs(e) for e in theirs[method].values())
        assert round(mean, 1) == average, method


def test_the_wells_with_water_are_where_the_program_of_espanol_is_far() -> None:
    # README: "Espanol et al. find their Hagedorn & Brown 53.1 % off in the pressure drop,
    # on average, in their eight wells with water, these four among them". The eight are
    # those of their Table 4, "Study of results 3", and the average is that of their
    # Table 5.
    with_water = (6, 7, 13, 15, 27, 33, 34, 36)
    table = {w.no: w for w in espanol()}
    errors = [table[no].printed["hagedorn_brown"] for no in with_water]
    assert round(statistics.fmean(abs(e) for e in errors if e is not None), 1) == 53.1
    watery = {w.no: w.ident for w in aziz() if w.wor > 0.2}
    assert watery == {13: "E33", 15: "E36", 17: "E27", 29: "E34"}
    assert {int(ident[1:]) for ident in watery.values()} <= set(with_water)


def test_two_programs_of_orkiszewski_are_as_far_apart_as_rodlift_is_from_one() -> None:
    # README: "the two programs differ by a median of 2.8 points ... `orkiszewski` differs
    # from that of Aziz et al. by a median of 2.6"
    wells = aziz()
    theirs = summary.espanol_errors(wells)["orkiszewski"]
    printed = {w.no: w.printed["orkiszewski"] for w in wells if w.no in theirs}
    aziz_program = {no: error for no, error in printed.items() if error is not None}
    ours = {
        int(row["well"]): float(row["error_pct"])
        for row in results.read()["aziz"]
        if row["case"] == AZIZ_CASES[0].name
        and row["method"] == "orkiszewski"
        and row["status"] == "ok"
        and int(row["well"]) in theirs
    }
    programs = summary.agreement(aziz_program, theirs)
    rodlift = summary.agreement(aziz_program, ours)
    assert programs is not None and rodlift is not None
    assert (programs.ours.n, round(programs.median, 1), programs.close, programs.far) == (
        35,
        2.8,
        14,
        7,
    )
    assert (rodlift.ours.n, round(rodlift.median, 1), rodlift.close, rodlift.far) == (
        35,
        2.6,
        15,
        7,
    )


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
