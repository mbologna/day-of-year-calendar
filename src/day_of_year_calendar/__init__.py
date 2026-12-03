"""Day of Year iCalendar generator.

Writes an iCalendar feed where each day has an all-day event showing how
far through its week, month, quarter and year it is ("W19, Day 124, 33%"),
plus a static subscription page.

Each event depends only on its own date. The day the feed is built only
moves the window: from 1 January (or 30 days back, if that is earlier) to
400 days ahead of "today" in Europe/Rome.
"""

from __future__ import annotations

import calendar
import datetime as dt
import zoneinfo
from dataclasses import dataclass

DEFAULT_TIMEZONE = "Europe/Rome"
WINDOW_DAYS = 400
PAST_DAYS = 30
REFRESH_HOURS = 24  # the refresh hint in the feed
ALERT_HOURS = 9  # each event's alarm, in hours from its day's midnight

CALENDAR_TITLE = "📅 Day of Year"
CALENDAR_DESC = "This week, month, quarter and year: how far through each, as dots and percentages."

# The feeds Worker serves this repo's GitHub Pages site on its own hostname,
# so subscriptions outlive the hosting.
PAGE_URL = "https://day-of-year-calendar.michelebologna.net/"
ICS_NAME = "day-of-year.ics"


def today_in(timezone: str = DEFAULT_TIMEZONE, now: dt.datetime | None = None) -> dt.date:
    """The current date in timezone (now must be timezone-aware)."""
    now = now or dt.datetime.now(dt.UTC)
    return now.astimezone(zoneinfo.ZoneInfo(timezone)).date()


def escape_text(text: str) -> str:
    """Escape a TEXT property value per RFC 5545 §3.3.11."""
    text = text.replace("\\", "\\\\")
    text = text.replace("\r\n", "\\n").replace("\r", "\\n").replace("\n", "\\n")
    return text.replace(",", "\\,").replace(";", "\\;")


def fold_line(line: str) -> str:
    """Fold a content line to 75 bytes per RFC 5545 §3.1, without splitting
    multi-byte characters, and terminate it with CRLF."""
    result = ""
    current = ""
    byte_count = 0
    for char in line:
        char_bytes = len(char.encode("utf-8"))
        if byte_count + char_bytes > 75:
            result += current + "\r\n"
            current = " " + char
            byte_count = 1 + char_bytes
        else:
            current += char
            byte_count += char_bytes
    return result + current + "\r\n"


def format_description(text: str) -> str:
    """Escape and fold a DESCRIPTION value per RFC 5545."""
    return fold_line("DESCRIPTION:" + escape_text(text))


def percent_done(day: int, total: int) -> int:
    """Share of a span of total days done by the end of day (from 1), rounded
    down so that 100% only ever appears on the last day."""
    return day * 100 // total


@dataclass(frozen=True)
class DayStats:
    """Everything the event strings need to know about a day."""

    date: dt.date
    day: int  # day of the year, from 1
    total: int  # days in the year
    percent: int
    left: int  # days left in the year after this one
    week: int  # ISO week
    week_year: int  # ISO week-numbering year
    weekday: int  # ISO weekday, Monday = 1
    year: int
    quarter: int
    quarter_day: int
    quarter_total: int
    month_day: int
    month_total: int


def day_stats(day: dt.date) -> DayStats:
    year = day.year
    day_of_year = day.timetuple().tm_yday
    total = 366 if calendar.isleap(year) else 365

    quarter = (day.month - 1) // 3 + 1
    first_month = (quarter - 1) * 3 + 1
    quarter_start = dt.date(year, first_month, 1)
    quarter_total = sum(calendar.monthrange(year, m)[1] for m in range(first_month, first_month + 3))
    iso_year, iso_week, iso_weekday = day.isocalendar()

    return DayStats(
        date=day,
        day=day_of_year,
        total=total,
        percent=percent_done(day_of_year, total),
        left=total - day_of_year,
        week=iso_week,
        week_year=iso_year,
        weekday=iso_weekday,
        year=year,
        quarter=quarter,
        quarter_day=(day - quarter_start).days + 1,
        quarter_total=quarter_total,
        month_day=day.day,
        month_total=calendar.monthrange(year, day.month)[1],
    )


def event_summary(d: DayStats) -> str:
    """The SUMMARY shown in the calendar grid, smallest unit first like the
    description, e.g. "W19, Day 124, 33%"."""
    return f"W{d.week}, Day {d.day}, {d.percent}%"


