-- PIVE M0 declarative design only. NOT an executed migration.
-- Cross-row, immutability and ownership requirements: ../database.md
CREATE TABLE owners (
 id uuid PRIMARY KEY, identity_subject text NOT NULL UNIQUE,
 created_at timestamptz NOT NULL, archived_at timestamptz
);
CREATE TABLE sessions (
 id uuid PRIMARY KEY, owner_id uuid NOT NULL REFERENCES owners,
 token_hash char(64) NOT NULL UNIQUE, csrf_token_hash char(64) NOT NULL,
 created_at timestamptz NOT NULL, last_seen_at timestamptz NOT NULL,
 expires_at timestamptz NOT NULL, revoked_at timestamptz,
 CHECK(expires_at>created_at)
);
CREATE TABLE ideas (
 id uuid PRIMARY KEY, owner_id uuid NOT NULL REFERENCES owners,
 name text NOT NULL, product_type text NOT NULL CHECK (product_type IN ('physical_d2c','digital','course','saas','b2b_service')),
 status text NOT NULL CHECK (status IN ('draft','research','validation','pilot','scale','parked','archived')),
 created_at timestamptz NOT NULL, archived_at timestamptz
);
CREATE TABLE offers (
 id uuid PRIMARY KEY, idea_id uuid NOT NULL REFERENCES ideas, version integer NOT NULL CHECK(version>0),
 parent_id uuid REFERENCES offers, audience text NOT NULL, geography text NOT NULL,
 problem text NOT NULL, outcome text NOT NULL, description text NOT NULL,
 delivery_model text NOT NULL, channel text NOT NULL, assumptions jsonb NOT NULL,
 price_minor bigint NOT NULL CHECK(price_minor>=0), currency char(3) NOT NULL,
 test_budget_minor bigint CHECK(test_budget_minor>=0), locked_at timestamptz,
 created_at timestamptz NOT NULL, UNIQUE(idea_id,version)
);
CREATE TABLE hypotheses (
 id uuid PRIMARY KEY, offer_id uuid NOT NULL REFERENCES offers, criterion text NOT NULL,
 metric text NOT NULL, unit text NOT NULL, threshold jsonb NOT NULL,
 rationale text NOT NULL, status text NOT NULL, created_at timestamptz NOT NULL
);
CREATE TABLE sources (
 id uuid PRIMARY KEY, provider text NOT NULL, source_type text NOT NULL,
 record_ref text, url text, connector_status text NOT NULL
 CHECK(connector_status IN ('unavailable','configured','tested','degraded'))
);
CREATE TABLE artifacts (
 id uuid PRIMARY KEY, sha256 char(64) NOT NULL, private_ref text NOT NULL,
 mime_type text NOT NULL, size_bytes bigint NOT NULL CHECK(size_bytes>=0),
 created_at timestamptz NOT NULL, UNIQUE(sha256,private_ref)
);
CREATE TABLE research_runs (
 id uuid PRIMARY KEY, offer_id uuid NOT NULL REFERENCES offers, source_id uuid REFERENCES sources,
 query jsonb NOT NULL, status text NOT NULL, ceiling_inr_minor bigint NOT NULL CHECK(ceiling_inr_minor>=0),
 approved_by uuid REFERENCES owners, approved_at timestamptz, created_at timestamptz NOT NULL,
 dispatched_at timestamptz, completed_at timestamptz, error_code text,
 dispatch_key text UNIQUE, retry_count integer NOT NULL DEFAULT 0 CHECK(retry_count>=0)
);
CREATE TABLE evidence (
 id uuid PRIMARY KEY, hypothesis_id uuid NOT NULL REFERENCES hypotheses,
 source_id uuid NOT NULL REFERENCES sources, run_id uuid REFERENCES research_runs,
 artifact_id uuid NOT NULL REFERENCES artifacts, supersedes_id uuid REFERENCES evidence,
 observed_at timestamptz NOT NULL, retrieved_at timestamptz NOT NULL,
 window_start timestamptz, window_end timestamptz, geography text NOT NULL,
 audience text NOT NULL, metric text NOT NULL, value numeric, unit text NOT NULL,
 currency char(3), excerpt text NOT NULL, extraction_method text NOT NULL,
 extraction_confidence numeric CHECK(extraction_confidence BETWEEN 0 AND 1),
 limitations text NOT NULL, duplicate_group text, created_at timestamptz NOT NULL,
 CHECK(supersedes_id IS NULL OR supersedes_id<>id)
);
CREATE TABLE evidence_reviews (
 id uuid PRIMARY KEY, evidence_id uuid NOT NULL REFERENCES evidence, reviewer_id uuid NOT NULL REFERENCES owners,
 action text NOT NULL CHECK(action IN ('approve','reject','withdraw','conflict')),
 verification_status text NOT NULL, provenance numeric NOT NULL CHECK(provenance IN (0,.5,1)),
 relevance numeric NOT NULL CHECK(relevance IN (0,.5,1)), adequacy numeric NOT NULL CHECK(adequacy IN (0,.5,1)),
 reason text NOT NULL, created_at timestamptz NOT NULL
);
CREATE TABLE rule_sets (
 id uuid PRIMARY KEY, version text NOT NULL UNIQUE, status text NOT NULL,
 specification jsonb NOT NULL, content_sha256 char(64) NOT NULL,
 published_at timestamptz, created_at timestamptz NOT NULL
);
CREATE TABLE rule_criteria (
 rule_id uuid NOT NULL REFERENCES rule_sets, criterion text NOT NULL,
 ordinal integer NOT NULL CHECK(ordinal BETWEEN 1 AND 10), weight numeric NOT NULL CHECK(weight>0),
 thresholds jsonb NOT NULL, eligibility jsonb NOT NULL,
 PRIMARY KEY(rule_id,criterion), UNIQUE(rule_id,ordinal)
);
CREATE TABLE scores (
 id uuid PRIMARY KEY, offer_id uuid NOT NULL REFERENCES offers, rule_id uuid NOT NULL REFERENCES rule_sets,
 predecessor_id uuid REFERENCES scores, cutoff_at timestamptz NOT NULL,
 input_snapshot jsonb NOT NULL, input_sha256 char(64) NOT NULL,
 pcvi numeric NOT NULL CHECK(pcvi BETWEEN 0 AND 100),
 eci numeric NOT NULL CHECK(eci BETWEEN 0 AND 100),
 coverage numeric NOT NULL CHECK(coverage BETWEEN 0 AND 100),
 upper_bound numeric NOT NULL CHECK(upper_bound BETWEEN 0 AND 100),
 recommendation text NOT NULL CHECK(recommendation IN ('PARK','NO_GO','GO_PILOT','GO_SCALE','PIVOT')),
 blockers jsonb NOT NULL, created_at timestamptz NOT NULL
);
CREATE TABLE score_criteria (
 score_id uuid NOT NULL REFERENCES scores, criterion text NOT NULL, level integer CHECK(level BETWEEN 0 AND 5),
 weight numeric NOT NULL, earned numeric NOT NULL, q numeric NOT NULL CHECK(q BETWEEN 0 AND 1),
 p numeric NOT NULL CHECK(p IN (0,.5,1)), r numeric NOT NULL CHECK(r IN (0,.5,1)),
 t numeric NOT NULL CHECK(t IN (0,.5,1)), a numeric NOT NULL CHECK(a IN (0,.5,1)),
 reason_codes jsonb NOT NULL, PRIMARY KEY(score_id,criterion)
);
CREATE TABLE score_evidence (
 score_id uuid NOT NULL, criterion text NOT NULL, evidence_id uuid NOT NULL REFERENCES evidence,
 PRIMARY KEY(score_id,criterion,evidence_id),
 FOREIGN KEY(score_id,criterion) REFERENCES score_criteria(score_id,criterion)
);
CREATE TABLE experiments (
 id uuid PRIMARY KEY, offer_id uuid NOT NULL REFERENCES offers, hypothesis_id uuid REFERENCES hypotheses,
 parent_id uuid REFERENCES experiments, version integer NOT NULL CHECK(version>0),
 audience text NOT NULL, channel text NOT NULL, success_policy jsonb NOT NULL,
 min_exposure integer NOT NULL CHECK(min_exposure>=0), min_buyers integer NOT NULL CHECK(min_buyers>=0),
 spend_cap_minor bigint NOT NULL CHECK(spend_cap_minor>=0), currency char(3) NOT NULL,
 start_at timestamptz NOT NULL, end_at timestamptz NOT NULL, stop_rule jsonb NOT NULL,
 attribution_policy jsonb NOT NULL, owner_approved_at timestamptz, registered_at timestamptz,
 status text NOT NULL, CHECK(end_at>start_at)
);
CREATE TABLE cohorts (
 id uuid PRIMARY KEY, experiment_id uuid NOT NULL REFERENCES experiments,
 label text NOT NULL, window_start timestamptz NOT NULL, window_end timestamptz NOT NULL,
 validity_snapshot jsonb, CHECK(window_end>window_start)
);
CREATE TABLE imports (
 id uuid PRIMARY KEY, owner_id uuid NOT NULL REFERENCES owners, artifact_id uuid NOT NULL REFERENCES artifacts,
 import_type text NOT NULL, status text NOT NULL, result jsonb NOT NULL, created_at timestamptz NOT NULL
);
CREATE TABLE traffic_facts (
 id uuid PRIMARY KEY, cohort_id uuid REFERENCES cohorts, import_id uuid REFERENCES imports,
 provider text NOT NULL, source_event_id text NOT NULL, observed_date date NOT NULL,
 qualified_visitors integer CHECK(qualified_visitors>=0), qualified_leads integer CHECK(qualified_leads>=0),
 acquisition_minor bigint CHECK(acquisition_minor>=0), currency char(3), raw_snapshot jsonb NOT NULL,
 UNIQUE(provider,source_event_id)
);
CREATE TABLE payment_events (
 id uuid PRIMARY KEY, provider text NOT NULL, provider_event_id text NOT NULL,
 body_sha256 char(64) NOT NULL, artifact_id uuid REFERENCES artifacts,
 received_at timestamptz NOT NULL, occurred_at timestamptz NOT NULL,
 signature_key_ref text NOT NULL, status text NOT NULL, UNIQUE(provider,provider_event_id)
);
CREATE TABLE ledger_entries (
 id uuid PRIMARY KEY, payment_event_id uuid REFERENCES payment_events, import_id uuid REFERENCES imports,
 provider text NOT NULL, external_transaction_id text NOT NULL, order_ref text NOT NULL,
 buyer_hmac text, cohort_id uuid REFERENCES cohorts, related_entry_id uuid REFERENCES ledger_entries,
 kind text NOT NULL CHECK(kind IN ('capture','refund','tax','tax_refund','fee','fulfilment','acquisition','variable_cost','adjustment')),
 amount_minor bigint NOT NULL CHECK(amount_minor>=0), currency char(3) NOT NULL,
 occurred_at timestamptz NOT NULL, created_at timestamptz NOT NULL,
 UNIQUE(provider,external_transaction_id,kind)
);
CREATE TABLE fx_rates (
 id uuid PRIMARY KEY, base_currency char(3) NOT NULL, quote_currency char(3) NOT NULL,
 rate numeric NOT NULL CHECK(rate>0), source text NOT NULL, observed_at timestamptz NOT NULL
);
CREATE TABLE reconciliations (
 id uuid PRIMARY KEY, cohort_id uuid REFERENCES cohorts, cutoff_at timestamptz NOT NULL,
 status text NOT NULL, totals_snapshot jsonb NOT NULL, fx_refs jsonb NOT NULL,
 statement_artifact_id uuid REFERENCES artifacts, reviewer_id uuid REFERENCES owners,
 created_at timestamptz NOT NULL
);
CREATE TABLE decisions (
 id uuid PRIMARY KEY, score_id uuid NOT NULL REFERENCES scores, owner_id uuid NOT NULL REFERENCES owners,
 computed_recommendation text NOT NULL, owner_action text NOT NULL,
 reasons jsonb NOT NULL, exception_reason text, readiness_snapshot jsonb NOT NULL,
 approved_at timestamptz NOT NULL
);
CREATE TABLE budgets (
 id uuid PRIMARY KEY, owner_id uuid NOT NULL REFERENCES owners, month_key date NOT NULL,
 category text NOT NULL, currency char(3) NOT NULL, cap_minor bigint NOT NULL CHECK(cap_minor>=0),
 settled_minor bigint NOT NULL DEFAULT 0 CHECK(settled_minor>=0),
 UNIQUE(owner_id,month_key,category,currency)
);
CREATE TABLE reservations (
 id uuid PRIMARY KEY, budget_id uuid NOT NULL REFERENCES budgets, run_id uuid NOT NULL UNIQUE REFERENCES research_runs,
 reserved_minor bigint NOT NULL CHECK(reserved_minor>=0), status text NOT NULL,
 created_at timestamptz NOT NULL, settled_at timestamptz
);
CREATE TABLE cost_entries (
 id uuid PRIMARY KEY, run_id uuid NOT NULL REFERENCES research_runs, provider text NOT NULL,
 provider_charge_ref text NOT NULL, original_minor bigint NOT NULL CHECK(original_minor>=0),
 original_currency char(3) NOT NULL, inr_minor bigint NOT NULL CHECK(inr_minor>=0),
 fx_id uuid REFERENCES fx_rates, occurred_at timestamptz NOT NULL,
 UNIQUE(provider,provider_charge_ref)
);
CREATE TABLE outcomes (
 id uuid PRIMARY KEY, score_id uuid NOT NULL REFERENCES scores,
 horizon_days integer NOT NULL CHECK(horizon_days IN (30,60,90)), cutoff_at timestamptz NOT NULL,
 comparable_group text NOT NULL, metrics_snapshot jsonb NOT NULL, created_at timestamptz NOT NULL
);
CREATE TABLE audit_events (
 id uuid PRIMARY KEY, actor_ref text NOT NULL, action text NOT NULL,
 entity_type text NOT NULL, entity_id uuid, before_ref text, after_ref text,
 correlation_id text NOT NULL, redacted_metadata jsonb NOT NULL, created_at timestamptz NOT NULL
);
CREATE TABLE idempotency_records (
 actor_ref text NOT NULL, route text NOT NULL, key text NOT NULL, request_sha256 char(64) NOT NULL,
 status_code integer NOT NULL, response_snapshot jsonb NOT NULL, created_at timestamptz NOT NULL,
 PRIMARY KEY(actor_ref,route,key)
);
CREATE TABLE webhook_receipts (
 provider text NOT NULL, event_key text NOT NULL, run_id uuid REFERENCES research_runs,
 nonce text, body_sha256 char(64) NOT NULL, received_at timestamptz NOT NULL,
 processing_status text NOT NULL, PRIMARY KEY(provider,event_key)
);
CREATE INDEX ideas_owner_status ON ideas(owner_id,status,created_at,id);
CREATE INDEX evidence_metric_time ON evidence(hypothesis_id,metric,observed_at);
CREATE INDEX evidence_duplicates ON evidence(duplicate_group);
CREATE INDEX scores_offer_cutoff ON scores(offer_id,cutoff_at);
CREATE INDEX runs_status_time ON research_runs(status,created_at);
CREATE INDEX traffic_cohort_date ON traffic_facts(cohort_id,observed_date);
CREATE INDEX ledger_cohort_time ON ledger_entries(cohort_id,occurred_at);
CREATE INDEX audit_actor_time ON audit_events(actor_ref,created_at);
