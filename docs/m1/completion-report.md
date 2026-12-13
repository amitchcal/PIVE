# PIVE M1 completion report

Prepared12 December2026. Scope: PRD v1.1 and the owner's explicit M1 authorization, including the approved retention lifecycle and local account setup/recovery choices. **M1 technical acceptance is GO for local manual-evidence use. M2 has not started.** This is not a commercial GO for any idea or a deployment approval.

## Delivered application

The project now contains a responsive Next.js frontend, FastAPI backend, PostgreSQL database, isolated local Docker Compose setup, versioned Alembic migration, pinned Python/npm dependencies, tests and an operator README. Only the UI binds a host port, at127.0.0.1:3000; API/database remain inside PIVE networks. No existing n8n stack or Hostinger configuration was changed.

| M1 screen | Implemented behavior |
|---|---|
| SCR-01 Portfolio | Create/archive/restore, search/type/geography/stage/PCVI/ECI/spend filters, comparison with rule/cutoff information |
| SCR-02 Idea brief | Buyer/problem/outcome/original text/offer/price/currency/geography/delivery/channel/assumptions/budget; material edits saved as offer versions |
| SCR-04 Evidence | Manual observations/source references, bounded UTF-8 CSV/JSON preview and explicit commit, row errors, source hashes/original import preservation, review/reject/conflict/withdraw/supersede and duplicate controls |
| SCR-06 Scorecard | Ten accepted deterministic criteria, Decimal boundaries, null unknowns, points/ECI/coverage/upper bound, selected bundles, cutoff, frozen inputs/hash and historical score selection |
| SCR-09 Decisions | Computed eligibility/blockers, separately recorded owner decisions/reasons/exception scope; failed gates cannot be overridden into computed GO |
| SCR-10 Settings | Access/retention policy, rule version, allowance/zero usage, unavailable connector states, audit and retained-data export |

Single-owner email/password access uses Argon2id hashes, server-side hashed session tokens, CSRF/same-origin checks, mutation/login rate limits,30-minute idle and12-hour absolute sessions. Local CLI setup/reset is tested; reset revokes sessions. No public signup or email service was added. HTTP non-Secure cookies are restricted to loopback development; internet hosting is outside this acceptance.

All application records expire within90 days from creation, with earlier source/parent expiry inherited by derived records. Expired records are inaccessible immediately and physically purged at startup/hourly or by local command. Source code/specifications are excluded by owner approval. There is no indefinite score/audit/aggregate exception. External exported files retain expiry metadata and require owner deletion; M1 does not claim remote deletion of independent copies or provide a backup service.

## Scoring and contract reconciliation

Rule identifier is `pive-1.1-m1.1`, with the scoring module SHA256 stored on calculated results. Accepted changes include continuous percentage bands; exact75% near-expiry boundary;180-day recent-spending default; five independent consumer buyers for economics; complete repeatability cases; independent account/buyer checks; preregistered exposure; consistent financial denominators; reviewed quality and cutoff reconciliation; and PARK/NO-GO/scale/pilot/PIVOT precedence. Wording and tagline polish do not influence the formula.

Numerical GO/NO-GO eligibility is separate from final owner decisions. Backend checks approved evidence, offer scope, sample/exposure/quality/recency and commercial facts; owner readiness attestations cannot substitute for paid evidence. Exceptions never mutate the computed score or launch spending. Historical snapshots remain unchanged while retained.

The active [implementation contract](implementation-contract.md), [OpenAPI](contracts/openapi.json), [database schema](contracts/schema.sql), [evidence schema](contracts/evidence-input.schema.json) and [rule registry](contracts/rules.json) supersede M0 candidate contracts for implemented M1 behavior. There are13 domain tables and26 API paths. Future commercial/connector entities are not prematurely scaffolded. The active vault contains33 stories and the matrix36 requirements, with M1 completion and future scope distinguished.

## Executed verification

| Check | Final result |
|---|---|
| Python unit/API/CLI suite | **243 passed,0 failed,0 skipped** |
| Original count/ratio boundary vectors |158 executed against the actual classifier, included in the243 tests |
| Browser acceptance | **2 passed,0 failed,0 skipped** using Chromium against the local PostgreSQL-backed application |
| PostgreSQL runtime/integrity/snapshot checks | **10 passed,0 failed**, including actual rejected UPDATE/premature DELETE probes |
| Disposable PostgreSQL migrations | **3 passed,0 failed**: upgrade, downgrade, re-upgrade; application database not rolled back |
| Frontend TypeScript and production build | Passed; final Compose frontend image built successfully |
| Compose validation/start | Passed; own database healthy; migration head0001_manual_evidence |
| Visual review | Desktop and390-pixel mobile portfolio screenshots inspected; native table/navigation scrolling supports narrow screens |

