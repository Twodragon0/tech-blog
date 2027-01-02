"""Run the actual workflow script against synthetic HTTP responses."""

import io
import json
import subprocess
import urllib.request
from pathlib import Path
from unittest.mock import Mock

import pytest
import yaml

WORKFLOW = (
    Path(__file__).resolve().parents[2] / ".github/workflows/sentry-dedicated-check.yml"
)


def run_check(monkeypatch: pytest.MonkeyPatch, org: str, organization: object) -> Mock:
    job = yaml.safe_load(WORKFLOW.read_text())["jobs"]["check"]
    step = next(
        s
        for s in job["steps"]
        if s["name"] == "Check dedicated project and issue access"
    )
    script = step["run"].split("\n", 1)[1].rsplit("\nPY", 1)[0]
    project = {"id": "7", "slug": "blog", "organization": organization}
    opener = Mock()
    responses = []
    payloads: tuple[object, ...] = (project, [])
    for payload in payloads:
        response = Mock(wraps=io.BytesIO(json.dumps(payload).encode()), status=200)
        response.__enter__ = Mock(return_value=response)
        response.__exit__ = Mock(return_value=False)
        responses.append(response)
    opener.open.side_effect = responses
    monkeypatch.setattr(urllib.request, "build_opener", lambda *_: opener)
    monkeypatch.setenv("TOKEN", "fixture")
    monkeypatch.setenv("ORG", org)
    monkeypatch.setenv("PROJECT", "blog")
    try:
        exec(compile(script, str(WORKFLOW), "exec"), {})
    except SystemExit:
        assert opener.open.call_count == 1
        raise
    return opener


@pytest.mark.parametrize("org", ["example", "42"])
def test_empty_issues_are_success(monkeypatch: pytest.MonkeyPatch, org: str) -> None:
    opener = run_check(monkeypatch, org, {"slug": "example", "id": "42"})
    assert opener.open.call_count == 2
    assert f"/organizations/{org}/issues/" in opener.open.call_args.args[0].full_url


@pytest.mark.parametrize(
    "organization",
    [None, {}, "example", {"slug": "other", "id": "43"}, {"id": "example"}],
)
def test_unverified_organization_fails(
    monkeypatch: pytest.MonkeyPatch, organization: object
) -> None:
    with pytest.raises(SystemExit, match="organization"):
        run_check(monkeypatch, "example", organization)


@pytest.mark.parametrize(
    ("repo", "ref", "code"),
    [
        ("Twodragon0/tech-blog", "refs/heads/main", 0),
        ("Twodragon0/tech-blog", "refs/heads/feature", 1),
        ("someone/tech-blog", "refs/heads/main", 1),
    ],
)
def test_guard_fails_visibly_outside_main(repo: str, ref: str, code: int) -> None:
    workflow = yaml.safe_load(WORKFLOW.read_text())
    job = workflow["jobs"]["check"]
    assert "if" not in job
    assert workflow["permissions"] == {}
    guard, check = job["steps"]
    assert guard["name"] == "Require main in this repository"
    assert "secrets." not in json.dumps(guard)
    assert "SENTRY_MONITOR_AUTH_TOKEN" in check["env"]["TOKEN"]
    assert guard["env"] == {
        "REPO": "${{ github.repository }}",
        "REF": "${{ github.ref }}",
    }
    for step in (guard, check):
        assert "if" not in step
        assert "continue-on-error" not in step
    assert "continue-on-error" not in job
    result = subprocess.run(
        ["bash", "-c", guard["run"]],
        env={"REPO": repo, "REF": ref, "PATH": "/usr/bin:/bin"},
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == code
    assert ("::error::" in result.stdout) == bool(code)
