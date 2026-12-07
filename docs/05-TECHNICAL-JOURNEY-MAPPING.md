# 05 | Technical journey mapping
## Goal
Start at a business action, not a guessed backend service. Separate the static possibility graph, selected scenario projection and observed runtime sequence. A scenario is not a proof of runtime behaviour.

## Algorithm
1. Select a UI event root using a reviewed journey seed (e.g. JSX Sign In binding). Resolve handler and internal calls via source symbols.
2. Traverse outgoing call relationships sorted by source order. Match cross-service HTTP endpoints with service identity and verb/path. Follow controller to service and local calls. Track stack for synthetic return arrows; do not imply a Java method return value if no mapping evidence exists.
3. Evaluate known branch guards against explicit scenario choices. When a selected branch returns early, suppress later sibling calls. Unknown conditions expose alternate paths rather than guessing; arbitrary program semantics are out of scope for POC.
4. Represent DB reads/writes as dependencies of calling method. Represent Kafka publish as caller event; consumer execution is a separate async projection, not a synchronous response requirement.
5. Unwind call stack and show return to parent, then UI dispatch/state mapping. Distinguish derived control-flow return arrows from directly extracted calls.
6. Detect cycles via visited stack and enforce depth/node caps. Mark truncation. Attach provenance to all steps; compute warnings and snapshot version.

## Scenario definitions (synthetic)
Success: account read, authentication checks do not trigger early return, token request, event publication, response mapping. Invalid credential: condition `!account.valid()` chosen true; early return; no token/event. MFA: first guard false, `account.requiresMfa()` true; challenge returns before token. Async: select producer-to-topic-to-listener continuation independent of original response. These guard choices are demo config, not Samsung policies.

## Runtime validation
Map service and resource names through approved aliases and deployed commit mapping. Attach sanitized observations only for matching environment/version. Partial traces, sampling and missing frontend correlation are explicit. Runtime adapter does not infer arbitrary method calls from parent/child spans. Imported synthetic spans in the POC are labelled replay, not Datadog production data.

## Review workflow
Lead checks entry binding, controller, call sequence, scenario conditions, error/response mapping, DB/Kafka and trace correlation. Review is tied to snapshot manifest; updated evidence invalidates approval. Reference journey fixtures provide independent expected edges and negative branch assertions. Future journeys can seed a new UI action and scenario rules without editing UI diagrams.
