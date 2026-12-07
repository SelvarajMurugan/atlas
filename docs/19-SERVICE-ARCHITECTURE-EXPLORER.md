# 19 — Service architecture explorer

## Requirements
Every configured repository/service has an independent workspace: overview, routes and APIs, architecture, sequence, data and Kafka, dependencies, evidence, contracts/changes. Include frontend as a first-class service; event-only services have no fake REST endpoints. Architecture is a graph projection, never manually drawn per service. 

## Graph projection
Select all V3 nodes belonging to the service plus adjacent dependencies (DB/Kafka, other services). Classify UI, controller, method, HTTP client, data and messaging, preserving original evidence. Render a directed graph with local and external styling; support selecting a node and viewing evidence. Incoming/outgoing lists and reverse callers use the same graph; shared resources keep their original owner and show relationship direction. No graph data expansion across denied repositories; enterprise snapshot ACL remains the gate for the complete synthetic payload. 

## Experience
Service selector; concise summary and counts; internal architecture distinct from whole journey; source inspector; use scrollable SVG or responsive canvas; no unlabeled edges. Avoid rendering every node in large graphs at once in future enterprise mode. 

## Acceptance
Each of five sample services selectable, frontend and audit included, no fake APIs on audit, Identity shows account DB and outgoing Token/Kafka; BFF shows incoming web and outgoing Identity. Graph reacts to added/removed V3 nodes. Data, dependencies and source tabs derived from snapshot. Runtime remains synthetic replay in V3, not validated by architecture projection.
