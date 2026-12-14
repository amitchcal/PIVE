# Account management, application QA and manual delivery

14 December 2026 · [Approved scope](requirements.md)

## Delivered

- Verified new-user signup, private workspaces, generic forgot-password acknowledgement, single-use email recovery, authenticated password change, password confirmation and Show/Hide controls.
- New-password rule: 8–256 characters after leading/trailing whitespace removal; uppercase, lowercase, digit and special character required. Existing credentials remain compatible. Current-password checks, CSRF/exact-origin checks and rate limiting remain enforced; resets/changes revoke all account sessions and outstanding reset links.
- Additive migration `0008_account_auth` with expiring hashed challenges, minimal row-lock privileges, immutable trigger, private RLS, retention integration and backup exclusion. No account passwords or domain data reset.
- Whole-application Playwright agent report: **12 application journeys + 1 manual rendering test passed**, zero final failures; **33 granular cases** with inputs, expected and actual results, fictional fixture data, six visually reviewed screenshots and a reproducible isolated harness. [Browser execution report](testing/execution-report.md), [cases](testing/test-cases.csv), [actuals](testing/actual-results.csv), [data](testing/fixture-data.json).
- [User manual](../user-guide/user-manual.md), [printable HTML](../user-guide/user-manual.html), [296-entry field/control dictionary](../user-guide/field-dictionary.csv), [validated sample idea](../user-guide/sample-idea.json). Covers every menu, account screen, field, measurement/import structure, financial units, outputs and operating limits.
- [API contract](api-contract.json), [requirements/story traceability](requirements.md), [deployment guide](deployment.md), [reviewed additive SQL](migration-reviewed.sql).

## Verification

| Check | Result and scope |
| --- | --- |
| Full backend regression | 517 passed, one upstream Starlette/httpx deprecation warning |
| Final focused account/CLI/cloud/SMTP suite | 63 passed, overlapping the full suite; includes seven newly added SMTP checks |
| Final API/settings/SMTP check | 27 passed after updating authentication metadata; overlaps the suites above |
| Private-schema PostgreSQL/API checks | 17 passed, including concurrent reset consumes exactly once, cross-account blank portfolio, immutable token records and session revocation |
| Migration upgrade/downgrade/re-upgrade | Five checks passed, only disposable database touched |
| Production Next.js build and TypeScript | Passed with Vercel mode enabled; no deployment performed |
| Playwright | 13 tests passed; counts separate from granular case inventory/backend tests |
| Actual Supabase schema verification | Revision0008, 42 RLS tables (39 domain + 2 operational + metadata); browser-role access denied; retention active; original account count preserved |
| Supabase issues | Security, performance and health checks complete, no warning/critical issues |

Full-suite and focused-suite counts overlap and must not be added. Browser tests used current source in isolated development containers; production build verification is separate. Real integration/commercial acceptance is not established by fictional tests. [Cloud verification](cloud-verification.json) records safe metadata without user identifiers or secrets.

## Defects resolved during QA

Mobile account-layout overflow; verification/reset links followed in the same or already-signed-in tab; PostgreSQL row locking requiring a minimal column UPDATE grant; fresh-install retention-function duplication and optional local database roles. Final private-schema concurrency and browser reruns passed. Raw token-bearing failure traces remain private.

## Deployment readiness and remaining dependencies

Code and schema are ready for deployment review. The Supabase additive migration has been applied and verified; existing production account/domain data was preserved. Vercel has not been deployed by this work. The previous application remains the deployed release until the owner deploys the reviewed code.

**Production email is pending configuration and acceptance.** The requested Hostinger sender is held in ignored `.env.smtp`; the mailbox password and exact sender/domain spelling must be confirmed privately. SMTP values must then be set in Vercel. Local inbox tests prove application flows, not Hostinger authentication, deliverability or spam placement. New signup/recovery returns controlled 503 until SMTP is configured; existing login remains supported. Follow [deployment handover](deployment.md).

Before real use, verify deployed health/readiness, old-account login, a separate verified account, actual email links, password recovery/change and isolation. Provider sending limits and shared-proxy IP behaviour need deployment observation. Account records still expire under the approved 90-day policy. Historical 90-day outcomes and provider-managed backup retention remain prior limitations; OAuth, MFA and automation of campaigns/payments were not added.

No purchases, paid research calls, n8n workflow changes, live payment creation or Vercel deployment occurred. Browser QA modified only fictional isolated data; the separate Supabase operation was the reviewed additive schema migration.
