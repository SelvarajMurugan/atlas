# 17 — API routing intelligence

Status: V4 design, synthetic pilot. Preserve V3 node/edge identifiers and API contract; enrich the published snapshot via an optional `v4` object. A service is a configured logical identity, not necessarily one deployment or repository.

## Requirements
- Discover JSX Route path/component declarations and explicit navigation calls through the TypeScript AST. Link UI route to component/event only when the symbol can be identified; mark dynamic or nested routes unresolved.
- Catalogue HTTP invocation method/path, controller mapping, client name and downstream destination. Preserve outgoing path and incoming path separately; never treat an internal method call as HTTP.
- Read an allowlisted synthetic gateway route map with environment, external path, rewritten path, method and destination service. Exact matches only; duplicate matches remain ambiguous. Do not invent an actual gateway or production host. Direct service matching uses V3 graph evidence.
- Display route chains UI → client → configured gateway → endpoint and service-to-service hops. Distinguish static source, declared config, candidate and unresolved. Missing runtime data stays missing.

## Data shape and flow
`uiRoutes[]`, `httpHops[]`, `gatewayRules[]`, `navigation[]`; evidence includes repo, relative path, line range, SHA-256 and commit if available. Endpoint identity is service + HTTP verb + path; duplicates are not collapsed. For V4 supplemental files, path starts with `atlas-v4/` in a separate fixture tree. All source text is synthetic; evidence links resolve to snapshot text. 

Scanner → AST facts → exact route resolver → enriched snapshot → route explorer. Branch variants originate in V3; supplementary candidates are not inserted into a proven execution path automatically.

## Acceptance
Discover `/signin`, resolve the existing web request and two Feign hops, represent the explicitly configured development gateway mapping, reject ambiguous rewrites and unresolved dynamic paths. Show source evidence for all discovered facts. No outbound requests, credentials, or production routing assertions. Advanced nested routing, runtime path rewriting and dynamic service discovery remain follow-up work.
