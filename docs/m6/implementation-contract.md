# M6 payment validation contract

## Scope and separation

PRD section M6, REQ-022, US-021/022 and BL-M6A/B: Razorpay test-mode signed webhooks, durable event receipts, immutable captured/refunded transaction projection and source reconciliation. No payment, capture or refund creation endpoint exists. M4/M5 real operating acceptance remains incomplete. Local fixture acceptance does not waive it.

Payment validation is embedded under Analytics, preserving the ten-screen inventory. Six M5 tables remain unchanged; four new append-only tables bring the domain schema to 36 tables. API/schema contracts are generated from the implementation. Scoring and M5 financial formula fingerprints remain unchanged.

## Configuration and trust

Callbacks default to disabled. A local administrator must explicitly configure a dedicated Razorpay Test-mode account ID and webhook secret of at least 32 characters. An authenticated owner acknowledges Test mode and immutably binds that configured account. No secrets are entered in the UI or stored in domain rows/export. The account can bind to only one owner. Dedicated test and live webhook secrets must never be shared.

Razorpay event payloads do not provide an independently authenticated test-mode assertion that PIVE can rely upon. Therefore mode separation depends on correct administrator Test-mode dashboard/secret configuration. PIVE cannot claim to detect a live account misconfigured as test. All accepted records are categorically test-only and have no path to commercial Evidence. Only fictional cohorts can receive test-payment mappings. No live key is accepted by the optional API reader.

## Ingress

POST /api/v1/webhooks/razorpay is intentionally session/CSRF independent, using HMAC-SHA256 on the exact raw body, constant-time signature comparison and the dedicated configured account allowlist. X-Razorpay-Signature and X-Razorpay-Event-Id are required. Maximum body is 256 KiB, enforced while streaming. Invalid signatures, accounts, timestamps, IDs, status/entity inconsistencies, nonpositive/noninteger amounts or unsupported currency/events fail without insertion. Disabled callbacks return 503; invalid signatures 401; account mismatch 403; semantic validation 422; conflicting event replay 409.

Supported events: payment.captured, payment.authorized, payment.failed, refund.created (pending), refund.processed and refund.failed. Only confirmed captured payments and processed refunds affect money. order.paid and browser/CRM purchase events do not become payment proof. INR integer paise only in M6; foreign-currency normalization remains the reviewed M5 import workflow, not an implicit conversion here.

Provider event ID is unique per connection; identical replay returns success with duplicate=true. Reusing the ID for different raw bytes conflicts. Different event IDs for the same transaction cannot multiply money: projection deduplicates payment and refund entity IDs. Conflicting entity facts persist as sanitized forensic receipts but block reconciliation. Owner row locking serializes receipts/bindings/reconciliation in PostgreSQL; unique constraints provide additional protection.

Event timestamp permits up to five minutes clock skew. Events older than their 90-day lifetime are rejected. No short arrival cutoff rejects legitimate delayed retries. Raw payload, signatures, email, contact and notes are not stored; retain only raw SHA256, event/entity/payment reference, event type, amount, currency and event time. Unknown event types require explicit future contract support.

## Deterministic ledger

For a cutoff, select retained events whose provider envelope time is at or before the cutoff. Unique confirmed payment IDs contribute their captured amount exactly once. Unique processed refund IDs contribute once, linked by payment_id regardless of arrival order. Pending/failed refunds and authorized/failed payments contribute zero. Refund-before-capture is retained as orphan and blocks reconciliation until its capture arrives. Refund sum greater than capture or conflicting entity facts blocks reconciliation. Never clamp negative cash or silently repair source facts.

Captured total = sum(unique captured amounts). Processed refund total = sum(unique processed refund amounts). Net cash = captured total minus processed refunds. These are gross cash totals, not tax-adjusted revenue, profit, settled balance or payout reconciliation. Payment fees, taxes, qualification, FX, acquisition and costs remain separately reviewed M5 inputs. No independent-buyer score is inferred from payment IDs.

Owner mapping requires a fixed fictional cohort, payment ID, opaque ref_ pseudonym and order reference. Mappings are immutable/unique per payment and cannot be transferred across cohorts. A mapping error requires a new isolated test exercise rather than editing a retained ledger. Unmapped payments stay visible and block complete test reconciliation.

## Reconciliation and source changes

Owner submits a complete source-checked test statement through a timezone-aware past cutoff, listing every captured payment and processed refund ID with exact amount and currency. Duplicate statement IDs are rejected. Compare entity maps, not totals alone; equal totals with missing/different transactions are mismatches. Reconcile only when entity maps match, every capture is mapped and no orphan/overrefund/conflict remains. Save unresolved snapshots as unresolved, never as evidence. Zero activity can reconcile against an explicitly checked empty statement; it does not validate demand/exposure.

Each immutable snapshot contains source event/mapping IDs and the normalized statement. New late capture/refund/binding changes source_current=false on prior snapshots. Reconcile again without overwriting history. Test snapshots cannot be promoted to commercial Evidence or change scores/decisions. No automatic insertion into the M5 commercial ledger occurs.

Optional POST /payments/{id}/provider-check uses only rzp_test_ keys and GET requests at the fixed api.razorpay.com/v1 origin; no redirects, proxy inheritance or write API. It reads up to 100 retained referenced payments and paginates each payment's refunds, with bounded response size/time/pages. Errors and incomplete pagination fail closed. Result is sanitized and idempotently retained with source expiry. It is a current-state, requested-ID check, not proof of complete account population or a historical cutoff. Owner must independently reconcile completeness. No provider request was authorized/executed during development; mocked adapter tests do not establish provider sandbox acceptance.

## Storage/security/retention

Migration 0005 adds payment_connections, payment_events, payment_bindings and payment_reconciliations. Runtime has SELECT/INSERT/DELETE but no UPDATE; PostgreSQL immutable and retained-delete triggers mirror the prior architecture. ORM guards also reject retained mutation/deletion. Purge runs child-first. Rows inherit earliest owner/parent expiry; event expiry is additionally bounded by provider event time plus 90 days. Exports carry expiry and must be deleted externally by the owner. Code/spec files are exempt. No permanent payment aggregates are introduced.

Webhook receipts use authenticated connection ownership, not caller-supplied owner/cohort IDs. Owner routes retain session, CSRF, idempotency and mutation rate limits. Public endpoint exposure, TLS, edge rate limits and operational monitoring remain M7; the local API has no published port. Callback secret rotation must retain the previous secret for outstanding provider retries or use a controlled retry drain; automatic key rotation is not implemented.

## Sources and pending account acceptance

Reviewed 13 December 2026: [Razorpay raw signature, retries and test guidance](https://github.com/razorpay/markdown-docs/blob/master/webhooks/validate-test.md), [payment event definitions](https://github.com/razorpay/markdown-docs/blob/master/webhooks/payments.md), [refund event definitions](https://github.com/razorpay/markdown-docs/blob/master/webhooks/refunds.md). Public documentation supports the integration contract; actual account credentials, entitlement, test events and API reconciliation remain unverified. No purchases, real money movements, n8n edits or deployment.

Read-only API contract references: [Razorpay refund endpoints](https://github.com/razorpay/markdown-docs/blob/master/api/refunds.md) and [official payment SDK documentation](https://github.com/razorpay/razorpay-python/blob/master/documents/payment.md). These support the fixed GET-only paths and pagination; account execution remains unverified.
