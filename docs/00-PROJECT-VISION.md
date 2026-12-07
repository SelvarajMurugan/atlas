# 00 | Project vision
**Samsung Account Engineering Atlas • architecture baseline v1.0 • approved scope**

## Problem and audience
Knowledge of account functionality is spread across UI, BFF, service code, configuration, messaging and operational telemetry. Engineers must already know service names to find answers; documentation ages as commits land. Atlas makes business journeys the entry point. Frontend and backend engineers need source-level evidence; leads need dependencies and ownership; directors need a comprehensible system view.

## Product vision
A living, permission-aware technical knowledge graph derived from approved repositories and corroborated by observed runtime paths. An engineer starts at Sign In, sees the button, handler, client call, BFF controller and service, downstream controllers and methods, data interactions, Kafka publish/consume and the return to UI. Alternative branches and unresolved dependencies remain visible. A journey is a versioned projection of the graph, not a hand-authored animation.

## Approved decisions
GitHub organisation discovery covering all authorised repositories; read-only GitHub App; internal deployment; React/Redux and Java Spring/Servlet analysis; Sign In first; static and Datadog runtime evidence; corporate-approved AI; Neo4j/PostgreSQL; incremental indexing; premium interactive UI; repository-level access controls. All further journeys build on the same graph.

## Outcomes and measurable hypotheses
| Outcome | Baseline | Proposed pilot target |
|---|---|---|
| Find method and owner for a journey step | Measure timed tasks without Atlas | 50% reduction in median time |
| Understand a cross-team dependency | Manual lead-reviewed reference set | >=95% edge precision, >=90% recall within supported syntax |
| Knowledge freshness | Measure commit-to-publication | < 30 min p95 for ordinary pilot changes, after calibration |
| Trust | Audit published edges | 100% have evidence or explicit unresolved/inferred state |
| Access control | Negative tests with disjoint teams | Zero restricted disclosures in test suite |

Targets are hypotheses, not measured gains. Compare the same tasks and sample cohort before/after; report sample size and coverage exclusions.

## POC vs enterprise
POC demonstrates discovery on synthetic representative repositories, deterministic source analysis, evidence links, scenarios, trace replay and rescan. It is not a production identity implementation. Offline demo uses no internal credentials. Target enterprise modules and deployment require approved connectivity, actual frameworks, SSO, data policies, code access and validation. Scope does not include changing Samsung Account code, authentication logic or production customer databases.

## Principles
Source before inference; observed does not mean universal; every fact has provenance; no secrets/customer data; access control applies even to graph metadata; unsupported syntax is visible; no LLM required to use core discovery. Users can contest an edge without overwriting source evidence. Prioritise reliable graph extraction over visual polish, while maintaining director-ready UX.
