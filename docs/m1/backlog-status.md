# M1 backlog acceptance status

Scope source PRD1.1 plus the owner's direct M1 and Q-26/Q-27 approvals. See the completion report and machine verification record for final executed counts.

| Backlog | Status | Evidence |
|---|---|---|
| BL-M1A catalog and owner access | Implemented and verified | Local Next.js/FastAPI/PostgreSQL Compose, Alembic, local create/reset commands, single owner/no public signup, type/geography fields, version/archive/filter/compare |
| BL-M1B manual evidence and settings | Implemented and verified | CSV/JSON preview+commit, manual source notes/URLs, SHA256/raw import preservation, approve/reject/conflict/withdraw/supersede, immutable reviews, settings/usage/audit/export |
| BL-M1C scoring and decisions | Implemented and verified | Accepted rule pive-1.1-m1.1, all original numeric boundaries, unknown/quality/recency/sample/version/gate tests, worked72/75 example, snapshot reproduction, owner decision separation, six-screen browser journey |
| BL-M1D accepted retention lifecycle | Implemented and verified | Ninety days from creation, source-lineage expiry, immediate read/export exclusion, startup/hourly purge, code/specification exemption, local recovery/session policy |
| M1 migrations and rollback | Verified in disposable local database | PostgreSQL upgrade/downgrade/upgrade, runtime privilege and immutable-update/delete rejection; no real owner-data rollback |
| ENH-04 idea refinement | Deferred | Original wording stored and paraphrase-invariant scoring tested; AI suggestions remain proposed M2 scope |
| ENH-05 Gmail OAuth | Deferred | Initial email/password only |
| M2–M8 | Not started | No provider calls, reservations, n8n jobs, experiments/analytics, payment webhooks, VPS work or calibration implementation |

The technical M1 acceptance decision does not mean any commercial idea is GO. All seeded ideas are fictional and initially PARK. It does not authorize M2 or deployment.
