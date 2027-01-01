# First 30 pending tasks: repository-side assessment

This is an internal preparation record, not production verification or independent
security review. No deployment environment, real provider account, production
configuration or operator approvals were inspected. No secrets are needed in this
repository, CI output or chat. Task numbers are from `panding.md`; completion is
tracked there, not inferred from this table.

## Scaffold compared with the only known environment

The known environment is the *disposable* CI/development setup, not a selected
production hosting platform. It uses Python 3.11, a non-root container, a local
MongoDB Compose service for development, and synthetic separate replica-set CI
jobs. The development Compose database is standalone and does not provide the
transactions used by authentication. The image disables access logs and proxy
header trust; it does not configure a public reverse proxy, external TLS,
production logging, egress, backups, monitoring, secrets, DNS, a real mailbox or
an official Android release. `pip check` and container health in CI do not prove
compatibility or health on a future host. Actual platform constraints and controls
must be compared once the operator selects an environment.

The container context explicitly includes the present top-level Python modules,
the five named Python package directories and selected build inputs. Unknown
file types and unreviewed nested packages are excluded by default. The
synthetic Docker canary and disposable container smoke passed on
[run #53119319207](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/53119319207)
for the checked fixtures, and a source test requires explicit review for new
runtime resources/packages. Secrets in admitted Python files can still be included. `.gitignore`
and `.dockerignore` cannot remove a secret already committed, copied into an image,
or uploaded elsewhere and do not replace review, a secret scanner and secure
build/secret management. The actual deployment/build pipeline remains unaudited.

## Pending items and boundaries

| Task | Current evidence or next dependency |
|---|---|
| 3 | Scaffold comparison above is against disposable CI only; compare actual chosen platform. |
| 4 | Docker context is restricted to reviewed runtime Python paths and synthetic canary/container smoke passed #53119319207; verify actual release context, artifact, history and platform. |
| 7 | Synthetic `Settings` tests cover required fields and selected invalid values, not real credentials or configuration. |
| 8 | Pinned dependencies and disposable `pip check`; actual OS/runtime and provider compatibility unknown. |
| 10 | Disposable container Mongo-stop/health test exists; actual deployment monitoring and dependencies unverified. |
| 22 | Synthetic settings boundaries and route inventory are not a production security assessment. |
| 23 | Synthetic session/key-change rehearsal passed #53109779119; approved secret store, recovery, real cutover and coordinated production rehearsal remain open. |
| 24 | Must be conducted by an independent qualified reviewer; source tests cannot replace it. |
| 25 | Real Brevo sender/domain and authorized operator needed. |
| 26 | DNS zone access and SPF policy/verification needed. |
| 27 | Sender-provider DKIM record and DNS verification needed. |
| 28 | Controlled inbox, configured provider and actual delivery evidence needed. |
| 29 | Local SMTP rejection paths exist; real provider bounce/rejection behavior and safe test process needed. |
| 31 | Current mail queue is volatile; disconnected synthetic state experiment passed single-node replica tests, but a durable transactional delivery outbox is not implemented. |
| 32 | Recovery needs uncertain-delivery handling, an approved procedure and real provider/operator testing. |
| 40 | `OWNER_CREDENTIAL_CHANGE_DESIGN.md` is not an approved tool or production procedure. |
| 43 | Real price decision belongs to product/operator; seeded values are not approval. |
| 44 | Real plan limits and cost decisions require product and provider evidence; enforcement is missing. |
| 45 | Paid activation policy, authorization and accounting are not implemented. |
| 46 | Owner access policy, authorization boundaries and review remain incomplete. |
| 50 | Future model repositories/routes do not exist; each addition needs validation and behavior tests. |
| 54 | Current route/source inventory and change detector added; future routes, early invalid-request coverage and edge policies remain open. |
| 55 | Shared-database attempt guard exists; external senders and provider-account-wide coverage remain open. |
| 56 | Actual edge/proxy selection and tested controls are not present. |
| 60 | Actual reverse-proxy log collection, configuration and privacy review are unknown. |
| 61 | Loopback Uvicorn tests exercise application and server-error logging with synthetic canaries; actual hosting, retention, platform/agent logs and redaction review are unknown. |
| 62 | Synthetic health probe and optional watcher added; scheduling, deployed monitoring and ownership remain open. |
| 63 | Generic webhook watcher tested against synthetic endpoints; real alerting channel, routing and incident ownership remain open. |
| 64 | Synthetic loopback Uvicorn test checks handled/unhandled errors and truncated streams; actual production proxy/platform failure and error behavior unverified. |
| 67 | Real Brevo sender, controlled inbox and production-like signup test needed. |

For changes to current routes see `ROUTE_ABUSE_INVENTORY.md`. For deployment,
mail, security and operations see `DEPLOYMENT_READINESS.md`,
`MAIL_SEND_BUDGET.md`, `HEALTH_AND_LOGGING.md` and `LAUNCH_CHECKLIST.md`.
