# 11 | POC implementation plan
## Goal and design-first gate
After all 13 Markdown files exist, build a vertical slice that proves code-derived journey extraction. Use fictional five-repo corpus, real local file scanning, reproducible evidence and visible limitations. Do not show fabricated Samsung service names as actual architecture.

## Work packages
| WP | Implementation | Exit criterion |
|---|---|---|
| 1 | Synthetic UI/BFF/Identity/Token/Audit fixtures and service config | Five directories with source; no customer data |
| 2 | File inventory, content hashes and cache | Changed/deleted files recognized |
| 3 | Bounded TS/Java extraction and resolver | Source-backed edges generated, diagnostics |
| 4 | Journey traversal and variants | Success, failure, MFA, async paths with guard rules |
| 5 | Recorded trace replay | Sanitized illustrative waterfall, version caveat |
| 6 | Browser explorer and export | Interactive step-through, playback, code inspector, search |
| 7 | Local rescan and change exercise | Actual edit yields new node/edge, revert restores |
| 8 | Tests and packaging | Results recorded, README and demo script |

## Demo (15 min)
1. Problem and vision (1 min). 2. Inventory and scan (2). 3. Play Sign In success path, inspect Java method and UI source (3). 4. Failure/MFA alternative, Kafka async and DB table (2). 5. Synthetic runtime waterfall and status explanation (2). 6. Actual source edit and rescan change delta (3). 7. Deterministic explanation, limitations and pilot ask (2).

## Deliverable
Downloadable archive containing docs, synthetic source fixtures, local scanner/server, HTML demo export, tests, results, README and demo script. Offline demo requires no server; local server needed for rescan. POC not a production auth service or approved enterprise deployment. Target React/Spring/Neo4j/Postgres/Datadog/LLM implementation follows after tooling and approvals. No additional requirements needed to build synthetic POC.
