# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN Reactor Kernels — volume mesh tests

"""The gmsh volume mesh is deterministic, summarised and checked against the B-rep."""

from __future__ import annotations

import math
import os
import subprocess
import sys
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import pytest

from cad_fixtures import assembly
from scpn_reactor_kernels.cad import (
    MSH_FORMAT,
    VolumeEntity,
    VolumeMesh,
    gmsh_volume_mesh,
    step_bytes,
    tetrahedron_volume,
)
from scpn_reactor_kernels.cad._backend import load_backend
from scpn_reactor_kernels.cad.volume_mesh import MODEL_NAME, read_volume_entity
from scpn_reactor_kernels.errors import CadError

pytestmark = pytest.mark.cad

gmsh = pytest.importorskip("gmsh")

LENGTH_M = 0.02
CALLER_MODEL = "caller_model"
CALLER_OPTIONS = (
    ("Mesh.Algorithm", 5.0),
    ("Mesh.Algorithm3D", 7.0),
    ("Mesh.Optimize", 0.0),
    ("Mesh.RecombineAll", 1.0),
    ("Mesh.ElementOrder", 2.0),
    ("Mesh.MshFileVersion", 2.2),
    ("Mesh.MeshSizeFactor", 3.0),
    ("General.Verbosity", 4.0),
)
STEP_WITHOUT_A_VOLUME = (
    b"ISO-10303-21;\nHEADER;\nFILE_DESCRIPTION(('x'),'2;1');\n"
    b"FILE_NAME('x','2000-01-01T00:00:00',(''),(''),'','','');\n"
    b"FILE_SCHEMA(('AUTOMOTIVE_DESIGN { 1 0 10303 214 1 1 1 1 }'));\n"
    b"ENDSEC;\nDATA;\nENDSEC;\nEND-ISO-10303-21;\n"
)


@pytest.fixture(autouse=True)
def _no_session_leaks_between_tests() -> Iterator[None]:
    """Leave gmsh uninitialised whatever a test does to it.

    These tests are the only ones in the suite that open real gmsh
    sessions, and a session left open would silently change which branch
    of the ownership contract every later test takes.
    """
    yield
    while gmsh.isInitialized():
        gmsh.finalize()


@pytest.fixture(scope="module")
def step() -> bytes:
    """Return the reference assembly, built once for the whole module."""
    return step_bytes(assembly(), {"test": True})


def open_caller_session(model: str = CALLER_MODEL) -> None:
    """Open a session the way a consumer that owns gmsh would."""
    gmsh.initialize()
    gmsh.option.setString("Geometry.OCCTargetUnit", "MM")
    for option, value in CALLER_OPTIONS:
        gmsh.option.setNumber(option, value)
    gmsh.model.add(model)


def caller_state() -> dict[str, Any]:
    """Everything a caller can observe of its own session."""
    return {
        "initialized": int(gmsh.isInitialized()),
        "models": sorted(gmsh.model.list()),
        "current_model": gmsh.model.getCurrent(),
        "options": {name: gmsh.option.getNumber(name) for name, _ in CALLER_OPTIONS},
        "target_unit": gmsh.option.getString("Geometry.OCCTargetUnit"),
    }


def test_volume_mesh_is_deterministic_and_consistent() -> None:
    """Two runs give the same bytes; tetrahedra volumes track the B-rep volumes."""
    built = assembly()
    step = step_bytes(built, {"test": True})
    first = gmsh_volume_mesh(step, LENGTH_M)
    second = gmsh_volume_mesh(step, LENGTH_M)
    assert isinstance(first, VolumeMesh)
    assert first.msh_bytes == second.msh_bytes
    assert first.msh_sha256() == second.msh_sha256()
    assert first.msh_bytes.startswith(b"$MeshFormat\n4.1 0 8\n")
    assert first.node_count > 0
    assert first.element_count == sum(e.element_count for e in first.entities)
    assert len(first.entities) == 2
    brep_total = sum(body.volume_m3 for body in built.bodies)
    assert math.isclose(first.total_volume_m3, brep_total, rel_tol=2.0e-2)
    per_body = sorted(body.volume_m3 for body in built.bodies)
    per_entity = sorted(entity.volume_m3 for entity in first.entities)
    for got, reference in zip(per_entity, per_body, strict=True):
        assert math.isclose(got, reference, rel_tol=3.0e-2)
    record = first.summary_record()
    assert record["format"] == MSH_FORMAT
    assert record["characteristic_length_m"] == LENGTH_M
    assert record["msh_sha256"] == first.msh_sha256()
    assert [entity["tag"] for entity in record["entities"]] == [1, 2]
    assert isinstance(first.entities[0], VolumeEntity)


