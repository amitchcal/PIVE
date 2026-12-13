# M2 risks and live-use gates

| Risk / gap | Control now | Before live/remote use |
|---|---|---|
| Fabricated or misinterpreted model facts | Exact source/quote/date/value/scope checks; unverified candidates; separate owner Evidence review | Inspect originals, sampling and rights; never substitute model agreement for evidence |
| Prompt injection / secret disclosure | No tools; untrusted content separated; strict outputs; text rendering; PIVE-prefixed environment secrets | Review provider privacy/data-processing terms, prompt logging and redaction; use nonpersonal aggregate inputs |
| API overspend / ambiguous timeout | Atomic ₹1,500 admission cap, conservative max-attempt quote,3 attempts, unknown cost retained | Verify current account/model prices, quotas and actual billing; approve live access separately; daily manual reconciliation |
| Delayed invoice overrun / month attribution | Actual overrun retained and new admission blocked for its budget month | Costs attach to the run's IST approval/service month, not invoice cash date; reconcile cross-month statements explicitly; cash accounting is later scope |
| Existing n8n/VPS impact | Separate local Compose project/network; outbound dispatch disabled; prepared jobs only | Assess Hostinger resources and isolated new workflow/endpoint; review DNS/egress/TLS; never alter existing workflows implicitly |
| Webhook tamper/replay | Raw-body HMAC, domain separation,5-minute skew, durable nonce/event receipts, source/run binding | Unique secret and rotation plan; raw-byte handling in new workflow; verify with test-only fixture before any paid action |
| Retention removes useful history | Fixed90-day maximum and source ancestry; minimal separate financial approvals; cache never extends privacy | External exports/provider copies/backups need expiry controls; no promise of90-day comparisons when sources expire earlier |
| Account/runtime compromise | Existing owner-only auth/CSRF/session policy; immutable DB facts and limited runtime grants | Local administrator controls still matter; remote TLS/backup/restore/resource review belongs to M7 |
| Single-instance worker interruption | Durable queue state, bounded retry, interrupted jobs held for review | Multiworker/distributed queue and operational alerting require a separately documented enhancement if needed |
| Export formats and model availability | UTF-8 Markdown/text/normalized JSON; clear unavailable states; mocks labelled | PDF/DOCX parsing, browsing/search and consumer-app automation are not implemented; convert exports manually. Verify actual account/model access before enabling adapters |

No live credentials were acquired/read, services bought or provider calls made for M2. A new local signing key was generated without displaying its value. Billing/FX tests use fictional facts. Outstanding live preflight owner: project owner, with engineering/security support; do not treat disabled adapters as operational provider approval.
