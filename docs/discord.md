# Discord notifications

`collector/discord.py` decides which feed events would become Discord messages. It has no network code, no clock
and no webhook address, and `python3 -B -m collector discord --feed data/feed.json
[--delivery-state data/discord-state.json]` only prints the plan (it reads the two files and writes nothing).
`collector/discord_send.py` posts the planned messages, and only `discord --send` reaches it.
`.github/workflows/discord.yml` calls it after a successful refresh on `main` when the repository variable
`DISCORD_ENABLED` is `true`. The CLI checks the `DISCORD_WEBHOOK_URL` secret only when it has messages to send. Both are the repository
owner's settings, so nothing is posted until the owner sets them.

## What would be sent

| Event type | Message |
| --- | --- |
| `repository_discovered`, `release_published` | one message each, oldest first, at most 5 per plan |
| more than 5 of those | one `[MORE]` message that only counts them and links the site |
| `commits_observed` | one digest per plan: up to 10 repositories, then "and N more" |
| anything else (`fork_discovered`, fork activity, game association changes, stale notices) | never sent, only marked seen |

`[NEW]` and `[RELEASE]` name the repository and the game when the label has strong or medium confidence,
otherwise "game unknown". They include a repository link in angle brackets when available. `[NEW]` can name a
fork and says the game association is inferred. `[RELEASE]` includes the release summary when available.
`[COMMITS]` lists repositories and game labels and links to the site. Repository text (names, descriptions, release tags)
is plain text only. The planner strips controls and links, neutralises mentions, escapes Markdown punctuation and
limits the length. Every payload sets `allowed_mentions` to an empty `parse` list and suppresses embeds.

## Delivery state

`{"format_version": 1, "seen": [event ids], "attempts": {event id: failed sends}}`. An event is skipped while its
id remains in `seen`. With no state the plan records a **baseline**. It marks every event in the feed seen and sends
no messages, so switching notifications on never posts the history. After a send, `apply_delivery` marks the events of delivered
messages seen; the events of a failed message keep a failure count and are tried again on the next plan, and are
given up (seen) after 3 counted failures. `seen` keeps the newest 2000 ids.

The state holds event ids only (already public in the feed). The webhook address is a secret and is never stored
in it, in the repository or in a log.

## Sending

`python3 -B -m collector discord --feed data/feed.json --delivery-state data/discord-state.json --send
--delivery-state-out data/discord-state.json`

- The webhook address comes only from the `DISCORD_WEBHOOK_URL` environment variable, never from an argument or a
  file. It must be exactly `https://discord.com/api/webhooks/<numeric id>/<token>` (no other host, port, user,
  query or path); otherwise the command refuses (exit 2) with wording that names no part of the address. The address
  is never printed, logged or stored.
- With no `--delivery-state` the command writes the baseline state and sends nothing, and needs no webhook. It
  refuses to do that when the output file already exists (a forgotten `--delivery-state` must not reset the state),
  and the output may never be the `--feed` file. The output may be the input state, which is the normal use.
- One verified-TLS POST per message, at least 1 second apart, no redirects, a 20 second socket timeout. A 429 waits
  its `retry_after` once when that is 30 seconds or less, otherwise the run stops. The first message that is not
  delivered ends the run; the rest are not attempted.
- The state is written before the first send (an unwritable path fails first) and again after every message, so a
  crash or a kill loses at most the message in flight.
- What counts against an event's 3 attempts: only a 4xx other than 401, 403, 404 and 429 (`failed`: Discord refused
  that message). A 5xx or a network error (`error`), an exhausted rate limit (`limited`), a rejected webhook (401,
  403, 404: `rejected`) and messages not attempted count nothing, so an outage or a removed webhook does not use up
  the retries; the next run tries again, one request at a time.
- Delivery is best effort. If Discord accepts a POST but the sender times out, a later run can post it again.
- The output lists each message with its result (`ok`, `failed`, `error`, `rejected`, `limited` or `not sent`).
  Exit 0 when every planned message was delivered or none was planned, 3 otherwise, 2 when refused.

## The workflow

`.github/workflows/discord.yml` is a separate workflow from the refresh, so the refresh never holds the webhook
address. It does nothing unless the repository variable `DISCORD_ENABLED` is `true`.

- It starts when a refresh run completes successfully on `main`, and reads `feed.json` from the `feed-state` branch.
  A refresh that failed or was skipped posts nothing.
- The delivery state is the one file `discord-state.json` on the `feed-discord` branch, updated with plain
  fast-forward pushes (never a force push). Runs never overlap (own concurrency group).
- The first run has no `feed-discord` branch: it is a baseline. It posts nothing, needs no webhook and records every
  event now in the feed as seen, so the history is never posted.
- The webhook secret `DISCORD_WEBHOOK_URL` is an environment value of the one step that sends. That step has no
  repository token; the step that pushes the state has the token and no secret.
- A missing or malformed webhook URL makes the CLI exit 2 before sending or writing state. An HTTP 401, 403 or
  404 after a POST is a partial delivery (exit 3). On exit 3, the workflow pushes any state changes before failing.
  If the state push fails after messages were sent, the next run may send them again.
- To turn it on, create the secret and set the variable. A run with no messages can update the state without the
  secret. Removing the variable stops the job. The `feed-discord` branch keeps the state.
