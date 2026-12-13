# API contracts

Design contract for `/api/v1`; the PRD's unprefixed paths are preserved below the version prefix. [openapi.json](contracts/openapi.json) is a machine-readable design companion. Fields shared with the schema inherit the invariants in database.md. No routes have been implemented or called.

## Protocol

JSON UTF-8; stable UUID identifiers; RFC3339 UTC timestamps ending Z; exact decimal values represented as strings; monetary amounts integer minor units plus ISO currency and currency exponent. Reject nonfinite numbers and unknown enum values. Pydantic models forbid extra fields on writes. Owner identity comes from secure server session, never request owner_id. List `limit` 1–100, default 25; opaque `cursor`, response `{items,next_cursor}` with stable created_at/id ordering. Filter parameters are allowlisted.

All mutating session requests require CSRF token and `Idempotency-Key` (1–128 chars). Reuse with identical actor/route/payload returns original result; same key/different hash →409. Webhooks have their own durable provider/run deduplication and do not require cookie CSRF. Proposed idempotency retention: keep financial and research dispatch identities for full corresponding record lifetime; general mutation cache at least 24h (owner policy before M1). Use `If-Match` revision on mutable drafts; absent →428, stale →412. Update published/immutable content →409 with supersession/version route advice.

Success: 200 reads/updates, 201 creates, 202 accepted asynchronous jobs, 204 draft deletion. Errors `{error:{code,message,details:[{field,reason}],correlation_id}}`. 400 malformed payload, 401 no session/signature invalid, 403 allowlist/CSRF/scope failure, 404 unknown or inaccessible ID, 409 conflict/immutable/idempotency/budget conflict, 413 oversized file, 415 unsupported type, 422 invalid domain input, 429 rate/quota with Retry-After, 503 unavailable dependency. Error payloads and logs never include credentials or provider raw bodies. Valid but missing evidence yields score with nulls, not 422.

## Endpoint inventory

| Endpoint | Request and key behavior | Response | Milestone |
|---|---|---|---|
| POST /auth/session | Proposed allowlisted identity assertion, fixed approved auth scheme; rate-limited | Session cookie/CSRF bootstrap; never token in URL | M1 |
| GET /auth/session; DELETE /auth/session | Current identity/CSRF; invalidate session on logout | Identity/expiry or 204 | M1 |
| GET/POST /ideas | List filters or name/type/status | Page or idea | M1 |
| GET/PATCH/DELETE /ideas/{id} | Draft fields; archive via PATCH; DELETE only unused draft | Idea or 204; referenced data retained | M1 |
| GET/POST /offers; GET/PATCH/DELETE /offers/{id} | idea_id, audience, problem, outcome, offer, price/currency, geography, delivery, channel, assumptions, budget | Versioned offer; PATCH used identity fields creates next version, never alters frozen one | M1 |
| GET/POST /hypotheses; GET/PATCH/DELETE /hypotheses/{id} | offer_id, criterion, metric, unit, threshold, rationale/status | Hypothesis; locked test inputs immutable | M1 |
| GET/POST /evidence; GET/PATCH/DELETE /evidence/{id} | Full provenance fields; PATCH content requires supersedes_id/new record; DELETE withdraws via review event | Evidence with review/eligibility state | M1 |
| POST /evidence/{id}/reviews | action approve/reject/withdraw/conflict, reviewer grades/reason | Append-only review event | M1 |
| POST /imports | multipart file, type/evidence mapping; quarantine and preview | 202 import_id, status, row errors; no scores until approved | M1 evidence; M5 finance |
| GET /imports/{id}; POST /imports/{id}/commit | Preview status; explicit validated-row commit | Status or imported IDs and rejected rows | M1/M5 |
| POST /research-runs | offer_id, source_id, queries, ceiling_inr_minor, owner approval reference | 202 run_id/reservation/status; atomic budget rejection | M2 |
| GET /research-runs/{id}; POST /research-runs/{id}/cancel | Status; cancel request does not assume external job unbilled | Run status and retained reservation | M2 |
| POST /scores/recalculate | offer_id, rule_version, cutoff_at, approved evidence bundle IDs, reconciliation/readiness refs | 201 immutable score; no submitted PCVI/level accepted | M1 |
| GET /scores/{id} | Historical snapshot | Levels, points, P/R/T/A, ECI, coverage/upper, gate reasons, input hash | M1 |
| POST /decisions; GET /decisions | score_id, owner_action, reasons, exception_reason, readiness and approval | Immutable decision separate from computed score | M1 |
| GET/POST /experiments; GET/PATCH/DELETE /experiments/{id} | Offer, hypothesis, audience/channel, exposure/buyer minima, spend cap, dates, stop/attribution/refund policies | Draft or registered experiment; registered changes create new experiment revision | M5 |
| POST /experiments/{id}/register | Owner approval, frozen policy hash | Immutable registered state | M5 |
| GET/POST /cohorts; GET /cohorts/{id}/metrics | Experiment/window; analytics cutoff and policy | Cohort or reconciled metrics with N/A reasons/intervals | M5 |
| POST /reconciliations; GET /reconciliations/{id} | Cutoff, statement artifact, mapping, reviewer | Snapshot with matched/unmatched totals and blockers | M5 manual/M6 provider |
| GET /portfolio | Filters and selected comparable score/version | Page of idea summaries | M1 |
| GET /usage | Month/category/idea breakdown, reservations and settled costs | INR caps/remaining with provisional costs labelled | M1 view/M2 enforcement |
| GET /connectors; GET /audit-events | No credentials, status/configuration references; paginated audit | Safe settings records | M1–M3 |
| GET/POST /rule-sets | Read rules; create unpublished revision only | Rule document and content hash; publication controlled after approval | M1 |
| POST /exports; POST /deletion-requests | Scope and reason; retention checks | 202 controlled job; no automatic irreversible erasure in draft design | M1 policy Q-15 |
| POST /webhooks/n8n | Raw signed normalized research callback | 202 durable accepted or duplicate receipt | M2 |
| POST /webhooks/razorpay | Provider raw payload/signature/event ID | 200 after durable receipt; duplicate success, invalid signature 401 | M6 test mode |
| GET/POST /outcomes; GET /calibration | Score/horizon/actuals; comparable sample grouping | Immutable outcomes and descriptive report only | M8 |

