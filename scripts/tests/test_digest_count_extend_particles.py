"""Finish a count at the title-phrase limit; pick 와/과 by the last sound."""

import pytest
from news.content_generator import (
    _TITLE_COUNT_EXTRA_LEN,
    _TITLE_PHRASE_MAX_LEN,
    _build_clean_image_alt,
    _build_digest_title,
    _join_with_and,
    _slice_title,
    _truncate_title_phrase,
)


@pytest.mark.parametrize(
    "text, expected",
    [
        (
            "Nexi 유출로 일부 CVV 포함 약 42,000건 거래의 카드 데이터 노출",
            "Nexi 유출로 일부 CVV 포함 약 42,000건",
        ),
        (
            "SafePal 데이터 유출로 39,798명의 고객 피해, 도난 정보 판매 중",
            "SafePal 데이터 유출로 39,798명",
        ),
        (
            "해커들이 서비스 제공업체를 통해 1억 3,300만 달러 규모의 강도 사건",
            "해커들이 서비스 제공업체를 통해 1억 3,300만 달러",
        ),
        # The count is a separate phrase after a comma.
        (
            "8개의 악성 npm 패키지, 40,767회 다운로드되어 Overlord RAT 유포",
            "8개의 악성 npm 패키지",
        ),
        # The count starts past the limit.
        (
            "투자 사기가 Android 루팅과 지갑 앱을 노리는 멀웨어로 15,000명 피해",
            "투자 사기가 Android 루팅과 지갑",
        ),
    ],
)
def test_phrase_finishes_a_count_at_the_limit(text, expected):
    assert _truncate_title_phrase(text) == expected


@pytest.mark.parametrize(
    "tail",
    [
        "에서 3,000명으로 급증",
        "→2,500명 급증",
        "~5,000명 추정",
        " 미만으로 확인",
        " 미만의 소규모 사고",
        " 감소",
        " 중 절반만 통지",
        "보다 적어",
    ],
)
def test_no_extension_when_the_rest_changes_the_meaning(tail):
    head = "국내 주요 금융기관 개인정보 유출 피해"
    assert _truncate_title_phrase(f"{head} 1,000명{tail}") == head


@pytest.mark.parametrize(
    "tail", ["의 고객 정보 유출", " 이상의 신용카드", " 규모의 사고", " 고객의 정보"]
)
def test_extension_when_the_count_stands_alone(tail):
    head = "국내 주요 금융기관 개인정보 유출 피해"
    assert _truncate_title_phrase(f"{head} 1,000명{tail}") == f"{head} 1,000명"


@pytest.mark.parametrize("pad", range(0, 40))
def test_phrase_never_exceeds_the_extended_limit(pad):
    text = "가" * pad + " 고객 약 1,234,567명의 개인 정보가 유출된 대규모 침해 사고"
    phrase = _truncate_title_phrase(text)
    assert len(phrase) <= _TITLE_PHRASE_MAX_LEN + _TITLE_COUNT_EXTRA_LEN
    assert "1," not in phrase or "1,234,567명" in phrase
    assert not phrase.endswith("약")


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
