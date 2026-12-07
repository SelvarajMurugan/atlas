# 16 — GitHub pilot acceptance gates

| Gate | Status | Evidence |
|---|---|---|
| Mock App token and repository inventory | PASS | `test-results/github-pilot-tests.log` |
| Read-only and repository-scoped token requests | PASS (mock) | tests inspect requested permissions and token used on repository paths |
| RSA JWT signature verified | PASS (local) | generated temporary test key, verified signature |
| Commit and blob pinning, blob integrity | PASS (mock) | test rejects altered blob bytes |
| Tree truncation, duplicate and unsafe path rejection | PASS (mock) | tests reject incomplete tree; skips symlinks and submodule objects |
| Class-level literal route joining | PASS (local AST) | dynamic prefix unresolved; exact prefix case tested |
| Explicit alias / verb / literal-route candidate matching | PASS (local) | unique, ambiguous, unresolved cases tested |
| Existing synthetic scanner regression | PASS | `test-results/worker-tests-v3.log` (15 tests) |
| Real GitHub App connectivity | NOT RUN | needs authorised test installation and approved network |
| Real Samsung Sign In graph | NOT RUN | needs real repo IDs, mapping, precision/recall and owner verification |
| React/Spring Boot/DB integrated build | NOT RUN | Maven, Docker and dependency network unavailable |
| Datadog, approved LLM, individual user ACL and production deployment | NOT RUN | internal approvals and integration development pending |

The next step is an internal test installation with the read-only inventory command, followed by a small explicitly approved Sign In repository analysis. Do not deploy the isolated CLI behind a public endpoint or publish reports into the synthetic stack. The report is restricted even though raw sources are not persisted.
