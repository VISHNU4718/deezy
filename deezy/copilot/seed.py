"""Load the built-in resume facts into a user's profile without inventing new ones."""

from __future__ import annotations

from sqlalchemy.orm import Session

from deezy.copilot.models import ProfileFact, User
from deezy.copilot.resume_facts import RESUME_FACTS


def seed_resume_facts(session: Session, user: User) -> tuple[int, int]:
    """Insert any missing built-in facts. Returns (inserted, already_present)."""
    existing = {(f.category, f.title, f.content) for f in user.facts}
    inserted = 0
    for item in RESUME_FACTS:
        key = (item["category"], item["title"], item["content"])
        if key in existing:
            continue
        session.add(
            ProfileFact(
                user_id=user.id,
                category=item["category"],
                title=item["title"],
                content=item["content"],
                source=item["source"],
            )
        )
        existing.add(key)
        inserted += 1
    return inserted, len(RESUME_FACTS) - inserted
