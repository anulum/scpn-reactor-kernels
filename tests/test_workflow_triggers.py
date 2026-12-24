# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN Reactor Kernels — workflow trigger tests
"""Tests that hold one check run per commit in every workflow."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
import yaml

WORKFLOWS = Path(__file__).resolve().parents[1] / ".github" / "workflows"


def triggers(path: Path) -> dict[str, Any]:
    """Return the triggers of one workflow with their settings.

    Parameters
    ----------
    path
        Workflow file.

    Returns
    -------
    dict[str, Any]
        Settings by trigger name; ``None`` for a trigger without any.
    """
    document = yaml.safe_load(path.read_text(encoding="utf-8"))
    # YAML 1.1 reads the bare key `on` as the boolean true
    return dict(document[True])


@pytest.mark.parametrize("path", sorted(WORKFLOWS.glob("*.yml")), ids=lambda p: p.stem)
def test_a_push_runs_on_main_only(path: Path) -> None:
    """A branch is checked by its pull request, so a push there starts nothing."""
    on = triggers(path)
    if "push" in on:
        assert on["push"]["branches"] == ["main"]


def test_the_gate_runs_for_main_and_for_every_pull_request() -> None:
    """The required gate has no path filter and no branch filter on pull requests."""
    on = triggers(WORKFLOWS / "ci.yml")
    assert on["push"] == {"branches": ["main"]}
    assert "pull_request" in on
    assert on["pull_request"] is None
