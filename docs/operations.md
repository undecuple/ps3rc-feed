# Operating notes

What has gone wrong or been measured while running the feed. Dates are UTC.

## Pages deploy: `No artifacts named "github-pages"`

`actions/deploy-pages` has failed right after a successful upload, with `No artifacts named "github-pages" were found
for this workflow run` and `Fetching artifact metadata failed`.

- 2026-11-29: the first attempt failed and a second one in the same run succeeded.
- 2026-12-03 (run 47041007064): both attempts, one directly after the other, failed. Later runs passed unchanged.

Since #72 the upload is in its own job and `deploy` tries three times, 30 and 90 seconds apart. The three runs
checked right after that change all deployed on the first attempt, so the retries have not run yet and it is not
known whether the split removes the failure.

The error text of a failed job is also in its check-run annotations
(`gh api repos/OWNER/REPO/check-runs/JOB_ID/annotations`).

## Request budget

| Run | Listed | Requests | Not fetched | Skipped as unchanged |
|---|---|---|---|---|
| 2026-12-02 | 565 | 800 of 800 | 308 | (no skipping yet) |
| 2026-12-07, run 47922522182 | 604 | 800 of 800 | 322 | 0 |

The second row is the first run with the skip rule (#70). A skip needs a saved `pushed_at` from an earlier run, so
savings can start only with the run after it. They are not measured yet.

## Schedule

The workflow asks for an hourly run. Over 43 gaps between published runs, measured on 2026-11-26, the median was
7.8 hours (shortest 3.9, longest 13.0). `freshness.yml` fails when the published feed is more than 48 hours old.

## Request cap after the state trim

After #74 the state file is about 29 MB (66 MB before). The first two refreshes on that code used 520 and 466 of 800
requests and skipped 136 and 160 unchanged repositories, with about 343 repositories still not fetched. The limit
was then `max_repositories` (190), not the request budget. It was not raised.

## Frozen

The refresh and the freshness check were switched off on 2026-12-21 by setting the repository variable
`REFRESH_ENABLED` to `false`. To run again, set it back to `true`; nothing else needs to change. The last page stays
up and shows its own collection time.

## Workflow tests read the files as text

`tests/test_workflows.py` does not parse YAML. A new job is not covered by the checks written for the old ones: add
its name, `needs`, condition and permissions there, and add a mutation that the new check must reject.
