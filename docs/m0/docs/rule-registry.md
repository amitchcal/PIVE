# Deterministic rule registry

Baseline rules are P0040–P0089 and P0186–P0188. Candidate identifier `pive-v1-m0-candidate.1` is not published V1.0. Items marked Q reference unresolved choices in the decision register. [rules.json](contracts/rules.json) and the QA vectors encode this candidate so it is reviewable. Do not silently treat a proposal as the PRD's final rule.

## Calculation contract

Inputs: offer type/version, geography/audience/channel, cutoff UTC, frozen rule content hash, approved evidence bundles, preregistered exposure policy, reconciliation snapshot and readiness attestations. Use exact decimals/rationals. A date after cutoff, nonfinite value, invalid unit, inconsistent currency, negative count or impossible numerator is validation failure, not level 0. A valid request with insufficient evidence returns null criterion plus explicit reason. Do not clamp invalid inputs.

For each criterion select the highest fully satisfied level after eligibility. No eligible evidence, conflict, expired evidence, unsupported proxy, insufficient sample or incompatible offer = null. A null has earned 0 but is visibly unknown. A verified measured failure may be level 0 and has full evaluated weight. Define `points_i = weight_i × level_i / 5` when nonnull, else 0. `PCVI=sum(points_i)`, `coverage=sum(weight_i where level_i is nonnull)`, `upper_bound=PCVI+100−coverage`. Never normalize PCVI by coverage. Preserve precision in snapshots; display two decimal places, half-up, only after gates. ECI is independently displayed.

| Criterion ID | Weight | Level 0; 1; 2; 3; 4; 5 | Eligibility and unknown behaviour |
|---|---:|---|---|
| demand | 10 | Consumer monthly relevant searches: 0; 1–99; 100–499; 500–1999; 2000–9999; ≥10000. B2B reachable accounts: 0; 1–9; 10–29; 30–99; 100–299; ≥300 | Verified deduplicated integer counts; scoped geography/intent/window. Neither proxy suitable → null until prospective replacement. Missing/Trends relative index ≠0 |
| pain | 10 | Ratio 0; (0,.2); [.2,.4); [.4,.6); [.6,.8); [.8,1] | ≥10 qualified interviewees; numerator rating ≥4/5, 0≤n≤d. Q-01 fractions |
| urgency | 5 | Same ratio bands | ≥10 qualified interviews; numerator needs solution within 90 days including day 90; Q-01 |
| existing_spend | 10 | Same ratio bands | ≥10 qualified buyers; verified recent paid alternative; recent period preregistered (proposed ≤180 days, not baseline); unverified intent excluded |
| market_size | 5 | Ratio <1; [1,2); [2,5); [5,10); [10,20); ≥20 | Reachable buyers / annual break-even customers. Reach model and cost model required; denominator >0; ratio may be noninteger; Q-08 |
| differentiation | 5 | Same ratio bands | ≥10 qualified buyers; neutral closest-alternative choice; eligibility not model opinion; Q-01 |
| reachability | 10 | Cost ratio >2; (1.5,2]; (1,1.5]; (.8,1]; (.5,.8]; [0,.5] | ≥20 qualified visits OR leads, one preregistered unit; spend actual, planned allowable qualified acquisition cost >0; Q-07 |
| willingness | 20 | Consumer net independent buyers 0; 1; 2–4; 5–9; 10–19; ≥20. B2B 0;1;2;3;4;≥5 | Valid adequately exposed test and net captured paid records reconciled to cutoff. No test/underexposure →null even if observed zero; Q-05/06 |
| economics | 15 | Contribution/net revenue ≤0; (0,.05]; (.05,.10]; (.10,.20]; (.20,.35]; >.35 | ≥5 consumer purchases or ≥2 B2B customers; actual delivery costs or documented conservative estimate; revenue >0; Q-10. Candidate vectors use literal purchase minimum pending independence choice |
| repeatability | 10 | 0=no successful cohort among ≥2 valid tests; 1=one tested and successful; 2=≥2 tested and exactly 1 success; 3=2 successes; 4=3; 5=≥4 | Independent cohorts, no repeated buyer counted, same offer version, predeclared minimum and positive contribution; no success with <2 valid tests →null. Q-04 fills uncovered cases |

Band classification uses exact ratio, e.g. 2/10=.2 →level2 and 19/100=.19 →level1, 39/200=.195 →level1. Count thresholds require integer values. Market size <1 includes 0 but not negative. Economics may be negative when costs exceed revenue. Contribution ratio >1 is allowed only if source accounting is valid; anomalous costs trigger review, not silent truncation.

## Evidence quality

