#!/usr/bin/env python3
"""
통합 포스팅 검증 스크립트
모든 포스팅의 일관성과 규칙 준수를 확인합니다.

검증 항목:
- Front matter 필수 필드
- 이미지 파일명 (한글 확인)
- 더미 링크
- 긴 코드 블록
- AI 요약 카드
- 이미지 파일 존재 여부
- 링크 유효성
"""

import argparse
import datetime
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import List, Optional, Tuple

try:
    import yaml
except ModuleNotFoundError:
    print(
        "❌ Missing dependency: PyYAML. Run `pip install -r scripts/requirements.txt` and retry.",
        file=sys.stderr,
    )
    raise SystemExit(2)

sys.path.insert(0, str(Path(__file__).parent.parent))
from scripts.lib import image_utils as _image_utils  # noqa: E402

PROJECT_ROOT = Path(__file__).parent.parent
POSTS_DIR = PROJECT_ROOT / "_posts"
IMAGES_DIR = PROJECT_ROOT / "assets" / "images"

# Posts dated before this cutoff were generated before commit 8785868f
# (2026-04-17) which fixed the uniqueness regression.  Re-generating them
# is not feasible (original news item metadata lost), so skip the check.
_UNIQUENESS_CUTOFF = datetime.date(2026, 4, 17)

REQUIRED_FIELDS = [
    "layout",
    "title",
    "date",
    "categories",
    "tags",
    "excerpt",
    "image",
]
OPTIONAL_FIELDS = ["comments", "original_url", "image_alt", "toc"]
DEPRECATED_FIELDS = ["schema_type", "category"]
GENERIC_TITLE_PATTERNS = [
    r"^클라우드 보안, 보안 위협, AI$",
    r"^보안 위협, AI, 클라우드 보안$",
    r"^기술 블로그 주간 다이제스트:\s*(기술 동향|클라우드|AI)(,\s*.*)?$",
    r"^(보안 위협|기술 동향|클라우드 보안|AI)(,\s*(보안 위협|기술 동향|클라우드 보안|AI|DevOps|블록체인)){1,3}$",
]


def extract_front_matter(content: str) -> tuple[dict[str, object], str]:
    """Front matter 추출"""
    if not content.startswith("---"):
        return {}, content

    parts = content.split("---", 2)
    if len(parts) < 3:
        return {}, content

    try:
        front_matter = yaml.safe_load(parts[1])
        body = parts[2] if len(parts) > 2 else ""
        return front_matter or {}, body
    except yaml.YAMLError:
        return {}, content


def check_front_matter(file_path: Path) -> List[str]:
    """Front matter 검증"""
    issues = []
    content = file_path.read_text(encoding="utf-8")
    front_matter, _ = extract_front_matter(content)

    # 필수 필드 확인
    for field in REQUIRED_FIELDS:
        if field not in front_matter:
            issues.append(f"❌ Missing required field: {field}")

    # Deprecated fields check
    for field in DEPRECATED_FIELDS:
        if field in front_matter:
            issues.append(f"⚠️ Deprecated field '{field}' should be removed")

    # 이미지 파일명이 영어인지 확인
    if "image" in front_matter:
        image_path = str(front_matter["image"])
        # 한글 문자 확인
        if re.search(r"[가-힣]", image_path):
            issues.append(f"⚠️ Image filename contains Korean: {image_path}")

    # categories가 배열인지 확인
    if "categories" in front_matter and not isinstance(
        front_matter["categories"], list
    ):
        issues.append("⚠️ categories should be a list")

    # tags가 배열인지 확인
    if "tags" in front_matter and not isinstance(front_matter["tags"], list):
        issues.append("⚠️ tags should be a list")

    title = str(front_matter.get("title", "")).strip()
    if title:
        for pattern in GENERIC_TITLE_PATTERNS:
            if re.match(pattern, title):
                issues.append(f"⚠️ Generic title should be more specific: {title}")
                break

        issues.extend(check_title_truncation(title))

    return issues


# Korean particles/verb endings that indicate a truncated/incomplete phrase
# when they appear as a standalone final token of a title segment.
_TITLE_DANGLING_TOKEN_SET = {
    "를",
    "을",
    "의",
    "에",
    "에서",
    "으로",
    "로",
    "이",
    "가",
    "는",
    "은",
    "및",
    "또는",
    "그리고",
    "와",
    "과",
    "위해",
    "위한",
    "하는",
    "하기",
    "하여",
    "통해",
    "통한",
    "대한",
    "대해",
    "따라",
    "따른",
    "인해",
    "인한",
    "하지",
    "한",
    "된",
    "되는",
    "되며",
    "되지",
    "되고",
    "되자",
    "려는",
    "면서",
    "지만",
    "라는",
    "라고",
    "처럼",
}
_TITLE_DANGLING_ADVERBIAL_SUFFIX_RE = re.compile(r"(?:하게|가능케|도록|있게|없게)$")
# Trailing bare number/count that usually means the next noun got cut off.
# Compound Korean units (5천만 = 50 million) are matched greedily so the
# full unit is consumed rather than leaving "만" dangling at the end.
_TITLE_TRAILING_COUNT_RE = re.compile(
    r"(?:\d+(?:천만|백만|억|조|천|만|%|\s?[GMK]B))\s*[,]?\s*$"
)


