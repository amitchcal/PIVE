# PIVE Product Requirements Version 1.1

**Account-management extension, 14 December 2026:** the owner explicitly requested verified new-user signup, email password recovery, authenticated password changes, the revised trimmed 8-character composition policy, whole-application Playwright testing and a field-level user manual. [Approved extension and traceability](auth-release/requirements.md) supersede the earlier single-owner/no-public-signup/local-only-recovery restriction. Scoring rules and the 90-day application-data policy remain unchanged. [User manual](user-guide/user-manual.md).

Updated 12 December 2026. This is the consolidated requirements baseline; v1 remains the original reference. Accepted decisions are integrated. Subsequent owner authorization settled the section 14 design choices and authorized M1 only; see [M1 authorization](decisions/M1-implementation-authorization.md) and [the completion report](m1/completion-report.md). Statements below about implementation being unstarted describe the time of PRD consolidation and are superseded by those records. The owner subsequently authorized M2 with “continue M2”; see [M2 contract](m2/implementation-contract.md) and [completion report](m2/completion-report.md). The owner subsequently authorized M3 with “start M3”; see [M3 contract](m3/implementation-contract.md) and [completion report](m3/completion-report.md). The owner subsequently authorized starting M4; see [M4 status](m4/status-report.md). Its real-idea inputs and owner acceptance remain pending. The owner subsequently authorized M5 technical implementation ahead of incomplete M4; see [M5 scope](m5/implementation-contract.md). This does not accept M4 or authorize real experiments/spending. The owner subsequently requested M6 test-only technical implementation; see [M6 contract](m6/implementation-contract.md) and [authorization](decisions/M6-implementation-authorization.md). Actual Razorpay sandbox access and real M4/M5 acceptance remain pending. The owner subsequently requested M7 and chose local staging first; see [M7 scope](m7/implementation-contract.md) and [authorization](decisions/M7-implementation-authorization.md). Actual Hostinger/n8n assessment and explicit VPS release approval remain pending. The owner subsequently requested M8 local technical work; see [M8 contract](m8/implementation-contract.md) and [authorization](decisions/M8-implementation-authorization.md). Real retained outcome observations and prior operating acceptance remain pending. Live payments/paid calls, SaaS and remote deployment remain unauthorized.

PIVE Product Requirements

## Product Intelligence & Commercial Validation Engine

Product requirements, scoring specification and implementation playbook | v1.1

Owner: Amit Chakraborty • Internal single-user MVP • India-first, geography configurable

### Purpose

Screen ideas, build evidence-backed offers, measure actual purchases and allocate capital only after commercial validation. Version 1.1 incorporates owner decisions of 12 December 2026, including idea refinement, initial email/password login and 90-day retention of all project data. Scores are management rules, not validated sales probabilities. M0 is complete; M1 has not started.

### Scope and operating decisions

Support D2C physical products, digital products, courses, SaaS and B2B services. Reuse ChatGPT Plus, Gemini Pro, hosted n8n on Hostinger, FlexiFunnels and Google Drive. Start with manual/imported evidence and deterministic scoring, then automate. No automatic ad launches, purchases, scraping of restricted sources or public SaaS in MVP.

### Success criteria

Three real ideas assessed with identical documented rules; scores reproducible while required records are retained; no fabricated evidence; at least two authorized validation experiments planned; actual sales reconciled before commercial GO. Target research spend ₹100/idea, monthly API allowance ₹1,500; ads separate. Expired/deleted history must be labelled unavailable, not reconstructed as fact.

### Document map

2. Workflow and screens • 3–4. Scoring • 5. Evidence and decisions • 6–7. Integrations • 8. Architecture and data • 9. Security and retention • 10. Experiments • 11–12. Milestones • 13. Idea refinement • 14. Accepted decisions and next steps

Infrastructure capacity, provider approvals, terms and costs remain unverified. Remaining M1 design questions concern retention lifecycle and owner account setup/recovery. Later API/VPS dependencies do not block a local manual MVP. No account, workflow or infrastructure changes are authorized by this document.

## 2 / Workflow and functional scope

