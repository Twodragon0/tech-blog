from __future__ import annotations

import sys
from pathlib import Path

import frontmatter

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts import check_image_alt_quality as gate
from scripts.check_image_alt_quality import (
    _filename_date,
    check_posts,
    image_alt_issues,
)


def _write_post(tmp_path: Path, filename: str, image_alt: str | None) -> Path:
    post = frontmatter.Post("Body")
    post["layout"] = "post"
    post["title"] = "테스트 포스트"
    post["date"] = "2026-12-12 09:00:00 +0900"
    if image_alt is not None:
        post["image_alt"] = image_alt
    path = tmp_path / filename
    path.write_text(frontmatter.dumps(post), encoding="utf-8")
    return path


def test_filename_date_extracts_valid_date(tmp_path: Path) -> None:
    path = tmp_path / "2026-12-12-Tech_Security_Weekly_Digest.md"
    path.write_text("", encoding="utf-8")
    parsed = _filename_date(path)
    assert parsed is not None
    assert parsed.isoformat() == "2026-12-12"


def test_filename_date_returns_none_for_non_dated_name(tmp_path: Path) -> None:
    path = tmp_path / "digest.md"
    path.write_text("", encoding="utf-8")
    assert _filename_date(path) is None


def test_image_alt_issues_for_missing_value() -> None:
    assert image_alt_issues(None) == ["missing image_alt"]


def test_image_alt_issues_detects_quality_problems() -> None:
    issues = image_alt_issues("123, 300, security digest overview")
    assert "image_alt starts with a digit" in issues
    assert 'contains ", <number>," fragment' in issues
    assert "contains no Hangul" in issues


def test_image_alt_issues_passes_good_korean_sentence() -> None:
    issues = image_alt_issues(
        "보안 다이제스트 표지 (2026년 12월 12일): IIS 서버 공격, Pentera 취약점 등 주요 소식 요약"
    )
    assert issues == []


def test_check_posts_returns_violations(tmp_path: Path) -> None:
    bad = _write_post(tmp_path, "2026-12-12-Bad.md", "NemesIIS, 300, digest")
    good = _write_post(
        tmp_path,
        "2026-12-12-Good.md",
        "보안 다이제스트 표지 (2026년 12월 12일): IIS 서버 공격 등 주요 소식 요약",
    )
    violations = check_posts([bad, good])
    assert len(violations) == 1
    assert violations[0].path.endswith("2026-12-12-Bad.md")


def test_main_supports_since_filter(tmp_path: Path, monkeypatch) -> None:
    _write_post(tmp_path, "2026-11-30-Before.md", "123, digest")
    _write_post(tmp_path, "2026-12-12-After.md", "123, digest")
    monkeypatch.setattr(gate, "POSTS_DIR", tmp_path)
    monkeypatch.setattr(gate, "REPO_ROOT", tmp_path)
    code = gate.main(["--since", "2026-12-01"])
    assert code == 1


def test_main_supports_json_output(tmp_path: Path, monkeypatch, capsys) -> None:
    _write_post(tmp_path, "2026-12-12-Test.md", "123, digest")
    monkeypatch.setattr(gate, "POSTS_DIR", tmp_path)
    monkeypatch.setattr(gate, "REPO_ROOT", tmp_path)
    code = gate.main(["--json"])
    captured = capsys.readouterr()
    assert code == 1
    assert '"checked": 1' in captured.out
    assert '"violations"' in captured.out
