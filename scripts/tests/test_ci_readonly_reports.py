"""Exercise CI reporting shells offline without any GitHub write capability."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = ROOT / ".github/workflows"


def workflow(name: str) -> dict:
    return yaml.safe_load((WORKFLOWS / name).read_text())


def test_reports_use_only_needed_read_permissions() -> None:
    jekyll = workflow("jekyll.yml")
    assert jekyll["permissions"] == {}
    assert jekyll["jobs"]["build"]["permissions"] == {"contents": "read"}
    assert jekyll["jobs"]["check-changes"]["permissions"] == {"contents": "read"}
    assert workflow("lighthouse-ci.yml")["permissions"] == {
        "contents": "read",
        "pull-requests": "read",
    }


@pytest.mark.parametrize("name", ["jekyll.yml", "lighthouse-ci.yml"])
def test_no_comment_writes_or_reporting_tokens(name: str) -> None:
    text = (WORKFLOWS / name).read_text()
    assert "gh pr comment" not in text
    assert "create-or-update-comment@" not in text
    assert "/comments" not in text
    if name == "jekyll.yml":
        assert "GH_TOKEN" not in text


def run_report(tmp_path: Path, selector: str) -> str:
    steps = workflow("jekyll.yml")["jobs"]["build"]["steps"]
    step = next(
        s
        for s in steps
        if selector in s.get("name", "").lower()
        and s.get("name", "").startswith("Report")
    )
    assert step["if"] == "github.event_name == 'pull_request'"
    assert step["continue-on-error"] is True
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    python = bin_dir / "python3"
    python.write_text(
        "#!" + sys.executable + "\n"
        "import os, sys\n"
        'if sys.argv[1:3] == ["-m", "coverage"]:\n'
        ' print("TOTAL 100 25 75%\\nignored trailing note")\n'
        'elif sys.argv[1].endswith("validate_post_quality.py"):\n'
        ' print("DASHBOARD 88" if "--summary" in sys.argv else "CHANGED SCORE 91")\n'
        "else:\n"
        " os.execv(sys.executable, [sys.executable] + sys.argv[1:])\n"
    )
    python.chmod(0o755)
    git = bin_dir / "git"
    git.write_text('#!/bin/sh\nprintf "%s\\n" "_posts/fixture.md"\n')
    git.chmod(0o755)
    gh = bin_dir / "gh"
    gh.write_text("#!/bin/sh\necho unexpected-gh-write >&2\nexit 99\n")
    gh.chmod(0o755)
    (tmp_path / "_posts").mkdir()
    (tmp_path / "_posts/fixture.md").write_text("fixture")
    (tmp_path / "coverage.json").write_text(
        json.dumps(
            {
                "files": {"one.py": {}},
                "totals": {
                    "num_statements": 20,
                    "missing_lines": 2,
                    "percent_covered_display": "90",
                },
            }
        )
    )
    summary = tmp_path / "summary"
    result = subprocess.run(
        ["bash", "-e", "-o", "pipefail", "-c", step["run"]],
        cwd=tmp_path,
        env=os.environ
        | {"PATH": f"{bin_dir}:{os.defpath}", "GITHUB_STEP_SUMMARY": str(summary)},
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    return summary.read_text()


def test_coverage_summary_preserves_both_scopes(tmp_path: Path) -> None:
    text = run_report(tmp_path, "coverage")
    assert "Curated slice" in text and "90%" in text
    assert "Whole of `scripts/`" in text and "100 | 25 | 75%" in text


def test_quality_summary_preserves_changed_and_overall_scores(tmp_path: Path) -> None:
    text = run_report(tmp_path, "quality dashboard")
    assert "CHANGED SCORE 91" in text and "DASHBOARD 88" in text
    assert "Post Quality Dashboard" in text


def test_lighthouse_keeps_compare_summary_and_artifacts() -> None:
    jobs = workflow("lighthouse-ci.yml")["jobs"]
    steps = next(iter(jobs.values()))["steps"]
    compare = next(s for s in steps if "compare_lighthouse_runs.py" in s.get("run", ""))
    assert not compare.get("continue-on-error", False)
    assert "--threshold-lcp-ms 200" in compare["run"]
    summary = next(s for s in steps if s.get("name") == "Report gate cost")
    assert summary["if"] == "always()"
    assert "GITHUB_STEP_SUMMARY" in summary["run"]
    assert "lighthouse-comparison.md" in summary["run"]
    artifact = next(s for s in steps if s.get("name") == "Upload Lighthouse artifacts")
    assert artifact["if"] == "always()"
    assert "lighthouse-comparison.md" in artifact["with"]["path"]


@pytest.mark.parametrize("has_report", [True, False])
def test_lighthouse_summary_runs_without_a_comment_token(
    tmp_path: Path, has_report: bool
) -> None:
    steps = next(iter(workflow("lighthouse-ci.yml")["jobs"].values()))["steps"]
    step = next(s for s in steps if s.get("name") == "Report gate cost")
    (tmp_path / "lh-urls.txt").write_text("/fixture/\n")
    if has_report:
        (tmp_path / "lighthouse-comparison.md").write_text(
            "## Comparison fixture\nLCP +100ms\n"
        )
    summary = tmp_path / "summary"
    result = subprocess.run(
        ["bash", "-e", "-o", "pipefail", "-c", step["run"]],
        cwd=tmp_path,
        env={
            "PATH": os.defpath,
            "GATE_STARTED_AT": "0",
            "GITHUB_STEP_SUMMARY": str(summary),
        },
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    text = summary.read_text()
    assert "Lighthouse perf gate cost" in text and "/fixture/" in text
    assert ("LCP +100ms" in text) is has_report
    if not has_report:
        assert "comparison report unavailable" in text
