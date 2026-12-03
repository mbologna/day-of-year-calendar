"""Every line of every event description fits macOS Calendar's event popover.

A line that wraps breaks the graphs, so each one is measured as macOS Calendar
draws it: the sum of each character's advance in the system font at 15 pt
(widths.py, measured with CoreText by measure_widths.py), every digit at the
widest. Summing ignores kerning and overestimates by a point or so: the safe
side. sunrise-sunset-calendar found the limit in macOS Calendar's popover on
2026-12-01: "Moonless from 18:25 to moonrise 00:44" (274.4 pt) fitted and
"00 🟦🟦🟦🟦🟨🟨🟨🟨🟦🟦🟦🟦 24" (296.4 pt) wrapped, so WIDTH is the width seen
to fit. A row of 13 emoji is 273 pt.
"""

import datetime as dt
import unicodedata
from collections.abc import Iterator
from pathlib import Path

import pytest
from widths import DIGIT, WIDTHS

from day_of_year_calendar import day_stats, event_description

FIXTURES = Path(__file__).parent / "fixtures" / "golden"
WIDTH = 274.4


def glyphs(line: str) -> list[str]:
    """The characters as drawn: a variation selector or a combining mark goes with the one before it."""
    drawn: list[str] = []
    for ch in line:
        if drawn and (ch == "️" or unicodedata.combining(ch)):
            drawn[-1] += ch
        else:
            drawn.append(ch)
    return drawn


def points(line: str) -> float:
    """The line's width in macOS's system font at 15 pt. KeyError for a
    character widths.py lacks: run measure_widths.py."""
    return sum(DIGIT if g in "0123456789" else WIDTHS[g] for g in glyphs(line))


def description_days() -> Iterator[dt.date]:
    """Every day of twelve years: every weekday a year can start on, both
    year lengths, and every way the ISO year can differ from the calendar one."""
    day = dt.date(2024, 1, 1)
    while day.year < 2036:
        yield day
        day += dt.timedelta(days=1)


def description_lines(ics: str) -> list[str]:
    """The lines of every event's DESCRIPTION, unfolded and unescaped: an
    alarm's repeats the event's title, which the apps draw as a title."""
    lines = []
    alarm = False
    for line in ics.replace("\r\n ", "").split("\r\n"):
        alarm = (alarm or line == "BEGIN:VALARM") and line != "END:VALARM"
        if line.startswith("DESCRIPTION:") and not alarm:
            value = line.removeprefix("DESCRIPTION:")
            for escaped, plain in (("\\n", "\n"), ("\\,", ","), ("\\;", ";"), ("\\\\", "\\")):
                value = value.replace(escaped, plain)
            lines += value.split("\n")
    return lines


def test_points():
    assert points("🔵" * 13) == pytest.approx(273.0, abs=0.5)
    assert points("Week 53 (2026): 71% done, 2 days left") <= WIDTH


@pytest.mark.parametrize("path", sorted(FIXTURES.glob("*.ics")), ids=lambda p: p.stem)
def test_golden_description_lines_fit_a_popover(path):
    lines = description_lines(path.read_bytes().decode("utf-8"))
    assert lines
    assert not sorted({line for line in lines if points(line) > WIDTH})


def test_every_day_fits_a_popover():
    too_wide = set()
    for day in description_days():
        too_wide.update(line for line in event_description(day_stats(day)).split("\n") if points(line) > WIDTH)
    assert not sorted(too_wide)
