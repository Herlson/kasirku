"""Tiny shared helpers."""

from __future__ import annotations

from datetime import date


def parse_date(value: str | None, default: date | None = None) -> date:
    """Parse YYYY-MM-DD, falling back to ``default`` (today) rather than 500ing
    on a hand-edited query string."""
    fallback = default or date.today()
    if not value:
        return fallback
    try:
        return date.fromisoformat(value.strip())
    except ValueError:
        return fallback