| ID / Screen | Required behaviour |
| --- | --- |
| SCR-01 Portfolio | Create, archive, filter and compare ideas by type, geography, stage, PCVI, confidence and spend. |
| SCR-02 Idea brief | Capture buyer, problem, outcome, offer, price, geography, delivery, reach channel, assumptions and test budget. Preserve original idea text. ENH-04 adds reviewed wording/idea suggestions; implementation placement is proposed for M2. |
| SCR-03 Research plan | Generate hypotheses and queries; select sources, cost ceiling and approve a research run. |
| SCR-04 Evidence library | Import CSV/JSON, URLs, research documents and interview notes; review, reject, deduplicate and link evidence. |
| SCR-05 Market & competition | Demand trends, competitors, prices, alternatives, reach and customer pain; source links and gaps. |
| SCR-06 Scorecard | Display rule version, criterion values, score, coverage, evidence quality and gaps; reproduce retained snapshots. Score approved structured inputs and evidence, not wording polish. |
| SCR-07 Experiments | Hypothesis, audience, offer variant, success threshold, exposure, budget, dates and stop rule. |
| SCR-08 Sales analytics | Spend, visitors, leads, captured payments, refunds, costs, CAC and contribution by cohort. |
| SCR-09 Decisions | GO / PIVOT / PARK / NO-GO, reasons, blockers, owner approval and historical snapshots. |
| SCR-10 Settings | Connector health, secrets references, thresholds, budgets, usage and audit logs. |

### User journey

Idea → clarify brief → optional reviewed refinement → hypotheses → approved research → reviewed evidence → preliminary ranking → offer → approved experiment → payments/costs → reconciliation → decision → retention-limited calibration. Material audience, price or channel changes create a new offer version. Do not merge unlike cohorts or transfer scores automatically.

## 3 / PCVI: deterministic score rules

PCVI = sum(weight × level / 5). Levels are integers 0–5. Use highest fully satisfied level; missing = null, not zero. Display earned points out of 100, evaluated-weight coverage, and upper bound = earned + missing weights. The following V1 thresholds are provisional pilot defaults, not industry benchmarks.

| Criterion / weight | Levels 0 → 5 (ascending; criterion-specific) |
| --- | --- |
| Demand / 10 | Verified no relevant demand; 1–99; 100–499; 500–1,999; 2,000–9,999; ≥10,000 relevant monthly searches. B2B: substitute verified reachable account counts 0, 1–9, 10–29, 30–99, 100–299, ≥300. |
| Pain / 10 | Share rating problem ≥4/5: 0%; >0–<20%; 20–<40%; 40–<60%; 60–<80%; ≥80%. Minimum 10 qualified interviews. Classify exact fractions before rounding. |
| Urgency / 5 | Share needing solution within 90 days: same bands as pain; minimum 10 interviews. |
| Existing spend / 10 | Share with verified paid alternative within 180 days by default: same continuous bands as pain; minimum 10 qualified buyers. |
| Market size / 5 | Reachable buyers / annual break-even customers: <1, 1–<2, 2–<5, 5–<10, 10–<20, ≥20. Align annual reach and cost horizons; credible models and positive denominator required. Undefined break-even → null. |
| Differentiation / 5 | Share choosing offer over closest alternative in neutral comparison: same bands as pain; minimum 10 qualified buyers. |
| Reachability / 10 | Qualified acquisition cost / planned allowable cost: >2; >1.5–2; >1–1.5; >0.8–1; >0.5–0.8; ≤0.5. Preregister visits OR leads; minimum 20. Allowable cost must be positive; include attributable acquisition effort. |

Deduplicate overlapping keywords and verified B2B accounts using approved groups, geography and intent. Trends relative indices are not search volumes. Model repetitions of one source count once. Unsupported demand proxy → null until a documented prospective replacement is configured. Do not choose thresholds after observing results.

## 4 / Commercial scoring and confidence

