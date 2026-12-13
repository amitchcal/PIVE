-- Migration SQL adds role grants and immutable/retention triggers.

CREATE TABLE owners (
	id VARCHAR(36) NOT NULL, 
	email VARCHAR(254) NOT NULL, 
	password_hash TEXT NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (email)
)

;

CREATE TABLE audit_events (
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	payload JSON NOT NULL, 
	owner_id VARCHAR(36) NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(owner_id) REFERENCES owners (id) ON DELETE CASCADE
)

;
CREATE INDEX ix_audit_events_created_at ON audit_events (created_at);
CREATE INDEX ix_audit_events_expires_at ON audit_events (expires_at);
CREATE INDEX ix_audit_events_owner_id ON audit_events (owner_id);

CREATE TABLE ideas (
	archived INTEGER NOT NULL, 
	revision INTEGER NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	payload JSON NOT NULL, 
	owner_id VARCHAR(36) NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(owner_id) REFERENCES owners (id) ON DELETE CASCADE
)

;
CREATE INDEX ix_ideas_expires_at ON ideas (expires_at);
CREATE INDEX ix_ideas_created_at ON ideas (created_at);
CREATE INDEX ix_ideas_owner_id ON ideas (owner_id);

CREATE TABLE idempotency_records (
	key VARCHAR(128) NOT NULL, 
	route VARCHAR(200) NOT NULL, 
	request_hash VARCHAR(64) NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	payload JSON NOT NULL, 
	owner_id VARCHAR(36) NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (owner_id, route, key), 
	FOREIGN KEY(owner_id) REFERENCES owners (id) ON DELETE CASCADE
)

;
CREATE INDEX ix_idempotency_records_expires_at ON idempotency_records (expires_at);
CREATE INDEX ix_idempotency_records_created_at ON idempotency_records (created_at);
CREATE INDEX ix_idempotency_records_owner_id ON idempotency_records (owner_id);

CREATE TABLE imports (
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	payload JSON NOT NULL, 
	owner_id VARCHAR(36) NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(owner_id) REFERENCES owners (id) ON DELETE CASCADE
)

;
CREATE INDEX ix_imports_created_at ON imports (created_at);
CREATE INDEX ix_imports_owner_id ON imports (owner_id);
CREATE INDEX ix_imports_expires_at ON imports (expires_at);

CREATE TABLE research_budgets (
	month_key VARCHAR(7) NOT NULL, 
	cap_minor INTEGER NOT NULL, 
	reserved_minor INTEGER NOT NULL, 
	settled_minor INTEGER NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	payload JSON NOT NULL, 
	owner_id VARCHAR(36) NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (owner_id, month_key), 
	FOREIGN KEY(owner_id) REFERENCES owners (id) ON DELETE CASCADE
)

;
CREATE INDEX ix_research_budgets_owner_id ON research_budgets (owner_id);
CREATE INDEX ix_research_budgets_expires_at ON research_budgets (expires_at);
CREATE INDEX ix_research_budgets_created_at ON research_budgets (created_at);

CREATE TABLE research_cache (
	cache_key VARCHAR(64) NOT NULL, 
	fresh_until TIMESTAMP WITH TIME ZONE NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	payload JSON NOT NULL, 
	owner_id VARCHAR(36) NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(owner_id) REFERENCES owners (id) ON DELETE CASCADE
)

;
CREATE INDEX ix_research_cache_expires_at ON research_cache (expires_at);
CREATE INDEX ix_research_cache_fresh_until ON research_cache (fresh_until);
CREATE INDEX ix_research_cache_owner_id ON research_cache (owner_id);
CREATE INDEX ix_research_cache_cache_key ON research_cache (cache_key);
CREATE INDEX ix_research_cache_created_at ON research_cache (created_at);

CREATE TABLE rule_sets (
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	payload JSON NOT NULL, 
	owner_id VARCHAR(36) NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(owner_id) REFERENCES owners (id) ON DELETE CASCADE
)

