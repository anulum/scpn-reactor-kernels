# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN Reactor Kernels — archive DOI consistency tests

"""The citation file and the README name exactly the issued archive DOIs.

Zenodo issued one concept DOI for every version of this repository and one
version DOI per release. The citation file's ``doi`` is the concept DOI; its
identifiers list the concept DOI and each release's version DOI; the README
citation paragraph links the same DOIs. A DOI that was never issued, or a
version DOI for a version that does not exist yet, is a finding.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
import yaml

import scpn_reactor_kernels

REPO = Path(__file__).resolve().parents[1]
CONCEPT_DOI = "10.5281/zenodo.24963910"
VERSION_DOIS = {"3.0.0": "10.5281/zenodo.24963911"}


def release_key(version: str) -> tuple[int, ...]:
    """Return a comparable key for a plain ``MAJOR.MINOR.PATCH`` version.

    Parameters
    ----------
    version
        Release version without pre-release or local parts.

    Returns
    -------
    tuple[int, ...]
        The numeric components.
    """
    return tuple(int(part) for part in version.split("."))


def doi_findings(citation: dict[str, Any], readme: str, version: str) -> list[str]:
    """Report every disagreement with the issued archive DOIs.

    Parameters
    ----------
    citation
        Decoded ``CITATION.cff``.
    readme
        README text.
    version
        The package version the tree declares.

    Returns
    -------
    list[str]
        Findings; empty when both files name exactly the issued DOIs.
    """
    findings: list[str] = []
    if citation.get("doi") != CONCEPT_DOI:
        findings.append(f"citation doi: {citation.get('doi')!r} is not the concept DOI")
    expected = [
        {
            "type": "doi",
            "value": CONCEPT_DOI,
            "description": "Concept DOI (all versions)",
        }
    ]
    expected += [
        {"type": "doi", "value": doi, "description": f"Version {release} DOI"}
        for release, doi in sorted(
            VERSION_DOIS.items(), key=lambda item: release_key(item[0])
        )
    ]
    if citation.get("identifiers") != expected:
        findings.append("citation identifiers: not exactly the issued DOIs")
    findings.extend(
        f"version DOI for {release}: later than the declared version {version}"
        for release in VERSION_DOIS
        if release_key(release) > release_key(version)
    )
    findings.extend(
        f"README: no link to {doi}"
        for doi in (CONCEPT_DOI, *VERSION_DOIS.values())
        if f"(https://doi.org/{doi})" not in readme
    )
    return findings


def tree_inputs() -> tuple[dict[str, Any], str]:
    """Return the decoded citation file and the README text of this tree.

    Returns
    -------
    tuple[dict[str, Any], str]
        Citation mapping and README text.
    """
    citation = yaml.safe_load((REPO / "CITATION.cff").read_text(encoding="utf-8"))
    assert isinstance(citation, dict)
    return citation, (REPO / "README.md").read_text(encoding="utf-8")


def test_citation_and_readme_name_exactly_the_issued_dois() -> None:
    """The tree agrees with the DOIs Zenodo issued."""
    citation, readme = tree_inputs()
    assert doi_findings(citation, readme, scpn_reactor_kernels.__version__) == []


@pytest.mark.parametrize(
    ("field", "value", "expected"),
    [
        ("doi", "10.5281/zenodo.24963911", "citation doi"),
        ("doi", "10.5281/zenodo.2496391", "citation doi"),
        ("identifiers", [], "citation identifiers"),
    ],
    ids=["version-doi-as-doi", "truncated-doi", "identifiers-dropped"],
)
def test_citation_near_miss_is_detected(
    field: str, value: object, expected: str
) -> None:
    """A wrong or missing citation DOI is a finding."""
    citation, readme = tree_inputs()
    citation[field] = value
    findings = doi_findings(citation, readme, scpn_reactor_kernels.__version__)
    assert any(finding.startswith(expected) for finding in findings), findings


def test_readme_without_the_version_doi_is_detected() -> None:
    """The README citation paragraph must link every version DOI."""
    citation, readme = tree_inputs()
    dropped = readme.replace("(https://doi.org/10.5281/zenodo.24963911)", "", 1)
    findings = doi_findings(citation, dropped, scpn_reactor_kernels.__version__)
    assert "README: no link to 10.5281/zenodo.24963911" in findings


def test_version_doi_ahead_of_the_declared_version_is_detected() -> None:
    """A version DOI may not name a release the tree has not reached."""
    citation, readme = tree_inputs()
    findings = doi_findings(citation, readme, "0.0.9")
    assert "version DOI for 3.0.0: later than the declared version 0.0.9" in findings