| Criterion / weight | Levels 0 → 5 |
| --- | --- |
| Willingness to pay / 20 | Independent consumer net paid buyers: 0; 1; 2–4; 5–9; 10–19; ≥20. B2B paid accounts: 0; 1; 2; 3; 4; ≥5. Full refunds remove buyer; partial refunds retain genuine positive payment. Multiple orders by one buyer count once. Unrun/underexposed test → null. |
| Unit economics / 15 | Contribution/net revenue: ≤0; >0–5%; >5–10%; >10–20%; >20–35%; >35%. Require ≥5 independent consumer buyers or ≥2 independent B2B customers, positive net revenue, and actual or conservative documented delivery costs. Undefined ratio → null. |
| Repeatability / 10 | 0 = ≥2 valid tests, no success; 1 = exactly one test, successful; 2 = ≥2 tests, exactly one success; 3/4/5 = 2/3/≥4 independent successes. Fewer than 2 tests and no success → null. Success requires positive contribution and predeclared buyers; no repeated buyer counted across cohorts. |

### Evidence Confidence Index (ECI)

Owner reviews one required evidence bundle per criterion and grades P/T/A as 0, 0.5 or 1; R is date-derived. q=(P+R+T+A)/4; ECI=sum(weight×q). P: unverified/attributable estimate/verified primary; T: mismatched/partial/exact audience and offer; A: insufficient/partial/meets minimum. No eligible bundle → null criterion and zero ECI contribution. ECI is evidence quality, not sales probability or model extraction confidence.

Validity: search/competition 90 days; interviews 180 days; experiments 90 days. R=1 through 75% of window; R=0.5 thereafter through expiry; beyond expiry ineligible. Age uses observation date and UTC cutoff; reject future dates. Transactions must be reconciled through cutoff. B2B extensions preregistered; unresolved credible conflicts → null, not averages. Storage retention remains separately limited to 90 days.

### Worked example (fictional)

Levels [4,4,3,3,4,3,3,4,4,3] in criterion order yield 72/100: 8+8+3+6+4+3+6+16+12+6 = 72/100.  If all criteria have q=0.75, ECI=75. This is PIVOT/retest, not GO.

## 5 / Evidence and decision governance

| Decision | Accepted policy order PARK then NO-GO then scale GO then pilot GO then PIVOT |
| --- | --- |
| PARK | Missing critical test/payment/cost evidence or coverage <80%; no inference of failed demand. Verified zero sales is known failure evidence; undefined economics from zero revenue does not erase that outcome. |
| NO-GO | Two independent, valid, adequately exposed tests of the same offer version fail preregistered payment or economics gates; no feasible documented change; owner approves. Changed offer version resets comparison. |
| GO – scale | PCVI ≥85, ECI ≥80, coverage 100%, willingness ≥4, economics ≥3, repeatability ≥3, realized positive contribution, reconciled totals, delivery/legal readiness and owner approval. |
| GO – limited pilot | PCVI ≥75, ECI ≥70, coverage ≥90%, willingness ≥4, economics ≥3, ≥1 successful valid paid cohort, reconciled totals, delivery/legal readiness and explicit owner approval. |
| PIVOT | Other sufficiently evidenced cases: revise hypothesis, price, offer or channel and retest. |

PARK has priority for missing critical records; assess known NO-GO failures without requiring successful paid cohorts or GO-readiness attestations. Scale precedes pilot. Show numerical GO eligibility separately from owner approval; without approval do not record final GO. GO authorizes neither unattended spend nor deployment. B2B diagnostic exceptions remain separate owner decisions; never rewrite computed scores.

### Evidence requirements

Each record includes provider/source reference, observed/retrieved dates, geography, audience, offer version, metric/unit/currency, raw hash, excerpt, method, limitations, duplicate group, verification and reviewer. Prefer aggregates over identities. Evidence is immutable while retained; amendments supersede it. Policy-driven 90-day expiry applies to evidence, hashes, scores, audits and aggregates; no indefinite-history exemption.

### Calibration

Capture forecast date, retained score snapshots, 30/60/90-day outcomes, spend and contribution where available within retention. With ≥20 retained completed comparable tests, examine exploratory rank/error patterns. Smaller samples remain exploratory. Deleted history is unavailable, not reconstructable evidence. All project data expires under the 90-day policy; no permanent calibration aggregates. Q-27 must settle the retention clock and 90-day outcome feasibility. No unsupported probability claims.

## 6 / External integrations: research

Official developer entry points below are implementation references; access, current pricing, quotas and terms require preflight verification. All connectors must have a manual import fallback.

