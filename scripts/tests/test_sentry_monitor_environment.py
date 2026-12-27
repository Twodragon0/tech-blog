"""Pin the sentry-monitor environment scoping of the dedicated Sentry token."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
import yaml

WORKFLOWS = Path(__file__).resolve().parents[2] / ".github" / "workflows"
OLD_SECRET = "secrets.SENTRY_MONITOR_AUTH_TOKEN"
NEW_SECRET = "SENTRY_MONITOR_ENV_TOKEN"
SHARED_EXPR = (
    "${{ (vars.SENTRY_MONITOR_MODE == '' || vars.SENTRY_MONITOR_MODE == 'shared')"
    " && secrets.SENTRY_AUTH_TOKEN || '' }}"
)
DEDICATED_EXPR = "${{ vars.SENTRY_MONITOR_MODE == 'dedicated' && secrets.SENTRY_MONITOR_ENV_TOKEN || '' }}"
ENVIRONMENT_EXPR = (
    "${{ vars.SENTRY_MONITOR_MODE == 'dedicated' && github.ref == 'refs/heads/main'"
    " && 'sentry-monitor' || '' }}"
)
# on_demand can switch Sentry off; then it must neither request the environment nor receive a token.
SENTRY_ENABLED = (
    'contains(fromJSON(\'["1","true","yes","on"]\'), format(\'{0}\','
    " github.event.inputs.run_sentry_checks || github.event.client_payload.run_sentry_checks || 'true'))"
)
GATED = {("ops-orchestrator.yml", "on_demand")}
GATED_ENVIRONMENT_EXPR = (
    "${{ vars.SENTRY_MONITOR_MODE == 'dedicated' && github.ref == 'refs/heads/main'"
    f" && {SENTRY_ENABLED} && 'sentry-monitor' || '' }}}}"
)
GATED_SHARED_EXPR = (
    f"${{{{ {SENTRY_ENABLED} && (vars.SENTRY_MONITOR_MODE == '' || vars.SENTRY_MONITOR_MODE == 'shared')"
    " && secrets.SENTRY_AUTH_TOKEN || '' }}"
)
GATED_DEDICATED_EXPR = (
    f"${{{{ {SENTRY_ENABLED} && vars.SENTRY_MONITOR_MODE == 'dedicated'"
    " && secrets.SENTRY_MONITOR_ENV_TOKEN || '' }}"
)

# workflow file -> jobs that read the dedicated token behind a conditional environment
CONDITIONAL_JOBS = {
    "sentry-healthcheck.yml": ["sentry-healthcheck"],
    "monitoring.yml": ["monitor"],
    "ops-orchestrator.yml": ["multi_agent", "on_demand"],
}
NO_SENTRY_JOBS = [
    ("monitoring.yml", "success-notification"),
    ("ops-orchestrator.yml", "priority"),
]


def jobs_of(name: str) -> dict[str, Any]:
    data = yaml.safe_load((WORKFLOWS / name).read_text(encoding="utf-8"))
    # YAML 1.1 parses the bare key `on` as True; jobs are unaffected.
    assert isinstance(data["jobs"], dict)
    return data["jobs"]


def dump(obj: Any) -> str:
    return yaml.safe_dump(obj, width=1_000_000)


def test_no_workflow_references_old_secret() -> None:
    offenders = [
        p.name
        for p in WORKFLOWS.glob("*.y*ml")
        if OLD_SECRET in p.read_text(encoding="utf-8")
    ]
    assert offenders == []


@pytest.mark.parametrize("name", [*CONDITIONAL_JOBS, "sentry-dedicated-check.yml"])
def test_jobs_using_env_token_declare_environment(name: str) -> None:
    using = [j for j, body in jobs_of(name).items() if NEW_SECRET in dump(body)]
    assert using
    for job in using:
        assert "environment" in jobs_of(name)[job], f"{name}:{job}"


def test_dedicated_check_environment_is_unconditional() -> None:
    check = jobs_of("sentry-dedicated-check.yml")["check"]
    assert check["environment"] == "sentry-monitor"
    assert "secrets.SENTRY_MONITOR_ENV_TOKEN" in dump(check)


@pytest.mark.parametrize(
    ("name", "job"), [(n, j) for n, js in CONDITIONAL_JOBS.items() for j in js]
)
def test_conditional_environment_expression(name: str, job: str) -> None:
    expected = GATED_ENVIRONMENT_EXPR if (name, job) in GATED else ENVIRONMENT_EXPR
    assert jobs_of(name)[job]["environment"] == expected


@pytest.mark.parametrize(
    ("name", "job"), [(n, j) for n, js in CONDITIONAL_JOBS.items() for j in js]
)
def test_every_sentry_step_maps_both_tokens(name: str, job: str) -> None:
    steps = [
        s.get("env", {})
        for s in jobs_of(name)[job]["steps"]
        if "SENTRY_MONITOR_MODE" in s.get("env", {})
    ]
    assert steps, f"{name}:{job} has no Sentry step"
    gated = (name, job) in GATED
    for env in steps:
        assert env["SENTRY_AUTH_TOKEN"] == (GATED_SHARED_EXPR if gated else SHARED_EXPR)
        assert env["SENTRY_MONITOR_AUTH_TOKEN"] == (
            GATED_DEDICATED_EXPR if gated else DEDICATED_EXPR
        )


def test_on_demand_sentry_gate_matches_its_toggle() -> None:
    job = jobs_of("ops-orchestrator.yml")["on_demand"]
    toggle = job["env"]["RUN_SENTRY_CHECKS"]
    assert toggle == (
        "${{ github.event.inputs.run_sentry_checks"
        " || github.event.client_payload.run_sentry_checks || 'true' }}"
    )
    # The gate reads the same inputs as RUN_SENTRY_CHECKS and the truthy set of env_enabled.
    assert (
        "run_sentry_checks || github.event.client_payload.run_sentry_checks || 'true'"
        in SENTRY_ENABLED
    )


@pytest.mark.parametrize(("name", "job"), NO_SENTRY_JOBS)
def test_jobs_without_sentry_have_no_environment(name: str, job: str) -> None:
    assert "environment" not in jobs_of(name)[job]
