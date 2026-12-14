# PIVE — Product Intelligence & Commercial Validation Engine

Next.js frontend, FastAPI backend and PostgreSQL, with deterministic scoring, verified email/password accounts and private workspaces. [Accepted PRD](docs/PRD.md) · [Supabase database and Vercel deployment handover](docs/cloud/deployment.md).

Account-management extension: [requirements](docs/auth-release/requirements.md), [release deployment guide](docs/auth-release/deployment.md), [user manual](docs/user-guide/user-manual.md), [printable manual](docs/user-guide/user-manual.html), [field dictionary](docs/user-guide/field-dictionary.csv) and [test pack](docs/auth-release/testing/README.md). Earlier milestone descriptions below are historical records; the new release adds verified signup and email password recovery.

The Supabase database has been built in a dedicated PIVE project. Vercel deployment is owner-managed: import this repository at root `.` and follow the handover for private environment variables and first-owner setup. Local Docker instructions and historical milestone records follow below.

## M8 — retained outcomes and descriptive review

Open http://localhost:3000. Decisions → Calibration and outcomes freezes prospective score/cohort links, records reviewed horizon snapshots and exports versioned descriptive reports. [M8 scope](docs/m8/implementation-contract.md) · [Delivery report](docs/m8/delivery-report.md). Real calibration acceptance requires retained real comparable outcomes; fictional tests never qualify. No score tuning, predictive fit, SaaS, paid calls or VPS deployment.

# PIVE M7 — isolated local staging

M7 staging uses a separate HTTPS stack at https://localhost:3443 with fictional QA data; the main owner app at http://localhost:3000 remains unchanged. [M7 report](docs/m7/delivery-report.md) · [Operations runbook](docs/m7/operations-runbook.md) · [Hostinger gate](docs/m7/hostinger-assessment.md). No VPS deployment or n8n changes.

# PIVE M6 — local test-payment validation

Open Analytics → Payment validation for sanitized test receipts, fictional-cohort mapping and immutable statement reconciliation. Callback/API access defaults to disabled. [M6 scope](docs/m6/implementation-contract.md) · [Test-account checklist](docs/m6/provider-checklist.md) · [Delivery report](docs/m6/delivery-report.md). Real M4/M5 acceptance and Razorpay account testing remain pending. No live payment creation or M7 deployment.

# PIVE experiments and manual analytics MVP

M6 local application using Next.js, FastAPI and PostgreSQL. Start with the [M5 delivery report](docs/m5/delivery-report.md), [M5 contract](docs/m5/implementation-contract.md) and [connector preflight](docs/m5/connector-preflight.md). [PRD v1.1](docs/PRD.md) remains the accepted requirements baseline; [M1](docs/m1/completion-report.md) is a historical release record.

Ten screens: Portfolio, Idea brief, Research, Market, Evidence, Scorecard, Decisions, Experiments, Analytics and Settings. M3 adds reviewed manual research plans, market/competition context, Trends CSV, Ads/YouTube exports and Drive reports with source freshness. M2 adds owner-approved research reservations, mock Gemini/OpenAI extraction, consumer report imports, signed connector jobs/callbacks and reviewed idea-refinement suggestions. Scores remain deterministic and versioned. Live API calls and outbound n8n dispatch are disabled; no purchases, existing n8n changes or remote deployment occurred.

## Local start

Existing owner: sign in with the same email/password; do not rerun owner creation or QA seeding after upgrade.

Requirements: Docker Desktop with Linux containers, Docker Compose, and an available localhost port3000. Nothing is installed on Hostinger. Do not edit existing n8n stacks or attach this project to their networks.

