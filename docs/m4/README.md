# M4 methodology verification — started, real inputs required

Owner authorization: “start M4”,13 December2026. Scope BL-M4A/B: evaluate three owner-selected real ideas with manually reviewed real evidence, compare scores/gaps under one frozen rule, allow independent owner reproduction and record prospective rule freeze before any experiment. M4 is not another application-feature milestone.

Read-only database inspection found3 explicitly fictional M1 seed offers,0 evidence records and0 reviews. These are not owner-selected real ideas. No real ranking, market validation, source approval or M4 acceptance can be produced from them. The owner has been asked for three real idea selections, buyers, offers/prices, geography and any existing sources. The topics of the seeds may be selected explicitly as starting points, but fictional briefs/prices/scores cannot become real facts by relabelling.

Prepared work: input/evidence worksheets, an audit/disagreement checklist, existing-rule freeze candidate, read-only snapshot-audit CLI and lifecycle/tampering tests. The audit CLI separates engine replay, independent arithmetic and owner level/source review; it never grants owner approval or claims source truth. No production API, UI, database schema or scoring rule is changed by M4 preparation. The local application remains the verified M3 release.

## Completion sequence

1. Owner selects three real ideas. Specify buyer, problem/outcome, offer, proposed price/currency, geography, delivery/channel and explicit assumptions. A proposed price is a hypothesis, not paid-sale evidence. Confirm which exact offer version each assessment covers.
2. Agree one cutoff and preserve source links/record identifiers, dates/windows, scope, original artifacts/hashes and limitations. Collect permitted public research or owner-supplied exports without paid APIs/credentials. Sources may remain manual. No interview, buyer, payment or cost figure may be invented.
3. Review qualification, duplicates/overlap, relevance, recency and adequacy. Enter only verified eligible metrics in Evidence and append owner review. Missing/unsupported facts remain unknown; no source or attractive wording earns fabricated points. Paid cohorts are not required to pretend a GO: absent commercial proof can correctly leave PARK.
4. Record a retained immutable score snapshot for each version under pive-1.1-m1.1 at the same cutoff. Populate each ten-row worksheet from originals and manually classify the level/quality. Compare against snapshots; investigate every disagreement before acceptance.
5. Run technical replay and independent arithmetic. Publish a numerical comparison with ties, gaps, coverage, ECI, source links and limitations. A higher PCVI with sparse evidence is not proof of commercial superiority; retain PARK/other gate status. Do not rank fictional seeds or reconstruct deleted records.
6. Owner reproduces/acknowledges each score and signs the prospective rule record before any experiment. This is separate from ad/test/spend authorization. Only then can M4 be marked complete. M5 needs separate authorization.

## Read-only audit command

Export retained project records from Settings. Keep the export private and delete it at embedded expiry. From the repository root:

```powershell
.venv\Scripts\python.exe -m backend.methodology_audit --export work\private-export.json --out work\private-audit.json --score-id SCORE_ID
```

Repeat --score-id for selected snapshots. Optional --owner-levels accepts JSON mapping each score ID to all ten independently entered levels (integers0–5 or null). That match is an entered worksheet, not verified reviewer identity or source truth. The CLI never logs the input export or credentials; errors identify only the score and need for review. Outputs contain application data and inherit expiry; they are not exempt specifications. It refuses expired snapshots or expired embedded sources rather than recovering old facts.

Engine replay checks frozen inputs/hash/rule/offer/cutoff against stored output. Separate PRD-weight arithmetic checks points, quality, PCVI, ECI, coverage and upper bound without calling the scoring engine for those calculations. Source truth, eligibility interpretation, review bias and commercial assumptions still require independent human checks. This distinction must remain visible in the final M4 report.

No new scoring criterion, threshold or feature is proposed. No purchases, paid calls, credential access, existing n8n changes, experiments, payments or deployment are authorized by this preparation.

The readiness ZIP contains support files to overlay on the existing PIVE M3 checkout; it is not a standalone application release. Choose a new --out filename for each audit; the utility refuses to overwrite exports or prior audit files. No production rebuild/deployment is required for this local command.
