#!/usr/bin/env python3
"""CI readiness must remain gated on green foreign checks and a stable head.

The historical workflow no longer merges PRs. A failing/pending/unreadable gate
must still prevent a successful readiness summary, and its own check must not
cause a deadlock. Runtime failure/head-change coverage is in
``test_dependabot_readiness.py``.
"""

from __future__ import annotations

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = REPO_ROOT / ".github" / "workflows" / "dependabot-auto-merge.yml"
WAITER_REL = "scripts/wait_for_pr_checks.py"
WAITER = REPO_ROOT / WAITER_REL

_WAIT_NAME_RE = re.compile(r"\s*-\s+name:\s*Wait for CI checks\b")


def _step_line_index(text: str, name_re: "re.Pattern[str]"):
    """Index of the line whose ``- name:`` matches ``name_re``, else ``None``."""
    for i, ln in enumerate(text.splitlines()):
        if name_re.match(ln):
            return i
    return None


def _step_block(text: str, name_re: "re.Pattern[str]") -> str:
    """Return the YAML lines of the step whose ``- name:`` matches ``name_re``.

    Spans from that ``- name:`` line to the next sibling ``- name:`` step at the
    same indent (or EOF). Returns ``""`` when the step is absent.
    """
    lines = text.splitlines()
    start = _step_line_index(text, name_re)
    if start is None:
        return ""
    indent = len(lines[start]) - len(lines[start].lstrip())
    end = start + 1
    while end < len(lines):
        ln = lines[end]
        if re.match(r"\s*-\s+name:", ln) and (len(ln) - len(ln.lstrip())) == indent:
            break
        end += 1
    return "\n".join(lines[start:end])


def _command_text(block: str) -> str:
    """The step block with comment-only lines removed.

    The wait step's surrounding comments legitimately mention ``gh pr checks
    --watch`` while explaining why it was removed; asserting on the executable
    command (not comments) keeps the guard honest in both directions -- a stale
    comment must neither keep it green after the real gate is deleted, nor trip
    the "old invocation is back" assertion below. (Skill rule: never match
    commentary.)
    """
    return "\n".join(ln for ln in block.splitlines() if not ln.lstrip().startswith("#"))


class TestDependabotGateGuard:
    @classmethod
    def setup_class(cls):
        cls.text = WORKFLOW.read_text(encoding="utf-8") if WORKFLOW.is_file() else ""

    def test_workflow_exists(self):
        assert WORKFLOW.is_file(), f"{WORKFLOW} not found (moved/renamed?)"

    def test_wait_step_present(self):
        assert _step_block(self.text, _WAIT_NAME_RE), (
            "The 'Wait for CI checks' step disappeared from dependabot-auto-merge.yml. "
            "That fail-closed gate prevents a red dependency PR from being reported "
            "ready for human approval. If intentional, "
            "update this guard."
        )

    def test_gate_runs_blocking_waiter(self):
        cmd = _command_text(_step_block(self.text, _WAIT_NAME_RE))
        assert WAITER_REL in cmd, (
            f"the gate no longer invokes {WAITER_REL}; without a blocking waiter a "
            "still-pending or red dependency PR falls through to a ready summary."
        )
        assert "--pr" in cmd, (
            "the waiter is invoked without --pr, so it cannot gate anything"
        )

    def test_waiter_script_exists(self):
        assert WAITER.is_file(), (
            f"{WAITER_REL} is referenced by the workflow but missing from the repo; "
            "the gate step would fail open only in the sense of erroring every run."
        )

    def test_old_self_deadlocking_invocation_not_reintroduced(self):
        """`gh pr checks --watch` waits on this job's own check run -- never again.

        Reverting to it does not look like a regression (the step still 'waits for
        CI') but it can never succeed: the job times out and every Dependabot PR
        silently stops merging.
        """
        cmd = _command_text(_step_block(self.text, _WAIT_NAME_RE))
        assert not ("gh pr checks" in cmd and "--watch" in cmd), (
            "'gh pr checks --watch' is back in the wait step. It waits on the "
            "auto-merge job's own check run and can only end at the job timeout "
            f"(observed 30m16s, PRs #696-#701). Use {WAITER_REL}, which excludes "
            "$GITHUB_RUN_ID's own checks."
        )

    def test_wait_precedes_readiness_summary(self):
        cmd = _command_text(_step_block(self.text, _WAIT_NAME_RE))
        assert WAITER_REL in cmd and "$GITHUB_STEP_SUMMARY" in cmd
        assert cmd.index(WAITER_REL) < cmd.index("$GITHUB_STEP_SUMMARY")
        assert cmd.index("PR head changed during checks") < cmd.index(
            "$GITHUB_STEP_SUMMARY"
        )

    def test_gate_not_neutralized(self):
        block = _step_block(self.text, _WAIT_NAME_RE)
        cmd = _command_text(block)
        assert "continue-on-error: true" not in block, (
            "the wait step is marked continue-on-error; its failure would no longer "
            "block a successful readiness summary."
        )
        assert "|| true" not in cmd, (
            "the wait gate is neutralised with '|| true'; a red check would be "
            "swallowed and the PR could be incorrectly reported ready."
        )