# The cells of every graph: done, now (today, or the week today is in), and
# to come. Emoji, because they are the only characters that keep one width in
# every font, so the rows line up in the calendar apps' proportional fonts.
# All three are round, and each stays visible on light and dark backgrounds
# (white and black emoji vanish on one of them). Blue and orange stay apart
# for every common colour blindness, and the grey button differs from both in
# lightness. Orange rather than red for now: red reads as an error.
CELLS = {"done": "🔵", "now": "🟠", "left": "🔘"}
QUARTER_WEEKS = 13  # cells in a quarter's row


def dots(now: int, total: int) -> str:
    """A row of total cells, the one at index now (from 0) marked as now."""
    return CELLS["done"] * now + CELLS["now"] + CELLS["left"] * (total - 1 - now)


def level_line(name: str, day: int, total: int) -> str:
    """How far through a span day (from 1) of total is, e.g.
    "May: 12% done, 27 days left". The percentage is rounded down, so 100% only
    appears on the last day, and the days left are those after today."""
    left = total - day
    if left == 0:
        rest = "last day"
    elif left == 1:
        rest = "1 day left"
    else:
        rest = f"{left} days left"
    return f"{name}: {percent_done(day, total)}% done, {rest}"


def week_dots(d: DayStats) -> list[str]:
    """The week's days, Monday to Sunday."""
    return [dots(d.weekday - 1, 7)]


def month_calendar(d: DayStats) -> list[str]:
    """The month's days in rows of seven from the 1st, so the last row is
    shorter. Rows aligned to Monday would need the neighbouring months' days
    or a blank as wide as an emoji, and there is none."""
    cells = dots(d.month_day - 1, d.month_total)
    return [cells[i : i + 7] for i in range(0, d.month_total, 7)]