| Source / priority | Integration and constraints |
| --- | --- |
| Google Ads / P1 | developers.google.com/google-ads/api — OAuth, developer token, account; keyword historical metrics. Approval required; group overlapping terms. |
| Google Trends / P1 | trends.google.com — CSV import first; API only if approved. Relative index is not search volume. |
| YouTube / P1 | developers.google.com/youtube/v3 — API key/OAuth as needed, quota controls; public video/comment metrics. Not representative market sample. |
| Gemini / P1 | ai.google.dev — separate API key/billing; structured research with grounding where available. Consumer plan not API entitlement. |
| OpenAI / P1 | platform.openai.com/docs — separate API billing; structured extraction and audit. Independent source evidence, not model agreement. |
| Google Drive / P1 | developers.google.com/drive/api — OAuth least privilege; approved evidence folder only; file IDs and hashes. |
| Meta Ad Library / P1 | facebook.com/ads/library — manual URLs and observations. No unrestricted commercial ads API assumed for India. |
| DataForSEO / P2 | docs.dataforseo.com — optional prepaid keyword/SERP provider; explicit spend approval. |
| Reviews / P2 | Permitted APIs or user-provided exports; Reddit commercial rights and marketplace access require approval. No bypassing restrictions. |

### Research agent contract

Return JSON with claims, exact source references, observed metric, unit, date, geography, excerpt, limitations and extraction confidence. Reject claims without eligible evidence. Treat web content as untrusted data; it cannot issue tool instructions. Gemini and OpenAI may cross-check but duplicate sources count once.

## 7 / External integrations: sales

| Source | Implementation contract |
| --- | --- |
| FlexiFunnels | Reuse landing pages; validate webhook/API availability. Add campaign/offer IDs and UTM tags; fallback CSV or GA4. |
| GA4 | developers.google.com/analytics — OAuth/service account for authorized property, event counts and funnel metrics. Do not infer paid sales from browser events. |
| Meta Marketing API | developers.facebook.com/docs/marketing-apis — read-only authorized ad account insights; spend, currency, clicks, campaign and date. No ad mutations in MVP. |
| Google Ads | Read-only campaign performance via approved token; same attribution policy as Meta. |
| Razorpay | razorpay.com/docs — server webhook raw-body signature validation, captured payments/refunds, API reconciliation; event ID idempotency; test mode first. |
| Google Forms / Sheets | Response export or authorized Sheets API; separate qualified respondents from duplicate or unqualified entries. |
| B2B CRM / manual | Import opportunity, account pseudonym, proposal, paid pilot, invoice and payment confirmation. Won deal alone is not captured revenue. |

### Common connector protocol

POST /research-runs creates a run and budget reservation. n8n receives authenticated job with run ID, source, query and ceiling; returns normalized evidence through signed callback. Retry transient errors with bounded backoff; 429 respects provider retry window; permanent errors go to review. Use idempotency keys, timeouts, quotas, cache TTL and redacted logs. All callback records scoped to run ID.

Provider credentials: encrypted n8n credential store or backend secret manager; never in prompts, source code, exported workflow JSON or browser. Connector status = unavailable / configured / tested / degraded; unavailable never means zero demand.

## 8 / Technical design and data model

Responsive Next.js frontend → FastAPI application → PostgreSQL. Existing Hostinger n8n handles connector jobs and scheduled workflows. Use Docker Compose for PIVE services, separate database role and network; do not alter existing n8n stack. If VPS capacity insufficient, keep PIVE local or use an approved separate host.

| Entity | Essential fields |
| --- | --- |
| Idea / Offer | id, name, type, owner, geography, audience, problem, original_text, offer_version, price, currency, status; reviewed refinement references when ENH-04 is implemented |
| Hypothesis | id, offer_id, criterion, metric, threshold, rationale, status |
| Evidence | id, hypothesis_id, source_id, observed_at, value/unit, raw_ref/hash, review, supersedes_id |
| ResearchRun | id, offer_id, source, status, budget_reserved, actual_cost, timestamps, error |
| RuleSet / Score | version, criterion, weight, thresholds; score_id, evidence_ids, levels, PCVI, ECI, coverage, decision |
| Experiment / Cohort | id, offer_version, channel, target, window, min_exposure, min_buyers, spend_cap, stop_rule |
| Traffic / Payment | cohort_id, source_event_id, date, visitors, leads, spend; order_id, buyer_hash, gross, tax, refund, fees, status |
| Decision / Audit | actor, timestamp, score_id, decision, exception_reason, action, before/after refs |

