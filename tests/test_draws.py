"""The draws of what Table 1 of Aziz et al. does not give, and what the README says of them."""

from __future__ import annotations

import math
import shutil
import time
from collections.abc import Callable, Mapping
from pathlib import Path

import numpy as np
import pytest

import study.__main__ as command
from study import METHODS, results, summary
from study.__main__ import CHECKED_DRAWS, main
from study.compute import (
    AZIZ_CASES,
    AZIZ_LIMITS,
    CHIERICI_CASES,
    DRAWS,
    AzizCase,
    aziz_bottom_f,
    aziz_draws,
    aziz_error,
)
from study.wells import AzizWell, aziz

WELLS = 44  # those that the paper does not question


def test_a_draw_takes_each_value_between_its_two_ends() -> None:
    draws = aziz_draws()
    assert len(draws) == DRAWS == 200
    for name, (low, high) in AZIZ_LIMITS.items():
        values = [getattr(draw, name) for draw in draws]
        assert low <= min(values) and max(values) <= high, name
        # and the values reach both ends: some in the lowest tenth, some in the highest
        tenth = 0.1 * (high - low)
        assert min(values) < low + tenth and max(values) > high - tenth, name
    # what is not drawn is that of the base case
    base = AZIZ_CASES[0]
    assert {(draw.absolute, draw.surface_f) for draw in draws} == {(True, base.surface_f)}


def test_the_ends_are_those_of_the_variations_of_the_study() -> None:
    varied = {name: sorted({getattr(case, name) for case in AZIZ_CASES}) for name in AZIZ_LIMITS}
    for name in ("gas_sg", "gradient_f_per_100ft"):
        assert AZIZ_LIMITS[name] == (varied[name][0], varied[name][-1]), name
    # the wellhead: from the temperature of the surface to the variation of 120 °F
    assert AZIZ_LIMITS["top_f"] == (AZIZ_CASES[0].surface_f, varied["top_f"][-1]) == (70.0, 120.0)


def test_the_first_draws_are_the_same_in_every_count() -> None:
    assert aziz_draws(7) == aziz_draws()[:7]
    assert [draw.name for draw in aziz_draws(2)] == ["draw 1", "draw 2"]
    taken = {(draw.gas_sg, draw.top_f, draw.gradient_f_per_100ft) for draw in aziz_draws()}
    assert len(taken) == DRAWS


def test_the_file_of_the_draws_has_what_the_draws_take() -> None:
    held = results.read()["aziz_draws"]
    assert held == results.drawn()
    # it is written so that each value reads back to its last digit
    for row, draw in zip(held, aziz_draws(), strict=True):
        read = (float(row["gas_sg"]), float(row["top_f"]), float(row["gradient_f_per_100ft"]))
        assert read == (draw.gas_sg, draw.top_f, draw.gradient_f_per_100ft), row["draw"]


def test_the_errors_of_a_draw_are_those_of_its_traverses() -> None:
    held = {(int(r["draw"]), int(r["well"])): r for r in results.read()["aziz_draw_errors"]}
    # a row for each of the 44 wells in each draw, none for the four that the paper questions
    assert len(held) == DRAWS * WELLS
    assert {well for _, well in held} == {w.no for w in aziz() if not w.questioned}
    wells = {w.no: w for w in aziz()}
    for draw, well, method in (
        (7, 2, "aziz_govier_fogarasi"),
        (7, 30, "hagedorn_brown"),
        (200, 47, "eaton"),
    ):
        error = aziz_error(wells[well], method, aziz_draws(draw)[-1])
        assert float(held[draw, well][method]) == pytest.approx(error, abs=0.2), (draw, well)
    # a method that gives no pressure leaves its place in the row empty
    draw, well = min(key for key, row in held.items() if not row["guzhov"])
    assert math.isnan(aziz_error(wells[well], "guzhov", aziz_draws(draw)[-1]))


