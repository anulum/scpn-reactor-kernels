<!--
SPDX-License-Identifier: AGPL-3.0-or-later
Commercial license available
© Concepts 1996–2026 Miroslav Šotek. All rights reserved.
© Code 2020–2026 Miroslav Šotek. All rights reserved.
ORCID: 0009-0009-3560-0851
Contact: www.anulum.li | protoscience@anulum.li
SCPN Reactor Kernels — documentation overview
-->

# SCPN Reactor Kernels

Shared physics and geometry kernel library of the SCPN Reactor Systems
Research Group: published closed forms, deterministic numerics and the
tessellation and export substrate used by the reactor device-family
repositories, plus optional CAD adapters. The geometry and numerics
kernels are pure Python with no runtime dependency, and all of them
except the file exports have a native counterpart proven bit-exact by
parity tests; the CAD adapters build B-rep solids on a pinned
third-party kernel and are checked against analytic forms. Every kernel
carries tests and a benchmark. Computational prototypes only; no value
describes any real machine.

## Documents

- [Architecture](ARCHITECTURE.md)
- [Threat model](THREAT_MODEL.md)
- [Benchmarks](benchmarks.md)
- [ADR 0001 — Repository boundary and ownership](adr/0001-repository-boundary.md)
- [ADR 0002 — Geometry kernels: deterministic tessellation, mesh contract, open exports](adr/0002-geometry-kernels.md)
- [ADR 0003 — Numerics kernels: deterministic logarithm, exponential and power](adr/0003-numerics-transcendental-kernels.md)
- [ADR 0004 — First consumer pin and what a pinned digest names](adr/0004-first-consumer-pin.md)
- [ADR 0005 — Bessel kernels: `J0`, `J1` and their first zeros](adr/0005-numerics-bessel-kernels.md)
- [ADR 0006 — CAD kernels: B-rep solids, STEP, faceting and volume mesh on a pinned third-party kernel](adr/0006-cad-kernels.md)
- [ADR 0007 — Placement kernel: bodies off the device axis](adr/0007-geometry-placement-kernel.md)
- [ADR 0008 — CAD placement: B-rep bodies off the device axis](adr/0008-cad-placement-kernel.md)
- [ADR 0009 — The fail-closed body evidence belongs to the library](adr/0009-cad-body-evidence-in-the-library.md)
- [ADR 0010 — Bodies whose radius varies along the axis](adr/0010-axial-profile-primitive.md)
- [ADR 0011 — B-rep bodies whose radius varies along the axis](adr/0011-cad-axial-profile-primitive.md)
- [ADR 0012 — Bodies that close on the axis in both representations](adr/0012-bodies-that-close-on-the-axis.md)
- [ADR 0013 — Spherical bodies](adr/0013-spherical-bodies.md)
- [ADR 0014 — B-rep spherical bodies](adr/0014-cad-spherical-bodies.md)
- [ADR 0015 — Bodies without curvature, and the bounds they actually need](adr/0015-bodies-without-curvature.md)
- [ADR 0016 — Sine and cosine of an angle a source prints](adr/0016-arbitrary-angle-trigonometry.md)
- [ADR 0017 — Aiming a body, and placing it on a sphere](adr/0017-aimed-and-spherical-placement.md)
- [ADR 0018 — Aimed B-rep placement](adr/0018-cad-aimed-placement.md)
- [ADR 0019 — Own a fresh Gmsh session or refuse](adr/0019-gmsh-session-ownership.md)

## Status

| Field | State |
| --- | --- |
| Evidence maturity | computational prototype |
| Kernels | geometry unit circle, geometry mesh contract, geometry primitives, geometry exports, geometry profiles, geometry spheres, geometry placement, numerics transcendental, numerics bessel, cad brep solids, cad step export, cad faceting, cad volume mesh, cad profiles, cad spheres, cad evidence, cad placement |
| Claims | none |
| Latest release | 3.0.0 |
| Archive of all releases | [10.5281/zenodo.24963910](https://doi.org/10.5281/zenodo.24963910) |

The source is at <https://github.com/anulum/scpn-reactor-kernels>.
Questions and private security reports go to <protoscience@anulum.li>.