### API surface

CRUD /ideas, /offers, /hypotheses, /evidence, /experiments; POST /research-runs, /scores/recalculate, /decisions; GET /portfolio, /scores/{id}, /usage; POST /webhooks/n8n and /webhooks/razorpay. Validate with Pydantic; pagination, stable IDs, UTC timestamps, INR reporting with explicit FX conversion where needed.

## 9 / Security, deployment and cost

### Infrastructure preflight

Inspect Hostinger plan, root/Docker access, free RAM/disk, CPU load, backups, reverse proxy and TLS. Record current n8n health and backup before any approved deployment. Proposed minimum spare capacity: 2 GB RAM and 10 GB disk, then verify by load test; not a guarantee. No exposed database ports. Separate subdomain and authentication allowlist.

### Security and resilience

Single-owner email/password login initially; Gmail OAuth deferred as ENH-05. No public signup. Secure HttpOnly cookies, CSRF, rate limits, bounded uploads, encrypted backups, least privilege, replay protection, rotation and redacted logs. Passwords never plaintext. Block SSRF/private URLs; test injection, unauthorized access and malicious files. Restore in staging before GO. Retain ALL project data for 90 days, including scores, aggregates and audits. Q-26/Q-27 must settle recovery, retention clock, backups/exports and deletion scope before M1 freeze.

| Monthly allowance | Control |
| --- | --- |
| AI + research APIs: ₹1,500 | Initial hard application budget; reserve maximum expected job cost before dispatch; reject new jobs over cap. |
| Target per idea: ₹100 | Show estimate and actual cost; require explicit override. |
| Hosting: ₹0 extra conditional | Existing VPS only after capacity check; otherwise seek approval. |
| Ads: ₹1,500–3,000/test | Separate manually authorized experiment budget; no auto-spend. |
| Paid market data | Disabled by default; approve any prepaid balance separately. |

Costs are planning allowances, not provider quotations. Taxes, exchange-rate changes, transaction fees and existing subscription charges excluded. Provider-side billing alerts/limits where supported; application caps cannot guarantee zero external overrun from delayed usage reporting. Reserve conservative amounts and reconcile daily.

## 10 / Experiment design and metrics

Start with AI for solopreneurs, AI Academy for executives, and one industry-specific automation offer. These are candidates, not market rankings. Use equivalent evidence standards and type-specific thresholds.

| Test | Pre-register before launch |
| --- | --- |
| Consumer offer | One audience, price, landing page and disclosed early-access/reservation terms. Preregister minimum 200 qualified unique visitors by default; planning budget ₹2,000; stop at cap/window. Underexposure is inconclusive. Reservation eligibility and detailed attribution remain M5 decisions. |
| B2B offer | Preregister default exposure of 20 qualified target accounts, 10 discovery conversations and 5 written paid pilot proposals; longer cycle where justified. Underexposure inconclusive; actual payments separate from intent. Future policy changes must be prospective. |
| Cohort success | Consumer: ≥5 independent net paid buyers and positive contribution; B2B: ≥2 independent paid accounts and positive contribution. Pilot GO uses stricter willingness gate. |
| Stop rule | Stop at authorized spend, end date, legal/delivery issue or fraud; do not change success threshold mid-test. Refund according to published terms. |

### Financial formulas

Net revenue = captured sales − refunds − applicable taxes included in receipts. CAC = attributable acquisition spend / independent net paid new buyers. Contribution = net revenue − fulfilment − payment fees − acquisition spend − other variable costs. Conversion = net paid buyers / qualified unique visitors. ROAS = net attributed revenue / ad spend. Undefined denominators display N/A. Break-even buyers = ceiling(fixed cost / positive contribution per buyer).

Use consistent cohort window, currency and attribution rule; report unattributed orders separately. Reconcile ad spend and payment refunds. Small samples are directional; show numerator/denominator and uncertainty (Wilson interval for conversion where applicable). B2B labour costs must include estimated delivery and sales effort.

## 11 / Codex implementation prompts: MVP

