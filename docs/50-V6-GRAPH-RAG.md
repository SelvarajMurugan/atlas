# V6 · AI intelligence and bilingual retrieval

## User experience

Open Intelligence workspace, select a journey or source entity, choose a stakeholder perspective and English or Korean, then press Explain. An optional keyword such as invoice changes the retrieval root. The search matches source labels and kinds, so translated terms do not necessarily match English identifiers. Citations open the indexed file, line and revision. The answer distinguishes deterministic output, deterministic fallback and unverified model generation.

## Retrieval and disclosure

1. The server authenticates the caller, loads current grants and projects the graph. The browser submits a graph version, entity ID, optional keyword, language and role. The selected role changes wording only.
2. The search ranks words against visible labels. Breadth-first traversal selects at most 20 entities across six levels. The graph includes directed call, event, data and handler evidence. Unrelated file containment is excluded from function-level searches. Empty results do not trigger generation.
3. The deterministic path suggests a likely business activity from a route or event and names the related repositories. These suggestions are hypotheses. The corporate model receives entity IDs, kinds, statuses, bounded labels and directed relationships. The free-form query, source bodies, repository file paths from evidence records, trace attributes and credentials stay out of the prompt. Labels can still contain sensitive metadata. The built-in pattern filter is incomplete and requires corporate DLP review.
4. Prompt policy atlas-graph-1 requests a purpose, answer and citation list. Atlas checks lengths, target-script presence, inclusion of the selected evidence root and citation membership. The model cannot change the graph or permissions. Provider failures and invalid answers fall back to deterministic evidence. Unsupported factual claims can still pass citation validation.
5. Restricted answers are released only after a second permission and graph-version check. No response cache is shared between users.

## Approved deployment

Only the restricted reader can use live AI in the workspace. Both source policy allowAI=true and ATLAS_V5_AI_APPROVED=yes are required. Inject ATLAS_V5_AI_URL, ATLAS_V5_AI_ORIGIN, ATLAS_V5_AI_MODEL and ATLAS_V5_AI_KEY through the managed service environment. Use the exact approved HTTPS origin, an approved chat-completions-compatible JSON gateway and restricted outbound networking. Redirects are disabled. The application expects choices[0].message.content containing JSON. The request timeout is 20 seconds and the response cap is 200,000 bytes. The sample launcher clears integration configuration. Never put secrets in Settings, test fixtures or archives.

## Evaluation

Run the bilingual tests in tests/test_intelligence_release.py. The fixture exercises the real request builder with a controlled response in both languages, an invalid citation, an unavailable gateway and a denied repository. This is a contract evaluation. For live sign-off, evaluate approved examples of Sign In, account recovery and multi-factor authentication in both languages. For each answer record entity version, expected action, supported dependencies, unsupported claims, evidence precision, language appropriateness, redaction and latency. Obtain independent Korean and English reviewer judgments. Reject any permission leak. Keep approved evaluation records outside the public sample tree.