;
CREATE INDEX ix_rule_sets_expires_at ON rule_sets (expires_at);
CREATE INDEX ix_rule_sets_created_at ON rule_sets (created_at);
CREATE INDEX ix_rule_sets_owner_id ON rule_sets (owner_id);

CREATE TABLE sessions (
	id VARCHAR(64) NOT NULL, 
	owner_id VARCHAR(36) NOT NULL, 
	csrf_hash VARCHAR(64) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	last_seen TIMESTAMP WITH TIME ZONE NOT NULL, 
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(owner_id) REFERENCES owners (id) ON DELETE CASCADE
)

;

CREATE TABLE offers (
	idea_id VARCHAR(36) NOT NULL, 
	version INTEGER NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	payload JSON NOT NULL, 
	owner_id VARCHAR(36) NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (idea_id, version), 
	FOREIGN KEY(idea_id) REFERENCES ideas (id) ON DELETE CASCADE, 
	FOREIGN KEY(owner_id) REFERENCES owners (id) ON DELETE CASCADE
)

;
CREATE INDEX ix_offers_owner_id ON offers (owner_id);
CREATE INDEX ix_offers_expires_at ON offers (expires_at);
CREATE INDEX ix_offers_idea_id ON offers (idea_id);
CREATE INDEX ix_offers_created_at ON offers (created_at);

CREATE TABLE research_reservations (
	budget_id VARCHAR(36) NOT NULL, 
	run_ref VARCHAR(36) NOT NULL, 
	idea_ref VARCHAR(36) NOT NULL, 
	ceiling_minor INTEGER NOT NULL, 
	status VARCHAR(24) NOT NULL, 
	actual_minor INTEGER, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	payload JSON NOT NULL, 
	owner_id VARCHAR(36) NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(budget_id) REFERENCES research_budgets (id) ON DELETE RESTRICT, 
	UNIQUE (run_ref), 
	FOREIGN KEY(owner_id) REFERENCES owners (id) ON DELETE CASCADE
)

;
CREATE INDEX ix_research_reservations_budget_id ON research_reservations (budget_id);
CREATE INDEX ix_research_reservations_owner_id ON research_reservations (owner_id);
CREATE INDEX ix_research_reservations_created_at ON research_reservations (created_at);
CREATE INDEX ix_research_reservations_idea_ref ON research_reservations (idea_ref);
CREATE INDEX ix_research_reservations_expires_at ON research_reservations (expires_at);

CREATE TABLE evidence (
	offer_id VARCHAR(36) NOT NULL, 
	artifact_hash VARCHAR(64) NOT NULL, 
	observation_key VARCHAR(64) NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	payload JSON NOT NULL, 
	owner_id VARCHAR(36) NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(offer_id) REFERENCES offers (id) ON DELETE CASCADE, 
	FOREIGN KEY(owner_id) REFERENCES owners (id) ON DELETE CASCADE
)

;
CREATE INDEX ix_evidence_owner_id ON evidence (owner_id);
CREATE INDEX ix_evidence_offer_id ON evidence (offer_id);
CREATE INDEX ix_evidence_created_at ON evidence (created_at);
CREATE INDEX ix_evidence_observation_key ON evidence (observation_key);
CREATE INDEX ix_evidence_expires_at ON evidence (expires_at);
CREATE INDEX ix_evidence_artifact_hash ON evidence (artifact_hash);

CREATE TABLE experiments (
	offer_id VARCHAR(36) NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	payload JSON NOT NULL, 
	owner_id VARCHAR(36) NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(offer_id) REFERENCES offers (id) ON DELETE RESTRICT, 
	FOREIGN KEY(owner_id) REFERENCES owners (id) ON DELETE CASCADE
)

;
CREATE INDEX ix_experiments_created_at ON experiments (created_at);
CREATE INDEX ix_experiments_expires_at ON experiments (expires_at);
CREATE INDEX ix_experiments_offer_id ON experiments (offer_id);
CREATE INDEX ix_experiments_owner_id ON experiments (owner_id);