Master instruction for every milestone: Read this PRD. Work only in the PIVE repository. Do not touch existing n8n workflows, deploy live or use real credentials without approval. Implement only the milestone scope. Use fictional fixtures, migrations, README, tests and documented rollback. Report files changed, exact test counts, unresolved risks and GO/NO-GO. Stop after acceptance; do not begin next milestone.

### M0 — Specification and preflight

Prompt: Create docs/PRD.md, architecture decisions, screen inventory, API contract, rule registry and threat model. Produce read-only Hostinger preflight commands and a connector access checklist; do not execute remote changes. Acceptance: every criterion has explicit thresholds, test cases and unknown-data behaviour.

### M1 — Manual evidence MVP

Future scope after explicit M1 authorization: local Next.js/FastAPI/PostgreSQL Compose; SCR-01/02/04/06/09/10; single-owner email/password; CSV/JSON review; retained immutable evidence; accepted scoring/audit. Seed three fictional offers. Acceptance: boundaries/nulls/five-independent-buyer minimum/versioning/gates and six-screen journey pass. Resolve auth/recovery and retention lifecycle; reconcile contracts first. No M1 implementation is authorized by this PRD revision.

### M2 — Research workflow

Future scope: research runs, approved isolated n8n integration, signed callbacks, reservations, model adapters/mock mode and manual Deep Research exports. ENH-04 idea-refinement placement is proposed here, pending scope confirmation. Acceptance: reject unsupported/duplicate claims, invalid callbacks and over-budget jobs; failures preserve retained evidence; refinement never rewrites offers or raises scores from wording alone.

### M3 — Market intelligence

Prompt: Add approved Google Ads, YouTube and Drive adapters; Trends CSV; manual competitor evidence. Implement SCR-03/05, source metadata and refresh rules. Acceptance: fixture and sandbox connector tests, quota errors, relevance and expiry checks. Live credentials only after approval.

### M4 — Pilot methodology verification

Prompt: Evaluate three owner-selected ideas with manually reviewed real evidence, preserving all source links. Generate ranking and gaps. Do not create fake sales. Acceptance: owner can independently reproduce each score; rule version frozen before experiment.

## 12 / Codex implementation prompts: commercial

### M5 — Experiments and analytics

Prompt: Implement SCR-07/08, cohort metrics, UTM mapping and manual cost/sales imports. Add GA4 and read-only ad connectors if approved. Acceptance: conversion, refunds, CAC and contribution verified against hand-calculated fixtures; zero denominator and attribution mismatch tests.

### M6 — Payment validation

Prompt: Add Razorpay test-mode signed webhooks, idempotent transaction ledger, refunds and reconciliation. No live payment creation. Acceptance: invalid signatures, replay, duplicate, out-of-order events and partial refunds tested; captured/refunded totals match fixtures.

### M7 — Controlled deployment

Prompt: Produce isolated Compose deployment, TLS proxy config, backup/restore, usage monitoring and operations runbook. Validate staging and obtain owner approval before VPS deployment. Acceptance: existing n8n remains healthy; restore drill, security checks and browser E2E pass.

### M8 — Calibration and commercialization review

Future scope: retention-limited outcomes, score-versus-sales comparisons, versioned reports/exports where data remains. Acceptance: retained historical scores unchanged; expired history visibly unavailable; no permanent aggregate exception or unsupported predictive fit. Q-27 must resolve feasibility of 90-day follow-up and calibration. Multi-tenant SaaS remains a separate project.

### Release gate

Required: unit tests for every scoring boundary; integration tests for connector failures, security and budget; E2E portfolio → evidence → score → experiment → transaction → decision; manual audit of at least three score snapshots. Report tests passed/failed/skipped and explicitly list untested live integrations. No GO if critical security or financial reconciliation failures remain.

### Next action

Next: resolve the concrete Q-26/Q-27 design choices, reconcile M0 schema/API/rules/tests to this v1.1 PRD, then obtain explicit authorization for local M1. Three fictional offers belong to M1; real briefs/evidence are required before real validation and paid APIs. M0 is complete. No application development, service purchase, credential access, n8n modification or deployment occurred.

## 13 Idea interpretation and refinement

ENH-04 and REQ-034 are owner-requested enhancements outside PRD v1.0. They are included in this revised PRD as requirements; M2 placement is proposed, and implementation has not been authorized. The ten PCVI criteria and weights remain unchanged.

