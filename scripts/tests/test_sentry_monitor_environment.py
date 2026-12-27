"""Pin the sentry-monitor environment scoping of the dedicated Sentry token."""

from __future__ import annotations

import re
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
TOGGLE = (
    "format('{0}', github.event.inputs.run_sentry_checks)"
    " || format('{0}', github.event.client_payload.run_sentry_checks) || 'true'"
)
SENTRY_ENABLED = """contains(fromJSON('["1","true","yes","on"]'), """ + TOGGLE + ")"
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
    assert toggle == "${{ " + TOGGLE + " }}"


@pytest.mark.parametrize(
    ("manual", "payload", "enabled"),
    [
        (None, False, False),
        (None, 0, False),
        (None, "false", False),
        ("false", True, False),
        (None, True, True),
        (None, "yes", True),
        (None, None, True),
    ],
)
def test_sentry_toggle_fallback(manual, payload, enabled):
    # Model the exact Actions format calls in TOGGLE. Formatting before ||
    # preserves JSON false and zero as nonempty strings.
    toggle = jobs_of("ops-orchestrator.yml")["on_demand"]["env"]["RUN_SENTRY_CHECKS"]
    assert toggle == "${{ " + TOGGLE + " }}"
    values = [
        "" if value is None else str(value).lower() for value in (manual, payload)
    ]
    selected = values[0] or values[1] or "true"
    assert (selected in ("1", "true", "yes", "on")) is enabled


@pytest.mark.parametrize(("name", "job"), NO_SENTRY_JOBS)
def test_jobs_without_sentry_have_no_environment(name: str, job: str) -> None:
    assert "environment" not in jobs_of(name)[job]


ON_DEMAND_TOGGLES = (
    "run_lint_checks",
    "run_vercel_checks",
    "run_github_actions_checks",
    "run_sentry_checks",
    "auto_recover_gha",
)


@pytest.mark.parametrize("name", ON_DEMAND_TOGGLES)
def test_on_demand_toggles_keep_explicit_false(name: str) -> None:
    # Every on_demand toggle formats both sources before ||, like TOGGLE above,
    # so a repository_dispatch payload of false or 0 is not replaced by 'true'.
    env = jobs_of("ops-orchestrator.yml")["on_demand"]["env"]
    key = "AUTO_RECOVER_GHA" if name == "auto_recover_gha" else name.upper()
    assert env[key] == (
        f"${{{{ format('{{0}}', github.event.inputs.{name})"
        f" || format('{{0}}', github.event.client_payload.{name}) || 'true' }}}}"
    )


# Minimal evaluator for the toggle shape above, following the GitHub Actions
# rules: format('{0}', x) renders null as '', booleans as 'true'/'false' and
# numbers as digits; `a || b` returns the first truthy operand ('' / false / 0 /
# null are falsy). Any other operand shape raises, so a reworded workflow line
# fails here instead of being evaluated wrongly.
_OPERAND = re.compile(r"format\('\{0\}', github\.event\.(\w+)\.(\w+)\)|'([^']*)'")


def _format(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


def _evaluate(expression: str, event: dict) -> object:
    body = expression.removeprefix("${{").removesuffix("}}").strip()
    for operand in (part.strip() for part in body.split("||")):
        match = _OPERAND.fullmatch(operand)
        if match is None:
            raise ValueError(f"unsupported operand: {operand}")
        section, key, literal = match.groups()
        value = (
            literal if literal is not None else _format(event.get(section, {}).get(key))
        )
        if value:
            return value
    return value


@pytest.mark.parametrize("name", ON_DEMAND_TOGGLES)
@pytest.mark.parametrize(
    ("manual", "payload", "expected"),
    [
        (None, False, "false"),
        (None, 0, "0"),
        (None, "false", "false"),
        (None, None, "true"),
        (None, True, "true"),
        ("false", True, "false"),
        ("true", False, "true"),
    ],
)
def test_on_demand_toggle_behaviour(
    name: str, manual: object, payload: object, expected: str
) -> None:
    env = jobs_of("ops-orchestrator.yml")["on_demand"]["env"]
    key = "AUTO_RECOVER_GHA" if name == "auto_recover_gha" else name.upper()
    event = {"inputs": {name: manual}, "client_payload": {name: payload}}
    assert _evaluate(env[key], event) == expected


def test_evaluator_rejects_unformatted_operand() -> None:
    with pytest.raises(ValueError):
        _evaluate("${{ github.event.client_payload.run_lint_checks || 'true' }}", {})
