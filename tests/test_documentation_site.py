# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN Reactor Kernels — documentation site tests

"""The documentation site, its reader index and the change fragments stay whole.

The strict build, the link check and the accessibility check run as gates;
these tests hold what those gates do not see: that the hosted workflow runs
the same targets, that the checker they use is locked, and that every
document and fragment is reachable under a configured name.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest
import yaml

REPO = Path(__file__).resolve().parents[1]
DOCS = REPO / "docs"
LINK = re.compile(r"\]\(([^)\s]+)\)")
TARGETS = ("docs", "links", "accessibility", "changelog")


def navigation() -> list[str]:
    """Return the documents of the site navigation in order.

    Returns
    -------
    list[str]
        Paths relative to ``docs``.
    """
    config = yaml.safe_load((REPO / "mkdocs.yml").read_text(encoding="utf-8"))
    pages: list[str] = []
    for entry in config["nav"]:
        for value in entry.values():
            if isinstance(value, str):
                pages.append(value)
            else:
                pages.extend(path for item in value for path in item.values())
    return pages


def test_navigation_holds_every_document_once() -> None:
    """Each Markdown document under ``docs`` is one entry of the navigation."""
    documents = {path.relative_to(DOCS).as_posix() for path in DOCS.rglob("*.md")}
    documents -= {name for name in documents if name.startswith("internal/")}
    assert sorted(navigation()) == sorted(documents)


def test_site_loads_nothing_from_a_third_party() -> None:
    """The theme's remote fonts are off and no remote asset is configured."""
    text = (REPO / "mkdocs.yml").read_text(encoding="utf-8")
    config = yaml.safe_load(text)
    assert config["strict"] is True
    assert config["theme"]["font"] is False
    assert "http" not in text.split("site_name:", 1)[1]


def test_reader_index_lists_the_navigation() -> None:
    """``llms.txt`` starts with its title and links every page of the site."""
    text = (DOCS / "llms.txt").read_text(encoding="utf-8")
    assert text.startswith("# ")
    assert LINK.findall(text) == navigation()


def test_hosted_documentation_workflow_runs_every_target() -> None:
    """The workflow runs the same ``make`` targets a contributor runs."""
    path = REPO / ".github" / "workflows" / "docs.yml"
    steps = yaml.safe_load(path.read_text(encoding="utf-8"))["jobs"]["validate"][
        "steps"
    ]
    runs = {step.get("run") for step in steps}
    makefile = (REPO / "Makefile").read_text(encoding="utf-8")
    for target in TARGETS:
        assert f"make {target}" in runs, target
        assert re.search(rf"^{target}:", makefile, re.MULTILINE), target


def test_accessibility_checker_is_locked_and_scanned() -> None:
    """Every package has an integrity digest and the lock is audited."""
    root = REPO / ".github" / "web-checks"
    manifest = json.loads((root / "package.json").read_text(encoding="utf-8"))
    lock = json.loads((root / "package-lock.json").read_text(encoding="utf-8"))
    packages = {name: item for name, item in lock["packages"].items() if name}
    assert packages
    assert all(item["integrity"].startswith("sha512-") for item in packages.values())
    for name, version in manifest["devDependencies"].items():
        assert packages[f"node_modules/{name}"]["version"] == version
    audit = REPO / ".github" / "workflows" / "security-audit.yml"
    assert "-L .github/web-checks/package-lock.json" in audit.read_text(
        encoding="utf-8"
    )


def fragment_findings(names: list[str]) -> list[str]:
    """Report the change fragments that Towncrier would not render.

    Parameters
    ----------
    names
        File names inside ``changelog.d`` without its guide and template.

    Returns
    -------
    list[str]
        Names that are not ``<short-name>.<configured type>.md``.
    """
    config = tomllib.loads((REPO / "pyproject.toml").read_text(encoding="utf-8"))
    types = "|".join(item["directory"] for item in config["tool"]["towncrier"]["type"])
    pattern = re.compile(rf"^[a-z0-9]+(?:-[a-z0-9]+)*\.(?:{types})\.md$")
    return [name for name in names if not pattern.match(name)]


def test_every_change_fragment_has_a_configured_type() -> None:
    """The directory holds its guide, its template and renderable fragments only."""
    names = {path.name for path in (REPO / "changelog.d").iterdir()}
    assert names >= {"README.md", "changes.md.j2"}
    assert fragment_findings(sorted(names - {"README.md", "changes.md.j2"})) == []


@pytest.mark.parametrize("name", ["site.md", "site.feature.md", "New Site.added.md"])
def test_a_fragment_outside_the_convention_is_detected(name: str) -> None:
    """A missing or unknown type and an unusable name are findings."""
    assert fragment_findings([name]) == [name]


def test_a_rendered_change_leaves_its_ownership_header_out(tmp_path: Path) -> None:
    """Towncrier renders the text of a fragment with an even heading and no header."""
    guide = (REPO / "changelog.d" / "README.md").read_text(encoding="utf-8")
    header = guide[: guide.index("-->") + 3]
    folder = tmp_path / "changelog.d"
    folder.mkdir()
    (tmp_path / "pyproject.toml").write_bytes((REPO / "pyproject.toml").read_bytes())
    template = "changes.md.j2"
    (folder / template).write_bytes((REPO / "changelog.d" / template).read_bytes())
    for name, text in (("b.fixed.md", "One line."), ("a.added.md", "Two\nlines.")):
        (folder / name).write_text(f"{header}\n\n{text}\n", encoding="utf-8")
    options = ["--draft", "--version", "1.2.3", "--date", "2026-01-02"]
    done = subprocess.run(
        [sys.executable, "-m", "towncrier", "build", *options],
        cwd=tmp_path,
        capture_output=True,
        check=True,
    )
    rendered = done.stdout.decode("utf-8")
    start = rendered.index("## [1.2.3]")
    assert rendered[start:].strip() == (
        "## [1.2.3] - 2026-01-02\n\n"
        "### Added\n\n- Two\n  lines.\n\n"
        "### Fixed\n\n- One line."
    )
