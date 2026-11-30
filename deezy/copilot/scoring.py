"""Deterministic fit score. The LLM never produces the number."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass

from deezy.copilot.evidence import Evidence, assess_requirement, squash

PREFERRED_WEIGHT = 0.5
WEIGHT_COVERAGE = 0.55
WEIGHT_SIMILARITY = 0.30
WEIGHT_EXPERIENCE = 0.15
STRONG = 70.0
FAIR = 45.0

YEARS_RE = re.compile(r"(\d+(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?)\b", re.I)


@dataclass(frozen=True)
class Requirement:
    text: str
    kind: str  # must_have | nice_to_have


@dataclass(frozen=True)
class ScoredRequirement:
    text: str
    kind: str
    status: str
    evidence_quote: str
    notes: str


@dataclass(frozen=True)
class ScoreResult:
    score: float
    label: str
    coverage: float | None
    similarity: float
    experience: float | None
    assessments: list[ScoredRequirement]


def coverage(assessments: list[ScoredRequirement]) -> float | None:
    must = [a for a in assessments if a.kind == "must_have"]
    nice = [a for a in assessments if a.kind != "must_have"]
    denom = len(must) + PREFERRED_WEIGHT * len(nice)
    if denom == 0:
        return None

    def credit(item: ScoredRequirement) -> float:
        if item.status == "met":
            return 1.0
        if item.status == "partial":
            return 0.5
        return 0.0

    numer = sum(credit(a) for a in must) + PREFERRED_WEIGHT * sum(credit(a) for a in nice)
    return numer / denom


def token_similarity(job_text: str, facts: list[str]) -> float:
    """Simple token overlap, no external embedding model required."""
    job = set(squash(job_text).split())
    profile = set(squash("\n".join(facts)).split())
    if not job or not profile:
        return 0.0
    intersection = job & profile
    # Cosine over binary bag-of-tokens, then a mild saturation so typical overlap isn't tiny.
    cosine = len(intersection) / math.sqrt(len(job) * len(profile))
    return min(1.0, cosine / 0.35)


def years_mentioned(text: str) -> float | None:
    matches = [float(m.group(1)) for m in YEARS_RE.finditer(text)]
    if not matches:
        return None
    return max(matches)


def experience_years_from_facts(facts: list[str]) -> float | None:
    """Only count years that are explicitly written in the facts. Do not infer from dates."""
    found: list[float] = []
    for fact in facts:
        found.extend(float(m.group(1)) for m in YEARS_RE.finditer(fact))
    if not found:
        return None
    return max(found)


def experience_fit(profile_years: float | None, required_years: float | None) -> float | None:
    if required_years is None or required_years <= 0:
        return None
    if profile_years is None:
        return 0.0
    return min(1.0, profile_years / required_years)


def label_for(score: float) -> str:
    if score >= STRONG:
        return "strong"
    if score >= FAIR:
        return "fair"
    return "weak"


def combine(coverage_value: float | None, similarity: float, experience: float | None) -> float:
    parts: list[tuple[float, float]] = [(WEIGHT_SIMILARITY, similarity)]
    if coverage_value is not None:
        parts.append((WEIGHT_COVERAGE, coverage_value))
    if experience is not None:
        parts.append((WEIGHT_EXPERIENCE, experience))
    total = sum(w for w, _ in parts)
    value = sum(w * v for w, v in parts) / total if total else similarity
    return round(value * 100, 1)


def score_fit(
    requirements: list[Requirement],
    facts: list[str],
    job_text: str,
    proposed_quotes: dict[str, list[str]] | None = None,
) -> ScoreResult:
    proposed_quotes = proposed_quotes or {}
    assessments: list[ScoredRequirement] = []
    for req in requirements:
        ev: Evidence = assess_requirement(req.text, facts, proposed_quotes.get(req.text))
        assessments.append(
            ScoredRequirement(
                text=req.text,
                kind=req.kind,
                status=ev.status,
                evidence_quote=ev.quote,
                notes=ev.notes,
            )
        )
    cov = coverage(assessments)
    sim = token_similarity(job_text, facts)
    exp = experience_fit(experience_years_from_facts(facts), years_mentioned(job_text))
    score = combine(cov, sim, exp)
    return ScoreResult(
        score=score,
        label=label_for(score),
        coverage=None if cov is None else round(cov, 4),
        similarity=round(sim, 4),
        experience=None if exp is None else round(exp, 4),
        assessments=assessments,
    )
