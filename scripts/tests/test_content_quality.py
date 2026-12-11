"""Unit tests for content quality helper functions in content_generator.py.

Tests _build_clean_excerpt, _build_clean_description, _build_clean_image_alt,
and _has_batchim functions.
"""

import pytest
from news.content_generator import (
    _build_clean_description,
    _build_clean_excerpt,
    _build_clean_image_alt,
    _has_batchim,
)


class TestHasBatchim:
    """Korean batchim (final consonant) detection."""

    def test_with_batchim(self):
        assert _has_batchim("한") is True  # ㄴ batchim
        assert _has_batchim("일") is True  # ㄹ batchim
        assert _has_batchim("것") is True  # ㅅ batchim

    def test_without_batchim(self):
        assert _has_batchim("해") is False
        assert _has_batchim("주") is False
        assert _has_batchim("가") is False

    def test_non_korean(self):
        assert _has_batchim("A") is False
        assert _has_batchim("1") is False
        assert _has_batchim("") is False


class TestBuildCleanExcerpt:
    """Excerpt generation with correct Korean particles."""

    def test_particle_eul_with_batchim(self):
        # "형" has batchim -> "을"
        result = _build_clean_excerpt(
            "IAM 정책 유형", "2026년 03월 24일", 29, "security"
        )
        assert "유형을 중심으로" in result

    def test_particle_reul_without_batchim(self):
        # "해" has no batchim -> "를"
        result = _build_clean_excerpt(
            "보안 위협 분석, 취약점 대응 요약", "2026년 03월 20일", 24, "security"
        )
        assert "요약를" not in result

    def test_security_mode(self):
        result = _build_clean_excerpt("test", "2026년 03월 24일", 10, "security")
        assert "보안/기술 뉴스" in result
        assert "10건" in result

    def test_tech_mode(self):
        result = _build_clean_excerpt("test", "2026년 03월 24일", 15, "tech")
        assert "기술 블로그 뉴스" in result
        assert "15건" in result

    # ------------------------------------------------------------------
    # Length regression tests (floor=150, ceiling=200)
    # ------------------------------------------------------------------

    @pytest.mark.parametrize(
        "title,mode",
        [
            ("IAM 정책 유형", "security"),
            ("Kubernetes, Docker, CI/CD", "tech"),
            ("보안 위협 분석, 취약점 대응 요약", "security"),
            ("Zero-Day Exploit, Ransomware", "tech"),
            ("A", "security"),
        ],
    )
    def test_excerpt_minimum_length(self, title, mode):
        result = _build_clean_excerpt(title, "2026년 04월 15일", 10, mode)
        assert len(result) >= 150, f"excerpt too short ({len(result)}): {result!r}"

    @pytest.mark.parametrize(
        "title,mode",
        [
            ("IAM 정책 유형", "security"),
            ("Kubernetes, Docker, CI/CD", "tech"),
            ("보안 위협 분석, 취약점 대응 요약", "security"),
            ("Zero-Day Exploit, Ransomware", "tech"),
        ],
    )
    def test_excerpt_maximum_length(self, title, mode):
        result = _build_clean_excerpt(title, "2026년 04월 15일", 10, mode)
        assert len(result) <= 200, f"excerpt too long ({len(result)}): {result!r}"

    def test_excerpt_with_short_title(self):
        result = _build_clean_excerpt("A", "2026년 04월 15일", 5, "security")
        assert len(result) >= 150
        assert len(result) <= 200

    def test_excerpt_with_no_topics(self):
        result = _build_clean_excerpt(
            "보안 위협", "2026년 04월 15일", 10, "security", topics=None
        )
        assert len(result) >= 150
        assert len(result) <= 200

    def test_excerpt_with_long_topics(self):
        long_topics = [
            "Kubernetes Security Policies",
            "Zero Trust Architecture",
            "Supply Chain Attacks",
            "Container Runtime Security",
            "Cloud Native Observability",
        ]
        result = _build_clean_excerpt(
            "보안 위협", "2026년 04월 15일", 10, "tech", topics=long_topics
        )
        assert len(result) >= 150
        assert len(result) <= 200