def test_volume_mesh_honours_step_units(tmp_path: Path) -> None:
    """Metre and millimetre encodings of one physical body mesh in cubic metres."""
    from cad_fixtures import prism
    from scpn_reactor_kernels.cad import BrepAssembly

    body = prism()
    built = BrepAssembly((body,))
    metre_step = step_bytes(built, {"test": True})
    millimetre_path = tmp_path / "prism_mm.step"
    built.to_cadquery().export(str(millimetre_path), unit="M", outputUnit="MM")
    millimetre_step = millimetre_path.read_bytes()
    assert metre_step != millimetre_step
    cadquery = load_backend("cadquery")
    solid = cadquery.importers.importStep(str(millimetre_path), unit="M").val()
    expected = 0.06 * 0.09 * (0.14 + 0.02)
    assert math.isclose(float(solid.Volume()), expected, rel_tol=1e-9)
    gmsh.initialize(interruptible=False)
    gmsh.option.setString("Geometry.OCCTargetUnit", "MM")
    gmsh.finalize()
    for encoded_step in (metre_step, millimetre_step):
        # The coarse box mesh also bounds a wrong-unit regression's cost.
        mesh = gmsh_volume_mesh(encoded_step, 1000.0)
        assert math.isclose(mesh.total_volume_m3, expected, rel_tol=1e-9)
        assert len(mesh.entities) == 1
        assert mesh.node_count > 0
        assert mesh.element_count > 0