def quarter_week(d: DayStats) -> int:
    """The quarter's cell today is in, from 0. Cell i covers days 7i+1 to
    7i+7 of the quarter, and the last cell the rest: a quarter has 90 to 92
    days, so 6 to 8 of them."""
    return min((d.quarter_day - 1) // 7, QUARTER_WEEKS - 1)


def quarter_dots(d: DayStats) -> list[str]:
    """The quarter's weeks."""
    return [dots(quarter_week(d), QUARTER_WEEKS)]


def year_grid(d: DayStats) -> list[str]:
    """The year's weeks, a row per quarter."""
    rows = []
    for quarter in range(1, 5):
        if quarter < d.quarter:
            rows.append(CELLS["done"] * QUARTER_WEEKS)
        elif quarter > d.quarter:
            rows.append(CELLS["left"] * QUARTER_WEEKS)
        else:
            rows.append(dots(quarter_week(d), QUARTER_WEEKS))
    return rows


def milestone(day_of_year: int, total_days: int, year: int) -> str | None:
    """Name the notable day day_of_year is, or return None on an ordinary day.
    No two milestones share a day.

    - Halfway is day 183 in both year lengths: the first day whose
      rounded-down percentage reaches 50%.
    - "Final 100 days" falls on the day with 99 days left, since the
      days-left line counts the days after today; on the day before, that
      line already reads "100 days left".
    - The last day of a quarter or of the year needs no milestone: its line
      already reads "last day".
    """
    leap = total_days - 365  # 1 in a leap year, else 0
    if day_of_year == 1:
        return f"First day of {year}"
    if leap == 1 and day_of_year == 60:
        return "Leap day"
    if day_of_year == (total_days + 1) // 2:
        return f"Halfway through {year}"
    if day_of_year in (100, 200, 300):
        return f"{day_of_year}th day of {year}"
    if day_of_year == total_days - 99:
        return f"Final 100 days of {year}"
    return None


def event_description(d: DayStats) -> str:
    """The DESCRIPTION shown in event detail views: the week, month, quarter
    and year, each as a line saying how far through it today is, then a graph
    whose orange cell is the block above it. Example (Monday 4 May 2026):

        Week 19: 14% done, 6 days left
        🟠🔘🔘🔘🔘🔘🔘

        May: 12% done, 27 days left
        🔵🔵🔵🟠🔘🔘🔘
        🔘🔘🔘🔘🔘🔘🔘
        🔘🔘🔘🔘🔘🔘🔘
        🔘🔘🔘🔘🔘🔘🔘
        🔘🔘🔘

        Q2: 37% done, 57 days left
        🔵🔵🔵🔵🟠🔘🔘🔘🔘🔘🔘🔘🔘

        2026: 33% done, 241 days left
        🔵🔵🔵🔵🔵🔵🔵🔵🔵🔵🔵🔵🔵
        🔵🔵🔵🔵🟠🔘🔘🔘🔘🔘🔘🔘🔘
        🔘🔘🔘🔘🔘🔘🔘🔘🔘🔘🔘🔘🔘
        🔘🔘🔘🔘🔘🔘🔘🔘🔘🔘🔘🔘🔘

    Notable days (see milestone()) open with a line of their own. The week
    names its ISO year only when it differs from the calendar year, e.g.
    "Week 53 (2026)" on 1 January 2027. Every line fits the width of an
    iPhone or a macOS or Google Calendar popup (see tests/test_width.py).
    """
    week = f"Week {d.week}" if d.week_year == d.year else f"Week {d.week} ({d.week_year})"
    blocks = [
        [level_line(week, d.weekday, 7), *week_dots(d)],
        [level_line(d.date.strftime("%B"), d.month_day, d.month_total), *month_calendar(d)],
        [level_line(f"Q{d.quarter}", d.quarter_day, d.quarter_total), *quarter_dots(d)],
        [level_line(str(d.year), d.day, d.total), *year_grid(d)],
    ]
    notable = milestone(d.day, d.total, d.year)
    if notable:
        blocks.insert(0, [notable])
    return "\n\n".join("\n".join(block) for block in blocks)


def feed_window(today: dt.date) -> tuple[dt.date, dt.date]:
    """First and last day of the feed, both included: from 1 January, or
    PAST_DAYS back if that is earlier (early January reaches into last
    December), to WINDOW_DAYS ahead."""
    start = min(dt.date(today.year, 1, 1), today - dt.timedelta(days=PAST_DAYS))
    return start, today + dt.timedelta(days=WINDOW_DAYS)


def render_calendar(today: dt.date, now: dt.datetime, timezone: str = DEFAULT_TIMEZONE) -> str:
    """The whole feed for the window around today. now (timezone-aware) is
    the generation time, written as every event's DTSTAMP."""
    dtstamp = now.astimezone(dt.UTC).strftime("%Y%m%dT%H%M%SZ")
    out = [
        "BEGIN:VCALENDAR\r\n",
        "VERSION:2.0\r\n",
        "PRODID:-//Day of Year Calendar//EN\r\n",
        "CALSCALE:GREGORIAN\r\n",
        "METHOD:PUBLISH\r\n",
        fold_line("X-WR-CALNAME:" + escape_text(CALENDAR_TITLE)),
        fold_line("X-WR-CALDESC:" + escape_text(CALENDAR_DESC)),
        f"X-WR-TIMEZONE:{timezone}\r\n",
        f"X-PUBLISHED-TTL:PT{REFRESH_HOURS}H\r\n",
        f"REFRESH-INTERVAL;VALUE=DURATION:PT{REFRESH_HOURS}H\r\n",
    ]

    current, end = feed_window(today)
    one_day = dt.timedelta(days=1)
    while current <= end:
        d = day_stats(current)
        date_str = current.strftime("%Y%m%d")
        out += [
            "BEGIN:VEVENT\r\n",
            f"UID:doy-{date_str}@day-of-year-calendar\r\n",
            f"DTSTAMP:{dtstamp}\r\n",
            f"DTSTART;VALUE=DATE:{date_str}\r\n",
            f"DTEND;VALUE=DATE:{(current + one_day).strftime('%Y%m%d')}\r\n",
            fold_line("SUMMARY:" + escape_text(event_summary(d))),
            format_description(event_description(d)),
            "TRANSP:TRANSPARENT\r\n",
            # Subscribed events can't be edited, so the feed sets their alert
            "BEGIN:VALARM\r\n",
            "ACTION:DISPLAY\r\n",
            f"TRIGGER:PT{ALERT_HOURS}H\r\n",
            fold_line("DESCRIPTION:" + escape_text(event_summary(d))),
            "END:VALARM\r\n",
            "END:VEVENT\r\n",
        ]
        current += one_day

    out.append("END:VCALENDAR\r\n")
    return "".join(out)
