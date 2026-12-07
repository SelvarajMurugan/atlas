# From a GitHub organization to a customer journey

## Try it locally in three minutes

1. Open [the journey map](http://127.0.0.1:8766/workspace#journeys). A guest sees Local samples. This means the running application has no personal GitHub session. The organization name atlas-sandbox belongs only to the simulated installation.
2. Select customer-web. The indexed browser route is /orders. Open [the sample Orders page](http://127.0.0.1:8766/sample/orders) and submit the sample order. The local illustration displays a synthetic 202 response. It does not execute the repository or contact Billing. Follow the return link.
3. Read the candidate architecture from left to right. Select orders-api, or hover over its service tile. The incoming side shows UI.submitOrder calling POST /orders. The outgoing side shows create_order calling POST /fulfil. Select either connection. The file and line buttons move the evidence inspector to that exact call or handler. Incoming and outgoing counts represent source links, never customer traffic.
4. Use View sequence to step through the dependency chain. Under Change impact select Who depends on this? for callers or What does it use? for dependencies. Billing is the final illustrated service. A Billing change could affect Fulfilment, Orders and the customer UI. Check the source and runtime evidence before assigning release risk.
5. Hover or focus the question marks for contextual help. Open [Implementation status](http://127.0.0.1:8766/workspace#progress) to compare completed local work with pending enterprise checks. The scan time and inventory come from the active snapshot. Phase descriptions are release records updated alongside the documentation.

## What is an organization here?

A GitHub organization is a namespace that owns repositories. One organization may contain several unrelated products. A repository may contain several services, or no running application. The hierarchy in Atlas is provider → organization → authorized repositories → entry routes and endpoints → methods and evidence. A customer journey can cross multiple repositories. A deployment URL belongs to an environment and application. It cannot be calculated safely from a repository name.

| Where you start | What Atlas can show | When something is missing |
|---|---|---|
| Local samples | Five illustrative repositories, including an intentionally partial Rust example | Use the local example for training. Do not put private code in its workspace. |
| Simulated GitHub | Only the bundled repositories selected in Settings | Save a selection. Missing services may shorten the path. |
| Public lookup | Public GitHub.com organization inventory with pagination | A public organization may still have private repositories. This lookup never indexes source. |
| Protected gateway | Permitted organizations and their indexed repositories under the signed-in identity | Reauthenticate. Ask the repo owner for read access, then ask the administrator to check installation and Atlas grants. No private inventory is disclosed on denial. |

## How identity reaches GitHub

The crawler and the viewer have different identities. An approved GitHub App installation authorizes repository indexing. The corporate gateway authenticates the person. The restricted reader checks the signed claim and operator policy as described in chapter 54. An optional GitHub App user token further narrows that intersection. Configure githubUser on the viewer in the restricted policy only. Example values below are placeholders.

```json
{"githubUser":{"id":12345,"api":"https://api.github.com","tokenFile":"/protected/users/12345.token"}}
```

An approved authorization service provisions and refreshes the token file. The reader verifies the numeric GitHub user ID, checks accessible organization installations and paginates the [repositories available to that user for each installation](https://docs.github.com/en/rest/apps/installations). The current implementation supports one API host per linked user. Only explicit pull access matching the installation, host, Atlas repository grants and current signed claims survives. Unknown identities, failed provider checks and missing permission information fail closed. Private viewers see their linked GitHub login when configured. The optional verification performs live requests during access checks. Budget for GitHub rate limits before enabling it at scale. There is no interactive GitHub OAuth callback or personal-token storage on the guest server.

To configure known application hosts, add serviceUrls to the protected source policy with approved HTTPS bases keyed by repository ID. Example — {"github:north:101":"https://orders.qa.example.invalid"}. Only visible repositories receive these values. Omit the field when routing is uncertain. For a multi-service monorepo, a repository-level base may be insufficient. Confirm gateway rules, deployment identity and route prefixes before publishing a URL.

## How a journey is discovered

A route is stronger UI evidence than a React dependency. Atlas identifies route declarations, client calls, service handlers, event producers and consumers, and selected database references. It follows a handler to the calls owned by that method. Cross-service candidates require a unique HTTP verb and literal path or matching event topic. A same-repository implementation and one matching OpenAPI declaration can be paired. Multiple potential destinations do not yield a certain connection.

| Step in this sample | Evidence | What remains unknown |
|---|---|---|
| /orders → submitOrder | Both exist in customer-web/src/orders.tsx | The sample has no click binding proving that this route invokes submitOrder. |
| submitOrder → create_order | POST /orders, customer-web/src/orders.tsx → orders-api/src/api.py | The actual deployed target and gateway rewriting |
| create_order → fulfil | POST /fulfil, orders-api/src/api.py → fulfilment-worker/src/api.py | Deployment revision and runtime success |
| fulfil → Billing.invoice | POST /billing/invoice, fulfilment-worker/src/api.py → billing-api/src/Billing.java | Which live request reached Billing and what it returned |

The source scanner does not install or execute each repository. Executing arbitrary repositories would require isolation, dependencies, environment configuration and test accounts. Use approved QA execution when runtime proof is necessary. Establish browser action ownership, propagate a trace context, align deployment versions, and compare request spans to source links. The workspace reports matching loaded request spans for an exact caller, target and operation. A matching hop does not prove that all steps occurred in the same customer session. Partial traces, missing revisions and sampling limit conclusions.

## API preview and safe testing

The preview selects the connection's verb, path, available base URL, request header names, JSON content type, declared bearer support and response codes. It supports inline OpenAPI 3 JSON metadata. Header examples and actual token values are excluded. If no contract is available, headers are labeled suggestions. The Orders response is an illustration. The password field is for dummy input only and clears on blur. A real endpoint call, payload editor and delegated token exchange require a separately authorized QA execution service. Never use a GitHub token as an application bearer token.

## Recommended next evidence

Prioritize one approved Samsung Account sign-in journey across the browser, authentication gateway and downstream services. Capture a successful attempt, an error and an MFA branch. Attach deployment aliases and a known trace to each path. Ask a product owner to confirm the business outcome and an engineer to validate the method chain. These reference journeys can then measure false links, missing steps and explanation quality without turning manual diagrams into a maintenance requirement.
