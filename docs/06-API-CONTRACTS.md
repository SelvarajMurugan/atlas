# 06 | API contracts
## Target conventions
JSON over HTTPS, `/api/v1`, corporate SSO bearer/session, `requestId`, UTC ISO timestamps, pagination `cursor`/`limit` max 100. All resource IDs opaque and scoped to authorised repositories. Explicit snapshot ID for reproducible queries. Error envelope `{code,message,requestId}` with no stack, secret or forbidden resource details. 401 unauthenticated; 403 denied; 404 not found/hidden; 409 snapshot conflict; 422 unsupported; 429 rate limit; 503 dependency unavailable. POST scan requires scan role; no Git writes.

| Route | Request / result |
|---|---|
| GET /repositories | Cursor, classification; authorised repo inventory |
| POST /scans | Org/repo scope, ref; 202 job ID |
| GET /scans/{id} | Job state, counts and diagnostics |
| GET /journeys | Search/filter; IDs, versions, owners |
| GET /journeys/{id}/graph | snapshotId, variant, depth; nodes, edges, evidence, warnings |
| GET /journeys/{id}/sequence | variant, snapshotId; ordered steps and branch guards |
| GET /components/{id}/evidence | authorised file/line/commit, snippets where permitted |
| GET /services/{id}/dependencies | direction/depth; bounded projection |
| GET /databases | authorised logical database/table metadata |
| GET /kafka/topics | topic producers/consumers and scope |
| GET /runtime/observations | environment, bounded time range, journey; sanitized observations |
| GET /search | q, type, cursor; permission filtered matches |
| POST /assistant/query | question, snapshotId; answer, citations, gaps |
| POST /impact-analysis | snapshot, changed symbols; candidate affected journeys |
| POST /reviews | version, decision, comments; review ID |
| POST /webhooks/github | verified webhook signature, deduped delivery; 202 |

## Graph contract example
```json
{"snapshotId":"demo-hash","dataMode":"SYNTHETIC","nodes":[{"id":"web:handleSubmit","type":"METHOD","label":"handleSubmit","repo":"demo-account-web","evidence":{"path":"src/SignIn.tsx","startLine":1,"endLine":3,"sha256":"..."}}],"edges":[{"id":"edge-id","source":"web:handleSubmit","target":"bff:AuthController.signIn","type":"CALLS","resolution":"SOURCE_RESOLVED","order":2,"guard":null,"evidence":{"path":"src/SignIn.tsx","startLine":2,"endLine":2}}],"warnings":[]}
```
Runtime attachment is separate; guard choices are supplied with variant metadata. Source access checks occur at API response serialization, not just login.

## POC endpoints
Local-only `GET /api/snapshot` returns scanner graph, generated scenario steps, counts, diagnostics and synthetic runtime dataset; `POST /api/rescan` triggers local sample scan, returns updated snapshot and graph delta; static `GET /` loads offline-capable UI. These are local prototype endpoints, not production contracts or SSO-protected APIs. Bind only to 127.0.0.1. Offline HTML embeds a generated snapshot and supports all read-only visual interactions; rescan needs local server. No external AI requests.
