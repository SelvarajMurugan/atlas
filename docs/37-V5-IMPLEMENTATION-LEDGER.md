# V5 implementation ledger (release acceptance)

This is the **actual** V5 reference implementation, not the final target architecture. Prior V4 package content remains intact; no changes to V4 API or deployment configuration were required. New directory `v5/` includes a provider-neutral Python engine, SQLite state, pluggable analyzers, a synthetic auto-refresh viewer and mock-tested model adapter. This is a transitional sidecar, not a claim that Spring Boot, Neo4j or React have been fully migrated. Existing V4 browser and scanner capabilities remain available.

| Component | Actual V5 implementation | Remaining |
|---|---|---|
| `providers.py` | Synthetic local inventory; read-only GitHub App reuse, scoped tokens, commit/tree/blob validation, file bounds | GitHub live validation, additional Git providers, rate budgets, incremental blob acquisition |
| `analyzers.py` | Manifest/extension detection; Python AST, existing Java/TS AST; bounded OpenAPI JSON; unsupported/failed facts | Complete semantic and framework support, YAML contracts, dynamic configuration |
| `engine.py` | Durable SQLite cache/dirty events, periodic full inventory, transactional snapshot, typed graph, reverse traversal, ACL projection | PostgreSQL/Neo4j integration, distributed leases, dynamic end-user permissions, incremental graph updates |
| `intelligence.py` | English/Korean deterministic summaries, optional approved chat-completions-compatible HTTPS transport, strict citation-ID checks, synthetic telemetry protocol | Real model approval and connectivity, semantic answer evaluation, full graph RAG, Datadog/other live adapters |
| `cli.py` | `once`, `watch`, `demo`, restricted `github`, `github-watch`, signed `webhook` CLI bridge | Approved TLS webhook ingress deployment and supervisor configuration |
| `viewer.html` | Live synthetic graph, filters, playback, candidate entries, repository status, business/engineering labels, EN/KO explanation | Full React integration, universal request/response/error/async execution player and richer role-based layouts |
| V4 | Prior synthetic Sign In API/sequence/architecture workspace preserved | Complete enterprise build and real Samsung validation |

V5 graph playback is dependency exploration (not a call sequence). V4 retains its bounded Sign In request/response/error/async sequence. V5 API path candidates do not resolve destination identity without configuration, and same-file ownership is candidate only. Unsupported language files are counted, failed parse retried. The demo is synthetic and loopback-only. Real API execution is disabled. Live GitHub and LLM access require corporate approvals and protected configuration, not credentials in this archive or chat. Raw source buffers are not deliberately persisted by V5, but metadata and path strings can still be sensitive. No guarantee of detecting all sensitive literals or side-channel prevention. Use only authorised data, isolated runtime, per-installation state, and review before use with proprietary code. Restricted metadata exports are operator-only, not end-user services. The ACL projection is a testable primitive rather than a production authorization system.

## V5 local proposal demonstration update

The standalone Windows demo serves Repository Intelligence and Sign In & API Explorer on the same localhost application. Both use the same Engineering Atlas mark, navigation, and visual theme. Repository Intelligence reconciles the editable synthetic workspace. Sign In & API Explorer displays the bundled Samsung Account snapshot and local simulator. Browser checks confirmed the shared logo, active navigation, graph direction controls, Sign In route chain, and service architecture rendering. The dashboard, explorer, and snapshot endpoint each returned HTTP 200 after restart.

See [product proposal](39-PRODUCT-PROPOSAL.md) for the six stakeholder questions, current scope, enterprise gates, pilot workflows, and measures. Use [phase documentation](40-PHASE-DOCUMENTATION.md) to record future implementation and verification.

See the [V5 scope audit and V6 hold](45-V5-SCOPE-AUDIT-AND-V6-HOLD.md) for the current requirement-by-requirement checks and blockers.
