# Samsung Account · Sign-in reference journey

## Start the demonstration

Open [Samsung Account](http://127.0.0.1:8766/samsung-account) or choose Open sign-in journey in the [workspace](http://127.0.0.1:8766/workspace). The local build uses only bundled synthetic examples. It never calls Samsung Account, accepts a username, password or one-time code, or creates an authenticated browser session.

1. Select Successful sign-in and press Sign in. Inspect the session marker and audit record count.
2. Play the sequence, pause and select an individual step. Hover over a service or focus its button to inspect the corresponding method, source location, hash and code. Select either end of a contract in the API section. The [original API Explorer](http://127.0.0.1:8766/sign-in) retains the full V4 source and contract views.
3. Choose Invalid credentials. Verify that neither a session nor an audit success record was created.
4. Select MFA challenge and sign in. The challenge grants no session. Approve, reject or expire the illustrative second factor. Start a new run for each outcome. A challenge may be completed once and times out after two minutes. Real timeout or reuse invalidates the request. The Expire button simulates the expiry branch immediately.
5. Select Audit retry. A worker deliberately fails before the first write. The simulator retries delivery and sends a duplicate with the same event ID. The audit table must contain one row.
6. Switch the result explanation to Korean. Use Reduce motion for manual playback. The order of the visual steps is illustrative and the playback rate is independent of real service latency.

## Architecture and evidence

| Component | Source evidence | Role |
|---|---|---|
| Customer page | demo-account-web/src/SignIn.tsx | Sign In binds to handleSubmit. The UI calls signIn and dispatches a state update. |
| Gateway | v4-fixtures/demo-account-web/gateway.json | Declared sample gateway routes POST /api/auth/signin to the account BFF. |
| Account BFF | AuthController.signIn, AuthService.signIn, IdentityClient.authenticate | Relays the request to POST /internal/authenticate. |
| Identity and accounts | IdentityService.authenticate, AccountRepository.findByIdentifier, Account.java | Reads the account and checks validity and MFA flags. |
| Token service | TokenClient.issue, TokenController.issue, TokenService.issue | POST /internal/token returns a synthetic token in the fixture. |
| Completion and audit | AuthEventProducer.publish, AuditConsumer.onEvent, AuditService.record | Publishes and consumes demo.auth.completed. |

The reference snapshot contains five example repositories. The server checks the SHA-256 and line boundaries for 22 indexed entities and the declared gateway rule against the bundled files on every run. It pairs each HTTP hop with its declared operation. A changed source or stale snapshot version blocks the simulation. No repository code is evaluated. The sample snapshot, including its hashes, is a local baseline, not a signed production attestation.

The browser sends a scenario name to POST /api/demo/signin, not a network request to any of the three service paths. A follow-up sends only a short-lived opaque sample challenge reference and the selected simulated decision. Unknown input fields are rejected. Same-origin and size checks are inherited from the local demo. The production reader does not serve this simulator.

## What each result means

| Outcome | Local result | Session | Audit success records |
|---|---|---|---|
| Success | 200 | Five-minute marker | 1 |
| Invalid credentials | 401 | None | 0 |
| MFA pending | 202 | None | 0 |
| MFA approved | 200 | Five-minute marker | 1 |
| MFA rejected | 401 | None | 0 |
| MFA expiry simulation | 410 | None | 0 |
| Failed first audit delivery followed by duplicate | 200 | Five-minute marker | 1 |

Result codes in the table are application simulation values. The local HTTP operation returns 200 for a completed simulation and 409 for invalid or stale input. The sample OpenAPI operation declares 200, 400 and 401. MFA completion and expiry codes extend the example. The session marker, challenge decisions, local SQLite writes and worker retry are simulator behaviors. No actual password comparison, OTP verification, JWT issuance, Kafka delivery, Samsung database query or session cookie is performed. The worker is awaited so the displayed count reflects committed state. All records are in memory and cleanup occurs on subsequent requests or process exit.

## Live correlation and QA gate

Only the protected workspace uses authorized telemetry. For an approved deployment, configure the appropriate source's datadog or otlp settings from chapters 53 and 57. Add a signin profile inside that provider configuration. The following aliases and operations are illustrative. They must match the environment's approved service mappings and endpoint labels.

```json
{
  "signin": {
    "hops": [
      {"from":"web","to":"bff","operation":"POST /api/auth/signin"},
      {"from":"bff","to":"identity","operation":"POST /internal/authenticate"},
      {"from":"identity","to":"token","operation":"POST /internal/token"}
    ]
  }
}
```

Select Load recent traces in the restricted workspace. The matcher requires a connected sequence of parent spans in one trace, mapped to approved services and exact indexed revisions. Same-service internal spans do not create extra service hops. Missing permission for a required alias makes correlation unavailable. A different trace, sibling span, unknown endpoint or stale revision cannot complete the expected chain. The count is by distinct trace ID, not the number of matching span pairs. Uninstrumented gateways, sampling and different service naming may prevent a match. Configure the actual route through the gateway if it is separately instrumented.

A complete HTTP chain confirms only the observed calls. It cannot establish password correctness, customer identity, session validity or eventual audit delivery. A denied or challenged user should not reach token issuance. Use outcome-specific QA tests and verify the negative assertions against an authoritative result. Do not mistake missing spans for proof that no token was issued.

The remaining production gate requires approved test repositories and versions, an authenticated QA environment, authorized test identities, a mapped provider and known trace outcomes. Run all branches with non-customer fixtures. Check the gateway response, account read, branch decision, issued-session status, audit event correlation and revocation across two viewers. Keep sensitive trace identifiers in the approved observability platform. Record approval and measured results before calling the production journey verified.

## Verification record · 6 December 2026

The Python suite ran 111 tests. 110 passed and the Windows symlink creation test was skipped. Five Samsung-specific checks cover source tampering, all outcomes, challenge timeout and reuse, audit deduplication, and same-trace matching including negative cases. Headless Chrome passed at widths of 1440 and 390 pixels on the final build, including the three exact API paths, bilingual result switching, reduced motion and no external requests. The local page and source catalog returned HTTP 200. Live corporate validation remains pending.
