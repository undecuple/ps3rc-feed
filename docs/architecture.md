# Code map

How the code is laid out, how data moves through it, and where to start when you change something.
Python 3.14 standard library only for the collector; Node 20 or newer (no dependencies) for the site and its tests.
Failures seen and measurements from running it: [operations.md](operations.md).

## Layers

```mermaid
flowchart TB
  subgraph net["Collector network code"]
    github["collector/github.py<br/>HTTPS GET to api.github.com"]
    dsend["collector/discord_send.py<br/>HTTPS POST to one webhook"]
  end
  subgraph drive["Driving"]
    cli["collector/cli.py<br/>commands"]
    collect["collector/collect.py<br/>searches, fetches, run file"]
  end
  subgraph pure["Pure: no network, no clock"]
    schema["schema.py<br/>strict JSON checks"]
    store["store.py<br/>state file"]
    events["events.py + model.py<br/>diff run vs state, event ids"]
    forks["forks.py<br/>fork network"]
    games["games.py<br/>alias matcher"]
    catalog["catalog.py<br/>catalog + sorting"]
    text["text.py<br/>escape untrusted text"]
    export["export.py<br/>feed.json, manifest.json"]
    history["history.py<br/>feed-history archive"]
    discord["discord.py<br/>plan messages"]
  end
  subgraph site["Static site - site/"]
    terminal["terminal.js<br/>views, commands, joinData"]
    app["app.js<br/>page glue, fetch feed"]
    render["tools/render_static.js<br/>tools/render_atom.js"]
  end
  cli --> collect --> github
  cli --> events & export & history & discord
  collect --> schema
  events --> store & forks & games & text & model
  export --> catalog
  cli --> dsend
  export -. feed.json .-> terminal
  export -. feed.json .-> render
  app --> terminal
```

In the Python collector, only `github.py` and `discord_send.py` open connections. Repository text is untrusted, so it
passes `text.escape_text` before it reaches a renderer-facing field. The Python tests block sockets at import
(`tests/helpers.py`), and a test checks that `discord.py` has no network or clock code.

## Data flow of one refresh

```mermaid
flowchart LR
  cfg["config/sources.json"] --> collect
  api["(GitHub API)"] --> collect["collect --live"]
  collect --> run["run file<br/>data/run-*.json"]
  prev["state.json<br/>feed-state branch"] --> collect & export
  aliases["config/games.json"] --> export
  run --> export["export<br/>apply run -> events"]
  export --> state2["state.json"]
  export --> feed["feed.json<br/>manifest.json"]
  feed --> hist["history<br/>feed-history branch"]
  feed --> pages["GitHub Pages<br/>index, static.html, feed.atom"]
  state2 --> stbranch["feed-state branch"]
  feed --> dplan["discord plan<br/>not enabled"]
```

1. `collect` (cli) runs the configured searches and fork walks within a request budget and writes one run file.
   With `--previous-state`, it uses the saved observations for fetch order and skips commits and README requests
   when `pushed_at` and the default branch match a known value, the commits baseline is done, and the last repository refresh was ok.
   Metadata and releases are still requested for these repositories. The run records `unchanged_since_previous`
   for each skip and `collection_report.unchanged_skipped` counts them.
2. `export` loads the saved state (or starts empty: the first run is a baseline and emits no events), applies the run
   through `schema.validate_run` and `events.apply_run`, builds the catalog and writes `feed.json`, `manifest.json`
   and the new state. Runs with skips need matching observations, either from `--state-in` or from earlier runs
   in the same replay. Skips carry forward the previous commits and README excerpt.
3. The workflow checks the output before anything is published. `publish-state` saves the state to `feed-state`,
   and `publish-history` updates `feed-history` independently. The page is built after `collect` and `publish-state` succeed and deployed in a
   separate job; both skip the first refresh.
4. The deploy step renders `static.html` and `feed.atom` from the feed (`site/tools/render_*.js`).

## Control flow of the workflows

```mermaid
flowchart TB
  cron["schedule 17 * * * *<br/>best effort"] --> refresh
  subgraph refresh["refresh.yml - runs only when REFRESH_ENABLED is true"]
    c["collect"] --> ps["publish-state"]
    c --> ph["publish-history"]
    c --> b["build-site<br/>skips the first refresh"]
    ps --> b
    b --> d["deploy<br/>three attempts"]
  end
  refresh -- completed --> disc["discord.yml<br/>not enabled"]
  push["push to main (path-filtered)"] --> pages["pages.yml<br/>test, build, deploy site"]
  manual["manual dispatch"] --> pages
  pr["push to main / pull request"] --> tests["tests.yml<br/>unittest + node --test"]
```

## Entry points

| Entry | Where | What it does |
|---|---|---|
| `python3 -m collector <cmd>` | `collector/__main__.py` to `cli.main` | `dry-run`, `collect`, `export`, `history`, `games`, `discord` (see `python3 -m collector --help`) |
| Page | `site/index.html` loads `app.js`, `terminal.js` | the terminal-style views |
| Static list | `node site/tools/render_static.js <feed> <out>` | one HTML file, no script |
| Atom feed | `node site/tools/render_atom.js <feed> <out>` | newest 100 discovered/release events |
| Browser check | `sh site/tools/browser_check.sh` | headless Chromium, local only |
| Banner images | `python3 tools/render_banner.py` | rewrites `docs/assets/banner.png` and `banner@2x.png` from the IBM Plex Mono file; `--check` compares |

## Modules

| File | Job |
|---|---|
| `schema.py` | strict schemas for run files, state and events; bounded text |
| `store.py` | persisted observation state, canonical JSON |
| `model.py` | event types, deterministic ids |
| `events.py` | diff a run against the state, noise controls, baseline rule |
| `forks.py` | ancestry, inherited game and toolkit labels, comparisons |
| `games.py` | reviewed alias list matcher (`config/games.json`) |
| `catalog.py` | catalog view, null-aware sorting |
| `text.py` | escaping of untrusted text |
| `export.py` | state to `feed.json` / `manifest.json` |
| `history.py` | append-only archive (`docs/history.md`) |
| `discord.py` / `discord_send.py` | plan messages / send them (docs/discord.md) |
| `github.py` | read-only client with URL and redirect checks, rate-limit handling |
| `collect.py` | drive the client, adapt responses to the run format |
| `paths.py` | repository paths |

## Build and test map

| What | Command | Where |
|---|---|---|
| Python tests | `python3 -B -m unittest discover -s tests` | `tests/` (fixtures in `tests/fixtures/`, helpers in `tests/helpers.py`) |
| Site tests | `cd site && node --test` | `site/*.test.js`, fictional data in `site/testdata/` |
| Browser check | `sh site/tools/browser_check.sh` | needs Chromium; not run in CI |
| Dry run, no writes | `python3 -m collector dry-run tests/fixtures/<file>` | |

`tests.yml` runs the Python tests and `node --test` in separate jobs on pushes to `main` and pull requests.
`pages.yml` runs the site tests before it deploys. Deployment copies the interactive assets directly and generates
`static.html` and `feed.atom`.

## Where to change what

- A new event type: `model.py`, `events.py`, `schema.py`, then `export.py`, `site/terminal.js` and the renderers.
- A new game name: `config/games.json` only (reviewed through a pull request), then `python3 -m collector games`.
- A new search: `config/sources.json`; the request budget is in the same file.
- A new site view: `site/terminal.js` (logic, tested in `terminal.test.js`) and `site/app.js` (glue).
- A workflow change: `.github/workflows/`; actions are pinned to full commit hashes, `tests/test_workflows.py` checks them.
