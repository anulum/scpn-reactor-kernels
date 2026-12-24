# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN Reactor Kernels — repository-level truth tests

"""Repository-level contract tests: the scaffold stays truthful."""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

import pytest

from manifest_io import load_json_object, sha256_of_file

REPO = Path(__file__).resolve().parents[1]

REQUIRED_PATHS = (
    ".devcontainer/devcontainer.json",
    ".editorconfig",
    ".gitattributes",
    ".github/CODEOWNERS",
    ".github/FUNDING.yml",
    ".github/dependabot.yml",
    ".github/pull_request_template.md",
    ".github/ISSUE_TEMPLATE/bug_report.yml",
    ".github/ISSUE_TEMPLATE/config.yml",
    ".github/ISSUE_TEMPLATE/feature_request.yml",
    ".github/workflow-inventory.json",
    ".github/workflows/ci.yml",
    ".github/workflows/reusable-static-policy.yml",
    ".github/workflows/reusable-tests.yml",
    ".gitignore",
    ".pre-commit-config.yaml",
    ".vale.ini",
    ".zenodo.json",
    "ARCHITECTURE.md",
    "CHANGELOG.md",
    "CITATION.cff",
    "CODE_OF_CONDUCT.md",
    "CONTRIBUTING.md",
    "CONTRIBUTORS.md",
    "GOVERNANCE.md",
    "LICENSE",
    "Makefile",
    "NOTICE.md",
    "README.md",
    "REUSE.toml",
    "ROADMAP.md",
    "SECURITY-INSIGHTS.yml",
    "SECURITY.md",
    "SUPPORT.md",
    "VALIDATION.md",
    "changelog.d/README.md",
    "codemeta.json",
    "benchmarks/geometry_tessellation.py",
    "benchmarks/results/geometry_tessellation.local.json",
    "benchmarks/transcendental.py",
    "benchmarks/results/transcendental.local.json",
    "benchmarks/bessel.py",
    "benchmarks/results/bessel.local.json",
    "benchmarks/cad.py",
    "benchmarks/results/cad.local.json",
    "conftest.py",
    "docs/ARCHITECTURE.md",
    "docs/THREAT_MODEL.md",
    "docs/adr/0001-repository-boundary.md",
    "docs/index.md",
    "docs/llms.txt",
    "mkdocs.yml",
    "docs/adr/0002-geometry-kernels.md",
    "docs/adr/0003-numerics-transcendental-kernels.md",
    "docs/adr/0004-first-consumer-pin.md",
    "docs/adr/0005-numerics-bessel-kernels.md",
    "docs/adr/0006-cad-kernels.md",
    "docs/adr/0015-bodies-without-curvature.md",
    "docs/adr/0016-arbitrary-angle-trigonometry.md",
    "docs/adr/0017-aimed-and-spherical-placement.md",
    "docs/adr/0018-cad-aimed-placement.md",
    "docs/benchmarks.md",
    "kernel-inventory.json",
    "kernels-domain.json",
    "pyproject.toml",
    "requirements-dev.txt",
    "rust/Cargo.toml",
    "rust/Cargo.lock",
    "rust/pyproject.toml",
    "rust/src/lib.rs",
    "rust/src/geometry/mod.rs",
    "rust/src/geometry/trig.rs",
    "rust/src/geometry/primitives.rs",
    "rust/src/geometry/mesh.rs",
    "rust/src/numerics/mod.rs",
    "rust/src/numerics/transcendental.rs",
    "rust/src/numerics/bessel.rs",
    "src/scpn_reactor_kernels/__init__.py",
    "src/scpn_reactor_kernels/errors.py",
    "src/scpn_reactor_kernels/validation.py",
    "src/scpn_reactor_kernels/geometry/__init__.py",
    "src/scpn_reactor_kernels/geometry/trig.py",
    "src/scpn_reactor_kernels/geometry/mesh.py",
    "src/scpn_reactor_kernels/geometry/primitives.py",
    "src/scpn_reactor_kernels/geometry/export.py",
    "src/scpn_reactor_kernels/numerics/__init__.py",
    "src/scpn_reactor_kernels/numerics/transcendental.py",
    "src/scpn_reactor_kernels/numerics/bessel.py",
    "src/scpn_reactor_kernels/cad/__init__.py",
    "src/scpn_reactor_kernels/cad/_backend.py",
    "src/scpn_reactor_kernels/cad/solids.py",
    "src/scpn_reactor_kernels/cad/assembly.py",
    "src/scpn_reactor_kernels/cad/step.py",
    "src/scpn_reactor_kernels/cad/facet.py",
    "src/scpn_reactor_kernels/cad/volume_mesh.py",
    "tools/preflight.py",
    "tools/validate_kernels_domain.py",
    "tools/generate_kernel_inventory.py",
)

