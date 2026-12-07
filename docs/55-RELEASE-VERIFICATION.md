# Engineering Atlas · V6–V10 verification record

**6 December 2026 · Local integration build. Enterprise release remains pending.**

Open [the workspace](http://127.0.0.1:8766/workspace) on the development computer. The launcher uses the existing project and local tool directories. For another machine, extract the source archive, follow V5-RUNBOOK.md, rebuild the React workspace as documented in chapter 52 and start the sample demo. The ZIP includes the compiled workspace bundle. Application source remains under atlas-v5 to preserve established imports and tooling.

## Release decisions

| Milestone | What ran | What is still required |
|---|---|---|
| V6 | Bounded graph retrieval, bilingual suggestions, model request construction, citation validation and fallback. Controlled English and Korean model responses. | Approved endpoint, metadata disclosure review and independent bilingual quality evaluation on authorized journeys. |
| V7 | Typed call-site examples for Java, Python and TypeScript. SQL and code lineage, manifest dependencies and bidirectional impact tested on synthetic examples. | Broader semantic coverage, independent precision and recall measurements, schema identity, column-level lineage and enterprise service mappings. |
| V8 | React workspace, seven perspectives, evidence links, source and illustrative playback. Desktop and mobile headless Chrome checks passed. | Usability, assistive technology, large-graph rendering and stakeholder acceptance. Real ownership and business KPIs require approved data sources. |
| V9 | Datadog request construction, revision matching, redaction, missing parents, cycles, asynchronous events and error handling tested with controlled responses. | Live Datadog site and credentials, deployment feed, production sampling review, known QA traces and an additional production provider if required. |
| V10 | Protected local HTTPS reader, signed token checks, scope intersection, denial after revocation, overload bounds, single-writer leases, health reporting and Linux service templates. | Corporate interactive SSO gateway and Git entitlement feed, managed deployment, distributed scheduling and failover, database runtime, penetration testing, security review and rollout. |

## Evidence

- Main Python regression run on the updated code ran 99 tests in 107.432 seconds. 98 passed. Windows could not create a file symlink for one test. The additional protected-workspace integration test passed separately. Across both runs 99 passed, one skipped. An earlier incremental test reported two parsed files instead of one. Its isolated and full reruns passed. The transient cause was not established. The malformed Python typed-call test fixture was corrected and retested.
- The protected integration used real loopback TLS, a temporary client certificate, signed RSA claims and synthetic repositories. Outbound model and trace traffic was intercepted in the test process. A denied repository was excluded from trace queries. Revoking policy during the model response returned HTTP 403 with an empty body. The next snapshot was denied.
- HTTP 200 verified for /, /workspace, /settings/sources, /sign-in and /snapshot. The sample has five repositories, 34 nodes, 38 edges, four candidate journeys and three candidate service links. Four repositories were indexed. The Rust example intentionally reports partial analysis. A disposable demo detected an added repository, a changed route and removal without a manual scan.
- TypeScript checks, workspace bundling and the existing React production build passed. Two isolated DOM test suites exercised all perspective options, explanations, citations, graph direction, playback controls, settings and stale-data withdrawal. A separate isolated headless Chrome run verified Korean explanations, stepping, reduced motion and document width at 1440 and 390 pixels. Tests use playwright-core 1.55.0 with CHROMIUM_PATH pointing to approved Chrome, or jsdom 26.1.0 for the DOM suites.
- Docker Desktop's Linux API returned HTTP 500. A previous Compose configuration check and Java packaging checks do not establish a running enterprise service. The PostgreSQL and Neo4j smoke test and internal deployment were not run.

## Scale check

Each generated repository contains one short Python file and a linear outgoing call. The test runs the scanner twice and queries downstream impact. It verifies file reuse, stable graph versions and a limit of eight impact hops.

| Repositories | Nodes | Initial seconds | Repeat seconds | Impact seconds |
|---:|---:|---:|---:|---:|
| 50 | 250 | 0.051 | 0.049 | <0.001 |
| 500 | 2,500 | 0.277 | 0.215 | 0.002 |
| 5,000 | 25,000 | 2.539 | 2.046 | 0.042 |

One local run excludes network delivery, real repositories, JVM and Node startup, concurrent users, full UI rendering and external model latency. No production throughput guarantee follows from it.

## Reproduction

From the extracted source root, install the approved dependencies, set PYTHONPATH to include the root for direct scripts, and start the sample demo for interface tests. The regression suite uses temporary credentials and loopback servers. Run the scale and browser tests separately from timing-sensitive suites.

```text
python -m unittest discover -s tests -p "test_*.py" -v
python tests/scale_release.py
python tests/v53_onboarding.py
node tests/workspace-ui.cjs
node tests/v53-ui.cjs
node tests/workspace-browser.cjs
python -m v5.operations .state/v5-demo.sqlite
```

Chapters 50–54 cover each phase, its scope, operational switches and negative tests. Retain the original V5 ZIP independently. Its SHA-256 is 8B931F193622D7A2E972387ABEDFDAA27657CAE1322167AA03425A64B674B879. The updated archive has its own per-file manifest. Keep all private keys, live credentials, scan state, customer records and production logs outside both archives.
