# Requirements, acceptance and traceability

| ID | Approved requirement | V5 acceptance | Subsequent production gate |
|---|---|---|---|
| R01 | Corporate-approved LLM | adapter, opt-in, citation-ID validation and mock tests | actual approved endpoint, eval, egress review |
| R02 | Org/stack-independent | provider and analyzer protocols, no hardcoded journey | multi-tenant, GitLab/Bitbucket and additional adapters |
| R03 | Language/framework detection | multi-stack fixture detection and unsupported status | measured real inventory coverage |
| R04 | Automatic new repos | complete inventory reconciliation discovers additions | GitHub App installed with approved scope |
| R05 | Event + scheduled incremental | signed webhook durable dirty signal, interval loop, file cache | durable distributed leases, rate limit budgets |
| R06 | No manual maintenance | derived graph/routes from code, auto add/remove | production operations and policy only |
| R07 | Business discovery | entry-point candidate names from HTTP/UI | semantic grouping, tests, business terminology |
| R08 | Multi-directional relations | forward/reverse bounded graph, typed edges | full data/config/test/ownership dimensions |
| R09 | Animated incoming/outgoing | synthetic graph step player | integrate all enterprise views |
| R10 | Request/response/error/async animation | distinct playback semantics, retain V4 scenarios | true branch and runtime span engine |
| R11 | Generated diagrams | graph and service projection | scalable React layout + full sequences |
| R12 | Role adaptive | business/developer/architect projections | SSO profile and stakeholder usability |
| R13 | English/Korean | fallback + LLM language parameter | bilingual evaluation |
| R14 | Evidence/uncertainty | file, hash, line, revision, candidate statuses | calibration and runtime correlation |
| R15 | Extensible Git/observability | provider contracts + synthetic adapter | certified live providers |
| R16 | Security/ACL | restricted projection filters cross-repo edges; no private UI | SSO integration, live revocation, pen test |
| R17 | Unsupported stacks | inventory + unsupported counters | expand adapters and coverage SLO |
| R18 | V4 compatibility | legacy tests rerun and files preserved | full Docker smoke test |

Acceptance requires explicit tests; pending gates are not marked done. Quality measures: precision = correct resolved edges / sampled resolved edges; recall = found supported reference edges / labelled reference edges; inventory coverage = indexed eligible repos / authorised eligible repos; freshness = elapsed time between commit and published knowledge. Establish baselines on labelled representative data. Candidate links not counted as verified. Track unavailable, skipped, and unsupported independently. V5 demo acceptance: add a repo without changing code; background reconcile publishes it; update one file and show cache reuse; remove repo and verify incoming edges disappear; inspect source provenance; change role without granting access.
