# 23 — V4 acceptance and testing

## Delivery gates
1. Create these seven design documents before implementing. Preserve original 17 docs and V3 source/tests.
2. Verify all 14 enhancements with synthetic fixtures and source-backed projections. Report measured tests separately from planned enterprise acceptance. No real API execution or external connections by default.
3. Run legacy 31 tests, new V4 unit tests, CLI export, browser interactions if Chromium available. Check offline artifact works without network. Check UI can switch each service, route/contract, graph, sequence scenarios, simulation and evidence. Validate source line/hash references, contract diff and ambiguity. 
4. Verify integrated build only if Maven, Docker, registry and databases available; otherwise explicitly record unverified. Retain old APIs and isolated GitHub pilot. Security gate: no private repository publication; no customer data, no secret material; controlled internal approvals still required.

## Acceptance matrix
- UI/router: literal route and navigation facts; dynamic marked unresolved.
- API routing: actual legacy HTTP edges plus exact declared gateway matches; route rewrites/duplicates tested.
- Contracts: OpenAPI 3 JSON import, bounded generated spec, safe schema download; prior/current change detection.
- Workspace: 5 services; graph/sequence/data/dependency/source driven from snapshot.
- Semantics: Java signatures, arity/literal overload selection, interface candidate, servlet metadata; React/Redux facts.
- Lineage: explicit constructor mapping, candidate not proven execution.
- Simulator: deterministic local canned examples only, no network.

## Non-goals
Full production semantic resolver, unrestricted private source scanning, live Datadog, real API testing, enterprise SSO/ACL certification, full OpenAPI validator and general data-flow inference. Document limitations and production next steps. 