class TestBuildCleanDescription:
    """Description generation with natural sentence structure."""

    def test_multi_keyword_description(self):
        result = _build_clean_description(
            "북한 해커, VS Code 악용, IAM 정책",
            "The Hacker News, AWS Security Blog",
            "2026년 03월 24일",
            29,
            "security",
        )
        assert "북한 해커" in result
        assert "VS Code 악용" in result
        assert "IAM 정책" in result
        assert "등 DevSecOps" in result

    def test_single_keyword(self):
        result = _build_clean_description(
            "Ransomware 위협 분석", "SK쉴더스", "2026년 03월 23일", 15, "security"
        )
        assert "Ransomware 위협 분석" in result

    def test_tech_mode_description(self):
        result = _build_clean_description(
            "Kubernetes, Docker, CI/CD", "CNCF Blog", "2026년 03월 21일", 22, "tech"
        )
        assert "개발자 트렌드" in result

    def test_source_list_included(self):
        result = _build_clean_description(
            "test", "The Hacker News", "2026년 03월 24일", 10, "security"
        )
        assert "The Hacker News" in result

    def test_no_orphaned_commas(self):
        result = _build_clean_description(
            "A, , B, , C", "Source", "2026년 03월 24일", 5, "security"
        )
        assert ",," not in result
        assert ", ," not in result

    # ------------------------------------------------------------------
    # Length regression tests (floor=150, ceiling=300)
    # ------------------------------------------------------------------

    @pytest.mark.parametrize(
        "title,mode",
        [
            ("북한 해커, VS Code 악용, IAM 정책", "security"),
            ("Kubernetes, Docker, CI/CD", "tech"),
            ("A", "security"),
            ("Ransomware 위협 분석", "security"),
            ("Zero-Day Exploit, Cloud Security", "tech"),
        ],
    )
    def test_description_minimum_length(self, title, mode):
        result = _build_clean_description(
            title, "The Hacker News", "2026년 04월 15일", 10, mode
        )
        assert len(result) >= 150, f"description too short ({len(result)}): {result!r}"

    @pytest.mark.parametrize(
        "title,mode",
        [
            ("북한 해커, VS Code 악용, IAM 정책", "security"),
            ("Kubernetes, Docker, CI/CD", "tech"),
            ("A", "security"),
            ("Ransomware 위협 분석", "security"),
            ("Zero-Day Exploit, Cloud Security", "tech"),
        ],
    )
    def test_description_maximum_length(self, title, mode):
        result = _build_clean_description(
            title, "The Hacker News", "2026년 04월 15일", 10, mode
        )
        assert len(result) <= 300, f"description too long ({len(result)}): {result!r}"

    def test_description_with_short_title(self):
        result = _build_clean_description(
            "A", "Source", "2026년 04월 15일", 5, "security"
        )
        assert len(result) >= 150
        assert len(result) <= 300

    def test_description_with_no_topics(self):
        # _build_clean_description has no topics param; verify length with minimal input
        result = _build_clean_description(
            "보안 위협", "Source", "2026년 04월 15일", 10, "security"
        )
        assert len(result) >= 150
        assert len(result) <= 300

    def test_description_with_long_topics(self):
        long_title = (
            "Kubernetes Security Policies, Zero Trust Architecture, "
            "Supply Chain Attacks, Container Runtime Security, "
            "Cloud Native Observability, Service Mesh Configuration"
        )
        result = _build_clean_description(
            long_title, "CNCF Blog, AWS Blog", "2026년 04월 15일", 20, "tech"
        )
        assert len(result) >= 150
        assert len(result) <= 300


