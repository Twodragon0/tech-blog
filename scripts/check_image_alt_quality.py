#!/usr/bin/env python3
"""Validate digest-friendly quality for front-matter image_alt fields.

Rules:
- image_alt must exist
- image_alt length must be >= 15
- image_alt must not start with a digit
- image_alt must not contain fragment pattern like ", 300,"
- image_alt must include at least one Hangul character
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Optional

import frontmatter

REPO_ROOT = Path(__file__).resolve().parent.parent
POSTS_DIR = REPO_ROOT / "_posts"
_DATE_PREFIX_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})-")
_HANGUL_RE = re.compile(r"[가-힣]")
_COMMA_NUMBER_FRAGMENT_RE = re.compile(r",\s*\d+\s*,")


@dataclass(frozen=True)
class Violation:
    path: str
    reasons: list[str]
    image_alt: str


def _filename_date(path: Path) -> Optional[date]:
    """Extract YYYY-MM-DD date from a post filename."""
    match = _DATE_PREFIX_RE.match(path.name)
    if not match:
        return None
    try:
        return date(int(match.group(1)), int(match.group(2)), int(match.group(3)))
    except ValueError:
        return None


def image_alt_issues(image_alt: Optional[str]) -> list[str]:
    """Return quality issues for image_alt."""
    if image_alt is None:
        return ["missing image_alt"]
    value = str(image_alt).strip()
    issues: list[str] = []
    if not value:
        issues.append("missing image_alt")
        return issues
    if len(value) < 15:
        issues.append("image_alt too short (<15)")
    if re.match(r"^\d", value):
        issues.append("image_alt starts with a digit")
    if _COMMA_NUMBER_FRAGMENT_RE.search(value):
        issues.append('contains ", <number>," fragment')
    if not _HANGUL_RE.search(value):
        issues.append("contains no Hangul")
    return issues


def _collect_posts(since: Optional[date]) -> list[Path]:
    posts = sorted(POSTS_DIR.glob("*.md"))
    if since is None:
        return posts
    scoped: list[Path] = []
    for post in posts:
        post_date = _filename_date(post)
        if post_date is None or post_date >= since:
            scoped.append(post)
    return scoped


def check_posts(paths: list[Path]) -> list[Violation]:
    """Scan posts and return all image_alt violations."""
    violations: list[Violation] = []
    for path in paths:
        post = frontmatter.load(path)
        issues = image_alt_issues(post.metadata.get("image_alt"))
        if issues:
            try:
                display_path = str(path.relative_to(REPO_ROOT))
            except ValueError:
                display_path = str(path)
            violations.append(
                Violation(
                    path=display_path,
                    reasons=issues,
                    image_alt=str(post.metadata.get("image_alt", "")),
                )
            )
    return violations


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--since",
        help="Limit checks to posts with filename date >= YYYY-MM-DD",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print machine-readable JSON output",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    since_date: Optional[date] = None
    if args.since:
        try:
            since_date = date.fromisoformat(args.since)
        except ValueError:
            print(
                f"Invalid --since date: {args.since} (expected YYYY-MM-DD)",
                file=sys.stderr,
            )
            return 2

    targets = _collect_posts(since_date)
    violations = check_posts(targets)

    if args.json:
        print(
            json.dumps(
                {
                    "checked": len(targets),
                    "violations": [
                        {
                            "path": v.path,
                            "reasons": v.reasons,
                            "image_alt": v.image_alt,
                        }
                        for v in violations
                    ],
                },
                ensure_ascii=False,
                indent=2,
            )
        )
    else:
        for violation in violations:
            print(f"❌ {violation.path}")
            for reason in violation.reasons:
                print(f"   - {reason}")
            print(f"   - image_alt: {violation.image_alt}")
        if not violations:
            print(f"✅ image_alt quality: {len(targets)} post(s) clean")

    return 1 if violations else 0


if __name__ == "__main__":
    sys.exit(main())