def _is_high_quality_cover_svg(raw_svg: str) -> bool:
    """Return True when the SVG uses the richer legacy cover profile or
    the dashboard-style weekly digest cover."""
    markers = (
        "profile: high-quality-cover",
        "sceneGlow1",
        "sceneGlow2",
        "floatUp",
        "clipPath",
        # Dashboard-style threat signal map covers (weekly digest upgrade)
        "THREAT INTELLIGENCE",
        "SEVERITY DISTRIBUTION",
        "SEVERITY INDEX",
        "TECH SECURITY",
        # Single-topic deep-dive architecture covers
        "SINGLE-TOPIC DEEP DIVE",
        "<!-- Left Hero Panel -->",
    )
    return any(marker in raw_svg for marker in markers)


_STACKED_BANDS_BAND_RE = re.compile(r'id="band[A-C][A-Za-z0-9]+"')
_STACKED_BANDS_STREAK_RE = re.compile(r'id="streak[A-B][A-Za-z0-9]+"')


def _is_stacked_bands_cover_svg(raw_svg: str) -> bool:
    """Return True when the SVG uses the stacked-bands legacy cover profile.

    These SVGs (batch w8, digest AB1, etc.) have 42-61 text nodes — an
    intermediate tier between regular covers (~30 nodes) and the HQ dashboard
    covers (69-106 nodes). Detection requires BOTH band[A-C] AND streak[A-B]
    id patterns to avoid false-matching the L22 dashboard which uses
    id="bandA-L22" style suffixes.
    """
    return bool(
        _STACKED_BANDS_BAND_RE.search(raw_svg)
        and _STACKED_BANDS_STREAK_RE.search(raw_svg)
    )


def _is_rollup_cover_svg(raw_svg: str) -> bool:
    """Return True when the SVG uses the rollup-cover profile.

    Rollup covers (monthly_index + weekly_rollup) emit a hybrid layout:
    top-3 highlights strip + N-cell day strip + 4-card footer stats.
    Day strips of 7-11 cells × ~3 labels per cell + footer + highlights
    inflate text-node counts to 46-80, well above the 40-node default
    limit. Detection: `id="bgRoll..."` is the unambiguous marker emitted
    by `scripts/lib/svg_rollup_generator.py:render_rollup_svg`.
    """
    return 'id="bgRoll' in raw_svg


def check_title_truncation(title: str) -> List[str]:
    """Detect frontmatter titles that appear to have been truncated mid-phrase.

    Runs over each comma-separated segment of the title and flags:
    1. Segments ending in a Korean particle/verb ending (dangling suffix)
    2. Segments ending in a bare count/number (5천만, CVE-2024) without a noun
    3. Title with 4+ commas AND any short (< 4 char) segment (keyword soup)
    4. Title containing obvious sentence fragments like ", Google," or ", Windows,"
       where the segment has no verb/predicate
    """
    issues: List[str] = []
    if not title:
        return issues

    segments = [s.strip() for s in title.split(",")]
    for index, segment in enumerate(segments):
        if not segment or len(segment) < 3:
            continue
        normalized = segment.rstrip(" ,.")
        last_token = normalized.split()[-1] if normalized.split() else ""
        # An adverbial ending (하게/도록) closes a title on purpose ("…를 더
        # 안전하게"); it only signals a cut keyword when more keywords follow.
        is_final = index == len(segments) - 1
        if last_token in _TITLE_DANGLING_TOKEN_SET or (
            not is_final
            and len(last_token) >= 3
            and _TITLE_DANGLING_ADVERBIAL_SUFFIX_RE.search(last_token)
        ):
            issues.append(
                f'⚠️ Title segment ends in dangling Korean particle/ending: "{segment[-40:]}"'
            )
        elif _TITLE_TRAILING_COUNT_RE.search(segment) and not re.search(
            r"(달러|원|건|개의|명)\s*$", segment
        ):
            issues.append(
                f'⚠️ Title segment ends in bare count without noun: "{segment[-40:]}"'
            )

    if len(segments) >= 5:
        short_segments = [s for s in segments if 0 < len(s) < 4]
        if short_segments:
            issues.append(
                f"⚠️ Title looks like keyword soup ({len(segments)} segments, "
                f"{len(short_segments)} short): {title[:80]}"
            )

    return issues


def check_dummy_links(content: str) -> List[str]:
    """더미 링크 확인"""
    issues = []

    # 더미 링크 패턴. 마지막 항목은 마크다운 링크의 '대상'에만 적용한다:
    # 산문에 등장하는 단어(예: Lorem Ipsum Loader를 설명하는 "더미 텍스트")는
    # 링크가 아니므로 플래그하지 않는다. 2026-07-31 코퍼스 실측 — bare-word
    # 패턴의 유일한 매치가 그 오탐 1건이었고, 링크 대상 매치는 0건이었다.
    dummy_patterns = [
        r"github\.com/example(?:/[^\s\)]*)?",
        r"https?://[^\s\)]*(?:dummy|placeholder)[^\s\)]*",
        r"\]\([^)]*(?:더미|dummy|placeholder)[^)]*\)",
    ]

    for pattern in dummy_patterns:
        matches = re.finditer(pattern, content, re.IGNORECASE)
        for match in matches:
            line_num = content[: match.start()].count("\n") + 1
            issues.append(f"⚠️ Possible dummy link at line {line_num}: {match.group()}")

    return issues


