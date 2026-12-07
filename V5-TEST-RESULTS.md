# V5 actual verification report

## Result

75/75 Python regression tests passed (51 preserved V1–V4, 24 added V5). 10/10 V5 browser checks and 14/14 preserved V4 offline browser checks passed. An additional offline V5 export check passed. Java analyzer classes compiled, Java enterprise source syntax and TypeScript frontend syntax/transpile checks passed. Full Maven dependency compilation, React production build, Docker Compose, PostgreSQL and Neo4j execution were not available. No live GitHub, LLM or Datadog requests were executed; GitHub/LLM transports exercised via mocked responses and local validation only.

| Test scope | Result | Evidence |
|---|---|---|
| V4 original scanner, pilot and V4 regression | 51 passed | `test-results/v5-regression.log` |
| V5 automated foundation | 24 passed | same log; `tests/test_v5.py` |
| Live synthetic V5 demo browser | 10 passed | `test-results/v5-browser.log` |
| V4 browser compatibility | 14 passed | `test-results/v5-v4-browser.log` |
| Exact V5 offline snapshot | pass | loaded generated HTML in Chromium; inventory, animation step, Korean; no HTTP requests or JS errors |
| Enterprise Java syntax | pass | `test-results/v5-java-syntax.log` |
| Enterprise TypeScript syntax | pass | `test-results/v5-ts-syntax.log` |
| Full-stack Compose/Maven + database | not executed | dependencies unavailable in execution environment |
| Real private GitHub, corporate AI, Datadog and security acceptance | not executed | requires approved corporate environment |

### Measured baseline (new generic synthetic fixture set)

Five repositories, ten selected files (source + manifests), 27 graph entities, 31 typed relationships (3 cross-repo HTTP candidates), four journey entry candidates. Detected Java/Spring Boot, TypeScript/React, Python/FastAPI, Python/Flask, Rust (unsupported source explicitly marked partial). Repeat scan reused all ten cached results. Added a new repo and endpoint without scanner changes, changed one file and observed updated journey, removed repo and confirmed original graph version restored and removed cache. Candidate paths are not actual business executions. The V5 graph is broader than V4 and includes repository/file/structural nodes, so counts are not directly comparable.

### New V5 cases

Inventory/language/framework detection; generic journey discovery; multi-stack HTTP candidates; evidence hashes/lines; restart cache; repository add/change/remove; ambiguous matching and recovery; provider failure; per-repo failure; archive; symlink/secret-name filtering; malformed syntax retry; Python comments/dynamic targets; repository ACL projection; forward/reverse bounded graph; signature validation/dedup; signed dirty event triggers worker; bilingual deterministic fallback; mock LLM permitted evidence and citation validation; HTTPS origin restrictions; mock GitHub commit/scoped token; blob tamper rejection; restricted revocation event; synthetic telemetry and real execution disabled.

### Browser method and limitations

Local HTTP `/` and `/snapshot` exercised against the actual running V5 server. The environment's browser policy blocks direct localhost navigation, so the viewer HTML was retrieved via HTTP and loaded into Chromium, with a Playwright bridge forwarding the actual HTTP snapshot responses. Tests verified five repo records, incoming/outgoing graph projections, playback, role and language, evidence, automatic add/change/remove and mobile layout, without external network requests or page errors. Offline HTML exact-content check also passed. Native end-to-end navigation and complete React/Docker execution still require user-environment verification.

### Runtime environment

Python 3.13.5, OpenJDK 21.0.12.1, Node.js 22.16.0, TypeScript 5.8.3, Chromium via Playwright. Docker and Maven executables unavailable. This verifies the reference implementation, not a corporate deployment. Original 124-file V4 ZIP comparison found no missing files and only README.md modified (V5 pointer appended); original V4 source and configurations byte-identical.

### Remaining gates

Complete enterprise integration build; actual GitHub installation and webhook ingress; rate limits and durable distributed queue; production semantic precision and recall; more language/framework adapters; dynamic ACL and SSO; production PostgreSQL/Neo4j migration; approved LLM live eval; real runtime telemetry; generalized sequences and role workflows; security and scale testing. No production credentials or customer information used. See `docs/37-V5-IMPLEMENTATION-LEDGER.md`.