CREATE TABLE hypotheses (
	offer_id VARCHAR(36) NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	payload JSON NOT NULL, 
	owner_id VARCHAR(36) NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(offer_id) REFERENCES offers (id) ON DELETE CASCADE, 
	FOREIGN KEY(owner_id) REFERENCES owners (id) ON DELETE CASCADE
)

;
CREATE INDEX ix_hypotheses_expires_at ON hypotheses (expires_at);
CREATE INDEX ix_hypotheses_owner_id ON hypotheses (owner_id);
CREATE INDEX ix_hypotheses_offer_id ON hypotheses (offer_id);
CREATE INDEX ix_hypotheses_created_at ON hypotheses (created_at);

CREATE TABLE market_artifacts (
	offer_id VARCHAR(36) NOT NULL, 
	artifact_hash VARCHAR(64) NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	payload JSON NOT NULL, 
	owner_id VARCHAR(36) NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(offer_id) REFERENCES offers (id) ON DELETE RESTRICT, 
	FOREIGN KEY(owner_id) REFERENCES owners (id) ON DELETE CASCADE
)

;
CREATE INDEX ix_market_artifacts_expires_at ON market_artifacts (expires_at);
CREATE INDEX ix_market_artifacts_created_at ON market_artifacts (created_at);
CREATE INDEX ix_market_artifacts_owner_id ON market_artifacts (owner_id);
CREATE INDEX ix_market_artifacts_offer_id ON market_artifacts (offer_id);
CREATE INDEX ix_market_artifacts_artifact_hash ON market_artifacts (artifact_hash);

CREATE TABLE market_plans (
	offer_id VARCHAR(36) NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	payload JSON NOT NULL, 
	owner_id VARCHAR(36) NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(offer_id) REFERENCES offers (id) ON DELETE RESTRICT, 
	FOREIGN KEY(owner_id) REFERENCES owners (id) ON DELETE CASCADE
)

;
CREATE INDEX ix_market_plans_created_at ON market_plans (created_at);
CREATE INDEX ix_market_plans_owner_id ON market_plans (owner_id);
CREATE INDEX ix_market_plans_expires_at ON market_plans (expires_at);
CREATE INDEX ix_market_plans_offer_id ON market_plans (offer_id);

CREATE TABLE research_costs (
	reservation_id VARCHAR(36) NOT NULL, 
	billing_ref VARCHAR(200) NOT NULL, 
	amount_minor INTEGER NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	payload JSON NOT NULL, 
	owner_id VARCHAR(36) NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (owner_id, billing_ref), 
	UNIQUE (reservation_id), 
	FOREIGN KEY(reservation_id) REFERENCES research_reservations (id) ON DELETE RESTRICT, 
	FOREIGN KEY(owner_id) REFERENCES owners (id) ON DELETE CASCADE
)

;
CREATE INDEX ix_research_costs_owner_id ON research_costs (owner_id);
CREATE INDEX ix_research_costs_created_at ON research_costs (created_at);
CREATE INDEX ix_research_costs_expires_at ON research_costs (expires_at);

CREATE TABLE research_documents (
	offer_id VARCHAR(36) NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	payload JSON NOT NULL, 
	owner_id VARCHAR(36) NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(offer_id) REFERENCES offers (id) ON DELETE RESTRICT, 
	FOREIGN KEY(owner_id) REFERENCES owners (id) ON DELETE CASCADE
)

;
CREATE INDEX ix_research_documents_offer_id ON research_documents (offer_id);
CREATE INDEX ix_research_documents_created_at ON research_documents (created_at);
CREATE INDEX ix_research_documents_expires_at ON research_documents (expires_at);
CREATE INDEX ix_research_documents_owner_id ON research_documents (owner_id);

CREATE TABLE research_runs (
	offer_id VARCHAR(36) NOT NULL, 
	status VARCHAR(32) NOT NULL, 
	attempts INTEGER NOT NULL, 
	next_attempt_at TIMESTAMP WITH TIME ZONE, 
	started_at TIMESTAMP WITH TIME ZONE, 
	error_code VARCHAR(80), 
	result_summary JSON NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	payload JSON NOT NULL, 
	owner_id VARCHAR(36) NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(offer_id) REFERENCES offers (id) ON DELETE RESTRICT, 
	FOREIGN KEY(owner_id) REFERENCES owners (id) ON DELETE CASCADE
)

