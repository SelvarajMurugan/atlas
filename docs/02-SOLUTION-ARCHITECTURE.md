# 02 | Solution architecture
## Logical architecture (target)
```mermaid
flowchart TD
 Git[GitHub App / authorised repos] --> Ingest[Ingestion and scan orchestrator]
 Config[Approved config and IaC] --> Ingest
 Ingest --> Workers[Isolated React and Java workers]
 Workers --> Resolver[Service identity and relationship resolver]
 Resolver --> Publish[Snapshot publisher]
 DD[Datadog read-only observations] --> Correlator[Trace sanitizer and matcher]
 Correlator --> Publish
 Publish --> Graph[(Neo4j)]
 Publish --> Meta[(PostgreSQL)]
 Graph --> API[Spring Boot APIs]
 Meta --> API
 API --> UI[React / TypeScript Atlas]
 API --> AI[Policy controlled AI gateway]
 SSO[Corporate SSO / ACL] --> API
```

## Components and interfaces
Git connector inventories installations and commits, fetches approved files into isolated workspaces; no submodule recursion until approved. Orchestrator leases idempotent jobs, retries with bounded backoff, queues affected repositories, reports progress. Workers implement `analyze(snapshot, files, context) -> entities, edges, evidence, diagnostics`. Resolver accepts normalized symbols and approved routing config; returns explicit resolution states. Journey engine projects scenario-specific paths from graph. Publisher validates references, stages graph + metadata, marks snapshot ready only after both stores are consistent. Runtime adapter imports only approved span fields. API performs access filtering at every hop; AI gateway cannot broaden access.

## Decisions and tradeoffs
| ADR | Decision | Reason / alternative |
|---|---|---|
| 001 | Modular Spring Boot service, isolated workers | Lower initial ops cost than per-analyzer services |
| 002 | Neo4j + PostgreSQL | Graph traversal + relational consistency; alternative PostgreSQL only for small pilot |
| 003 | Deterministic parser primary, AI advisory | Reproducibility and evidence; no LLM-only graph creation |
| 004 | GitHub App, not personal PAT | Installation-scoped read access, rotation |
| 005 | Commit-pinned snapshots | Reproducible evidence and coherent version |
| 006 | Static and runtime independently labelled | Observed trace does not prove all paths |
| 007 | UI queries graph projections | No hardcoded functional topology |

## Deployment topology
Corporate ingress -> SSO -> Atlas UI/API; private worker network -> approved Git egress; protected data stores; separate approved egress to Datadog and AI gateway. Keep worker credentials short-lived; isolate ephemeral checkout volumes. Scale workers independently; API replicas stateless. Metrics: scan duration, errors, stale repositories, queue lag, graph publication failures, auth denials, runtime mapping rates and AI groundedness. Back up metadata and graph snapshots together; restore to a validated published generation.

## POC implementation decision (documented before coding)
A dependency-free local Python scanner/server and browser HTML/CSS/JS viewer are used as an executable vertical slice when enterprise build toolchains and infrastructure are not available. Sample source is React/Redux-style TypeScript and Java Spring-style code. This is a **pragmatic deviation**, not a replacement for the approved target stack. No claim of AST-complete analysis, Neo4j/PostgreSQL persistence, live GitHub App, live Datadog, SSO or live LLM. Local scanner data contracts and evidence design are portable to target modules; integration ports/config are documented, not fake integrations. Offline UI reads scanner-generated data and can be served locally for rescan. Enterprise implementation moves to JavaParser/TypeScript Compiler API, Spring Boot, React Flow, Neo4j and PostgreSQL after pilot validation.
