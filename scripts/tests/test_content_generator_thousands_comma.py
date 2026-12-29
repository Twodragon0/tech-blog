"""Thousands separators inside a keyword must not split it (2026-12-27 digest)."""

import re

import pytest
from news import content_generator
from news.content_generator import (
    _build_clean_description,
    _build_clean_image_alt,
    _build_digest_title,
    _clean_title_keywords_segments,
    _slice_keep_numbers,
    _smart_truncate_korean,
    _split_keyword_segments,
    _trim_dangling_particles,
)
from news.svg_generator import _to_english_svg_text

KEYWORDS = (
    "Nexi 유출로 일부 CVV 포함 약 42,000건 거래의 카드, "
    "WebRTC 스키머, Supré 고객 32,000명 이상의 신용카드"
)


def test_split_keeps_thousands_separator():
    assert _split_keyword_segments("약 42,000건, B, 1,234,567명") == [
        "약 42,000건",
        " B",
        " 1,234,567명",
    ]


def test_split_still_splits_plain_and_digit_commas():
    assert _split_keyword_segments("A,B, C") == ["A", "B", " C"]
    assert _split_keyword_segments("2026,5 items") == ["2026", "5 items"]
    assert _split_keyword_segments("42,0000") == ["42", "0000"]


def test_clean_segments_keeps_full_counts():
    cleaned = _clean_title_keywords_segments(KEYWORDS)
    assert "42,000" in cleaned
    assert "32,000" in cleaned


def test_description_keeps_full_counts():
    result = _build_clean_description(
        KEYWORDS, "The Hacker News", "2026년 12월 27일", 15, "security"
    )
    assert "42,000" in result
    assert "32,000" in result
    assert "약 42," not in result.replace("42,000", "")


def test_image_alt_keeps_full_counts():
    result = _build_clean_image_alt(KEYWORDS, "security", "2026-12-27")
    assert "42,000" in result
    assert "약 42와" not in result


def test_svg_text_keeps_thousands_separator():
    assert _to_english_svg_text("Nexi 약 42,000건,WebRTC") == "Nexi 42,000, WebRTC"
    assert _to_english_svg_text("A ,B") == "A, B"


def test_tech_image_alt_keeps_full_counts():
    result = _build_clean_image_alt("Nexi 약 42,000건, WebRTC", "tech")
    assert "42,000" in result
    assert "42, 000" not in result


NEXI = "Nexi 유출로 일부 CVV 포함 약 42,000건 거래의 카드 데이터 노출"
SUPRE = "WebRTC 스키머, Supré 고객 32,000명 이상의 신용카드 데이터 탈취 가능성"


def _no_partial_count(result: str) -> bool:
    """Every number in result must appear as a whole token in the sources."""
    for num in re.findall(r"\d[\d,]*", result):
        if not re.search(rf"(?<![\d,]){re.escape(num)}(?![\d,])", NEXI + " " + SUPRE):
            return False
    return True


@pytest.mark.parametrize("max_len", range(10, 60))
def test_smart_truncate_never_cuts_a_count(max_len):
    for text in (NEXI, SUPRE):
        result = _smart_truncate_korean(text, max_len)
        assert _no_partial_count(result), (max_len, result)


def test_smart_truncate_dec27_headlines_at_title_length():
    assert "약 42," not in _smart_truncate_korean(NEXI, 26) + ","
    assert "고객 32" not in _smart_truncate_korean(SUPRE, 26).replace("32,000", "")


@pytest.mark.parametrize("max_len", range(1, len(NEXI) + 1))
def test_slice_keep_numbers_never_splits_a_count(max_len):
    result = _slice_keep_numbers(NEXI, max_len)
    assert NEXI.startswith(result)
    assert _no_partial_count(result), (max_len, result)


def test_numeric_only_grouped_topic_is_filtered():
    result = _build_clean_image_alt("42,000건, 긴급 패치", "security", "2026-12-27")
    assert "42,000건와" not in result
    assert "긴급 패치" in result


def test_svg_text_does_not_merge_separate_counts():
    assert _to_english_svg_text("FastAPI 2건,500명 피해") == "FastAPI 2, 500"
    assert _to_english_svg_text("Nexi 42,000건,500명 피해") == "Nexi 42,000, 500"


@pytest.mark.parametrize(
    "text, expected",
    [
        ("누적 유출량 기록 42,000GB", "누적 유출량 기록"),
        ("누적 유출량 기록 1.5GB", "누적 유출량 기록"),
        ("피해 규모 추정 5천만", "피해 규모 추정"),
    ],
)
def test_trailing_count_removed_as_a_whole_number(text, expected):
    assert _trim_dangling_particles(text) == expected


def test_trailing_count_never_leaves_leading_digits():
    for text in ("누적유출량42,000GB", "누적유출량1.5GB"):
        result = _trim_dangling_particles(text)
        assert not re.search(r"\d$", result), result


