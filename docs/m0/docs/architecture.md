# Application architecture

Design only. Stack comes from P0135. No Compose files, services or application scaffolding were created in M0.

```mermaid
flowchart LR
  O[Allowlisted owner browser] -->|TLS cookie CSRF| F[Next.js responsive UI]
  F -->|same origin API route| A[FastAPI application]
  A -->|private network least privilege| D[(PostgreSQL)]
  A --> E[Private immutable evidence artifacts]
  A -->|approved job and ceiling| N[Existing n8n isolated connector boundary]
  N -->|signed run scoped callback| A
  N -->|authorized read calls| P[External research and analytics providers]
  R[Razorpay test mode later M6] -->|raw signed events| A
```

## Components and boundaries

Next.js presents all ten screens; only six are delivered in M1. FastAPI owns authorization, Pydantic validation, import eligibility, score computation, budgets, ledger reconciliation and audit. Business rules run server-side; frontend cannot submit an accepted score or bypass a gate. PostgreSQL stores normalized records and immutable snapshots. A private mounted artifact volume stores files addressed by SHA256; metadata includes size, MIME type, original filename and controlled access reference. Google Drive may be an approved evidence source, not a requirement for local operation. Private file storage is a derived design pending capacity/backup assessment; do not introduce a paid object store implicitly.

n8n is an external boundary to the PIVE Compose project. It receives bounded jobs, never unrestricted prompts with credentials. Existing workflows, database, volumes, networks and reverse proxy remain untouched. Future M2 integration needs a separately authorized route; until then manual/mock imports work. No connection to the Docker socket from PIVE. Only an authenticated run callback can attach evidence to that run's offer; callback content cannot set owner, cost ceiling, score or decision.

## Architecture decision records

| ADR | Decision and status | Rationale and consequence |
|---|---|---|
| ADR-01 | Baseline stack Next.js/FastAPI/PostgreSQL; proposed modular monolith | One owner and low budget do not justify multiple domain services. Modules: identity, catalog, evidence, scoring, experiments, finance, connectors, governance |
| ADR-02 | Append-only versioned offer, rule and score records; derived | Reproduce historical results despite evidence amendments, new rules and late refunds. Score freezes inputs and cutoff, not just mutable IDs |
| ADR-03 | Exact decimal arithmetic and integer money minor units; proposed | Avoid floating-point threshold errors and incorrect financial sums; currency exponents explicit; no universal assumption of two decimals |
| ADR-04 | Database-backed reservation and job states, n8n dispatch; proposed | Atomic budget gate, no mandatory Redis/Celery subscription or queue. Dispatch recovery uses stable run ID and provider idempotency where supported |
| ADR-05 | Same-origin cookie owner authentication; proposed mechanism | Server-side session, Secure HttpOnly SameSite=Lax cookies, CSRF token for mutations, allowlisted owner identity; exact identity provider/bootstrap unresolved before M1 |
| ADR-06 | Isolated Compose project and DB role/network; baseline | Avoid interfering with current n8n. No public DB port; frontend/API routing and TLS planned M7, not changed in M0 |
| ADR-07 | Monetary ledger and facts separate from analytics observations; derived | Browser conversions are not revenue. Event ledger supports refunds/reconciliation and independent buyer counts |
| ADR-08 | Import fallbacks for every connector; baseline | Product remains useful without paid API access, account approval or VPS capacity |

## Core lifecycles

Offer drafts can be edited before evidence or experiments are linked. Once used, changes in audience, price or channel create a new immutable version with parent reference. Experiments attach to exactly one offer version, one audience/price/channel policy, a fixed window and predeclared exposure/success rules. Do not aggregate scores or success cohorts across incompatible versions.

Evidence: received → quarantined/validation → pending review → approved or rejected; approved records may later be superseded or withdrawn through append-only review actions. Artifact and observations never overwritten. Approved evidence is not automatically eligible: metric/window/type/sample/conflict rules still apply. No upload auto-execution or model tool instructions.

Research run: draft → approval pending → reserved → dispatched → running → succeeded/partial/failed/cancelled. Reservation and dispatch-intent row commit in one transaction; delivery may repeat but provider invocation is deduplicated where possible. Callback replay never re-bills or duplicates evidence. Unknown provider cost retains conservative reservation until reconciliation. Cancelled/failed jobs release only confirmed unused reservation. Terminal partial results remain reviewable, not assumed complete.

Scoring: explicit cutoff + immutable offer version + published rule version + approved evidence bundle → validate → calculate criterion levels/quality → PCVI/ECI/coverage → gated recommendation → immutable snapshot. Owner approval produces a separate decision, never changes computed values. Recalculation creates another score ID and links predecessor. A direct historical read returns the original snapshot.

Payment event: validate signature on raw bytes → persist receipt idempotently → normalize ledger transaction → resolve offer/cohort mapping → reconcile captures/refunds against provider or manual statement → publish cutoff snapshot. Delivery order is not economic order. Pending/authorized/failed payments do not count as captured revenue. Unknown mappings stay unattributed; refunds beyond captures are quarantined.

## Operational design

Use per-request correlation IDs and run/event IDs; logs contain no raw secrets, payment identities or interview text. Health indicators separate process readiness, database health and connector availability. Export/import/score/research actions carry audit actor and timestamps. Use explicit transaction boundaries for approval, budget reservation and ledger posting. Separate migration role from runtime role; runtime cannot update/delete immutable tables. Restore drills and resource/load tests belong to M7. Deployment fallback is local development or separately approved host, never an unapproved upgrade.

M1 auth decisions still needed: owner identity/bootstrap, recovery procedure, session lifetime and rate-limit defaults. Proposed defaults: 30-minute idle/12-hour absolute session, max 5 login attempts per 15 minutes per source, upload 10 MiB and 10,000 rows, 30 API mutations/minute. These are security design proposals, not PRD numerical requirements; freeze after owner review and expected import sizes.
