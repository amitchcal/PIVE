# M6 test-account acceptance checklist

- [ ] Owner completes real M4/M5 operating acceptance before treating later commercial results as validated.
- [ ] Confirm Razorpay dashboard is in Test mode; record configured test account ID and supported webhook events.
- [ ] Create a dedicated random test webhook secret through local administrator configuration; never paste it into chat/docs or reuse a live secret.
- [ ] Leave live payments disabled; there is no payment creation/capture/refund API in PIVE.
- [ ] Approve a separate HTTPS test callback/staging route before exposing anything externally. Current stack is local only; no tunnel was created.
- [ ] Bind the configured account from Analytics; select a fictional cohort and stable opaque buyer pseudonyms.
- [ ] Deliver a real Razorpay sandbox captured event and verify raw signature/event ID handling; compare provider event logs and sanitized PIVE receipt.
- [ ] Retry identical events, replay duplicates and deliver refund before capture, partial and full processed refunds; verify exact entity IDs/amounts and source-current flags.
- [ ] Check pending/failed events do not count; invalid signatures/account mismatch and overrefund/conflicting facts remain blocked.
- [ ] Reconcile a complete original test statement through a common cutoff, including missing/extra transactions, not merely matching totals.
- [ ] Separately enable read-only API checks only with a dedicated rzp_test_ key; validate permissions, test-account match, current fees/terms and quotas. GET-only requested-ID checks are not whole-account completeness proof.
- [ ] Compare requested-ID captures and all paginated processed refunds; ensure current-state data is not passed off as historical-cutoff data.
- [ ] Re-audit the three retained methodology snapshots and verify scoring fingerprint unchanged.
- [ ] Restore disabled callback/API configuration after test; plan secret rotation/retry draining and remove expired external exports.

Not completed by fixture QA: external account/sandbox access, provider-issued signatures, external callback delivery, provider reconciliation, real M4/M5 acceptance. These do not block local code verification, but block claims of provider-operational acceptance. M7 deployment is not authorized.
