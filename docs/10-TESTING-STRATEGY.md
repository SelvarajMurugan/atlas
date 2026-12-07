# 10 | Testing strategy
## Test layers
Unit: source parser fixtures, source line ranges, field and endpoint resolution, config matching, guards, table/topic detection. Integration: five-repo graph, UI→BFF→Identity→Token→return, DB read, Kafka producer/consumer; invalid credentials/MFA must exclude token and publish. Incremental: source add/change/delete, cache reuse, changed graph, stale edge removal. Runtime: version mismatch and missing spans remain unverified. Security: unauthorized metadata/graph/AI access, symlinks, unsupported content, webhook signatures, redaction (enterprise gate). UI: source inspector, playback, search, responsiveness, reduced motion and keyboard. Performance: repository corpus, graph size, p95 scan/query, memory budget.

## Independently curated POC reference
Expected source-backed edges include button→handleSubmit, handler→signIn, signIn→BFF controller, BFF controller→BFF service, BFF service→Feign client, client→Identity controller, controller→Identity service, service→Account repository/table, service→Token client→Token controller→Token service, service→Kafka producer→topic→consumer; response dispatch after nested call. Validate expected set against graph output; exclude unsupported dynamic paths explicitly. Compute precision/recall for independently labelled corpus; fixture assertions are not a calibrated enterprise benchmark.

## Acceptance gates
G0 docs complete before code. G1 five synthetic repos inventoried and core source edges asserted. G2 success/failure/MFA/async views and evidence. G3 local rescan detects actual changed source and graph delta; cache reuse observed. G4 offline HTML opens; local HTTP API responds; demo script and test results reproducible. G5 production only after real corpus accuracy, security, SSO, data classification, retention and load tests.

## Commands (POC)
`python -m unittest discover -s tests -v` from project root; `python atlas.py scan`; `python atlas.py serve` then visit printed localhost URL. `python atlas.py export` creates offline demo. Review actual results in TEST-RESULTS.md after implementation; no test is claimed before execution.
