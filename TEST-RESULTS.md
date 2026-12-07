# Engineering Atlas V4.0 — Acceptance & test results

## Executed tests
- 51/51 Python automated tests passed: 15 legacy AST worker tests, 16 V3 GitHub pilot/mock integration tests, 20 new V4 tests. `test-results/v4-regression.log` contains execution output.
- 14/14 offline browser acceptance checks passed using Chromium via Playwright: complete UI route chain, API contracts and DTO types, OpenAPI export, synthetic simulation, search, evidence inspector, five service workspaces, DB/Kafka and semantics, field transformation, sequence playback and failure/MFA exclusions, async audit workspace, version/source view, narrow viewport, no page errors or HTTP(S) requests. `test-results/v4-browser.log` contains execution output. File navigation was blocked by administrator policy in the test environment; the browser rendered the exact self-contained HTML contents via Playwright `set_content`. No live API was called.
- Baseline synthetic graph remains unchanged: 5 repositories, 15 base source files, 22 nodes, 20 relationships and four static execution variants. V4 adds 6 supplemental fixture files, 1 UI route, 3 HTTP hops, 2 declared gateway rules, 3 REST operations (1 ingested OpenAPI, 2 generated candidates), 5 service projections, 3 field mapping candidates, 17 bounded semantic call records, 1 Servlet candidate and 3 Redux facts. No Samsung production numbers or execution traces.
- Source mutation of a fixture OpenAPI file triggered a new V4 version and a required-field review signal. Source mutation introducing a service call updated the service graph projection. Ambiguous gateway routes, dynamic UI routes and unresolved overloads were not silently treated as unique. Evidence line/hash test passed. Real API execution flag remains false.

## Acceptance scope by requested enhancement
| # | Capability | Demonstrated / boundary |
|---|---|---|
| 1 | UI router and navigation discovery | Literal JSX Route and navigation calls; dynamic path unresolved. |
| 2 | End-to-end API routing and gateway mapping | Three existing HTTP edges, exact declared gateway rule and alternate rewrite config; no real routing validation. |
| 3 | Swagger-style API explorer | Search, read-only request/response, DTO, source and export views. |
| 4 | OpenAPI ingestion and generation | Local 3.x JSON only; generated candidate contracts do not invent body/status; no YAML/ref dereferencing or full validator. |
| 5 | Dedicated service workspace | Five services, nine tabs, separate service scope. |
| 6 | Architecture diagrams | SVG generated from V3 graph and adjacency; supplementary candidates not promoted into graph. |
| 7 | API-level animated sequence diagrams | Play/step static projections with derived returns, branch variants; not live runtime. |
| 8 | DTO / field mapping | Typed source hints and explicit record-constructor mappings; no general dataflow or complete response field lineage. |
| 9 | Advanced Java/React semantic analysis | Bounded arity/literal overload and unique interface candidates, Servlet literal mapping, Redux patterns. Not full symbol binding or dependency injection resolution. |
| 10 | Database/Kafka explorer | Metadata relationships from V3 graph; no DB access. |
| 11 | Reverse callers/dependencies | Adjacent upstream/downstream links. Transitive dependency expansion is not implemented. |
| 12 | Source evidence | Repository/path/line/hash; source inspector; V4 fixtures have no commit SHA. |
| 13 | API contract version/change detection | Hash and basic required/removed field/status signals; V4 prior snapshot required. Not full compatibility analysis. |
| 14 | Mock API simulation | Local deterministic BFF examples only, no API execution. |

## Enterprise integration gates (not executed)
Maven, Docker and the running database services are not installed in this environment. The React and Spring Boot dependency builds, Docker startup, PostgreSQL/Neo4j persistence, full REST smoke suite, corporate SSO and repository ACL checks remain pending. V4 is an additive static page and enriched JSON publication; V4 catalogue facts are not independently persisted into Neo4j. Actual Samsung GitHub source scanning remains an isolated V3 pilot requiring approvals. Live Datadog and corporate LLM are not connected. The project is a tested synthetic implementation, not a production rollout. No real API execution path has been added.
# v3 verification addendum

- GitHub pilot: 16/16 passed (mock HTTP transport and local AST/JWT checks).
- Existing AST worker: 15/15 passed after adding literal class-level Spring route support.
- Total: 31 executed tests passed. See `test-results/github-pilot-tests.log`, `test-results/worker-tests-v3.log`.
- Real GitHub, complete enterprise build, live Datadog and corporate AI not verified. The new pilot only writes restricted metadata and candidates, not a production graph.

---

# Enterprise MVP 2.0 — verification report

## Executed and passed
- JDK 21 native Java analyzer compiled with `javac` and parsed all Java synthetic fixtures without application compilation or execution.
- TypeScript 5.8.3 Compiler API ran on synthetic React/TypeScript fixtures. Source files are not executed.
- 15/15 Python regression tests passed (`test-results/worker-tests.log`). These tests exercise the new AST workers, resolver, evidence hashes and line ranges, precise fixture relationship comparison, four journey variants, ambiguous routes, persistent cache across process invocations, source-change/revert, syntax rejection and Unicode offsets.
- Baseline: 5 repos, 15 files, 22 nodes, 20 edges, 0 unresolved warnings; success/failure/MFA/async step counts 33/23/23/6. Compared to the agreed fixture ground truth, all 20 relationships matched exactly. This is a controlled fixture result, not a general analyzer accuracy estimate.
- Policy addition: 23 nodes, 21 edges, 2 files parsed, 14 reused; revert restored original graph and fingerprint.
- Java syntax parse of backend and test files passed (`test-results/java-syntax.log`). This does not resolve Spring or Neo4j dependency types or compile the backend.
- TypeScript syntax/transpilation of frontend source files passed (`test-results/ts-syntax.log`). This does not resolve React dependencies, perform full type-checking or launch the frontend.

## Not executed / blockers
Maven and Docker were unavailable, no Spring/React dependencies or PostgreSQL/Neo4j servers were installed, and network DNS resolution for dependency registries failed. Consequently:
- Maven verify / Spring JUnit tests: **not run**.
- npm install / full `tsc --noEmit` / Vite production build: **not run**.
- Docker image and Compose startup, Spring Boot API, PostgreSQL migration/publication, Neo4j persistence/query: **not run**.
- New React UI browser E2E: **not run**. The standalone offline preview uses the prior HTML viewer with newly generated AST data, not React.
- Real GitHub App inventory, Datadog and corporate-approved LLM integration, SSO/RBAC runtime/security tests: **not run**; no internal credentials or approval supplied.

`tests/smoke.py` is a provided integration verification script for a running local stack, not an executed result. Treat source code for these features as an implementation candidate pending integration verification, not production-certified software.
