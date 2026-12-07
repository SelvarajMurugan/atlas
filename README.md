# Samsung Account Engineering Atlas — V4.0

## Samsung Account sign-in reference

Open http://127.0.0.1:8766/samsung-account after starting the local demo. Enterprise acceptance is pending. Earlier reports below preserve the original decisions and results.

- [Samsung Account sign-in walkthrough and QA checklist](docs/58-SAMSUNG-ACCOUNT-SIGN-IN.md)


## Start with the organization and journey map

Open http://127.0.0.1:8766/workspace#journeys after starting the local demo. Enterprise acceptance is pending. Earlier reports below preserve the original decisions and results.

- [Start with a journey](docs/56-START-WITH-A-JOURNEY.md)
- [Stage status and operational evidence](docs/57-STAGE-STATUS-AND-OPERATIONS.md)


## Current V6–V10 implementation and verification

Open http://127.0.0.1:8766/workspace after starting the local demo. Enterprise acceptance is pending. Earlier reports below preserve the original decisions and results.

- [50 V6 GRAPH RAG](docs/50-V6-GRAPH-RAG.md)
- [51 V7 SEMANTIC IMPACT](docs/51-V7-SEMANTIC-IMPACT.md)
- [52 V8 REACT WORKSPACE](docs/52-V8-REACT-WORKSPACE.md)
- [53 V9 RUNTIME INTELLIGENCE](docs/53-V9-RUNTIME-INTELLIGENCE.md)
- [54 V10 SECURITY AND DEPLOYMENT](docs/54-V10-SECURITY-AND-DEPLOYMENT.md)
- [55 RELEASE VERIFICATION](docs/55-RELEASE-VERIFICATION.md)


## V5.1–5.3 local release

- [Organization access and deployment](docs/47-V5.1-ACCESS-AND-OPERATIONS.md)
- [Architecture and candidate journeys](docs/48-V5.2-SOURCE-FLOWS.md)
- [Current verification and enterprise gates](docs/49-V5.3-RELEASE-ACCEPTANCE.md)

The original design and release reports below are historical. The current pilot remains local and enterprise sign-off is pending.

## Advanced Code, API & Service Intelligence

**Start here.** The original V3 enterprise stack, GitHub pilot and APIs are preserved. V4 adds a source-derived synthetic knowledge catalogue and an independent, premium browser explorer. All examples are fictional; no actual Samsung code, customer data or credentials were used. Real API execution is disabled; the simulator is a purely local canned demonstration. V4 is not a production-certified implementation.

### Run the offline demo (recommended first)

Open `demo/v4-offline.html` with Chrome or Edge. No server, dependencies, or network needed. Select Account Web to inspect the complete Sign In route chain; use the service sidebar to navigate to BFF, Identity, Token and Audit. Switch to **Routes & APIs**, **Architecture**, **Sequence**, **Data & Kafka**, **Dependencies**, **Semantics**, **Source** or **Changes**. The contract tabs include Request, Response, DTO types, Source and a local mock simulator. Only the BFF sign-in fixture has simulated responses. Candidate DTO shapes are not confirmed wire contracts. The page is a snapshot; it does not rescan source.

### Run the enterprise stack (integration build not verified here)

From the extracted project root, use Docker Desktop/Engine and approved dependency registries. If V3 is running on port 8080, run `docker compose down` in its original directory before starting V4. Do not delete database volumes.

PowerShell:

```powershell
Copy-Item .env.example .env
notepad .env
# set distinct strong local demo passwords, then save
docker compose up --build
```

Open http://127.0.0.1:8080 and click **Run first scan** (or **Rescan source**). The Spring scan worker now includes `--v4`, storing the enriched synthetic snapshot in the existing PostgreSQL publication payload; legacy nodes/edges still stage into Neo4j. Select **API & Service Intelligence V4** in the sidebar, or open http://127.0.0.1:8080/v4/index.html. The new page fetches only the same-origin `/api/v1/snapshots/latest` endpoint. After a new scan, use its **Refresh published scan** button. No V4 private publication or live authentication integration is enabled.

V4 is an additive HTML/CSS/JavaScript page shipped as Vite public assets alongside the retained React/TypeScript UI, not a new React implementation. No extra UI dependencies. V4 data projections use the existing graph plus separate supplementary AST facts; V4 facts are not yet stored as independently queryable Neo4j nodes. Existing `/api/v1` endpoints retain their fields; `snapshot.v4` is additive. Existing `snapshotId` identifies the base graph; `v4.versionId` includes supplemental source hashes and catalogue version. The V3 GitHub pilot is unchanged and separate from the synthetic UI. Maven, Docker and running databases were unavailable in the authoring environment; the integrated Docker build remains unverified.

### Regenerate the offline viewer from source (without Docker)

