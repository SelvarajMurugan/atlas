# 09 | Security and governance
## Threat model and controls
| Threat | Target control | Validation |
|---|---|---|
| Excess Git privileges | Read-only App, scoped install, short-lived token | Permission review and negative write test |
| Repo ACL bypass via graph/search/AI | Deny by default; authorize every entity and relationship, filter before expansion/retrieval | Cross-team negative tests, revoked access tests |
| Secrets and PII | Exclude sensitive paths, secret detection, trace attribute allowlist, redaction | Seeded non-real test secret fixtures |
| Malicious repo content | No code execution, sandbox, path normalization, prompt injection defense | Path traversal and malicious comment tests |
| Credential leakage | Vault, no secret logs, egress allowlist | Logging and config audit |
| Forged webhook | Signature verification, replay protection, delivery dedupe | Invalid signature and duplicate tests |
| Stale data after revocation | Access epoch, invalidate cache/exports, purge derived data | Revocation integration test |
| Oversized scans | CPU/memory/time/file quotas, rate limiting | Load/abuse tests |
| Runtime leakage | No payloads, raw query literals, cookies or user identifiers | Sanitizer test and review |

## Access model
Viewer may read approved graph projection; Reviewer may annotate assigned journeys; Scanner operator may trigger approved scans; Admin manages scoped installations and policy; Security auditor sees access audit without arbitrary source access. Corporate SSO identity + group mapping; repository-specific entitlement validated against corporate policy. Never grant repository access solely because a user is Atlas admin. Avoid metadata leaks through counts and graph topology. Audit actor, action, resource classification, decision, request ID and time. No secrets in audit.

## Data governance
Define classifications for source, graph metadata and telemetry; approval before indexing. Store encrypted in internal environment, controlled retention, backup/restore and deletion process. AI provider must be corporate-approved for classification and retention. Actual DB customer records are excluded. Use least privilege Datadog application access, sanitize before persistence. Avoid execution of repositories and never fetch external dependencies without review.

## POC boundary
Synthetic local files only; loopback server, no credentials, no live external service calls, no production ACL or SSO. Demo output contains synthetic source excerpts. Do not deploy local server on shared network or point at real corporate source without security approval. Enterprise ACL enforcement, SSO, secret scanner, live adapter authentication, retention and security testing are mandatory before pilot. Reviewer signs off against a real access matrix.
