# 04 | Knowledge graph design
## Model
Graph entities have stable IDs derived from logical repository/service + qualified symbol, scoped to snapshot; properties include type, display name, ownership, source and environment. File evidence is `(repoId, commitSha or content snapshot, path, startLine, endLine, sha256)`; multiple evidence references per relationship permitted. Runtime evidence separately stores service, operation, environment, version, sanitized trace ID and time; no request body or credentials.

| Entity | Key |
|---|---|
| Repository | provider/org/repo ID |
| Service | canonical identity + environment |
| UI component/action | repo + module + qualified name |
| Method/controller | repo + module + class + method signature |
| Endpoint/client | service + verb + normalized route |
| Database/table | logical database + schema + table |
| Kafka topic | cluster scope + topic |
| Journey/variant | business ID + version + scenario |
| Evidence | content hash + path + range |
| Observation | environment + trace/span ID + version |
| Team | corporate ownership ID |

Edges: STARTS_AT, BINDS, CALLS, HANDLED_BY, INVOKES, READS, WRITES, PUBLISHES, CONSUMES, RETURNS, GUARDED_BY, DEFINED_IN, SUPPORTED_BY, OBSERVED_IN, OWNED_BY. Each edge has source/target IDs, type, optional guard, order, evidence list, resolution and review status. A runtime observation does not overwrite static evidence. Missing config stays unresolved; inferred edges do not become facts without independent evidence.

## Target Neo4j example
```cypher
CREATE CONSTRAINT entity_key IF NOT EXISTS
FOR (n:Entity) REQUIRE (n.snapshotId, n.entityId) IS UNIQUE;
CREATE INDEX entity_name IF NOT EXISTS FOR (n:Entity) ON (n.name);
```
Use bounded traversals over a single authorized snapshot; reverse traversal from changed component to journey roots for candidate impact. Never return intermediate restricted nodes or infer counts for forbidden repositories. For Kafka consumer scope, require cluster/config evidence; topic-only matching can be ambiguous.

## PostgreSQL target metadata
`organization(id, provider, external_id, access_epoch)`; `repository(id, org_id, external_id, canonical_name, archived)`; `snapshot(id, status, manifest_hash, created_at)`; `snapshot_repo(snapshot_id, repo_id, commit_sha, scanner_version)`; `scan_job(id, dedupe_key, state, lease_until, error_code)`; `evidence(id, snapshot_id, repo_id, path, line_start, line_end, content_hash)`; `journey(id, owner_id, root_entity_id)`; `journey_version(id, journey_id, snapshot_id, scenario_json)`; `review(id, journey_version, reviewer_id, state)`; `runtime_observation(id, environment, version, sanitized_json)`; `access_policy(principal_id, repo_id, privilege, epoch)`; `audit_event(id, action, actor_id, result, timestamp)`. Foreign keys, unique idempotency keys and timestamp indexes; retention policies approved internally.

## Publication and lifecycle
Stage immutable candidate snapshot, verify all endpoints exist and evidence permissions, write graph and metadata, switch current pointer only once both stores report ready. Crash recovery reconciles staging states; old snapshot remains available until retention/policy permits removal. ACL revocation overrides snapshot retention. Manual annotations have their own version; changes to supporting evidence flag review stale. POC uses JSON snapshot and hash-based cache rather than deployed databases, preserving entity/edge/evidence contract.
