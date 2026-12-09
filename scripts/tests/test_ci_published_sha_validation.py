"""Pin post-publication checks to the produced commit without changing PR refs."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = ROOT / ".github/workflows"
SHA_INPUT = "contains(toJSON(inputs), '\"source_sha\":')"


def workflow(name: str) -> dict:
    return yaml.safe_load((WORKFLOWS / name).read_text(encoding="utf-8"))


def events(doc: dict) -> dict:
    return doc.get("on", doc.get(True))


@pytest.mark.parametrize(
    ("job_name", "target"),
    [
        ("verify-published-jekyll", "jekyll.yml"),
        ("verify-published-python", "python-lint.yml"),
    ],
)
def test_only_successful_main_publication_calls_read_only_validation(
    job_name: str, target: str
) -> None:
    job = workflow("ai-blogwatcher.yml")["jobs"][job_name]
    assert job["needs"] == "auto-publish"
    assert job["if"] == "needs.auto-publish.outputs.published_to_main == 'true'"
    assert job["uses"] == f"./.github/workflows/{target}"
    assert job["with"] == {
        "source_sha": "${{ needs.auto-publish.outputs.published_sha }}"
    }
    assert job["permissions"] == {"contents": "read"}
    assert "secrets" not in job
    assert "continue-on-error" not in job


@pytest.mark.parametrize("name", ["jekyll.yml", "python-lint.yml"])
def test_required_sha_contract_retains_existing_entry_points(name: str) -> None:
    on = events(workflow(name))
    assert on["workflow_call"]["inputs"] == {
        "source_sha": {"required": True, "type": "string"}
    }
    assert {"pull_request", "push", "workflow_dispatch"} <= on.keys()
    for event in ["pull_request", "push"]:
        assert on[event]["branches"] == ["main"]


@pytest.mark.parametrize(
    ("name", "job_name"),
    [("jekyll.yml", "check-changes"), ("python-lint.yml", "ruff")],
)
def test_sha_guard_precedes_checkout_even_for_empty_reusable_input(
    name: str, job_name: str
) -> None:
    steps = workflow(name)["jobs"][job_name]["steps"]
    guard = next(s for s in steps if s.get("name") == "Validate source SHA")
    checkout = next(
        s for s in steps if s.get("uses", "").startswith("actions/checkout@")
    )
    assert steps.index(guard) < steps.index(checkout)
    # Presence, not truthiness: a reusable caller passing '' must fail closed.
    assert guard["if"] == SHA_INPUT
    assert guard["env"] == {"SOURCE_SHA": "${{ inputs.source_sha }}"}
    assert "${{" not in guard["run"]
    assert guard.get("shell") == "bash"


@pytest.mark.parametrize("name", ["jekyll.yml", "python-lint.yml"])
@pytest.mark.parametrize(
    "sha", ["", "a" * 39, "A" * 40, "main", "a" * 40 + "\n", "$(exit 0)"]
)
def test_actual_guard_rejects_invalid_sha(name: str, sha: str) -> None:
    doc = workflow(name)
    job = "check-changes" if name == "jekyll.yml" else "ruff"
    guard = next(
        s for s in doc["jobs"][job]["steps"] if s.get("name") == "Validate source SHA"
    )
    result = subprocess.run(
        ["bash", "-e", "-c", guard["run"]],
        env={**os.environ, "SOURCE_SHA": sha},
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode != 0


@pytest.mark.parametrize("name", ["jekyll.yml", "python-lint.yml"])
def test_actual_guard_accepts_full_object_id(name: str) -> None:
    doc = workflow(name)
    job = "check-changes" if name == "jekyll.yml" else "ruff"
    guard = next(
        s for s in doc["jobs"][job]["steps"] if s.get("name") == "Validate source SHA"
    )
    result = subprocess.run(
        ["bash", "-e", "-c", guard["run"]],
        env={**os.environ, "SOURCE_SHA": "0123456789abcdef0123456789abcdef01234567"},
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr


CHECKOUT_JOBS = [
    ("jekyll.yml", "check-changes"),
    ("jekyll.yml", "build"),
    ("python-lint.yml", "ruff"),
]


@pytest.mark.parametrize(("name", "job_name"), CHECKOUT_JOBS)
def test_reusable_checkout_uses_literal_main_and_regular_checkout_keeps_defaults(
    name: str, job_name: str
) -> None:
    steps = workflow(name)["jobs"][job_name]["steps"]
    checkouts = [
        step for step in steps if step.get("uses", "").startswith("actions/checkout@")
    ]
    assert len(checkouts) == 2
    ordinary, reusable = checkouts
    assert ordinary["if"] == "${{ !" + SHA_INPUT + " }}"
    assert "ref" not in ordinary.get("with", {})
    assert reusable["if"] == SHA_INPUT
    assert reusable["with"]["ref"] == "refs/heads/main"
    # Input is a veto after a trusted checkout, never the code source.
    assert "inputs.source_sha" not in str([step.get("with", {}) for step in checkouts])
    verify = next(step for step in steps if step.get("name") == "Verify published SHA")
    assert steps.index(verify) == steps.index(reusable) + 1
    assert verify["if"] == SHA_INPUT
    assert "continue-on-error" not in verify
    assert verify["env"] == {"SOURCE_SHA": "${{ inputs.source_sha }}"}
    assert "${{" not in verify["run"]
    assert "git rev-parse HEAD" in verify["run"]
    assert "git checkout" not in verify["run"] and "git fetch" not in verify["run"]
    assert not any("cache-mode" in step.get("with", {}) for step in steps)


def fixture_git(repo: Path, *args: str) -> str:
    result = subprocess.run(
        [
            "git",
            "-c",
            "core.hooksPath=/dev/null",
            "-c",
            "commit.gpgsign=false",
            "-c",
            "user.name=Fixture",
            "-c",
            "user.email=fixture@example.invalid",
            "-C",
            str(repo),
            *args,
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


@pytest.mark.parametrize(("name", "job_name"), CHECKOUT_JOBS)
@pytest.mark.parametrize("requested", ["matching", "different", "", "malformed"])
def test_actual_published_sha_veto_prevents_code_execution_on_mismatch(
    name: str, job_name: str, requested: str, tmp_path: Path
) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    fixture_git(repo, "init", "-q", "-b", "main")
    fixture_git(repo, "commit", "-q", "--allow-empty", "-m", "trusted main")
    expected = fixture_git(repo, "rev-parse", "HEAD")
    if requested == "matching":
        source_sha = expected
    elif requested == "different":
        fixture_git(repo, "commit", "-q", "--allow-empty", "-m", "advanced main")
        source_sha = expected
    else:
        source_sha = requested
    verify = next(
        step
        for step in workflow(name)["jobs"][job_name]["steps"]
        if step.get("name") == "Verify published SHA"
    )
    marker = tmp_path / "executed"
    result = subprocess.run(
        ["bash", "-e", "-c", verify["run"] + '\nprintf ran > "$MARKER"'],
        cwd=repo,
        env={**os.environ, "SOURCE_SHA": source_sha, "MARKER": str(marker)},
        capture_output=True,
        text=True,
        check=False,
    )
    assert (result.returncode == 0) == (requested == "matching")
    assert marker.exists() == (requested == "matching")
    if requested != "matching":
        assert "superseded" in result.stdout


def test_reusable_schedule_reaches_jekyll_build_without_event_path_filter(
    tmp_path: Path,
) -> None:
    jobs = workflow("jekyll.yml")["jobs"]
    assert jobs["build"]["needs"] == ["check-changes"]
    condition = jobs["build"]["if"]
    assert SHA_INPUT in condition
    assert "github.event_name == 'pull_request'" in condition
    assert "github.event_name == 'workflow_dispatch'" in condition
    assert "github.event_name == 'push'" in condition
    steps = jobs["check-changes"]["steps"]
    filter_step = next(s for s in steps if s.get("id") == "filter")
    assert f"!{SHA_INPUT}" in filter_step["if"]
    decision = next(s for s in steps if s.get("id") == "set-output")
    assert decision["env"] == {"HAS_SOURCE_SHA": "${{ " + SHA_INPUT + " }}"}
    result = subprocess.run(
        [
            "bash",
            "-e",
            "-c",
            decision["run"]
            .replace("${{ github.event_name }}", "schedule")
            .replace("${{ steps.filter.outputs.should-build }}", "false"),
        ],
        env={
            **os.environ,
            "HAS_SOURCE_SHA": "true",
            "GITHUB_OUTPUT": str(tmp_path / "output"),
        },
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0
    assert "should-build=true" in (tmp_path / "output").read_text()


@pytest.mark.parametrize(
    ("event", "filtered", "expected"),
    [
        ("workflow_dispatch", "false", "true"),
        ("push", "true", "true"),
        ("push", "false", "false"),
        ("pull_request", "false", "false"),
    ],
)
def test_regular_jekyll_filter_decision_is_preserved(
    tmp_path: Path, event: str, filtered: str, expected: str
) -> None:
    steps = workflow("jekyll.yml")["jobs"]["check-changes"]["steps"]
    decision = next(s for s in steps if s.get("id") == "set-output")
    script = (
        decision["run"]
        .replace("${{ github.event_name }}", event)
        .replace("${{ steps.filter.outputs.should-build }}", filtered)
    )
    output = tmp_path / "output"
    result = subprocess.run(
        ["bash", "-e", "-c", script],
        env={**os.environ, "HAS_SOURCE_SHA": "false", "GITHUB_OUTPUT": str(output)},
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0
    assert output.read_text().strip() == f"should-build={expected}"


def test_reusable_python_concurrency_is_separate_from_regular_ref() -> None:
    doc = workflow("python-lint.yml")
    assert (
        doc["concurrency"]["group"]
        == "python-lint-${{ inputs.source_sha || github.ref }}"
    )
