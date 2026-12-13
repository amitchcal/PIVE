# M1 implemented contract

Scope: local manual-evidence MVP, rule `pive-1.1-m1.1`, approved PRD1.1 and subsequent M1 authorization. The M0 schema/API files describe future/full-product proposals; active M1 contracts are generated from this implementation. Future experiments, providers, payment ledger and deployment tables/routes are intentionally absent.

## Data model and integrity

Thirteen domain tables: owners, sessions, ideas, offers, hypotheses, evidence, evidence_reviews, scores, decisions, audit_events, imports, rule_sets and idempotency_records. Alembic adds its version table. Stable IDs and UTC created/expiry timestamps are relational columns. Versioned offer/evidence/score/decision payloads use PostgreSQL JSON through SQLAlchemy and are validated with Pydantic at the boundary. Monetary inputs are integer minor units with currency; threshold math uses Decimal. JSON permits immutable snapshots without flattening the entire future commercial model into M1.

Offers and evidence are append-only; material offer changes always create a version. Original imported UTF-8 file text and SHA256 are stored in an immutable import record; evidence links its raw import hash. Direct manual observations retain canonical submitted fields and hash. Reviews are separate immutable events. Source amendments use `supersedes_id` within one offer/criterion. Withdrawal does not erase earlier snapshots while retained. PostgreSQL rejects updates to immutable tables and premature deletion of evidence/reviews/scores/decisions/audit/import/rule/idempotency records; runtime role has no DDL rights or UPDATE grants on them. Draft catalog deletion is allowed only without evidence/scores.

One approved aggregate evidence record represents one criterion bundle. Multiple selected unresolved bundles leave the criterion unknown; there is no automatic favorable-source selection or averaging. Semantic deduplication/overlap remains an explicit reviewer task; exact observations and duplicate groups have server checks. Manual review is not independent external verification and never fabricates missing sources.

## API protocol

Prefix `/api/v1`. Cookie session, same-origin mutations, server-stored CSRF hash, Idempotency-Key on business writes. Stable cursor pagination, limit1–100. Draft archive revision uses If-Match. Idempotency responses inherit the affected record's earliest expiry. Validation errors omit raw request data/passwords. Cross-owner records return404. Login is generic-error/rate-limited; all mutations are rate-limited. No provider credentials appear in browser/settings/export.

Core routes: auth/session; portfolio/ideas; ideas/{id}/offers and offers; hypotheses; evidence and evidence/{id}/reviews; imports preview/commit; scores/recalculate and historical scores; decisions; settings/usage/rule-sets/audit-events; export; retention/purge. Authenticated `/openapi.json` exposes the implemented schema. No M2+ callback/payment/experiment route is enabled.

The manual evidence request is:

```json
{"offer_id":"replace-with-offer-id","criterion":"demand","source":"Owner-provided keyword export","source_ref":"record-or-url-reference","observed_at":"2026-12-12T00:00:00Z","retrieved_at":"2026-12-12T01:00:00Z","geography":"India","audience":"Electrical Engineers","metric":"Relevant monthly searches","measurement":{"value":"2000","unit":"monthly_searches","verified":true,"deduplicated":true},"excerpt":"Copy the actual source excerpt here","limitations":"Document source coverage and overlap limitations"}
```

This is a format example, not actual market evidence. Replace all facts/dates with reviewed records. `measurement.verified=true` is an explicit owner's source-verification assertion, not an automatic verification service. Evidence still requires a separate owner review.

Share criteria use integer value numerator, denominator equal to sample_size, `unit=share`, qualified=true and minimum10; differentiation also neutral_comparison=true. Market size uses value reachable buyers, denominator annual break-even buyers, credible_cost_model and matched_annual_horizon. Reachability uses actual qualified acquisition cost divided by positive planned allowable cost, unit=cost_ratio, sample_size≥20, qualified/acquisition_unit/attributable_costs_complete. Counts and ratios are never rounded before classification.

Commercial evidence is manually imported in M1: test_registered and preregistered default exposure, reconciled_through≥cutoff, independent_buyers and distinct pseudonymous buyer_refs. WTP value must equal that independent net-paid count. Economics uses positive net_revenue, contribution, documented costs, at least5 distinct consumer buyers or2 B2B accounts; cost_basis distinguishes actual from conservative estimate. Repeatability names cohort IDs, exposures, contributions, buyer refs, minimum buyers and success policy; reused buyers/unsupported success labels do not establish independence. Partial/full refunds must already be reflected in the reviewed net-paid buyer set and financial aggregate. M5/M6 introduce event/transaction-level validation; M1 does not claim a payment ledger exists.

## Score and decision behavior

All ten thresholds follow PRD1.1, including continuous percentage bands,180-day recent spend,75% near-expiry boundary and five independent consumer buyers. Missing/under-sampled/expired/conflicting evidence is null; earned/coverage/ECI contribution0. Earned points are never normalized by partial coverage. Store PCVI, ECI, coverage, upper bound, every level/grade/reason, full approved inputs, cutoff, rule version and canonical hash. Recalculation creates a new score; wording does not enter the formula.

Server derives known payment/economics/cohort facts from selected reviewed eligible evidence; owner readiness and no-feasible-change attestations supplement them. PARK precedes known NO-GO failure eligibility, then scale and pilot eligibility, otherwise PIVOT. Numerical approval gates are labelled `GO_*_ELIGIBLE` or `NO_GO_ELIGIBLE`; final owner decisions are separate append-only records. A client cannot submit PCVI/levels or force a final GO when gates fail. Exceptions never change the score or launch spending. Changed evidence reviews require recalculation before final commercial approval.

## Accepted access and retention lifecycle

Local CLI setup/reset; Argon2id password hashes; opaque hashed sessions;30-minute idle/12-hour absolute expiry; reset revokes sessions. No public signup, OAuth, email-delivery service or real owner credentials are provisioned by tests. Single-process rate limits are appropriate only for this local milestone; M7 must review shared/distributed limiting before hosting.

All application data has a maximum90-day lifetime, including owner records. Records referencing an offer/evidence/score/import inherit its earliest expiry; fresh imports/exports must not reset explicit original expiry. Expired rows are immediately inaccessible and physically removed at startup/hourly or by local purge. No application-data retention extension on access. Source/specification files are excluded by owner approval. External downloaded files cannot be remotely erased by this app; expiry metadata and owner deletion duties are explicit. No backups are configured in M1; later restore tooling must discard expired rows. Calibration/outcome history is limited to retained evidence.

## Deferred scope and protocol sources

ENH-04 semantic refinement is preserved as a future requirement, not implemented as a model call in M1. Gmail OAuth, research automation, all external connectors, experiment UI/analytics, payment webhooks and VPS work remain deferred. No unknown provider access is reported as zero demand.

Implementation references checked12 December2026: [FastAPI security](https://fastapi.tiangolo.com/tutorial/security/), [Next.js installation](https://nextjs.org/docs/app/getting-started/installation), and [SQLAlchemy ORM](https://docs.sqlalchemy.org/en/20/orm/quickstart.html). Package lockfiles pin the versions actually installed; these links do not constitute live provider-integration verification.
