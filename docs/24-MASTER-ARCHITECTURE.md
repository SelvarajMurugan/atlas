# Engineering Atlas V5 — master architecture and reconstruction baseline

**Status:** approved target; V5 is a bounded implementation milestone. **Owner:** engineering platform team. **Scope:** any authorised Git organisation, Samsung Account first; all 18 approved requirements. Read with 25–36 and historical designs 00–23 (retained unchanged). Where they conflict this master and implementation ledger take precedence. Preserve V4 contract/API compatibility. No real API execution, customer records or credentials in source, logs, reports, or demos.

## Product model
The common model is provider-neutral: tenant → installation → repository identity → version → artifact → entity → relationship → journey candidate. User functionality is a discovery entry, not a hardcoded key. An endpoint, data store, topic, task or external caller can also be an entry. One graph feeds service architecture, sequences, reverse callers, change impact, contract views and audience-specific explanations. Static possibility, candidate inference and runtime observations are separate; an observed span does not prove an unobserved branch. The product should not require manual API, repo or diagram maintenance. Initial corporate approval and identity/permission configuration are prerequisites.

```mermaid
flowchart TD
  G[Git providers] --> I[Inventory and acquisition]
  W[Signed events] --> Q[Durable reconcile queue]
  T[Periodic reconciliation] --> Q
  Q --> I
  I --> D[Detection + adapter registry]
  D --> C[Evidence-bearing normalized facts]
  C --> R[Relationship and journey resolver]
  A[Approved LLM adapter] --> R
  R --> S[Immutable staged snapshot]
  O[Telemetry providers] --> S
  S --> P[Atomic publication + ACL]
  P --> UI[Role-adaptive animation and search]
```

## Boundaries and ADRs
- ADR-01 provider interfaces, stable provider repository IDs (not name alone), tenant-scoped keys. Default branch is policy, future branches explicit. No execution of checked-out applications, package scripts or build scripts.
- ADR-02 deterministic facts before LLM; ambiguity visible; unsupported detected rather than dropped. No claim of universal perfect analysis.
- ADR-03 V5 sidecar Python reference engine and SQLite transactional pilot state (standard library, single process). Existing Java Spring Boot + React + PostgreSQL + Neo4j retained; the production migration is in 30 and 36. Keep restricted metadata separate from demo databases until authorization gates pass.
- ADR-04 reconcile against authoritative complete inventory, not webhook payload mutations. No delete on partial inventory. Purge revoked active data; stale private publication denied. Bounded retry, schedule fallback. Events are dirty signals, not proof of current access.
- ADR-05 model output is untrusted; only permitted evidence IDs; no model-generated graph edges promoted as facts. Default offline. Separate presentation role from authorization.
- ADR-06 synthetic local application is loopback-only, never mount real source into demo. Live Git and AI adapters require internal approved configuration. No Datadog live credentials included.

## Target deployment
Internal TLS ingress → SSO/RBAC gateway → Spring Boot query API → PostgreSQL inventory/jobs/version manifest; Neo4j version-scoped nodes and relationships; per-tenant search index. Worker pool uses read-only installation credentials, isolated parser runtime and bounded ephemeral source buffers. Separate webhook ingress validates HMAC and installation, inserts durable event, returns quickly. Workers process jobs with lease, backoff, dead letter, rate budgets, audit and explicit scan coverage. Model traffic only via allowlisted internal AI gateway with policy and token limits. Telemetry adapters read only sanitized span metadata. All components emit metrics without source or credentials. Backups encrypted, restore verified; no cross-tenant reuse of private parser results.

## Publication and failure invariants
A complete inventory plus per-repo acquisition yields a snapshot. Incomplete inventory fails closed for restricted reads; per-repository failures show unavailable status, never stale facts as current. Source version and file hash identify evidence. Authoritative removal drops active facts and dependent edges; physical retention/cache cleanup is governed by data policy. No partial state becomes current on crash. Graph, contracts and UI must share a published version. Full enterprise rollout requires integration build, permission revocation and workload tests, not just synthetic tests.

## Baseline and reconstructability
V4 archive remains unchanged; V5 adds `v5/`, tests, docs and demo fixtures. See 36 for source restoration commands, pinned baseline and reproducibility limits. A documentation archive can recreate the design; the companion source archive is required for exact implementation. Do not infer implementation status from target diagrams.