REQUIRED_IGNORE_LINES = (
    "/BACKUP/",
    "/ARCHIVE/",
    "/.coordination/",
    "/04_ARCANE_SAPIENCE/",
)

FORBIDDEN_BADGE_MARKERS = (
    "api.reuse.software/badge/",
    "api.securityscorecards.dev/",
    "bestpractices.dev/projects/",
    "pypi.org/project/",
)

WORKFLOW_BADGES = {
    "CI": "ci.yml",
    "CodeQL": "codeql.yml",
    "Pre-commit": "pre-commit.yml",
    "Security audit": "security-audit.yml",
    "Docs": "docs.yml",
}
STATIC_BADGES = {
    "OpenSSF Scorecard": (
        "https://api.scorecard.dev/projects/github.com/anulum/scpn-reactor-kernels/badge",
        "https://scorecard.dev/viewer/?uri=github.com/anulum/scpn-reactor-kernels",
    ),
    "DOI": (
        "https://zenodo.org/badge/DOI/10.5281/zenodo.24963910.svg",
        "https://doi.org/10.5281/zenodo.24963910",
    ),
    "License: AGPL-3.0-or-later": (
        "https://img.shields.io/badge/License-AGPL--3.0--or--later-blue.svg",
        "LICENSE",
    ),
    "Commercial license available": (
        "https://img.shields.io/badge/Commercial_license-available-success.svg",
        "mailto:protoscience@anulum.li?subject=SCPN%20Reactor%20Kernels%20Commercial%20License",
    ),
    "Sponsor": (
        (
            "https://img.shields.io/badge/Sponsor-GitHub%20Sponsors-ea4aaa"
            "?logo=githubsponsors&logoColor=white"
        ),
        "https://github.com/sponsors/anulum",
    ),
    "Buy Me a Coffee": (
        (
            "https://img.shields.io/badge/Buy%20Me%20a%20Coffee-anulum-ffdd00"
            "?logo=buymeacoffee&logoColor=black"
        ),
        "https://buymeacoffee.com/anulum",
    ),
}
WORKFLOW_ROOT = "https://github.com/anulum/scpn-reactor-kernels/actions/workflows/"
BADGE = re.compile(r"\[!\[([^\]]+)\]\(([^)\s]+)\)\]\(([^)\s]+)\)")


@pytest.mark.parametrize("relative", REQUIRED_PATHS)
def test_required_path_exists_and_is_not_empty(relative: str) -> None:
    """Every required surface exists with content."""
    path = REPO / relative
    assert path.is_file(), relative
    assert path.stat().st_size > 0, relative


def test_gitignore_carries_defensive_lines() -> None:
    """The ignore rules keep agent-state and backup trees out."""
    lines = {
        line.strip()
        for line in (REPO / ".gitignore").read_text(encoding="utf-8").splitlines()
    }
    for required in REQUIRED_IGNORE_LINES:
        assert required in lines, required


def test_readme_carries_no_unearned_badge() -> None:
    """No badge appears before its live evidence exists."""
    readme = (REPO / "README.md").read_text(encoding="utf-8")
    for marker in FORBIDDEN_BADGE_MARKERS:
        assert marker not in readme, marker


