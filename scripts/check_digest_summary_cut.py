"""Read-only summary checks for one generated digest, without printing its text."""

import re
import sys
from pathlib import Path

import yaml

from scripts.digest_quality_report import check_file

# A whole number: 42,000 / 1,234,567 / 15. A comma joins groups only before
# exactly three digits; "429,5분" is two tokens.
# A comma between a digit and exactly three digits groups a number (42,000);
# any other comma separates keywords ("키워드,429건", "429,5분").
_KEYWORD_COMMA_RE = re.compile(r"(?<!\d),|,(?!\d{3}(?!\d))")
_NUMBER_RE = re.compile(r"(?<![\d,])\d{1,3}(?:,\d{3})+(?!\d)|(?<![\d,])\d+")
_PUNCT = ",.:;()[]\"'‘’“”"
# What follows a count head when the generator cut it: a keyword comma, a
# joining particle, a list ending, the alt-text suffix, or the field end.
_CUT_MARKER = r"(?=,(?!\d{3}(?!\d))|와|과| 등| 관련|$)"


def _numbers(text: str) -> set[str]:
    return set(_NUMBER_RE.findall(_KEYWORD_COMMA_RE.sub(" ", text or "")))


def _words_before(text: str, number: str) -> set[str]:
    """Non-empty words directly before each occurrence of number in text."""
    pattern = rf"(\S+)\s+(?<![\d,]){re.escape(number)}(?!\d)"
    return {w for m in re.finditer(pattern, text) if (w := m.group(1).strip(_PUNCT))}


def _bare_head_item(value: str, head: str, source_words: set[str]) -> bool:
    """True when head is a whole keyword item right after an item from the source.

    "FakeGit, 7, WebDAV" for 7,600. The item before must come from the source
    and not end in a digit, so version lists ("Windows 10, 11") stay clean. A
    head in the first item has no such evidence and is left alone.
    """
    items = [item.strip() for item in _KEYWORD_COMMA_RE.split(value)]
    return any(
        item == head
        and previous
        and not previous[-1].isdigit()
        and {w.strip(_PUNCT) for w in previous.split()} <= source_words
        for previous, item in zip(items, items[1:])
    )


def metadata_number_cuts(fields: dict) -> list[str]:
    """Names of description/image_alt fields that keep only the head of a count.

    The 2026-12-27 digest shipped "약 42," and "약 42와" for 42,000. A field is
    flagged when a source (the excerpt or one highlight title) has a grouped
    count, the field lacks that whole number, and the field has its first group
    followed by a cut marker, and one of: the same word before it as in that
    source, the remaining digits after it ("24, 650"), or nothing else in its
    keyword item (see _bare_head_item).
    """
    sources = [str(fields.get("excerpt") or "")]
    card = fields.get("summary_card")
    if isinstance(card, dict):
        for item in card.get("highlights") or []:
            if isinstance(item, dict):
                sources.append(str(item.get("title") or ""))
    grouped = {}
    for source in sources:
        words = {w.strip(_PUNCT) for w in source.split()}
        for number in _numbers(source):
            if "," in number:
                before, contexts = grouped.setdefault(number, (set(), []))
                before.update(_words_before(source, number))
                contexts.append(words)
    cut = []
    for name in ("description", "image_alt"):
        value = fields.get(name)
        if not isinstance(value, str):
            continue
        have = _numbers(value)
        for number, (before, contexts) in sorted(grouped.items()):
            if number in have:
                continue
            head, rest = number.split(",", 1)
            marker = rf"(\S*)\s*(?<![\d,.]){head}{_CUT_MARKER}"
            if any(
                m.group(1).strip(_PUNCT) in before
                or re.match(rf",\s*{rest.split(',', 1)[0]}(?!\d)", value[m.end() :])
                for m in re.finditer(marker, value)
            ) or any(_bare_head_item(value, head, words) for words in contexts):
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
            # Advisory until the generator fix (#925) has shipped: a hit here
            # is the known keyword-split defect, and blocking would drop the
            # day's digest with no retry.
            field = flag.partition(":")[2]
            print(
                f"::warning::{field} keeps only part of a count "
                "from the excerpt or a highlight title."
            )
        else:
            print(f"::error::Unresolved summary truncation ({flag}).")
    advisory = ("excerpt_", "metadata_number_cut:")
    return int(any(not flag.startswith(advisory) for flag in flags))


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1])))
