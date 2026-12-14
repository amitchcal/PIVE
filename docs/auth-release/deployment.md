# Account release deployment handover

The application has been adapted to verified multi-user signup while preserving existing accounts, workspaces and passwords. The scoring rules are unchanged. This release must be verified before deployment; the owner remains responsible for Vercel deployment.

## Hostinger email

The ignored local `.env.smtp` file holds the requested sender configuration. Its mailbox password must be filled privately. Do not paste this file into chat or commit it. Confirm the exact mailbox/domain spelling before enabling delivery.

For standard Hostinger Email, use the SMTP details in hPanel → Emails → Manage domain → Connect Apps & Devices. Hostinger documents `smtp.hostinger.com`, port `465`, SSL. Titan mailboxes use `smtp.titan.email` instead. The full mailbox email is the SMTP username; use its mailbox password, not the Hostinger dashboard password.

Add these server-only environment variables to the Vercel project in the deployment environment:

| Variable | Value |
| --- | --- |
| PIVE_SMTP_HOST | Exact provider SMTP hostname |
| PIVE_SMTP_PORT | 465 with ssl; or provider-supported 587 with starttls |
| PIVE_SMTP_SECURITY | ssl or starttls |
| PIVE_SMTP_USERNAME | Full authorized mailbox address |
| PIVE_SMTP_PASSWORD | Mailbox/app password, stored as a private environment variable |
| PIVE_SMTP_FROM | Authorized sender mailbox |
| PIVE_AUTH_PUBLIC_ORIGIN | https://pive-eight.vercel.app, or the exact chosen production domain |

Keep existing `DATABASE_URL`, `PIVE_DATABASE_SCHEMA=pive` and `CRON_SECRET`. Never prefix secrets with NEXT_PUBLIC_. Auth email links use a configured origin, never a request Host header. Production only accepts encrypted SMTP. The explicitly guarded local SMTP sink is for isolated QA and must not be configured in Vercel. Live research, n8n dispatch and payment creation remain disabled.

SMTP delivery is tested locally with a sink. Actual Hostinger authentication/delivery, spam placement and provider sending limits need a production acceptance check. Setting SMTP credentials does not authorize arbitrary outbound mail campaigns. Signup/recovery endpoints return a controlled 503 until SMTP settings are present; existing login remains available.

## Database and release order

1. Verify the database revision and use the tested additive Alembic `0008_account_auth` migration. Do not rerun the initial bootstrap against the existing project. The release report states whether the cloud migration has been applied.
2. This adds one expiring `auth_challenges` table, private RLS and minimal server-role grants, plus extends the existing retention function. It does not reset account passwords or remove retained domain data. Row locking requires UPDATE permission on id; an immutable trigger still rejects challenge edits.
3. Configure production email variables, then deploy the reviewed release from repository root `.` using the existing Vercel Services configuration.
4. Verify health and readiness, existing-account login, verified signup with a separate real test inbox, password recovery, password change, cross-account privacy, logout and the retention schedule. Do not expose secret links in screenshots or logs.
5. Confirm generated links point at the production origin and mark email as legitimate if necessary. Redeploy after changing Vercel variables.

Use a separate database and sender/inbox for preview testing; do not point untrusted preview deployments at production credentials. The 90-day account policy remains active, so old accounts can expire. Backups and downloaded exports require separate owner retention handling.

## Rollback

Prefer reverting application code while retaining the additive table temporarily. Existing code ignores it. A schema downgrade deletes outstanding auth challenges and must only be done deliberately; do not downgrade or reset the production database as a routine recovery step. No deploy or rollback is performed by this document.

References: [Hostinger Email settings](https://www.hostinger.com/support/1575756-how-to-get-email-account-configuration-details-for-hostinger-email/), [Titan Email settings](https://www.hostinger.com/support/5966022-how-to-get-email-account-configuration-details-for-titan-email-at-hostinger/).