def test_the_rows_of_a_draw_are_its_wells_and_its_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    taken: list[AzizCase] = []

    def error(well: AzizWell, method: str, case: AzizCase) -> float:
        taken.append(case)
        if (well.no, method) == (2, "guzhov"):
            return math.nan
        return well.no + METHODS.index(method) / 100.0

    monkeypatch.setattr(results, "aziz_error", error)
    rows = results._draw_rows(7)
    # the assumptions are those of the draw asked for, in every traverse
    assert set(taken) == {aziz_draws(7)[-1]} and taken[0].name == "draw 7"
    assert len(taken) == WELLS * len(METHODS)
    # a row for each well that the paper does not question, in the order of the table
    assert [int(row["well"]) for row in rows] == [w.no for w in aziz() if not w.questioned]
    assert {row["draw"] for row in rows} == {"7"}
    assert all(tuple(row) == results.DRAW_ERROR_FIELDS for row in rows)
    # four digits of each error, and nothing where the method gives no pressure
    first = rows[0]
    assert (first["well"], first[METHODS[0]], first[METHODS[3]]) == ("2", "2.0000", "2.0300")
    assert first["guzhov"] == "" and rows[1]["guzhov"] != ""


def test_the_parts_of_the_study_are_put_together_in_their_order(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(results, "_aziz_rows", lambda number: [{"part": f"aziz {number}"}])
    monkeypatch.setattr(results, "_chierici_rows", lambda number: [{"part": f"chierici {number}"}])
    monkeypatch.setattr(results, "_draw_rows", lambda number: [{"part": f"draw {number}"}])
    monkeypatch.setattr(results, "_fluid_rows", lambda: [{"part": "fluids"}])
    rows = results.compute(draws=3, processes=1)
    assert list(rows) == list(results.FILES)
    assert rows["aziz"] == [{"part": f"aziz {number}"} for number in range(len(AZIZ_CASES))]
    assert rows["chierici"] == [
        {"part": f"chierici {number}"} for number in range(len(CHIERICI_CASES))
    ]
    assert rows["aziz_draw_errors"] == [{"part": f"draw {number}"} for number in (1, 2, 3)]
    assert rows["fluids"] == [{"part": "fluids"}]
    # the file of what the draws take has them all, however many are computed
    assert rows["aziz_draws"] == results.drawn() and len(rows["aziz_draws"]) == DRAWS
    assert capsys.readouterr().out == ""
    # with its progress, a line for each part as its rows arrive
    results.compute(progress=True, draws=2, processes=1)
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == len(AZIZ_CASES) + len(CHIERICI_CASES) + 2
    assert lines[0] == "Aziz et al.: base" and lines[-1] == "Aziz et al.: draw 2 of 2"


def _file(errors: Mapping[int, Mapping[str, tuple[float | None, float | None]]]) -> results.Rows:
    """Rows as those of the file, for two wells: the errors of each method in each draw."""
    rows = []
    for draw, by_method in errors.items():
        for well in (0, 1):
            row = {"draw": str(draw), "well": str(well + 1), **dict.fromkeys(METHODS, "")}
            for method, found in by_method.items():
                value = found[well]
                row[method] = "" if value is None else f"{value:.4f}"
            rows.append(row)
    return rows


def test_a_quantile_lies_between_two_values_by_a_line() -> None:
    assert summary.quantile([4.0, 1.0, 3.0, 2.0], 0.05) == pytest.approx(1.15)
    assert summary.quantile([4.0, 1.0, 3.0, 2.0], 0.5) == pytest.approx(2.5)
    assert summary.quantile([4.0, 1.0, 3.0, 2.0], 0.95) == pytest.approx(3.85)
    assert summary.quantile([1.0, 2.0, 3.0], 0.5) == 2.0
    assert summary.quantile([5.0], 0.95) == 5.0
    assert summary.quantile([1.0, 9.0], 0.0) == 1.0 and summary.quantile([1.0, 9.0], 1.0) == 9.0


def test_a_quantile_is_that_of_numpy() -> None:
    values = np.random.Generator(np.random.PCG64(7)).normal(size=(40, 23))
    for row, count in zip(values, range(1, 24), strict=False):
        for share in (0.0, 0.05, 0.5, 0.95, 1.0):
            ours = summary.quantile(list(row[:count]), share)
            assert ours == pytest.approx(float(np.quantile(row[:count], share)), abs=1e-12)


def test_the_place_of_a_method_in_a_draw_is_among_those_that_give_every_pressure() -> None:
    a, b, c = METHODS[:3]
    # the mean absolute error of a method in a draw is the mean of the two wells
    found = summary.Draws(
        _file(
            {
                1: {a: (1.0, -1.0), b: (2.0, -2.0), c: (-3.0, 3.0)},  # a, b, c
                2: {a: (2.0, 2.0), b: (-3.0, 1.0), c: (1.0, -1.0)},  # c, then a and b together
                3: {a: (4.0, 4.0), b: (1.0, 1.0), c: (0.1, None)},  # c gives one pressure only
                4: {a: (-3.0, -3.0), b: (5.0, 5.0), c: (2.0, 2.0)},  # c, a, b
            }
        )
    ).over()
    assert set(found) == {a, b, c}  # a method that gives no pressure at all is left out

    def counts(method: str) -> tuple[int, int, int, int, int]:
        over = found[method]
        return (over.draws, over.first, over.first_three, over.best, over.worst)

    def values(method: str) -> tuple[float, float, float]:
        over = found[method]
        return (over.low, over.median, over.high)

    # a: 1, 2, 4 and 3 in the four draws; the closest in the first, second in the others
    assert counts(a) == (4, 1, 4, 1, 2)
    assert values(a) == pytest.approx((1.15, 2.5, 3.85))
    # b: 2, 2, 1 and 5. Two methods of one error share a place: both are second in draw 2
    assert counts(b) == (4, 1, 4, 1, 3)
    assert values(b) == pytest.approx((1.15, 2.0, 4.55))
    # c has no place in draw 3, and its values are those of the three other draws: 3, 1, 2
    assert counts(c) == (3, 2, 3, 1, 3)
    assert values(c) == pytest.approx((1.1, 2.0, 2.9))


def test_the_spread_splits_into_the_methods_the_draws_and_a_rest() -> None:
    a, b = METHODS[:2]
    # each error is a number of its method plus a number of its draw: nothing is left over
    of_method, of_draw = {a: 0.0, b: 2.0}, {1: 0.0, 2: 4.0, 3: 8.0}
    added = summary.Draws(
        _file(
            {
                draw: {m: (of_method[m] + shift, of_method[m] + shift + 1.0) for m in (a, b)}
                for draw, shift in of_draw.items()
            }
        )
    )
    methods, draws, rest = added.spread((a, b))
    # in a well: 3 draws times (1 + 1) between the methods, and 2 methods times (16 + 16)
    # between the draws
    assert (methods, draws) == pytest.approx((6.0 / 70.0, 64.0 / 70.0))
    assert rest == pytest.approx(0.0, abs=1e-12)
    # two methods that change places from one draw to the next: all of it is the rest
    crossed = summary.Draws(
        _file({1: {a: (1.0, 1.0), b: (-1.0, -1.0)}, 2: {a: (-1.0, -1.0), b: (1.0, 1.0)}})
    )
    assert crossed.spread((a, b)) == (0.0, 0.0, 1.0)


def _numbered(number: int) -> results.Rows:
    time.sleep(0.05 * (4 - number))  # the last part ends first
    return [{"part": str(number)}]


def test_the_rows_are_in_the_order_of_the_parts_whatever_computes_them() -> None:
    parts: list[results._Part] = [("x", _numbered, number, "") for number in range(5)]
    alone = list(results._in_order(parts, 1))
    assert alone == [[{"part": str(number)}] for number in range(5)]
    assert list(results._in_order(parts, 3)) == alone


def test_the_check_takes_the_first_draws_of_the_file() -> None:
    rows = results.read()
    kept = results.first_draws(rows, CHECKED_DRAWS)
    errors = kept["aziz_draw_errors"]
    assert {int(row["draw"]) for row in errors} == set(range(1, CHECKED_DRAWS + 1))
    assert len(errors) == CHECKED_DRAWS * WELLS
    assert all(kept[name] is rows[name] for name in rows if name != "aziz_draw_errors")
    # a change of a draw that is among them is found, beyond the 0.2 point of two platforms
    changed = [dict(row) for row in errors]
    changed[5]["eaton"] = f"{float(errors[5]['eaton']) + 0.3:.4f}"
    found = list(results.differences({**kept, "aziz_draw_errors": changed}, kept))
    assert len(found) == 1 and found[0].startswith("aziz_draw_errors.csv, line 7, eaton: ")
    changed[5]["eaton"] = f"{float(errors[5]['eaton']) + 0.1:.4f}"
    assert not list(results.differences({**kept, "aziz_draw_errors": changed}, kept))
    # and so is a method that gives a pressure where the file has none
    changed[5]["eaton"] = ""
    assert len(list(results.differences({**kept, "aziz_draw_errors": changed}, kept))) == 1
    # and a draw that takes another value
    other = [dict(row) for row in rows["aziz_draws"]]
    other[150]["top_f"] = repr(float(other[150]["top_f"]) + 1e-9)
    assert len(list(results.differences({**kept, "aziz_draws": other}, kept))) == 1


def test_which_method_is_the_closest_is_what_the_readme_says() -> None:
    over = summary.Draws(results.read()["aziz_draw_errors"]).over()
    # README: "`aziz_govier_fogarasi` is the closest in 107 of the 200 draws,
    # `beggs_brill_palmer` in 56, `pearson` in 31, `beggs_brill` in 5 and `chierici` in 1."
    closest = {method: found.first for method, found in over.items() if found.first}
    assert closest == {
        "aziz_govier_fogarasi": 107,
        "beggs_brill_palmer": 56,
        "pearson": 31,
        "beggs_brill": 5,
        "chierici": 1,
    }
    # "90 % of the draws give 8.2 to 9.0 % for the first of them and 8.0 to 9.3 % for the
    # second."
    first, second = over["aziz_govier_fogarasi"], over["beggs_brill_palmer"]
    assert (round(first.low, 1), round(first.high, 1)) == (8.2, 9.0)
    assert (round(second.low, 1), round(second.high, 1)) == (8.0, 9.3)
    # "`aziz_govier_fogarasi` is among the three closest in 193 of the 200 draws, and
    # `pearson` in 177. No method but those five is among the three closest in any draw,
    # and none is above the fifth place."
    assert (first.first_three, over["pearson"].first_three) == (193, 177)
    assert {method for method, found in over.items() if found.first_three} == set(closest)
    assert min(found.best for method, found in over.items() if method not in closest) == 5


def test_the_order_from_the_17th_place_down_is_what_the_readme_says() -> None:
    rows = results.read()
    over = summary.Draws(rows["aziz_draw_errors"]).over()
    # README: "From the 17th place down, the order is that of the base case in every draw,
    # but for `lockhart_martinelli`, `oliemans` and `yocum`, which change places among
    # themselves. `hagedorn_brown_modified` is the 18th and `hagedorn_brown` the last of the
    # 24 in every draw, at 15.4 to 21.8 % and 36.5 to 45.2 % in 90 % of them."
    assert len(over) == 24 and {found.draws for found in over.values()} == {DRAWS}
    places = {method: (found.best, found.worst) for method, found in over.items()}
    wells = [w.no for w in aziz() if not w.questioned]
    base = summary._Errors(rows["aziz"], "error_pct").ranked(AZIZ_CASES[0].name, wells)
    assert {method: places[method] for method in base[16:24]} == {
        "baxendell_thomas": (17, 17),
        "hagedorn_brown_modified": (18, 18),
        "fancher_brown": (19, 19),
        "olujic": (20, 20),
        "lockhart_martinelli": (21, 23),
        "oliemans": (21, 23),
        "yocum": (21, 23),
        "hagedorn_brown": (24, 24),
    }
    assert base[16:24] == [
        "baxendell_thomas",
        "hagedorn_brown_modified",
        "fancher_brown",
        "olujic",
        "lockhart_martinelli",
        "oliemans",
        "yocum",
        "hagedorn_brown",
    ]
    # and no method that is above them in the base case is ever among them
    assert max(places[method][1] for method in base[:16]) == 16
    modified, published = over["hagedorn_brown_modified"], over["hagedorn_brown"]
    assert (round(modified.low, 1), round(modified.high, 1)) == (15.4, 21.8)
    assert (round(published.low, 1), round(published.high, 1)) == (36.5, 45.2)


def test_the_spread_is_what_the_readme_says() -> None:
    drawn = summary.Draws(results.read()["aziz_draw_errors"])
    over = drawn.over()
    # README: "Of the spread of the errors of a well, over the methods and the draws, 96.6 %
    # is between the methods and 2.4 % between the draws; among the five that are ever the
    # closest, 85.0 % and 13.2 %"
    everywhere = list(over)
    closest = [method for method in everywhere if over[method].first]
    assert [round(100.0 * share, 1) for share in drawn.spread(everywhere)] == [96.6, 2.4, 1.0]
    assert [round(100.0 * share, 1) for share in drawn.spread(closest)] == [85.0, 13.2, 1.8]
    # "Over the 44 wells those five come within 0.9 point of each other in every draw"
    apart = [
        max(errors[method] for method in closest) - min(errors[method] for method in closest)
        for errors in drawn.mean_abs().values()
    ]
    assert len(apart) == DRAWS and 0.85 < max(apart) < 0.9


def test_a_wellhead_is_warmer_than_the_bottom_where_the_readme_says() -> None:
    # README: "in 8 of the 8,800 pairs of a well and a draw, all in the three shallowest
    # wells, the wellhead is warmer than the bottom, by up to 5.7 °F"
    wells = sorted((w for w in aziz() if not w.questioned), key=lambda w: w.depth_ft)
    pairs = [(well, draw) for well in wells for draw in aziz_draws()]
    warmer = [
        (well.no, draw.top_f - aziz_bottom_f(well, draw))
        for well, draw in pairs
        if draw.top_f > aziz_bottom_f(well, draw)
    ]
    assert (len(warmer), len(pairs)) == (8, 8800)
    assert {no for no, _ in warmer} == {well.no for well in wells[:3]} == {18, 24, 44}
    assert round(max(excess for _, excess in warmer), 1) == 5.7
    # and in no case of the study that changes one assumption at a time
    assert not [w.no for w in wells for case in AZIZ_CASES if case.top_f > aziz_bottom_f(w, case)]


def test_the_table_of_the_readme_has_the_ten_closest_methods_of_the_base_case() -> None:
    rows = results.read()
    table = summary.readme_draws(rows).splitlines()
    assert table[0].split("|")[1:-1] == [
        " Method ",
        " Base case ",
        " Half of the draws below ",
        " 90 % of the draws between ",
        " The closest, draws of 200 ",
        " Among the three closest ",
        " Places ",
    ]
    wells = [w.no for w in aziz() if not w.questioned]
    base = summary._Errors(rows["aziz"], "error_pct").ranked(AZIZ_CASES[0].name, wells)
    shown = [line.split("|")[1].strip().strip("`").split("`")[0] for line in table[2:]]
    assert shown == base[:10]
    dash = summary.DASH
    assert (
        table[2] == f"| `aziz_govier_fogarasi` | 8.4 | 8.5 | 8.2{dash}9.0 | 107 | 193 | 1{dash}4 |"
    )
    # the summary has every method: one that has no place in any draw has a row of dashes
    everything = summary.render(rows)
    assert f"| `guzhov` {summary.DAGGER} | 8.4 (34) " + f"| {dash} " * 5 + "|" in everything


def _computed(
    held: dict[str, results.Rows], change: str = ""
) -> tuple[Callable[..., dict[str, results.Rows]], list[tuple[int, int | None]]]:
    """A stand-in for the traverses, and what it was asked for.

    It gives the rows of the files, or those with the first error of the draws changed.
    """
    asked: list[tuple[int, int | None]] = []

    def compute(
        progress: bool = False, *, draws: int = DRAWS, processes: int | None = None
    ) -> dict[str, results.Rows]:
        asked.append((draws, processes))
        rows = results.first_draws(held, draws)
        if not change:
            return rows
        errors = [dict(row) for row in rows["aziz_draw_errors"]]
        errors[0][METHODS[0]] = change
        return {**rows, "aziz_draw_errors": errors}

    return compute, asked


def test_check_computes_the_first_draws_or_all_of_them(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    compute, asked = _computed(results.read())
    monkeypatch.setattr(results, "compute", compute)
    assert main(["check", "--processes", "3"]) == 0
    said = "The results are those that rodlift computes: every case, and "
    assert capsys.readouterr().out == said + "the first 10 of the 200 draws.\n"
    assert main(["check", "--all"]) == 0
    assert capsys.readouterr().out == said + "every draw.\n"
    assert asked == [(CHECKED_DRAWS, 3), (DRAWS, None)]


def test_check_fails_on_a_traverse_that_gives_another_error(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(results, "compute", _computed(results.read(), change="99.0000")[0])
    assert main(["check"]) == 1
    first, last = capsys.readouterr().out.splitlines()
    assert first.startswith(f"aziz_draw_errors.csv, line 2, {METHODS[0]}: '99.0000', the file has ")
    assert last == "1 differences: run `uv run python -m study run` and commit."


def test_check_fails_on_files_that_do_not_have_every_draw(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    held = results.first_draws(results.read(), DRAWS - 1)
    monkeypatch.setattr(results, "read", lambda: held)
    monkeypatch.setattr(results, "compute", _computed(held)[0])
    assert main(["check"]) == 1
    said = capsys.readouterr().out.splitlines()
    assert said == [
        "results/aziz_draw_errors.csv does not have the 200 draws",
        "results/summary.md is not the summary of the results files",
        "the tables of README.md are not those of the results files",
        "3 differences: run `uv run python -m study run` and commit.",
    ]


def test_the_tables_of_the_repository_are_those_that_summary_writes(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    readme, text = tmp_path / "README.md", command.README.read_text(encoding="utf-8")
    emptied = text
    for name in command.TABLES:
        start, end = f"<!-- {name}: start -->\n", f"<!-- {name}: end -->"
        head, rest = emptied.split(start, 1)
        emptied = head + start + rest[rest.index(end) :]
    assert len(command.TABLES) == 3 and len(emptied) < len(text) - 3000
    readme.write_text(emptied, encoding="utf-8")
    monkeypatch.setattr(command, "README", readme)
    monkeypatch.setattr(command, "SUMMARY", tmp_path / "summary.md")
    assert main(["summary"]) == 0
    assert readme.read_text(encoding="utf-8") == text
    kept = (results.RESULTS / "summary.md").read_text(encoding="utf-8")
    assert (tmp_path / "summary.md").read_text(encoding="utf-8") == kept


def test_run_writes_the_files_and_then_the_tables_from_them(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    held = results.read()
    written: list[dict[str, results.Rows]] = []
    shutil.copy(command.README, tmp_path / "README.md")
    monkeypatch.setattr(command, "README", tmp_path / "README.md")
    monkeypatch.setattr(command, "SUMMARY", tmp_path / "summary.md")
    monkeypatch.setattr(results, "compute", _computed(held)[0])
    monkeypatch.setattr(results, "write", written.append)
    assert main(["run", "--processes", "2"]) == 0
    assert written == [held] and capsys.readouterr().out == ""
    kept = (results.RESULTS / "summary.md").read_text(encoding="utf-8")
    assert (tmp_path / "summary.md").read_text(encoding="utf-8") == kept
    with pytest.raises(SystemExit):
        main(["something else"])
    assert "invalid choice: 'something else'" in capsys.readouterr().err
