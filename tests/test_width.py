"""Every line of every event description fits a narrow calendar popup.

macOS Calendar's popover, an iPhone in portrait and Google Calendar's popup
fit about 40 characters of the system font, and a line wider than that wraps
and breaks the graphs. Widths are measured in average letters: in the macOS
system font at 15 pt an average lowercase letter is 7.7 pt wide and an emoji
21 pt, so an emoji counts as 2.7 letters (not 2, as a column count would
have it). The limit comes from sunrise-sunset-calendar's 24-hour bar,
"00 🟦🟦🟦🟦🟨🟨🟨🟨🟦🟦🟦🟦 24": 296 pt, 38.5 letters, and known to fit.
"""

import datetime as dt
import unicodedata
from pathlib import Path

import pytest

from day_of_year_calendar import day_stats, event_description

FIXTURES = Path(__file__).parent / "fixtures" / "golden"
WIDTH = 38.5
EMOJI = 2.7


def letters(line: str) -> float:
    """A line's width in average letters: an emoji or other wide character
    counts 2.7, anything else 1."""
    width = 0.0
    for ch in line:
        if ch == "️" or unicodedata.combining(ch):
            continue
        width += EMOJI if unicodedata.east_asian_width(ch) in "WF" else 1
    return width


def description_lines(ics: str) -> list[str]:
    """The lines of every DESCRIPTION, unfolded and unescaped."""
    lines = []
    for line in ics.replace("\r\n ", "").split("\r\n"):
        if line.startswith("DESCRIPTION:"):
            value = line.removeprefix("DESCRIPTION:")
            for escaped, plain in (("\\n", "\n"), ("\\,", ","), ("\\;", ";"), ("\\\\", "\\")):
                value = value.replace(escaped, plain)
            lines += value.split("\n")
    return lines


def test_letters():
    assert letters("🔵🔵🔵🔵🔵🔵🔵🔵🔵🔵🔵🔵🔵") == pytest.approx(35.1)
    assert letters("00 🟦🟦🟦🟦🟨🟨🟨🟨🟦🟦🟦🟦 24") == pytest.approx(38.4)


@pytest.mark.parametrize("path", sorted(FIXTURES.glob("*.ics")), ids=lambda p: p.stem)
def test_description_lines_fit_a_popup(path):
    lines = description_lines(path.read_bytes().decode("utf-8"))
    assert lines
    assert not sorted({line for line in lines if letters(line) > WIDTH})


@pytest.mark.parametrize(
    "date",
    [
        pytest.param("2027-01-01", id="week of the previous ISO year"),
        pytest.param("2024-12-30", id="week of the next ISO year, two-digit days left"),
        pytest.param("2026-09-23", id="longest milestone"),
    ],
)
def test_widest_descriptions_fit_a_popup(date):
    """The longest lines any day can have, whichever dates the fixtures cover."""
    for line in event_description(day_stats(dt.date.fromisoformat(date))).split("\n"):
        assert letters(line) <= WIDTH, line
