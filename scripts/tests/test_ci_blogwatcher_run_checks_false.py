"""Guard: an explicit false for blogwatcher run_checks must not fall back to 'true'.

In a GitHub Actions expression, ``a || b`` returns the first truthy operand. A
repository_dispatch payload of ``{"run_checks": false}`` (or ``0``) is falsy, so
``client_payload.run_checks || 'true'`` silently re-enabled the post checks.
Wrapping each source in ``format('{0}', ...)`` turns false into the truthy string
'false' while a missing value still becomes '' and falls through to the default.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml

WORKFLOW = (
    Path(__file__).resolve().parents[2] / ".github" / "workflows" / "ai-blogwatcher.yml"
)


def _job_envs() -> list[dict]:
    jobs = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))["jobs"]
    return [job["env"] for job in jobs.values() if "RUN_CHECKS" in job.get("env", {})]


def test_run_checks_keeps_explicit_false() -> None:
    envs = _job_envs()
    assert envs, "RUN_CHECKS env not found in ai-blogwatcher.yml"
    for env in envs:
        assert env["RUN_CHECKS"] == (
            "${{ format('{0}', github.event.inputs.run_checks)"
            " || format('{0}', github.event.client_payload.run_checks) || 'true' }}"
        )


# Minimal evaluator for the one expression shape above, following the GitHub
# Actions rules: format('{0}', x) renders null as '', booleans as 'true'/'false'
# and numbers as digits; `a || b` returns the first truthy operand ('' / false /
# 0 / null are falsy). Any other operand shape raises, so a reworded workflow
# line fails here instead of being evaluated wrongly.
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


@pytest.mark.parametrize(
    "inputs,payload,expected",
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
def test_run_checks_behaviour(inputs: object, payload: object, expected: str) -> None:
    event = {
        "inputs": {"run_checks": inputs},
        "client_payload": {"run_checks": payload},
    }
    for env in _job_envs():
        assert _evaluate(env["RUN_CHECKS"], event) == expected


def test_evaluator_rejects_unformatted_operand() -> None:
    with pytest.raises(ValueError):
        _evaluate("${{ github.event.client_payload.run_checks || 'true' }}", {})
