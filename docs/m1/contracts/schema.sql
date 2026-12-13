-- PIVE M1 active declarative schema. Apply via Alembic, not this reference file.

-- PostgreSQL roles, append-only and retention-delete triggers are in migration0001.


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

CREATE INDEX ix_ideas_owner_id ON ideas (owner_id);

CREATE INDEX ix_ideas_created_at ON ideas (created_at);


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

CREATE INDEX ix_idempotency_records_owner_id ON idempotency_records (owner_id);

CREATE INDEX ix_idempotency_records_expires_at ON idempotency_records (expires_at);

CREATE INDEX ix_idempotency_records_created_at ON idempotency_records (created_at);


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

CREATE INDEX ix_imports_expires_at ON imports (expires_at);

CREATE INDEX ix_imports_created_at ON imports (created_at);

CREATE INDEX ix_imports_owner_id ON imports (owner_id);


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

CREATE INDEX ix_rule_sets_created_at ON rule_sets (created_at);

CREATE INDEX ix_rule_sets_expires_at ON rule_sets (expires_at);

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

CREATE INDEX ix_offers_idea_id ON offers (idea_id);

CREATE INDEX ix_offers_expires_at ON offers (expires_at);

CREATE INDEX ix_offers_owner_id ON offers (owner_id);

CREATE INDEX ix_offers_created_at ON offers (created_at);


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

CREATE INDEX ix_evidence_expires_at ON evidence (expires_at);

CREATE INDEX ix_evidence_observation_key ON evidence (observation_key);

CREATE INDEX ix_evidence_created_at ON evidence (created_at);

CREATE INDEX ix_evidence_offer_id ON evidence (offer_id);

CREATE INDEX ix_evidence_artifact_hash ON evidence (artifact_hash);

CREATE INDEX ix_evidence_owner_id ON evidence (owner_id);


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

CREATE INDEX ix_hypotheses_offer_id ON hypotheses (offer_id);

CREATE INDEX ix_hypotheses_owner_id ON hypotheses (owner_id);

CREATE INDEX ix_hypotheses_created_at ON hypotheses (created_at);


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

CREATE INDEX ix_scores_offer_id ON scores (offer_id);

CREATE INDEX ix_scores_owner_id ON scores (owner_id);

CREATE INDEX ix_scores_created_at ON scores (created_at);

CREATE INDEX ix_scores_expires_at ON scores (expires_at);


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

CREATE INDEX ix_decisions_owner_id ON decisions (owner_id);

CREATE INDEX ix_decisions_score_id ON decisions (score_id);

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

CREATE INDEX ix_evidence_reviews_created_at ON evidence_reviews (created_at);

CREATE INDEX ix_evidence_reviews_owner_id ON evidence_reviews (owner_id);

CREATE INDEX ix_evidence_reviews_expires_at ON evidence_reviews (expires_at);

CREATE INDEX ix_evidence_reviews_evidence_id ON evidence_reviews (evidence_id);