def test_tetrahedron_volume_closed_form() -> None:
    """The unit right tetrahedron has volume 1/6; orientation does not matter."""
    corners = ((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
    assert tetrahedron_volume(*corners) == 1.0 / 6.0
    assert (
        tetrahedron_volume(corners[0], corners[2], corners[1], corners[3]) == 1.0 / 6.0
    )


@pytest.mark.parametrize(
    ("step", "length", "fragment"),
    [
        (b"", LENGTH_M, "non-empty"),
        (b"ISO-10303-21;", 0.0, "characteristic_length_m"),
        (b"ISO-10303-21;", math.nan, "characteristic_length_m"),
    ],
)
def test_invalid_inputs_are_refused(step: bytes, length: float, fragment: str) -> None:
    """Empty STEP bytes and non-positive lengths are refused before gmsh runs."""
    with pytest.raises(CadError, match=fragment):
        gmsh_volume_mesh(step, length)


def test_step_without_a_volume_is_refused() -> None:
    """A Part 21 file with no solid yields no volume entity and is refused."""
    empty = (
        b"ISO-10303-21;\nHEADER;\nFILE_DESCRIPTION(('x'),'2;1');\n"
        b"FILE_NAME('x','2000-01-01T00:00:00',(''),(''),'','','');\n"
        b"FILE_SCHEMA(('AUTOMOTIVE_DESIGN { 1 0 10303 214 1 1 1 1 }'));\n"
        b"ENDSEC;\nDATA;\nENDSEC;\nEND-ISO-10303-21;\n"
    )
    with pytest.raises(CadError, match="no volume entity"):
        gmsh_volume_mesh(empty, LENGTH_M)


@pytest.mark.parametrize("use_valid_step", [True, False])
def test_existing_session_is_refused_without_mutation(
    step: bytes, *, use_valid_step: bool
) -> None:
    """Both inputs preserve caller models, options and derived state."""
    open_caller_session(model=MODEL_NAME)
    gmsh.model.occ.addBox(0.0, 0.0, 0.0, 1.0, 1.0, 1.0)
    gmsh.model.occ.synchronize()
    before = caller_state()
    entities = gmsh.model.getEntities()
    bounding = gmsh.option.getNumber("General.BoundingBoxSize")
    with pytest.raises(CadError, match="existing caller session"):
        gmsh_volume_mesh(step if use_valid_step else STEP_WITHOUT_A_VOLUME, LENGTH_M)
    assert caller_state() == before
    assert gmsh.model.getEntities() == entities
    assert gmsh.option.getNumber("General.BoundingBoxSize") == bounding


def test_owned_session_is_closed_after_a_real_refusal() -> None:
    """A STEP file without a volume is refused and the owned session is closed."""
    with pytest.raises(CadError, match="no volume entity"):
        gmsh_volume_mesh(STEP_WITHOUT_A_VOLUME, LENGTH_M)
    assert not gmsh.isInitialized()


@pytest.mark.parametrize("order", [1, 2])
def test_only_four_node_tetrahedra_are_summed(order: int) -> None:
    """First-order elements are summed; a real second-order mesh is refused."""
    gmsh.initialize(readConfigFiles=False)
    gmsh.option.setNumber("General.Terminal", 0.0)
    gmsh.option.setNumber("Mesh.ElementOrder", float(order))
    box = gmsh.model.occ.addBox(0.0, 0.0, 0.0, 1.0, 2.0, 3.0)
    gmsh.model.occ.synchronize()
    gmsh.model.mesh.generate(3)
    tags, coordinates, _ = gmsh.model.mesh.getNodes()
    points = {
        int(tag): (
            float(coordinates[3 * index]),
            float(coordinates[3 * index + 1]),
            float(coordinates[3 * index + 2]),
        )
        for index, tag in enumerate(tags)
    }
    if order == 1:
        entity = read_volume_entity(gmsh, box, points)
        assert (entity.tag, entity.element_count > 0) == (box, True)
        assert math.isclose(entity.volume_m3, 6.0, rel_tol=1e-9)
    else:
        with pytest.raises(CadError, match="unexpected element type 11 in volume"):
            read_volume_entity(gmsh, box, points)


def test_personal_gmsh_configuration_does_not_change_the_mesh(
    tmp_path: Path, step: bytes
) -> None:
    """A configuration file that halves every element size has no effect."""
    (tmp_path / ".gmshrc").write_text("Mesh.MeshSizeFactor = 0.5;\n", encoding="utf-8")
    source = tmp_path / "assembly.step"
    source.write_bytes(step)
    request = (
        "import sys; from pathlib import Path; "
        "from scpn_reactor_kernels.cad import gmsh_volume_mesh; "
        "mesh = gmsh_volume_mesh(Path(sys.argv[1]).read_bytes(), float(sys.argv[2])); "
        "print(mesh.node_count, mesh.msh_sha256())"
    )
    done = subprocess.run(
        [sys.executable, "-c", request, str(source), str(LENGTH_M)],
        env={**os.environ, "HOME": str(tmp_path), "GMSH_HOME": str(tmp_path)},
        capture_output=True,
        text=True,
        check=True,
    )
    reference = gmsh_volume_mesh(step, LENGTH_M)
    assert done.stdout.split() == [str(reference.node_count), reference.msh_sha256()]


def test_worker_threads_own_serial_fresh_sessions(step: bytes) -> None:
    """No signal handler or caller session is needed by either worker."""
    reference = gmsh_volume_mesh(step, LENGTH_M).msh_sha256()
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(
            pool.map(lambda _: gmsh_volume_mesh(step, LENGTH_M).msh_sha256(), range(2))
        )
    assert results == [reference, reference]
    assert not gmsh.isInitialized()
