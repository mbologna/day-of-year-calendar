"""The whole feed, byte for byte, for eight dates that exercise the edge cases.

tests/fixtures/golden/<date>.ics is the feed built at the UTC instant below;
<date> is that instant's date in Europe/Rome, the feed's "today". After an
intended change to the feed, regenerate them and review the diff:

    UPDATE_GOLDEN=1 uv run pytest tests/test_golden.py
"""

import datetime as dt
import os
from pathlib import Path

import pytest

from day_of_year_calendar import render_calendar, today_in

FIXTURES = Path(__file__).parent / "fixtures" / "golden"

# Feed date -> the UTC instant it is built at, also its DTSTAMP.
INSTANTS = {
    "2026-01-01": "2026-01-01T12:00:00",  # first day: the window reaches into December
    "2026-02-28": "2026-02-28T12:00:00",
    "2026-03-29": "2026-03-28T23:30:00",  # the night clocks go forward
    "2026-07-02": "2026-07-02T12:00:00",  # halfway
    "2026-11-14": "2026-11-14T12:00:00",
    "2026-12-31": "2026-12-31T12:00:00",  # last day
    "2027-01-01": "2026-12-31T23:30:00",  # still 2026 in UTC
    "2028-02-29": "2028-02-29T12:00:00",  # leap day
}


def test_every_fixture_is_covered():
    assert sorted(p.stem for p in FIXTURES.glob("*.ics")) == sorted(INSTANTS)


@pytest.mark.parametrize("name", sorted(INSTANTS))
def test_feed_matches_golden(name):
    instant = dt.datetime.fromisoformat(INSTANTS[name]).replace(tzinfo=dt.UTC)
    today = today_in("Europe/Rome", instant)
    assert today.isoformat() == name

    actual = render_calendar(today, instant).encode("utf-8")
    path = FIXTURES / f"{name}.ics"
    if os.environ.get("UPDATE_GOLDEN"):
        path.write_bytes(actual)
    assert actual == path.read_bytes()
