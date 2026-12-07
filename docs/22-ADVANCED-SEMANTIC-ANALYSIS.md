# 22 — Advanced semantic analysis

## Design decision
Retain tested V3 legacy resolver and public APIs. Add an independent parse-only semantic catalogue based on JDK Compiler Tree API and TypeScript Compiler API. V4 fixture overlay is isolated from V3 regression inputs; no build scripts, repository dependencies, annotation processors or application code execute. No external lookup or AI calls.

## Java
Extract qualified class names, implemented interfaces, fields, method signatures, parameters/return types, argument counts, literal types, annotations, Servlet literal mappings, direct calls and constructor expressions. Resolve candidate same-repository field receiver target by declared type, then unique implementation if exactly one compatible class, and method arity; use simple literal type filtering when supported. If multiple candidates or missing types, report unresolved/ambiguous. This is bounded semantic candidate analysis, not compiler-grade symbol resolution, Spring runtime bean selection, overload conversion or interprocedural data-flow. Preserve original V3 verified graph separately.

## React / TypeScript
Discover JSX Route and explicit navigation calls, function/arrow names, method/property API calls, Redux `dispatch` / `createAsyncThunk` patterns and request paths; use static syntax only, no imported repository code evaluation. Dynamic path/dispatch symbols unresolved. 

## Versioning and integration
Additive `snapshot.v4` includes semantic facts, evidence and version ID; original snapshot graph remains compatible. Worker CLI option enriches output after V3 scan. Docker includes extra source workers and synthetic overlay. Separate standalone offline HTML generated from same JSON. Existing enterprise UI links to V4 explorer in demo mode; live explorer reads permitted snapshot via current REST endpoint. No private data publication.

## Acceptance
Overload and interface candidates on synthetic fixtures, ambiguous handling, Servlet declaration detection, UI routes and Redux patterns, no comment/string false positives, source offsets correct; preserve V3 regression suite. Full compiler binding, complex control flow, advanced servlet dispatch, gateway config dialects and private repository acquisition pending.
