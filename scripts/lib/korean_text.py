"""Korean text repairs shared by the digest generator and the excerpt diversifier."""

import re
from typing import Tuple

# 삼다 misconjugated as if it were 삼하다. Anchored to an object-marking 로 so
# ordinary words containing 삼 (인삼하고, 삼삼하고) are left alone.
_VERB_TYPO_REPLACEMENTS: Tuple[Tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"(?<=로 )삼합니다"), "삼습니다"),
    (re.compile(r"(?<=로 )삼한다"), "삼는다"),
    (re.compile(r"(?<=로 )삼하는"), "삼는"),
    (re.compile(r"(?<=로 )삼하여"), "삼아"),
    (re.compile(r"(?<=로 )삼해서"), "삼아서"),
    (re.compile(r"(?<=로 )삼하고"), "삼고"),
    (re.compile(r"(?<=로 )삼하며"), "삼으며"),
    (re.compile(r"\s+(?:및|또는|그리고)\s+등(?=\s|[,.]|$)"), " 등"),
)

# Particle that governed a stripped connective/adverbial tail ("장애로 [인한]",
# "클러스터를 [안전하게]"). Only applied to the word that directly preceded a
# removed tail, where the syllable is grammatically a particle, so nouns that
# merely end in 로/에 elsewhere are never touched.
_GOVERNING_PARTICLE_RE = re.compile(
    r"(?<=[가-힣A-Za-z0-9])(?:으로|에서|로|를|을|에|의)$"
)


def normalize_verb_typos(text: str) -> str:
    """Fix 삼합니다 -> 삼습니다 style typos and a dangling conjunction before 등."""
    if not text:
        return text
    for pattern, replacement in _VERB_TYPO_REPLACEMENTS:
        text = pattern.sub(replacement, text)
    return text


def strip_governing_particle(text: str) -> str:
    """Strip the particle that governed a just-removed trailing connective."""
    stripped = _GOVERNING_PARTICLE_RE.sub("", text)
    last = stripped.rsplit(" ", 1)[-1]
    return stripped if len(last) >= 2 else text
