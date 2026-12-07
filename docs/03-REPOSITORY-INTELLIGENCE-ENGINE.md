# 03 | Repository intelligence engine
## GitHub ingestion (target)
Create a read-only GitHub App: Metadata read, Contents read, optional Pull Requests read; subscribe to push, installation/repository changes. Install via administrator on approved repositories, not all organisation repos by assumption. Enumerate installation repositories with pagination. Record org/repo IDs, default branch, latest head, archive status and access epoch. Retrieve commit-pinned source using short-lived installation token from approved vault; no secret in URLs/logs. Verify webhook signature, deduplicate delivery ID, enqueue changed commit, reconcile periodically. Respect rate limit and retry-after. Revocation invalidates all derived data and cached results for affected repo.

## Extraction architecture
1. Classify repository/module by package manifest, Maven/Gradle and framework markers. Ignore binaries/generated/vendor/test fixtures as policy dictates; inventory ignored content and reasons.
2. Normalize project paths and service identity from approved configuration. Parse Java types/imports, mappings, method signatures, injection and call expressions using JavaParser and symbol solver; treat reflection/dynamic dispatch conservatively. Parse servlet annotations and deployment descriptors.
3. TypeScript Compiler API parses JSX route/event binding, Redux action/thunk/saga, fetch/Axios/wrappers, response state and navigation. Resolve imports and aliases using compiler config.
4. Extract clients and normalized `(serviceId, HTTP verb, route template, environment)`; resolve gateway/base path and config placeholders; compare contract types when available. Never join on route alone.
5. Data adapter extracts JPA/JDBC/MyBatis, entities/migration table names and read/write operations; unknown table stays unresolved. Kafka adapter extracts producers/listeners, topic placeholders, cluster scope and schema; separate producer publish from consumer execution.
6. Attach source file, start/end lines, commit SHA and content hash to each extracted entity and edge. Diagnostics capture unsupported constructs and ambiguous matches.

## POC supported patterns
The local scanner intentionally supports a bounded synthetic convention: JSX `onClick={handler}`, named TypeScript functions and `api.post('/path', ...)`, Redux-style dispatch and `authSlice` action definitions, Java annotated methods, typed fields, simple `receiver.method()` calls, `@FeignClient(name=...)`, literal HTTP mappings, JPA `@Table`, repository method calls, `@KafkaListener`, literal `kafka.send`, simple `if (...) { ... return ...; }` guards. Source extraction is regex and balanced-brace based, not general AST analysis. Explicit sample scenario guard choices are configuration, not automatically inferred semantics. Unknown calls are not guessed; unsupported scope noted in UI. Tests cover fixture syntax, not all real code.

## Incremental processing
Cache parsed records keyed by repository ID + relative path + source hash + analyzer version. Reuse unchanged file records; recompute resolver globally in POC to avoid stale cross-repo edges. In target, invalidate reverse dependency index, including callers of changed endpoint, topic and service aliases. Delete records absent in new scan. Compare stable node/edge IDs; publish graph delta with added/removed/changed IDs. Cache invalidation includes access epoch and environment configuration changes.

## Reliability and diagnostics
Per-file failures do not kill whole scan; preserve last valid published snapshot, show incomplete candidate. Record `UNSUPPORTED`, `AMBIGUOUS_TARGET`, `MISSING_CONFIG`, `UNRESOLVED_SYMBOL`, `PARSE_ERROR` and `ACCESS_REVOKED`. Bound traversal and scanner memory. Sandboxed parser, no code execution; prohibit symlink escape and secret file indexing. Benchmark corpus against manually curated reference edges, stratified by framework.
