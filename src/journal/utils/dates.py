from __future__ import annotations

from datetime import date

import dateparser


def parse_date(value: str) -> date | None:
    """Parse a natural-language or ISO date string into a date object."""
    if not value or value.lower() == "today":
        return date.today()
    if value.lower() == "yesterday":
        from datetime import timedelta
        return date.today() - timedelta(days=1)

    settings = {
        "RETURN_AS_TIMEZONE_AWARE": False,
        "PREFER_DAY_OF_MONTH": "first",
        "TO_TIMEZONE": "UTC",
    }
    parsed = dateparser.parse(value, settings=settings)
    if parsed:
        return parsed.date()
    return None


def friendly_date(d: date) -> str:
    return d.strftime("%A, %B %-d, %Y")
