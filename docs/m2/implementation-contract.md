# M2 research workflow contract

Accepted scope: owner request “continue M2”, continued13 December2026; PRD1.1 and M0 backlog BL-M2A/B/C, plus requested ENH-04 (BL-M2D). M1's scoring rule and immutable historical snapshots remain unchanged. M3 market adapters, experiments, payments, hosting and calibration are outside this release.

## Architecture and screens

Next.js Research workspace → same-origin FastAPI → PostgreSQL research records. A bounded local background worker claims a committed queued run, commits its running state, invokes an adapter, then validates and commits the result in a separate transaction. Persistent status permits restart recovery; interrupted uncertain work is held for owner review rather than blindly repeated. This single-instance local worker is not a distributed production queue.

Research is the seventh navigation screen. Idea brief also embeds a compact refinement panel. Portfolio/comparison and Settings now show settled research costs. The research screen includes explicit approval, maximum reservation, dispatch/cancel/status, report upload, candidate review, suggestion editing and final cost reconciliation.

Ten additive tables: research_budgets, research_runs, research_reservations, research_costs, research_claims, idea_suggestions, suggestion_reviews, research_cache, research_documents, research_callback_receipts. Total23 domain tables. Migration0002 depends on0001; no owner, password, offer, evidence or score rewrite. Immutable facts have no runtime UPDATE grants; mutable status/counters have column-scoped grants. Guarded deletes enforce retention. API/schema snapshots are in contracts/.

## Research lifecycle and limits

All runs require owner approval, an existing unexpired offer version,1–5 queries of1–500 characters, and a reservation before dispatch. Modes: mock (default), manual consumer export, prepared n8n connector, and administratively disabled live API. Maximum3 provider attempts; timeout30 seconds; exponential delay respects longer Retry-After. Up to10 selected evidence records,10 documents and10 direct source artifacts; final catalog max20 entries/60,000 excerpt characters and60,000 report characters. Provider response max1 MiB; callback max1 MiB. No source URL is fetched.

Reserved → queued → running → succeeded/partial; transient errors → retry_wait, permanent/uncertain failure → review or failed. Reserved/queued cancellation releases known unissued cost. Cancellation after issue retains uncertain cost. Queued/retry statuses survive restarts; running work older than2 minutes enters review. Prepared jobs remain waiting_callback until callback/cancel/expiry; external workflow operators own their timeouts and bounded attempts. Mock/manual terminal failures release reservations. A local failure before any charge is possible can release; ambiguous API failures retain the full reservation.

Cache key includes provider/mode/purpose/queries/complete offer/source context/documents/scenario; freshness1 hour. Cached results are revalidated, cost zero, and do not extend original privacy expiry. Mock outputs are clearly labelled demonstrations, never represented as live research. Gemini/OpenAI adapters provide constrained JSON extraction from supplied material; this milestone does not implement autonomous web search.

## Evidence and scoring invariants

Every quantitative claim must cite a supplied original-source reference, quote text present in its artifact, and match criterion, metric, value, unit, denominator, observation date, audience and geography. Canonical source identity removes tracking parameters/fragments; conflicts are rejected for review. Same source/metric/date/value across models counts once. Agreement between models is not independent corroboration. Extraction confidence is not ECI, commercial validation or probability of success.

Claims become separate unverified candidates. The owner must check the original source and promote to pending Evidence, then separately approve provenance/relevance/adequacy in M1's review flow. Models cannot fabricate/promote payment, independent-buyer, unit-economics or repeatability records. A report, URL or model assertion alone does not earn a score. Failed/unsupported research never deletes approved evidence or recalculates historical snapshots. Rule pive-1.1-m1.1 and its fingerprint are unchanged.

Documents/queries/offer text are untrusted data. Providers have no browsing, command, credential, scoring, spending or other tools. Output is schema-validated and rendered as text. Unexpected output is rejected; raw provider error bodies/keys are not persisted.

## Budget, costs and daily reconciliation

INR minor units only: hard admission cap150000 paise (₹1,500), idea target10000 (₹100). Budget month is Asia/Kolkata. Admission locks the owner/month budget and atomically checks settled + reserved + proposed ≤ cap. Exceeding the idea target requires an explicit reason; it never bypasses the monthly cap. Different retries share the original job reservation. Paid work additionally requires a configured conservative per-attempt maximum and ceiling ≥3×that amount.

Unknown actual cost is not zero. Owner-confirmed final billing creates one append-only cost fact per reservation, with a unique billing reference. The reservation is settled and its ceiling released atomically. Foreign-currency costs require explicit rate/date/source, exact Decimal conversion and upward rounding to paise; tax/other charges are included in the final INR amount. External delayed billing can exceed the estimate/cap: record truthfully, show overrun, block new reservations. This is admission control, not a guarantee against a provider's later invoice.

Daily operator process: open Research budget and Unconfirmed costs; compare provider statements/export totals against each run/reservation, record final billing reference and inclusive amount, leave unresolved charges reserved, investigate overrun/disagreement before enabling more work. Zero/actual/overrun and duplicate reconciliation paths are exercised with fictional tests. No provider billing API, daily scheduler, exchange-rate fetch or paid statement access is configured. All mock/manual work in this release costs zero.

## Idea interpretation and refinement (ENH-04)

The supplied structured brief preserves original text; scores depend on eligible evidence, not grammar or tagline. Suggestions show changed fields, assumptions, rationale and evidence needed, always labelled unvalidated. Owner can edit/accept/reject.

Wording acceptance records a presentation note in an immutable review; underlying offer/evidence/score unchanged. A substantive variant creates a new immutable offer version after owner review; original text and prior versions remain, no evidence or score is transferred. The UI keeps the current offer selected until the owner chooses the new version. Example niche suggestions in mock mode are illustrative, not proof that Electrical Engineers want Notion templates. Live semantic generation remains disabled pending separate provider approval.

## Retention

Every application record expires no later than90 days from its creation and owner/source ancestry. Derived content inherits earliest source expiry; reused artifacts cannot restart privacy lifetime. Cache freshness is separate from deletion. A financial authorization/settlement is an original minimal accounting fact, with no research excerpts; its own lifetime is capped by the owner/month budget and90 days. If research content expires before billing settles, its minimal uncertain reservation remains until its original financial expiry; it is never silently changed to free usage. Budget/run parents share the necessary expiry ordering. Credentials remain environment-only; source/specification files are exempt by owner decision. External copies/provider retention need operator controls before live use.

## Configuration and boundaries

Default Compose explicitly disables paid research and outbound n8n dispatch. No model/provider key is required for mock/manual operation. PIVE-specific keys are looked up only by enabled live adapters; consumer subscriptions are not API credentials. Callback keys are environment-only and redacted from settings/exports. Signed prepared job files contain only scoped short-lived signatures; protect them as authorization artifacts and regenerate after5 minutes.

Live preparation requires owner authorization, current model/pricing review, conservative output/token/rate ceilings, explicit PIVE-prefixed secrets, provider privacy settings, and isolated new n8n workflow review. The optional outbound sender accepts only a configured HTTPS hostname and /webhook/pive- path, rejects private DNS addresses and redirects. DNS resolution/rebinding and egress controls must be reviewed before remote/live deployment. Existing n8n workflows are neither discovered nor edited. No purchase, ad launch, live payment or Hostinger deployment is authorized here.
