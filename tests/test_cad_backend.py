# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN Reactor Kernels — CAD back-end loader tests

"""The optional back-ends load lazily and their absence is a named refusal."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from package_sets import run_without

from scpn_reactor_kernels.cad._backend import (
    INSTALL_HINT,
    backend_versions,
    load_backend,
)
from scpn_reactor_kernels.errors import CadError, CadUnavailableError, KernelInputError

VERSIONS = (
    "import json; from scpn_reactor_kernels.cad import backend_versions; "
    "print(json.dumps(backend_versions()))"
)
"""Program that prints the versions a process can see."""


def test_missing_backend_is_a_named_refusal(tmp_path: Path) -> None:
    """Without the package the refusal names it and says how to install it."""
    program = (
        "from scpn_reactor_kernels.cad._backend import load_backend\n"
        "load_backend('cadquery')\n"
    )
    done = run_without(tmp_path, ("cadquery",), program)
    assert done.returncode == 1
    assert "ModuleNotFoundError: No module named 'cadquery'" in done.stderr
    last = done.stderr.strip().splitlines()[-1]
    assert last.startswith("scpn_reactor_kernels.errors.CadUnavailableError: cadquery:")
    assert last.endswith(INSTALL_HINT)
    assert issubclass(CadUnavailableError, CadError)
    assert issubclass(CadError, KernelInputError)


def test_versions_report_unavailable_backends(tmp_path: Path) -> None:
    """Each version entry is 'unavailable' where no back-end is installed."""
    done = run_without(tmp_path, ("cadquery", "OCP", "gmsh"), VERSIONS)
    assert (done.returncode, done.stderr) == (0, "")
    assert json.loads(done.stdout) == {
        "cadquery": "unavailable",
        "ocp": "unavailable",
        "gmsh": "unavailable",
    }


@pytest.mark.cad
def test_versions_report_a_partial_installation(tmp_path: Path) -> None:
    """An installation without gmsh still reports the versions of the other two."""
    done = run_without(tmp_path, ("gmsh",), VERSIONS)
    assert done.returncode == 0, done.stderr
    versions = json.loads(done.stdout)
    assert versions == {**backend_versions(), "gmsh": "unavailable"}
    assert "unavailable" not in {versions["cadquery"], versions["ocp"]}


@pytest.mark.cad
def test_versions_report_a_broken_installation(tmp_path: Path) -> None:
    """CadQuery without its OpenCASCADE binding counts as unavailable; gmsh stays."""
    done = run_without(tmp_path, ("OCP",), VERSIONS)
    assert done.returncode == 0, done.stderr
    assert json.loads(done.stdout) == {
        "cadquery": "unavailable",
        "ocp": "unavailable",
        "gmsh": backend_versions()["gmsh"],
    }


def test_versions_are_strings_when_installed() -> None:
    """With the extra installed every version is a non-empty string."""
    pytest.importorskip("cadquery")
    pytest.importorskip("gmsh")
    versions = backend_versions()
    assert set(versions) == {"cadquery", "ocp", "gmsh"}
    assert all(value and value != "unavailable" for value in versions.values())
    assert load_backend("gmsh").__name__ == "gmsh"
