# 12 | Enterprise implementation roadmap
## Phases and exit criteria
| Phase | Deliverables | Gate |
|---|---|---|
| 0 | Design and synthetic POC | Demonstrate scanner-generated graph and actual change, document limitations |
| 1 | Corporate approvals, GitHub App, SSO, classification and approved environment | Read-only installation on approved repos, access matrix, security design signoff |
| 2 | Spring Boot modular core, TypeScript and Java AST workers, config adapters | Reference journey verified on limited real repositories; measured precision/recall |
| 3 | Neo4j/PostgreSQL immutable snapshot publication, React/TypeScript explorer | Snapshot consistency, permission-aware search and UI |
| 4 | Datadog adapter and trace propagation assessment | Sanitized observed traces mapped to deployed commit where possible |
| 5 | Incremental webhooks, reconciliation, AI gateway | Changed graph and ACL revocation tests; groundedness evaluation |
| 6 | Pilot rollout and governance | Lead-approved Sign In journey; security/load/backup restore acceptance |
| 7 | Expand to all authorised repositories and additional journeys | Coverage dashboard, prioritised unsupported frameworks, adoption metrics |

## Planning assumptions
Indicative 12-week initial pilot with lead, frontend engineer, two backend/code-intelligence engineers, shared SRE, QA and security. Timeline is not a commitment; re-estimate after repo count/size and parser coverage measurement. POC deliverable is a vertical slice, not completion of all enterprise phases.

## Required corporate inputs (not secrets in chat)
GitHub enterprise host, approved org and installation ID, vault-held App private key, repository entitlements; actual language/framework inventory; approved config/gateway metadata; corporate SSO group mapping; internal deployment namespace/container registry; approved Neo4j/PostgreSQL services; Datadog site and least-privilege application scope plus service naming and version mapping; approved AI provider and retention policy. All credentials provisioned inside corporate environment. Provide sanitized fixtures for parser extension where authorised.

## Prioritized backlog
P0 real parser adapters and source accuracy; P0 ACL and data classification; P0 graph publication consistency; P1 Datadog trace correlation; P1 incremental webhook and replay; P1 React Flow graph and accessible presentation; P1 approved LLM/RAG evaluation; P2 PR impact, architecture drift, incident intelligence, onboarding, Metricmind/PerfAgent integrations if approved.

## Operating model
Atlas product owner manages priorities; service and journey owners review snapshots; platform team owns scanner uptime, security and change pipeline; SRE owns instrumentation and trace metadata; security approves data controls. Weekly coverage/quality review, monthly stale journey and access audit, release rollback drill. Baseline discovery time and onboarding before rollout; report median time, verified coverage, freshness, unresolved edges, adoption and accuracy with sample sizes.
