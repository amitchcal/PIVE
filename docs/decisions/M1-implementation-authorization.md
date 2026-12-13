# M1 authorization and settled design choices

On12 December2026 the owner explicitly requested resuming M1 with the updated PRD. This supersedes the historical statement that M1 was unstarted/unauthorized; it does not authorize M2, VPS deployment, purchases, n8n changes or live API/payment integrations.

The owner then approved the concrete Q-26/Q-27 choices in chat:

- Fixed90-day maximum application-record lifetime from creation; derived records inherit the earliest source expiry. Source code and specification files are excluded from automatic deletion. Some90-day outcome comparisons may consequently be unavailable.
- Local owner-only command to create an email/password account and reset its password; no public signup/email service. Sessions expire after30 minutes idle or12 hours absolute.

Implementation details: server-side session tokens are hashed, passwords Argon2id-hashed, CSRF required for writes, local insecure HTTP cookies permitted only on loopback. Normal defaults use Secure cookies. Owner credentials are application data and also expire within90 days; dependent records never outlive their owner or sources. Local recovery revokes every session. No real owner email/password has been read from another system or created without the owner selecting it.

Expired records are inaccessible immediately; startup and hourly maintenance physically purge database copies. Purge deletes immutable records only after expiry. There are no M1 backup services or external data connectors. Exported files embed record expiries; the owner must remove downloaded copies at those dates. No control over independently stored/exported copies is claimed. M7 backup tooling must propagate the same expiry policy and cannot restore expired content to active service.

M1 rule identifier `pive-1.1-m1.1` incorporates all accepted scoring decisions including five independent consumer buyers. The historical M0 package remains unchanged. The current implemented contract lives in `docs/m1`, generated from actual code and accompanied by executed-test results. ENH-04 AI idea refinement and Gmail OAuth remain deferred; manual idea text is preserved and has no role in numerical scoring.
