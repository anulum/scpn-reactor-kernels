# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN Reactor Kernels — README quick-start execution tests

"""The README quick start runs and prints exactly the output it shows.

The example is the first code a reader runs, so a renamed function or a
changed digest must fail here rather than in a reader's terminal. The
installation commands are checked for the release tag the package declares.
"""

from __future__ import annotations

import contextlib
import io
import re
import runpy
from pathlib import Path

import pytest

import scpn_reactor_kernels

REPO = Path(__file__).resolve().parents[1]
README = REPO / "README.md"


def section(title: str) -> str:
    """Return the body of one second-level README section.

    Parameters
    ----------
    title
        Heading text after ``## ``.

    Returns
    -------
    str
        Text between the heading and the next second-level heading.
    """
    text = README.read_text(encoding="utf-8")
    flags = re.MULTILINE | re.DOTALL
    match = re.search(rf"^## {re.escape(title)}\n(.*?)(?=^## )", text, flags)
    assert match is not None, f"README has no section {title!r}"
    return match.group(1)


def fenced(body: str, language: str) -> list[str]:
    """Return every fenced block of one language in a section body.

    Parameters
    ----------
    body
        Section text.
    language
        Info string of the fence, such as ``python``.

    Returns
    -------
    list[str]
        Block contents in document order.
    """
    return re.findall(rf"^```{language}\n(.*?)^```$", body, re.MULTILINE | re.DOTALL)


def test_quick_start_prints_the_output_the_readme_shows(tmp_path: Path) -> None:
    """The python block runs and its stdout equals the text block below it."""
    body = section("Quick start")
    (code,) = fenced(body, "python")
    (expected,) = fenced(body, "text")
    script = tmp_path / "quick_start.py"
    script.write_text(code, encoding="utf-8")
    captured = io.StringIO()
    with contextlib.redirect_stdout(captured):
        runpy.run_path(str(script), run_name="__main__")
    assert captured.getvalue() == expected


def test_installation_names_the_tag_of_the_declared_version() -> None:
    """Every install command pins the tag of the package's own version."""
    body = section("Installation")
    tag = f"v{scpn_reactor_kernels.__version__}"
    pins = re.findall(r"scpn-reactor-kernels\.git@(\S+?)\"", body)
    clones = re.findall(r"git clone --branch (\S+) ", body)
    assert pins
    assert clones
    assert set(pins) | set(clones) == {tag}


def test_hash_locked_install_never_builds_with_isolation() -> None:
    """The hash-locked path installs the build lock first, then builds in place.

    With build isolation pip would fetch the build back-end without a hash, so
    every install after the build lock must pass ``--no-build-isolation`` and
    either a hash-locked set or ``--no-deps``.
    """
    (block,) = [b for b in fenced(section("Installation"), "bash") if "git clone" in b]
    installs = [line for line in block.splitlines() if "pip install" in line]
    assert installs[0].endswith("--require-hashes -r requirements-build.txt")
    for line in installs[1:]:
        assert "--no-build-isolation" in line
        assert "--require-hashes" in line or "--no-deps" in line


@pytest.mark.parametrize("title", ["Installation", "Quick start"])
def test_sections_precede_the_architecture_section(title: str) -> None:
    """A reader meets installation and the example before the design detail."""
    text = README.read_text(encoding="utf-8")
    assert text.index(f"## {title}\n") < text.index("## Architecture\n")
