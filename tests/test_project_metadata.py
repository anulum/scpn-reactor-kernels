# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN Reactor Kernels — metadata agreement tests

"""Citation, security and container metadata agree with the repository.

``CITATION.cff`` is the source of the project's title, author and licence;
every other metadata file repeats them for a different reader. A value that
differs, a missing release or DOI, or a container without a digest fails here.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest
import yaml

REPO = Path(__file__).resolve().parents[1]
DIGEST = re.compile(r"^[a-z0-9./-]+:[A-Za-z0-9._-]+@sha256:[0-9a-f]{64}$")
CONTACT = "protoscience@anulum.li"


def load(name: str) -> dict[str, Any]:
    """Return one JSON or YAML metadata file as a mapping.

    Parameters
    ----------
    name
        Repository-relative path.

    Returns
    -------
    dict[str, Any]
        The parsed document.
    """
    data = yaml.safe_load((REPO / name).read_text(encoding="utf-8"))
    assert isinstance(data, dict), name
    return data


def codemeta_findings(meta: dict[str, Any]) -> list[str]:
    """Report every CodeMeta member that differs from the citation metadata.

    Parameters
    ----------
    meta
        Parsed ``codemeta.json``.

    Returns
    -------
    list[str]
        Names of the missing or differing members.
    """
    citation, archive = load("CITATION.cff"), load(".zenodo.json")
    author = citation["authors"][0]
    expected = {
        "name": citation["title"],
        "description": archive["description"],
        "keywords": archive["keywords"],
        "license": f"https://spdx.org/licenses/{citation['license']}",
        "version": citation["version"],
        "identifier": f"https://doi.org/{citation['doi']}",
        "codeRepository": load("SECURITY-INSIGHTS.yml")["repository"]["url"],
    }
    findings = [name for name, value in expected.items() if meta.get(name) != value]
    person = meta["author"][0]
    if (person["id"], person["givenName"], person["familyName"]) != (
        author["orcid"],
        author["given-names"],
        author["family-names"],
    ):
        findings.append("author")
    return findings


def test_codemeta_repeats_the_citation_metadata() -> None:
    """CodeMeta states the cited title, author, licence, release and DOI."""
    assert codemeta_findings(load("codemeta.json")) == []


@pytest.mark.parametrize(
    ("member", "value"),
    [
        ("name", "Another project"),
        ("license", "https://spdx.org/licenses/MIT"),
        ("version", "0.0.1"),
        ("identifier", "https://doi.org/10.5281/zenodo.1"),
        ("codeRepository", "https://github.com/anulum/another"),
    ],
)
def test_a_diverging_codemeta_member_is_detected(member: str, value: str) -> None:
    """A changed title, licence, release, DOI or address is a finding."""
    assert codemeta_findings({**load("codemeta.json"), member: value}) == [member]


def test_security_insights_name_the_policy_contact() -> None:
    """Security Insights carries schema 2.2.0, the address and the contact."""
    insights = load("SECURITY-INSIGHTS.yml")
    reporting = insights["project"]["vulnerability-reporting"]
    assert insights["header"]["schema-version"] == "2.2.0"
    assert insights["project"]["name"] == load("CITATION.cff")["title"]
    address = insights["repository"]["url"]
    assert address in (REPO / "SUPPORT.md").read_text(encoding="utf-8")
    assert reporting["policy"] == f"{address}/blob/main/SECURITY.md"
    assert insights["repository"]["license"]["expression"] == "AGPL-3.0-or-later"
    assert reporting["reports-accepted"] is True
    assert reporting["contact"]["email"] == CONTACT
    assert CONTACT in (REPO / "SECURITY.md").read_text(encoding="utf-8")


def test_development_container_is_pinned_and_builds_the_locked_toolchain() -> None:
    """The container image has a digest and installs the hash-locked set."""
    container = json.loads(
        (REPO / ".devcontainer" / "devcontainer.json").read_text(encoding="utf-8")
    )
    assert DIGEST.match(container["image"])
    assert container["postCreateCommand"].split(" && ")[-1] == "make venv"
    makefile = (REPO / "Makefile").read_text(encoding="utf-8")
    assert re.search(r"install --require-virtualenv --require-hashes -r ", makefile)


def test_an_image_without_a_digest_is_not_pinned() -> None:
    """A tag alone can change under the same name."""
    assert not DIGEST.match("mcr.microsoft.com/devcontainers/python:3.14-bookworm")


def test_dependabot_covers_every_ecosystem_present() -> None:
    """Each kind of dependency file in the tree has its update entry."""
    updates = load(".github/dependabot.yml")["updates"]
    entries = {(item["package-ecosystem"], item["directory"]) for item in updates}
    assert {item["schedule"]["interval"] for item in updates} == {"monthly"}
    for item in updates:
        (group,) = item["groups"].values()
        assert group == {"update-types": ["minor", "patch"]}, item["package-ecosystem"]
    assert entries == {
        ("pip", "/"),
        ("cargo", "/rust"),
        ("github-actions", "/"),
        ("npm", "/.github/web-checks"),
        ("devcontainers", "/"),
    }
