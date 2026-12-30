"""Keep an amount with its unit in the title; pick 와/과 by the last sound."""

import pytest
from news.content_generator import (
    _build_clean_image_alt,
    _build_digest_title,
    _join_with_and,
    _slice_title,
)


@pytest.mark.parametrize(
    "topics, expected",
    [
        (["FakeGit 캠페인", "WebDAV"], "FakeGit 캠페인과 WebDAV"),
        (["WebRTC 스키머", "Nexi"], "WebRTC 스키머와 Nexi"),
        (["'긴급 패치'", "Nexi"], "'긴급 패치'와 Nexi"),
        (["피해 고객 32,000", "Nexi"], "피해 고객 32,000과 Nexi"),
        (["CVE-2026-1234", "Nexi"], "CVE-2026-1234와 Nexi"),
        (["BunkerBuster Linux", "Laravel"], "BunkerBuster Linux 및 Laravel"),
        (["피싱 탐지율 97%", "오탐"], "피싱 탐지율 97%와 오탐"),
        (["Disney 10+", "Nexi"], "Disney 10+ 및 Nexi"),
        (["공격"], "공격"),
    ],
)
def test_join_with_and(topics, expected):
    assert _join_with_and(topics) == expected


def test_image_alt_uses_the_right_particle():
    alt = _build_clean_image_alt(
        "INTERPOL 사기 작전, 랜섬웨어", "security", "2026-12-26"
    )
    assert "작전과 랜섬웨어" in alt


MONEY = "국내 거래소 해킹 피해 규모 최대 1억 3,300만 달러 추정"


@pytest.mark.parametrize("max_len", range(8, len(MONEY) + 1))
def test_whole_title_cut_keeps_or_drops_the_entire_amount(max_len):
    head = _slice_title(MONEY, max_len)
    assert "1억 3,300만 달러" in head or not any(c.isdigit() for c in head)
    assert not head.endswith("최대")


def _title(*headlines):
    return _build_digest_title(
        [
            {"title": h, "title_ko": h, "source_name": "S", "category": "security"}
            for h in headlines
        ]
    )


def test_three_headlines_never_end_in_a_bare_amount():
    title = _title(
        "국내 금융기관 대상 신종 랜섬웨어 공격 급증",
        "클라우드 관리자 계정 탈취 캠페인 확산 경고",
        "올해 북한 해커 조직 암호화폐 탈취액 3,300만 달러 돌파",
    )
    assert len(title) <= 80
    assert "3,300" not in title or "3,300만 달러" in title


def test_percentage_particle_end_to_end():
    alt = _build_clean_image_alt("피싱 탐지율 97%, 오탐 감소", "security", "2026-12-26")
    assert "97%와 오탐" in alt
