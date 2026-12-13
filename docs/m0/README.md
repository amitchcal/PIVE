# PIVE milestone zero documentation package

Prepared 12 December 2026 for Amit Chakraborty. M0 documentation is complete. The proposed baseline has been preserved, design contracts and test specifications have been prepared, and unresolved policy choices remain explicit. No application has been built or tested. No remote infrastructure, workflow, account or credential was accessed or changed.

Start with [the completion report](M0-completion-report.md), then resolve the blocking entries in [the decision register](docs/decisions/ambiguities.md). M1 must be explicitly requested in a subsequent task.

| Deliverable | Location |
|---|---|
| Full baseline conversion and source locators | [docs/PRD.md](docs/PRD.md), [source paragraphs](docs/source-paragraphs.txt) |
| Structured requirements and scope | [docs/requirements.md](docs/requirements.md) |
| Ambiguities and proposed enhancements | [docs/decisions/ambiguities.md](docs/decisions/ambiguities.md) |
| Architecture and architecture decisions | [docs/architecture.md](docs/architecture.md) |
| Database design and declarative schema | [docs/database.md](docs/database.md), [schema.sql](docs/contracts/schema.sql) |
| API contracts | [docs/api-contract.md](docs/api-contract.md), [OpenAPI JSON](docs/contracts/openapi.json) |
| Screen inventory | [docs/screens.md](docs/screens.md) |
| Deterministic scoring and financial rules | [docs/rule-registry.md](docs/rule-registry.md), [rules JSON](docs/contracts/rules.json) |
| Scoring boundary vectors and QA plan | [test-cases.csv](docs/qa/test-cases.csv), [QA specification](docs/qa/qa-plan.md) |
| Hostinger read-only assessment checklist | [docs/operations/hostinger-preflight.md](docs/operations/hostinger-preflight.md) |
| External API and credential checklist | [docs/operations/connectors.md](docs/operations/connectors.md) |
| Milestone backlog with acceptance criteria | [docs/backlog.md](docs/backlog.md) |
| Project user story vault | [docs/vault/user-stories.csv](docs/vault/user-stories.csv) |
| Requirements traceability matrix | [docs/traceability.csv](docs/traceability.csv) |
| Threat model and risk register | [docs/risks.md](docs/risks.md) |
| Completion and readiness decision | [M0-completion-report.md](M0-completion-report.md) |

Baseline means text explicitly present in the PRD. Derived design means an engineering specification needed to realize that scope. Proposed resolution means an unapproved choice that removes an ambiguity. Proposed enhancement means additional functionality outside the PRD. None of these labels is evidence of owner approval. M0 contracts are design artifacts, not application scaffolding or executable migrations.

Maintenance: retain stable REQ, US, BL, ADR, Q, RISK and test IDs. Amend records rather than reusing IDs. Each accepted requirement change must update the story, contract, rule version, test specification and traceability row together. Keep decision author, date, rationale and approval evidence. Do not put credentials or real customer data in this package.
