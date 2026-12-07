# V7 · Relationships, impact and data lineage

## How to investigate a change

Select the API or symbol under review. Who depends on this? traverses incoming cross-repository dependencies. What does it use? follows outgoing edges. A result gives the hop count, neighboring repository and relationship type. The first shortest path is retained for each reached repository. No result means no resolved match within this view. It cannot establish that the proposed change is safe.

The lineage card lists candidate reads, writes, declared dependencies, imports, access decorators and tests with links to their underlying entities. A table name alone does not establish database identity or data ownership. In particular, a writer and a reader of a common table may participate in separate environments. Confirm database, schema and deployment before using these candidates for compliance decisions.

## Resolution rules

| Dimension | Evidence | Unknowns |
|---|---|---|
| Java | Parsed method owner and declared receiver field type | Inheritance, runtime dispatch, overloaded methods and dependency injection |
| TypeScript | Named class methods, typed parameters and direct function calls | Structural typing, barrel exports, aliases and dynamic imports |
| Python | Function symbols, class methods, annotated receivers, direct calls | Monkey patching, import aliases and reflection |
| HTTP and events | Unique literal route and method, or a publisher and consumer topic | Gateway rewrites, broker identity, environment and actual invocation |
| Data | SQL CREATE TABLE and read/write phrases in SQL and literal Python execute calls | Dialect-specific syntax, quoted names, dynamic statements and column-level transformations |
| Dependencies and controls | Package manifests, Python imports, test names and selected access decorators | Transitive versions, executed test coverage and effective authorization |

The provider does not execute checked-out application code. Facts reuse a repository, content, path and analyzer-version key. Resolution runs on the authorized graph. Ambiguous or missing target candidates remain unresolved. A hidden node is never used as a traversal bridge. The impact search is limited to eight hops and 100 repositories. Up to 500 resolved and unresolved records are returned in each list. ATLAS semantic analyzer revision 3 invalidates earlier cached parser output.

## Regression procedure

Run tests/test_intelligence_release.py for typed Java, Python and TypeScript call sites and the front → pay → database example. Repeat with the payment repository removed from the projection. The impact result must disappear. Evaluate precision against approved independently labelled systems before accepting additional languages or using these links in release decisions.
