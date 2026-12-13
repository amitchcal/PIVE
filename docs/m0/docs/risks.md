# Threat model and risk register

Assets: owner session, provider keys, immutable research evidence, interview content, buyer pseudonyms, ledger/reconciliation totals, budget balance, historical scores and current n8n service health. Actors: owner, external provider/n8n callback sender, untrusted uploader/web page/model output, unauthorized internet client and compromised dependency. Trust boundaries are browser→API, API→database/artifact store, API→n8n/provider, public callback→API and backup/export→storage. M0 introduces no exposed service.

Likelihood and impact are qualitative planning estimates, not measured probabilities. Residual risk remains until controls are implemented and tested. Owner accountability: Amit for product/access/cost/legal choices; engineering lead for technical controls; QA lead for verification (roles, not named staffed people).

| ID | Category and failure | Likelihood / impact | Mitigation, validation and gate |
|---|---|---|---|
| RISK-01 | Security: owner session theft, CSRF, broken object authorization | Medium / critical | Allowlisted auth/cookies/CSRF/expiry and server-side ownership checks; QA-AUTH before M1 acceptance |
| RISK-02 | Security: URL import SSRF into localhost, metadata or n8n | High / critical | Allowlist schemes/hosts, resolve and reject private ranges including IPv6, revalidate redirects/DNS; QA-SSRF before URL fetch enabled |
| RISK-03 | Security: evidence prompt injection exfiltrates keys or dispatches tools | High / critical | Separate untrusted content, schema validate claims, no tool instructions from sources, constrained adapter permissions; QA-INJECTION M2 |
| RISK-04 | Security: upload exploit, parser exhaustion, CSV formula injection | Medium / high | MIME/extension/size/row bounds, quarantine, safe parsers/no macros, output escaping; QA-IMPORT M1 |
| RISK-05 | Security: forged/replayed callback and leaked secret | Medium / critical | Raw-byte HMAC, event/run dedup, key IDs/rotation, scope checks, redacted logs; QA-CALLBACK/LEDGER M2/M6 |
| RISK-06 | Security: public database or shared n8n network compromise | Medium / critical | Isolated Compose/role/network, no DB host port or Docker socket, TLS owner auth, staging checks; M7 blocker |
| RISK-07 | Privacy: hashes/interviews/prompt exports expose personal information | Medium / high | Aggregate-first, owner-scoped keyed pseudonyms, minimize prompts, retention/deletion/export policy Q-15, restricted backup keys; M1 blocker |
| RISK-08 | Integrity: late amendments/refunds or rule edits rewrite decisions | High / high | Append-only artifacts/rules/scores/ledger, frozen input/hash/cutoff, new snapshots and audit; snapshot/ledger tests |
| RISK-09 | Cost: concurrent jobs, retry charges and delayed metering exceed allowance | High / high | Atomic reservations, bounded dispatch, provider idempotency, cushion, retain unknown reserve, reconcile daily; QA-BUDGET M2; external overrun remains possible |
| RISK-10 | Cost: taxes/FX/grounding/prepaid minimums/subscriptions omitted | High / medium | Dated unit pricing/FX/tax record, separate planning vs enforced cost, paid data disabled; credential checklist before paid API |
| RISK-11 | Operations: VPS resource exhaustion disrupts existing n8n | Medium / critical | Read-only assessment, peak headroom/load validation, isolated rollout, backup and restore, local fallback; M7 blocker |
| RISK-12 | Data quality: search overlap, stale sources, biased interviews, duplicates across models | High / high | Scoped overlap groups, dates/recency, qualified sample counts, source dedup, reviewer limitations; null when ineligible, not zero |
| RISK-13 | Data quality: intent/browser event/won opportunity treated as payment | High / critical | Captures/refunds/reconciled statements only, separate analytical and financial records; QA-LEDGER and audit before commercial GO |
| RISK-14 | Data quality: unlike cohorts/currencies, new versus repeat buyers, missing costs | High / high | Frozen offer/attribution/window/FX, unknown cost flags, buyer independence, B2B labour inclusion; QA-ATTRIBUTION |
| RISK-15 | Methodology: rule gaps produce nondeterminism or optimistic GO | High / high | Resolve Q-01–12/17–18/22–23, version rules prospectively; boundary vectors and independent snapshot audit before freeze |
| RISK-16 | Methodology: small sample/management score presented as sales probability | High / high | Display denominators/coverage/ECI/limitations and applicable Wilson interval; M8 ≥20 comparable exploratory reports, no predictive probability |
| RISK-17 | Access/rights: API approvals unavailable or source use violates terms | High / high | Connector preflight/least privilege/commercial rights, manual fallback, no restricted scraping; disable unavailable sources |
| RISK-18 | Recovery: backup exists but cannot restore or keys lost | Medium / critical | Encrypted verified backups, off-host location policy, staging restore with hashes/ledger totals, proposed RPO/RTO accepted and measured M7 |
| RISK-19 | Governance: hidden policy changes or unapproved spending/deployment | Medium / high | Stable decision log, explicit owner approval scoped per action; no automated launch; ENH register for extras; stop at each milestone |
| RISK-20 | Finance: refund replay/out-of-order events double count or corrupt totals | High / critical | Delivery and transaction uniqueness, refund linkage, quarantine overrefund, reconcile statement cutoff; M6 and release blockers |

## Data quality acceptance rules

Completeness requires provenance/metric/unit/date/geography/audience/offer/raw hash/reviewer and rule-specific sample. Freshness uses observed date and reconciliation cutoff. Uniqueness uses original source IDs/artifact hashes plus semantic overlap groups. Validity enforces ranges/units/currency/window and numerator≤denominator. Consistency requires same offer/cohort policy and no unresolved credible contradiction. Traceability requires score-to-approved-evidence links and stored input snapshot. Provider unavailable, missing values and sample bias are visible gaps; none can be imputed as successful or failed demand.

## Release risk posture

Critical security, ledger mismatch and n8n-isolation failures block release. Missing API approval alone need not block manual M1; missing scoring policy and auth/privacy decisions do. No security control, backup recovery, provider reliability, financial reconciliation or infrastructure suitability has been demonstrated by M0 documentation.
