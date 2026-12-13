"""Run the study, or check that its results are those that rodlift computes.

uv run python -m study run       # compute everything and write results/ and the README
uv run python -m study check     # compute everything and compare with results/
uv run python -m study summary   # write the tables again from results/, computing nothing
"""

from __future__ import annotations

import sys
from pathlib import Path

from study import results, summary

README = Path(__file__).resolve().parent.parent / "README.md"
SUMMARY = results.RESULTS / "summary.md"
#: The tables of the README, each between the two comments that name it.
TABLES = {"results": summary.readme_table, "printed": summary.readme_printed}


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


def main(argv: list[str]) -> int:
    command = argv[0] if argv else ""
    if command == "run":
        rows = results.compute(progress=True)
        results.write(rows)
        _write_tables(results.read())
        return 0
    if command == "summary":
        _write_tables(results.read())
        return 0
    if command == "check":
        held = results.read()
        problems = list(results.differences(results.compute(progress=True), held))
        if SUMMARY.read_text(encoding="utf-8") != summary.render(held):
            problems.append("results/summary.md is not the summary of the results files")
        if README.read_text(encoding="utf-8") != _readme(held):
            problems.append("the tables of README.md are not those of the results files")
        for problem in problems[:50]:
            print(problem)
        if problems:
            print(f"{len(problems)} differences: run `uv run python -m study run` and commit.")
            return 1
        print("The results are those that rodlift computes.")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
