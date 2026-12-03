"""The build and check commands, run end to end."""

import datetime as dt
import io
import urllib.error
import urllib.request
from contextlib import contextmanager
from unittest import mock

import pytest

from day_of_year_calendar import cli, render_calendar, today_in

ICS_URL = "https://day-of-year-calendar.michelebologna.net/day-of-year.ics"


@pytest.fixture
def site(tmp_path):
    def build(*args):
        assert cli.main(["build", "--output-dir", str(tmp_path), *args]) == 0
        feed = (tmp_path / "day-of-year.ics").read_bytes().decode("utf-8")
        return feed, (tmp_path / "index.html").read_bytes().decode("utf-8")

    build.path = tmp_path
    return build


# ── build ────────────────────────────────────────────────────────────────────


def test_page_shows_subscription_links(site):
    _, page = site("--today", "2026-05-04")
    assert 'href="webcal://day-of-year-calendar.michelebologna.net/day-of-year.ics"' in page
    assert "Add calendar &rarr; From URL" in page
    assert "On 4 May 2026, for example, it reads:" in page
    assert "W19, Day 124, 33%" in page


def test_page_links_the_public_feed_url(site):
    _, page = site("--today", "2026-05-04")
    assert f'id="sub-url">{ICS_URL}</div>' in page


def test_build_writes_only_the_feed_and_the_page(site):
    site("--today", "2026-05-04")
    assert sorted(p.name for p in site.path.iterdir()) == ["day-of-year.ics", "index.html"]


def test_build_writes_calendar_feed(site):
    feed, _ = site("--today", "2026-05-04")
    assert feed.startswith("BEGIN:VCALENDAR\r\n")
    assert feed.endswith("END:VCALENDAR\r\n")
    assert "BEGIN:VEVENT\r\n" in feed
    assert "DTSTART;VALUE=DATE:20260504\r\n" in feed
    assert "X-WR-CALDESC:" in feed


def test_feed_starts_on_first_of_january(site):
    feed, _ = site()
    # The feed works out today in its default timezone, not the test's.
    year = today_in("Europe/Rome").year
    assert f"DTSTART;VALUE=DATE:{year}0101\r\n" in feed


def test_calendar_name_is_fixed():
    feed = render_calendar(dt.date(2026, 5, 4), dt.datetime(2026, 5, 4, tzinfo=dt.UTC))
    assert "X-WR-CALNAME:📅 Day of Year\r\n" in feed


def test_every_event_alerts_at_nine_with_its_title():
    feed = render_calendar(dt.date(2026, 5, 4), dt.datetime(2026, 5, 4, tzinfo=dt.UTC))
    events = feed.split("BEGIN:VEVENT\r\n")[1:]
    assert all(e.count("BEGIN:VALARM\r\n") == 1 for e in events)
    assert all("TRIGGER:PT9H\r\n" in e for e in events)
    assert (
        "BEGIN:VALARM\r\nACTION:DISPLAY\r\nTRIGGER:PT9H\r\n"
        "DESCRIPTION:W19\\, Day 124\\, 33%\r\nEND:VALARM\r\nEND:VEVENT\r\n"
    ) in feed


def test_build_honours_the_timezone_option(site):
    feed, _ = site("--timezone", "America/New_York")
    assert "X-WR-TIMEZONE:America/New_York\r\n" in feed


@pytest.mark.parametrize("name", ["Not/ATimezone", "", "europe/rome", "../etc/passwd"])
def test_build_rejects_an_unknown_timezone(tmp_path, capsys, name):
    with pytest.raises(SystemExit) as exit_:
        cli.main(["build", "--output-dir", str(tmp_path), "--timezone", name])
    assert exit_.value.code == 2
    assert "unknown timezone" in capsys.readouterr().err
    assert not any(tmp_path.iterdir())


# ── check ────────────────────────────────────────────────────────────────────


@contextmanager
def serve(body: bytes):
    """Make urlopen return body, as the published feed."""

    @contextmanager
    def fake_urlopen(req, timeout):
        yield io.BytesIO(body)

    with mock.patch.object(urllib.request, "urlopen", fake_urlopen):
        yield


def test_check_passes_on_a_fresh_published_feed(capsys):
    feed = render_calendar(dt.date.today(), dt.datetime.now(dt.UTC) - dt.timedelta(days=7))
    with serve(feed.encode()):
        assert cli.main(["check", ICS_URL]) == 0
    assert "7.0 days ago (limit 8)" in capsys.readouterr().out


def test_check_fails_on_a_stale_published_feed(capsys):
    feed = render_calendar(dt.date.today(), dt.datetime.now(dt.UTC) - dt.timedelta(days=9))
    with serve(feed.encode()):
        assert cli.main(["check", ICS_URL]) == 1
    assert "9.0 days ago (limit 8)" in capsys.readouterr().err


def test_check_fails_without_dtstamp(capsys):
    with serve(b"<html>not a feed</html>"):
        assert cli.main(["check", ICS_URL]) == 1
    assert "no DTSTAMP" in capsys.readouterr().err


def test_check_fails_when_the_feed_is_unreachable(capsys):
    not_found = urllib.error.HTTPError(ICS_URL, 404, "Not Found", None, None)
    with mock.patch.object(urllib.request, "urlopen", side_effect=not_found):
        assert cli.main(["check", ICS_URL]) == 1
    assert "404" in capsys.readouterr().err
