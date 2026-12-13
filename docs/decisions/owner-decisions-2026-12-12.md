# Owner decisions on M1 readiness

Decision date 12 December 2026. Decision maker Amit Chakraborty. Evidence is the owner's direct chat responses to the ten grouped M1 blockers and the subsequent three clarification answers. These are user decisions, not instructions inferred from an attached document. This record supersedes corresponding OPEN labels in the preserved [M0 register](../m0/docs/decisions/ambiguities.md).

## Accepted policies

| Original IDs | Decision | Status |
|---|---|---|
| Q-01 | Continuous percentage bands: 0; above0 to below20%; 20 to below40%; 40 to below60%; 60 to below80%; 80–100%. No preclassification rounding | Accepted |
| Q-02 | Current through75% of the evidence validity window; near expiry through100%; ineligible after expiry. Exact boundary at75% is current; at100% near expiry | Accepted in clarification |
| Q-24 | Recent alternative spending means within180 days by default | Accepted |
| Q-03, Q-11, Q-12 | PARK → NO-GO → scale GO → pilot GO → PIVOT. Missing evidence is not failed demand. Owner approves GO/NO-GO; two independent valid failed tests of the same offer and no feasible documented change required for NO-GO. Verified zero sales remains a known outcome | Accepted grouped recommendation |
| Q-04 | Define all repeatability combinations: one failed test alone unscored; ≥2 valid failures/no success level0; one tested success level1; ≥2 tests/exactly one success level2; two/three/four-or-more independent successes levels3/4/5 | Accepted |
| Q-05, Q-06 | Count distinct independent buyers/accounts; full refunds remove buyer, partial refund retains buyer only with genuine positive retained payment. Preregister exposure, underexposure inconclusive. Candidate defaults consumer200 qualified unique visitors; B2B20 qualified accounts/10 discoveries/5 proposals | Accepted grouped recommendation |
| Q-07, Q-08, Q-10 | Preregister qualified visit OR lead denominator, minimum20; positive planned allowable acquisition cost; align annual reach/break-even period; undefined denominators yield null/N/A; zero net revenue does not become a fabricated economics score | Accepted grouped recommendation |
| Q-09, Q-18, Q-22, Q-23 | Owner reviews evidence bundles/grades; recency computed; conflicts unscored; deduplicate keywords/accounts/original sources; ECI labelled evidence quality, not probability; commercial records reconciled through cutoff | Accepted grouped recommendation |
| Q-17 | Draft editing/deletion permitted; accepted evidence superseded/withdrawn; used offers versioned; scores/decisions not silently rewritten | Accepted, subject to retention override below |
| Economics eligibility additional choice | Consumer economics requires at least5 different independent buyers, not5 orders from the same buyer. B2B minimum remains2 independent customers. This changes the original literal consumer purchase-count minimum | Accepted in clarification |
| Q-15 | Retention duration90 days, explicitly covering ALL project data, including aggregate metrics and score history, not only personal information | Accepted in clarification; lifecycle details below unresolved |
| Q-26 | Start with email and password login. Gmail OAuth is a later option, not part of initial implementation | Login mechanism accepted; setup/recovery/session details unresolved |

The approved freshness windows otherwise remain baseline search/competition90 days, interviews180 days, experiments90 days; B2B extensions preregistered. Evidence eligibility expiry and storage deletion are distinct. A spending observation may qualify as recent within180 days while the local copy must still comply with90-day project-data retention. Neither re-fetching an old observation nor rewriting a snapshot may reset its age to improve its score.

For clarity, the grouped acceptance approves the displayed product policies. It does not authorize infrastructure work or silently approve every extra numeric engineering default buried in M0 architecture notes.

## Retention change and unresolved design consequences

The owner's explicit choice is ALL project data for90 days. Nonpersonal aggregates, evidence hashes, buyer pseudonyms, audit records, decisions and score history must not be treated as indefinite-retention exceptions. Historical immutability means no silent modification while a record is retained; it does not forbid policy-driven expiry/deletion. Do not run any deletion as part of this documentation task.

The PRD's long-term score reproduction, historical calibration and30/60/90-day outcome comparison now have a retention constraint. Earlier evidence or scores might expire before a90-day outcome is captured, depending on the retention clock. M8 must report unavailable history and cannot claim to reproduce deleted source records. Long-term storage of a calibration aggregate would also violate the all-data choice unless the owner later changes the policy. The original M8 acceptance wording therefore needs revision; do not silently preserve history forever to satisfy it.

Before M1 contract freeze, resolve and document:

- **Q-27 retention lifecycle:** what starts90 days (record creation, project closure or another event); how linked records expire together; how to prevent derived copies extending underlying data's retention; deletion propagation to artifacts, exports and backups; external provider copies that PIVE cannot directly delete; and whether the policy covers the static specification/project files themselves as well as application business data. No exemption is assumed. Recommended design for review: a documented record-level expiry with lineage and bounded backup expiry, not an undocumented reset on access.
- **Q-26 remaining auth details:** initial owner account creation, owner-approved email, password reset/recovery and session/rate-limit defaults. Single-owner scope means public signup is not implicitly added. Email/password login does not itself authorize buying or configuring an email delivery service. Recovery mechanism needs a concrete local-M1 design before implementation.
- **Contract reconciliation:** publish a new candidate rule version incorporating all accepted policies, especially five independent buyers; amend retention/CRUD/audit behavior in schema/API/backlog and update expected tests. Keep the M0 artifacts as historical references, not as the active contract.

These remaining details are implementation design gaps. Paid APIs, n8n callbacks, Hostinger readiness and later commercial attribution remain deferred to their milestones. No owner approval has been inferred for them.

## New requirement and later authentication option

The owner also requested semantic idea interpretation and suggestions for a clearer tagline or a more specific idea, illustrated by generic Notion templates becoming Notion templates for Electrical Engineers. This is [ENH-04 / REQ-034](../enhancements/ENH-04-idea-refinement.md), outside the original PRD and explicitly documented as an enhancement. The requirement is requested; the proposed M2 placement is not an authorization to implement it now or to expand M1 silently.

Gmail OAuth is recorded as ENH-05, a later authentication enhancement. No OAuth client, provider configuration or integration has been created.
