# 15 — Read-only GitHub repository intelligence pilot (v3)

Status: isolated pilot implementation with mock-transport tests. No live Samsung GitHub installation or private repositories accessed. This does not certify the enterprise application or replace the synthetic dashboard.

## Decisions and scope

- Organisation-wide inventory of repositories available to the installation; a deliberate subset (up to ten repository IDs per invocation) for source analysis. No repository writes. The only POST exchanges a signed App JWT for an installation token.
- Acquire only regular, supported source blobs through GitHub REST, pinned to a commit's tree, avoiding clone hooks, archive traversal, submodules and application execution. No raw source or parse cache is written by this pilot. The restricted report still contains proprietary paths, names, hashes and candidate relationships.
- Require explicit operator acknowledgement, a new report path in an access-controlled directory, an approved HTTPS API origin, and a repository-scoped read-only installation token per repository. Use a GitHub App installed by the authorised organisation administrator, not a personal access token. The operator is responsible for securing the host and verifying that the GitHub origin is approved. Proxy environment variables are intentionally ignored. Use trusted host CA configuration.
- Pilot stays outside Spring Boot, PostgreSQL, Neo4j and React publication. The unchanged demo continues to reject private scans. This prevents treating App access as individual user authorization. A real enterprise UI integration must implement repository-level permission synchronisation and revocation before private knowledge is published.

## Pipeline

```mermaid
flowchart TD
  A[Approved GitHub App key] --> B[Short-lived signed JWT]
  B --> C[Installation token: read-only]
  C --> D[Paginated organisation inventory]
  D --> E[Explicit pilot repository IDs]
  E --> F[Per-repository read-only token]
  F --> G[Resolve default branch commit and tree SHA]
  G --> H[Regular source blobs with caps]
  H --> I[Verify Git blob SHA and parse in memory]
  I --> J[Restricted metadata report]
  J --> K[Exact endpoint candidate matching]
  K --> L[Engineering review; no automatic publication]
```

The implementation rejects truncated trees instead of asserting complete coverage; future work should traverse subtrees with bounded pagination. Files larger than 500,000 bytes and unsupported extensions are excluded and counted. Config file paths are detected; config contents are not fetched. Default total cap is 300 source files and 20 MB per repository, configurable within hard pilot bounds (2,000 files / 100 MB). Each selected repo is pinned independently; these commits do not establish a single atomic deployed system version. Inventory is reconciled at the end to catch obvious access changes, but that cannot guarantee no race or individual ACL.

## Runbook (approved internal environment only)

1. Validate the existing enterprise synthetic stack first (`docker compose up --build`, `python tests/smoke.py`). The authoring environment did not provide Docker/Maven; this is an unpassed gate. Stop the demo or use a separate host for private scans.
2. Ask GitHub administrators to create an organisation-owned GitHub App with `Contents: read` and `Metadata: read`, no write permissions, and approve installation coverage. Select all repositories only if corporate policy explicitly authorises organisation-wide inventory. Record App ID, Installation ID, organisation name, and API base (`https://api.github.com` for GitHub.com or approved `https://<host>/api/v3` for GitHub Enterprise Server). Never paste the key in ChatGPT, command output, or source control. Mount a protected RSA PEM through a secret manager. A GitHub Enterprise installation that cannot issue per-repository scoped tokens is outside this pilot.
3. In an isolated approved worker environment, install Python 3.10+, JDK 21, Node 22, and TypeScript using approved repositories. Compile the Java AST worker and install the TypeScript worker dependencies. Install cryptography using an approved registry and a locally reviewed lockfile.

```sh
javac -d workers/java/classes workers/java/JavaAst.java
npm --prefix workers/typescript install --ignore-scripts --no-audit --no-fund
python -m pip install -r integrations/github/requirements.txt
```

4. Inject environment variables from the approved secret manager/configuration (not a committed `.env`): `ATLAS_GITHUB_API_BASE`, `ATLAS_GITHUB_ORG`, `ATLAS_GITHUB_APP_ID`, `ATLAS_GITHUB_INSTALLATION_ID`, `ATLAS_GITHUB_PRIVATE_KEY_FILE`. Use a new output path in a restricted directory, e.g. `/secure/atlas-pilot/inventory.json`.

```sh
python integrations/github/github_pilot.py --acknowledge-restricted-pilot --output /secure/atlas-pilot/inventory.json
```

5. Review the inventory internally and choose the actual Web, BFF, Identity, Token and event consumer repository IDs for Sign In. The numbers below are fictional; substitute real approved IDs. Copy the example mapping to a restricted location, populate explicit service aliases and frontend destinations, and validate with service owners. Omitting mapping is supported and leaves candidate calls unresolved.

```sh
python integrations/github/github_pilot.py --acknowledge-restricted-pilot \
  --repo-id 100 --repo-id 101 --repo-id 102 \
  --mapping /secure/atlas-pilot/service-mapping.json \
  --output /secure/atlas-pilot/signin-analysis.json
```

Use a new output path each time. The operator must not upload restricted reports to an external service. Retain/delete reports under corporate policy. Review skipped/failed file counts; a parse result is not a complete semantic analysis. On error the CLI exits nonzero and does not publish a report. Temporary in-memory source is not a guarantee against OS swap, crash dumps, privileged process inspection or compromised dependencies; sandbox workers, disable dumps and enforce egress/resource limits in production.

## Candidate relationships

The local AST worker detects a bounded subset of Java annotations and literal UI `api.get/post/...` calls. The pilot records HTTP verb and literal route SHA-256, plus repository ID, commit, blob, file and line references. An explicit alias mapping and a unique matching endpoint yield `CANDIDATE`; multiple matching endpoints yield `AMBIGUOUS`; missing match yields `UNRESOLVED`. Hashes prevent direct route display but are not an anonymisation guarantee. A candidate is not a runtime-confirmed relationship. Spring class-level literal `@RequestMapping` prefixes are supported; dynamic or unsupported prefixes fail closed. Complex mapping arrays, multiple classes, overloaded symbols, Servlet dispatch, Redux thunks, arbitrary clients and framework runtime resolution remain future work.

## Security and integration gates

- Run a real non-production GitHub installation pilot with a small set of approved repositories. Verify API-version support, token permissions, network, Git object integrity, rate limits and inventory completeness. GitHub docs: https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/authenticating-as-a-github-app-installation and https://docs.github.com/en/rest/git/trees and https://docs.github.com/en/rest/git/blobs.
- The worker's parser process is limited by per-file timeout but is not a complete security sandbox. Enforce container/OS isolation, memory/CPU caps and blocked worker network access before private scanning.
- Add GitHub App lifecycle, webhook signature checking, delivery replay/idempotency, durable jobs, commit-aware incremental acquisition, rate-limit aware scheduling, and secret rotation. Current pilot re-fetches selected blobs each run; the existing persistent AST cache is synthetic-only.
- Add real language symbol resolution and config parsing with redaction; run independently annotated precision/recall evaluations. Then enable authorized graph projection, SSO, per-user access checks and deletion/revocation in production storage.
- Datadog and corporate AI remain separate integration phases. No live calls here.
