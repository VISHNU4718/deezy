"""Keep a quote only if it appears verbatim in the candidate's profile facts."""

from __future__ import annotations

import re
from dataclasses import dataclass

MIN_QUOTE_CHARS = 6
MAX_EXCERPT_CHARS = 220


def squash(text: str) -> str:
    """Lowercase and keep letters, digits and a few skill characters, collapsing the rest."""
    return " ".join(re.findall(r"[a-z0-9+#./]+", text.lower()))


def quote_in_text(quote: str, source: str) -> bool:
    needle = squash(quote)
    return len(needle) >= MIN_QUOTE_CHARS and needle in squash(source)


def combined_facts(facts: list[str]) -> str:
    return "\n".join(facts)


def excerpt_from(source: str, start: int, length: int = MAX_EXCERPT_CHARS) -> str:
    chunk = source[max(0, start) : max(0, start) + length].strip()
    if len(chunk) > MAX_EXCERPT_CHARS:
        chunk = chunk[:MAX_EXCERPT_CHARS].rstrip()
    return chunk


def first_excerpt_naming(requirement: str, facts: list[str]) -> str | None:
    """Return a verbatim slice of a fact that names the requirement (or its distinctive tokens)."""
    tokens = _requirement_tokens(requirement)
    if not tokens:
        return None
    for fact in facts:
        if not _mentions(tokens, fact):
            continue
        idx = _first_token_index(fact, tokens)
        start = max(0, idx - 40)
        if start > 0:
            space = fact.rfind(" ", 0, start + 1)
            if space >= max(0, start - 30):
                start = space + 1
        return excerpt_from(fact, start)
    return None


def _requirement_tokens(requirement: str) -> list[str]:
    stop = {
        "a",
        "an",
        "the",
        "and",
        "or",
        "of",
        "in",
        "on",
        "for",
        "to",
        "with",
        "using",
        "experience",
        "knowledge",
        "familiarity",
        "strong",
        "good",
        "plus",
        "preferred",
        "required",
        "must",
        "have",
        "ability",
        "able",
        "skills",
        "skill",
        "years",
        "year",
        "including",
        "such",
        "as",
        "from",
        "work",
        "working",
        "proficiency",
        "proficient",
        "understanding",
        "etc",
    }
    return [t for t in squash(requirement).split() if t not in stop and len(t) > 1]


def _mentions(tokens: list[str], text: str) -> bool:
    hay = squash(text)
    if not tokens:
        return False
    if len(tokens) == 1:
        return tokens[0] in hay
    # A distinctive skill like "fastapi" or a majority of tokens.
    hits = sum(1 for t in tokens if t in hay)
    if any(len(t) >= 4 and t in hay for t in tokens) and hits >= max(1, (len(tokens) + 1) // 2):
        return True
    return hits == len(tokens)


def _first_token_index(text: str, tokens: list[str]) -> int:
    lower = text.lower()
    for token in sorted(tokens, key=len, reverse=True):
        pos = lower.find(token)
        if pos >= 0:
            return pos
    return 0


@dataclass(frozen=True)
class Evidence:
    status: str  # met | partial | missing
    quote: str
    notes: str = ""


def assess_requirement(requirement: str, facts: list[str], proposed_quotes: list[str] | None = None) -> Evidence:
    """Deterministic evidence for one requirement.

    A quote is kept only if it is a verbatim (whitespace-insensitive) substring of
    some profile fact. "met" requires such a quote that names the requirement.
    """
    corpus = facts
    verified = [q.strip() for q in (proposed_quotes or []) if q and any(quote_in_text(q, f) for f in corpus)]
    naming = [q for q in verified if _mentions(_requirement_tokens(requirement), q)]
    fallback = first_excerpt_naming(requirement, corpus)

    if naming:
        return Evidence(status="met", quote=naming[0])
    if fallback:
        # The resume names it; treat as met even if the model missed a clean quote.
        return Evidence(
            status="met", quote=fallback, notes="Excerpt taken from a profile fact that names this requirement."
        )
    if verified:
        return Evidence(
            status="partial", quote=verified[0], notes="Related quote found, but it does not name the requirement."
        )
    return Evidence(status="missing", quote="", notes="No profile fact names this requirement.")
