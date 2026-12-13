# Structured requirements

The product screens ideas, supports evidence-backed offers and measures actual commercial outcomes. It does not predict guaranteed sales. Single owner; India first with configurable geography; physical D2C, digital products, courses, SaaS and B2B services. The source is [PRD.md](PRD.md); P locators refer to its complete conversion.

| ID | Baseline requirement | Source | Milestone |
|---|---|---|---|
| REQ-001 | Single-owner internal MVP, five product types, configurable geography; scores are management rules | P0004–P0008 | M1 |
| REQ-002 | Manual/import first; reuse named tools; no auto ads, purchases, restricted scraping or public SaaS | P0008 | M1–M8 |
| REQ-003 | Three real assessments under identical rules; reproducible scores; two authorized experiments planned; reconcile sales before commercial GO | P0010 | M4–M6 |
| REQ-004 | Portfolio create/archive/filter/compare including score, confidence and spend | P0017–P0018 | M1 |
| REQ-005 | Versioned idea brief with buyer/problem/outcome/offer/price/geography/delivery/reach/assumptions/budget | P0019–P0020, P0038 | M1 |
| REQ-006 | Research hypotheses, queries, sources, ceiling and owner approval | P0021–P0022 | M2–M3 |
| REQ-007 | Evidence imports CSV/JSON, URL/doc/interview review/reject/deduplicate/link | P0023–P0024 | M1–M3 |
| REQ-008 | Market demand/competitors/prices/alternatives/reach/pain with source links and gaps | P0025–P0026 | M3 |
| REQ-009 | Scorecard with version, values, PCVI/ECI/coverage/missing evidence and reproducibility | P0027–P0028, P0039–P0071 | M1 |
| REQ-010 | Preregister experiments with hypothesis/audience/offer/threshold/exposure/budget/dates/stop rule | P0029–P0030, P0174–P0185 | M5 |
| REQ-011 | Cohort analytics for spend/visitors/leads/captures/refunds/costs/CAC/contribution | P0031–P0032, P0186–P0188 | M5–M6 |
| REQ-012 | Historical decisions with reasons/blockers/owner approval; computed recommendation separated from exceptions | P0033–P0034, P0072–P0085 | M1 |
| REQ-013 | Settings connector health/secret references/thresholds/budgets/usage/audit | P0035–P0036, P0133 | M1–M3 |
| REQ-014 | PCVI ten weighted integer criteria, null unknowns, earned/coverage/upper bound | P0040–P0066 | M1 |
| REQ-015 | Criterion quality P/R/T/A and ECI; recency; conflict review | P0067–P0069 | M1 |
| REQ-016 | PARK/NO-GO/pilot/scale/PIVOT gates; paid diagnostic exception recorded separately | P0072–P0085 | M1, M5–M6 |
| REQ-017 | Full provenance, immutable originals, superseding amendments, aggregate-first data | P0086–P0087 | M1 |
| REQ-018 | Forecast snapshots and 30/60/90 outcomes; comparable sample ≥20; versioned exploratory calibration without probability claims | P0088–P0089 | M8 |
| REQ-019 | Research connectors P1 and optional P2, permission preflight and manual fallback | P0090–P0111 | M2–M3 |
| REQ-020 | Agent JSON with eligible source evidence; reject unsupported claims; untrusted content cannot instruct tools; source deduplication | P0112–P0113 | M2 |
| REQ-021 | FlexiFunnels/GA4/ads/Forms/Sheets/CRM integration; browser events and won deals are not payments | P0114–P0130 | M5 |
| REQ-022 | Razorpay raw-body signature, event idempotency, captured/refund reconciliation, test first | P0125–P0126, P0204–P0205 | M6 |
| REQ-023 | Research reservation/dispatch/signed scoped callbacks; bounded retries/timeouts/quotas/cache/redacted logs | P0131–P0133 | M2 |
| REQ-024 | Next.js → FastAPI → PostgreSQL; existing n8n; isolated Compose/database role/network; local fallback | P0134–P0135 | M1, M7 |
| REQ-025 | Versioned data entities, CRUD and scoring/decision/webhook surfaces; Pydantic; pagination/IDs/UTC/INR/FX | P0136–P0155 | M1–M6 |
| REQ-026 | Hostinger preflight, n8n baseline/backup, capacity/load verification, no DB exposure, TLS/subdomain/allowlist | P0157–P0158 | M0, M7 |
| REQ-027 | Cookies/CSRF/rate limits/upload validation/backups/roles/replay/rotation/log redaction/export/deletion/SSRF/injection/isolation tests/restore | P0159–P0160 | M1–M7 |
| REQ-028 | ₹1,500 monthly hard app allowance; ₹100 idea target with explicit override; separate ads and paid-data approvals | P0161–P0173 | M2, M5 |
| REQ-029 | Candidate ideas are not rankings; consumer/B2B test exposure and success standards | P0175–P0185 | M4–M5 |
| REQ-030 | Exact financial formulas, N/A denominators, attribution/currency consistency, uncertainty and B2B labour | P0186–P0188 | M5–M6 |
| REQ-031 | Milestones stop after scope; fictional fixtures; future migrations/README/tests/rollback; no credentials/live changes without approval | P0189–P0209 | M0–M8 |
| REQ-032 | Boundary/integration/security/budget/E2E tests, three snapshot audits, explicit untested live connectors; no release with critical financial/security failure | P0210–P0211 | M1–M8 |
| REQ-033 | M0 docs: architecture/screens/API/rules/threat model/read-only preflight/access; thresholds/tests/unknown semantics for every criterion | P0191–P0192 | M0 |

## Scope controls

M0 produces specifications, checklists and backlog only. No service purchases, deployed sites, application code, running database, API calls using owner credentials, live tests, n8n changes or experiment launches. Architecture technology choices beyond the named stack are proposals. Exact schemas and protocol values are derived engineering design; policy changes remain pending.

M1 delivers manual evidence for SCR-01/02/04/06/09/10; it does not add research automation, experiments UI or transaction processing early. SCR-10 initially shows unavailable connector states and secret references without exposing values. Later milestones complete settings functions as dependencies arrive. M1 may import historical commercial evidence manually but must not fabricate paid data or infer GO from incomplete evidence.

Success criteria are future product validation requirements, not M0 results. Three fictional offers in M1 are fixtures; three real ideas belong to M4; planned authorized experiments and reconciled sales belong to subsequent milestones.
