"""Read-only summary checks for one generated digest, without printing its text."""

import re
import sys
from pathlib import Path

import yaml

from scripts.digest_quality_report import check_file

# A whole number: 42,000 / 1,234,567 / 15. A comma joins groups only before
# exactly three digits; "429,5분" is two tokens.
_KEYWORD_COMMA_RE = re.compile(r",(?!\d{3}(?!\d))")
_NUMBER_RE = re.compile(r"(?<![\d,])\d{1,3}(?:,\d{3})+(?!\d)|(?<![\d,])\d+")
_PUNCT = ",.:;()[]\"'‘’“”"


def _numbers(text: str) -> set[str]:
    return set(_NUMBER_RE.findall(_KEYWORD_COMMA_RE.sub(" ", text or "")))


def _words_before(text: str, number: str) -> set[str]:
    """Words directly before each occurrence of number ("" at a phrase start)."""
    pattern = rf"(\S*)\s*(?<![\d,]){re.escape(number)}(?!\d)"
    return {m.group(1).strip(_PUNCT) for m in re.finditer(pattern, text)}


def metadata_number_cuts(fields: dict) -> list[str]:
    """Names of description/image_alt fields that keep only the head of a count.

    The 2026-12-27 digest shipped "약 42," and "약 42와" for 42,000. A field is
    flagged when the excerpt or a highlight title has a grouped count, the field
    lacks it, and the field has its first group followed by a cut marker
    (a keyword comma, 와/과, " 등" or the end) in the same spot: after the same
    word as in the source, at a phrase start, or right before the remaining
    digits ("24, 650"). Measured on 321 digests: 7 real cuts, 0 false hits.
    """
    parts = [fields.get("excerpt") or ""]
    card = fields.get("summary_card")
    if isinstance(card, dict):
        for item in card.get("highlights") or []:
            if isinstance(item, dict):
                parts.append(str(item.get("title") or ""))
    source = " ".join(str(p) for p in parts)
    grouped = sorted(n for n in _numbers(source) if "," in n)
    cut = []
    for name in ("description", "image_alt"):
        value = fields.get(name)
        if not isinstance(value, str):
            continue
        for number in grouped:
            if number in value:
                continue
            head, rest = number.split(",", 1)
            before = _words_before(source, number)
            marker = rf"(\S*)\s*(?<![\d,.]){head}(?=,(?!\d{{3}}(?!\d))|와|과| 등|$)"
            if any(
                m.group(1).strip(_PUNCT) in before
                or "" in before
                or re.match(rf",\s*{rest.split(',', 1)[0]}", value[m.end() :])
                for m in re.finditer(marker, value)
            ):
                cut.append(name)
                break
    return cut


def check_summary(post: Path) -> list[str]:
    """Report cut indicators on the actual excerpt and unhealed summary cells."""
    content = post.read_text(encoding="utf-8")
    match = re.match(r"^---\n(.*?)\n---(?:\n|$)", content, re.S)
    if not match:
        raise ValueError("missing front matter")
    try:
        fields = yaml.safe_load(match[1])
    except yaml.YAMLError:
        raise ValueError("invalid front matter") from None
    value = fields.get("excerpt") if isinstance(fields, dict) else None
    if not isinstance(value, str) or not value.strip():
        raise ValueError("missing excerpt")

    flags = []
    text = value.strip()
    # Length alone is not a cut. A complete sentence can land on the limit.
    if text.endswith(("...", "…")) and not text.removesuffix("...").removesuffix(
        "…"
    ).rstrip().endswith((".", "!", "?")):
        flags.append("excerpt_cut")
    elif len(text) in (150, 200) and not text.endswith(
        (".", "!", "?", "…", "”", "’", '"', ")")
    ):
        flags.append("excerpt_boundary")
    flags.extend(f"metadata_number_cut:{name}" for name in metadata_number_cuts(fields))
    for item in check_file(post):
        if item.startswith("L"):
            code = item.partition(":")[0].split()[-1]
            if code in {"TRUNCATED", "MID-WORD", "INCOMPLETE_HIGHLIGHT"}:
                flags.append(code)
    return flags


def main(post: Path) -> int:
    """Keep ambiguous excerpt boundaries advisory. Fail closed on broken input."""
    try:
        flags = check_summary(post)
    except (ValueError, OSError):
        print("::error::Cannot validate digest front matter or excerpt.")
        return 2
    for flag in sorted(set(flags)):
        if flag.startswith("excerpt_"):
            print(f"::warning::Review possible summary cut ({flag}).")
        elif flag.startswith("metadata_number_cut:"):
            field = flag.partition(":")[2]
            print(f"::error::{field} keeps only part of a count from the excerpt.")
        else:
            print(f"::error::Unresolved summary truncation ({flag}).")
    return int(any(not flag.startswith("excerpt_") for flag in flags))


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1])))
