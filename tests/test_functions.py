"""The functions that compute and format each day's event."""

import datetime as dt

import pytest

from day_of_year_calendar import (
    DayStats,
    day_stats,
    dots,
    escape_text,
    event_description,
    event_summary,
    fold_line,
    format_description,
    level_line,
    milestone,
    month_calendar,
    percent_done,
    quarter_dots,
    quarter_week,
    today_in,
    week_dots,
    year_grid,
)


def stats_for(date: str) -> DayStats:
    return day_stats(dt.date.fromisoformat(date))


# ── year length ──────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("year", "expected"),
    [
        pytest.param(2024, 366, id="divisible by 4"),
        pytest.param(2000, 366, id="divisible by 400"),
        pytest.param(1900, 365, id="divisible by 100 not 400"),
        pytest.param(2100, 365, id="divisible by 100 not 400 (2100)"),
        pytest.param(2023, 365, id="not divisible by 4"),
    ],
)
def test_day_stats_year_length(year, expected):
    assert day_stats(dt.date(year, 12, 31)).total == expected


# ── today_in ─────────────────────────────────────────────────────────────────


def test_today_in_rome_at_noon_utc_is_the_same_date():
    assert today_in("Europe/Rome", dt.datetime(2026, 7, 2, 12, 0, tzinfo=dt.UTC)) == dt.date(2026, 7, 2)


def test_today_in_rome_late_evening_utc_is_the_next_date():
    assert today_in("Europe/Rome", dt.datetime(2026, 12, 31, 23, 30, tzinfo=dt.UTC)) == dt.date(2027, 1, 1)


def test_today_in_rome_follows_summer_time():
    # 22:30 UTC is 00:30 CEST in summer, but still 23:30 CET in winter.
    assert today_in("Europe/Rome", dt.datetime(2026, 7, 1, 22, 30, tzinfo=dt.UTC)) == dt.date(2026, 7, 2)
    assert today_in("Europe/Rome", dt.datetime(2026, 1, 1, 22, 30, tzinfo=dt.UTC)) == dt.date(2026, 1, 1)


# ── escape_text ──────────────────────────────────────────────────────────────


def test_escape_text_doubles_backslash():
    assert escape_text("a\\b") == "a\\\\b"


def test_escape_text_turns_crlf_into_one_newline_escape():
    assert escape_text("a\r\nb") == "a\\nb"


def test_escape_text_turns_cr_into_newline_escape():
    assert escape_text("a\rb") == "a\\nb"


def test_escape_text_turns_lf_into_newline_escape():
    assert escape_text("a\nb") == "a\\nb"


# ── format_description ───────────────────────────────────────────────────────


def test_format_description_starts_with_prefix():
    assert format_description("hello").startswith("DESCRIPTION:hello")


def test_format_description_ends_with_crlf():
    assert format_description("hello").endswith("\r\n")


def test_format_description_escapes_comma():
    assert "a\\,b" in format_description("a,b")


def test_format_description_escapes_semicolon():
    assert "a\\;b" in format_description("a;b")


def test_format_description_folds_long_lines():
    # A line > 75 bytes must be folded with CRLF + space continuation
    assert "\r\n " in format_description("x" * 100)


def test_format_description_folded_lines_respect_75_byte_limit():
    output = format_description("a" * 200)
    for i, line in enumerate(output.rstrip("\r\n").split("\r\n")):
        assert len(line.encode()) <= 75, f"Line {i} exceeds 75 bytes"


# ── event_summary ────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("date", "expected"),
    [
        pytest.param("2026-01-01", "W1, Day 1, 0%", id="first day"),
        pytest.param("2026-05-04", "W19, Day 124, 33%", id="ordinary day"),
        pytest.param("2026-12-31", "W53, Day 365, 100%", id="last day"),
        pytest.param("2027-01-01", "W53, Day 1, 0%", id="week of the previous ISO year"),
    ],
)
def test_event_summary_format(date, expected):
    assert event_summary(stats_for(date)) == expected


# ── escape_text / fold_line ──────────────────────────────────────────────────


def test_escape_text_escapes_comma_and_semicolon():
    assert escape_text("Milan, Italy; HQ") == "Milan\\, Italy\\; HQ"


def test_fold_line_does_not_split_multibyte_characters():
    output = fold_line("X:" + "▓" * 40)
    for line in output.rstrip("\r\n").encode().split(b"\r\n"):
        assert len(line) <= 75
        line.decode("utf-8")  # raises on a split character


