# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN Reactor Kernels — dataclass documentation tests

"""Every public dataclass field is described in its class docstring.

Fields are documented as the constructor parameters they become. The
docstring checker compares functions only, so this test holds the classes.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
ENTRY = re.compile(r"^([A-Za-z_]\w*(?:, [A-Za-z_]\w*)*)(?: : .+)?$", re.MULTILINE)
ROOTS = [root for root in ("src", "tools", "benchmarks") if (REPO / root).is_dir()]


def undocumented_fields(source: str) -> list[str]:
    """Report the annotated public fields that no docstring entry names.

    Parameters
    ----------
    source
        Python source of one module.

    Returns
    -------
    list[str]
        ``Class.field`` of every field without an entry.
    """
    findings: list[str] = []
    for node in ast.walk(ast.parse(source)):
        if not isinstance(node, ast.ClassDef):
            continue
        entries = ENTRY.findall(ast.get_docstring(node) or "")
        described = {name for entry in entries for name in entry.split(", ")}
        findings.extend(
            f"{node.name}.{item.target.id}"
            for item in node.body
            if isinstance(item, ast.AnnAssign)
            and isinstance(item.target, ast.Name)
            and not item.target.id.startswith("_")
            and item.target.id not in described
        )
    return findings


@pytest.mark.parametrize("root", ROOTS)
def test_every_public_field_is_described(root: str) -> None:
    """No module of the shipped or supporting code leaves a field unnamed."""
    findings = {
        path.relative_to(REPO).as_posix(): names
        for path in sorted((REPO / root).rglob("*.py"))
        if (names := undocumented_fields(path.read_text(encoding="utf-8")))
    }
    assert findings == {}


def test_a_field_without_an_entry_is_detected() -> None:
    """One described and one forgotten field give one finding."""
    source = (
        "class Probe:\n"
        '    """Hold two values.\n\n'
        "    Parameters\n    ----------\n"
        '    first\n        The first value.\n    """\n\n'
        "    first: int\n    second: int\n    _cache: int\n"
    )
    assert undocumented_fields(source) == ["Probe.second"]
