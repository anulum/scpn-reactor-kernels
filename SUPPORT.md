<!--
SPDX-License-Identifier: AGPL-3.0-or-later
Commercial license available
© Concepts 1996–2026 Miroslav Šotek. All rights reserved.
© Code 2020–2026 Miroslav Šotek. All rights reserved.
ORCID: 0009-0009-3560-0851
Contact: www.anulum.li | protoscience@anulum.li
SCPN Reactor Kernels — SUPPORT
-->

# Support

## Getting help

- **Documentation.** Start with [`README.md`](README.md),
  [`ARCHITECTURE.md`](ARCHITECTURE.md) for the boundary this repository owns,
  and [`VALIDATION.md`](VALIDATION.md) for what each capability's evidence
  actually is.
- **Bug reports.** [Open an issue](https://github.com/anulum/scpn-reactor-kernels/issues/new?template=bug_report.yml).
  Include what you expected, what happened, and the commit you were on.
- **Feature requests.** [Open an issue](https://github.com/anulum/scpn-reactor-kernels/issues/new?template=feature_request.yml).
- **Questions, and pointers to sources.**
  [Discussions](https://github.com/anulum/scpn-reactor-kernels/discussions). If you can point to a
  freely available version of a work this repository cites but cannot obtain,
  that is the most useful thing anyone outside can contribute.
- **Direct contact.** <protoscience@anulum.li>

## Supported Python versions

The package follows [SPEC 0](https://scientific-python.org/specs/spec-0000/): a
release supports every CPython version that came out in the three years before
it. These are now 3.13, 3.14 and 3.15, and the tests run on each of them.

On 3.15 the optional CAD part cannot be installed yet: `cadquery-ocp`, `nlopt`
and `vtk` offer no files for it. The tests there run without that part.

## Security

Do not report security issues in public. Use
[Security Advisories](https://github.com/anulum/scpn-reactor-kernels/security/advisories/new) or
<protoscience@anulum.li>, and see [`SECURITY.md`](SECURITY.md).

## Commercial licensing

SCPN Reactor Kernels is AGPL-3.0-or-later. If the AGPL's terms do not suit your use — for
example, embedding it in a closed product — a commercial licence is available.
Contact <protoscience@anulum.li>; see [`NOTICE.md`](NOTICE.md).

## Supporting the work

Sponsorship and support links are listed in
[`.github/FUNDING.yml`](.github/FUNDING.yml) and appear behind the repository's
Sponsor button.