# ── percent_done ─────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("day", "total", "expected"),
    [
        pytest.param(1, 365, 0, id="first day"),
        pytest.param(124, 365, 33, id="day 124"),
        pytest.param(364, 365, 99, id="second to last day"),
        pytest.param(365, 365, 100, id="last day"),
        pytest.param(366, 366, 100, id="leap year last day"),
    ],
)
def test_percent_done(day, total, expected):
    assert percent_done(day, total) == expected


# ── day_stats ────────────────────────────────────────────────────────────────


def test_day_stats_uses_iso_week_year():
    stats = stats_for("2027-01-01")
    assert stats.day == 1
    assert stats.week == 53
    assert stats.week_year == 2026
    assert stats.year == 2027


@pytest.mark.parametrize(
    ("date", "quarter", "quarter_day", "quarter_total"),
    [
        pytest.param("2026-01-01", 1, 1, 90, id="first day of Q1"),
        pytest.param("2028-03-31", 1, 91, 91, id="last day of leap Q1"),
        pytest.param("2026-04-01", 2, 1, 91, id="first day of Q2"),
        pytest.param("2026-10-01", 4, 1, 92, id="first day of Q4"),
        pytest.param("2026-12-31", 4, 92, 92, id="last day of Q4"),
    ],
)
def test_day_stats_quarter(date, quarter, quarter_day, quarter_total):
    stats = stats_for(date)
    assert stats.quarter == quarter
    assert stats.quarter_day == quarter_day
    assert stats.quarter_total == quarter_total


# ── milestone ────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("date", "expected"),
    [
        pytest.param("2026-01-01", "First day of 2026", id="first day"),
        pytest.param("2028-02-29", "Leap day", id="leap day"),
        pytest.param("2026-07-02", "Halfway through 2026", id="halfway, common"),
        pytest.param("2028-07-01", "Halfway through 2028", id="halfway, leap"),
        pytest.param("2026-07-01", None, id="day before halfway"),
        pytest.param("2026-12-31", None, id="last day"),
        pytest.param("2026-05-04", None, id="ordinary day"),
        pytest.param("2026-03-01", None, id="1 March, common year"),
        pytest.param("2026-04-10", "100th day of 2026", id="100th day"),
        pytest.param("2028-04-09", "100th day of 2028", id="100th day, leap"),
        pytest.param("2026-07-19", "200th day of 2026", id="200th day"),
        pytest.param("2026-10-27", "300th day of 2026", id="300th day"),
        pytest.param("2026-09-22", None, id="100 days left"),
        pytest.param("2026-09-23", "Final 100 days of 2026", id="final 100 days"),
        pytest.param("2028-09-23", "Final 100 days of 2028", id="final 100 days, leap"),
        pytest.param("2026-03-31", None, id="end of Q1: its line says so"),
        pytest.param("2028-09-30", None, id="end of Q3, leap"),
    ],
)
def test_milestone(date, expected):
    stats = stats_for(date)
    assert milestone(stats.day, stats.total, stats.year) == expected


@pytest.mark.parametrize(
    ("total_days", "expected"),
    [pytest.param(365, 6, id="common year"), pytest.param(366, 7, id="leap year")],
)
def test_milestones_fall_on_distinct_days(total_days, expected):
    """Every milestone lands on its own day: a collision would hide one and
    lower the count."""
    days = [day for day in range(1, total_days + 1) if milestone(day, total_days, 2026) is not None]
    assert len(days) == expected


# ── graphs ───────────────────────────────────────────────────────────────────


def test_dots():
    assert dots(0, 3) == "🟠🔘🔘"
    assert dots(1, 3) == "🔵🟠🔘"
    assert dots(2, 3) == "🔵🔵🟠"


@pytest.mark.parametrize(
    ("date", "expected"),
    [
        pytest.param("2026-05-04", "🟠🔘🔘🔘🔘🔘🔘", id="Monday"),
        pytest.param("2026-05-10", "🔵🔵🔵🔵🔵🔵🟠", id="Sunday"),
    ],
)
def test_week_dots(date, expected):
    assert week_dots(stats_for(date)) == [expected]


