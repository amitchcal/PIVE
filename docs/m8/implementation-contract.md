# M8 calibration and commercialization review contract

## Scope

REQ-018, US-026/027 and BL-M8A/B: retained score/forecast links, 30/60/90-day reconciled outcomes, versioned descriptive reports and exports. UI remains in Decisions within the existing ten-screen inventory. No SaaS/multi-tenancy, probability model, automated commercialization, weights/threshold tuning, data purchase or deployment. Prior real M4/M5, provider and M7 VPS acceptance remain open; local technical authorization does not waive them.

## Forecast freeze and clock

One immutable forecast per experiment, bound to exactly one score, offer version and cohort. Capture server registration time, original score creation/input hash/PCVI/ECI/recommendation and frozen rule fingerprint. There is no public backdate parameter. Real registration must precede collection and use an already owner-authorized real experiment. Fictional score names cannot become real forecasts; fixture forecasts remain explicitly labelled and excluded from real analysis. Later score recalculation never changes the frozen forecast.

Horizon cutoff = registration time +30/60/90 full elapsed days, rounded forward to the next UTC minute (at most59.999999 seconds), matching the existing Analytics datetime-local control. Use the exact displayed UTC/local cutoff in a source reconciliation. Rounding never shortens follow-up or extends retention. Status is NOT_DUE, DUE or UNAVAILABLE_DUE_TO_RETENTION. Due >= forecast/source expiry is unavailable, not a zero or a failed demand test. An exact90-day horizon cannot survive the current fixed90-day forecast/source maximum;60 or even30 days may also be unavailable if source expiry is earlier.

## Outcome sources and corrections

Owner explicitly checks original sources and links a completed, adequately exposed, cost-documented, reconciled M5 snapshot of the same cohort/offer through the exact horizon cutoff. Require matching fixture/real modes and retained source records. Report net revenue, acquisition spend, costs and contribution from that snapshot; do not infer them from score, CRM intent or Razorpay test payments.

Snapshots must be the latest reconciliation at that same horizon cutoff. New source records with occurred_at <= horizon and created after its reconciliation make that outcome stale; reconcile and append a new outcome/report. Later-window data does not rewrite a prior horizon. New snapshots at a different horizon do not automatically invalidate earlier comparable windows. Historical reports remain immutable, with dynamic source-status flags. Corrections append a new outcome referencing the previous one and inherit its earlier expiry. Unresolved/stale sources block new reports using them.

## Comparable tests and descriptive statistics

Reports select distinct forecasts of one immutable offer version and one horizon. Group by score rule/version/hash, analytics version/hash, collection duration, product type, budget/allowable acquisition, stop/refund terms, exposure/buyer thresholds, acquisition unit, payment/attribution/FX policy and actual/conservative cost basis. Campaign IDs are attribution identifiers, not a comparability group: offer channel remains frozen. Unlike policies are never pooled.

Only retained real completed comparable outcomes count toward analysis. Fixture rows may appear in explicitly labelled descriptive tables but count as zero real tests. Different forecasts cannot reuse a cohort (one forecast per experiment; one cohort per experiment). If net buyer pseudonyms overlap, exclude both affected tests from the independent group and show their IDs. Disjoint buyer sets are a conservative check, not proof of randomized independent sampling; real comparability and qualification still require owner source review.

At least20 eligible tests per group are required before exploratory rank/order-disagreement calculations. Below20, show retained row-level descriptive results and an unavailable-analysis reason. Do not pool horizons/groups to reach20. This threshold is a PRD management rule, not a claim of statistical power or representativeness.

Spearman is Pearson correlation of average-tied ranks of frozen PCVI and actual net contribution, reported to8 decimals. Constant input yields N/A. Pair ordering: a positive product of PCVI difference and contribution difference is concordant; negative discordant; zero tied. Ordering disagreement = discordant/(concordant+discordant), N/A when denominator zero. These are descriptive ordering errors, not currency forecast errors or sales probabilities. No p-values, fitted model, automatic threshold adjustment or causal claim. PCVI is not a currency prediction, so subtracting rupees from PCVI would be invalid. Optional owner numeric revenue forecasts would be a separately proposed enhancement; not implemented.

Reference: [SciPy rank-correlation definition and constant-input behavior](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.spearmanr.html). The implementation uses standard-library arithmetic, with ascending/reverse/tied/constant hand fixtures; no new statistical package.

## Reports, history, retention and security

Three append-only tables (39 total): calibration_forecasts, calibration_outcomes, calibration_reports. Migration0006 adds runtime SELECT/INSERT/DELETE and immutable/retained-delete triggers, no UPDATE. Owner-row locking serializes writes/version allocation; unique experiment forecast and per-offer report version constraints prevent duplication. Existing session/CSRF/idempotency/rate controls apply. There are no public calibration routes.

Reports preserve original score IDs and source snapshot/outcome IDs, cutoff/horizon, exact cash metrics, group rules, fixture exclusions, rank results and limitations. Re-reading/export adds source-current checks without changing stored payload. Global export includes the three tables and current report source flags. Export expiry is unchanged; delete external copies at the embedded expiry. Scores and M5 formula files remain unchanged.

Forecast expiry inherits score/experiment/cohort/owner. Outcomes inherit forecast/snapshot/previous-outcome expiry. Reports inherit every selected retained forecast/outcome/snapshot/offer. Purge runs reports→outcomes→forecasts before commercial parents/scores. Expired rows are inaccessible immediately and deleted through existing maintenance. Unknown/deleted/foreign forecasts return the same unavailable-history response. No tombstone, unavailable-count history or aggregate is retained to reconstruct deleted facts. Static specifications/code remain outside application-data deletion.

## Acceptance limits

Actual retained real calibration count is currently zero. Synthetic fixture clocks/direct-storage boundary tests demonstrate software only; they never create actual historical forecasts or real validation. Local delivery can pass technical tests without claiming20 real observations or commercial readiness. M7 VPS/n8n assessment and real M4/M5/provider acceptance remain independent prerequisites. No permanent history or unsupported90-day promise.

Report versions are allocated from remaining retained rows; expired reports are purged before allocation. Once history has expired, a version number may restart. The unique report ID identifies the artifact; no permanent lifetime counter is retained.
