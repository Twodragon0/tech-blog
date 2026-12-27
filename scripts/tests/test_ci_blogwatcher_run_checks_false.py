"""Guard: an explicit false for blogwatcher run_checks must not fall back to 'true'.

In a GitHub Actions expression, ``a || b`` returns the first truthy operand. A
repository_dispatch payload of ``{"run_checks": false}`` (or ``0``) is falsy, so
``client_payload.run_checks || 'true'`` silently re-enabled the post checks.
Wrapping each source in ``format('{0}', ...)`` turns false into the truthy string
'false' while a missing value still becomes '' and falls through to the default.
"""

from __future__ import annotations

from pathlib import Path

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