Prerequisites: Python 3.10+, JDK 21 recommended, Node.js 22, TypeScript package installed in `workers/typescript`. Use approved package registries. From the project root:

```bash
javac -d workers/java/classes workers/java/JavaAst.java workers/v4/JavaFacts.java
npm --prefix workers/typescript install --ignore-scripts
python workers/atlas_resolver.py --v4 --cache .state/parse-cache.json --output .state/v4.json
python demo/export_v4.py .state/v4.json demo/v4-offline.html
```

The V3 parser cache persists; V4 supplementary facts are reparsed each scan. `v4-fixtures/` is a separate source tree so V3 baseline regression inputs remain identical. Supplemental files appear as `atlas-v4/` in evidence; they are synthetic working-tree files with no commit SHA. They are not executed or imported.

### Demonstrate a contract change

1. Generate `.state/v4.json` using the preceding command. Copy it to `.state/before.json`.
2. Edit the synthetic `v4-fixtures/demo-account-bff/openapi.json`: add a `version` property of type `integer` and append `version` to the request schema's `required` array.
3. Re-run `python workers/atlas_resolver.py --v4 --cache .state/parse-cache.json --previous .state/before.json --output .state/v4.json` and regenerate the HTML. Select Account BFF → Changes. The new required field is flagged as a review signal. Restore the fixture after the demo.
4. For a service architecture change, use the retained `python demo/change_source.py apply` / `revert` commands and rescan. The V4 service architecture projection updates with the V3 graph. This is a static candidate model, not a runtime trace.

### Verification

```bash
python -m unittest discover -s tests -p 'test_*.py' -v
# optional browser checks (requires Python Playwright and a local Chromium executable)
python tests/browser_v4.py demo/v4-offline.html
```

`CHROMIUM_PATH` can override the browser executable. On Windows use `py` instead of `python` if needed. The test script loads the HTML contents because the authoring browser blocks file:// navigation. 51 automated tests (31 V3 + 20 V4) and 14 offline browser acceptance checks passed. See `TEST-RESULTS.md` and `test-results/v4-*.log`. The integrated Spring Boot/React/PostgreSQL/Neo4j build remains unverified.

### V4 design documents

- [API routing intelligence](docs/17-API-ROUTING-INTELLIGENCE.md)
- [OpenAPI and contract explorer](docs/18-OPENAPI-AND-CONTRACT-EXPLORER.md)
- [Service architecture explorer](docs/19-SERVICE-ARCHITECTURE-EXPLORER.md)
- [Dynamic sequence diagrams](docs/20-DYNAMIC-SEQUENCE-DIAGRAMS.md)
- [Data transformation lineage](docs/21-DATA-TRANSFORMATION-LINEAGE.md)
- [Advanced semantic analysis](docs/22-ADVANCED-SEMANTIC-ANALYSIS.md)
- [V4 acceptance and testing](docs/23-V4-ACCEPTANCE-AND-TESTING.md)

These seven were created before the V4 implementation. Earlier documents remain in the repository for context and the V3 runbook follows below.

---
# Samsung Account Engineering Atlas — GitHub pilot 3.0

**New in v3:** isolated read-only GitHub App inventory and commit-pinned source acquisition, metadata-only AST discovery, literal route candidate matching with explicit service mapping. See [GitHub pilot runbook](docs/15-GITHUB-REPOSITORY-PILOT.md) and [acceptance gates](docs/16-PILOT-ACCEPTANCE.md). The retained enterprise demo stack is synthetic-only; this new CLI is not wired to its APIs or database. No real Samsung repositories were accessed.

---

# Samsung Account Engineering Atlas — Enterprise MVP 2.0

**Deliverable status:** implementation source for the approved enterprise stack, plus a locally executed and regression-tested AST worker. The React/Spring Boot/PostgreSQL/Neo4j end-to-end stack has **not** been built or started in the authoring environment because Maven, Docker and external dependency access were unavailable. Do not represent this as production-ready. All repositories, paths and trace examples are synthetic.

## What changed from POC 1.0

