-- ORM schema; migration0006 additionally grants runtime privileges and immutable/retained-delete triggers.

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

CREATE TABLE payment_connections (
	account_ref VARCHAR(100) NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	payload JSON NOT NULL, 
	owner_id VARCHAR(36) NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (account_ref), 
	FOREIGN KEY(owner_id) REFERENCES owners (id) ON DELETE CASCADE
)

;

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

CREATE TABLE payment_events (
	connection_id VARCHAR(36) NOT NULL, 
	event_ref VARCHAR(150) NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	payload JSON NOT NULL, 
	owner_id VARCHAR(36) NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (connection_id, event_ref), 
	FOREIGN KEY(connection_id) REFERENCES payment_connections (id) ON DELETE RESTRICT, 
	FOREIGN KEY(owner_id) REFERENCES owners (id) ON DELETE CASCADE
)

;

CREATE TABLE payment_reconciliations (
	connection_id VARCHAR(36) NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	payload JSON NOT NULL, 
	owner_id VARCHAR(36) NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(connection_id) REFERENCES payment_connections (id) ON DELETE RESTRICT, 
	FOREIGN KEY(owner_id) REFERENCES owners (id) ON DELETE CASCADE
)

;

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

CREATE TABLE calibration_reports (
	offer_id VARCHAR(36) NOT NULL, 
	version INTEGER NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	payload JSON NOT NULL, 
	owner_id VARCHAR(36) NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (owner_id, offer_id, version), 
	FOREIGN KEY(offer_id) REFERENCES offers (id) ON DELETE RESTRICT, 
	FOREIGN KEY(owner_id) REFERENCES owners (id) ON DELETE CASCADE
)

;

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

CREATE TABLE calibration_forecasts (
	offer_id VARCHAR(36) NOT NULL, 
	score_id VARCHAR(36) NOT NULL, 
	experiment_id VARCHAR(36) NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	payload JSON NOT NULL, 
	owner_id VARCHAR(36) NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(offer_id) REFERENCES offers (id) ON DELETE RESTRICT, 
	FOREIGN KEY(score_id) REFERENCES scores (id) ON DELETE RESTRICT, 
	UNIQUE (experiment_id), 
	FOREIGN KEY(experiment_id) REFERENCES experiments (id) ON DELETE RESTRICT, 
	FOREIGN KEY(owner_id) REFERENCES owners (id) ON DELETE CASCADE
)

;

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

CREATE TABLE payment_bindings (
	connection_id VARCHAR(36) NOT NULL, 
	cohort_id VARCHAR(36) NOT NULL, 
	payment_ref VARCHAR(100) NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	payload JSON NOT NULL, 
	owner_id VARCHAR(36) NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (connection_id, payment_ref), 
	FOREIGN KEY(connection_id) REFERENCES payment_connections (id) ON DELETE RESTRICT, 
	FOREIGN KEY(cohort_id) REFERENCES cohorts (id) ON DELETE RESTRICT, 
	FOREIGN KEY(owner_id) REFERENCES owners (id) ON DELETE CASCADE
)

;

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

CREATE TABLE calibration_outcomes (
	forecast_id VARCHAR(36) NOT NULL, 
	snapshot_id VARCHAR(36) NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	payload JSON NOT NULL, 
	owner_id VARCHAR(36) NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(forecast_id) REFERENCES calibration_forecasts (id) ON DELETE RESTRICT, 
	FOREIGN KEY(snapshot_id) REFERENCES analytics_snapshots (id) ON DELETE RESTRICT, 
	FOREIGN KEY(owner_id) REFERENCES owners (id) ON DELETE CASCADE
)

;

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