@pytest.mark.parametrize(
    ("date", "expected"),
    [
        pytest.param("2026-02-01", ["🟠🔘🔘🔘🔘🔘🔘", "🔘" * 7, "🔘" * 7, "🔘" * 7], id="28 days: four full rows"),
        pytest.param(
            "2028-02-29", ["🔵" * 7, "🔵" * 7, "🔵" * 7, "🔵" * 7, "🟠"], id="29 days, today in the short row"
        ),
        pytest.param("2026-04-09", ["🔵" * 7, "🔵🟠🔘🔘🔘🔘🔘", "🔘" * 7, "🔘" * 7, "🔘🔘"], id="30 days"),
        pytest.param("2026-12-31", ["🔵" * 7, "🔵" * 7, "🔵" * 7, "🔵" * 7, "🔵🔵🟠"], id="31 days, last day"),
    ],
)
def test_month_calendar_rows_start_on_the_1st(date, expected):
    assert month_calendar(stats_for(date)) == expected


@pytest.mark.parametrize(
    ("date", "expected"),
    [
        pytest.param("2026-01-07", 0, id="day 7 of Q1"),
        pytest.param("2026-01-08", 1, id="day 8 of Q1"),
        pytest.param("2026-03-25", 11, id="day 84 of Q1"),
        pytest.param("2026-03-26", 12, id="Q1's last cell takes 6 days"),
        pytest.param("2028-03-31", 12, id="leap Q1's last cell takes 7 days"),
        pytest.param("2026-12-24", 12, id="Q4's last cell takes 8 days"),
    ],
)
def test_quarter_week(date, expected):
    assert quarter_week(stats_for(date)) == expected


def test_quarter_dots():
    assert quarter_dots(stats_for("2026-05-04")) == ["🔵🔵🔵🔵🟠🔘🔘🔘🔘🔘🔘🔘🔘"]


def test_year_grid():
    assert year_grid(stats_for("2026-05-04")) == ["🔵" * 13, "🔵🔵🔵🔵🟠🔘🔘🔘🔘🔘🔘🔘🔘", "🔘" * 13, "🔘" * 13]


def test_every_graph_marks_one_cell_now():
    day = dt.date(2028, 1, 1)
    while day.year == 2028:
        d = day_stats(day)
        for graph in (week_dots, month_calendar, quarter_dots, year_grid):
            assert "".join(graph(d)).count("🟠") == 1, (day, graph.__name__)
        day += dt.timedelta(days=1)


# ── level_line ───────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("day", "total", "expected"),
    [
        pytest.param(4, 31, "May: 12% done, 27 days left", id="days left"),
        pytest.param(30, 31, "May: 96% done, 1 day left", id="one day left"),
        pytest.param(31, 31, "May: 100% done, last day", id="last day"),
    ],
)
def test_level_line(day, total, expected):
    assert level_line("May", day, total) == expected


# ── event_description ────────────────────────────────────────────────────────


def test_event_description_format():
    assert event_description(stats_for("2026-05-04")) == (
        "Week 19: 14% done, 6 days left\n"
        "🟠🔘🔘🔘🔘🔘🔘\n"
        "\n"
        "May: 12% done, 27 days left\n"
        "🔵🔵🔵🟠🔘🔘🔘\n"
        "🔘🔘🔘🔘🔘🔘🔘\n"
        "🔘🔘🔘🔘🔘🔘🔘\n"
        "🔘🔘🔘🔘🔘🔘🔘\n"
        "🔘🔘🔘\n"
        "\n"
        "Q2: 37% done, 57 days left\n"
        "🔵🔵🔵🔵🟠🔘🔘🔘🔘🔘🔘🔘🔘\n"
        "\n"
        "2026: 33% done, 241 days left\n"
        "🔵🔵🔵🔵🔵🔵🔵🔵🔵🔵🔵🔵🔵\n"
        "🔵🔵🔵🔵🟠🔘🔘🔘🔘🔘🔘🔘🔘\n"
        "🔘🔘🔘🔘🔘🔘🔘🔘🔘🔘🔘🔘🔘\n"
        "🔘🔘🔘🔘🔘🔘🔘🔘🔘🔘🔘🔘🔘"
    )


def test_event_description_leads_with_milestone():
    assert event_description(stats_for("2026-07-02")).startswith(
        "Halfway through 2026\n\nWeek 27: 57% done, 3 days left\n"
    )


def test_event_description_last_day_of_year():
    lines = event_description(stats_for("2026-12-31")).split("\n")
    assert "December: 100% done, last day" in lines
    assert "Q4: 100% done, last day" in lines
    assert "2026: 100% done, last day" in lines


def test_event_description_names_iso_year_when_it_differs():
    assert event_description(stats_for("2027-01-01")).startswith(
        "First day of 2027\n\nWeek 53 of 2026: 71% done, 2 days left\n"
    )
