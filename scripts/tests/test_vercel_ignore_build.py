"""The Vercel ignored-build step skips only docs-only preview deployments."""

import json
import os
import re
import subprocess
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "vercel-ignore-build.sh"


def _git(repo, *args):
    subprocess.run(
        ["git", *args],
        cwd=repo,
        check=True,
        capture_output=True,
        env={
            **os.environ,
            "GIT_AUTHOR_NAME": "t",
            "GIT_AUTHOR_EMAIL": "t@t",
            "GIT_COMMITTER_NAME": "t",
            "GIT_COMMITTER_EMAIL": "t@t",
        },
    )


def _run(tmp_path, changed_files, vercel_env="preview", previous_sha=None):
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    (repo / "seed.txt").write_text("seed")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "seed")
    base = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=repo,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    for name in changed_files:
        path = repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("change")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "change")
    env = {k: v for k, v in os.environ.items() if not k.startswith("VERCEL_")}
    env["VERCEL_ENV"] = vercel_env
    if previous_sha is None:
        env["VERCEL_GIT_PREVIOUS_SHA"] = base
    elif previous_sha:
        env["VERCEL_GIT_PREVIOUS_SHA"] = previous_sha
    return subprocess.run(["bash", str(SCRIPT)], cwd=repo, env=env).returncode


@pytest.mark.parametrize(
    "files",
    [
        ["README.md"],
        ["SECURITY.md", "docs/guide.md"],
        ["scripts/README.md", ".github/workflows/ci.yml"],
    ],
)
def test_docs_only_preview_is_skipped(tmp_path, files):
    assert _run(tmp_path, files) == 0


@pytest.mark.parametrize(
    "files",
    [
        ["_posts/2026-12-15-post.md"],
        ["_drafts/draft.md"],
        ["CONTRIBUTING.md"],
        ["README.md", "scripts/build/rasterize_svg_covers.py"],
        ["README.md", "_config.yml"],
    ],
)
def test_site_affecting_change_builds(tmp_path, files):
    assert _run(tmp_path, files) == 1


def test_production_always_builds(tmp_path):
    assert _run(tmp_path, ["README.md"], vercel_env="production") == 1


def test_first_branch_deployment_without_previous_sha_builds(tmp_path):
    # A code commit followed by a docs-only commit must not be skipped just
    # because Vercel has no previous deployment SHA for the branch.
    assert _run(tmp_path, ["README.md"], previous_sha="") == 1


def test_unreachable_base_builds(tmp_path):
    assert _run(tmp_path, ["README.md"], previous_sha="0" * 40) == 1


def test_skipped_root_docs_are_excluded_from_site():
    config = yaml.safe_load((ROOT / "_config.yml").read_text())
    excluded = set(config["exclude"])
    text = SCRIPT.read_text()
    names = re.search(r"\^\(\(([A-Z_|]+)\)\\\.md", text).group(1).split("|")
    assert names
    for name in names:
        assert f"{name}.md" in excluded, name
    assert "docs/" in excluded and "scripts/" in excluded


def test_vercel_json_uses_ignore_script():
    config = json.loads((ROOT / "vercel.json").read_text())
    assert config["ignoreCommand"] == "bash scripts/vercel-ignore-build.sh"


def test_moving_published_page_into_docs_builds(tmp_path):
    # Rename detection would report only docs/page.md; the published page's
    # removal must still trigger a build.
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    (repo / "page.md").write_text("published page\n" * 20)
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "seed")
    base = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=repo,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    (repo / "docs").mkdir()
    _git(repo, "mv", "page.md", "docs/page.md")
    _git(repo, "commit", "-qm", "move")
    env = {k: v for k, v in os.environ.items() if not k.startswith("VERCEL_")}
    env.update(VERCEL_ENV="preview", VERCEL_GIT_PREVIOUS_SHA=base)
    assert subprocess.run(["bash", str(SCRIPT)], cwd=repo, env=env).returncode == 1
