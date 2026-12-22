<p align="center">
  <img src="docs/assets/banner@2x.png" width="1280" alt="ps3rc-feed: automated, unofficial PS3 recompilation activity feed">
</p>

<h1 align="center">ps3rc-feed</h1>

<p align="center">An automated, unofficial activity feed for PS3 recompilation projects on GitHub.</p>

> **No longer updated.** This feed was frozen on 2026-12-21: the scheduled refresh is off, the page shows the last
> collection, and the repository stays online. Corrections and removal requests are still read; see
> [Corrections, removals and security](#corrections-removals-and-security).

<p align="center">
  <a href="https://github.com/undecuple/ps3rc-feed/actions/workflows/tests.yml"><img alt="tests" src="https://img.shields.io/github/actions/workflow/status/undecuple/ps3rc-feed/tests.yml?branch=main&label=tests&style=flat-square&labelColor=161b22"></a>
  <a href="https://github.com/undecuple/ps3rc-feed/actions/workflows/pages.yml"><img alt="pages" src="https://img.shields.io/github/actions/workflow/status/undecuple/ps3rc-feed/pages.yml?branch=main&label=pages&style=flat-square&labelColor=161b22"></a>
  <a href="https://undecuple.github.io/ps3rc-feed/"><img alt="live page" src="https://img.shields.io/badge/live%20page-open-7ee787?style=flat-square&labelColor=161b22"></a>
  <a href="LICENSE"><img alt="MIT licence" src="https://img.shields.io/github/license/undecuple/ps3rc-feed?color=7ee787&style=flat-square&labelColor=161b22"></a>
  <img alt="Python 3.14" src="https://img.shields.io/badge/python-3.14-7ee787?style=flat-square&labelColor=161b22">
  <a href="https://deepwiki.com/undecuple/ps3rc-feed"><img alt="DeepWiki" src="https://img.shields.io/badge/DeepWiki-undecuple%2Fps3rc--feed-7ee787?style=flat-square&labelColor=161b22"></a>
</p>

<p align="center">
  <a href="https://undecuple.github.io/ps3rc-feed/">Live page</a> ·
  <a href="#what-it-is-and-is-not">What it is</a> ·
  <a href="#limits">Limits</a> ·
  <a href="#corrections-removals-and-security">Corrections</a> ·
  <a href="#using-it">Using it</a>
</p>

---

**Live page:** <https://undecuple.github.io/ps3rc-feed/>. It shows real collected data. A scheduled job refreshes it
when that job is enabled (it asks to run hourly, but GitHub starts scheduled runs late and sometimes skips them);
otherwise the data is published by hand. The job has been off since 2026-12-21. The page shows its own collection time.

## What it is and is not

- An automated, unofficial index. Project discovery, game associations, toolkit detection and descriptions may be
  wrong, incomplete or out of date. Those labels are inferred.
- A listing does not mean a project is playable, official, safe or endorsed, and does not verify who wrote it.
  Follow the link and read the project's own pages.
- It reports observed repository activity from public GitHub data, not game compatibility or project quality.
- It does not host game files, binaries or builds.

## Limits

- It is not real time. GitHub starts scheduled jobs when it can, so a refresh can start late or be skipped.
- One refresh makes at most 800 requests. A busy refresh may not reach every repository, and the page says when a
  collection is incomplete.
- Game names, toolkits and descriptions are guesses from public text. Some are wrong.
- A repository is marked removed after at least three consecutive failed fetches if the latest returned 404 or 410.
  It may have been deleted, made private or renamed.
- GitHub can stop a scheduled job in a public repository after 60 days without repository activity. Whether the
  job's own commits to the data branches count is not documented. If the page stops updating, the maintainer
  can re-enable the job in the Actions tab.
- A `freshness` workflow fails when the published manifest is more than 48 hours old, so GitHub's failed-run
  notice reaches the maintainer when refreshes stop.
- It collects public GitHub metadata only. It does not check licences, builds or whether a project works.

## Corrections, removals and security

This is an independent index and is not affiliated with the projects it lists. To correct a game label, ask to
remove a listing, or report a problem, open an issue on
[undecuple/me](https://github.com/undecuple/me/issues) or write to undecuple@proton.me. Do not put a security
report in a public issue; see [SECURITY.md](SECURITY.md).

---

## What exists

- **Live page** in `site/`: a feed, a catalog table, a fork view, a recent view and a games view, with filters, search, sorting by clicking a column
  heading, a stars column, and headings that stay visible while scrolling. Forks with no stars are hidden by default
  if they have no recent commits or are zero commits ahead of their parent. Search or switch them on to see them.
  Details are in `site/README.md`.
  If the page misses a repository, a reviewed change to the config adds a search term or an include entry, and a later collection picks it up.
- **Collector** in `collector/`: a Python standard-library program, developed and tested on Python 3.14. It makes
  read-only GET requests to `api.github.com` with a hard request budget and stops on rate limits.
- **Event model:** repositories are tracked by GitHub repository ID, and the first run is a baseline that creates no
  events. Unknown values stay `null`. Incomplete collection is flagged as incomplete.
- **Forks:** fork networks are followed from configured root repositories. A game association inherited from a parent
  is labelled inherited and unverified.
- **Export:** `export` turns run files into the `feed.json` and `manifest.json` the page reads, and can keep its state
  between runs. See [docs/export.md](docs/export.md).
- **Code map:** layers, data flow, entry points and the test map are in [docs/architecture.md](docs/architecture.md).
- **History:** the `feed-history` branch records events from successful history jobs and manual imports. See [docs/history.md](docs/history.md).
- **Discord:** `discord` prints which Discord messages a feed would produce; `discord --send` posts them to the webhook in `DISCORD_WEBHOOK_URL`. `.github/workflows/discord.yml` runs it after a successful refresh on `main` when the repository variable `DISCORD_ENABLED` is `true`. See [docs/discord.md](docs/discord.md).
- **Atom feed:** the deployed site serves `feed.atom` with the newest new repositories and releases. See [site/README.md](site/README.md).
- **Tests:** offline unit tests in `tests/` run in CI. They block network access.

Nothing posts to Discord until the maintainer creates the `DISCORD_WEBHOOK_URL` secret and sets `DISCORD_ENABLED` to `true`.

---

## Using it

    python3 -B -m unittest discover -s tests

    # request plan only, no network
    python3 -B -m collector collect --config config/sources.json

    # live, read-only GET requests to api.github.com
    GITHUB_TOKEN=... python3 -B -m collector collect --config <your config> --live \
        --max-requests 300 --out data/run-001.json

    # site feed and saved state from the first run, no network
    python3 -B -m collector export --runs data/run-001.json --out-dir data/site --state-out data/state.json

    # next time, take the fetch order from the saved state (see "Fetch order")
    GITHUB_TOKEN=... python3 -B -m collector collect --config <your config> --live \
        --max-requests 300 --out data/run-002.json --previous-state data/state.json

    # apply the new run on top of the saved state
    python3 -B -m collector export --runs data/run-002.json --out-dir data/site --overwrite \
        --state-in data/state.json --state-out data/state.json --stale-after-minutes 1500

A live run needs `--max-requests` and `--out` under `data/`, and either `GITHUB_TOKEN` or `--anonymous`. A token with
no permissions is enough for public data. Put it in the environment of the command and never in a file. The token must
be 1-4096 characters of letters, digits, `_`, `-` and `.`: classic `ghp_` and `github_pat_` tokens fit, and so does the
Actions `GITHUB_TOKEN` (`ghs_` and a dotted text of about 520 characters). Anything else is refused with the allowed
form and the observed length only, never any character of the value. The collector
refuses the placeholder example config. A token GitHub rejects (HTTP 401 on any request) stops the run at once with
stop reason `unauthorized`, prints "token rejected by GitHub (401); check or regenerate the token" and exits 3; such
a run is never published. The live write path uses POSIX file operations, so it targets Linux and macOS.

`data/` is ignored by git. Run files are never committed.

| Exit code | Meaning |
| --- | --- |
| 0 | complete (for `export`: files written) |
| 1 | error (for `export`: an invalid run or state file) |
| 2 | refused |
| 3 | partial, for example stopped by the budget, a rate limit or a rejected token (401) |

`config/sources.example.json` holds fictional placeholders only. `config/sources.json` holds the reviewed roots and
search queries.

---

## Sources config

`config/sources.json` is the reviewed config the scheduled job uses. `config/sources.example.json` shows every key
with fictional placeholders only; a live run refuses any config that still uses one of them. Every key is checked
strictly (types, lengths, counts, no unknown keys, no control characters), and error messages name paths and counts,
never values from the file.

- `queries`: GitHub search queries, at most 50. An entry is a plain string, or `{"q": "<query>", "require_any":
  ["term", ...]}`: a result is then kept only when its `owner/name` or its description contains at least one term
  (plain substring, case-insensitive, name and description matched separately). Both come with the search result,
  so a result left out costs no request; it is not recorded in the run, and the number left out is the search
  entry's `filtered_out` and the run's `collection_report.filtered_out`. Terms: 1 to 50 per query, 1 to 64 printable
  characters each, single inner spaces only, no duplicates. Pick terms that name the game, not the word the query
  searches for (a `helghast` query must not use `helghast` as a term, or every result passes), and never list
  repository names as terms: use `include` for one repository.
  A code query is `{"kind": "code", "q": "<code search query>"}`, with an optional `require_any` matched the same way
  against the name and description of the repository holding the file. It asks GitHub's code search (`GET
  /search/code`) and finds repositories by a file they contain, for example one that vendors a licence file without
  naming the toolkit in its name or description. Its entry in the run says `"kind": "code"`; that records how the
  repository was found, not that it is a recompilation. Code search needs a token: with `--anonymous` code queries are
  left out of the plan (it says how many in `skipped_code_queries`) and not asked, and the run is incomplete (the
  search entry says `"skipped": "no_token"`, the report counts `skipped_searches`). Code search has its own rate limit
  (about 10 requests a minute), separate from the search limit, so either running out leaves the other kind going.
  On code search, a 403 with `retry-after` or a 429 can be retried up to twice (three attempts in all) if GitHub
  does not report zero requests left in the rate-limit bucket. If the limit persists, only code search stops.
  A 403 or 429 with `retry-after` and zero requests left in the bucket stops the run. Before the first retry the
  collector waits `retry-after` seconds, or 5 seconds when the answer has none; before the second it waits the larger
  of the new `retry-after` and twice the first wait, plus up to 1 second of random jitter. No single wait is longer
  than 30 seconds: a `retry-after` above 30 is not waited for, and the code search gives up at once. All code search
  waits of one run together stay within 60 seconds; a wait that would pass that is not made. Each retry counts in
  the request budget and is logged like any other request, and when the budget is spent nothing is waited for. When
  the collector gives up, it marks that code search and the later ones incomplete and goes on with the repository
  searches and fetches. A secondary limit anywhere else still stops the run.
  Use a plain string for an `in:readme` query that relies on README text. `require_any` checks only the repository
  name and description.
- `roots`: `{"repository_id", "full_name"}` repositories whose fork network is walked.
- `include`: `{"repository_id", "full_name"}` repositories fetched even when no search or fork walk returns them.
  They use the same requests as other candidates (metadata by id, commits, releases, README), with no extra lookup.
- `deny`: `{"repositories": ["owner/name", ...], "owners": ["login", ...]}`, matched case-insensitively against the
  name the listing gave, before anything is fetched. Denied ids are left out of the run's listings and counted in
  `collection_report.denied`. Roots and included repositories cannot be denied (the config is refused).
  `export --config` also removes a denied repository and its events from the saved state and the feed, so a
  repository found before it was denied leaves the page and the next history append; the history archive keeps the
  lines already written.
- `max_requests`, `max_repositories`, `commit_window_days`, `readme_bytes`, `page_caps` (`search`, `code` (1 to 3,
  default 1), `forks`, `commits` pages per listing): the budget. Each repository can take three requests for metadata,
  releases and the README, plus up to `page_caps.commits` commit pages. Candidates past `max_repositories` are reported
  as not fetched.

### Fetch order

When there are more candidates than `max_repositories` (or the budget stops the run), the order decides which are
left out. It is deterministic and needs no network:

1. Roots and `include` entries, ascending id. The config names them, so they always come first.
2. Candidates never attempted before, newest (highest) id first, so a newly found repository is fetched first.
3. Candidates attempted before, oldest last attempt first, ties by ascending id. A repository left out of one run
   is among the first of the next, so the cut rotates.

"Attempted before, and when" comes from `--previous-state <state .json under data/>`: the state `export --state-out`
keeps. Only its repositories' `last_attempted_refresh_at` values are read, and the file is never written. It follows
the `--state-in` path rules; a missing or unusable file is refused before any request (exit 2, or 1 for a file that
is not a valid state), and `--out` may not name it. Without the flag every candidate counts as new, so the order is
roots and `include`, then newest id first, and the same repositories are left out every run. The request plan, the
`--recorded` plan and the live summary carry `previous_state` (`known_repositories`, `last_run_at`) when the flag
is given. The refresh job runs `collect --previous-state data/state.json`, then `export --state-in data/state.json
--state-out data/state.json --overwrite` with the new run.

A repository left out is simply absent from the run: the run is partial (`complete` false, `not_fetched` counts
it), the export keeps its previous values, and it is listed as not refreshed, not as failing. When more new
repositories turn up every run than there are free places, the lowest new ids wait until fewer new ones arrive.

GitHub answers 409 on the commits listing of an empty repository, but a 409 can also mean the repository is
temporarily unavailable. Such a repository is recorded with no commits and `commits_complete` false (zero is not
taken as certain), counted in `collection_report.commits_unavailable`, and does not make the run partial; any other
incomplete commits listing (a page cap, dropped items) still does.

### Reviewing a change to `config/sources.json`

1. Run `python3 -B -m collector collect --config config/sources.json` (no network): the config must load, and the
   plan lists one search per query (`/search/code` for a code query), one forks walk per root and one metadata
   request per root and include entry.
2. Keep `max_requests` under the token's hourly limit with margin (the job's built-in token allows 1000 requests an
   hour, search 30 a minute, code search 10 a minute). For discovery, count up to `page_caps.search` requests per
   repository query, `page_caps.code` x 3 per code query (including two retries per page), and `page_caps.forks` per
   root. Add `max_repositories` x (3 + `page_caps.commits`) for fetches.
   The committed config has no code queries. Its worst case is 6 searches x 3 + 1 root x 10 + 190 x (3 + 3) =
   1,168 requests, above its 800-request cap, so a busy run stops on the budget before it fills every slot.
   `--previous-state` costs no requests. If the candidates stay the same, the second run uses the first run's state,
   and both runs fill all 190 fetch slots, two runs can reach up to 380 candidates minus the roots
   and `include` entries, which take a slot in both runs.
3. For a new or changed `require_any`, list which repositories of a recent run file the terms keep and which they
   drop, and say why for every borderline case. Terms describe the game; repository names are not terms.
4. Update the expectations in `tests/test_sources_config.py` in the same change, and run the tests.

## Game aliases

Game names come from `config/games.json`, a reviewed list of games. Each entry has a `key`, a `title`, `aliases` and
optionally `name_patterns` and `platform`. An alias matches whole words, ignoring case and accents, in the repository
name (split on `-`, `_`, `.`, camelCase and between letters and digits), then the description, then the README title;
the first of these with a match wins, and the longest alias wins inside one of them, so "gow" never matches "gowild"
and "infamous 2" wins over "infamous". A name pattern must match the whole repository name, `*` standing for one word.
A match on the name or description has confidence `strong`, on the README title `medium`, and the feed records the
alias that matched (`matched_alias`). For a fork, its own name or description match comes first, then the nearest
tracked ancestor's reviewed match, then its own README match or eligible heading. If none applies, it can inherit
an unreviewed name from a tracked ancestor. With no tracked parent chain, a copied root heading can also lead to
inheritance. An eligible first README heading can supply an unreviewed name with confidence `low`, which the page may
hide. Generic headings and headings that restate the repository name are skipped as fallbacks.
An alias-list edit that moves an existing match to a different key can emit `game_association_changed` when both
runs used the list. A title change for the same key is silent.

To add a game, open a pull request that adds one entry: aliases that name only this game, written as they appear in
repository names or descriptions, and a name pattern for a name too short to be a safe alias. The loader refuses
unknown keys, duplicates (also across entries and spellings), markup, control characters and oversized lists. Then:

1. Run `python3 -B -m collector games` (offline): the file must load.
2. With a state saved by `export --state-out` under `data/`, run
   `python3 -B -m collector games --state data/state.json` to print every repository whose label would change. Say
   why in the pull request for each change that is not obviously the same game.
3. Update the expectations in `tests/test_games.py` and run the tests.

## Search terms and the relevance filter

Searching for game names also matches unrelated repositories. A search for a word like "killzone" returns trading
scripts, class projects and profile pages next to the few repositories about the games. A query can therefore list
`require_any` terms, and only results whose name or description contains one of them are kept. The rules are in
"Sources config" above.

---

## Scheduled refresh

`.github/workflows/refresh.yml` refreshes the feed on GitHub runners with the built-in token. It runs only when the
repository variable `REFRESH_ENABLED` is `true`. Until the maintainer sets it, every job is skipped and the page keeps
the data published by hand.

The schedule asks for a start at 17 minutes past every hour, and a run can also be started by hand from the Actions tab.
GitHub treats scheduled starts as best effort: the gaps between published runs have been several hours (3.9 to 13.0
hours, measured in November 2026), so do not expect a fresh page every hour. One run:

1. Collects with `--max-requests 800`.
2. Exports on top of the state saved by the previous run.
3. Checks the run. An abnormal stop publishes nothing: when the run stopped for anything but the request budget
   (`rate_limited`, `search_rate_limited`, `code_search_rate_limited`, `network`, `unauthorized`) or the feed lists no repositories,
   the collect job prints the reason and fails, and nothing is pushed or deployed.
4. Saves `state.json`, `feed.json` and `manifest.json` on the `feed-state` branch. Each run replaces the branch with
   one commit. Run files are never committed. A feed with under half the repositories of the committed
   `site/data/feed.json` is refused.
5. Runs the site tests, builds and uploads the page with the new feed, and deploys it in a separate job (up to three attempts, 30 and 90 seconds apart), except after a first run.
6. Adds the run to the `feed-history` branch, on a first run too. This job runs beside steps 4 and 5, and its
   failure does not stop them.

A run makes at most 800 requests, and 24 runs a day (the most the schedule can ask for) make at most 19,200.
The concurrency setting keeps runs from overlapping (a run takes about 6 minutes), and the schedule asks for at most one
start an hour, so a normal hour stays under the token's limit of 1,000 requests an hour. A run started
by hand adds up to 800 more, and the collector stops when it reaches a rate limit.

Code search on the Actions token: its secondary limit is observed, not documented. GitHub publishes no figure for
the built-in token, so the collector's handling follows what live runs showed. The first code search request
answered 429 with `retry-after: 2` in one run and `retry-after: 12` in the next, with 10 code search requests left
both times. The collector now waits up to 30 seconds per retry, retries at most twice and waits at most 60 seconds
in a run, which fits in the collect job's 45 minute timeout. When the limit persists, the code search entry is
incomplete and the rest of the run is published.

The first run finds no `feed-state` branch. It then starts from an empty state, so its feed is a baseline with no
events. It pushes `feed-state` but does not deploy. After the first run, review `feed.json` on the `feed-state`
branch, then deploy it by starting the `pages` workflow by hand (Actions tab, `pages`, Run workflow). It also
runs on pushes to `main` that change `site/**`, `.github/workflows/pages.yml` or `.github/scripts/overlay_feed.py`.
It uses the `feed-state` feed when it passes all overlay checks and uses the committed `site/data/` otherwise.

---

## History

The `feed-history` branch keeps events from successful history jobs and manual imports. It also keeps each change
of a repository's name, stars, commits in the last 30 days, category, archived and fork flags, and last commit time.
Events and snapshots use separate monthly files under `events/` and `snapshots/`. The history job can run on a
scheduled or manually started refresh. It uses the `history` command and pushes the result with normal commits.
The format, the size limits and the rotation rules are in [docs/history.md](docs/history.md).

---

## How AI was used

Most of the code, tests and documentation were developed with AI agent assistance under the maintainer's direction.
A person reviews each change, and it must pass CI before it is merged. The page labels what the data is.

---

## Related projects

- [ps3recomp](https://github.com/sp00nznet/ps3recomp), the toolkit whose fork network the collector follows.

## Licence

[MIT](LICENSE). The banner and social preview are text-only renders set in IBM Plex Mono (SIL Open Font License 1.1).