;
CREATE INDEX ix_research_runs_offer_id ON research_runs (offer_id);
CREATE INDEX ix_research_runs_expires_at ON research_runs (expires_at);
CREATE INDEX ix_research_runs_owner_id ON research_runs (owner_id);
CREATE INDEX ix_research_runs_created_at ON research_runs (created_at);
CREATE INDEX ix_research_runs_status ON research_runs (status);

CREATE TABLE scores (
	offer_id VARCHAR(36) NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	payload JSON NOT NULL, 
	owner_id VARCHAR(36) NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(offer_id) REFERENCES offers (id) ON DELETE CASCADE, 
	FOREIGN KEY(owner_id) REFERENCES owners (id) ON DELETE CASCADE
)

;
CREATE INDEX ix_scores_expires_at ON scores (expires_at);
CREATE INDEX ix_scores_created_at ON scores (created_at);
CREATE INDEX ix_scores_owner_id ON scores (owner_id);
CREATE INDEX ix_scores_offer_id ON scores (offer_id);

CREATE TABLE cohorts (
	experiment_id VARCHAR(36) NOT NULL, 
	offer_id VARCHAR(36) NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	payload JSON NOT NULL, 
	owner_id VARCHAR(36) NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (experiment_id), 
	FOREIGN KEY(experiment_id) REFERENCES experiments (id) ON DELETE RESTRICT, 
	FOREIGN KEY(offer_id) REFERENCES offers (id) ON DELETE RESTRICT, 
	FOREIGN KEY(owner_id) REFERENCES owners (id) ON DELETE CASCADE
)

;
CREATE INDEX ix_cohorts_owner_id ON cohorts (owner_id);
CREATE INDEX ix_cohorts_offer_id ON cohorts (offer_id);
CREATE INDEX ix_cohorts_expires_at ON cohorts (expires_at);
CREATE INDEX ix_cohorts_created_at ON cohorts (created_at);

CREATE TABLE decisions (
	score_id VARCHAR(36) NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	payload JSON NOT NULL, 
	owner_id VARCHAR(36) NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(score_id) REFERENCES scores (id) ON DELETE CASCADE, 
	FOREIGN KEY(owner_id) REFERENCES owners (id) ON DELETE CASCADE
)

;
CREATE INDEX ix_decisions_score_id ON decisions (score_id);
CREATE INDEX ix_decisions_owner_id ON decisions (owner_id);
CREATE INDEX ix_decisions_created_at ON decisions (created_at);
CREATE INDEX ix_decisions_expires_at ON decisions (expires_at);

CREATE TABLE evidence_reviews (
	evidence_id VARCHAR(36) NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	payload JSON NOT NULL, 
	owner_id VARCHAR(36) NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(evidence_id) REFERENCES evidence (id) ON DELETE CASCADE, 
	FOREIGN KEY(owner_id) REFERENCES owners (id) ON DELETE CASCADE
)

;
CREATE INDEX ix_evidence_reviews_expires_at ON evidence_reviews (expires_at);
CREATE INDEX ix_evidence_reviews_created_at ON evidence_reviews (created_at);
CREATE INDEX ix_evidence_reviews_owner_id ON evidence_reviews (owner_id);
CREATE INDEX ix_evidence_reviews_evidence_id ON evidence_reviews (evidence_id);

CREATE TABLE experiment_events (
	experiment_id VARCHAR(36) NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	payload JSON NOT NULL, 
	owner_id VARCHAR(36) NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(experiment_id) REFERENCES experiments (id) ON DELETE RESTRICT, 
	FOREIGN KEY(owner_id) REFERENCES owners (id) ON DELETE CASCADE
)