The browser journey creates an offer, uploads/commits JSON evidence, approves a source, calculates a score, verifies unknown criteria, rejects a forced GO, records PARK, inspects settings/audit and returns to portfolio. The second test verifies mobile navigation/logout/session exclusion. Portable API tests use isolated SQLite; separate checks verify actual PostgreSQL roles/triggers and migrations. The suites are reported separately rather than mislabelled as one homogeneous test count.

Three independently hand-expected seed snapshots were audited: digital, course and B2B offers with no evidence each yield PCVI0, ECI0, coverage0, upper100 and PARK. The separate complete fictional worked example reproduces PCVI72/ECI75 across ten nonmissing criteria. Seed data is not real research or sales. One non-failing upstream Starlette/httpx TestClient deprecation warning remains; installed versions are pinned. Browser tooling also emitted a non-failing color-environment warning.

Detailed results are in [verification.json](verification.json), [PostgreSQL checks](postgres-checks.json), [migration checks](migration-checks.json) and [QA cleanup](qa-cleanup.json). Failed intermediate test runs were corrected and rerun; the counts above describe final runs.

## Local handoff

Fictional QA account/data were removed after acceptance by a guarded cleanup that refuses real owner/non-fictional/non-fixture data. The schema and local services remain available, with no default owner password. To begin:

```powershell
cd C:\Amit\Projects\PIVE
docker compose exec api python -m backend.cli create-owner
```

Enter your email and password locally when prompted. Then open [the workspace](http://localhost:3000). Optional `docker compose exec api python -m backend.cli seed` adds three clearly fictional examples to an empty owner portfolio. Never enter a password in chat. Full startup/recovery/retention/rollback instructions are in the project README.

## Boundaries and remaining risks

All external integrations remain unavailable/untested: Gemini, OpenAI, Google Ads, Trends API, YouTube, Drive, Meta, FlexiFunnels, GA4, Forms/Sheets, Razorpay, DataForSEO and n8n jobs. M1 makes no provider calls; actual/reserved research API spend is0. Budget reservation enforcement belongs to M2. Experiment/traffic analytics, payment ledger/refunds/webhooks, real idea validation, backups/restore/load verification, TLS/VPS deployment and calibration remain future milestones.

Manual source grades, overlap groups, buyer pseudonyms, financial aggregates and readiness attestations depend on truthful owner review. M1 cannot independently prove primary-source authenticity, actual payments or refund reconciliation; M5/M6 add the relevant financial ingestion/reconciliation capabilities. Do not label manually supplied intent/browser events as paid revenue. Source URLs are stored only; there is no M1 fetching/scraping capability. No AI idea-refinement calls or Gmail OAuth were added.

The90-day policy can remove evidence before90-day outcome comparison and limits M8 calibration. External export copies and future backups require expiry handling. Rate limits are process-local and must be revisited before multi-instance/internet hosting. No external penetration test, live-provider test, Hostinger capacity check, staging restore or public release is claimed. This is a local MVP acceptance, not approval to expose it publicly.

## Files and rollback

Implemented source groups: `backend` application/security/storage/scoring/CLI/migrations/QA/tests; `frontend` six-screen UI/styles/config/lockfile/Playwright tests; `infra/init-db.sh`; `compose.yaml`, `.env.example`, ignore files, Alembic config and project README; active `docs/m1` contracts/results/report, authorization, vault and traceability. A manifest lists exact packaged files/hashes; runtime `.env`, virtual environments, node_modules, build outputs and QA databases are excluded from the source archive. Original PRD Word files and M0 package remain preserved.

Rollback: stop only the PIVE Compose project; retain its database volume. Rebuild a previous reviewed app image/source with a compatible schema. Schema downgrade is destructive and was verified only on a newly created disposable QA database; do not downgrade real owner data without an explicit recovery plan. No existing n8n service, unrelated local database or remote infrastructure was rolled back.

**Stop condition met: M1 only. M2 requires a subsequent explicit request.**
