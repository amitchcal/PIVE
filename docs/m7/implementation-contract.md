# M7 staging and operations contract

## Authorized result and release gate

The owner selected local staging first. Scope: isolated Compose, TLS proxy, encrypted backup/new-database restore, resource/usage/health observation, security and browser checks, operations/rollback instructions. No Hostinger access, domain, n8n baseline or deployment approval has been supplied. **Local preparation can pass; VPS release is NO-GO pending those prerequisites.** M4/M5 real acceptance and Razorpay account testing also remain open. No M8 calibration.

## Isolation and resource envelope

infra/staging/compose.yaml is standalone; project pive-m7-staging, independent credentials/volumes/networks, no external/shared n8n networks or fixed container names. Only 127.0.0.1:3443 → proxy:8443 is published. API/DB/frontend have no published ports. Data and application networks are internal; frontend bridges app→edge, proxy only edge. The local main pive-m1 stack is not upgraded or reseeded by M7 staging.

Steady container caps: PostgreSQL 384 MiB /0.50 CPU, API 512 MiB /0.75 CPU, frontend 384 MiB /0.50 CPU, Caddy 128 MiB /0.25 CPU. Total caps 1408 MiB /2 CPU, plus transient migration 256 MiB /0.50 CPU and host backup encryption overhead. These are limits, not capacity reservations or a claim that any Hostinger plan has enough headroom. Disk/WAL/log/backup growth, representative peak n8n load and build overhead require actual host measurement. Build images away from a busy n8n VPS; pin reviewed image IDs/digests before a future rollout.

API/frontend/proxy are nonroot, read-only root filesystems, no capabilities, no-new-privileges and bounded tmpfs/processes/log rotation. PostgreSQL's official image uses its standard privileged bootstrap to set volume ownership, then runs PostgreSQL under its database user; it is isolated and capped. No Docker socket or host network is mounted into application containers. Database admin and runtime roles stay separate. M7 has no schema migration or scoring/formula change; head remains 0005_payment_validation,36 tables.

## HTTPS and authentication

Local Caddy issues an internal certificate for localhost. Its public CA certificate is copied only for verification; its private CA key remains in the staging Caddy volume. No OS trust store changes or public ACME/DNS calls. Browser QA permits this private test CA; independent HTTPS checks verify the chain using that explicit root and hostname. Secure/HttpOnly/SameSite session cookie and same-origin/CSRF/idempotency protections remain enforced. Local HSTS is five minutes to avoid persisting an unapproved host policy. No internet port or tunnel is opened.

A candidate production Caddyfile is provided, not applied. Actual deployment must first choose how to preserve the existing n8n proxy/TLS routes. Never blindly bind80/443, replace the current proxy or attach application services to n8n networks. The candidate's automatic TLS/domain needs approved DNS/challenge routing and existing proxy ownership assessment.

/api/v1/ready adds a database SELECT1 readiness check, returning503 without internal details on failure. API/frontend healthchecks gate staging startup; public health/readiness expose no account or financial records. Paid provider calls, outbound n8n dispatch and payment callbacks/API default to disabled. Fictional callback configuration is applied only during isolated QA and removed afterwards.

## Backup and privacy policy

infra/ops/control.py is a host-side administrator tool requiring the separate pinned cryptography dependency. It uses pg_dump custom format and a held exported PostgreSQL REPEATABLE READ snapshot. Per-table deterministic row counts/hashes and earliest record expiry are computed in that same snapshot. Rows are streamed for hashing. No plaintext database dump is written to disk. Authentication sessions are excluded, so restore revokes old sessions by omission. Password hashes are inside the encrypted database archive; deployment/provider secrets and private TLS keys are not part of this database backup and need separately protected key custody.

Fernet authenticated encryption protects the dump and manifest. A separate random key file is generated without printing it; maintain a protected recovery copy outside the backup location. File permissions request0600; on Windows the operator must additionally ensure appropriate NTFS ACLs. The tool never infers existing provider credentials. Maximum compressed dump64 MiB, encrypted archive128 MiB, bounded dump timeout and no parallel backups by schedule. Larger data requires a separately reviewed streaming recovery design; never disable limits silently.

Archive delete_by is the earlier of creation+7 days and earliest included source expiry minus one hour. Refuse backups if that deadline already passed. Authenticated restore refuses expired/tampered/wrong-key archives and lifetime/clock/hash inconsistencies. This preserves original record expiry; it does not grant a seven-day extension. A candidate minute cleanup timer deletes only authenticated expired pive-backup-*.pive archives, refuses symlinks and leaves unrelated files alone. The one-hour margin permits normal minute cleanup before source expiry. Offline/copied archives and failed cleanup still need operator enforcement/alerts; no software claim of remote-copy deletion is made. Do not retain restore databases beyond their source expiries.

## Restore and rollback

Restore accepts only a new pive_restore_ database. It checks absence before CREATE, never uses clean/drop and never points the application at restored data. Restore transaction fails on SQL errors. After restore, compare all36 table counts/hashes, original expiry metadata, scoring fingerprint and schema revision; check immutable runtime UPDATE grants. Sessions must be empty. Any failure blocks promotion and leaves the isolated target for investigation. No automatic destructive cleanup of an existing database.

Restored functions, constraints, grants and retained-delete/update triggers come from the custom archive; independent QA additionally probes guards and financial/snapshot fixtures. A future recovery promotion requires write pause, approved cutover, expiry purge, health/browser/financial checks and owner acceptance. The measured local drill duration covers restore+hash verification, not a full Hostinger/DNS recovery. RPO24h/RTO4h remain proposed targets requiring owner approval and scheduled/off-host operational evidence.

## Monitoring and schedules

backend.ops monitor reports database readiness/size, row counts, expired-row backlog and reserved/settled research budgets without record contents, secrets or owner identity. The host tool adds bounded Docker resource/service health, backup age and host disk headroom, emitting alerts for unavailable services, expired rows, missing/old backups and low disk. Existing /usage retains research budget enforcement. Alerts are local structured output; no email/Slack/third-party messages or paid monitoring services. Operator alert routing, working scheduler, off-host encrypted backup destination and restore-key custody remain deployment prerequisites.

Candidate systemd services/timers are review artifacts only; none is installed or enabled. Docker-operator access is administrator-equivalent and must be restricted accordingly. The production Compose path is intentionally an unresolved APPROVED-compose.yaml; no accidental deployment command is provided before host review. Backup/prune/monitor schedules must be validated under the actual operator account and changed only with deployment authorization.

## References checked 13 December 2026

[Docker Compose secrets](https://docs.docker.com/compose/how-tos/use-secrets/), [Compose container resource options](https://docs.docker.com/reference/compose-file/container-spec/), [Caddy reverse proxy](https://caddyserver.com/docs/caddyfile/directives/reverse_proxy), [Caddy TLS](https://caddyserver.com/docs/automatic-https), [PostgreSQL17 dump](https://www.postgresql.org/docs/17/app-pgdump.html), [restore](https://www.postgresql.org/docs/17/app-pgrestore.html), [Fernet authenticated encryption](https://cryptography.io/en/latest/fernet/), [pinned cryptography release](https://pypi.org/project/cryptography/51.0.1/). Public references establish tool behavior, not this VPS's configuration, account entitlement or production readiness.
