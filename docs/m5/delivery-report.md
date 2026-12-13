# M5 technical delivery report

13 December 2026 · Product Intelligence & Commercial Validation Engine

**M5 software is delivered for local preregistration and manual analytics. Real operating acceptance remains pending M4 and two real owner-authorized experiments.** Refresh http://localhost:3000 and open **Experiments** or **Analytics**, using the same owner login. No real experiment was authorized, launched or funded by this work. Existing owner/application data is preserved; no fictional cohort was seeded into the main database.

## Delivered behavior

- Immutable experiment/cohort preregistration: explicit offer version, hypotheses, prospective exposure/buyer thresholds, dates/budget, UTM campaign mapping, refund/stop terms and frozen rule/formula fingerprints. Amendments create new plans/cohorts.
- Owner authorization/start/stop/completion records. Real authorization requires retained three-idea M4 audits and source/reproduction/readiness acknowledgements. Fixture mode is explicit and cannot produce commercial Evidence. Recording actions does not operate external campaigns.
- CSV/JSON preview and atomic commit for manually checked sales/refunds/costs, qualified traffic/account/proposal identities and nonpayment intent. Stable source/order/expense IDs and cross-cohort duplicate guards; unmatched data stays visible.
- Exact INR/FX/tax/refund arithmetic, distinct buyers/new buyers, acquisition and B2B labour, contribution, CAC, conversion, ROAS, break-even and conditional95% Wilson display. Missing costs/denominators show N/A. Reservations, GA4/browser/funnel purchases and CRM intent do not become captured-sale proof.
- Source-checked immutable reconciliation snapshots, statement mismatches/blockers, append-only corrections and later refund restatements. New facts/reconciliations block stale commercial-source use in future scoring and decisions; historical snapshots remain intact.
- Real reconciled willingness/economics/reachability and independent-cohort repeatability can be promoted only as pending Evidence, requiring separate owner review. One valid successful cohort is supported; shared buyers or unlike cutoffs/offer versions cannot establish repeatability.
- Six append-only tables (32 total), migration0004, generated API/schema/source examples, updated vault/requirements matrix, live-access checklist and operating/rollback guidance. PCVI pive-1.1-m1.1 and its implementation fingerprint are unchanged.

## Executed verification

| Check | Result |
|---|---|
| Final backend suite |404 passed,0 failed; includes41 M5 financial/API tests |
| Browser regression |4 M1–M3 journeys passed against M5 |
| New M5 browser journey |1 passed: two fictional plan authorizations, source preview/commit, owner completion, financial reconciliation, fixture exclusion and mobile layout |
| PostgreSQL original guards / fictional score audits |10 passed |
| PostgreSQL financial fixture / M5 guards |9 passed: hand totals,6 no-UPDATE grants and update/delete rejection probes |
| Disposable PostgreSQL migrations |5 passed: upgrade, disposable full downgrade/re-upgrade, M5-only downgrade preserving26 prior tables, re-upgrade to32 |
| Frontend |TypeScript and Docker Next.js production build passed |
| Visual / mobile |Desktop and390px screenshots inspected; body overflow assertion passed |

Independent hand fixture:82600 paise captured −17700 refunded −9900 net included tax =55000 net revenue;35000 variable costs →20000 contribution;5 independent net paid buyers,4 new buyers, CAC3750 paise, ROAS5.5, break-even3. Browser fixture independently produced48000 net revenue and23000 contribution,5 buyers from200 qualified visitors. Both are explicitly fictional tests, not commercial findings.

Tests cover full/partial/late refunds, overrefund/tax errors, duplicate orders/invoices/buyers, source corrections, FX, cost omission, B2B labour, invalid populations, underexposure, unavailable denominators, stop windows, stale sources, real authorization structure and fixture exclusion. Browser verification corrected explicit labels for select controls and local-time defaults. An initial regression attempt overlapped QA service rebuilding; final completed-image runs passed. QA browser groups used an isolated API restart between them to respect unchanged login/mutation controls. One upstream FastAPI/Starlette test-client deprecation warning remains.

All QA used the separate pive-m5-qa project/volume on port3100 or isolated in-memory tests. Unit tests include simulated real-shaped authorization inputs, always fictional and isolated; they do not establish actual M4 completion. Main data was not seeded/cleaned. Disposable migration data was removed; QA containers were stopped after verification. The main project retains its pive-m1 name/volume for continuity.

## Outstanding operating acceptance and risks

M4 still lacks three owner-selected real ideas, reviewed sources, independent owner reproduction and prospective acknowledgement. Two real authorized plans have therefore not been created. Software authorization to start M5 does not waive these prerequisites or allow fixture scores/sales to become real evidence. Technical delivery passes; real milestone/commercial acceptance is **not granted** by this report. M5 does not claim any real success, ranking or payment reconciliation.

GA4/Google Ads/Meta/FlexiFunnels/CRM live accounts, scopes, tokens, quotas, current account pricing/terms and provider sandboxes remain unapproved/unverified. Public docs confirm relevant capabilities/access prerequisites only. No live adapter, webhook or workflow was enabled. Normalized exports are the working fallback. Browser/funnel/CRM events cannot independently prove captured payments. Signed processor reconciliation is M6, not implemented here.

Manual source truth, qualification, price/quantity/tax scope and invoice allocations still require owner review. HMAC/pseudonym keys must be stable across cohorts and stay outside the application/chat. Aggregate GA4 visitor counts without qualified distinct references remain context. Mixed baskets/source-native exports need explicit normalization; no automatic cross-device or fractional attribution is claimed.

Prospective defaults are documented: exact campaign attribution; completed non-reservation captures only; original-booked-rate refunds; half-up INR conversion;14-day default refund resolution;95% Wilson display only for checked independent visitors. Real owners must acknowledge these choices before collection. Different policies require a prospective revision. Delayed refunds/costs and external overspend remain possible; reports preserve actual amounts, flag review and never claim to stop external ads. Early unplanned, legal/delivery/fraud or underexposed stops remain inconclusive/review-required.

Ninety-day/source retention can remove historical comparisons and account identity; imports/snapshots inherit source expiry, external copies need owner expiry handling. UI lists first100 records/plans/snapshots; APIs/export support additional retained data. Remote resources/TLS/backups/restore and operational alerting are later M7 requirements. No deployment readiness is implied.

## Stop point

Delivered local M5 technical scope with real M4/experiment acceptance explicitly open. API/service expenditure₹0. No purchases, real test launches, real captures/refunds, credential access, existing n8n changes, Hostinger changes or remote deployment occurred. No functionality beyond the PRD was added; documented implementation policies do not alter PCVI weights/gates. M6–M8 were not started. Work stops at M5.
