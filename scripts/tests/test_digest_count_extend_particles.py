"""Finish a count at the title-phrase limit; pick 와/과 by the last sound."""

import pytest
from news.content_generator import (
    _TITLE_COUNT_EXTRA_LEN,
    _TITLE_PHRASE_MAX_LEN,
    _build_clean_image_alt,
    _join_with_and,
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
