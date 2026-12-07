-- PostgreSQL is the publication boundary; only READY scan runs have a snapshot.
CREATE TABLE scan_jobs (
 id uuid PRIMARY KEY, status varchar(16) NOT NULL CHECK(status IN ('QUEUED','RUNNING','READY','FAILED')),
 created_at timestamptz NOT NULL DEFAULT now(), started_at timestamptz, completed_at timestamptz,
 failure_code varchar(80), snapshot_id varchar(64)
);
CREATE TABLE published_snapshots (
 run_id uuid PRIMARY KEY REFERENCES scan_jobs(id), snapshot_id varchar(64) NOT NULL,
 scanner_version varchar(128) NOT NULL, published_at timestamptz NOT NULL DEFAULT now(),
 payload jsonb NOT NULL CHECK(jsonb_typeof(payload)='object')
);
CREATE INDEX idx_snapshot_publication ON published_snapshots(published_at DESC,run_id DESC);
CREATE INDEX idx_snapshot_fingerprint ON published_snapshots(snapshot_id);
CREATE TABLE audit_events (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, event_time timestamptz NOT NULL DEFAULT now(),
 actor varchar(512) NOT NULL, action varchar(80) NOT NULL, outcome varchar(16) NOT NULL
);
