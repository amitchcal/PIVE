# M6 technical delivery report

13 December 2026 · Product Intelligence & Commercial Validation Engine

**M6 provides local test-payment validation under Analytics. Actual Razorpay sandbox acceptance and real M4/M5 operating acceptance remain pending.** The main application retains the existing owner account and data. Payment callbacks and outbound API checks remain disabled there by default. No payment, capture or refund was created.

## Delivered

- Raw-body HMAC-SHA256 Razorpay callback verification, configured dedicated test-account binding, bounded streaming input and explicit validation failures.
- Immutable event receipts with event-ID replay protection and entity-level financial deduplication; sanitized fields/hash only, excluding customer email/contact/notes and raw payload/signatures.
- Deterministic INR captured/processed-refund/net-cash ledger. Refund-before-capture, partial/full refunds, duplicate/reordered delivery, nonfinal/failed events and conflicting/overrefunded entities are handled explicitly. Unmatched payments remain visible.
- Authenticated owner mappings to fictional cohorts only; exact per-entity source-checked statement reconciliation, immutable history and source-current changes after late events/mappings. Test payments have no commercial Evidence promotion or automatic M5 import.
- Optional read-only test-key API adapter with fixed provider origin, no redirects/proxy inheritance, bounded pagination/response/time and no write operations. Requested-ID current-state checks explicitly do not prove whole-account or historical-cutoff completeness. Disabled and uncalled against real providers during this work.
- Analytics test-payment controls with desktop/mobile checks, four new append-only tables (36 total), migration 0005, API/schema contracts, updated vault/traceability, test-account checklist and backlog separation.

## Verification

439 backend tests passed (35 M6 cases), followed by 55 payment/API checks after the final export-lineage change. Six browser journeys, 27 PostgreSQL checks and five disposable migration checks passed. TypeScript and Docker production build passed; desktop/390px mobile screenshots were inspected. Main local health and unchanged existing record counts were verified, with all four new payment tables empty and payment access disabled. Execution evidence is in verification.json and included logs. Coverage includes raw signature tampering, invalid accounts/IDs/times/amounts/currency, replay/conflicting event IDs, transaction duplicates, ordered/reordered partial/full refunds, failed/pending exclusion, overrefund/conflict blockers, exact statement entities, immutable records, stale snapshots, retention, ownership/CSRF and fixed-origin GET-only provider mocks. Adapter mocks do not establish actual provider acceptance.

The independent browser fixture uses 10000 paise capture minus 2500 paise processed refund = 7500 paise net cash. This is deliberately not tax-adjusted revenue or profit. Separate M5 fixtures continue to test contribution, fees/taxes and acquisition costs. Existing PCVI and M5 formula fingerprints are unchanged. Three original fictional scoring snapshots are independently re-audited in PostgreSQL.

Browser QA initially omitted selecting an active offer; the corrected journey explicitly selects the intended offer/cohort and passes. An initial isolated QA configuration used a port outside the existing loopback-cookie allowlist; it was moved to the already approved local QA port without widening authentication policy. Main account/data were not seeded, reset or cleaned. All fictional financial records exist only in the separate M6 QA volume or isolated test databases.

## Gaps, dependencies and risks

Real M4 selection/source review/independent score reproduction and real M5 experiments remain incomplete. Technical M6 delivery does not accept those milestones or validate real demand/revenue. Actual Razorpay Test-mode access, provider-issued signatures/callback delivery and provider account/API reconciliation are unverified. See provider-checklist.md before external testing.

Razorpay payloads alone cannot prove Test mode: correct administrator dashboard/account/dedicated-secret configuration is essential. A live secret must never be reused. The GET adapter rejects live-key prefixes; it does not independently attest account ownership/completeness beyond the configured credentials. Partial statements and current-state reads cannot establish historical completeness. Owner source checks remain required.

INR-only test receipts, supported event allowlist, at most 100 requested payment IDs for API checks, bounded refund pagination and latest 100 history entries are explicit limits. No settlements, payouts, disputes/chargebacks, multicurrency processor accounting, taxes/fees inference or automatic paid campaigns are added. Source conflicts/orphans/overrefunds block acceptance rather than being silently corrected. Erroneous immutable test mappings require a fresh isolated test exercise. Secret rotation/retry draining requires local administrator handling; automatic previous-key rotation is not implemented.

Ninety-day earliest-source expiry still applies to receipts, mappings, statements and derived history. External exports need owner deletion at embedded expiry. Public callback exposure requires separately approved TLS, edge rate controls and operational monitoring; none was deployed. M7 infrastructure/restore acceptance is outstanding.

## Stop point

M6 local technical scope only. No live payments, payment creation, real captures/refunds, purchases, paid API calls, external credential access, n8n workflow modifications, Hostinger changes or remote deployment. Main Razorpay callback/API remain disabled. M7/M8 were not started. Stop after M6.
