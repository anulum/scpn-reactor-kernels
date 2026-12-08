# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN Reactor Kernels — owner-supplied brand mark custody tests

"""Owner-supplied brand marks stay byte-identical to the owner's brand kit.

The marks and the README header image are fixed binaries supplied by the
owner. Three of them exceed the added-file size limit of the pre-commit
configuration, which exempts exactly those three paths; this module replaces
the size cap for every pinned file with an exact SHA-256 pin, so none can
grow or change silently.
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
BRAND = REPO / "docs" / "assets" / "brand"

MARKS: dict[str, str] = {
    "docs/assets/repo_header.png": (
        "310511fe9062b5e7d16347b1495a64ce27607d2484be0043279eaf050192fad0"
    ),
    "docs/assets/protoscience_logo.png": (
        "2d6a47a48250952212f9502d1f74801f3911547650b0091826b9ae24b97b5550"
    ),
    "docs/assets/anulum_logo.png": (
        "fe4b3b24226e87045d4aac09284f30ee8a83bd95f9af0509272a063e284067d3"
    ),
    "docs/assets/fortis_studio_logo.jpg": (
        "844c5d764c8ad0a030e8f7b83c7e878bb4ebec42ea6e40223f65f344769568c0"
    ),
    "docs/assets/brand/PROTOSCIENCE.svg": (
        "4e9ce3e8daad06abfd40adaacf6cc1eb0fb9d5de54ce870f6811716f6cba4763"
    ),
    "docs/assets/brand/PROTOSCIENCE_transparent.png": (
        "b92ca43e3d9efb4450404700bab83d98d32dcaf1bd29cafead7c609f9ef5df2f"
    ),
    "docs/assets/brand/anulum_aaa.svg": (
        "350b0de8ade43bc49fcc36a3970f9fc6bbcc0e4f263f379d660f88e31cb30115"
    ),
    "docs/assets/brand/anulum_aaa_transparent.png": (
        "ff8aed2b25fc66a5f8092df7d7580a9e298c82d0f65716b81c852a1eed3a4e5e"
    ),
    "docs/assets/brand/SCPN-RS_emblem_color.svg": (
        "32a720d690d983f2d62cb99d881201fed15fbfabbeba3b6f7062ca1089b09f0b"
    ),
    "docs/assets/brand/SCPN-RS_emblem_color_2048.png": (
        "3c0c4830645783355c9da10bc2bf874ce595df002a0f466f48c0559449c1a4f4"
    ),
    "docs/assets/brand/SCPN-RS_emblem_white.svg": (
        "a90502c2332fa5fa1e0e792195ed73c711b2f9c1177880ffdb89912dfa4a88aa"
    ),
    "docs/assets/brand/SCPN-RS_emblem_white_2048.png": (
        "eb41d4bdf105d2deca838c3acb482d6966015824fe8d448a7da0b5f27c5fa596"
    ),
    "docs/assets/brand/SCPN-RS_logo_color.svg": (
        "52852b37dc8269b6d987ed092b9af20cf8760da7a7d16c07d9172b7fed1bea10"
    ),
    "docs/assets/brand/SCPN-RS_logo_color_2048.png": (
        "44d2b7d66488b4230fe8603e0d63113902bcbb934f6804be127912464d3e15e9"
    ),
    "docs/assets/brand/SCPN-RS_logo_white.svg": (
        "12f42e23df1495e6f9cedd4d72ea38646609b57e105dd98c1699d39fbdba1118"
    ),
    "docs/assets/brand/SCPN-RS_logo_white_2048.png": (
        "45cd2e1e164e7d1f9caf0bdfbaa6fa8b2bedf384f58009adcee199460bf391e0"
    ),
}

SIZE_EXEMPT = frozenset(
    {
        "docs/assets/anulum_logo.png",
        "docs/assets/brand/anulum_aaa_transparent.png",
        "docs/assets/repo_header.png",
    }
)


def digest(path: Path) -> str:
    """Return the SHA-256 hex digest of one file.

    Parameters
    ----------
    path
        File to hash.

    Returns
    -------
    str
        Lower-case hexadecimal SHA-256 of the file bytes.
    """
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.mark.parametrize(("relative", "expected"), sorted(MARKS.items()))
def test_mark_is_byte_identical_to_the_owner_kit(relative: str, expected: str) -> None:
    """Every pinned mark exists and carries exactly the owner's bytes."""
    assert digest(REPO / relative) == expected


def test_brand_directory_holds_exactly_the_pinned_marks() -> None:
    """No unpinned file can enter the brand directory unnoticed."""
    present = {f"docs/assets/brand/{path.name}" for path in BRAND.iterdir()}
    pinned = {path for path in MARKS if path.startswith("docs/assets/brand/")}
    assert present == pinned


def test_size_exemption_names_exactly_the_oversized_pinned_marks() -> None:
    """The large-file hook exempts only pinned marks, and only those over its limit."""
    config = (REPO / ".pre-commit-config.yaml").read_text(encoding="utf-8")
    limit = re.search(r"--maxkb=(\d+)", config)
    assert limit is not None
    exclude = re.search(r"^\s*exclude: '(\^docs/assets/[^']+)'$", config, re.MULTILINE)
    assert exclude is not None
    pattern = re.compile(exclude.group(1))
    limit_bytes = int(limit.group(1)) * 1024
    oversized = {path for path in MARKS if (REPO / path).stat().st_size > limit_bytes}
    assert oversized == SIZE_EXEMPT
    assert {path for path in MARKS if pattern.search(path)} == SIZE_EXEMPT


def test_a_changed_mark_byte_is_detected(tmp_path: Path) -> None:
    """A single changed byte gives a different digest than the pinned one."""
    original = REPO / "docs/assets/brand/PROTOSCIENCE.svg"
    copy = tmp_path / "PROTOSCIENCE.svg"
    data = bytearray(original.read_bytes())
    data[-2] ^= 0x01
    copy.write_bytes(bytes(data))
    assert digest(copy) != MARKS["docs/assets/brand/PROTOSCIENCE.svg"]