def check_image_paths(content: str) -> List[str]:
    """이미지 경로 확인"""
    issues = []

    # 마크다운 이미지 패턴
    md_image_pattern = r"!\[.*?\]\(([^)]+)\)"
    # HTML img 태그 패턴
    html_image_pattern = r'<img[^>]+src=["\']([^"\']+)["\']'

    for pattern in [md_image_pattern, html_image_pattern]:
        matches = re.finditer(pattern, content)
        for match in matches:
            image_path = match.group(1)
            # 한글 문자 확인
            if re.search(r"[가-힣]", image_path):
                line_num = content[: match.start()].count("\n") + 1
                issues.append(
                    f"⚠️ Image path contains Korean at line {line_num}: {image_path}"
                )

    return issues


def check_long_code_blocks(content: str) -> List[str]:
    """긴 코드 블록 확인 (30줄 이상 또는 1000자 이상)"""
    issues = []

    code_block_pattern = r"```(\w+)?\n(.*?)```"
    matches = re.finditer(code_block_pattern, content, re.DOTALL)

    for match in matches:
        # Skip code blocks inside HTML comments
        last_comment_open = content.rfind("<!--", 0, match.start())
        last_comment_close = content.rfind("-->", 0, match.start())
        if last_comment_open > last_comment_close:
            comment_end = content.find("-->", match.end())
            if comment_end != -1:
                continue

        # Skip code blocks inside <details> (already collapsed)
        last_details_open = content.rfind("<details>", 0, match.start())
        last_details_close = content.rfind("</details>", 0, match.start())
        if last_details_open > last_details_close:
            continue

        code = match.group(2)
        lines = code.count("\n")
        length = len(code)

        if lines >= 30 or length >= 1000:
            line_num = content[: match.start()].count("\n") + 1
            issues.append(
                f"💡 Long code block at line {line_num} ({lines} lines, {length} chars) - consider replacing with link"
            )

    return issues


def check_ai_summary_card(content: str) -> List[str]:
    """AI 요약 카드 확인"""
    issues = []

    if "ai-summary-card" not in content.lower():
        issues.append("⚠️ AI summary card not found")

    return issues


def check_image_exists(image_path: str) -> Tuple[bool, Optional[Path]]:
    """이미지 파일 존재 여부 확인 (공용 `image_utils` 래퍼)."""
    return _image_utils.check_image_exists(
        image_path,
        project_root=PROJECT_ROOT,
        images_dir=IMAGES_DIR,
    )


def check_image_files(file_path: Path, front_matter: dict[str, object]) -> list[str]:
    """이미지 파일 존재 여부 확인"""
    issues = []

    # Front matter의 메인 이미지 확인
    if "image" in front_matter:
        image_path = str(front_matter["image"])
        exists, _ = check_image_exists(image_path)
        if not exists:
            issues.append(f"❌ Main image file not found: {image_path}")

    # 본문의 이미지 확인
    content = file_path.read_text(encoding="utf-8")
    image_patterns = [
        r"!\[.*?\]\(([^)]+)\)",  # 마크다운 이미지
        r'<img[^>]+src=["\']([^"\']+)["\']',  # HTML img 태그
    ]

    for pattern in image_patterns:
        matches = re.finditer(pattern, content)
        for match in matches:
            image_path = match.group(1)
            if "/assets/images/" in image_path or image_path.startswith(
                "/assets/images/"
            ):
                exists, _ = check_image_exists(image_path)
                if not exists:
                    line_num = content[: match.start()].count("\n") + 1
                    issues.append(
                        f"❌ Image file not found at line {line_num}: {image_path}"
                    )

    return issues


