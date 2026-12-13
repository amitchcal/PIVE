# Owner setup password validation fix

The owner reported a traceback when setup received a password outside the required12–256 character range. That attempt failed before owner creation and did not commit an account.

Local `create-owner` and `reset-password` now validate length before confirmation, display a concise retry message and keep prompting. Confirmation mismatch also retries. No password value is printed. Invalid reset input leaves the existing password and sessions intact; a completed valid reset still revokes every session.

Verification:9 CLI tests passed,0 failed, including blank/short/too-long input, mismatched confirmation, successful creation, no second owner, seed protection and reset/session behavior. The unchanged broader M1 suite was not rerun for this focused CLI-only change. The API image was rebuilt and only its local container refreshed; no database migration, account mutation, frontend change, n8n action or remote deployment was performed.

The original M1 source archive and manifest are release snapshots predating this fix. Current project source and the running local API include this fix.