;
CREATE INDEX ix_experiment_events_created_at ON experiment_events (created_at);
CREATE INDEX ix_experiment_events_owner_id ON experiment_events (owner_id);
CREATE INDEX ix_experiment_events_expires_at ON experiment_events (expires_at);
CREATE INDEX ix_experiment_events_experiment_id ON experiment_events (experiment_id);

CREATE TABLE idea_suggestions (
	run_id VARCHAR(36) NOT NULL, 
	offer_id VARCHAR(36) NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	payload JSON NOT NULL, 
	owner_id VARCHAR(36) NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(run_id) REFERENCES research_runs (id) ON DELETE RESTRICT, 
	FOREIGN KEY(offer_id) REFERENCES offers (id) ON DELETE RESTRICT, 
	FOREIGN KEY(owner_id) REFERENCES owners (id) ON DELETE CASCADE
)

;
CREATE INDEX ix_idea_suggestions_expires_at ON idea_suggestions (expires_at);
CREATE INDEX ix_idea_suggestions_offer_id ON idea_suggestions (offer_id);
CREATE INDEX ix_idea_suggestions_created_at ON idea_suggestions (created_at);
CREATE INDEX ix_idea_suggestions_run_id ON idea_suggestions (run_id);
CREATE INDEX ix_idea_suggestions_owner_id ON idea_suggestions (owner_id);

CREATE TABLE market_observations (
	offer_id VARCHAR(36) NOT NULL, 
	artifact_id VARCHAR(36), 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	payload JSON NOT NULL, 
	owner_id VARCHAR(36) NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(offer_id) REFERENCES offers (id) ON DELETE RESTRICT, 
	FOREIGN KEY(artifact_id) REFERENCES market_artifacts (id) ON DELETE RESTRICT, 
	FOREIGN KEY(owner_id) REFERENCES owners (id) ON DELETE CASCADE
)

;
CREATE INDEX ix_market_observations_offer_id ON market_observations (offer_id);
CREATE INDEX ix_market_observations_created_at ON market_observations (created_at);
CREATE INDEX ix_market_observations_owner_id ON market_observations (owner_id);
CREATE INDEX ix_market_observations_artifact_id ON market_observations (artifact_id);
CREATE INDEX ix_market_observations_expires_at ON market_observations (expires_at);

CREATE TABLE research_callback_receipts (
	run_id VARCHAR(36) NOT NULL, 
	key_id VARCHAR(64) NOT NULL, 
	event_id VARCHAR(128) NOT NULL, 
	nonce VARCHAR(128) NOT NULL, 
	body_hash VARCHAR(64) NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	payload JSON NOT NULL, 
	owner_id VARCHAR(36) NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (key_id, event_id), 
	UNIQUE (key_id, nonce), 
	FOREIGN KEY(run_id) REFERENCES research_runs (id) ON DELETE RESTRICT, 
	FOREIGN KEY(owner_id) REFERENCES owners (id) ON DELETE CASCADE
)

;
CREATE INDEX ix_research_callback_receipts_run_id ON research_callback_receipts (run_id);
CREATE INDEX ix_research_callback_receipts_owner_id ON research_callback_receipts (owner_id);
CREATE INDEX ix_research_callback_receipts_expires_at ON research_callback_receipts (expires_at);
CREATE INDEX ix_research_callback_receipts_created_at ON research_callback_receipts (created_at);

CREATE TABLE research_claims (
	run_id VARCHAR(36) NOT NULL, 
	offer_id VARCHAR(36) NOT NULL, 
	source_key VARCHAR(64) NOT NULL, 
	fingerprint VARCHAR(64) NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	payload JSON NOT NULL, 
	owner_id VARCHAR(36) NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (owner_id, offer_id, fingerprint), 
	FOREIGN KEY(run_id) REFERENCES research_runs (id) ON DELETE RESTRICT, 
	FOREIGN KEY(offer_id) REFERENCES offers (id) ON DELETE RESTRICT, 
	FOREIGN KEY(owner_id) REFERENCES owners (id) ON DELETE CASCADE
)