def earned_badge_findings(readme: str) -> list[str]:
    """Report every README badge that is not bound to earned evidence.

    Parameters
    ----------
    readme
        README source.

    Returns
    -------
    list[str]
        Findings for unknown badges, badges bound to the wrong object,
        workflow badges without a workflow file, and a missing earned
        badge; empty when the block is exactly the qualified set.
    """
    findings: list[str] = []
    seen: set[str] = set()
    for label, image, target in BADGE.findall(readme):
        seen.add(label)
        if label in WORKFLOW_BADGES:
            workflow = WORKFLOW_BADGES[label]
            expected = (
                f"{WORKFLOW_ROOT}{workflow}/badge.svg?branch=main",
                f"{WORKFLOW_ROOT}{workflow}",
            )
            if not (REPO / ".github" / "workflows" / workflow).is_file():
                findings.append(f"{label}: workflow {workflow} does not exist")
        elif label in STATIC_BADGES:
            expected = STATIC_BADGES[label]
        else:
            findings.append(f"{label}: badge is not in the qualified set")
            continue
        if (image, target) != expected:
            findings.append(f"{label}: bound to {image} -> {target}")
    missing = (set(WORKFLOW_BADGES) | set(STATIC_BADGES)) - seen
    findings.extend(f"{label}: earned badge missing" for label in sorted(missing))
    return findings


def test_readme_badges_are_exactly_the_earned_set() -> None:
    """Every badge is bound to this repository's earned evidence."""
    readme = (REPO / "README.md").read_text(encoding="utf-8")
    assert earned_badge_findings(readme) == []


@pytest.mark.parametrize(
    ("before", "after", "expected"),
    [
        ("workflows/ci.yml/badge.svg", "workflows/ci2.yml/badge.svg", "CI: bound"),
        ("scpn-reactor-kernels/actions", "scpn-fusion-core/actions", "CI: bound"),
        ("[![Docs]", "[![Coverage]", "Coverage: badge is not"),
        ("[![Sponsor]", "[![Sponsors]", "Sponsor: earned badge missing"),
        ("zenodo.24963910.svg", "zenodo.24963911.svg", "DOI: bound"),
        (
            "api.scorecard.dev/projects",
            "api.scorecard.dev/project",
            "OpenSSF Scorecard: bound",
        ),
    ],
    ids=[
        "wrong-workflow",
        "foreign-repository",
        "unknown-badge",
        "dropped-badge",
        "version-doi-in-badge",
        "wrong-scorecard-path",
    ],
)
def test_unbound_badge_is_detected(before: str, after: str, expected: str) -> None:
    """A badge bound to anything but the earned evidence is a finding."""
    readme = (REPO / "README.md").read_text(encoding="utf-8")
    assert before in readme
    findings = earned_badge_findings(readme.replace(before, after, 1))
    assert any(finding.startswith(expected) for finding in findings), findings


def test_changelog_starts_unreleased() -> None:
    """The changelog carries an Unreleased section and no invented release."""
    changelog = (REPO / "CHANGELOG.md").read_text(encoding="utf-8")
    assert "[Unreleased]" in changelog


def test_cad_extra_and_its_lock_hold_one_trame_major() -> None:
    """The extra pins both back-ends; the locked Trame packages share one major."""
    with (REPO / "pyproject.toml").open("rb") as project_file:
        project = tomllib.load(project_file)
    cad_requirements = project["project"]["optional-dependencies"]["cad"]
    assert cad_requirements == ["cadquery==2.8.0", "gmsh==4.15.2"]
    lock = (REPO / "requirements-cad.txt").read_text(encoding="utf-8")
    majors = dict(re.findall(r"(?m)^(trame|trame-client|trame-server)==(\d+)\.", lock))
    assert majors == {"trame": "4", "trame-client": "4", "trame-server": "4"}


