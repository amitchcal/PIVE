# Approved account-management extension

Owner request received 13 December 2026; continued 14 December 2026. This is an explicit extension to PRD v1.1. It supersedes the owner-only/no-public-signup/local-only-recovery restriction. Scoring formulas, paid-integration restrictions and the approved 90-day application-data policy are unchanged. Gmail OAuth remains deferred.

| Story | Requirement / acceptance criterion | Trace |
| --- | --- | --- |
| AUTH-US-01 | New user requests signup, verifies their mailbox once, then signs into an empty private workspace | auth_routes signup/verify-email; auth.spec.ts |
| AUTH-US-02 | New credentials are 8–256 trimmed characters, containing uppercase, lowercase, digit and special character; UI confirms password and supports show/hide | security.validate_password; AuthScreen; test_account_auth |
| AUTH-US-03 | Existing email/password login remains compatible; account data never becomes another user's data | existing session API; cross-user backend/browser assertions |
| AUTH-US-04 | Forgot password gives a generic acknowledgement and sends a 15-minute one-use reset link for an active account | forgot/reset endpoints; local SMTP browser test |
| AUTH-US-05 | Signed-in user changes password after current-password and CSRF checks; all sessions and reset links revoked | change-password endpoint; two-browser session test |
| AUTH-US-06 | Verification expires after 30 minutes, reset after 15; only token hashes retained; tokens absent from responses/logs/exports/backups | auth_challenges; migration0008; backup exclusions; unit tests |
| AUTH-US-07 | Auth forms work on mobile and links work in existing/fresh tabs; fragment secrets are removed from address bar | AuthScreen hashchange handler; browser suite |
| QA-US-01 | Playwright agent tests all implemented menus using fictional isolated data; case/input/expected/actual artifacts delivered separately | testing directory and executable frontend/tests |
| DOC-US-01 | Manual explains every menu, field, sample input, units, outputs and known limits | user-guide/user-manual.md and printable HTML |

Security design: signup activation requires email ownership; existing accounts are not silently migrated to Supabase Auth. Argon2 remains the password hash. Tokens are random 256-bit secrets stored only as SHA256 hashes, with expiring challenges and transaction locks for consumption. Rate limiting and exact-origin checks apply to public account operations. Private data is owner-scoped in the backend; database RLS grants the private server role, not browser users. No credential is embedded in a browser bundle. The new table is append/delete only; a column grant permits PostgreSQL row locking while an immutable trigger forbids updates.

Delivery dependencies: real SMTP credentials and confirmed sender spelling; Vercel environment configuration; additive private-schema migration; owner-managed deployment and production smoke test. Local SMTP testing is not proof of Hostinger delivery. Existing account expiry still follows 90 days; extending identity retention would require a separately documented policy change.

References: [OWASP recovery guidance](https://cheatsheetseries.owasp.org/cheatsheets/Forgot_Password_Cheat_Sheet.html), [PostgreSQL row-lock privileges](https://www.postgresql.org/docs/17/sql-select.html).
