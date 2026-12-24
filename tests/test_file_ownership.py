# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN Reactor Kernels — file ownership tests
"""Tests that hold the ownership record of every file without comments."""

from __future__ import annotations

import shutil
import subprocess
from datetime import UTC, date, datetime
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]


# REUSE-IgnoreStart
def ownership(year: int) -> tuple[str, ...]:
    """Return the ownership lines of a file that was last changed in a year."""
    return (
        "# SPDX-License-Identifier: AGPL-3.0-or-later",
        "# Commercial license available",
        f"# © Concepts 1996–{year} Miroslav Šotek. All rights reserved.",
        f"# © Code 2020–{year} Miroslav Šotek. All rights reserved.",
        "# ORCID: 0009-0009-3560-0851",
        "# Contact: www.anulum.li | protoscience@anulum.li",
    )


# REUSE-IgnoreEnd


def accepted(today: date) -> list[tuple[str, ...]]:
    """Return the ownership lines that a file may carry on a day.

    A changed file takes the year of its change, an unchanged one keeps its year.
    """
    return [ownership(year) for year in range(2026, today.year + 1)]


ACCEPTED = accepted(datetime.now(UTC).date())


def json_files() -> list[str]:
    """Return every JSON file of the work tree that no ignore rule excludes."""
    git = shutil.which("git")
    assert git is not None
    listed = subprocess.run(
        [git, "ls-files", "-co", "--exclude-standard", "-z", "--", "*.json"],
        cwd=REPO,
        capture_output=True,
        check=True,
    ).stdout.decode("utf-8")
    return sorted(name for name in set(listed.split("\0")) if (REPO / name).is_file())


def test_a_new_year_is_accepted_from_its_first_day() -> None:
    """A year that has not begun is refused; the years before stay valid."""
    assert accepted(date(2026, 12, 31)) == [ownership(2026)]
    assert accepted(date(2027, 1, 1)) == [ownership(2026), ownership(2027)]


@pytest.mark.parametrize("name", [*json_files(), "NOTICE"])
def test_a_file_without_comments_has_its_ownership_record(name: str) -> None:
    """The record beside the file carries the owner, both years and both terms."""
    record = (REPO / f"{name}.license").read_text(encoding="utf-8").splitlines()
    assert tuple(record[:6]) in ACCEPTED
    assert record[6].startswith("# ")
    assert " — " in record[6]
    assert [row.split(":", 1)[0] for row in record[7:]] == [
        "SPDX-FileCopyrightText"
    ] * 2


def test_the_funding_file_carries_the_owner() -> None:
    """The funding destinations open with the same ownership lines."""
    rows = (REPO / ".github" / "FUNDING.yml").read_text(encoding="utf-8").splitlines()
    assert tuple(rows[:6]) in ACCEPTED


def test_every_change_fragment_carries_the_owner() -> None:
    """The guide and each fragment open with the ownership lines as a comment."""
    expected = [
        ["<!--", *(row.removeprefix("# ") for row in lines)] for lines in ACCEPTED
    ]
    documents = sorted((REPO / "changelog.d").glob("*.md"))
    assert documents
    for document in documents:
        rows = document.read_text(encoding="utf-8").splitlines()
        assert rows[:7] in expected, document.name
        assert " — " in rows[7], document.name
        assert rows[8] == "-->", document.name