;
CREATE INDEX ix_research_claims_run_id ON research_claims (run_id);
CREATE INDEX ix_research_claims_expires_at ON research_claims (expires_at);
CREATE INDEX ix_research_claims_source_key ON research_claims (source_key);
CREATE INDEX ix_research_claims_offer_id ON research_claims (offer_id);
CREATE INDEX ix_research_claims_created_at ON research_claims (created_at);
CREATE INDEX ix_research_claims_owner_id ON research_claims (owner_id);

CREATE TABLE analytics_snapshots (
	cohort_id VARCHAR(36) NOT NULL, 
	offer_id VARCHAR(36) NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	payload JSON NOT NULL, 
	owner_id VARCHAR(36) NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(cohort_id) REFERENCES cohorts (id) ON DELETE RESTRICT, 
	FOREIGN KEY(offer_id) REFERENCES offers (id) ON DELETE RESTRICT, 
	FOREIGN KEY(owner_id) REFERENCES owners (id) ON DELETE CASCADE
)

;
CREATE INDEX ix_analytics_snapshots_expires_at ON analytics_snapshots (expires_at);
CREATE INDEX ix_analytics_snapshots_cohort_id ON analytics_snapshots (cohort_id);
CREATE INDEX ix_analytics_snapshots_offer_id ON analytics_snapshots (offer_id);
CREATE INDEX ix_analytics_snapshots_created_at ON analytics_snapshots (created_at);
CREATE INDEX ix_analytics_snapshots_owner_id ON analytics_snapshots (owner_id);

CREATE TABLE commercial_imports (
	cohort_id VARCHAR(36) NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	payload JSON NOT NULL, 
	owner_id VARCHAR(36) NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(cohort_id) REFERENCES cohorts (id) ON DELETE RESTRICT, 
	FOREIGN KEY(owner_id) REFERENCES owners (id) ON DELETE CASCADE
)

;
CREATE INDEX ix_commercial_imports_expires_at ON commercial_imports (expires_at);
CREATE INDEX ix_commercial_imports_cohort_id ON commercial_imports (cohort_id);
CREATE INDEX ix_commercial_imports_owner_id ON commercial_imports (owner_id);
CREATE INDEX ix_commercial_imports_created_at ON commercial_imports (created_at);

CREATE TABLE suggestion_reviews (
	suggestion_id VARCHAR(36) NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	payload JSON NOT NULL, 
	owner_id VARCHAR(36) NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (suggestion_id), 
	FOREIGN KEY(suggestion_id) REFERENCES idea_suggestions (id) ON DELETE RESTRICT, 
	FOREIGN KEY(owner_id) REFERENCES owners (id) ON DELETE CASCADE
)

;
CREATE INDEX ix_suggestion_reviews_created_at ON suggestion_reviews (created_at);
CREATE INDEX ix_suggestion_reviews_expires_at ON suggestion_reviews (expires_at);
CREATE INDEX ix_suggestion_reviews_owner_id ON suggestion_reviews (owner_id);

CREATE TABLE commercial_records (
	cohort_id VARCHAR(36) NOT NULL, 
	import_id VARCHAR(36) NOT NULL, 
	source_system VARCHAR(40) NOT NULL, 
	event_ref VARCHAR(160) NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	payload JSON NOT NULL, 
	owner_id VARCHAR(36) NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (owner_id, source_system, event_ref), 
	FOREIGN KEY(cohort_id) REFERENCES cohorts (id) ON DELETE RESTRICT, 
	FOREIGN KEY(import_id) REFERENCES commercial_imports (id) ON DELETE RESTRICT, 
	FOREIGN KEY(owner_id) REFERENCES owners (id) ON DELETE CASCADE
)

;
CREATE INDEX ix_commercial_records_cohort_id ON commercial_records (cohort_id);
CREATE INDEX ix_commercial_records_created_at ON commercial_records (created_at);
CREATE INDEX ix_commercial_records_owner_id ON commercial_records (owner_id);
CREATE INDEX ix_commercial_records_import_id ON commercial_records (import_id);
CREATE INDEX ix_commercial_records_expires_at ON commercial_records (expires_at);