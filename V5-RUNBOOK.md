# Engineering Atlas V5 runbook

## Samsung Account sign-in reference

Open http://127.0.0.1:8766/samsung-account after starting the local demo. Enterprise acceptance is pending. Earlier reports below preserve the original decisions and results.

- [Samsung Account sign-in walkthrough and QA checklist](docs/58-SAMSUNG-ACCOUNT-SIGN-IN.md)


## Start with the organization and journey map

Open http://127.0.0.1:8766/workspace#journeys after starting the local demo. Enterprise acceptance is pending. Earlier reports below preserve the original decisions and results.

- [Start with a journey](docs/56-START-WITH-A-JOURNEY.md)
- [Stage status and operational evidence](docs/57-STAGE-STATUS-AND-OPERATIONS.md)


## Current V6–V10 implementation and verification

Open http://127.0.0.1:8766/workspace after starting the local demo. Enterprise acceptance is pending. Earlier reports below preserve the original decisions and results.

- [50 V6 GRAPH RAG](docs/50-V6-GRAPH-RAG.md)
- [51 V7 SEMANTIC IMPACT](docs/51-V7-SEMANTIC-IMPACT.md)
- [52 V8 REACT WORKSPACE](docs/52-V8-REACT-WORKSPACE.md)
- [53 V9 RUNTIME INTELLIGENCE](docs/53-V9-RUNTIME-INTELLIGENCE.md)
- [54 V10 SECURITY AND DEPLOYMENT](docs/54-V10-SECURITY-AND-DEPLOYMENT.md)
- [55 RELEASE VERIFICATION](docs/55-RELEASE-VERIFICATION.md)


## V5.1–5.3 local release

- [Organization access and deployment](docs/47-V5.1-ACCESS-AND-OPERATIONS.md)
- [Architecture and candidate journeys](docs/48-V5.2-SOURCE-FLOWS.md)
- [Current verification and enterprise gates](docs/49-V5.3-RELEASE-ACCEPTANCE.md)

The original design and release reports below are historical. The current pilot remains local and enterprise sign-off is pending.


## 1. Preserve and reconstruct
Extract the complete V5 ZIP into a new directory. V4 files are retained. `docs/START-HERE.md` indexes the full plan; `docs/24-MASTER-ARCHITECTURE.md` and `docs/36-REBUILD-AND-DEPLOYMENT.md` are the entry points. A documentation-only archive is supplied independently. The source archive and SHA-256 manifest are the exact rebuild baseline. No credentials or private data included. The V5 foundation runs alongside V4, not on the same port.

## 2. Quick review (no installation)
Open `demo/v5-offline.html` in Chrome/Edge. This is a generated synthetic snapshot; it has no live refresh or external AI. For V4 API contracts, Sign In scenario playback, service tabs and mock API simulator, open `demo/v4-offline.html`.

## 3. Live autonomous demonstration (Windows PowerShell)
Install corporate-approved Python 3.10+ (tested 3.13.5), JDK 21, Node 22, and npm. Navigate to the extracted directory containing `v5`, `workers` and `docs`. Compile the existing AST adapters and install the pinned TypeScript dependency from an approved registry:

```powershell
javac -d workers/java/classes workers/java/JavaAst.java workers/v4/JavaFacts.java
npm --prefix workers/typescript install --ignore-scripts
python -m v5.cli demo --state .state/v5-demo.sqlite --interval 3
```

Open http://127.0.0.1:8766. Use **Repository Intelligence** for live discovery and **Sign In & API Explorer** for the bundled Samsung Account sample snapshot. Both views run on the same local server. Keep the terminal running. The demo initializes `.state/v5-demo-workspace` from the five synthetic fixture repositories. It uses SQLite, no Docker or live services. If Node or Java is missing, those files appear failed/partial; Python analysis and inventory still operate. Never copy proprietary source into this unauthenticated demo workspace. If port occupied choose `--port 8767` and open that port. Stop with Ctrl+C; state and workspace persist. Use a new state file for a clean demo rather than deleting a database.

Open another PowerShell terminal in project root. Demonstrate automatic onboarding:

```powershell
New-Item -ItemType Directory -Force .state/v5-demo-workspace/new-repo
@'
@app.get('/health-check')
def check():
    return 'demo'
'@ | Set-Content -Encoding utf8 .state/v5-demo-workspace/new-repo/app.py
```

If Windows PowerShell 5 adds a UTF-8 BOM, use PowerShell 7 or save as UTF-8 without BOM (V5 accepts UTF-8 BOM). The new repo and `GET /health-check` candidate appear automatically after scheduled reconciliation. Modify the file to change the route; observe replacement without a rescan button. Delete only this created synthetic repo to show removal:

```powershell
Remove-Item -Recurse .state/v5-demo-workspace/new-repo
```

The browser polls every two seconds and the worker checks every three seconds; actual duration depends on scan time and load. In the graph select POST /orders, switch incoming/outgoing/both, select PM/PO or Engineer, choose Korean, play/pause/step, inspect evidence. Unsupported Rust is intentionally visible. The relationships are candidate paths, not production execution.

## 4. Scan synthetic directory without the UI

```powershell
python -m v5.cli once --root v5/fixtures --state .state/v5-once.sqlite --output .state/v5-snapshot.json
python -m v5.cli once --root v5/fixtures --state .state/v5-once.sqlite
```

