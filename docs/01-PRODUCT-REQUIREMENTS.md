# 01 | Product requirements
## Personas and core tasks
Engineer: find a functionality, step through a scenario, inspect controller/service/DB/Kafka code and open the exact commit. Lead: find ambiguous edges, annotate and review a snapshot, compare revisions. SRE: inspect sanitized trace waterfall and identify static/runtime mismatches. Admin: onboard approved organisation, manage access, start scans and investigate failures. Director: use presentation mode to understand scope and business value without reading source.

## Functional requirements
| ID | Requirement | Acceptance |
|---|---|---|
| FR-01 | Discover all repositories available to the approved GitHub App | Paginate, include archived status, show inaccessible/unsupported categories without leaking names |
| FR-02 | Classify modules and languages | React/TS and Java supported initially; classify configuration and unknowns |
| FR-03 | Extract UI routes/events/API calls and Java endpoints/method calls | Evidence points to exact file and lines; unsupported constructs generate warnings |
| FR-04 | Resolve cross-repo calls with service identity and HTTP method/path | No path-only false match; ambiguous results explicitly unresolved |
| FR-05 | Extract DB read/write, entity/table and Kafka producer/consumer | Separate async continuation from request-return chain |
| FR-06 | Generate Sign In variants | Success, invalid credential, MFA challenge, async path; show guard evidence |
| FR-07 | Render interactive graph and ordered execution | Inspect steps, replay, pause, zoom/filter, show return path and provenance |
| FR-08 | Search services, symbols, endpoints, topics | Permission filter before ranking and before answer composition |
| FR-09 | Ingest Datadog observations | Sanitize, correlate environment/version, show trace-only discrepancies |
| FR-10 | Refresh on changes | Detect added/changed/deleted files and invalidate dependent graph edges |
| FR-11 | AI assistant | Evidence-bound answers; abstain or flag missing evidence |
| FR-12 | Review and publish | Owner review linked to snapshot; stale reviews flagged |
| FR-13 | Control access and audit | Deny-by-default and repository ACL across search, graph and AI |

## Nonfunctional requirements
Pilot targets: page load p95 < 3 s for a 100-node projection, graph API p95 < 1 s cached, ordinary incremental scan publish p95 < 30 min (calibrate on real repo corpus). All scan work bounded by time, files and memory limits; no build scripts run. API requests paginated and graph traversals depth/size limited. Service should gracefully degrade if graph, trace or AI adapters fail. Use WCAG 2.2 AA as accessibility design goal, keyboard selection, reduced motion, contrast and non-colour status labels. Internal security review and backup/restore drill before production. Audit access decisions and scan events without persisting sensitive content.

## POC boundary and demo acceptance
All five synthetic repos discovered; local source analysis changes graph when actual code changes; at least one end-to-end source-linked scenario and failure/MFA alternatives; async separated; offline trace dataset clearly synthetic; code inspection; playback; search; visible scanner coverage; reproducible tests. No live integrations or production SSO in offline POC; do not present POC security model as implemented enterprise controls. No actual credentials or personal data.

## Exclusions
No direct production DB reads, active request interception, execution of arbitrary repo code, code-writing Git credentials, automatic production deployment, or guaranteed complete analysis of reflection/dynamic dispatch. Mobile native parsers and arbitrary languages are follow-on work.
