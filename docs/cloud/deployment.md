# Supabase and Vercel handover

The account-management release supersedes this initial owner-only hosting snapshot: see [current deployment handover](../auth-release/deployment.md) and [release report](../auth-release/completion-report.md). Initial setup observations below remain historical.

Status: 13 December 2026. Supabase schema built; Vercel deployment is reserved for the owner. This hosting adaptation follows the owner's request and does not change the scoring requirements.

## Actual database

[PIVE project](https://supabase.com/dashboard/project/eqwfxqmjngulcdvjbexx), organization `kfolkqxzgoifcnjwgykx`, Mumbai (`ap-south-1`), PostgreSQL 17.12. The private `pive` schema is at Alembic revision `0007_serverless_runtime`: 39 domain tables, one transient request-limit table and one migration metadata table. All 41 have RLS enabled. No fictional data or local owner account was copied.

The dedicated `pive_runtime` login has restricted table privileges and backend-only RLS policies. Anonymous, authenticated and service-role clients have no schema access. Do not expose `pive` through the Supabase Data API. Application authentication remains owner email/password; Supabase Auth is not used.

The `pive-retention-purge` database job runs every 15 minutes. Its invoker function removes expired records in dependency order. The application still checks expiry when reading. Provider-managed backups and logs need a separate retention review: application deletion does not prove deletion from provider backups.

## Complete the private connection

The generated runtime password and cron secret are in the local, ignored `.env.supabase` file. Never upload it, share it in chat or use database credentials in `NEXT_PUBLIC_*` variables. The shared transaction pooler hostname must be copied exactly from this project's **Connect → Transaction pooler** panel; it cannot be inferred from region.

From the repository root, after replacing the hostname:

```powershell
.venv\Scripts\python.exe -m infra.supabase.configure_runtime --pooler-host ACTUAL_HOST.pooler.supabase.com
.venv\Scripts\python.exe -m infra.supabase.owner create-owner --email YOUR_EMAIL
```

The second command prompts for a hidden password of 12–256 characters. Use `reset-password` instead for recovery. No public signup or email service is needed. Owner records also expire under the approved 90-day policy. Do not run the bootstrap installer against this already-built project; its collision guards intentionally refuse overwrites.

## Owner deployment in Vercel

Import `amitchcal/PIVE` with repository root **`.`**, keeping the committed `vercel.json`. It declares the Next.js frontend and FastAPI API as two Vercel Services with same-origin routing. Do not select `frontend` as the project root. Services is currently beta; validate the resulting deployment before entering real data.

Set these **server-only** environment variables in Vercel:

| Variable | Value |
| --- | --- |
| `DATABASE_URL` | Value of `RUNTIME_DATABASE_URL` from the private local file |
| `PIVE_DATABASE_SCHEMA` | `pive` |
| `CRON_SECRET` | Generated value from the private local file |
| `PIVE_ORIGIN` | Optional exact `https://` custom domain; Vercel deployment and production system URLs are also accepted |

Use production scope for the production database. A preview using this same database can change production records; use a separate database for independent preview testing. Never run migrations or owner creation during a Vercel build. Python 3.14 is pinned. The database uses encrypted transaction-pooler connections, no persistent application connection pool and no prepared statements. `sslmode=require` encrypts transport; certificate-verified SSL can be configured separately with the required CA.

After deployment, verify: page load, owner login, secure session cookie, create/read a disposable idea, rejected cross-origin write, score calculation, logout and authenticated cron execution. Delete the disposable data through the application. Vercel's daily maintenance job is configured at 02:00 UTC for bounded recovery; physical expiry is handled independently by the database job. Live research APIs, outbound n8n dispatch and payment callbacks remain disabled in this entry point.

## Verification and limits

Full backend suite: 482 passed before the final additional cron-auth case; final cloud suite: 13 passed (overlapping coverage). Final isolated PostgreSQL/API checks: 12 passed, including concurrency limits, private-schema ORM access, immutable scores and secure login. Production Next.js build and TypeScript checks passed in Vercel mode. Actual Supabase verification confirmed revision, 41 RLS tables, denied browser-role access, empty retention purge and registered schedule. Supabase security, performance and health checks completed with no warning/critical issues.

Runtime pooler connectivity, first cloud owner creation, actual scheduled execution and Vercel deployment smoke tests remain pending. Existing local applications and unrelated Supabase projects were not changed. Scoring versions and formulas remain unchanged. Real commercial validation and integration acceptance from earlier milestones remain pending.

References: [Vercel Services](https://vercel.com/docs/services), [Vercel Python runtime](https://vercel.com/docs/functions/runtimes/python), [Supabase connections and poolers](https://supabase.com/docs/guides/database/connecting-to-postgres).
