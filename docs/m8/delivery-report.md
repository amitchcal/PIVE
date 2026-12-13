# M8 technical delivery report

13 December 2026 · Product Intelligence & Commercial Validation Engine

**M8 local descriptive calibration is implemented. Actual calibration/commercialization acceptance remains pending retained real outcomes.** Open Decisions → Calibration and outcomes. No predictive model, score tuning, permanent history, SaaS, paid API or VPS deployment is introduced.

## Delivered behavior

Immutable score/cohort forecasts with a server registration clock; explicit30/60/90-day due/retention-unavailable states; owner-reviewed exact-cutoff M5 outcome links; spend/revenue/contribution tables; immutable report versions and expiry-preserving JSON exports. Dynamic source checks flag late facts or revised reconciliation, and new reports require current sources. Historical scores are unchanged.

Comparable groups use one offer version, one horizon and matching frozen rules/collection/budget/refund/exposure/cost policies. Real analysis requires at least20 retained completed independent comparable tests; fictional rows never count. Shared buyer references exclude both affected tests. Tied-rank Spearman and ordering disagreement are exploratory; constant/missing cases show N/A. PCVI is not subtracted from rupees or presented as a sales probability. No fitted forecast or automatic commercialization decision.

Three append-only tables bring the domain schema to39; migration0006 grants no runtime UPDATE and installs immutable/retained-delete protections. Forecasts/outcomes/reports inherit earliest source expiry and purge before their parents. Exact90-day follow-up with its original linked forecast/score cannot be retained under the approved90-day lifetime; earlier-source expiry may also prevent30/60-day comparisons. No deleted history is reconstructed, and report version numbers do not preserve a permanent lifetime counter.

## Verification evidence

Executed counts and logs are in verification.json. Seven browser journeys,33 PostgreSQL financial/immutability checks and five disposable migration checks passed. TypeScript, production build and desktop/mobile visual checks passed; the additive main upgrade preserved all36 existing table counts and left all three new tables empty. The full backend run passed469 tests; the final focused calibration run passed24 after the final version-expiry safeguard (these runs overlap and are not additive). Tests cover horizon rounding/expiry, wrong/not-due cutoff, unresolved/underexposed costs, fixture/real modes, ownership/CSRF inherited controls, immutable reports, source changes, same-horizon restatement, future-window isolation, unknown/deleted history, score preservation,19-versus20 tests, buyer overlap, tied/constant/reversed ranks and expired report versions.

Browser QA exercises existing owner/research/market/experiment/payment flows plus M8 freeze → due fictional outcome → report v1/v2 → export → mobile. Historical elapsed-time tests are explicitly synthetic clocks in a separately guarded fictional QA database; no public forecast-backdate API exists. An administrator reset affected only the three fictional calibration tables after an initial UI wait failure; the main database was never seeded/reset/cleaned. That failure was traced to a successful forecast response followed by a slow refresh, not a rejected write. Final browser waits explicitly accommodate the observed local latency.

An initial regression overlapped service recreation; another run encountered an ENOSPC trace write. Follow-up checks showed roughly2 GiB available on the workspace drive and a healthy database; no existing images, volumes or data were pruned. Stable sequential reruns are the acceptance evidence. Local disk/latency headroom remains an operational concern and does not establish Hostinger suitability or a production SLA.

## Gaps and readiness

There are zero retained real completed calibration observations in the main application. Fictional test totals and synthetic real-shaped in-memory boundary tests do not establish actual20-test acceptance, demand, commercial success, probability accuracy or causality. Real M4 source/idea approval, M5 experiments, provider sandbox acceptance and M7 Hostinger/n8n assessment, operational backups/capacity and deployment approval remain pending.

A source reconciliation must use the exact horizon cutoff, rounded forward to a UTC minute to match Analytics controls. Delayed/corrected facts may make reports stale and require a new outcome/report. Strict same-offer/policy grouping and overlapping-buyer exclusion may leave very small groups. Deleted history is unavailable; future comparisons cannot be promised beyond retention. External exports require owner deletion at embedded expiry. Report IDs uniquely identify artifacts even if version numbering restarts after expired history is removed.

The main local database is upgraded additively only after QA, preserving owner and existing records. The independent M7 staging stack is not changed. All live calls, payments and outward n8n actions remain disabled. Source bundles exclude runtime environments, keys, databases, test traces, backups and certificates. No GitHub/Supabase/Vercel connection, hosting migration or publish action is performed merely because links were offered.

## Stop point

M8 local technical scope delivered; real outcome/commercialization acceptance remains open. No services purchased, external credentials accessed, live provider/payment calls, n8n workflow modifications, Hostinger/DNS/firewall changes, public SaaS or deployment. Stop after M8.