def check_svg_text_density(front_matter: dict[str, object]) -> list[str]:
    issues: list[str] = []
    image_path = str(front_matter.get("image", ""))
    if not image_path.endswith(".svg"):
        return issues

    exists, image_file = check_image_exists(image_path)
    if not exists or image_file is None:
        return issues

    try:
        raw_svg = image_file.read_text(encoding="utf-8")
        root = ET.fromstring(raw_svg)
    except ET.ParseError:
        return [f"⚠️ Invalid SVG XML: {image_path}"]

    is_hq_cover = _is_high_quality_cover_svg(raw_svg)
    is_stacked_bands = not is_hq_cover and _is_stacked_bands_cover_svg(raw_svg)
    is_rollup = (
        not is_hq_cover and not is_stacked_bands and _is_rollup_cover_svg(raw_svg)
    )
    # HQ dashboard covers (threat signal map style) are deliberately
    # information-dense — stats labels, data viz annotations, terminal
    # snippets. Observed distribution on 2026-03/04 weekly digests:
    # 69-106 text nodes, 815-1588 chars. Thresholds calibrated ~10% above
    # the natural max so true outliers (e.g., auto-generation bugs that
    # produce >150 nodes) still trip the guard.
    #
    # Stacked-bands covers (w8 batch, AB1 digest variants) are an intermediate
    # tier: 42-61 text nodes, up to ~1200 chars. Limits set ~25% above the
    # observed max (75 nodes / 1300 chars) to catch genuine runaway generation
    # while silencing these intentional false positives.
    #
    # Rollup covers (monthly_index + weekly_rollup) bundle top-3 highlights +
    # N-cell day strip (7-11 cells × ~3 labels) + 4-card footer. Observed
    # range: 46-80 text nodes, ~1200-1900 chars. Limit set ~25% above the
    # observed max (100 nodes / 2400 chars).
    if is_hq_cover:
        text_node_limit = 115
        total_char_limit = 1700
    elif is_stacked_bands:
        text_node_limit = 75
        total_char_limit = 1300
    elif is_rollup:
        text_node_limit = 100
        total_char_limit = 2400
    else:
        text_node_limit = 40
        total_char_limit = 800

    text_nodes = [
        " ".join((node.itertext())).strip()
        for node in root.iter()
        if node.tag.endswith("text")
    ]
    text_nodes = [text for text in text_nodes if text]
    total_chars = sum(len(text) for text in text_nodes)

    if len(text_nodes) > text_node_limit:
        issues.append(
            f"⚠️ SVG text too dense ({len(text_nodes)} text nodes): {image_path}"
        )
    if total_chars > total_char_limit:
        issues.append(
            f"⚠️ SVG contains too much text ({total_chars} chars): {image_path}"
        )

    noisy_markers = [
        "weekly digest",
        "news collected",
        "security",
        "cloud",
        "devops",
        "ai/ml",
        "blockchain",
    ]
    repeated_labels = sum(
        1
        for text in text_nodes
        if text.strip().lower() in noisy_markers
        or text.strip().lower().endswith(" news")
    )
    if repeated_labels >= 5:
        issues.append(
            f"⚠️ SVG relies on repeated label text instead of a single concept: {image_path}"
        )

    # Spec-rendered covers (HQ dashboard, stacked-bands L22, rollup) use the
    # _fit_band_text budget which intentionally truncates with "..." when
    # the YAML spec strings exceed per-font-size character caps. The
    # render-time drift gate already enforces spec <-> SVG consistency, so
    # treating these intentional ellipses as "truncated" produces false
    # positives. Only flag truncation for non-spec covers.
    truncated = (
        []
        if (is_hq_cover or is_stacked_bands or is_rollup)
        else [t for t in text_nodes if t.endswith("...") or t.endswith("\u2026")]
    )
    if truncated:
        issues.append(
            f"⚠️ SVG contains truncated text: {truncated[0][:50]}... in {image_path}"
        )

    return issues


def check_news_card_severity(content: str) -> List[str]:
    """Check that all news-card includes have an explicit severity parameter."""
    issues = []
    # Find all news-card include blocks
    pattern = re.compile(
        r"\{%-?\s*include\s+news-card\.html\b(.*?)%\}",
        re.DOTALL,
    )
    for i, match in enumerate(pattern.finditer(content), 1):
        block = match.group(1)
        if "severity=" not in block:
            # Try to extract title for better reporting
            title_match = re.search(r'title="([^"]{0,60})', block)
            title_hint = title_match.group(1) if title_match else f"card #{i}"
            issues.append(f'⚠️ News card missing severity: "{title_hint}..."')
    return issues