Additional routes are derived surfaces for PRD review/import/cohort/settings/calibration requirements, not new product capabilities. Exact authentication handshake remains ADR-05/Q-15 dependency; no fictitious OAuth provider is committed in this M0 contract.

## Representative write and score response

```json
{"offer_id":"00000000-0000-4000-8000-000000000001","rule_version":"pive-v1-m0-candidate.1","cutoff_at":"2026-12-12T12:00:00Z","evidence_bundles":[{"criterion":"demand","evidence_ids":["00000000-0000-4000-8000-000000000002"]}],"reconciliation_id":null,"readiness_ref":null}
```

The complete [example-score.json](contracts/example-score.json) response represents 2,000 eligible consumer searches and no other evidence. It includes all ten criterion rows: PCVI8, ECI10, coverage10, upper98, PARK. IDs and the all-zero input hash are fictional fixture placeholders. The example is checked against the declared Score JSON Schema; no real evidence is asserted.

## n8n callback and research output

Candidate headers `X-PIVE-Key-Id`, `X-PIVE-Timestamp`, `X-PIVE-Nonce`, `X-PIVE-Signature`. Signed bytes = UTF8(timestamp + "." + nonce + ".") concatenated with exact raw body; HMAC-SHA256; constant-time verification. Timestamp ±300 seconds, nonce unique per key; persistent run/event key dedup. Validate signature before parsing business data, then validate run/source/offer ownership, reservation and expected status. Unknown run/scope rejected without publishing evidence. Body includes run_id, source_id, provider_event_id, status, claims[], cost reporting ref/amount/currency and limits/errors. Each claim: exact source_ref, metric/value/unit/observed_at/geography/audience/offer_id, excerpt, limitations, extraction_confidence, artifact hash/ref. Claims lacking eligible evidence are quarantined/rejected and cannot satisfy a score. Callback cannot increase budget; charge settlement independently checked.

## Razorpay webhook

Validate `X-Razorpay-Signature` with provider HMAC-SHA256 over exact raw body using configured webhook secret, not API secret. Retain correct old key reference during rotation/retries. Deduplicate provider event ID and also financial transaction ID (distinct delivery events may describe same payment). Acknowledge only after durable receipt; asynchronous posting/reconciliation can retry. Do not reject a valid delayed provider event merely because of the custom n8n five-minute timestamp policy. Razorpay event ordering is not guaranteed; pending refunds wait for captured record/reconciliation. Raw sensitive body access restricted by retention policy.

Protocol reference checked 12 December 2026: [Razorpay validation guide](https://razorpay.com/docs/webhooks/validate-test) documents signature, duplicate event ID and unordered event delivery. It does not establish this owner's account or endpoint readiness. All live connector acceptance remains untested.
