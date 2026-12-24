# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN Reactor Kernels — B-rep solids of the analytic primitives

"""B-rep solids (CadQuery/OCP) of the same primitives as the analytic meshes.

Every constructor takes the argument list of its tessellating twin in
:mod:`scpn_reactor_kernels.geometry.primitives` (radius or radii, or side
lengths, plus the axial extent) and the body identity (name, role,
material token), and returns a :class:`BrepBody` carrying the analytic
volume and surface area of the primitive, so the B-rep kernel's own
measures can be checked against them: ``pi r^2 h`` and
``2 pi r h + 2 pi r^2`` for the cylinder; ``pi (r_o^2 - r_i^2) h`` and
``2 pi (r_i + r_o) h + 2 pi (r_o^2 - r_i^2)`` for the tube; ``w d h`` and
``2 (w d + w h + d h)`` for the rectangular prism.

**Not every body here is a solid of revolution.** Until the rectangular
prism was added this module built only solids of revolution, and its own
description said so; that sentence was load-bearing, because a consuming
family words its non-claims around it and the evidence kernel bounds a
body's faceting at a circular radius. The prism has no such radius and no
curved surface at all, so it is faceted exactly and its evidence is
bounded by round-off rather than by a chord deficit. A consumer must not
carry that difference implicitly: see ADR 0015 and
:func:`~scpn_reactor_kernels.cad.evidence.body_evidence`, which takes
``None`` for a body with no circular radius rather than letting one be
invented.

OpenCASCADE is a pinned third-party kernel: its measures are checked
against the analytic forms within a declared relative tolerance, never
claimed bit-exact. Nothing here describes a device.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Final

from scpn_reactor_kernels.cad._backend import load_backend
from scpn_reactor_kernels.errors import CadError
from scpn_reactor_kernels.validation import require_finite, require_positive

#: Declared relative tolerance between the B-rep measures and the analytic forms.
MEASURE_TOLERANCE: Final = 1.0e-9

Bounds = tuple[tuple[float, float, float], tuple[float, float, float]]


def require_extent(z_low_m: float, z_high_m: float) -> tuple[float, float]:
    """Return the axial extent when finite and increasing.

    Parameters
    ----------
    z_low_m
        Lower end of the axial extent.
    z_high_m
        Upper end of the axial extent.

    Returns
    -------
    (float, float)
        The validated extent.

    Raises
    ------
    CadError
        If either bound is non-finite or ``z_high_m <= z_low_m``.
    """
    try:
        require_finite("z_low_m", z_low_m)
        require_finite("z_high_m", z_high_m)
    except ValueError as exc:
        raise CadError(str(exc)) from exc
    if z_high_m <= z_low_m:
        raise CadError(
            f"z_high_m: must exceed z_low_m, got {z_high_m!r} <= {z_low_m!r}"
        )
    return z_low_m, z_high_m


def require_side_length(name: str, value: float) -> float:
    """Return a side length when finite and strictly positive.

    Parameters
    ----------
    name
        Field name reported in the rejection message.
    value
        Side length under validation.

    Returns
    -------
    float
        The validated length.

    Raises
    ------
    CadError
        If the length is non-finite or not strictly positive.
    """
    try:
        return require_positive(name, value)
    except ValueError as exc:
        raise CadError(str(exc)) from exc


def require_radius(name: str, value: float) -> float:
    """Return a radius when finite and strictly positive.

    Parameters
    ----------
    name
        Field name reported in the rejection message.
    value
        Radius under validation.

    Returns
    -------
    float
        The validated radius.

    Raises
    ------
    CadError
        If the radius is non-finite or not strictly positive.
    """
    try:
        return require_positive(name, value)
    except ValueError as exc:
        raise CadError(str(exc)) from exc


@dataclass(frozen=True)
class BrepBody:
    """One named B-rep solid with its analytic reference measures.

    Parameters
    ----------
    name
        Node name of the body; non-empty.
    role
        Declared role token of the body.
    material_identifier
        Declared material token; no material property is carried.
    shape
        The CadQuery ``Shape`` (an OpenCASCADE solid).
    analytic_volume_m3
        Volume of the primitive in closed form.
    analytic_surface_area_m2
        Surface area of the primitive in closed form.

    Raises
    ------
    CadError
        If a name is empty.
    """

    name: str
    role: str
    material_identifier: str
    shape: Any
    analytic_volume_m3: float
    analytic_surface_area_m2: float

    def __post_init__(self) -> None:
        """Validate the body identity.

        Raises
        ------
        CadError
            If a name is empty.
        """
        for field_name, value in (
            ("name", self.name),
            ("role", self.role),
            ("material_identifier", self.material_identifier),
        ):
            if not value:
                raise CadError(f"{field_name}: must be non-empty")

    @property
    def volume_m3(self) -> float:
        """Volume measured by the B-rep kernel."""
        return float(self.shape.Volume())

    @property
    def surface_area_m2(self) -> float:
        """Surface area measured by the B-rep kernel."""
        return float(self.shape.Area())

    def bounding_box_m(self) -> Bounds:
        """Axis-aligned bounding box of the exact geometry.

        The box is the kernel's optimal box of the geometry itself: the
        triangulation is not consulted and the shape tolerance is not
        added. Both matter. A body that has been faceted carries a
        triangulation, and a box taken from it is the box of the faceted
        approximation, looser by the mesher's deflection — so the same
        body would report a different box depending on whether an
        unrelated kernel had run over it. The record must not depend on
        that, so it does not.

        Returns
        -------
        Bounds
            Component-wise minimum and maximum of the exact geometry.
        """
        box = _optimal_box(self.shape)
        return (
            (float(box[0]), float(box[1]), float(box[2])),
            (float(box[3]), float(box[4]), float(box[5])),
        )

    def volume_relative_error(self) -> float:
        """Relative difference between the measured and the analytic volume.

        Returns
        -------
        float
            ``|V_brep - V_analytic| / V_analytic``.
        """
        return abs(self.volume_m3 - self.analytic_volume_m3) / self.analytic_volume_m3

    def surface_area_relative_error(self) -> float:
        """Relative difference between the measured and the analytic area.

        Returns
        -------
        float
            ``|A_brep - A_analytic| / A_analytic``.
        """
        return (
            abs(self.surface_area_m2 - self.analytic_surface_area_m2)
            / self.analytic_surface_area_m2
        )

    def summary_record(self) -> dict[str, Any]:
        """Project the body summary to a JSON-serialisable record.

        Returns
        -------
        dict[str, Any]
            Identity, measures, analytic references, relative errors and
            the bounding box.
        """
        low, high = self.bounding_box_m()
        return {
            "name": self.name,
            "role": self.role,
            "material_identifier": self.material_identifier,
            "volume_m3": self.volume_m3,
            "surface_area_m2": self.surface_area_m2,
            "analytic_volume_m3": self.analytic_volume_m3,
            "analytic_surface_area_m2": self.analytic_surface_area_m2,
            "volume_relative_error": self.volume_relative_error(),
            "surface_area_relative_error": self.surface_area_relative_error(),
            "bounding_box_min_m": list(low),
            "bounding_box_max_m": list(high),
        }


def _optimal_box(shape: Any) -> tuple[float, float, float, float, float, float]:
    """Return the exact optimal bounding box of a shape.

    Parameters
    ----------
    shape
        The CadQuery ``Shape``.

    Returns
    -------
    tuple of float
        ``(xmin, ymin, zmin, xmax, ymax, zmax)`` of the geometry, taken
        without the triangulation and without the shape tolerance.
    """
    bnd = load_backend("OCP.Bnd")
    brep_bnd_lib = load_backend("OCP.BRepBndLib")
    box = bnd.Bnd_Box()
    # The back-end takes both flags positionally. Naming them here is the
    # only place a reader can learn what they mean: the triangulation is not
    # consulted (so a faceted body reports the same box as an unfaceted one)
    # and the shape tolerance is not added (so the box is the geometry's).
    use_triangulation = False
    add_shape_tolerance = False
    brep_bnd_lib.BRepBndLib.AddOptimal_s(
        shape.wrapped, box, use_triangulation, add_shape_tolerance
    )
    x_low, y_low, z_low, x_high, y_high, z_high = box.Get()
    return (
        float(x_low),
        float(y_low),
        float(z_low),
        float(x_high),
        float(y_high),
        float(z_high),
    )


def _workplane(z_low_m: float) -> Any:
    cadquery = load_backend("cadquery")
    return cadquery.Workplane("XY").workplane(offset=z_low_m)


def cylinder_solid_brep(
    radius_m: float,
    z_low_m: float,
    z_high_m: float,
    name: str,
    role: str,
    material_identifier: str,
) -> BrepBody:
    """Build a closed solid cylinder on the ``z`` axis.

    Parameters
    ----------
    radius_m
        Cylinder radius; strictly positive.
    z_low_m
        Lower end of the axial extent.
    z_high_m
        Upper end of the axial extent; ``z_high_m > z_low_m``.
    name
        Node name of the body; non-empty.
    role
        Declared role token of the body.
    material_identifier
        Declared material token; no material property is carried.

    Returns
    -------
    BrepBody
        The solid with its analytic volume ``pi r^2 h`` and area
        ``2 pi r h + 2 pi r^2``.

    Raises
    ------
    CadError
        If an argument is invalid; :class:`CadUnavailableError` if the
        back-end is absent.
    """
    radius = require_radius("radius_m", radius_m)
    low, high = require_extent(z_low_m, z_high_m)
    height = high - low
    shape = _workplane(low).circle(radius).extrude(height).val()
    return BrepBody(
        name=name,
        role=role,
        material_identifier=material_identifier,
        shape=shape,
        analytic_volume_m3=math.pi * radius * radius * height,
        analytic_surface_area_m2=2.0 * math.pi * radius * height
        + 2.0 * math.pi * radius * radius,
    )


def annular_tube_brep(
    inner_radius_m: float,
    outer_radius_m: float,
    z_low_m: float,
    z_high_m: float,
    name: str,
    role: str,
    material_identifier: str,
) -> BrepBody:
    """Build a closed annular tube (hollow cylinder) on the ``z`` axis.

    Parameters
    ----------
    inner_radius_m
        Bore radius; strictly positive.
    outer_radius_m
        Outer radius; ``outer_radius_m > inner_radius_m``.
    z_low_m
        Lower end of the axial extent.
    z_high_m
        Upper end of the axial extent; ``z_high_m > z_low_m``.
    name
        Node name of the body; non-empty.
    role
        Declared role token of the body.
    material_identifier
        Declared material token; no material property is carried.

    Returns
    -------
    BrepBody
        The solid with its analytic volume ``pi (r_o^2 - r_i^2) h`` and
        area ``2 pi (r_i + r_o) h + 2 pi (r_o^2 - r_i^2)``.

    Raises
    ------
    CadError
        If an argument is invalid; :class:`CadUnavailableError` if the
        back-end is absent.
    """
    inner = require_radius("inner_radius_m", inner_radius_m)
    outer = require_radius("outer_radius_m", outer_radius_m)
    if outer <= inner:
        raise CadError(
            f"outer_radius_m: must exceed inner_radius_m, got {outer!r} <= {inner!r}"
        )
    low, high = require_extent(z_low_m, z_high_m)
    height = high - low
    shape = _workplane(low).circle(outer).circle(inner).extrude(height).val()
    ring = outer * outer - inner * inner
    return BrepBody(
        name=name,
        role=role,
        material_identifier=material_identifier,
        shape=shape,
        analytic_volume_m3=math.pi * ring * height,
        analytic_surface_area_m2=2.0 * math.pi * (inner + outer) * height
        + 2.0 * math.pi * ring,
    )


def rectangular_prism_brep(
    width_x_m: float,
    depth_y_m: float,
    z_low_m: float,
    z_high_m: float,
    name: str,
    role: str,
    material_identifier: str,
) -> BrepBody:
    """Build a closed rectangular prism centred on the ``z`` axis.

    Parameters
    ----------
    width_x_m
        Full extent along ``x``; strictly positive. The body is centred on
        the axis in both directions, as its analytic mesh twin is.
    depth_y_m
        Full extent along ``y``; strictly positive.
    z_low_m
        Lower end of the axial extent.
    z_high_m
        Upper end of the axial extent; ``z_high_m > z_low_m``.
    name
        Node name of the body; non-empty.
    role
        Declared role token of the body.
    material_identifier
        Declared material token; no material property is carried.

    Returns
    -------
    BrepBody
        The solid with its analytic volume ``w d h`` and area
        ``2 (w d + w h + d h)``.

    Raises
    ------
    CadError
        If an argument is invalid; :class:`CadUnavailableError` if the
        back-end is absent.

    Notes
    -----
    **This body is not a solid of revolution**, and it is the first in
    this module that is not. Its faceting is exact at every deflection
    the mesher accepts, so a caller must pass ``None`` as its smallest
    circular radius to
    :func:`~scpn_reactor_kernels.cad.evidence.body_evidence`; passing a
    number would bound an exact body by a chord deficit it does not have
    and the evidence would be decorative.
    """
    width = require_side_length("width_x_m", width_x_m)
    depth = require_side_length("depth_y_m", depth_y_m)
    low, high = require_extent(z_low_m, z_high_m)
    height = high - low
    shape = (
        _workplane(low).box(width, depth, height, centered=(True, True, False)).val()
    )
    return BrepBody(
        name=name,
        role=role,
        material_identifier=material_identifier,
        shape=shape,
        analytic_volume_m3=width * depth * height,
        analytic_surface_area_m2=2.0
        * (width * depth + width * height + depth * height),
    )
