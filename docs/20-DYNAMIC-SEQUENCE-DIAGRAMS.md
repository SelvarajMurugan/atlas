# 20 — Dynamic sequence diagrams

## Requirements
Journey-wide playback and service/API-specific sequence view. Request, return, guarded and async steps distinguishable. V3 execution variants are static branch projections, not observed traces. No claim that source lexical order proves runtime ordering. 

## Algorithm
Use V3 `variants[].steps` and edge identifiers to select the subtree rooted at an operation node. For each entry track node/edge/depth, stop at the end of the selected activation; include the outgoing caller only where supported by the source relationship. Return steps reverse synchronous edges; async consumer path separate; no synthetic return from Kafka consumer to UI. For service-only workspaces choose an API or entry node and scenario. If a variant does not reach that API, show empty state rather than fabricate a sequence. Candidate V4 semantic relationships are available separately, not mixed with verified baseline edges.

## UI
Show participants, ordered labeled arrows, guards, source references and active step. Play/pause, previous/next, reset and scenario switch. Honor reduced motion; use step navigation without autoplay. Scroll for large diagrams. 

## Acceptance
Successful Identity sequence includes DB and Token; failure/MFA excludes token issuance; async sequence includes consumer only in async variant; API with no selected branch has empty-state; sequence updates from changed graph. All steps carry evidence or clearly labeled derived return. Runtime alignment deferred until live instrumentation.
