# Autonomous reconciliation, webhook and lifecycle

Initial run inventories authorised repositories. On every scheduled interval, inventory again and reconcile current revision; file digests reuse prior analysis. A signed GitHub event (`repository`, `installation_repositories`, `installation`, `push`) persists a deduplicated dirty signal. Validate raw HMAC-SHA256, installation and delivery ID before enqueue. Do not trust repository URLs from payload; provider inventory determines actual eligibility. Polling remains authoritative and recovers missed events. Source acquisition per repo has bounded files/bytes; archived repos shown as archived without active technical facts. An absent repo is removed only on successful complete inventory. Failed repo remains unavailable, not served as up to date. Event ack does not imply scan completed. Worker single-process pilot; production queue uses durable leases, retry backoff, per-installation rate budget and visibility timeout. Retry after provider outage at next interval; no aggressive infinite retries. Delete processed events per retention policy. Metrics: inventory duration, last success, cache hit rate, unavailable count, queue age, missed-webhook reconciliation, permission revocation latency. Proposed poll 15 minutes (demo 2–5 seconds); adjust for rate limits.

```mermaid
stateDiagram-v2
  [*] --> Discovered
  Discovered --> Indexed: acquire/parse
  Indexed --> Indexed: revision changed
  Indexed --> Unavailable: acquisition failed
  Unavailable --> Indexed: next successful reconcile
  Indexed --> Archived: archived flag
  Indexed --> Removed: authoritative absence
  Archived --> Indexed: unarchive
```

V5 local scheduler and SQLite snapshot/dirty queue are the reference. GitHub CLI must run in restricted environment; network receiver deployment is intentionally not exposed by default. Integrate authenticated TLS ingress later; use GitHub's raw-body signature scheme (https://docs.github.com/en/webhooks/using-webhooks/validating-webhook-deliveries).
