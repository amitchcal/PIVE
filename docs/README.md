# PIVE current requirements and decisions

The current consolidated PRD is [PRD.md](PRD.md), with a Word copy at `C:\Amit\Projects\PIVE\PIVE_PRD_v1.1.docx`. Version 1.1 incorporates accepted owner decisions and the idea-refinement requirement, while identifying remaining auth/recovery and retention-lifecycle design questions. The original Word PRD remains unchanged.

The original M0 package is preserved in [m0](m0/README.md). It is a historical specification snapshot, not the current approval record. The owner's decisions below supersede its corresponding OPEN statuses and candidate policies.

1. [Owner decisions](decisions/owner-decisions-2026-12-12.md) records accepted M1 policies, the 90-day retention change and remaining design gaps.
2. [Requirements addendum](requirements-addendum.md) records the new idea-refinement requirement and its acceptance criteria.
3. [Idea refinement specification](enhancements/ENH-04-idea-refinement.md) separates wording improvements from substantive niche/offer changes and evidence-backed scoring.
4. [Story vault supplement](vault/user-stories-addendum.csv) and [traceability supplement](traceability-addendum.csv) extend, rather than silently rewrite, the M0 vault and matrix.
5. The active [user story vault](vault/user-stories.csv) and [requirements matrix](traceability.csv) identify implemented M1 scope separately from later milestones. The [M1 contract](m1/implementation-contract.md) describes the working application.
6. The [M1 completion report](m1/completion-report.md) records final test results, scope limits, QA cleanup and local owner setup.

M1 was subsequently authorized by the owner, together with the concrete retention clock and local account setup/recovery choices. See [M1 authorization](decisions/M1-implementation-authorization.md) and [the active implementation contract](m1/implementation-contract.md). Historical statements that M1 was unauthorized/unstarted are superseded by that direct user request. No service purchases, external credential access, n8n modifications or deployment are authorized. The M0 SQL/JSON/API documents remain historical; the active M1 contracts are generated from the implementation.

M2 was subsequently authorized with “continue M2” and resumed13 December2026. The active [M2 contract](m2/implementation-contract.md), [connector/export contract](m2/callback-and-export-contract.md), [acceptance backlog](m2/backlog-status.md), [verification record](m2/verification.json) and [completion report](m2/completion-report.md) supersede earlier M2-unstarted statements. Active vault/RTM identify mock/manual implementation separately from disabled/untested live integrations. M0/M1 release snapshots remain historical.

M3 was authorized with “start M3” on13 December2026. See [M3 contract](m3/implementation-contract.md), [access/rights preflight](m3/connector-preflight.md), [backlog](m3/backlog-status.md), [verification](m3/verification.json) and [completion report](m3/completion-report.md). Market workflows/manual exports and fixture-tested contracts supersede earlier M3-unstarted statements. Live access remains separately gated. M4 onward is not authorized.

M4 is authorized and started; see [M4 status](m4/status-report.md) and [audit workflow](m4/README.md). Real owner selections, source review, independent reproduction and prospective rule acknowledgement are still required. Preparatory technical tests do not constitute M4 acceptance.

M5 technical work was explicitly requested ahead of incomplete M4. See [M5 contract](m5/implementation-contract.md), [delivery report](m5/delivery-report.md), [backlog separation](m5/backlog-status.md) and [verification](m5/verification.json). Real M4 acceptance and two real authorized plans remain pending; fixture QA is not commercial validation. M6 was subsequently authorized; see below.

M6 test-only technical implementation was authorized by “Start M6”. See [contract](m6/implementation-contract.md), [provider checklist](m6/provider-checklist.md), [delivery report](m6/delivery-report.md) and [verification](m6/verification.json). Test fixtures never become commercial evidence. Actual provider sandbox acceptance remains pending. M7 was subsequently authorized for local staging; see below.

M7 local staging was authorized; Hostinger assessment and VPS deployment are still pending. See [M7 scope](m7/implementation-contract.md), [operations](m7/operations-runbook.md), [host assessment](m7/hostinger-assessment.md), [report](m7/delivery-report.md) and [verification](m7/verification.json). M8 was not started.

M8 local descriptive calibration was authorized. See [M8 scope](m8/implementation-contract.md), [backlog](m8/backlog-status.md), [delivery report](m8/delivery-report.md) and [verification](m8/verification.json). Actual retained real outcomes and operating commercialization acceptance remain pending; no predictive fit, tuning, permanent aggregates, SaaS or deployment.