| Area | Enterprise MVP source | Verification status |
|---|---|---|
| Web UI | React + TypeScript, Redux Toolkit, React Flow, Vite; playback, graph, source inspector, search, inventory and replay | TypeScript syntax/transpile passed; dependency build and browser E2E pending |
| API and orchestration | Spring Boot 3.5 / Java 21; versioned API, async single-worker jobs, publication and audit | Java syntax parse passed; Maven compilation and integration pending |
| Java discovery | Native JDK compiler Tree API, no execution of repository code | Compiled and executed; fixture tests passed |
| TypeScript discovery | TypeScript Compiler API, no evaluation of repository code | Executed; fixture tests passed |
| Relationship and journey resolution | Transitional Python worker, same fixture-compatible graph schema | 15 tests passed; cross-service symbol resolution remains bounded |
| Metadata | PostgreSQL + Flyway; immutable run ID, snapshots, status and audit | SQL and code supplied; running DB verification pending |
| Graph | Neo4j Java driver; versioned nodes and edges, neighbor query | Persistence/query code supplied; DB verification pending |
| Security | Synthetic demo profile; optional JWT issuer/audience verification, conservative repository grants, API no-store | Implementation and JUnit tests supplied; Maven/security integration tests pending |
| GitHub | Opt-in read-only GitHub App inventory with installation token and pagination | Source implemented; real installation not available; private source acquisition disabled |
| Datadog | Synthetic recorded waterfall, unchanged integration boundary | No live data or deployed-commit matching |
| Corporate AI | Deterministic component explanation API | No LLM call; provider/policy integration still pending |

The previous 13 design documents are retained in `docs/`; `13-ENTERPRISE-MVP-ADR.md` documents deviations, and `14-ENTERPRISE-MVP-RUNBOOK.md` documents actual interfaces and integration gates. Earlier docs describe intended architecture, not features already validated here.

## Architecture

```mermaid
flowchart LR
  UI[React + Redux + React Flow] --> API[Spring Boot APIs]
  API --> JOB[Scan job orchestrator]
  JOB --> W[Python transitional resolver]
  W --> JAVA[JDK Java AST]
  W --> TS[TypeScript AST]
  JAVA --> R[Read-only synthetic fixtures]
  TS --> R
  W --> C[Persistent content-hash parse cache]
  JOB --> N[Neo4j run-scoped graph]
  JOB --> P[PostgreSQL publication boundary]
  API --> P
  API --> N
  API -. opt-in metadata inventory .-> G[GitHub App]
```

A graph run is staged in Neo4j before a PostgreSQL transaction publishes the immutable snapshot. The latest published SQL row remains visible if a new scan fails. Orphan staged graphs after a crash need an operational cleanup job. No distributed transaction is assumed. Content fingerprints describe indexed source/configuration and commit state; run IDs distinguish repeated scans. Parse caching is persistent, but graphs are rebuilt as versioned publications, not incrementally patched.

## A. Run the complete developer stack (recommended)

Requirements: Docker Engine/Desktop with Compose v2, access to approved container/npm/Maven registries, and adequate RAM for Java, Node, PostgreSQL and Neo4j. This is a **local synthetic-only profile**. No Samsung secrets, accounts or infrastructure are required.

Extract the archive and open a terminal in `atlas-enterprise`. On Windows PowerShell:

```powershell
Copy-Item .env.example .env
notepad .env
```

On Linux/macOS:

```bash
cp .env.example .env
# Edit .env with unique local development passwords.
```

Set both local passwords to unique values (at least 16 random characters; avoid `$` or `/` for this developer profile). Never reuse corporate passwords. Then:

```bash
docker compose up --build
```

The Dockerfile builds the frontend, runs Maven `verify` (including JUnit tests), packages static assets in the Spring Boot JAR and compiles the Java analyzer. Docker Compose starts the two databases and the application. Once started, open **http://127.0.0.1:8080** and click **Run first scan**. Use the Journey, Repositories, Runtime and Governance tabs. The Neo4j neighbor action queries the persisted graph, not the browser data. The component explanation API is deterministic and explicitly not an AI model.

Run the integration smoke suite in a second terminal:

```bash
python tests/smoke.py
```

This is a provided test to run locally, not a passed test in the authoring environment. It exercises the REST API, job lifecycle, versioned graph, source references, Neo4j neighbors, SQL publication/history and cache reuse. If it passes, you can then test durability by restarting the stack with `docker compose restart atlas`, checking the latest published snapshot and repeating a scan.

### Live source-change exercise

With the app running, execute from a second terminal (only edits provided fixtures):

```bash
python demo/change_source.py apply
```

Click **Rescan source**. The expected graph changes from 22 to 23 nodes and 20 to 21 relationships; 2 files are parsed and 14 reused. Inspect `PolicyService.validate` and the source evidence in the Repositories/Journey tabs. Then restore:

```bash
python demo/change_source.py revert
```

Click **Rescan source** again. The original source fingerprint and topology should return. Stop the local stack using `docker compose down` (retains named volumes). Use `docker compose down -v` **only** if you intend to delete all local demo snapshots, caches and databases.

### Troubleshooting

- Registry/network restrictions: configure approved corporate mirrors for container images, Maven and npm. Generate and review lockfiles and SBOM in CI before enterprise use. No public registry access is assumed inside Samsung.
- A 404 on `/api/v1/snapshots/latest` before the first scan is expected. Run a scan; poll `/api/v1/scans/{id}`.
- If a scan fails, verify the worker path, read-only fixture permissions, Java 21, Node and installed TypeScript. Check application logs; error detail is not returned to users.
- Container Git may not trust a host-owned repository. Commit provenance is omitted if Git cannot verify a clean worktree. Do not globally disable Git safe-directory protections. Source evidence still contains a normalized UTF-8 content hash and line range.
- Do not load private repositories into this stack or enable live credentials in demo mode.

