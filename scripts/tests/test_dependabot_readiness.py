"""Execute the workflow's readiness shell offline, with no GitHub mutations."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]


def readiness_script() -> str:
    workflow = yaml.safe_load(
        (ROOT / ".github/workflows/dependabot-auto-merge.yml").read_text()
    )
    return next(
        step["run"]
        for step in workflow["jobs"]["auto-merge"]["steps"]
        if step["name"].startswith("Wait for CI checks")
    )


@pytest.mark.parametrize(
    ("before", "after", "wait_exit", "head_exit", "success"),
    [
        ("a" * 40, "a" * 40, 0, 0, True),
        ("b" * 40, "a" * 40, 0, 0, False),
        ("a" * 40, "b" * 40, 0, 0, False),
        ("a" * 40, "a" * 40, 1, 0, False),
        ("a" * 40, "a" * 40, 0, 1, False),
        ("", "", 0, 0, False),
    ],
)
def test_readiness_is_bound_to_checked_head(
    tmp_path: Path,
    before: str,
    after: str,
    wait_exit: int,
    head_exit: int,
    success: bool,
) -> None:
    commands = {
        "gh": """#!/bin/sh
case "$*" in
  'pr view '* ) ;;
  * ) echo 'unexpected gh mutation or command' >&2; exit 99 ;;
esac
if [ -e "$COUNT_FILE" ]; then
  printf '%s\\n' "$HEAD_AFTER"
else
  touch "$COUNT_FILE"
  printf '%s\\n' "$HEAD_BEFORE"
fi
exit "$HEAD_EXIT"
""",
        "python3": '#!/bin/sh\nexit "$WAIT_EXIT"\n',
        "sleep": "#!/bin/sh\nexit 0\n",
    }
    for name, content in commands.items():
        command = tmp_path / name
        command.write_text(content)
        command.chmod(0o755)
    summary = tmp_path / "summary"
    env = os.environ | {
        "PATH": f"{tmp_path}:{os.defpath}",
        "HEAD_BEFORE": before,
        "HEAD_AFTER": after,
        "HEAD_EXIT": str(head_exit),
        "WAIT_EXIT": str(wait_exit),
        "EXPECTED_HEAD_SHA": "a" * 40,
        "PR_NUMBER": "868",
        "PR_URL": "https://github.com/example/repo/pull/868",
        "COUNT_FILE": str(tmp_path / "count"),
        "GITHUB_STEP_SUMMARY": str(summary),
    }
    result = subprocess.run(
        ["bash", "-c", readiness_script()], env=env, capture_output=True, text=True
    )
    assert (result.returncode == 0) is success
    if success:
        text = summary.read_text()
        assert "a" * 40 in text
        assert "Observed checks only" in text
        assert "not proof that all required CI is complete or merge-ready" in text
        assert "Awaiting explicit human merge approval" in text
        assert "CI checks passed" not in text
    else:
        assert not summary.exists()


def test_major_and_unknown_are_manual_only() -> None:
    workflow = yaml.safe_load(
        (ROOT / ".github/workflows/dependabot-auto-merge.yml").read_text()
    )
    step = workflow["jobs"]["auto-merge"]["steps"][-1]
    assert "manual review required" in step["run"]
    assert "semver-patch" in step["if"] and "semver-minor" in step["if"]
    assert "!=" in step["if"]
    assert "gh " not in step["run"]


def test_reporting_uses_only_read_permissions_and_no_git_credentials() -> None:
    workflow = yaml.safe_load(
        (ROOT / ".github/workflows/dependabot-auto-merge.yml").read_text()
    )
    assert workflow["permissions"] == {
        "contents": "read",
        "pull-requests": "read",
        "checks": "read",
        "statuses": "read",
    }
    checkout = workflow["jobs"]["auto-merge"]["steps"][0]
    assert checkout["with"]["persist-credentials"] is False
