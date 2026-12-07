# V5 local gap closure and enterprise acceptance

This update follows the [V5 scope audit](45-V5-SCOPE-AUDIT-AND-V6-HOLD.md). It closes local coverage gaps while keeping the production claims and access boundaries in that audit.

| Scope gap | Fix and local behavior | Remaining enterprise acceptance |
|---|---|---|
| R08 asynchronous relationship discovery | Atlas recognizes literal topic sends on a Java KafkaTemplate field and literal Kafka listener annotations. A unique cross-repository match becomes a directed candidate event-delivery edge with publisher and consumer file evidence. Duplicate consumers suppress the candidate and report ambiguity. | Confirm broker identity, routing, consumer groups and delivery with approved configuration and telemetry. Matching topic names alone does not establish delivery. |
| R10 execution playback beyond Sign In | Repository Intelligence adds ordered synthetic Orders phases for request, response, failure and asynchronous work, with manual stepping, reset, play/pause and reduced motion. The existing Sign In sequences and the generic graph remain available. | Replay an approved trace with known versions and verify duration, parent/child causality, branch outcomes, asynchronous propagation and access controls. |
| R11 sequence provenance | Orders replay is available only when every referenced fixture file is in the indexed scope and still matches the bundled source hash. Missing references or changed files withdraw affected scenarios. Indexed graph traversal does not invent return values, errors, or execution order. | Derive and validate generalized sequences from authorized source, runtime spans and service contracts. |
| R17 malformed or incomplete source | Malformed URL literals in Python are recorded as unresolved while other source facts from the file remain available. | Measure partial coverage and analyzer error rates on approved enterprise examples. |

## Local demonstration

In Repository Intelligence, scroll to **Execution scenarios**. Use **Successful order**, **Downstream error**, or **Asynchronous handoff** to explore the sample phase table. Use the existing **Motion → Reduce** preference for single-step playback. File anchors establish that the selected snapshot matches the example's source baseline. They do not prove the example error, acknowledgement, or queue was observed. The bundled success, error and async scenarios are illustrative and perform no requests. The anonymous public inventory contains no indexed source or playback.

## Remaining authorization and runtime gates

| Gate | What must be available and tested |
|---|---|
| Live GitHub | An approved GitHub App installation and named pilot repositories. Verify installation identity, repository scope, onboarding and revocation against real provider responses with server-managed credentials. |
| Individual repository permissions | An enterprise identity provider and distinct test users with known repo grants. Test permission changes and isolation in browse, search, diagrams, exports and AI. |
| Corporate AI | Approved gateway and service identity, authorized projection, policy-reviewed data egress, and representative English/Korean and evidence evaluations. |
| Runtime and generalized execution | An approved test telemetry source, deployment-to-repository mapping, and known traces covering success, errors, and async delivery. |
| Enterprise stack | A working Linux-container engine or approved environment for Spring Boot, React, PostgreSQL and Neo4j. Docker Desktop returned HTTP 500 at the V5 audit. |

No corporate credentials or live data were used for these fixes. The product remains a local reference with public metadata lookup. The [phase documentation guide](40-PHASE-DOCUMENTATION.md) governs further changes.

## Verification record

- The Python regression suite ran 89 tests. 88 passed and the existing Windows file-symlink test was skipped because this account cannot create it. All four new tests passed, including literal Kafka evidence and ambiguity, restricted projection, changed-fixture withdrawal, and malformed URL recovery.
- Browser checks verified request, response, error and async phases, automatic advance, pause, manual next, reset, and reduced-motion stepping. The separate simulated installation displayed no out-of-scope replay. The retained Sign In view still displayed its three HTTP call hops. The offline exporter also included the validated bundled scenarios.
- The retained enterprise React frontend passed TypeScript checking and the Vite production build. The Spring Boot backend passed Maven verify and all four JUnit tests. A second build packaged the frontend and verified that the resulting archive contained the compiled React assets and retained V4 explorer. PostgreSQL and Neo4j startup and the running enterprise smoke test remain pending.