1. Copy `.env.example` to `.env` and replace both placeholders with different URL-safe random database passwords. Keep `.env` private and uncommitted. If this chat already created `.env`, preserve it; values have not been printed.
2. Run `docker compose up -d --build`. This creates only the `pive-m1` project, its own database volume and networks. PostgreSQL/API have no public host ports. The UI binds `127.0.0.1:3000`. Schema migration runs before the API.
3. Create your owner using `docker compose exec api python -m backend.cli create-owner --email YOUR_EMAIL`. Password entry is hidden; minimum12 characters. No email is sent and no public registration route exists.
4. Optional: `docker compose exec api python -m backend.cli seed` creates three clearly fictional offers and PARK snapshots in an empty portfolio. They are QA examples, not market research.
5. Open [the local workspace](http://localhost:3000). Define an offer, add/import evidence, review it, calculate a score and record an owner decision.

If a fictional QA owner remains from an interrupted test, do not start storing real information under it. Follow the isolated QA cleanup instructions in the M1 completion report, or reset the disposable PIVE database only after verifying no real records exist.

## Owner recovery

`docker compose exec api python -m backend.cli reset-password --email YOUR_EMAIL` securely prompts for a new password and revokes all sessions. This command requires local machine/container administrative access; it is not exposed on the internet. After owner-record expiry, run retention purge and create a fresh owner. The policy does not silently preserve identity records forever.

## Evidence format

Use UTF-8 JSON arrays or CSV with matching column names; `measurement` is a JSON-encoded cell in CSV. Full field examples are in [the M1 input contract](docs/m1/implementation-contract.md). Imports have preview/row errors and explicit all-or-nothing commit, followed by separate evidence review. Max10 MiB and10,000 rows. Sources are stored as references; The application never fetches source URLs. Do not put secrets or customer identities in notes; use aggregate counts and stable pseudonyms for independent buyers.

## Developer verification

Python3.14: create a local virtual environment and install `backend/requirements.txt`; install `infra/ops/requirements.txt` for recovery-tool tests, then run `python -m pytest backend/tests -q`. Tests use isolated in-memory SQLite for the portable unit/API suite; PostgreSQL constraints and migrations have separate verification. `cd frontend`, `npm ci`, `npm run typecheck`, `npm run build`. Browser tests use `npm run test:e2e` with an explicitly fictional QA owner/database; never run QA seeding against existing owner data.

For direct local development, set DATABASE_URL and use Alembic to migrate first. The default application database is PostgreSQL. SQLite is a test-only backend, not a silent production replacement. FastAPI runs with `uvicorn backend.main:app --host 127.0.0.1 --port 8000`, Next.js with `npm run dev`. Same-origin API rewriting keeps browser requests on the frontend origin. HTTP cookies may be non-Secure only for documented loopback development; hosting requires TLS/Secure cookies and the later M7 review.

## Retention and operations

All application records, including scores/audits/import originals/owner data, expire within90 days from creation; derived records inherit earlier expiry. Expired data cannot be read, exported or scored. Startup/hourly maintenance and `python -m backend.cli purge` remove expired rows. Source code/specifications are excluded by owner approval. Exports retain expiry metadata; delete external copies at expiry. No external backup system is configured in M1. M8 cannot promise calibration over deleted history.

Research budget shows actual settled and reserved usage against ₹1,500/month and the ₹100 idea target. Mock/manual work costs ₹0. A new local callback signing key may be held in .env; no live provider credentials are required or configured. Paid provider calls and outbound n8n dispatch remain explicitly disabled. See the M2 contract for final billing reconciliation and live-use prerequisites. Ads and other spending require separate authorization.

## Rollback

Stop only this project with `docker compose stop`. Preserve the named database volume and `.env`; do not use `down -v` on real data. Application rollback means rebuilding the previous reviewed source/image while retaining compatible schema and data. `alembic downgrade 0001_manual_evidence` drops M2 research records; `alembic downgrade base` drops the entire schema and is destructive: use only for a verified disposable fixture database or after an explicit export/recovery plan and owner authorization. No live migration rollback was attempted against owner data.

## Research quick start

Select an offer → Research → keep Mock execution → choose research or refinement → approve/reserve → dispatch. Supply a dated source catalog or upload a normalized consumer export for quantitative extraction; no sources produces evidence gaps. Review candidates against originals, promote to pending Evidence, then separately approve Evidence before scoring. Accept wording as a presentation note; accept a material variant as a new version and select it explicitly. Mock niche suggestions are examples, not market findings. [Example consumer export](docs/m2/contracts/consumer-export-example.json).

For isolated browser QA use a separate Compose project/volume and port3100; backend.qa_seed refuses an existing owner. Never seed or clean the main owner database. Source package excludes .env, databases, dependencies and QA session artifacts.

## Market quick start

Select an offer → Market → edit/review/approve a manual research plan. Enter actual source reference/date/window/query/relevance/limitations and confirm retention rights. Import a supported source file or record a competitor/alternative/asking-price observation. Review Trends as relative interest; public activity/advertised price is not buyer demand or sales. For Google Ads groups only, check qualification and overlap before promotion to pending Evidence, then approve Evidence separately. B2B demand still requires verified accounts.

Drive reports require manual file/folder/revision declarations and can be linked to Research with inherited expiry. API folder verification remains disabled until specifically approved. All live M3 collection returns unavailable; no keys are needed for imports. [Fictional formats](docs/m3/contracts/) and [protocol/rights limits](docs/m3/implementation-contract.md). Never load QA fixtures into your real portfolio as market findings.

M3 adds3 immutable tables (26 total). Do not roll back a real database with downgrade commands: M3-only downgrade drops its market records. Disposable rollback checks are isolated. Existing owner uses the same login after additive upgrade.

## M4 methodology status

M4 is started, with [read-only audit preparation](docs/m4/README.md) and [input-dependent status](docs/m4/status-report.md). Three owner-selected real ideas, manually reviewed sources, independent owner reproduction and prospective freeze acknowledgement are required. Fictional seed scores cannot complete M4. The running application includes M5/M6 technical workflows; real M4/M5 operating acceptance remains pending.

## M5 experiment / analytics quick start

Select an offer → Experiments → preregister thresholds, dates, budget, policy and one cohort. Real authorization requires three retained real M4 score audits and owner source/reproduction/readiness acknowledgement; M4 is not complete merely because M5 is implemented. QA fixtures must be explicitly labelled and can never create commercial Evidence. Actions record owner decisions only; they do not start or stop external campaigns.

Analytics → select cohort → preview/commit normalized CSV/JSON source reports → record source-checked reconciliation through a cutoff. Include costs/labour or explicitly documented zeros. Read unmatched/underexposed/statement/refund blockers. Only current real reconciled results can be promoted as pending Evidence; separate owner review and scoring still apply. Corrections append records and a new snapshot. [Formats and fictional example](docs/m5/contracts/FORMAT-NOTES.md). M6 adds a separate test-only signed payment ledger under Analytics; see the current scope above.

M5 added 6 append-only tables; M6 adds 4 more (36 total). Keep the existing pive-m1 volume/.env and owner login. Never downgrade/drop real data; rollback checks run only in disposable QA databases. Browser checks are run in M1–M3 and M5 groups with an isolated QA API restart between them to respect unchanged login/mutation limits. No real experiment, paid API, purchase or deployment is authorized by technical milestone delivery.