def test_manifest_declares_the_library_truth() -> None:
    """The manifest names the library, its kernels and its empty claims."""
    manifest = load_json_object(REPO / "kernels-domain.json")
    assert manifest["project"] == "SCPN-REACTOR-KERNELS"
    assert manifest["library"]["distribution"] == "scpn-reactor-kernels"
    assert manifest["library"]["package"] == "scpn_reactor_kernels"
    assert manifest["evidence_maturity"] == "computational_prototype"
    assert [kernel["identifier"] for kernel in manifest["kernels"]] == [
        "geometry_unit_circle",
        "geometry_mesh_contract",
        "geometry_primitives",
        "geometry_exports",
        "geometry_profiles",
        "geometry_spheres",
        "geometry_placement",
        "numerics_transcendental",
        "numerics_bessel",
        "cad_brep_solids",
        "cad_step_export",
        "cad_faceting",
        "cad_volume_mesh",
        "cad_profiles",
        "cad_spheres",
        "cad_evidence",
        "cad_placement",
    ]
    assert manifest["owned_domains"] == [
        "shared_physics_geometry_and_numerics_kernels",
        "shared_physics_kernels",
        "shared_geometry_kernels",
        "shared_numerical_integrators",
        "shared_cad_and_meshing_adapters",
    ]
    assert manifest["claims"] == []
    assert manifest["consumers"] == [
        {
            "project": "SCPN-BEAM-TARGET-CORE",
            "version": "0.1.0.dev0",
            "source_commit": "9ea9eaee41a4378a8c23e647bbfde01bfb21bc49",
            "inventory_sha256": (
                "943d8f7a3e96069309ceab13f92d0c3fe86838216d23a067c531b50f45db8462"
            ),
        },
        {
            "project": "SCPN-DENSE-PLASMA-FOCUS-CORE",
            "version": "0.1.0.dev0",
            "source_commit": "98e6de5139f8856f5d50b4ac86f531b7dc38c1dc",
            "inventory_sha256": (
                "8b409c63435088f2e36d66322ec7a379243474bf8b99856100e8fc4c8add679a"
            ),
        },
        {
            "project": "SCPN-FRC-CORE",
            "version": "0.1.0.dev0",
            "source_commit": "7f419ea413af0e8fc051587ec0b3c83edf209c9f",
            "inventory_sha256": (
                "c1db6afb2dc0f196500514bcc53305c2bc69878e6e5d61730c76e3afcdc418f6"
            ),
        },
        {
            "project": "SCPN-FUSION-FISSION-HYBRID-CORE",
            "version": "0.1.0.dev0",
            "source_commit": "9ea9eaee41a4378a8c23e647bbfde01bfb21bc49",
            "inventory_sha256": (
                "943d8f7a3e96069309ceab13f92d0c3fe86838216d23a067c531b50f45db8462"
            ),
        },
        {
            "project": "SCPN-ICF-BEAM-CORE",
            "version": "0.1.0.dev0",
            "source_commit": "4d48b811ebf0c5a633963c047410c790ed0daa57",
            "inventory_sha256": (
                "de551e5ee272c42c646a89b77be5ad7a0475ceda951b0ac2d8a975fd00c42b79"
            ),
        },
        {
            "project": "SCPN-ICF-IMPACT-CORE",
            "version": "0.1.0.dev0",
            "source_commit": "4095aa8304974fd44d02c718d36eafc69b254944",
            "inventory_sha256": (
                "704bcca75675615fa87ff1c1debdf594f3dcdb9df17b19de48ef28046f95a303"
            ),
        },
        {
            "project": "SCPN-ICF-LASER-CORE",
            "version": "0.1.0.dev0",
            "source_commit": "4d48b811ebf0c5a633963c047410c790ed0daa57",
            "inventory_sha256": (
                "de551e5ee272c42c646a89b77be5ad7a0475ceda951b0ac2d8a975fd00c42b79"
            ),
        },
        {
            "project": "SCPN-LEVITATED-DIPOLE-CORE",
            "version": "2.0.0.dev0",
            "source_commit": "c83745c6011d9b0ea6c413cf0b7d607c724090e7",
            "inventory_sha256": (
                "46dc34f9a3c7f498c454bd3219c0233848a71405371ee947d4ab79cf2f5d63f8"
            ),
        },
        {
            "project": "SCPN-MIF-LINER-CORE",
            "version": "0.1.0.dev0",
            "source_commit": "5bb26fd6bfd43acec34c3df9ef4c074532d671e4",
            "inventory_sha256": (
                "4e3f85ff448b6ff86ff85cda007319c0edb31553d0e2874e0578da9fd4ede888"
            ),
        },
        {
            "project": "SCPN-MIF-MAGLIF-CORE",
            "version": "0.1.0.dev0",
            "source_commit": "d9db5a425ae744bf60659edc7a1c3dda16bb1802",
            "inventory_sha256": (
                "9c43405ec5a184b813171f29ac0fc1a44eb0860777de9b08e65cd4a7554abb57"
            ),
        },
        {
            "project": "SCPN-MIF-PLASMA-JET-CORE",
            "version": "0.1.0.dev0",
            "source_commit": "86f14c0f0fd2dfb05e4cf9c78bad6308dcd5197e",
            "inventory_sha256": (
                "2bcbfd2adb3873ed38508bebefc3b5175fae9548fb372c9efa7cb845157ff7ac"
            ),
        },
        {
            "project": "SCPN-MIRROR-CORE",
            "version": "2.0.0.dev0",
            "source_commit": "c83745c6011d9b0ea6c413cf0b7d607c724090e7",
            "inventory_sha256": (
                "46dc34f9a3c7f498c454bd3219c0233848a71405371ee947d4ab79cf2f5d63f8"
            ),
        },
        {
            "project": "SCPN-RFP-CORE",
            "version": "0.1.0.dev0",
            "source_commit": "98e6de5139f8856f5d50b4ac86f531b7dc38c1dc",
            "inventory_sha256": (
                "8b409c63435088f2e36d66322ec7a379243474bf8b99856100e8fc4c8add679a"
            ),
        },
        {
            "project": "SCPN-SPHEROMAK-CORE",
            "version": "0.1.0.dev0",
            "source_commit": "98e6de5139f8856f5d50b4ac86f531b7dc38c1dc",
            "inventory_sha256": (
                "8b409c63435088f2e36d66322ec7a379243474bf8b99856100e8fc4c8add679a"
            ),
        },
        {
            "project": "SCPN-THETA-PINCH-CORE",
            "version": "2.0.0.dev0",
            "source_commit": "c83745c6011d9b0ea6c413cf0b7d607c724090e7",
            "inventory_sha256": (
                "46dc34f9a3c7f498c454bd3219c0233848a71405371ee947d4ab79cf2f5d63f8"
            ),
        },
        {
            "project": "SCPN-TOKAMAK-CORE",
            "version": "0.1.0.dev0",
            "source_commit": "9ea9eaee41a4378a8c23e647bbfde01bfb21bc49",
            "inventory_sha256": (
                "943d8f7a3e96069309ceab13f92d0c3fe86838216d23a067c531b50f45db8462"
            ),
        },
        {
            "project": "SCPN-Z-PINCH-CORE",
            "version": "0.1.0.dev0",
            "source_commit": "98e6de5139f8856f5d50b4ac86f531b7dc38c1dc",
            "inventory_sha256": (
                "8b409c63435088f2e36d66322ec7a379243474bf8b99856100e8fc4c8add679a"
            ),
        },
    ]


def test_inventory_embeds_current_manifest_digest() -> None:
    """The generated inventory points at the exact committed manifest bytes."""
    digest = sha256_of_file(REPO / "kernels-domain.json")
    inventory = load_json_object(REPO / "kernel-inventory.json")
    assert inventory["source"]["manifest_sha256"] == digest
    assert inventory["implemented_kernel_count"] == 17


def test_no_agent_state_trees_exist() -> None:
    """Forbidden agent-state paths are absent from the repository."""
    for forbidden in (
        ".coordination",
        "04_ARCANE_SAPIENCE",
        "BACKUP",
        "ARCHIVE",
    ):
        assert not (REPO / forbidden).exists(), forbidden


def test_package_agrees_with_manifest_truth() -> None:
    """The package identity matches the manifest's library block."""
    import scpn_reactor_kernels

    manifest = load_json_object(REPO / "kernels-domain.json")
    assert scpn_reactor_kernels.__name__ == manifest["library"]["package"]
    assert (REPO / "src" / "scpn_reactor_kernels" / "py.typed").is_file()
