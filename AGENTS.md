# AGENTS.md: day-of-year-calendar

iCalendar feed that shows each day's position in the year (124/365 · 33%) as an all-day event, published on GitHub Pages. User-facing docs: `README.md`.

## Layout

- `src/day_of_year_calendar/`: the package; `day_of_year_calendar.cli:main` is the console
  script `day-of-year-calendar`.
  - `__init__.py`: the feed. Computes each day's numbers, writes the event's
    summary and description, and renders the whole `.ics` (`render_calendar`).
    No I/O.
  - `page.py`: the subscription page, `index.html` (`render_page`).
  - `cli.py`: the `build` and `check` commands, and the only I/O (writing
    the files, fetching the published feed).
  - `__main__.py`: `python -m day_of_year_calendar`, left out of coverage.
- `tests/`: pytest. Keep I/O out of the logic so it tests without mocks.
  - `test_functions.py`: the functions that compute and format each event.
  - `test_feed.py`: the `build` and `check` commands, end to end.
  - `test_golden.py`: the whole feed, byte for byte, against
    `tests/fixtures/golden/<date>.ics` for eight dates.
  - `test_width.py`: every description line from 2024 to 2035 fits
    macOS Calendar's event popover, using the character widths in
    `widths.py`; `measure_widths.py` (macOS only) regenerates that table.

## Conventions

- Conventional Commits, header at most 72 characters. The commit subjects
  that reach main are the changelog: `feat`/`fix`/`perf`/`revert` release, `refactor`,
  `test`, `docs`, `ci`, `chore` don't (a dependency update to runtime files
  goes into the weekly maintenance release). CI lints every commit with
  [commitlint-config-mbologna](https://github.com/mbologna/commitlint-config)
  and rejects `fixup!` commits; pull requests merge with a merge commit.
- Coverage may not drop below `fail_under` in `pyproject.toml`; raise it
  when tests are added, through the template answer so the two stay equal:
  `uvx copier update --defaults --vcs-ref=:current: -d coverage_fail_under=N`.
- Dependencies: `uv add <pkg>`; uv.lock is committed and CI installs it
  with `--locked`. `exclude-newer` keeps releases younger than 7 days out.
  The package itself uses only the standard library (`dependencies` in
  `pyproject.toml` is empty).
- The pre-commit hooks run ruff, mypy and bandit in the project's
  environment (`uv run`): type stubs (`types-requests` and the like) go in
  the `dev` group, `uv add --dev <stubs>`.
- `requires-python` is `>=3.15`, and ruff's `target-version` matches it.
- Nothing reads `version` in `pyproject.toml` at run time: the tags are the
  version.

## Golden fixtures

- `tests/fixtures/golden/*.ics` are the expected feed bytes, CRLF line
  endings included. `.gitattributes` marks `tests/fixtures/**` `-text` so git
  never converts them, and `.pre-commit-config.yaml` excludes
  `^tests/fixtures/` so no hook rewrites them (trailing whitespace, final
  newline). Never edit them by hand.
- After an intended change to the feed, regenerate them with
  `UPDATE_GOLDEN=1 uv run pytest tests/test_golden.py` and review the diff.
- `cli.build` writes the feed with `write_bytes` so the CRLF line endings
  reach the file unchanged.

## GitHub Pages

`main` is what runs: `.github/workflows/ci.yml` (owned by this project, not
the template) deploys it to GitHub Pages on every push to `main`, every
Monday at 06:00 UTC and on a manual run. A tag builds and deploys nothing.

- `python`: the shared python-ci workflow, which runs the tests, on every
  run, pull requests included.
- `auto-release`: on the Monday run, tags the next version and publishes
  its GitHub Release (`dispatch_tag_build: false`).
- `build`: on the default branch only, after `python`, runs
  `uv run --locked --no-dev day-of-year-calendar build --output-dir public`
  and uploads `public/` as the Pages artifact.
- `deploy`: publishes that artifact (`github-pages` environment); the
  `pages` concurrency group never cancels a deploy in progress.
- `freshness`: after `deploy`, and even when an earlier job failed, runs
  `day-of-year-calendar check --max-age-days 8` against the published feed,
  so a broken build or deploy shows up as a stale feed once it is over a
  week old.

Runs on the default branch are never cancelled by a newer one, since they
may be deploying.

## Versioning

Plain SemVer, per the
[versioning standard](https://github.com/mbologna/.github/blob/main/VERSIONING.md):
`vX.Y.Z` tags with a GitHub Release each, a changelog of the commit
subjects. A tag builds nothing.

- Never create, move or delete tags, and never edit a version number to cut
  a release: auto-release tags from the commit types (`feat` minor; `fix`,
  `perf`, `revert` patch; `!` or a `BREAKING CHANGE:` footer major).
- Write Conventional Commit subjects; they decide the next version.
- `version` in `pyproject.toml` is a placeholder and stays `0.0.0`.

## Template

The skeleton comes from https://github.com/mbologna/python-app-template
(`.copier-answers.yml`). Renovate's copier manager opens a pull request
for each template release; resolve conflicts in favour of this project's
code. By hand: `uvx copier update`, then `uv lock` if dependencies changed.
To change an answer: `uvx copier update -d <question>=<value>`.

`README.md` and this file are the project's after the first copy, but keep
the template's skeleton: README's badges, then Development, Why not an
existing tool, Versioning and Licence; here Layout, Conventions, then the
project's own sections, Versioning and Template. The Versioning, Licence
and Template text matches what the template renders for these answers.
The template's `scripts/check-project-docs.py` compares them.
