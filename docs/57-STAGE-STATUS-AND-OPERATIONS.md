# Atlas implementation status · 6 December 2026

**Samsung Account update** — [Chapter 58](58-SAMSUNG-ACCOUNT-SIGN-IN.md) records the latest 111-test run, six local sign-in outcomes and remaining QA gates.

**Current decision** — Local acceptance passed. Enterprise release remains on hold. The public demo has no personal login or private source. The protected reader and gateway are separate deployments.

[Start with the journey map](http://127.0.0.1:8766/workspace#journeys) · [Open phase status](http://127.0.0.1:8766/workspace#progress) · [Manage sources](http://127.0.0.1:8766/settings/sources)

| Stage | Completed and checked | Pending before enterprise release |
|---|---|---|
| Identity and organizations | Guest identity, scope selection, linked GitHub App user inventory adapter, numeric user and organization checks, signed grant intersection. Mock GitHub tests passed. | Corporate gateway, GitHub App consent, account provisioning, authoritative entitlement renewal and API budget. |
| V6 | 56 of 56 local bilingual checks passed across four sample journeys, seven roles and two languages. A denied search returned no citations. | Approved model deployment, independent semantic evaluation and DLP review. |
| V7 | Direct column mappings, ambiguous and hidden scope rejection, source-linked methods, combined implementation and OpenAPI metadata. | Wider SQL dialects and transformations, real service identity, measured precision and route-to-click proof. |
| V8 | Guided architecture, two-way service inspection, request preview, help, stakeholder controls and phase progress. Chrome tested at 1440 and 390 pixels. | Formal usability, assistive technology, huge inventories and selected real stakeholder trials. |
| V9 | Two provider formats, matching span counts, unknown-resource masking, stale-file denial and trace validation. | Approved live Datadog environment and known cross-service QA traces. |
| V10 | Signed viewer checks, stale scan denial, health reporting, fencing and encrypted restore that stays offline. | Live directory and GitHub integration, shared job infrastructure, multi-host failover, protected deployment and external security assessment. |

## Acceptance evidence

The earlier regression run discovered 106 Python tests. 105 passed and the Windows symlink creation test was skipped. The full run took 69.343 seconds. The separate desktop and mobile journeys verified hover inspection, incoming and outgoing method selection, sample response, token clearing and absence of the dummy value in observed requests. Both DOM suites passed. The automatic onboarding run observed five → six → five repositories, including a route replacement. HTTP 200 was observed on the main workspace, Repository Intelligence, Settings, Sign In and snapshot. The active sample snapshot contains 34 nodes, 38 edges and four candidate journeys. The Rust example remains deliberately partial. The earlier 5,000-repository synthetic load measurement is documented in chapter 55. Docker Desktop still returned HTTP 500. No private or publicly exposed service was launched.

## Run the new checks

Use Python 3.12 or a Python 3.11+ build with SQLite serialize and deserialize support for recovery. Install the declared cryptography dependency in a protected virtual environment. Run commands from the source root after the documented Java and TypeScript setup.

```text
python -m v5.evaluation
python -m unittest discover -s tests -p "test_*.py" -v
node tests/journey-browser.cjs
node tests/workspace-browser.cjs
```

The browser suites require the running local sample on 8766, playwright-core 1.55.0 and CHROMIUM_PATH pointing at approved Chrome. The evaluation command uses bundled samples and deterministic rules by default. Its optional --approved-gateway flag requires the chapter 50 configuration. That option sends bounded sample evidence in 56 separate model calls and reports fallback as a failed case. The report stores checks, not model answers. Check semantic accuracy with reviewers independently.

## Data lineage limits

Column mapping applies only to direct INSERT INTO table (columns) SELECT columns FROM table statements with plain identifiers and equal column counts. Both tables must resolve uniquely and the transformation file must be visible. Expressions, stars, joins and aliases are not treated as proven column transfers. Select a mapping to inspect the transformation evidence. The dependency traverses from the destination to the input, while the printed column arrow follows the copied data.

## OpenTelemetry file adapter

A trusted collector may atomically publish a single [OTLP JSON export](https://opentelemetry.io/docs/specs/otlp/) per source in a service-controlled directory. Add an otlp object to the protected source containing path, environment and services, and set ATLAS_OTLP_APPROVED=yes. Use an absolute path to a regular JSON file. This option takes precedence over Datadog. The file must be at most four million bytes and modified in the last fifteen minutes. At most 300 mapped spans are processed. File freshness does not prove individual spans are recent. Use a rolling collector export and dedicated tenant directories.

The adapter reads service.name, service.version and [deployment.environment.name](https://opentelemetry.io/docs/specs/semconv/resource/deployment-environment/), hexadecimal IDs and nanosecond timestamps. It validates revisions and delegates to the same trace normalizer as Datadog. No collector listener is opened. Uploaded JSON and arbitrary user-supplied paths are not supported. The protected file may contain sensitive data and must be secured even though the user-facing projection removes raw attributes.

## Encrypted backup and recovery drill

Provide an externally managed 32-byte binary key on a protected filesystem. Store the key separately from the archive. Choose new, protected output paths. The commands refuse to overwrite files. Example placeholders refer to an approved operator environment.

```text
python -m v5.recovery backup /protected/state.sqlite /protected/new.atlas --key-file /keys/archive.bin
python -m v5.recovery restore /protected/new.atlas /protected/recovered.sqlite --key-file /keys/archive.bin --expected-scope github:north:123:https://api.github.com:selected=101,102
```

The tool copies a consistent SQLite database into memory, checks integrity and encrypts it using AES-256-GCM with a fresh nonce. It is limited to 128 MiB of serialized state. Protect the source, memory, temporary storage, key and decrypted output using operating-system controls. Restore checks authentication and exact source scope, drops the writer lease, cached facts and published graph, and invalidates health. A fresh authorized reconciliation is mandatory. Do not point readers at the restored state until the inventory has passed. This is an operator recovery procedure, not automatic multi-host failover.

## Next release control

Keep chapter 56 as the visitor guide. Update this status ledger, the five React phase descriptions, the regression evidence, and the archive checksum manifest with each material change. Do not mark a provider live from a successful fixture test. Start the enterprise pilot with one known login journey and two test users with deliberately different permissions.
