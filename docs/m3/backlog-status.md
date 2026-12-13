# M3 acceptance backlog

| Backlog / requirement | Delivered | Acceptance evidence |
|---|---|---|
| BL-M3A SCR-03 research plan | Deterministic unvalidated drafts, owner-edited hypotheses/queries/source selection/success signal, explicit ₹0 approval; no implicit dispatch | API and browser plan tests |
| BL-M3A SCR-05 market/competition | Demand trends, prices, competitors/alternatives, reach/pain context, original sources, scope/date/hash/revision, evidence gaps/category filter/pagination | Import/parser/refresh tests and desktop/mobile journey |
| Google Ads / YouTube / Drive | Read-only fixed-method HTTP adapter contracts, account/file/folder restrictions and normalized manual exports; live unavailable | MockTransport fixtures; no live sandbox claims |
| Trends / Meta manual | CSV relative series with censored/partial data; permitted manual URLs/quotes/prices; no false commercial proof | Invalid/mismatched/expired/duplicate tests, browser observation path |
| BL-M3B security/data quality | Owner-only/idempotent/atomic imports, scope validation, no automatic scoring, freshness/retention, permissions and rollback | Backend regression, PostgreSQL guard probes, disposable migrations |
| Live account integration | Deferred pending separate approval/access and operational preflight | See connector-preflight.md; not represented as verified |
| M4–M8 | Not started | Real-idea methodology audit, experiments, analytics/payments and remote operations remain later scope |

No functionality outside the PRD is introduced. Drafting, visualization and source-review behavior implement the baseline research-plan/market-screen requirements. ENH-04 remains the previously accepted M2 enhancement. Potential future OAuth connection UI, generalized document parsers or distributed collection are unimplemented proposals, not baseline additions.
