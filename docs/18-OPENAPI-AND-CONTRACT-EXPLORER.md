# 18 — OpenAPI and contract explorer

## Scope
Service-scoped HTTP operations, UI outgoing calls and client contracts. Ingest locally supplied OpenAPI 3 JSON documents, merge only exact method/path matches, and preserve declared versus generated provenance. Generate a conservative OpenAPI 3.0.3 description from discovered endpoints and typed Java signatures. Unknown schemas remain unspecified (never infer requiredness, credentials or error codes from naming). Candidate contracts are not production specifications.

## Model
`operations[]`: stable service/method/path identity; endpoint and source evidence; parameters, request body, responses, status provenance and contract hash. `specs[service]`: OpenAPI document with x-atlas provenance. For annotated Java DTOs/records map known primitive types and fields; complex or unresolved types remain opaque. Declared OpenAPI overrides candidate schemas for its exact operation, with separate source evidence. No remote references or dereferencing. UI supports operation search, method/route, parameters, JSON schema, source and safe download. 

## Versioning
Canonical JSON contract hash; compare previous snapshot by service/method/path. Added, removed, changed operations; flag required-field or property removal, response removal as possible compatibility issues, not exhaustive compatibility analysis. No comparison without a prior snapshot. 

## Simulation
Local deterministic synthetic fixtures only, with explicit selector for success/failure/MFA outcomes. No URL input, proxy, fetch, customer credentials, or real endpoint execution. Synthetic result label always visible. No actual Swagger Try-it-out. OpenAPI export is a valid document shape for the bounded supported schema.

## Acceptance
Ingest BFF contract and generate Identity/Token candidates; verify exact matching, safe local JSON only, unknown responses not fabricated, diff detects changed schema, offline operation explorer and simulation work. Support YAML, reference resolution, complex security schemes and comprehensive compatibility rules later.
