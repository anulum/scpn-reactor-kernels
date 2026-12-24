# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN Reactor Kernels — CI hardening contract tests

"""The hosted workflows keep their supply-chain hardening.

Every job that runs on a runner starts with the pinned egress-hardening
step; the security audit scans every dependency lock against the OSV
database and runs the repository's own Semgrep rules in a container that is
pinned by digest and has no network; pull requests get a dependency review.
A workflow that drops any of these fails here before it reaches CI.
"""

from __future__ import annotations

import datetime as dt
import re
import tomllib
from pathlib import Path
from typing import Any

import pytest
import yaml

REPO = Path(__file__).resolve().parents[1]
WORKFLOWS = REPO / ".github" / "workflows"
HARDEN = re.compile(r"^step-security/harden-runner@[0-9a-f]{40}$")
PIP_AUDIT = re.compile(r"(?:python -m pip_audit|pip-audit) -.+$", re.MULTILINE)
IGNORED_ADVISORY = re.compile(r"--ignore-vuln[ =](\S+)")
SEMGREP_IMAGE = re.compile(r"docker\.io/semgrep/semgrep:[0-9.]+@sha256:[0-9a-f]{64}")
PACKAGE_INSTALL = "python -m pip install --no-deps -e ."
DEPENDENCY_REVIEW = re.compile(r"^actions/dependency-review-action@[0-9a-f]{40}$")


def load(path: Path) -> dict[str, Any]:
    """Return one workflow as a mapping.

    Parameters
    ----------
    path
        Workflow file.

    Returns
    -------
    dict[str, Any]
        The parsed workflow.
    """
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert isinstance(data, dict), path.name
    return data


def runner_jobs() -> list[tuple[str, str, list[dict[str, Any]]]]:
    """Return every job that runs steps on a runner.

    Returns
    -------
    list[tuple[str, str, list[dict[str, Any]]]]
        Workflow file name, job id and the job's steps.
    """
    jobs = []
    for path in sorted(WORKFLOWS.glob("*.yml")):
        for job_id, job in load(path)["jobs"].items():
            if "steps" in job:
                jobs.append((path.name, job_id, job["steps"]))
    return jobs


def benchmarks_without_the_package(steps: list[dict[str, Any]]) -> list[str]:
    """Return the commands that run a benchmark before the package is installed.

    Parameters
    ----------
    steps
        Steps of one job in their order.

    Returns
    -------
    list[str]
        Benchmark commands that would not find the package.
    """
    found = []
    installed = False
    for line in "\n".join(step.get("run", "") for step in steps).splitlines():
        command = line.strip()
        installed = installed or command == PACKAGE_INSTALL
        if command.startswith("python benchmarks/") and not installed:
            found.append(command)
    return found


def audit_steps() -> list[dict[str, Any]]:
    """Return the steps of the one job that runs the secret scan.

    Returns
    -------
    list[dict[str, Any]]
        Steps of the security-audit job.
    """
    found = [
        steps for _, _, steps in runner_jobs() if "gitleaks" in yaml.safe_dump(steps)
    ]
    assert len(found) == 1
    return found[0]


@pytest.mark.parametrize(("workflow", "job", "steps"), runner_jobs())
def test_every_job_starts_with_pinned_egress_hardening(
    workflow: str, job: str, steps: list[dict[str, Any]]
) -> None:
    """The first step of every runner job is the SHA-pinned harden-runner."""
    first = steps[0]
    assert HARDEN.match(first.get("uses", "")), f"{workflow}:{job}"
    assert first["with"]["egress-policy"] in {"audit", "block"}


def test_osv_scan_covers_every_lock() -> None:
    """The OSV scan names every requirements lock of the repository."""
    runs = " ".join(step.get("run", "") for step in audit_steps())
    locks = sorted(path.name for path in REPO.glob("requirements-*.txt"))
    assert "osv-scanner" in runs
    for lock in locks:
        assert f"-L requirements.txt:{lock}" in runs, lock


def test_osv_exceptions_mirror_pip_audit_and_expire() -> None:
    """Every OSV ignore is a pip-audit option, with a reason and an expiry."""
    osv = tomllib.loads((REPO / "osv-scanner.toml").read_text(encoding="utf-8"))
    ignores = osv.get("IgnoredVulns", [])
    runs = "\n".join(
        str(step.get("run", "")) for _, _, steps in runner_jobs() for step in steps
    )
    audits = PIP_AUDIT.findall(runs)
    assert audits
    accepted = {name for audit in audits for name in IGNORED_ADVISORY.findall(audit)}
    assert {entry["id"] for entry in ignores} == accepted
    assert "--config osv-scanner.toml" in runs
    for entry in ignores:
        assert entry["reason"].strip(), entry["id"]
        assert isinstance(entry["ignoreUntil"], dt.datetime), entry["id"]


def test_semgrep_runs_local_rules_without_network() -> None:
    """Semgrep runs the local rules in a digest-pinned container with no network."""
    runs = " ".join(step.get("run", "") for step in audit_steps())
    assert SEMGREP_IMAGE.search(runs)
    assert "--network none" in runs
    assert "--config .semgrep.yml" in runs
    rules = yaml.safe_load((REPO / ".semgrep.yml").read_text(encoding="utf-8"))["rules"]
    assert rules
    assert all(rule["severity"] == "ERROR" for rule in rules)


def test_pull_requests_get_a_dependency_review() -> None:
    """A standalone workflow reviews the dependency changes of pull requests."""
    workflow = load(WORKFLOWS / "dependency-review.yml")
    # YAML 1.1 reads the bare key ``on`` as the boolean true.
    triggers = {str(key): value for key, value in workflow.items()}.get(
        "True", workflow.get("on")
    )
    assert triggers is not None
    assert "pull_request" in triggers
    steps = workflow["jobs"]["review"]["steps"]
    assert any(DEPENDENCY_REVIEW.match(str(step.get("uses", ""))) for step in steps)


def test_a_job_without_hardening_is_detected() -> None:
    """A job whose first step is not the hardening step fails the check."""
    steps = [{"uses": "actions/checkout@" + "0" * 40}]
    assert not HARDEN.match(steps[0].get("uses", ""))


def test_every_benchmark_finds_the_installed_package() -> None:
    """The benchmarks import the package, so their job installs it before."""
    jobs = [steps for _, _, steps in runner_jobs()]
    assert sum("python benchmarks/" in yaml.safe_dump(steps) for steps in jobs) == 2
    assert [benchmarks_without_the_package(steps) for steps in jobs] == [[]] * len(jobs)


@pytest.mark.parametrize("later", [[], [{"run": PACKAGE_INSTALL}]])
def test_a_benchmark_without_the_package_is_detected(
    later: list[dict[str, Any]],
) -> None:
    """A job that installs the package too late or never fails the check."""
    benchmark = "python benchmarks/bessel.py --points 1000"
    steps = [{"uses": "actions/checkout@" + "0" * 40}, {"run": benchmark}, *later]
    assert benchmarks_without_the_package(steps) == [benchmark]
