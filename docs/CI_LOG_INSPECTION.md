# Disposable CI log inspection

The manual backend workflow has a `prior-log-inspection` job with `actions: read`
and `contents: read` for its short-lived workflow token. It selects the most
recent completed successful **manual** backend workflow on the same branch,
checks the `tests` and `mongo-integration` job identities and status, and uses
`gh run view --job --log` to retrieve their logs on the GitHub runner. The job
extracts only a fixed backend passing-count marker and the replica no-skips
marker; it never prints raw log lines, URLs, API responses or credentials. Log
downloads use size-bounded temporary files, and failure diagnostics contain only
fixed categories and numeric sizes. The job doesn't inspect arbitrary workflow
runs, artifacts, deployment logs or provider accounts. Its token is read-only
and is not persisted in the checkout; the job runs only for `workflow_dispatch`.

Hosted [#53076419688](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/53076419688)
inspected the prior successful run #53075573442: its annotation recorded 959
backend tests passed and 1,062 disposable replica cases with no skips. This is
not a production, privacy, security, provider or device audit. It inspects an
earlier run rather than its own still-running logs; selecting a completed prior
run avoids claiming current-job results. Absence of a suitable prior run or
access to logs fails this diagnostic closed instead of inventing evidence.

Earlier experimental runs #53072937833, #53073007348, #53073387386,
#53073837346, #53074239299, #53074765717 and #53075166563 had a failing log
inspection job when using direct `gh api` log download. The exact failure was
not established: sanitized diagnostics reported a command failure without raw
response details. Switching to `gh run view --job --log` succeeded in
#53075573442 and #53076419688. GitHub's current action-runtime deprecation
warnings and future access/retention changes remain separate operational work.
