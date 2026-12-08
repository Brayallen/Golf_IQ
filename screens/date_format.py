"""Round-date parsing and display formatting."""

from __future__ import annotations

from datetime import date
import re


_SLASH_DATE = re.compile(
    r"(?P<month>[0-9]{2})/(?P<day>[0-9]{2})/(?P<year>[0-9]{2})"
)


def parse_round_date(value: str) -> str:
    """Validate a zero-padded MM/DD/YY date and return its ISO representation."""
    text = value.strip()
    match = _SLASH_DATE.fullmatch(text)
    if match is None:
        raise ValueError("Date must use MM/DD/YY.")

    year = int(match.group("year"))
    return date(year + 2000, int(match.group("month")), int(match.group("day"))).isoformat()


def format_round_date(iso_date: str) -> str:
    """Format a stored ISO date as MM/DD/YY for user-facing screens."""
    return date.fromisoformat(iso_date).strftime("%m/%d/%y")


def today_round_date() -> str:
    """Return today's date in the user-facing round-entry format."""
    return date.today().strftime("%m/%d/%y")
