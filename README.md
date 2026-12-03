# Day of Year Calendar

[![CI](https://github.com/mbologna/day-of-year-calendar/actions/workflows/ci.yml/badge.svg)](https://github.com/mbologna/day-of-year-calendar/actions/workflows/ci.yml)
[![coverage gate](https://img.shields.io/badge/coverage%20gate-%E2%89%A598%25-brightgreen)](pyproject.toml)
[![release](https://img.shields.io/github/v/release/mbologna/day-of-year-calendar?sort=semver)](https://github.com/mbologna/day-of-year-calendar/releases)
[![Python](https://img.shields.io/badge/python-%E2%89%A53.15-blue?logo=python&logoColor=white)](pyproject.toml)
[![uv](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/uv/main/assets/badge/v0.json)](https://github.com/astral-sh/uv)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![Checked with mypy](https://www.mypy-lang.org/static/mypy_badge.svg)](https://mypy-lang.org/)
[![security: bandit](https://img.shields.io/badge/security-bandit-yellow.svg)](https://github.com/PyCQA/bandit)
[![pre-commit](https://img.shields.io/badge/pre--commit-enabled-brightgreen?logo=pre-commit)](https://github.com/pre-commit/pre-commit)
[![Renovate](https://img.shields.io/badge/renovate-enabled-brightgreen?logo=renovatebot)](https://docs.renovatebot.com/)
[![Conventional Commits](https://img.shields.io/badge/Conventional%20Commits-1.0.0-%23FE5196?logo=conventionalcommits&logoColor=white)](https://www.conventionalcommits.org/)
[![Copier](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/copier-org/copier/master/img/badge/badge-grayscale-inverted-border-orange.json)](https://github.com/mbologna/python-app-template)

An iCalendar (`.ics`) feed with an all-day event each day showing how far through its week, month, quarter and year it is, as percentages and emoji dots.

**Subscribe:** <https://day-of-year-calendar.michelebologna.net/>

- Apple Calendar, Outlook and most desktop apps: `webcal://day-of-year-calendar.michelebologna.net/day-of-year.ics`
- Google Calendar: *Add calendar → From URL* with `https://day-of-year-calendar.michelebologna.net/day-of-year.ics`, on a computer (the mobile app can't add calendars by URL).

Each event alerts at 9:00 on its day. Subscribed events can't be edited, so the feed sets the alert: Apple Calendar shows it unless the subscription's Remove Alerts setting is on, and Google Calendar ignores alerts in a calendar added by URL.

**Event format** (Monday 4 May 2026):

- Calendar grid: `W19, Day 124, 33%` (ISO week, day of the year, share of the year done)
- Event detail:

  ```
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
  ```

The event zooms out from the week to the year. Each block is a line saying how far through it today is, then a graph whose orange dot is the block before it:

- **Week:** its days, Monday to Sunday. The week is the ISO week; when its year differs from the calendar year, the line says so, e.g. `Week 53 (2026)` on 1 January 2027.
- **Month:** its days in rows of seven from the 1st, so the last row is shorter.
- **Quarter:** its weeks, 13 dots. The last dot covers what is left of the quarter's 90 to 92 days, 6 to 8 of them.
- **Year:** its weeks, one row of 13 per quarter.

Each percentage counts today as done and is rounded down, so 100% only appears on the last day, where the line reads `last day` instead of a count.

The dots are 🔵 done, 🟠 today (or this week) and 🔘 still to come:

- They are emoji because emoji are the only characters with one width in every font, so the rows line up in the apps' proportional fonts. Text dots such as `●○◉` range from 9 to 15 pt in Arial and Helvetica.
- Each stays visible on a light and a dark background. White and yellow emoji all but vanish on white, black ones on a dark-mode background.
- Blue, orange and grey stay apart for the common kinds of colour blindness, and all three are round. Today is orange rather than red, which reads as an error.

Every line fits in 274.4 pt of the macOS system font at 15 pt, the widest line seen to fit in macOS Calendar's event popover; a row of 13 emoji is 273 pt. `tests/test_width.py` measures every line of every day from 2024 to 2035 against that limit, summing character widths taken with CoreText (`uv run python tests/measure_widths.py` regenerates the table when a new character appears).

Notable days get an extra first line:

- `First day of 2026`
- `Leap day` on 29 February
- `Halfway through 2026` on day 183 (2 July, or 1 July in a leap year), the first day the year's percentage reaches 50%
- `100th day of 2026`, and likewise the 200th and 300th
- `Final 100 days of 2026` on 23 September, the day with 99 days left after it

## How it's published

The files are published on GitHub Pages and served at `day-of-year-calendar.michelebologna.net` by a Cloudflare Worker, so subscription URLs keep working wherever the files are hosted. `https://day-of-year-calendar.michelebologna.net/health` answers 200 `{"status":"ok",…}`, or 503 when the feed's build time (its first `DTSTAMP`) is more than 8 days old.

The feed is a static file. Each event depends only on its own date, so a file built once a week serves the same events a per-request server would.

A Python script (standard library only) writes `day-of-year.ics` and `index.html`, the subscription page, with the build day's event as an example. The feed starts on 1 January of the current year (or 30 days back, if that is earlier) and runs 400 days ahead. "Today" is the current date in Europe/Rome.

The [CI workflow](.github/workflows/ci.yml) runs the tests, then builds and deploys both files to GitHub Pages:

- on every push to `main`;
- every Monday at 06:00 UTC, so the feed always runs at least 393 days ahead;
- on a manual run.

A release tag builds and deploys nothing: the site always comes from `main`.

After deploying, the workflow fetches the published feed and fails if its `DTSTAMP` (the build time) is more than 8 days old. GitHub disables a public repo's scheduled workflows after 60 days without activity. Renovate's commits keep this one active. A disabled schedule runs nothing, so nothing fails either: if that ever happens, re-enable the workflow from the Actions tab.

The feed tells calendar apps to refresh every 24 hours (`REFRESH-INTERVAL`, `X-PUBLISHED-TTL`).

## Run it yourself

The script needs Python 3.15 or later (uv, below, downloads it if the machine has none), no other packages and no network access. [uv](https://docs.astral.sh/uv/) runs it straight from this repository:

```sh
uvx --from git+https://github.com/mbologna/day-of-year-calendar \
  day-of-year-calendar build --output-dir public --page-url https://calendar.example.com/
```

From a clone, `uv run day-of-year-calendar build --output-dir public --page-url https://calendar.example.com/` does the same. The `build` options:

- `--output-dir`: where to write `day-of-year.ics` and `index.html` (default `public`);
- `--page-url`: the URL the folder is served from. The subscription page builds its feed links from it, and the default is this site's address;
- `--timezone`: the timezone that decides which day is "today" (default `Europe/Rome`; an unknown name is an error);
- `--today YYYY-MM-DD`: build as if today were that date.

Serve the folder with any static web server, such as nginx, Caddy or `python3 -m http.server`. Each build runs 400 days ahead of its own date, so rebuild at least once a week, as the published site does, to keep the feed at least 393 days ahead:

```cron
# Every Monday at 06:00
0 6 * * 1  uvx --from git+https://github.com/mbologna/day-of-year-calendar day-of-year-calendar build --output-dir /var/www/day-of-year --page-url https://calendar.example.com/
```

Give cron the full path to `uvx` if its `PATH` does not include it. `day-of-year-calendar check https://calendar.example.com/day-of-year.ics --max-age-days 8` exits with status 1 when the feed at that URL was built more than 8 days ago.

## Development

```sh
uv run pytest                     # with the coverage gate from pyproject.toml
uv run ruff check . && uv run ruff format --check .
uv run pre-commit install         # the same checks before each commit
uv run pre-commit run --all-files # ruff, mypy, bandit and file checks

# Build into public/, optionally as if today were another date
uv run day-of-year-calendar build --output-dir public --today 2027-01-01

# Check the published feed's age
uv run day-of-year-calendar check --max-age-days 8
```

`tests/test_golden.py` compares the whole feed, byte for byte, with `tests/fixtures/golden/` for eight fixed dates (leap day, year ends, the halfway day, the DST change night, and UTC evenings that are already the next day in Rome). After an intended change to the feed, `UPDATE_GOLDEN=1 uv run pytest tests/test_golden.py` regenerates them; review the diff before committing.

Dependencies resolve only to releases at least 7 days old (`exclude-newer`
in `pyproject.toml`), and CI installs exactly what `uv.lock` pins.
To take a CVE fix released less than 7 days ago, add the package to
`exclude-newer-package` as `<name> = false`, run `uv lock`, and remove the
entry once the release is a week old. The script itself needs no
dependencies.

The skeleton (CI, lint and test configuration) comes from
[python-app-template](https://github.com/mbologna/python-app-template);
Renovate proposes its updates as pull requests.

## Why not an existing tool

- [webcal.guru](https://webcal.guru/)'s day-number calendars have no percentages, graphs, quarter, ISO week or notable days.
- [CalendarLabs](https://www.calendarlabs.com/)' "Day Numbers" calendar is empty.
- [WeeklyDots](https://www.weeklydots.com/) and [Year in Dots](https://yearindots.com/) draw the year as dots, the idea the graphs here borrow, but on an iPhone lock-screen wallpaper refreshed by an iOS Shortcut, not in a calendar, and without the week, month and quarter.

Checked 2026-11-23; WeeklyDots and Year in Dots 2026-11-30.

## Versioning

Releases are the git tags `vX.Y.Z` and their GitHub Releases, a changelog
of the commit subjects. They follow SemVer:
[auto-release](https://github.com/mbologna/auto-release) tags them from the
Conventional Commit types (`feat` minor; `fix`, `perf`, `revert` patch; a
breaking change major). A weekly CI run (Monday 06:00 UTC) tags the next
version when such a commit landed, or a maintenance patch when dependency
updates are waiting; a `fix(security)` commit releases on the push that
brings it. A tag builds nothing. `version` in `pyproject.toml` is a
placeholder and stays `0.0.0`. See the
[versioning standard](https://github.com/mbologna/.github/blob/main/VERSIONING.md).

## Licence

MIT: see [LICENSE](LICENSE).
