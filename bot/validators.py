"""Input checks that do not depend on Telegram, so they are easy to test."""

from __future__ import annotations

import re

_NON_DIGITS = re.compile(r"[^\d]")


def normalize_phone(raw: str) -> str | None:
    """Return the phone as '+<digits>' or None if it doesn't look like a phone.

    Accepts spaces, dashes, brackets and an optional leading '+'.
    A 9-digit number is treated as a local Uzbek number (+998 is added).
    """
    raw = raw.strip()
    if not raw or len(raw) > 25:
        return None
    digits = _NON_DIGITS.sub("", raw)
    if len(digits) == 9:
        digits = "998" + digits
    if not 10 <= len(digits) <= 15:
        return None
    return "+" + digits


def clean_text(raw: str | None, limit: int = 500) -> str:
    """Trim whitespace and cap the length of free-text answers."""
    return " ".join((raw or "").split())[:limit]