For one approved criterion bundle, `q=(P+R+T+A)/4`; each component is 0/.5/1. P=unverified/attributable estimate/verified primary; T=mismatch/partial/exact audience and offer; A=insufficient/partial/meets minimum. Minimum sample not met means null even if A=.5. P/T/A are explicit reviewer classifications with reasons, not autonomous objective facts. Duplicate records from the same original source provide no additional sample or independence. For mixed sources, reviewer selects the required, reconciled bundle and records grades; algorithm does not pick whichever produces best score (Q-09).

Recency candidate Q-02: search/competition 90 days, interview 180, experiment 90. At a positive age ≤.75×window R=1; >.75×window through full window R=.5; beyond window R=0 and evidence ineligible. Future observations rejected. Age uses observed_at, not retrieval date; re-fetching old evidence cannot refresh it. B2B extended windows must be preregistered. Reconciled transactions use Q-23; no arbitrary 90-day TTL. Score cutoff must not precede required evidence.

`ECI=sum(weight_i × q_i)` for scored eligible criteria; all other q contributions zero. All 10 q=.75 →75. An all-missing score is PCVI0/coverage0/upper100/ECI0/PARK, not evidence of zero demand. An all-measured-zero-level score can have coverage100/ECI100/PCVI0. ECI is evidence quality, not confidence interval or probability of sales.

## Cohort and decision algorithm

Candidate Q-03/Q-11/Q-12 resolves ordering:

1. Validate all metrics and policy versions. Invalid requests get a validation error, no new accepted score.
2. PARK if critical evidence is missing or coverage<80. Critical records establish valid exposure, payment outcome and costs/reconciliation where applicable. Verified zero payments is known failed payment evidence; economics undefined solely because valid net revenue is zero does not itself erase that known outcome. Thus two fully evidenced payment failures can reach NO-GO with economics null and coverage85. Paid-cohort success and delivery/legal readiness are GO predicates; absent readiness blocks GO and is shown as missing for a potential commercial approval, but does not mask an otherwise fully evidenced NO-GO. Reason codes identify each missing record; preliminary ranking remains visible. A known negative readiness blocks GO and otherwise leads to PIVOT unless NO-GO applies.
3. NO-GO if ≥2 valid independent predeclared tests fail payment or economics gate, no feasible documented change and owner approves. Failure facts must be evidenced, not inferred from missing data.
4. GO-scale eligible if PCVI≥85, ECI≥80, coverage=100, willingness≥4, economics≥3, repeatability≥3, realized positive contribution, paid cohort, delivery/legal readiness, reconciliation and owner approval.
5. GO-limited-pilot eligible if PCVI≥75, ECI≥70, coverage≥90, willingness≥4, economics≥3, ≥1 valid successful paid cohort, readiness, reconciliation and owner approval.
6. Otherwise PIVOT for sufficiently evidenced case. An eligible GO awaiting approval is recorded as PIVOT with `OWNER_APPROVAL_REQUIRED` in the candidate design, plus an explicit eligibility flag; owner approval creates a separate decision and a new frozen computation context, not a mutation of the prior score. This UI representation needs Q-11 approval before M1.

For decision vectors, gate-boundary unit tests may supply a synthetic aggregate with independently controlled values to isolate predicates. End-to-end scoring tests must use consistent criterion-derived sums. Exceptions never turn a computed PARK into computed GO; they are separate owner actions (e.g. B2B diagnostic experiment), with scope and spend authorization. GO does not authorize spending or deployment.

## Financial metrics and uncertainty

Net revenue = captures − refunds − taxes included in receipts net of refunded taxes. Contribution = net revenue − fulfilment − payment fees − acquisition − other variable costs. Include B2B delivery and sales labour as cost; avoid counting the same acquisition invoice twice in ad spend and other costs. Contribution percentage=contribution/net revenue where net revenue>0. CAC=attributable acquisition spend/independent net paid NEW buyers. Conversion=net paid buyers/qualified unique visitors. ROAS=net attributed revenue/ad spend. Missing cost is unknown, not 0. Denominator 0 or unavailable →N/A with reason; stop and review impossible populations.

Break-even buyers=ceil(fixed period cost/positive contribution per buyer); contribution per buyer≤0 →N/A. Fixed cost 0 →0 buyers and market-size ratio then undefined under Q-08. Store all source currencies and exact FX references; reporting INR uses the declared policy and observation cutoff. Unattributed revenue stays separate. Full refund removes a buyer; partial refund reduces revenue and can leave net buyer positive under Q-05. Refunds after cutoff create a later reconciliation and score without rewriting history.

Wilson 95% interval proposal for independent visitor conversion: z=1.95996398454, p=x/n, center=(p+z²/(2n))/(1+z²/n), half=z×sqrt(p(1−p)/n+z²/(4n²))/(1+z²/n). Return max(0,center−half), min(1,center+half). n=0 →N/A; nonindependent visitors → show limitation, no misleading statistical precision. The PRD requests Wilson where applicable, not a confidence level; 95% is a proposed display default.