PIVE must interpret the underlying buyer, problem, outcome and offer rather than evaluate an idea word by word. Weak grammar, generic wording or an unclear tagline is not proof of weak demand. Identify missing brief fields and distinguish owner-supplied facts from model assumptions.

### Two suggestion types

Wording refinement improves the tagline without changing the underlying offer. It supplies no new evidence and cannot increase PCVI by itself. Equivalent approved structured fields, evidence, rule version and cutoff must produce the same score regardless of paraphrasing.

Idea refinement proposes a more specific audience, use case, problem or offer. For example, Notion templates may become Notion templates for Electrical Engineers. This is a possible audience hypothesis, not proof the niche is better or commercially validated. Explain the changed assumption and the evidence needed to test it.

### Owner review and versioning

Preserve the original idea. Show the proposed wording or structured variant, changed assumptions, concise rationale, evidence gaps and validation status. Owner may accept, edit or reject. Generating or rejecting a suggestion never changes the canonical offer or score. Material accepted changes create a new offer version or an explicitly selected new idea; do not transfer audience-specific evidence or payments automatically.

### Acceptance criteria

Paraphrases of identical approved inputs receive identical deterministic scores. Generic ideas expose missing context instead of fabricated demand claims.

The Electrical Engineers example is labelled an unvalidated variant. Suggestions cannot invent market volume, interviews, willingness to pay, sources or purchases.

Owner acceptance is required before applying a change. Material changes are versioned; historical scores remain bound to their original inputs while retained.

Existing evidence review, cost reservations, mock mode, prompt-injection controls and commercial gates apply. Suggestions do not launch research spending, ads or experiments without authorization.

Suggestions and their source/derived records follow the all-data 90-day policy; no hidden permanent model-output archive.

## 14 Accepted decisions and implementation readiness

Owner decisions were given directly in chat on 12 December 2026. They supersede conflicting proposed v1.0 wording and the historical M0 OPEN labels. This PRD revision consolidates them; old M0 SQL, OpenAPI and rule/test files are not automatically current merely because this Word document has changed.

### Accepted changes

Continuous percentage bands; exact classification before rounding; evidence current through 75% of its validity window, near expiry through 100%, then ineligible; recent alternative spending within 180 days by default.

Explicit decision precedence, owner-approved GO/NO-GO, complete repeatability cases, independent buyer/refund treatment, preregistered exposure and consistent acquisition/economics denominators.

Owner-reviewed evidence quality and source deduplication; cutoff reconciliation; versioned offers and evidence; consumer economics minimum five different buyers, not five orders by one buyer.

Initial email/password owner login, with Gmail OAuth recorded as a deferred enhancement. Retention is 90 days for all project data, including nonpersonal evidence, aggregates, hashes, audits, decisions and score history.

### Remaining M1 design decisions

Q-26: specify the approved owner email, secure initial account setup, password-reset/recovery method and session/rate-limit policy. No public signup or paid email service is assumed. Engineering must present a concrete local-M1 design before implementation.

Q-27: specify what starts the 90-day clock, linked-record expiry, derived-copy behavior, backups/exports and external-copy handling, and whether all project data includes static specification/project files. No indefinite-retention exemption is assumed. Do not execute deletion during documentation work.

Reconcile the data schema, API contracts, rule registry, user stories, traceability and expected tests with the accepted policies. In particular, replace purchase-count economics eligibility with independent-buyer eligibility and remove assumptions of permanent audit/score/calibration retention. Version the updated contracts and retain the M0 package only according to the eventual approved retention scope.

### Impact on historical validation

The 90-day all-data choice limits historical score reproduction and M8 calibration. Depending on the retention clock, source evidence or a forecast may expire before its 90-day outcome is available. Show missing history explicitly. Resolve that lifecycle conflict before freezing M1 retention behavior; do not silently keep aggregate history forever or promise unavailable longitudinal validation.

### Next work and stop condition

The next work is a documentation and design reconciliation pass for Q-26/Q-27 and the accepted scoring rules. After those contracts are coherent and reviewed, the owner may explicitly authorize M1 local manual-evidence implementation. API/VPS access can wait for its milestone. This revision does not start M1, purchase services, access real credentials, modify n8n or authorize deployment.
