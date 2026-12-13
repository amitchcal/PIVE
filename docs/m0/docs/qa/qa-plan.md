# QA specification

This is a test plan and expected-result fixture set, not application test execution. [test-cases.csv](test-cases.csv) includes exact metric thresholds, sample eligibility, missing/error cases, quality/decision vectors and finance fixtures. Candidate-resolution cases are tagged PROPOSED. Baseline cases are tagged BASELINE. Do not count specification rows as passing implementation tests.

## Scoring verification

Every threshold has exact boundary and adjacent values in a defined measurement precision: counts ±1; ratios ±.0001; all four shared percentage criteria use the same continuous candidate classifier. Test all six levels, null, zero, invalid negative counts, insufficient sample, mismatched unit/geography/offer, future date and unresolved conflict. Ratio numerator/denominator must validate before division. Test default and preregistered B2B recency windows, exact 75% and 100% age, and expired data. Repeatability uses independently constructed cohorts and a cross-cohort repeated-buyer rejection fixture.

Snapshot tests: reproduce fictional 72/75 score; all missing (0/0/100/0); all measured level0 (0/100/0/100); partial demand4 (8/10/98/10); same immutable input hash/rule/cutoff gives byte-equivalent canonical computation apart from new snapshot identity/time. Change current evidence review, late refund or new rule and verify historical score unchanged. Test evidence withdrawal and supersession affect future calculations only. Check weights sum100, criterion order and any replacement demand policy frozen before use.

Decision tests isolate each conjunction and precedence: PARK overrides attractive points with missing critical evidence; coverage79.99 vs80, pilot89.99 vs90, scale99.99 vs100; PCVI74.99/75 and84.99/85; ECI69.99/70 and79.99/80; willingness3/4, economics2/3, repeatability2/3. Qualifying both GO gates selects scale. Two failed valid tests with owner/no feasible change select NO-GO; one failure or underexposure never does. Negative known readiness blocks GO; absent readiness PARK. Exception never mutates computed recommendation.

## Integration and security scenarios

| Test family | Required cases and expected result | Milestone |
|---|---|---|
| QA-IMPORT | CSV/JSON correct mapping; row errors; duplicate hash/source; formula-like CSV exported safely; MIME spoof/zip bomb/malicious file; immutable review history | M1 |
| QA-AUTH | Unauthenticated requests 401; unauthorized ID inaccessible; CSRF missing 403; session expiry/logout; stale revision412; rate cap429; secrets absent from response/log/export | M1 |
| QA-SSRF | Reject loopback/private/link-local/metadata IPv4/IPv6, encoded hosts, DNS rebinding, redirect to private host; allowlisted public URL only | M1–M3 |
| QA-INJECTION | Research text attempts to override instructions/exfiltrate credentials/run commands; treated only as evidence text, no privileged action | M2 |
| QA-CALLBACK | Good/bad signature, changed raw bytes, stale n8n timestamp, replay nonce/event, wrong run/source/owner, terminal run, partial callback, reordered callback | M2 |
| QA-BUDGET | Two concurrent reservations each fitting alone exceed combined cap; only one commits; identical retry one charge; failed/cancelled unknown charge retains reserve; FX/tax cushion; 429 respects Retry-After; month boundary no double spend | M2 |
| QA-PROVIDER | Timeout, 401 token expiry, approval denial, malformed JSON, missing citations, duplicate model source, 429/quota exhaustion, provider down; manual fallback and prior approved evidence preserved | M2–M3 |
| QA-ATTRIBUTION | Wrong offer/UTM/window, repeated visitor, unknown buyer identity, unattributed sale, new-vs-repeat CAC, mixed currency without FX → review/N/A, never invented mapping | M5 |
| QA-LEDGER | Invalid Razorpay signature; old rotation key retry; duplicate delivery/different event same payment; refund before capture; partial/full/multiple refunds; failed/authorized not capture; overrefund quarantine; statement mismatch blocks commercial GO | M6 |
| QA-RESTORE | Encrypted backup restored in staging; evidence hashes/ledger/score history match; authentication and webhook secrets recovered safely; RPO/RTO measured | M7 |
| QA-N8N | Existing n8n baseline health/ports/resources unchanged after isolated PIVE deployment; fail if regression | M7 |
| QA-CALIBRATION | <20 comparable completed tests marked exploratory; no model fit/probability; 30/60/90 outcomes link original snapshot; no historical mutation | M8 |

## Acceptance recording

For each implemented milestone report test runner, exact passed/failed/skipped counts, fixture version, environment, commit, manual audits and limitations. M1 browser journey covers six screens; M5/M6 extends portfolio → evidence → score → experiment → transaction → decision. Three independently hand-audited score snapshots required by release. Contract/static checks in M0 do not verify FastAPI, PostgreSQL, webhooks, browser behavior, real evidence, live providers, Hostinger capacity or backup restore. No application release with unresolved critical security or reconciliation failure.
