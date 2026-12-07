# V5 scope audit and V6 hold

## Decision

The local V5 reference demo can be validated against the V5 acceptance criteria. It cannot be described as fulfilling the original organization-wide production scope. The approved requirements and the repository's V5 acceptance criteria are distinct. The [requirements traceability](25-REQUIREMENTS-TRACEABILITY.md) document lists production gates in its fourth column. This review keeps those gates visible and does not start additional V6 feature work.

The existing simulated Source Connections, anonymous public lookup, and source hierarchy are retained. The previous V6.1 label described the simulated onboarding increment. The original roadmap describes V6 as approved live AI and evaluation. An approved version plan should resolve the label before further phase work.

## Approved-scope check

| Requirement | Local behavior and evidence | Remaining acceptance or dependency |
|---|---|---|
| R01 Corporate-approved LLM | Opt-in approved HTTPS adapter exists and is mock-tested. The browser uses deterministic summaries, and restricted GitHub mode keeps explanations local. | Approved gateway and service identity, authorized retrieval, English and Korean evaluation, egress review, live test. |
| R02 Organization and stack independence | Provider/analyzer contracts, local and GitHub adapters, generic sample journeys, and different source scopes in the UI. | Additional Git provider adapters, tenant identity and isolation, measured real stack coverage. |
| R03 Automatic language and framework detection | Fixture tests exercise Java/Spring Boot, TypeScript/React, Python/FastAPI/Flask, and unsupported Rust coverage. | Framework versions and enterprise repository coverage require representative approved fixtures. |
| R04 Automatic new repositories | Scheduled local reconciliation discovers edits, additions, and removals. GitHub installation scope and revocation are mock-tested. | Live signed-in installation, approved repository grants, real installation adding and removing a repository. |
| R05 Event-driven and scheduled incremental scanning | Signed webhook bridge, deduplicated durable dirty events, scheduled loop, and content-hash parse reuse. | Approved webhook receiver and runtime supervision, retry and scale validation. Inventory/source acquisition is not incrementally fetched in all adapters. |
| R06 No routine manual maintenance | Supported local inventories and derived relationships update when the sample source changes. | Managed organization connection, authorization, monitored publishing, and production operations. Initial administrator approval is an intentional prerequisite. |
| R07 Candidate business discovery | UI routes, HTTP endpoints, and supported events can become candidate journeys. | Semantic grouping, terminology, and service-owner and role-based evaluation. |
| R08 Multidirectional and multidimensional graph | Incoming and outgoing exploration, typed relationships, source and candidate status. | Data, security, tests, ownership, configuration, and runtime dimensions are incomplete at organization scale. |
| R09 Animated incoming and outgoing | Local graph direction, play, pause, step, reset, and reduced motion. | Broader enterprise dataset, accessibility and performance validation. |
| R10 Request, response, error and async animation | Sign In explorer retains its generated sample sequences and variants. Generic V5 graph animates relationship exploration. | Universal execution sequences require validated call order, branch and contract evidence, or approved runtime spans. |
| R11 Generated architecture and sequence diagrams | V5 derives a graph from scan data; V4 generates per-service architecture and Sign In sequence diagrams from bundled fixtures. | Generalized service and execution sequence generation for newly connected systems. |
| R12 Role-adaptive technical and business views | Engineering, PM/PO, Architect, Tech Lead, QA and Director views use role-appropriate evidence and coverage summaries. | Role usability studies, SSO profiles, and trusted ownership or impact signals. |
| R13 English and Korean | Role-specific deterministic summaries in both languages. | Corporate model and bilingual quality evaluation. |
| R14 Evidence and uncertainty | Source paths, revision and hash, line numbers, candidate classifications, and unsupported or unavailable status. | Calibrated precision and recall against reviewed enterprise source and runtime observations. |
| R15 Extensible Git and observability | Git provider contract and synthetic telemetry boundary. | Approved real observability adapter, service and release correlation, and further Git providers. |
| R16 Enterprise security and repository-level permissions | Mock GitHub App identity, read-only repository-scoped tokens, and revoked-data withdrawal. Local demo binds to loopback and keeps restricted data out. Repository projection has test coverage. | Enterprise SSO, independent per-viewer grants across every result type, audited revocation, data isolation, and security review. |
| R17 Unsupported or missing information | Unsupported and failed file status, coverage labels, missing evidence, and unavailable graph state. | Operational support and representative failure testing in approved environments. |
| R18 V4 backward compatibility | Retained V4 code, local Sign In explorer, scanner, and regression suite. | Docker enterprise smoke test and production integration validation. |

## Local fixes in this audit

- Added distinct evidence-based bilingual perspective summaries for engineering, architecture, PM/PO, tech leads, QA, and directors. Repository selection is visually and programmatically exposed. An unavailable snapshot clears graph and playback state.
- The local provider prunes symlinks and Windows reparse points from discovery and file traversal. The secret-file and symlink checks are separate so an unavailable symlink privilege cannot bypass the secret-file assertion.
- Preserved the distinction between public discovery, indexed synthetic data, and restricted operator output. Real API execution and real private access remain outside the localhost views.

## Gate before further V6 work

Review the local results, approve any remaining reference-demo limitations, and agree which enterprise gates must pass before further production work. A live organizational pilot needs an approved GitHub installation, explicit sample repository scope, protected service credentials, and an approved enterprise runtime. The live AI and observability gates require their own authorized providers and evaluation. Keep the local demo running in synthetic mode while those checks remain pending.

## Verification record

- Restored the archive-pinned TypeScript 5.8.3 and compiled JavaAst and JavaFacts with JDK 21. Regenerated the V4 and V5 offline views from bundled sources. The regenerated and bundled V4 catalogues both contain five services, three HTTP hops, three REST contracts, and three field mappings.
- Ran 85 automated tests using the restored dependency. 84 passed. The file symlink test was skipped because this account lacks Windows symlink privileges. The separate secret-file test passed, and a native Windows junction check verified that top-level and nested directory junctions were excluded.
- Root, Sign In, snapshot, Settings, and simulated installation snapshot returned HTTP 200. The process listened on 127.0.0.1 only. A temporary synthetic repository was added, edited, and removed automatically in 1.9, 3.2, and 3.2 seconds in the measured run.
- Browser checks passed for incoming and outgoing views, graph playback and reduced motion, six distinct perspectives in each language, and public inventory with separate scope. V4 checks covered Sign In route hops, request/response/DTO contracts, local simulator, five service diagrams, success/failure/MFA and asynchronous sequences, source, search, dependencies, Kafka/data, semantics, and version baseline.
- Compose configuration validated with generated demo-only values. Docker Desktop's Linux engine returned HTTP 500. The Spring Boot, React, PostgreSQL and Neo4j smoke test remains blocked on that runtime. No live corporate data, model, or credentials were used.

See [local gap closure](46-V5-LOCAL-GAP-CLOSURE.md) for the subsequent Orders playback and event-relationship fixes.

Follow-up verification built and packaged the enterprise frontend and backend outside Docker. The running database integration remains unverified. See [local gap closure](46-V5-LOCAL-GAP-CLOSURE.md).
