# Enterprise MVP implementation runbook

## Scope and interfaces
The application exposes a JSON contract rooted at `/api/v1`. All source and runtime data in the current runnable profile is synthetic. Request a new scan with an empty JSON object, use the returned UUID to poll for completion, and retrieve the published run. For consistency, component explanations and graph neighbor lookups use the same published run ID that supplied the source evidence.

| HTTP | Path | Implemented behavior |
|---|---|---|
| GET | `/status` | Mode, scan version, disabled live integration status |
| POST | `/scans` | Synthetic scan submit; 202; 409 on active scan |
| GET | `/scans/{id}` | Status QUEUED/RUNNING/READY/FAILED |
| GET | `/snapshots/latest` | Latest visible run or 404 |
| GET | `/snapshots/{run}` | Immutable published run by UUID |
| GET | `/repositories` | Inventory in latest authorized graph |
| GET | `/journeys` | Sign In catalogue for latest snapshot |
| GET | `/journeys/signin/graph` | Graph and scenario projections |
| GET | `/snapshots/{run}/neighbors?nodeId=...` | Neo4j graph query, validated known node |
| GET | `/search?q=...` | Bounded case-insensitive component search |
| GET | `/runtime/observations` | Synthetic replay (not live telemetry) |
| POST | `/assistant/query` | `{runId,nodeId}` component explanation, no LLM |
| GET | `/integrations/github/inventory` | Enterprise-only admin inventory, opt-in read-only metadata |

Snapshot response: `{runId: UUID, snapshot: {snapshotId,scannerVersion,dataMode,repos,nodes,edges,sources,variants,stats,delta,runtime,warnings,limitations}}`. Each node and edge has a repository/path/line range/source hash/optional verified clean worktree Git commit. The transitional resolver uses lexical ordering and configured simple guard outcomes; derived returns are not observed runtime spans. Duplicate matching routes remain unresolved. Unsupported patterns must be treated as incomplete, not proof of absence.

## Publication and persistence
PostgreSQL migrations create `scan_jobs`, `published_snapshots` and `audit_events`. Each scan run stages a separate Neo4j graph, validates referential integrity and atomically publishes SQL metadata and payload. The graph query is only accessible for a published run. A crash after graph stage may leave an orphan graph (not visible through the published API). Do not delete historical graph runs that still have SQL references. Implement an orphan cleanup worker, retention and backup/restore before multi-user operation.

## Security boundary
Local developer Compose binds application port to loopback, mounts fictional source read-only, uses an unprivileged application user, drops capabilities and exposes no database ports. The application network is not a substitute for corporate egress controls. Enterprise profile requires an HTTPS issuer, audience, static grant file and JWT verification. Snapshot ACL requires all constituent repo grants. Private source acquisition is deliberately disabled. No actual live traces or LLM source exchange occurs. See infra README.

## Acceptance sequence
- Stage 1: worker regressions, verified in authoring environment.
- Stage 2: approved mirrors, Maven build/JUnit, npm build/typecheck, container startup, migration, scan and smoke test; not run here.
- Stage 3: Playwright/Selenium E2E (scenario selection, zoom, next/back, automatic playback, inspector, evidence links, graph neighbors, accessibility), concurrent submit 409 and failed-scan publication rollback; not run here.
- Stage 4: verify JWT issuer/audience, expired tokens, missing grants, mixed repository denial, admin-only inventory, no caches/leaks and corporate penetration testing; not run here.
- Stage 5: authorize live GitHub metadata integration, compare inventory to organization installation, design real source acquisition and ACL sync. Validate Datadog and approved LLM interfaces separately.

## Known limitations
No complete semantic cross-file resolver, overload handling, general control-flow graph, dynamic dispatch, comprehensive Redux or servlet scanning, infrastructure discovery, deployed source matching, production distributed scan locking or real repository ACL sync. The frontend source compiles syntactically without dependencies; final TypeScript typecheck, React runtime interaction and dependency resolution are not verified. The Maven source has syntax checks, not a compiled/started Spring Boot application. Do not describe this release as deployed or production-ready.