def check_table_cell_truncation(content: str) -> List[str]:
    """마크다운 테이블 셀이 문장 중간에 잘린 패턴 감지 (양성 지표 기반)"""
    issues = []

    # --- 양성 잘림 지표 (positive truncation indicators) ---
    # 1. 쉼표 뒤 바로 끝나는 셀
    trailing_comma_pattern = re.compile(r",\s*$")
    # 2. 영문 관사/전치사로 끝나는 셀 (Q&A 등 약어 제외)
    dangling_english_pattern = re.compile(
        r"(?<![&/])\b(?:the|a|an|in|of|for|to|with|and|or)\s*$", re.IGNORECASE
    )
    # 3. 한국어 접속사/복합 조사로 끝나는 셀 (단일 글자 조사 제외 - 오탐 방지)
    dangling_korean_pattern = re.compile(
        r"(?:\s(?:및|또는|그리고|하지만|그래서|따라서|때문에))\s*$"
    )
    # 4. 좌측 잘림: 소문자 영문으로 시작하되 알려진 기술 용어 제외
    _LOWERCASE_TECH_TERMS = {
        "eSIM",
        "iOS",
        "iPad",
        "iPhone",
        "iCloud",
        "iMac",
        "iTerm",
        "macOS",
        "npm",
        "nmap",
        "kubectl",
        "git",
        "curl",
        "wget",
        "sudo",
        "ssh",
        "http",
        "https",
        "localhost",
        "terraform",
        "ansible",
        "docker",
        "podman",
        "systemd",
        "rsync",
        "cron",
        "chmod",
        "chown",
        "grep",
        "sed",
        "awk",
        "jq",
        "yq",
    }

    for line_num, line in enumerate(content.split("\n"), 1):
        stripped = line.strip()
        if not stripped.startswith("|") or not stripped.endswith("|"):
            continue
        if re.match(r"^\|[\s\-:]+\|[\s\-:|]*$", stripped):
            continue

        cells = stripped[1:-1].split("|")
        for cell in cells:
            cell_stripped = cell.strip()
            if not cell_stripped or len(cell_stripped) <= 5:
                continue

            if trailing_comma_pattern.search(cell_stripped):
                snippet = (
                    cell_stripped[-40:] if len(cell_stripped) > 40 else cell_stripped
                )
                issues.append(
                    f'WARNING: line {line_num} - 테이블 셀이 문장 중간에 잘림: "{snippet}"'
                )
            elif dangling_english_pattern.search(cell_stripped):
                snippet = (
                    cell_stripped[-40:] if len(cell_stripped) > 40 else cell_stripped
                )
                issues.append(
                    f'WARNING: line {line_num} - 테이블 셀이 문장 중간에 잘림: "{snippet}"'
                )
            elif (
                dangling_korean_pattern.search(cell_stripped)
                and len(cell_stripped) > 10
            ):
                snippet = (
                    cell_stripped[-40:] if len(cell_stripped) > 40 else cell_stripped
                )
                issues.append(
                    f'WARNING: line {line_num} - 테이블 셀이 조사/접속사로 끝남: "{snippet}"'
                )
            elif cell_stripped[0].islower() and not cell_stripped.startswith("http"):
                # Skip code/config patterns that legitimately start lowercase
                if (
                    "`" in cell_stripped  # code snippets with backticks
                    or "\\" in cell_stripped  # escaped quotes/code patterns
                    or "="
                    in cell_stripped.split()[0]  # key=value config (p=quarantine)
                    or "[.]" in cell_stripped  # defanged domains (evil[.]com)
                    or re.match(r"^[a-z]+\(", cell_stripped)  # function calls
                ):
                    continue
                raw_first = (
                    cell_stripped.split()[0].rstrip(",:;\"'")
                    if cell_stripped.split()
                    else ""
                )
                first_word = re.split(r"[,/;:\-]", raw_first)[0]
                if (
                    len(first_word) >= 2
                    and first_word not in _LOWERCASE_TECH_TERMS
                    and not re.match(
                        r"^[a-z][\w\-.:/]+$", raw_first
                    )  # skip identifiers/paths
                    and not re.match(r"^[a-z]+[A-Z]", raw_first)  # skip camelCase
                ):
                    snippet = (
                        cell_stripped[:40] if len(cell_stripped) > 40 else cell_stripped
                    )
                    issues.append(
                        f'WARNING: line {line_num} - 테이블 셀이 좌측에서 잘림: "{snippet}"'
                    )

    return issues


def check_practical_points_uniqueness(
    content: str, post_date: Optional[datetime.date] = None
) -> List[str]:
    """Detect regressions in the per-item uniqueness of '실무 적용 포인트' sections.

    The generator in ``scripts/news/content_generator.py`` is expected to
    diversify every news-driven practical-point section via
    ``_contextualize_practical_points``:

    * the first bullet receives a ``[topic-label]`` prefix derived from the
      news item's Korean display title, and
    * a 4th uniqueness bullet drawn from ``_UNIQUE_ITEM_BULLET_TEMPLATES``
      is appended, referencing the item's specific topic phrase.

    This checker fires when a post contains two or more practical-point
    sections and **none** of them show either marker — a strong signal
    that the uniqueness pipeline regressed (contextualize bypassed, pool
    emptied, or the hash seed went blank) and every news block is rendering
    the same three fallback bullets.

    Single-section posts are ignored because they cannot be distinguished
    from intentional ``None``-item fallbacks, which legitimately render
    three bullets without a label.
    """
    # Skip check for posts predating the fix commit (8785868f, 2026-04-17).
    # Those posts cannot be regenerated (source news metadata lost).
    if post_date is not None and post_date < _UNIQUENESS_CUTOFF:
        return []

    issues: List[str] = []

    sections: List[List[str]] = []
    current_section: List[str] = []
    in_section = False

    def _flush() -> None:
        if current_section:
            sections.append(list(current_section))
            current_section.clear()

    for line in content.split("\n"):
        stripped = line.strip()
        if "실무 적용 포인트" in stripped or "실무 포인트" in stripped:
            _flush()
            in_section = True
            continue
        if in_section and (
            stripped.startswith("#")
            or stripped.startswith("---")
            or (stripped.startswith("{%") and "include" in stripped)
        ):
            _flush()
            in_section = False
        if in_section and stripped.startswith("- "):
            current_section.append(stripped[2:].strip())
    _flush()

    if len(sections) < 2:
        return issues

    label_pattern = re.compile(r"^\[[^\]]+\]")
    missing = 0
    for bullets in sections:
        has_label = any(label_pattern.match(b) for b in bullets)
        has_fourth = len(bullets) >= 4
        if not (has_label or has_fourth):
            missing += 1

    if missing == len(sections):
        issues.append(
            f"⚠️ 실무 포인트 uniqueness 누락 ({len(sections)}개 섹션 모두): "
            "[topic-label] 프리픽스도, 4번째 고유 bullet도 없음 — "
            "`_contextualize_practical_points` 회귀 의심"
        )

    return issues