def test_short_tech_image_alt_with_count_is_kept():
    result = _build_clean_image_alt("AI 42,000건 유출", "tech")
    assert result == "AI 42,000 - tech digest overview"


def test_too_short_tech_image_alt_still_falls_back():
    assert _build_clean_image_alt("AI 유출", "tech") == "Weekly tech digest overview"


HTTP_429 = "클라우드 서비스 일시 장애 HTTP 429,5분간 접속 불가"


def test_digit_comma_without_three_digits_is_a_boundary():
    description = _build_clean_description(
        HTTP_429, "The Hacker News", "2026년 12월 27일", 3, "security"
    )
    alt = _build_clean_image_alt(HTTP_429, "security", "2026-12-27")
    assert "HTTP 429" in description
    assert "HTTP 429" in alt


def test_smart_truncate_cuts_at_non_thousands_digit_comma():
    assert _smart_truncate_korean(HTTP_429, 26) == "클라우드 서비스 일시 장애 HTTP 429"


@pytest.mark.parametrize("text", ["API오류HTTP429,5%", "서버오류율HTTP429,5%"])
def test_trailing_percent_does_not_swallow_preceding_code(text):
    assert "HTTP429" in _trim_dangling_particles(text)


def test_slice_keeps_number_before_keyword_comma():
    assert _slice_keep_numbers("장애HTTP429,55분간지속", 11) == "장애HTTP429,"


@pytest.mark.parametrize(
    "text", ["누적유출량42,000.5GB", "누적유출량1.5GB", "누적유출량42,000GB"]
)
def test_trailing_count_with_decimal_group_removed_whole(text):
    assert _trim_dangling_particles(text) == "누적유출량"


@pytest.mark.parametrize("max_len", range(10, len(NEXI)))
def test_cut_never_leaves_an_orphan_qualifier(max_len):
    assert not _smart_truncate_korean(NEXI, max_len).endswith("약")


@pytest.mark.parametrize(
    "text, max_len, expected",
    [
        (NEXI, 26, "Nexi 유출로 일부 CVV 포함"),
        ("신규 침해 사고로 고객 총 32,000명 피해", 16, "신규 침해 사고로 고객"),
        (
            "온라인에서 유통되는 가짜 약 판매 조직 적발",
            16,
            "온라인에서 유통되는 가짜 약",
        ),
        (
            "온라인 쇼핑몰에서 유통되는 가짜 약 42,000정 판매 조직 적발",
            26,
            "온라인 쇼핑몰에서 유통되는 가짜 약",
        ),
    ],
)
def test_qualifier_goes_only_with_its_number(text, max_len, expected):
    assert _smart_truncate_korean(text, max_len) == expected


@pytest.mark.parametrize(
    "text, expected",
    [
        ("누적 유출량 기록 약 42,000GB", "누적 유출량 기록"),
        ("누적 유출량 기록 약 5,000개의", "누적 유출량 기록"),  # particle path
        ("온라인 유통 가짜 약 5천만", "온라인 유통 가짜 약"),
    ],
)
def test_trailing_count_takes_its_qualifier(text, expected):
    assert _trim_dangling_particles(text) == expected


def _items(*titles):
    return [
        {"title": t, "title_ko": t, "source_name": "S", "category": "security"}
        for t in titles
    ]


DOTTED = "공격자들이 .gh, .sl, .as 레지스트리를 탈취해 Google 도메인 인증서를 발급받아"


@pytest.mark.parametrize(
    "others",
    [
        (),
        ("새로운 랜섬웨어 공격 발견", "클라우드 침해 사고 대응"),  # no other penalty
    ],
)
def test_dotted_list_fragment_falls_back_to_labels(others):
    title = _build_digest_title(_items(DOTTED, *others))
    assert title and ".gh" not in title and ".sl" not in title


@pytest.mark.parametrize(
    "headline, kept",
    [
        ("Microsoft .NET 긴급 패치 배포", ".NET"),
        ("윈도우, .NET, 오피스 보안 업데이트", ".NET"),
        ("차단 대상 .exe, .dll, .bat 확장자", ".bat 확장자"),
        ("메일 첨부 차단 대상 .exe, .dll", ".exe, .dll"),  # whole headline
        ("차단 대상 .exe, .dll, 다음 달부터 전사 메일에 적용", ".exe, .dll"),
    ],
)
def test_complete_dotted_names_are_kept(headline, kept):
    assert kept in _build_digest_title(_items(headline, "새로운 랜섬웨어 공격 발견"))


@pytest.mark.parametrize("pad", range(0, 26))
def test_whole_title_cut_leaves_no_orphan_qualifier(monkeypatch, pad):
    long_title = "가" * (55 + pad) + " 피해 고객 약 42,000명 정보 유출과 추가 피해 확산"
    monkeypatch.setattr(
        content_generator, "_extract_digest_title_phrases", lambda *a, **k: [long_title]
    )
    title = _build_digest_title(_items("x"))
    assert len(title) <= 80
    assert not title.endswith("약")
