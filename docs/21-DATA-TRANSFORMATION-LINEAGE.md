# 21 — Data transformation lineage

## Requirements
Show source and target DTOs, field name/type, transformation, evidence and execution confidence. Do not infer field-level mapping simply because names match. Never display actual credentials, tokens or customer records. DB and Kafka explorers are metadata only.

## Discovery design
Java AST extracts record components and declared fields; identify explicit constructor arguments of the form `new Target(source.field(), literal)` and match to target record component order. Support direct field access/getter-like simple method names as candidates. Literal values represented by type or safe placeholder, not arbitrary sensitive literals. MapStruct, converters, reflection and mutable setter sequences are not resolved in the pilot. Candidate mapping tied to enclosing method, not automatically claimed part of Sign In. UI API request/response transformation coverage depends on source facts.

`dtoTypes[]`, `fieldMappings[]` include repo, class/method, target/source field names and evidence; `dataResources[]` project DB table and Kafka topic relationships from graph, with READ/WRITE/PUBLISH/CONSUME. Distinguish schema from actual stored data and async processing.

## Acceptance
Sample mapper explicit rename and enrichment detected; unmatched target constructor or dynamic expressions unresolved; DB/Kafka views show real graph links; no credentials or real runtime payloads. Field-level lineage for every service remains a coverage target, not a guarantee.
