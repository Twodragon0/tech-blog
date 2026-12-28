"""Thousands separators inside a keyword must not split it (2026-12-27 digest)."""

from news.content_generator import (
    _build_clean_description,
    _build_clean_image_alt,
    _clean_title_keywords_segments,
    _split_keyword_segments,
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
