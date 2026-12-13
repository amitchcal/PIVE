# M2 completion report

13 December2026 · Product Intelligence & Commercial Validation Engine

**M2 is complete for local mock/manual operation.** The existing workspace at http://localhost:3000 was upgraded to schema0002_research_workflow. Your owner account and existing owner/idea/offer/evidence/score/decision counts were preserved. Sign in with the same email/password. No owner setup is needed again.

## Deliverables

- Research workspace with explicit approval/reservation, dispatch/cancel, persistent status, bounded retries and cache.
- Gemini/OpenAI mock-first adapters plus constrained, disabled live HTTP adapters; grounded candidate extraction and original-source review before pending Evidence promotion.
- UTF-8 Markdown/text/normalized JSON consumer research exports without API access or charges.
- Signed prepared connector jobs and raw-body HMAC callbacks, key rotation, replay/run/provider checks and durable receipts. No existing n8n workflow was touched or executed.
- Atomic ₹1,500/month allowance and ₹100 idea-target override, uncertain-cost holds, final billing/FX reconciliation and visible overruns.
- Requested idea refinement: review/edit/accept/reject alternatives; wording preserves offer/score; substantive acceptance creates a new offer version without transferring evidence. Mock suggestions are illustrative and unvalidated.
- Additive10-table migration, generated API/schema contracts, examples, operator guidance, updated story vault/requirements matrix, backlog acceptance and risks/live preflight.

## Executed verification

| Check | Result |
|---|---|
| Portable backend regression |295 passed,0 failed; includes47 M2 research/provider tests |
| Chromium/PostgreSQL browser journeys |3 passed,0 failed: M1 full journey, mobile/logout, M2 extraction/refinement |
| PostgreSQL M1 guards / independent fictional score audits |10 checks passed |
| PostgreSQL M2 budget race / permissions / deletion guards |4 checks passed |
| Disposable PostgreSQL migrations |5 checks passed: upgrade, full disposable downgrade/re-upgrade, M2-only downgrade, additive re-upgrade |
| TypeScript / production build |Passed; Next.js build executed in Docker |
| Desktop /390px mobile visual review |Screenshots inspected; fictional QA data only |
| Main local upgrade |M2 health/UI available; anonymous research denied401; existing row counts unchanged |

Browser testing found and fixed a PostgreSQL immutable-row review-lock error and a race where completed status could appear before candidate results refreshed. Final backend and browser runs passed after those fixes. One upstream FastAPI/Starlette test-client deprecation warning remains; it does not affect current execution.

All browser/fixture/concurrency tests used a separate pive-m2-qa project and volume on localhost:3100. Those containers were stopped after verification. The main pive-m1 project name is preserved for volume continuity. No QA seeding/cleanup ran against the main owner database. The disposable migration database was dropped by its own guarded helper.

## Gaps, dependencies and risks

Live Gemini/OpenAI model/account access, paid quotas/prices/billing and real n8n delivery have **not** been validated. Both paid research and outbound n8n dispatch remain disabled. No real provider credentials were accessed. A new local callback signing key was generated privately in .env and excluded from the package. Consumer subscriptions do not provide API credentials.

Research presently extracts from supplied artifacts/reports; it does not independently browse the web. Mock refinement uses illustrative templates, so it cannot establish semantic or commercial superiority. PDF/DOCX report parsing is not implemented; export to UTF-8 Markdown/text or normalized JSON. Candidates still need source verification and evidence adequacy review.

Actual API invoices can arrive late or exceed estimates. Unknown costs stay reserved; final actual overruns are recorded truthfully. Costs attach to the approved run's IST month; cross-month invoices require manual reconciliation. The daily reconciliation procedure is documented and exercised with fictional final/unknown/overrun billing cases; no billing API or scheduled daily job is configured. Ninety-day retention may remove comparative history, including account identity. External exports/provider retention require controls before live use.

This is a single-instance local background worker, not a production distributed queue. Remote TLS, Hostinger sizing, backup/restore and isolated deployment remain later milestones. Full details: implementation-contract.md, callback-and-export-contract.md and risks-and-live-preflight.md.

## Readiness and stopping point

Ready for owner review of local M2 and subsequent authorization of M3 market-workflow scope. M3 can retain unavailable connectors/manual fallbacks where access is absent. Live M2 requires separate owner approval, verified current pricing/privacy/quota limits, explicit scoped keys and a reviewed new n8n integration if desired.

No purchases, paid calls, ad launches, payment processing, existing n8n changes, Hostinger changes or remote deployment occurred. API expenditure for this work:₹0. M3–M8 were not started. Work stops at M2.
