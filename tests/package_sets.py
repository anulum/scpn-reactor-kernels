# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN Reactor Kernels — interpreter processes with a chosen set of packages
"""Start an interpreter that has only a chosen part of the installed packages."""

from __future__ import annotations

import os
import subprocess
import sys
import sysconfig
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def run_without(
    directory: Path, absent: tuple[str, ...], program: str
) -> subprocess.CompletedProcess[str]:
    """Run a program where the named top-level packages are not installed.

    Parameters
    ----------
    directory
        Empty directory that receives links to the remaining packages.
    absent
        Top-level module or package names to leave out.
    program
        Python source to run.

    Returns
    -------
    subprocess.CompletedProcess[str]
        Exit status and captured text output.
    """
    installed = Path(sysconfig.get_path("platlib"))
    for entry in installed.iterdir():
        if entry.name.split(".")[0] not in absent and entry.suffix != ".pth":
            (directory / entry.name).symlink_to(entry)
    environment = {
        name: os.environ[name]
        for name in ("PATH", "HOME", "COVERAGE_PROCESS_CONFIG")
        if name in os.environ
    }
    environment["PYTHONPATH"] = os.pathsep.join([str(REPO / "src"), str(directory)])
    start = "import coverage; coverage.process_startup()\n"
    return subprocess.run(
        [sys.executable, "-S", "-c", start + program],
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )
