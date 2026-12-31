"""Digest summary cut gate: excerpt, summary cells and count heads in metadata."""

from pathlib import Path

import pytest
import yaml

from scripts.check_digest_summary_cut import (
    _numbers,
    check_summary,
    main,
    metadata_number_cuts,
)

EXCERPT_1227 = (
    "2026년 12월 27일 수집한 15건의 보안 이슈 중 ‘Nexi 유출로 일부 CVV 포함 약 42,000건 거래의 카드’ "
    "소식 · ‘WebRTC 스키머, Supré 고객 32,000명 이상의 신용카드’ 소식을 중심으로 분석합니다."
)


@pytest.mark.parametrize("limit", [150, 200])
def test_actual_cut_vs_incidental_boundary(tmp_path: Path, limit: int) -> None:
    post = tmp_path / "Weekly_Digest.md"

    def check(value: str) -> list[str]:
        post.write_text("---\nexcerpt: " + value + "\n---\n", encoding="utf-8")
        return check_summary(post)

    assert check("가" * (limit - 3) + "...") == ["excerpt_cut"]
    assert check("가" * (limit - 1) + ".") == []
    assert check("가" * (limit - 4) + "....") == []
    assert check("가" * (limit - 5) + ". 다음 문장입니다.") == []
    assert check("가" * (limit - 1) + "…") == ["excerpt_cut"]


def test_table_and_broken_front_matter(tmp_path: Path) -> None:
    post = tmp_path / "Weekly_Digest.md"
    post.write_text("---\nexcerpt: 정상입니다.\n---\n| " + "가" * 42 + " 위한 |\n")
    assert "TRUNCATED" in check_summary(post)
    post.write_text("---\nexcerpt: [\n---\n")
    with pytest.raises(ValueError):
        check_summary(post)


def test_numbers_keep_groups_and_split_keyword_commas() -> None:
    assert {m[0] for m in _numbers("키워드,429건")} == {"429"}
    assert {m[0] for m in _numbers("약 42,000건, 1,234,567명, 429,5분, 2026년")} == {
        "42,000",
        "1,234,567",
        "429",
        "5",
        "2026",
    }


def test_dec27_description_and_alt_are_flagged() -> None:
    fields = {
        "excerpt": EXCERPT_1227,
        "description": "15건을 분석하고 Nexi 유출로 일부 CVV 포함 약 42, WebRTC 스키머, Supré 고객 32 등 DevSecOps 대응",
        "image_alt": "보안 다이제스트 표지 (2026년 12월 27일): Nexi 유출로 일부 CVV 포함 약 42와 WebRTC 스키머 관련",
    }
    assert metadata_number_cuts(fields) == ["description", "image_alt"]


def test_dec27_fixed_fields_pass() -> None:
    fields = {
        "excerpt": EXCERPT_1227,
        "description": "Nexi 카드 거래 약 42,000건 노출, Supré 고객 32,000명 이상 피해 등",
        "image_alt": "Nexi 거래 약 42,000건 카드 정보 노출과 WebRTC 스키머 관련 소식 이미지",
    }
    assert metadata_number_cuts(fields) == []


def test_highlight_titles_are_a_source() -> None:
    fields = {
        "excerpt": "요약입니다.",
        "summary_card": {"highlights": [{"title": "Kimsuky Botnet 24,650대 감염"}]},
        "image_alt": "표지: Kimsuky Botnet, 24, 650 관련 이미지",
    }
    assert metadata_number_cuts(fields) == ["image_alt"]


@pytest.mark.parametrize(
    ("value", "flagged"),
    [
        ("FakeGit, 7, WebDAV, Amazon GuardDuty - security digest overview", True),
        ("FakeGit,7,WebDAV", True),
        ("FakeGit, 7 , WebDAV", True),
        ("WebDAV, FakeGit, 7", True),
        ("FakeGit, 7,600개 저장소", False),  # whole count kept
        ("7, WebDAV", False),  # first item: nothing ties it to the source
        ("Windows, 7, Server 지원", False),  # item before is not in the source
        ("FakeGit 6, 7, 8 버전", False),  # version list
    ],
)
def test_bare_head_keyword_item(value: str, flagged: bool) -> None:
    fields = {
        "excerpt": "FakeGit 캠페인, 7,600개 GitHub 저장소 이용해",
        "image_alt": value,
    }
    assert metadata_number_cuts(fields) == (["image_alt"] if flagged else [])


@pytest.mark.parametrize(
    ("title", "value", "flagged"),
    [
        ("OpenAI $1,100억 투자 유치", "FreePBX 감염, OpenAI $1 등 정리", True),
        ("OpenAI US$1,100억 투자 유치", "OpenAI US$1, WebDAV", True),
        ("OpenAI 투자, $1,100억 유치", "OpenAI, $1, WebDAV", True),  # bare item
        ("OpenAI 투자, $1,100억 유치", "OpenAI, 1, WebDAV", True),  # alt drops "$"
        ("OpenAI $1,100억 투자 유치", "OpenAI $1 등, 채용 1,100명", True),
        ("OpenAI $1,100억 투자 유치", "OpenAI $1,100억 등 정리", False),
        ("OpenAI $1,100억 투자 유치", "OpenAI 1 등 정리", False),  # no sign
        ("OpenAI 1,100명 채용", "OpenAI $1 등 정리", False),  # a price, not the count
        ("OpenAI 투자, 1,100명 채용", "OpenAI, $1, WebDAV", False),
        ("OpenAI 1,100명 채용", "월 요금 $1, 100 관련", False),  # tail after a price
        (
            "채용,1,100명 OpenAI",
            "FreePBX, 채용 1 등 정리",
            True,
        ),  # no space after comma
        ("OpenAI 1,100명 채용", "OpenAI 1 등, 채용,1,100명", False),
        ("OpenAI $1,100억 투자 유치", "OpenAI $1 등, 총 $1,100억", False),
        ("AWS S3,100개 버킷 점검", "AWS S3, WebDAV 관련", False),  # product name
        ("OpenAI $1,100억 투자 유치", "월 요금 $1 등 정리", False),  # other word before
    ],
)
def test_currency_amounts(title: str, value: str, flagged: bool) -> None:
    fields = {
        "excerpt": "요약입니다.",
        "summary_card": {"highlights": [{"title": title}]},
        "description": value,
    }
    assert metadata_number_cuts(fields) == (["description"] if flagged else [])


def test_version_list_is_not_flagged() -> None:
    fields = {
        "excerpt": "Windows 10 사용자 피해 11,000건",
        "description": "Windows 10, 11, Server 2022 지원",
    }
    assert metadata_number_cuts(fields) == []


def test_alt_suffix_and_larger_number_do_not_hide_a_cut() -> None:
    fields = {
        "excerpt": EXCERPT_1227,
        # "142,000" contains "42,000" as a substring but is another count.
        "image_alt": "표지: 142,000건 중 약 42 관련 주요 소식 요약 이미지",
    }
    assert metadata_number_cuts(fields) == ["image_alt"]


@pytest.mark.parametrize(
    "value",
    [
        "2026년 1월 27일 보안 뉴스 요약",  # date digit equals the head of 1,500
        "2026년 04월 14일 보안 뉴스",  # date digit equals the head of 14,739
        "AWS 2025 SOC 1, System 보고서",  # same head after a different word
        "Kimsuky 1,500대 감염과 기타",  # full number present
        "AWS SOC 1, System 보고서",  # head with no matching word before it
        "2026-12-14, 뉴스",  # date part equals the head of 14,739
        "14 등급 안내",  # head followed by a list ending
        "보안 뉴스, 14건, WebDAV",  # item has a unit, so it is its own count
        "보안 뉴스, 14 등 요약",  # item is more than the bare head
    ],
)
def test_coincidental_heads_are_not_flagged(value: str) -> None:
    fields = {
        "excerpt": "1,500명 대상, Kimsuky 약 1,500대, 14,739건, 감사 대상 1,570개 확인.",
        "description": value,
    }
    assert metadata_number_cuts(fields) == []


def test_main_warns_on_metadata_cut(tmp_path: Path, capsys) -> None:
    post = tmp_path / "2026-12-27-X_Weekly_Digest.md"
    post.write_text(
        "---\n"
        + yaml.safe_dump(
            {
                "excerpt": EXCERPT_1227,
                "description": "Nexi 유출로 일부 CVV 포함 약 42, WebRTC 등",
            },
            allow_unicode=True,
        )
        + "---\nbody\n",
        encoding="utf-8",
    )
    assert main(post) == 0  # advisory until the generator fix ships
    out = capsys.readouterr().out
    assert "::warning::description keeps only part of a count" in out
    assert "::error::" not in out
    assert "42,000" not in out  # do not echo post text into the job log


def test_gate_runs_after_prose_self_heals_and_before_baseline() -> None:
    path = Path(__file__).resolve().parents[2] / ".github/workflows/ai-blogwatcher.yml"
    steps = yaml.safe_load(path.read_text())["jobs"]["auto-publish"]["steps"]
    names = [s["name"] for s in steps]
    gate = [s for s in steps if "scripts.check_digest_summary_cut" in s.get("run", "")]
    assert len(gate) == 1
    i = steps.index(gate[0])
    assert names.index("Untranslated-summary pre-flight (self-heal, then block)") < i
    assert i < names.index("Quality baseline pre-flight (self-heal, then block)")
    assert "post_created == 'true'" in gate[0]["if"] and "RUN_CHECKS" in gate[0]["if"]
    assert gate[0]["env"]["POST_FILE"] == "${{ steps.check_post.outputs.post_file }}"
