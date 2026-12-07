# V5 interface contracts and extension examples

## Provider / analyzer plugin contracts

`Repository(id, name, archived, branch, provider)` — ID unique within provider scope. GitHub key `github:<org>:<numeric repository id>`, stable across rename within installation. `Revision(repository, version, files, skipped, version_kind, unsupported)` — version kind `GIT_COMMIT` or local `CONTENT_DIGEST`; files dict safe relative path -> bounded bytes; no executable objects. For GitLab/Bitbucket, implement complete authoritative inventory, immutable revision fetch, verify provider identity and limits, then reuse Engine; never translate a partial page into authoritative inventory. Use separate state paths and installation identities. The local adapter models synthetic directories, not actual Git semantics.

`Registry.register('.ext', analyzer)` where analyzer takes decoded text and suffix and returns a list of normalized facts. Example fact: `{"kind":"ENDPOINT","label":"POST /orders","line":4,"verb":"POST","path":"/orders","owner":"create_order","status":"CANDIDATE"}`. Evidence is attached by the engine. Analyzer must not make network requests or execute source; version cache when extraction changes. Additional planned facts (topic publish, reads/writes, ownership, test coverage, configuration, security) use same envelope. IDs based on provider repo, kind, path, label, occurrence; changes can produce new IDs; do not rely on IDs surviving method rename. Resolve same-file handler ownership only if unique; cross-repo exact literal method/path candidates are unverified.

## Versioned snapshot

```json
{"mode":"SYNTHETIC","version":"<fingerprint>","repositories":[],"nodes":[],"edges":[],"journeys":[],"warnings":[],"stats":{"repositories":0,"parsed":0,"reused":0,"nodes":0,"edges":0,"journeys":0},"createdAt":0,"realApiExecution":false}
```

Node evidence includes `repoId`, `revision`, `versionKind`, `path`, `sha256`, `line`. Edge evidence is a list from its endpoints; structural edges may rely on inventory identity; candidate relationships need support from both endpoints. `project(snapshot, grants)` filters before traversal and explanations; global warnings are omitted to limit leakage. `traverse(view, root, direction, depth, limit)` uses BFS and returns `nodes`, `edges`, `frames` (EXPLORATION only). Direction is incoming/outgoing/both; depth 0–8, limit 1–500. UI uses a smaller bound. `ExplanationEngine.explain(view, ids, role, language)` accepts only permitted entity IDs, max 30; model receives labels/status only, output `answer` plus `citations` of known IDs; never modifies graph. `TelemetryProvider.observations()` returns sanitized observations; replay marks synthetic.

## Internal worker API migration

Proposed endpoint GET `/api/v2/graph?root=<id>&direction=both&depth=2&limit=100`, response scoped nodes/edges and exploration frames; 404 inaccessible root. GET `/api/v2/repositories` returns authorized repos with status and revision. GET `/api/v2/journeys` returns candidates and uncertainty. POST `/api/v2/assistant/query` accepts entity IDs, language, presentation role; principal from SSO token, not request body. Return answer mode, citations and version; no live API execution. Webhook POST accepts raw JSON, `X-Hub-Signature-256`, `X-GitHub-Delivery`, `X-GitHub-Event`; validate installation and persist dirty signal before 202. A worker reacquires authoritative inventory; never trust payload URLs. Use an internal ingress bridge for the provided CLI until this endpoint is implemented. The local demo has only GET `/` and `/snapshot`; no auth-sensitive or private routes.

## Production data model sketch

```sql
-- Illustrative migration contract, not applied to V4 database.
CREATE TABLE atlas_installation (tenant_id text, installation_id text, provider text NOT NULL, PRIMARY KEY(tenant_id,installation_id));
CREATE TABLE atlas_repository (tenant_id text, installation_id text, repo_id text, name text NOT NULL, active boolean NOT NULL, PRIMARY KEY(tenant_id,installation_id,repo_id));
CREATE TABLE atlas_delivery (tenant_id text, installation_id text, delivery_id text, received_at timestamptz NOT NULL, processed_at timestamptz, PRIMARY KEY(tenant_id,installation_id,delivery_id));
CREATE TABLE atlas_snapshot (tenant_id text, snapshot_id text, status text NOT NULL, created_at timestamptz NOT NULL, PRIMARY KEY(tenant_id,snapshot_id));
```

Production must add foreign keys, retention, tenant-scoped authorization, durable leases, metadata encryption, indexes and audited publication. Neo4j entity/edge IDs include tenant/snapshot and evidence references; never expose an unscoped query. Integration tests must simulate crash between graph stage and pointer update, concurrent deliveries, stale permissions and rollback. Treat this contract as design, not completed deployment.