def check_duplicate_practical_points(content: str) -> List[str]:
    """Check for duplicate '실무 적용 포인트' bullet points within a single post.

    Flags two separate quality issues:

    * **Individual bullet repetition** — the same exact bullet line appearing
      2+ times across all "실무 적용 포인트" sections (copy-pasted generic
      template that should be replaced with context-specific content).
    * **Whole-block duplication** — an entire 3-bullet block appearing twice
      or more identically, which indicates the generator fell through to the
      fallback branch without randomization.
    """
    issues = []
    from collections import Counter

    # --- Pass 1: collect individual bullets and whole blocks ---
    bullets: List[str] = []
    blocks: List[tuple[str, ...]] = []
    current_block: List[str] = []
    in_section = False

    def _flush_block() -> None:
        if current_block:
            blocks.append(tuple(current_block))
            current_block.clear()

    for line in content.split("\n"):
        stripped = line.strip()
        if "실무 적용 포인트" in stripped or "실무 포인트" in stripped:
            _flush_block()
            in_section = True
            continue
        if in_section and (
            stripped.startswith("#")
            or stripped.startswith("---")
            or (stripped.startswith("{%") and "include" in stripped)
        ):
            _flush_block()
            in_section = False
        if in_section and stripped.startswith("- "):
            text = stripped[2:].strip()
            bullets.append(text)
            current_block.append(text)
    _flush_block()

    # Individual bullet repetition — threshold lowered from 3 to 2 so that
    # the generator's fallback branch produces an error on its very first
    # duplicate instead of waiting for three.
    bullet_counts = Counter(bullets)
    for text, count in bullet_counts.most_common():
        if count >= 2:
            issues.append(f'⚠️ 실무 포인트 반복 {count}회: "{text[:50]}..."')

    # Whole-block duplication — any exact-match 3-bullet block reused
    block_counts = Counter(blocks)
    for block, count in block_counts.most_common():
        if count >= 2 and len(block) >= 2:
            preview = " / ".join(b[:30] for b in block[:2])
            issues.append(
                f"⚠️ 실무 포인트 블록 중복 {count}회 ({len(block)} bullets): {preview}..."
            )

    return issues


_PRACTICAL_HEADER = "#### 실무 적용 포인트"


def _practical_blocks(lines: List[str]):
    """Yield (start, end_exclusive, bullet_tuple) for each practical-point block.

    A block = the header line, the blank line(s) right after it, the run of
    consecutive ``- `` bullets, and one absorbed trailing blank. Mirrors the
    parsing in :func:`check_duplicate_practical_points` so detect/fix agree.
    """
    i, n = 0, len(lines)
    while i < n:
        if lines[i].strip() == _PRACTICAL_HEADER:
            j = i + 1
            while j < n and lines[j].strip() == "":
                j += 1
            bullets = []
            while j < n and lines[j].lstrip().startswith("- "):
                bullets.append(lines[j].strip())
                j += 1
            end = j + 1 if (j < n and lines[j].strip() == "") else j
            yield (i, end, tuple(bullets))
            i = end
        else:
            i += 1


def fix_duplicate_practical_points(content: str, overlap: int = 2):
    """Remove redundant '실무 적용 포인트' blocks, returning (new_content, removed).

    A block is removed when its full bullet set already appeared (exact
    duplicate) OR it shares >= ``overlap`` bullets with bullets seen in earlier
    blocks (the _pick_variant collision repeats the same advice bullets across
    two news items even when their context/impact bullets differ). The first
    occurrence is always kept; everything else is untouched.
    """
    lines = content.split("\n")
    seen_blocks: set = set()
    seen_bullets: set = set()
    drop: set = set()
    removed = 0
    for start, end, key in _practical_blocks(lines):
        if not key:
            continue
        bset = set(key)
        if key in seen_blocks or len(bset & seen_bullets) >= overlap:
            drop.update(range(start, end))
            removed += 1
        else:
            seen_blocks.add(key)
            seen_bullets |= bset
    if not drop:
        return content, 0
    return "\n".join(ln for idx, ln in enumerate(lines) if idx not in drop), removed


def _is_blocking(issue: str) -> bool:
    """True for the ``❌`` class only.

    ``❌`` is objective — a file is absent, a required field is missing. ``⚠️``
    is ~22 heuristics (title shape, SVG text density, dummy-link guesses) and
    ``💡`` is advice. Only the first kind is safe to fail a publish on: this
    script gates the cron's digest of the day, and the repo has already lost
    publish days (2026-09-05, 09-06) to gates that blocked more than they could
    repair. To make a warning blocking, promote that specific check to ``❌``.
    """
    return issue.lstrip().startswith("❌")


