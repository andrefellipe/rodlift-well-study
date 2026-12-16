"""A release of the study says the same thing in every file that names it.

The version is written in ``pyproject.toml``, in ``uv.lock`` and in ``CITATION.cff``,
which the archive of a release reads for its record. These tests fail when one of them
is left behind.
"""

from __future__ import annotations

import datetime
import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _citation(key: str) -> str:
    """The value of a top-level key of ``CITATION.cff`` that is written on one line."""
    text = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
    (value,) = re.findall(rf'^{key}: "?([^"\n]+)"?$', text, re.MULTILINE)
    return str(value)


def test_the_version_is_the_same_in_every_file() -> None:
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    lock = tomllib.loads((ROOT / "uv.lock").read_text(encoding="utf-8"))
    (locked,) = [p["version"] for p in lock["package"] if p["name"] == project["name"]]
    assert _citation("version") == project["version"] == locked


def test_the_release_has_a_date() -> None:
    released = datetime.date.fromisoformat(_citation("date-released"))
    assert datetime.date(2026, 12, 12) <= released  # the day the repository opened
