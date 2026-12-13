# M3 completion report

13 December2026 · Product Intelligence & Commercial Validation Engine

**M3 is complete for the local manual/export workflow and fixture-tested adapter contracts.** Live provider access remains unavailable and untested. Refresh http://localhost:3000 and use your existing login; select an offer and open **Market**. The additive upgrade preserves existing owner and application records.

## Delivered

- Research-plan panel: draft unvalidated hypotheses/queries from the brief, edit prospective success signal and sources, explicitly approve a ₹0 manual plan. No connector dispatch or spending occurs.
- Market/competition workspace: demand, competitors, prices, alternatives, reach and pain with original references, scope/date/window, limitations, relevance, hashes/revisions, freshness, filters and evidence gaps.
- Trends CSV: independently normalized0–100 series, censored `<1` and partial values; never converted to monthly searches or zero-demand conclusions.
- Google Ads historical-metrics JSON: preserve groups/close variants and unavailable values; owner checks original source, qualification and overlap before promotion to pending Evidence, then reviews Evidence separately. No automatic total across overlapping keywords; B2B demand still requires verified accounts.
- YouTube exports: labelled public activity/comment context, no buyer/sales/interview inference, author metadata removal and stricter30-day source-data expiry.
- Drive reports: manual file/folder/revision provenance, original hash and explicit linking to unverified M2 Research context with inherited expiry. Live contract checks file allowlist plus actual parent folder and rejects shortcuts/trashed files.
- Manual competitor/alternative/Meta Ad Library observations and asking prices; no scraping or assumed unrestricted API access.
- Read-only fixed-endpoint Ads/YouTube/Drive HTTP contracts tested with fictional tokens and MockTransport. Production collection routes stay blocked; no credential lookup/OAuth connection has been enabled.
- Three append-only tables (26 total), additive migration0003, generated API/schema/examples, updated active vault/requirements matrix, backlog acceptance and current public access/rights/quota preflight.

## Executed verification

| Check | Result |
|---|---|
| Backend regression |348 passed,0 failed; includes53 M3 tests |
| Chromium/PostgreSQL journeys |4 passed,0 failed: M1 source/score/decision flow; mobile/logout; M2 extraction/refinement; M3 plans/imports/promotion/context/mobile |
| PostgreSQL original runtime guards / fictional score audits |10 passed |
| PostgreSQL new market table guards |5 passed: no runtime UPDATE on3 tables; update/delete probes rejected and rolled back |
| Disposable PostgreSQL migrations |5 passed: initial upgrade, full disposable downgrade/re-upgrade, M3-only downgrade to23 prior tables, additive re-upgrade |
| Frontend |TypeScript check and Docker Next.js production build passed |
| Visual review |Desktop and390px mobile inspected; no body overflow in browser assertion |
| Scoring |Rule pive-1.1-m1.1 and implementation fingerprint unchanged; context imports preserve stored snapshots |

Browser testing fixed explicit labels on prefilled plan fields and a cross-screen refresh issue so promoted market metrics appear immediately as pending in Evidence. Repeated QA logins also exercised the existing rate limit; only the isolated QA API was restarted for the final clean run. Production rate limits were preserved. One upstream Starlette/FastAPI test-client deprecation warning remains.

QA used only a separate pive-m3-qa project/volume on port3100 with fictional data. No real owner credentials were read and no QA seed/cleanup ran on the main database. Disposable migration data was removed by its guarded helper. QA containers were stopped after verification; their separate fixture volume is retained. Main project name pive-m1 remains for database-volume continuity.

## Gaps, dependencies and risks

**No live Google Ads, YouTube or Drive account/sandbox was tested.** Public protocol/access documents were checked; actual entitlement, current account quotas, billing/price terms, OAuth consent/refresh, IDs/scopes and contractual data rights still require explicit owner approval and verification. Fixture contracts are not live integration proof. Provider dispatch, scheduling, automatic refresh and credential acquisition are disabled/unimplemented. Optional paid/P2 sources remain outside this milestone.

Imports depend on owner-supplied truthful source scope and permission. Exact provenance and separate Evidence review remain essential. Trend indices, video activity, comments and asking prices cannot establish qualified demand, payment or commercial success. Missing/expired/ineligible facts remain gaps. Unsupported localized/hourly Trends schemas and binary/PDF/DOCX reports require manual conversion to supported formats. Drive manual folder/revision declarations are not API authorization checks. B2B accounts and other quantitative/commercial evidence retain the existing manual M1 path.

All records obey the90-day maximum and source ancestry; YouTube data expires earlier at source observation +30 days. Provider-specific deletion/revocation/notice obligations and external-copy expiry controls are live-use gates. Live quota/reservation dispatch must be reviewed before connecting real credentials. No API price or access entitlement has been invented; quota units are not INR costs. Detailed protocol references and constraints are in connector-preflight.md and implementation-contract.md.

## Readiness and stop

Ready for owner review of local M3. M4 would verify the methodology on three owner-selected **real** ideas and actual source-backed evidence; fictional QA seeds are not that audit and do not rank commercial opportunities. M4 requires separate authorization and suitable briefs/evidence; live sources may remain unavailable with permitted manual fallback.

API expenditure₹0. No purchases, paid calls, ad launches, existing n8n changes, Hostinger changes, payment processing or remote deployment occurred. No functionality outside the PRD was added; the previously accepted ENH-04 remains explicitly tracked. M4–M8 were not started. Work stops at M3.