Second scan reuses parsed files. The output flag creates a new file only. `watch` continuously reconciles, without browser. The state path is bound to its provider scope; do not reuse for different organisations or roots.

## 5. Restricted GitHub pilot (only after internal approval)
Reuse the V3 read-only GitHub App setup documented in docs/15 and 27. Installation access must cover approved repositories. Install dependencies (`python -m pip install -r integrations/github/requirements.txt`); configure `ATLAS_GITHUB_API_BASE`, `ATLAS_GITHUB_ORG`, `ATLAS_GITHUB_APP_ID`, `ATLAS_GITHUB_INSTALLATION_ID`, `ATLAS_GITHUB_PRIVATE_KEY_FILE` using approved secret management. Do not paste credentials in chat. Use a protected restricted state directory outside any UI root, and restrict the operator account. Source is acquired at commit SHA, all eligible repos auto-discovered, acquisition limits enforced, unsupported stacks reported. The pilot retrieves source again during inventory reconciliation but reuses AST results; incremental blob download and scalable rate limits remain future work. Large/truncated repos show unavailable rather than being misrepresented as complete. No private data is published to the V4 or V5 demo UI. Restrict the metadata outputs as proprietary information.

```powershell
python -m v5.cli github --acknowledge-restricted-pilot --repository-id 123456 --state D:/protected/atlas.sqlite --output D:/protected/inventory-snapshot.json
python -m v5.cli github-watch --acknowledge-restricted-pilot --repository-id 123456 --state D:/protected/atlas.sqlite --interval 900
```

The watch process runs until stopped, with scheduled reconciliation. To add event-driven triggering, configure an approved internal HTTPS ingress to accept GitHub App webhook deliveries and invoke the following bridge with **original raw request bytes** and headers, under the same protected state and installation environment. Configure `ATLAS_V5_WEBHOOK_SECRET` securely. Do not log payloads or secrets. The bridge validates HMAC, installation and delivery ID and records the dirty signal; the running worker processes it. No production webhook receiver is deployed in this package. Example command (placeholder values):

```powershell
python -m v5.cli webhook --state D:/protected/atlas.sqlite --body D:/protected/raw-body.json --signature 'sha256=<header>' --delivery '<delivery-id>' --event repository
```

Use real approved repository IDs in place of the example ID. Repeat the repository option to select several. Use the all-authorized option only for an approved wider scope. The protected database is bound to its provider and selected IDs. Use a new protected state path when changing scope. See the [GitHub App security and test guide](docs/43-GITHUB-APP-SECURITY-AND-E2E.md).

Prefer streaming the raw body to stdin via a trusted bridge; avoid writing request payloads to disk. `repository`, `installation`, `installation_repositories`, `push` supported as dirty signals. Polling reconciles missed events. Repeated failure leaves restricted reads unavailable until successful scan. Do not automatically retry hard limits aggressively; tune approved acquisition bounds/rate budgets before organisation-wide scaling. Individual engineer ACL/SSO, production network ingress and graph publication remain mandatory gates.

## 6. Approved model adapter
Default `--explain` returns deterministic explanations and makes no network calls. To test the real transport **only after corporate approval**, configure `ATLAS_V5_AI_APPROVED=yes`, `ATLAS_V5_AI_URL` (approved HTTPS JSON chat endpoint), `ATLAS_V5_AI_ORIGIN` (exact scheme/host/port), `ATLAS_V5_AI_MODEL`, `ATLAS_V5_AI_KEY` (secret injection). Example with synthetic data:

```powershell
python -m v5.cli once --root v5/fixtures --state .state/v5-once.sqlite --explain --language ko --output .state/ai-explanation.json
```

The approved endpoint must implement the chat-completions-like JSON contract. The adapter sends selected labels, kind, status and entity IDs, not raw source. Output citations must refer to the supplied IDs; rejected/failed model output falls back to deterministic. Citation validity is not semantic verification. The demo UI deliberately uses deterministic EN/KO only. No live LLM call was tested here. See 29 and 38 for production RAG design.

## 7. Regression and full-stack verification

```powershell
python -m unittest discover -s tests -p 'test_*.py' -v
python -m v5.export_demo demo/v5-offline.html
```

Browser tests require Playwright and a Chromium installation; set `CHROMIUM_PATH` to its executable. On corporate machine prefer native browser tests against the running loopback server. See `V5-TEST-RESULTS.md` for actual test environment and limitations. V4 full-stack unchanged: configure `.env` from `.env.example`, run `docker compose up --build` and `python tests/smoke.py` after services healthy. Full Docker/Maven integration not verified in the current environment. Do not present V5 as a production deployment. A future approved migration moves V5 state into PostgreSQL/Neo4j and integrates the new graph views into React, with SSO, continuous ACL sync, live model/telemetry, secure webhook ingress and scale tests.

## V6.1 source connection demonstration

The same local launcher includes **Settings → Source Connections**. Use the bundled simulated organization and select sample repositories to index in its separate store. See the [V6.1 onboarding guide](docs/42-V6.1-SIMULATED-GITHUB-ONBOARDING.md).

Settings also provides [public GitHub repository discovery](docs/44-PUBLIC-GITHUB-REPOSITORY-DISCOVERY.md). It requires access to api.github.com and uses no credentials.