## B. Run only the verified AST worker (no Docker)

Requires Python 3.10+, JDK 21 and Node with TypeScript 5.8.3 installed. Use the package under `workers/typescript` (or an approved existing global TypeScript installation with `NODE_PATH` set). These commands are independent of Spring Boot and React.

```bash
javac -d workers/java/classes workers/java/JavaAst.java
npm --prefix workers/typescript install --ignore-scripts --no-audit --no-fund
python workers/atlas_resolver.py --cache .state/parse-cache.json --output .state/snapshot.json
python -m unittest discover -s tests -p test_worker.py -v
```

If using a global TypeScript compiler, set `NODE_PATH` to `npm root -g` (PowerShell: `$env:NODE_PATH = npm root -g`). A second invocation with `--previous .state/snapshot.json --cache .state/parse-cache.json --output .state/second.json` reuses parse records and reports a delta. `demo/ast-snapshot.json` is an actual baseline worker output. `demo/ast-offline-preview.html` is the original standalone POC viewer loaded with that output; it does not run the new React stack or rescan live.

## C. Run without Compose (development)

Provision local PostgreSQL and Neo4j using approved tooling. Set the `ATLAS_*` connection settings from `backend/src/main/resources/application.yml` in your shell; no credentials in source control. From the root, compile analyzers as above. In `backend`, run `mvn verify`, then `mvn spring-boot:run` with `ATLAS_ROOT` pointing to the project root. In `frontend`, run `npm install --ignore-scripts --no-audit --no-fund`, `npm run build`, and `npm run dev` (Vite proxy sends `/api` to port 8080). Maven and npm builds have not been executed in this environment; resolve any integration defects before promotion.

## Project layout

- `backend/` — Spring Boot API, scan job, PostgreSQL snapshot store, Neo4j store, access policy, GitHub inventory, Flyway migration and JUnit tests.
- `frontend/` — typed React/Redux UI, graph rendering, playback and evidence inspector.
- `workers/` — Java/TypeScript AST analyzers and bounded resolver with persistent cache.
- `sample-repositories/` — five representative fictional source trees (not compilable authentication applications).
- `demo/` — scenario definitions, synthetic trace, source-change scripts and generated baseline.
- `tests/` — verified offline tests and provided integration smoke script.
- `test-results/` — actual logs of executed tests.
- `infra/` — enterprise test configuration examples and security prerequisites.
- `docs/` — original design documents plus enterprise ADR and runbook.

## Production gates (not yet satisfied)

1. Build the complete stack in an approved environment; pass dependency scans, CI, Docker smoke, browser E2E and security tests.
2. Replace bounded resolver with signature-aware Java and TypeScript symbol resolution; support real Spring MVC/Servlet, shared wrappers, dynamic configs, Redux patterns, schema migrations and event metadata. No claim of whole-organization accuracy yet.
3. Implement approved GitHub private repository acquisition, pinned commit snapshots, durable inventory, webhooks, retry/rate limits, ACL synchronization/revocation and isolated workers. Current adapter only retrieves metadata.
4. Add runtime adapter with Datadog API scopes, sampling/retention coverage, sanitized span metadata, service aliases and deployed version/commit matching; keep asynchronous events separate. No customer fields, passwords, tokens or request bodies.
5. Add approved LLM gateway with retrieval filtering, citation validation, policy approval, secret management and prompt-injection defenses; no source sent to external models by default.
6. Implement complete SSO/PKCE, partial authorized graph projection, source redaction, audit coverage, retention, multiple scanner replicas, resilient jobs, backup/restore and approved internal Kubernetes manifests.

See `TEST-RESULTS.md` for what was actually run and what remains unverified.

## V5 autonomous foundation (new, additive)

Start with `V5-RUNBOOK.md` and `docs/START-HERE.md`. The existing V4 application and all original APIs remain unchanged. V5 is a standalone reference sidecar with generic provider/analyzer interfaces, autonomous reconciliation, durable SQLite state, cross-stack candidate graph, an optional approved LLM transport and synthetic role-adaptive viewer. Run `python -m v5.cli demo --state .state/v5-demo.sqlite --interval 3` (after preparing existing AST workers) and open port 8766. V4 continues on port 8080. Private GitHub results remain restricted CLI metadata. Full integrated enterprise stack, live corporate endpoints and generalized semantic/runtime coverage remain pending. See `V5-TEST-RESULTS.md` and `docs/37-V5-IMPLEMENTATION-LEDGER.md`.