def main() -> int:
    """메인 함수. Returns the process exit code (0 = no blocking issue).

    Used to be a bare ``main()`` with no return, called as ``main()`` rather
    than ``sys.exit(main())`` — so the script exited 0 with any number of
    issues, including a nonexistent input file. Three callers read that exit
    code, one of them being the publish path's "Validate new post" step in
    ai-blogwatcher.yml, which therefore gated nothing.
    """
    parser = argparse.ArgumentParser(
        description="통합 포스팅 검증 스크립트",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
예시:
  # 모든 포스팅 검증
  python3 scripts/check_posts.py
  
  # 상세 리포트만 (요약 제외)
  python3 scripts/check_posts.py --detailed-only
  
  # 특정 파일만 검증
  python3 scripts/check_posts.py _posts/2025-01-01-example.md

  # 중복 '실무 적용 포인트' 블록 자동 제거 후 검증
  python3 scripts/check_posts.py --fix
        """,
    )

    parser.add_argument(
        "--detailed-only", action="store_true", help="상세 리포트만 출력 (요약 제외)"
    )
    parser.add_argument(
        "--changed",
        action="store_true",
        help="Git 기준 변경된 포스트(_posts/*.md)만 검증",
    )
    parser.add_argument(
        "--fix",
        action="store_true",
        help="자동 수정 가능한 이슈 수정 (중복 '실무 적용 포인트' 블록 제거)",
    )
    parser.add_argument(
        "--staged",
        action="store_true",
        help="Git staged(_posts/*.md)만 대상. --fix와 함께 쓰면 수정 후 자동 re-stage",
    )
    parser.add_argument("file", nargs="?", help="검증할 특정 파일 (선택사항)")

    args = parser.parse_args()

    if not POSTS_DIR.exists():
        print(f"❌ Posts directory not found: {POSTS_DIR}")
        return 1

    def _resolve_changed_posts() -> list[Path]:
        changed: set[str] = set()
        # PR environment: compare against origin/main
        # Local: compare HEAD for staged/unstaged changes
        commands = [
            ["git", "diff", "--name-only", "origin/main...HEAD", "--", "_posts/*.md"],
            ["git", "diff", "--name-only", "HEAD", "--", "_posts/*.md"],
            ["git", "ls-files", "--others", "--exclude-standard", "--", "_posts/*.md"],
        ]

        for command in commands:
            try:
                result = subprocess.run(
                    command,
                    cwd=PROJECT_ROOT,
                    check=False,
                    capture_output=True,
                    text=True,
                )
            except OSError:
                continue

            if result.returncode != 0:
                continue

            for line in result.stdout.splitlines():
                entry = line.strip()
                if entry.endswith(".md") and entry.startswith("_posts/"):
                    changed.add(entry)

        return [PROJECT_ROOT / rel for rel in sorted(changed)]

    def _resolve_staged_posts() -> list[Path]:
        """Posts staged for commit (git diff --cached, added/copied/modified)."""
        try:
            result = subprocess.run(
                [
                    "git",
                    "diff",
                    "--cached",
                    "--name-only",
                    "--diff-filter=ACM",
                    "--",
                    "_posts/*.md",
                ],
                cwd=PROJECT_ROOT,
                check=False,
                capture_output=True,
                text=True,
            )
        except OSError:
            return []
        out = []
        for line in result.stdout.splitlines():
            rel = line.strip()
            if rel.endswith(".md") and rel.startswith("_posts/"):
                out.append(PROJECT_ROOT / rel)
        return out

    def _has_unstaged_changes(path: Path) -> bool:
        """True if the working tree differs from the index for ``path`` — auto-
        fixing would otherwise sweep those un-reviewed hunks into the commit."""
        rel = str(path.relative_to(PROJECT_ROOT)) if path.is_absolute() else str(path)
        result = subprocess.run(
            ["git", "diff", "--quiet", "--", rel],
            cwd=PROJECT_ROOT,
            check=False,
        )
        return result.returncode != 0

    def _git_add(path: Path) -> None:
        rel = str(path.relative_to(PROJECT_ROOT)) if path.is_absolute() else str(path)
        subprocess.run(["git", "add", "--", rel], cwd=PROJECT_ROOT, check=False)

    # 파일 목록
    if args.file:
        post_files = [Path(args.file)]
        if not post_files[0].is_absolute():
            post_files[0] = PROJECT_ROOT / post_files[0]
    elif args.staged:
        post_files = _resolve_staged_posts()
    elif args.changed:
        post_files = _resolve_changed_posts()
    else:
        post_files = sorted(POSTS_DIR.glob("*.md"))
        # Skip AGENTS.md (deepinit hierarchical AI guide, not a blog post)
        post_files = [p for p in post_files if p.name != "AGENTS.md"]

    # Focused auto-fix fast path (pre-commit hook): dedup staged posts and
    # re-stage, without running the full audit (other gates cover that).
    if args.fix and args.staged:
        fixed_total = 0
        for post_file in post_files:
            if not post_file.exists():
                continue
            if _has_unstaged_changes(post_file):
                print(f"  ⏭️  skip auto-fix (has unstaged changes): {post_file.name}")
                continue
            new_content, removed = fix_duplicate_practical_points(
                post_file.read_text(encoding="utf-8")
            )
            if removed:
                post_file.write_text(new_content, encoding="utf-8")
                _git_add(post_file)
                fixed_total += removed
                print(f"  🔧 {post_file.name}: removed {removed} block(s) (re-staged)")
        print(
            f"Auto-fixed {fixed_total} duplicate practical-point block(s) "
            f"in {len(post_files)} staged post(s)."
        )
        return

    if not args.detailed_only:
        print(f"📝 Found {len(post_files)} post files\n")

    all_issues = {}
    total_issues = 0
    total_fixed = 0

    # A path the caller named explicitly that does not resolve is an error, not
    # a warning: the workflow passes "$POST_FILE", and a rename, a bad glob or
    # an empty variable used to print this line and exit 0 — the gate passing
    # having inspected zero files. Left as a warning for --staged/--changed,
    # where a legitimately deleted post shows up in the diff.
    missing_named = False
    for post_file in post_files:
        if not post_file.exists():
            print(f"⚠️  File not found: {post_file}")
            if args.file:
                missing_named = True
            continue

        if not args.detailed_only:
            print(f"Checking: {post_file.name}")

        issues = []
        content = post_file.read_text(encoding="utf-8")

        # --fix: remove redundant '실무 적용 포인트' blocks BEFORE checking so
        # the post is written clean and the subsequent checks see fixed content.
        if args.fix:
            # In --staged mode, skip any post that also has UNSTAGED edits — auto-
            # fixing + re-staging would otherwise sweep un-reviewed hunks into the
            # commit. Such posts are reported (not silently passed).
            if args.staged and _has_unstaged_changes(post_file):
                print(f"  ⏭️  skip auto-fix (has unstaged changes): {post_file.name}")
            else:
                fixed_content, removed = fix_duplicate_practical_points(content)
                if removed:
                    post_file.write_text(fixed_content, encoding="utf-8")
                    content = fixed_content
                    total_fixed += removed
                    if args.staged:
                        _git_add(post_file)  # re-stage the cleaned content
                    if not args.detailed_only:
                        restaged = " (re-staged)" if args.staged else ""
                        print(
                            f"  🔧 fixed: removed {removed} duplicate practical-point block(s){restaged}"
                        )

        front_matter, _ = extract_front_matter(content)

        # Front matter 검증
        issues.extend(check_front_matter(post_file))

        # 이미지 파일 존재 여부 확인
        issues.extend(check_image_files(post_file, front_matter))

        issues.extend(check_svg_text_density(front_matter))

        # 더미 링크 확인
        issues.extend(check_dummy_links(content))

        # 이미지 경로 확인
        issues.extend(check_image_paths(content))

        # 긴 코드 블록 확인
        issues.extend(check_long_code_blocks(content))

        # AI 요약 카드 확인
        issues.extend(check_ai_summary_card(content))

        # 뉴스 카드 severity 확인
        issues.extend(check_news_card_severity(content))

        # 실무 포인트 반복 감지
        issues.extend(check_duplicate_practical_points(content))

        # 실무 포인트 uniqueness 회귀 감지 (feat: 뉴스별 고유 실무 포인트)
        _date_match = re.match(r"(\d{4})-(\d{2})-(\d{2})", post_file.name)
        _post_date = (
            datetime.date(
                int(_date_match.group(1)),
                int(_date_match.group(2)),
                int(_date_match.group(3)),
            )
            if _date_match
            else None
        )
        issues.extend(check_practical_points_uniqueness(content, _post_date))

        # 테이블 셀 잘림 감지
        issues.extend(check_table_cell_truncation(content))

        if issues:
            all_issues[post_file.name] = issues
            total_issues += len(issues)
            if not args.detailed_only:
                print(f"  Found {len(issues)} issues")
        else:
            if not args.detailed_only:
                print("  ✅ No issues found")

    if not args.detailed_only:
        print(f"\n{'=' * 60}")
        print(f"Summary: {total_issues} total issues found in {len(all_issues)} files")
        if args.fix:
            print(f"Auto-fixed: {total_fixed} duplicate practical-point block(s)")
        print(f"{'=' * 60}\n")

    # 상세 리포트
    if all_issues:
        print("Detailed Report:\n")
        for filename, issues in all_issues.items():
            print(f"\n📄 {filename}:")
            for issue in issues:
                print(f"  {issue}")
    elif args.detailed_only:
        print("✅ No issues found in all posts!")

    blocking = {
        name: [i for i in issues if _is_blocking(i)]
        for name, issues in all_issues.items()
    }
    blocking = {name: found for name, found in blocking.items() if found}
    if blocking:
        total = sum(len(v) for v in blocking.values())
        print(
            f"\n❌ {total} blocking issue(s) in {len(blocking)} file(s). "
            "Warnings (⚠️) and advisories (💡) do not fail this check."
        )
        return 1
    if missing_named:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
