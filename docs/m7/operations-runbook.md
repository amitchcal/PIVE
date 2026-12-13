# M7 local operations runbook

Run from the PIVE project root. Commands below target only the independent staging stack. Preserve main .env and pive-m1 volume. No production command is approved.

## Staging start and owner

Use a separate private environment containing unique PIVE_ADMIN_PASSWORD/PIVE_DB_PASSWORD. Keep it outside source packages (this QA uses work/m7-staging.env). Never reuse the main owner database. Start:

```powershell
docker compose --env-file work/m7-staging.env -f infra/staging/compose.yaml -p pive-m7-staging up -d --build
```

For a new nonfixture staging account, create it through backend.cli with hidden password entry. QA seeding is only for this disposable fictional volume and refuses an existing owner. Local HTTPS is https://localhost:3443; its internal CA is not globally trusted. Do not bypass certificate warnings for any real remote hostname. Browser QA's explicit private-CA exception applies only to local staging; independent verification uses its public root certificate.

## Backup, verification and restore drill

Install the separately pinned infra/ops/requirements.txt into an operator virtual environment. Generate one new private backup key once, preserve it and maintain a separate protected recovery copy. Re-running keygen refuses overwrite.

```powershell
.venv/Scripts/python.exe -m infra.ops.control keygen
.venv/Scripts/python.exe -m infra.ops.control backup
.venv/Scripts/python.exe -m infra.ops.control restore --archive work/m7-backups/ACTUAL_ARCHIVE.pive --target pive_restore_drill
.venv/Scripts/python.exe -m infra.ops.control monitor
.venv/Scripts/python.exe -m infra.ops.control prune
```

Substitute the actual generated archive filename. Backup/restore reports never print key or dump contents. A restore target must be absent and match pive_restore_*; do not use the main pive database. A failed restore remains isolated; inspect the failure, do not rerun over it. Validation compares every table's row hash/count, schema and original expiry; session rows are deliberately absent. A wrong key, tampered/expired archive, source/hash mismatch or unsafe target blocks recovery. Do not promote merely because pg_restore exits successfully.

Prune refuses corrupt/unknown-key backups for manual review; they are not silently deleted or treated as valid. Candidate cleanup runs every minute with a one-hour source-expiry safety margin. Monitor backup freshness and prune failures; external copies need the same expiry/deletion rule. Source code/specs remain outside automatic data deletion. A backup key stored only beside its archive does not provide disaster recovery.

## Health, usage and incident response

Run monitor and review service states, readiness, restart counts via narrow Docker inspection, memory/CPU/disk, expired-row backlog, backup age and research reserved/settled usage. No schedule or outbound alert routing is installed by this delivery. Proposed thresholds are review candidates, not a verified SLA.

If an API is unavailable, keep all outbound paid calls and callbacks disabled, inspect sanitized local service logs and stop only the affected PIVE staging services if needed. Check database readiness and resource/OOM evidence before restarting. Never restart or prune n8n to free resources. Missing cost/provider facts remain unknown; do not manufacture financial reconciliation to clear an alert. If retention purge fails, restrict access and repair purge/expiry handling before accepting new data.

On financial/source/hash discrepancy, preserve retained immutable records, block promotion, compare source IDs/partial refunds/taxes/attribution and create reviewed corrections/new snapshots through normal workflows. Do not edit ledger/scores in SQL. On a suspected secret exposure, disable the relevant connector, rotate through the authorized administrator and respect provider retry/previous-secret requirements; never paste secrets in logs/chat.

## Controlled rollback

Before a future release, record reviewed source/image IDs and schema compatibility; take and verify an unexpired encrypted backup. M7 adds no migration, so the M6 application remains schema-compatible at head0005. Rebuild/restart only this PIVE project from the prior reviewed images if a new release fails. Do not run alembic downgrade, delete volumes, reuse main data as a fixture or restore over the serving database.

For a database recovery, restore into a new offline target, validate hashes/expiry/grants and independently re-audit scores/financial totals. Pause writes and obtain an explicit cutover plan/approval before changing DATABASE_URL, then purge expiries and run TLS/auth/browser checks. Never revive expired data or old sessions. Full RPO/RTO and off-host recovery remain unverified until actual host/schedules/key custody are accepted.

## Stop staging

```powershell
docker compose --env-file work/m7-staging.env -f infra/staging/compose.yaml -p pive-m7-staging stop
```

This preserves its own volumes. It does not stop the main local app or any n8n container. Do not use down -v on retained real data. QA/restore/backup copies remain subject to source expiry even while stopped; delete them through a separately scoped cleanup or maintain their expiry schedule.
