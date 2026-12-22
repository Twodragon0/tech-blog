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
    expr = jobs_of(name)[job]["environment"]
    assert isinstance(expr, str)
    assert "vars.SENTRY_MONITOR_MODE == 'dedicated'" in expr
    assert "github.ref == 'refs/heads/main'" in expr
    assert "'sentry-monitor'" in expr
    assert expr.rstrip(" }").endswith("|| ''")


@pytest.mark.parametrize(
    ("name", "job"), [(n, j) for n, js in CONDITIONAL_JOBS.items() for j in js]
)
def test_shared_mode_expression_unchanged(name: str, job: str) -> None:
    text = dump(jobs_of(name)[job])
    assert SHARED_EXPR in text
    assert (
        "${{ vars.SENTRY_MONITOR_MODE == 'dedicated' && secrets.SENTRY_MONITOR_ENV_TOKEN || '' }}"
        in text
    )


@pytest.mark.parametrize(("name", "job"), NO_SENTRY_JOBS)
def test_jobs_without_sentry_have_no_environment(name: str, job: str) -> None:
    assert "environment" not in jobs_of(name)[job]
