# Database design

[schema.sql](contracts/schema.sql) is a declarative PostgreSQL design reference, not an executed migration. Application-level cross-row invariants below are part of the schema contract and must be implemented with transactional service checks or constraint triggers in the relevant milestone. Do not assume a foreign key alone enforces ownership or immutability.

## Relationships and grain

Owner → ideas → immutable offer versions → hypotheses → evidence records. Sources are reusable provider references; artifacts are content hashes and private paths, not public URLs. Each evidence observation has one metric/unit/window and links a hypothesis; multiple criteria can reuse a source through explicit score bundle links without counting it as independent corroboration.

Rule sets contain ordered criteria and frozen threshold JSON. Scores bind one offer version and rule version, with criterion snapshots and evidence membership. Decisions reference one score and preserve computed recommendation plus owner action/exception. Experiments belong to an offer version; cohorts belong to one experiment. Traffic facts have a provider/source-event grain and cohort/day dimensions; payment events have provider/event grain, normalized financial entries have unique provider transaction grain. Buyers are owner-scoped HMAC pseudonyms; B2B account deduplication uses separately reviewed account pseudonyms.

Budgets have a month/currency/category key. Research runs own reservations and provider cost entries. Each idempotency record binds actor/route/key to payload hash and durable response. Audit events bind action and before/after references. Outcome observations attach to the original score at forecast cutoff, recording 30/60/90-day performance without updating it.

## Invariants not reducible to simple checks

1. All references across offer, hypothesis, evidence, experiment, cohort and score must have the same owner and compatible offer version. Access checks occur on every query, import and callback, even for a single-owner product.
2. An offer's version is unique within its idea; parent must be the immediately preceding compatible version. Only unattached drafts may mutate. Scores, published rules, approved evidence content, ledger entries, registered experiments and decisions are append-only. Postgres role permissions and triggers must enforce this in M1/M5/M6; the design SQL intentionally does not claim to implement triggers.
3. Evidence supersession cannot form cycles or cross offer/metric scope. New versions invalidate current eligibility but never alter a stored snapshot. Review actions are appended; `approved` alone cannot override expired/mismatched/under-sampled facts.
4. A published rule set has exactly ten baseline criteria, weight sum 100, unique order, integer levels 0–5, versioned formulas/quality/decision rules. Replacement demand policy requires a prospective rule version.
5. Criterion row level null → earned=0 and coverage contribution=0; quality contribution=0 for no eligible bundle. Each score must exactly equal its child rows, and upper bound = PCVI + (100−coverage). Store decimal points; do not round until display.
6. Monetary entries use signed minor units by entry kind; positive amount column plus explicit kind avoids ambiguous negative refunds. Captures/refunds/fees are independent entries, deduplicated by external transaction ID. Sum of accepted refunds cannot exceed captured receipt value without reviewed adjustment. Refund and tax allocation is documented, including tax refunded; taxes must not be subtracted twice.
7. FX record stores source, timestamp, base/quote and exact rate used. Reconciliation and score snapshot preserve conversion references. Never sum currencies before conversion; unmatched currency policy is a data gap.
8. Research reservation uses row lock or serializable transaction per budget month. Invariant: settled INR + outstanding reservations + requested ceiling ≤ cap. Unique cost entry prevents double settlement; reservations release atomically with settlement. Additional ₹100 idea override cannot override global ₹1,500 cap.
9. A valid cohort freezes threshold, offer version, policy, exposure and cutoff before launch. Independent buyers cannot contribute repeatability success to multiple cohorts. First-purchase classification determines CAC separately from WTP.
10. Withdrawal/retention workflow reconciles privacy deletion with immutable nonpersonal aggregates. Retention duration is Q-15, not invented here. Audit JSON must not embed secret/customer values.

## Index and retention plan

Index owner/status/created time for portfolio; offer/time and metric/time for evidence; SHA256 and duplicate group for review; rule/offer/cutoff for score retrieval; source/event and provider/transaction unique keys for imports; cohort/date for analytics; run/status for dispatch recovery; actor/time/action for audit. All list pagination uses stable `(created_at,id)` cursor. Append-only tables grow: estimate artifact size, transaction volume, retention and backup multiplication before VPS fit assessment. No partitioning is required until measurements justify it.

M1 migration plan: identity/catalog/source/artifact/evidence/rules/scores/decisions/audit first; future tables introduced by later milestone migrations. M1 downgrade must never discard accepted evidence silently: export, verify backup, roll application back, then explicitly approved schema reversal. M0 executes none of these steps.
