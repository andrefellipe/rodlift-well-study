"""Run the study, or check that its results are those that rodlift computes.

uv run python -m study run       # compute everything and write results/ and the README
uv run python -m study check     # compute the cases and the first draws; compare with results/
uv run python -m study check --all   # the same with every draw
uv run python -m study summary   # write the tables again from results/, computing nothing

--processes N shares the traverses among N processes: as many as the machine has
processors unless told. The results do not depend on it.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from study import results, summary
from study.compute import DRAWS

README = Path(__file__).resolve().parent.parent / "README.md"
SUMMARY = results.RESULTS / "summary.md"
#: The tables of the README, each between the two comments that name it.
TABLES = {
    "results": summary.readme_table,
    "draws": summary.readme_draws,
    "printed": summary.readme_printed,
}
#: How many draws ``check`` computes again unless it is asked for all of them.
CHECKED_DRAWS = 10


def _readme(rows: dict[str, results.Rows]) -> str:
    text = README.read_text(encoding="utf-8")
    for name, table in TABLES.items():
        start, end = f"<!-- {name}: start -->", f"<!-- {name}: end -->"
        head, rest = text.split(start + "\n", 1)
        _, tail = rest.split(end, 1)
        text = f"{head}{start}\n{table(rows)}{end}{tail}"
    return text


def _write_tables(rows: dict[str, results.Rows]) -> None:
    SUMMARY.write_text(summary.render(rows), encoding="utf-8")
    README.write_text(_readme(rows), encoding="utf-8")


def _arguments(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="python -m study",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("command", choices=("run", "check", "summary"))
    parser.add_argument("--all", action="store_true", help="check every draw")
    parser.add_argument("--processes", type=int, default=None, help="processes that compute")
    return parser.parse_args(argv)


def main(argv: list[str]) -> int:
    asked = _arguments(argv)
    if asked.command == "run":
        rows = results.compute(progress=True, processes=asked.processes)
        results.write(rows)
        _write_tables(results.read())
        return 0
    if asked.command == "summary":
        _write_tables(results.read())
        return 0
    held = results.read()
    draws = DRAWS if asked.all else CHECKED_DRAWS
    computed = results.compute(progress=True, draws=draws, processes=asked.processes)
    problems = list(results.differences(computed, results.first_draws(held, draws)))
    if len({row["draw"] for row in held["aziz_draw_errors"]}) != DRAWS:
        problems.append(f"results/aziz_draw_errors.csv does not have the {DRAWS} draws")
    if SUMMARY.read_text(encoding="utf-8") != summary.render(held):
        problems.append("results/summary.md is not the summary of the results files")
    if README.read_text(encoding="utf-8") != _readme(held):
        problems.append("the tables of README.md are not those of the results files")
    for problem in problems[:50]:
        print(problem)
    if problems:
        print(f"{len(problems)} differences: run `uv run python -m study run` and commit.")
        return 1
    which = "every draw" if asked.all else f"the first {draws} of the {DRAWS} draws"
    print(f"The results are those that rodlift computes: every case, and {which}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