class TestBuildCleanImageAlt:
    """Image alt text generation quality checks."""

    def test_basic_security_alt(self):
        result = _build_clean_image_alt(
            "IIS 서버 공격, Pentera 취약점, 300",
            "security",
            "2026년 12월 12일",
            "2026년 12월 12일 주간 보안 다이제스트: 제로데이·패치 (30건)",
        )
        assert result.startswith("보안 다이제스트 표지 (2026년 12월 12일):")
        assert "IIS 서버 공격" in result
        assert "300" not in result
        assert "관련 주요 소식 요약 이미지" in result

    def test_tech_mode_suffix(self):
        result = _build_clean_image_alt("Kubernetes, Docker", "tech")
        assert "tech digest" in result

    def test_security_fallback_without_topics(self):
        result = _build_clean_image_alt("100, 200", "security", "2026년 12월 12일", "")
        assert "핵심 보안 이슈" in result

    def test_no_double_spaces_for_security(self):
        result = _build_clean_image_alt(
            "A,  , B,  , C", "security", "2026년 12월 12일", ""
        )
        assert "  " not in result

    def test_security_alt_length_limit(self):
        result = _build_clean_image_alt(
            "아주 긴 보안 주제 이름 하나, 또 다른 매우 긴 보안 주제 이름 둘, 999",
            "security",
            "2026년 12월 12일",
            "2026년 12월 12일 주간 보안 다이제스트: 제로데이·BYOVD EDR·패치 (30건)",
        )
        assert len(result) <= 125


class TestTitleQualityScore:
    """Title quality scoring for auto-fallback."""

    @pytest.fixture
    def score_fn(self):
        from news.content_generator import _title_quality_score

        return _title_quality_score

    def test_good_title_high_score(self, score_fn):
        assert score_fn("Trivy 공급망 침해 대응, LiteLLM 백도어, EDR 우회 멀웨어") >= 80

    def test_keyword_title_decent_score(self, score_fn):
        assert (
            score_fn("북한 IT 노동자 제재, Cisco FMC 제로데이, Telnetd 루트 RCE") >= 60
        )

    def test_dangling_particle_low_score(self, score_fn):
        title = "Trivy 공급망 침해를 탐지, 조사 및, CI/CD 침해를"
        assert score_fn(title) < 50

    def test_keyword_soup_low_score(self, score_fn):
        title = "A, B, C, D, E, F"
        assert score_fn(title) < 70

    def test_repeated_words_penalized(self, score_fn):
        title = "Trivy 공급망 Trivy 침해"
        assert score_fn(title) < 90

    def test_too_short_penalized(self, score_fn):
        assert score_fn("AI 보안") < 100

    def test_too_long_penalized(self, score_fn):
        long_title = "A" * 75
        assert score_fn(long_title) < 100

    def test_empty_returns_zero_or_low(self, score_fn):
        assert score_fn("") <= 90

    def test_perfect_english_title(self, score_fn):
        assert score_fn("Zero-Day Exploit, Ransomware Attack, Cloud Security") >= 80


class TestCheckTableCellTruncation:
    """Table cell truncation detection in check_posts.py."""

    @pytest.fixture
    def check_fn(self):
        from check_posts import check_table_cell_truncation

        return check_table_cell_truncation

    def test_trailing_comma_detected(self, check_fn):
        content = "| cell1 | this is truncated, |\n"
        result = check_fn(content)
        assert any("잘림" in w for w in result)

    def test_dangling_preposition_detected(self, check_fn):
        content = "| cell1 | connected to the |\n"
        result = check_fn(content)
        assert any("잘림" in w for w in result)

    def test_normal_cell_no_warning(self, check_fn):
        content = "| 항목 | 인터넷 노출 자산 점검 및 고위험 항목 우선 패치 |\n"
        result = check_fn(content)
        assert len(result) == 0

    def test_code_identifier_no_warning(self, check_fn):
        content = "| tool | restricted-ssh |\n"
        result = check_fn(content)
        assert len(result) == 0

    def test_tech_terms_no_warning(self, check_fn):
        content = "| OS | iOS, Android |\n"
        result = check_fn(content)
        assert len(result) == 0

    def test_qa_no_warning(self, check_fn):
        content = "| 내용 | 보안 이슈 공유 및 Q&A |\n"
        result = check_fn(content)
        assert len(result) == 0

    def test_separator_row_skipped(self, check_fn):
        content = "|---|---|\n"
        result = check_fn(content)
        assert len(result) == 0

    def test_camelcase_no_warning(self, check_fn):
        content = "| setting | runAsNonRoot: true |\n"
        result = check_fn(content)
        assert len(result) == 0
