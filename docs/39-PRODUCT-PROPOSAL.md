# Engineering Atlas product proposal

## 1. What is Engineering Atlas?

Engineering Atlas is a proposed internal product that turns engineering evidence into a navigable map of how software works. It connects repositories, files, symbols, APIs, service calls, dependencies, and candidate business journeys. A user can start at a customer capability and follow the path to an API contract or source line, or start at a service and explore its callers and dependencies.

The V5 local demonstration has two views under one application. Repository Intelligence automatically reconciles a synthetic workspace and supports incoming and outgoing relationship playback, role-based explanations, and evidence inspection. Sign In & API Explorer presents the bundled synthetic Samsung Account walkthrough, API contracts, service diagrams, and local simulation. A source-derived relationship describes what the scanner found or inferred. An observed runtime relationship would require approved telemetry linked to the relevant environment and release.

## 2. Why are we doing it?

Service knowledge is spread across source, API specs, notebooks, diagrams, tickets, telemetry, and people. Each source answers a piece of the question. During onboarding, design reviews, or incident triage, teams spend time collecting and checking those pieces. Manually maintained diagrams can lag behind code changes, and reviewers may miss cross-team dependencies when ownership is unclear.

Atlas aims to shorten that investigation by linking each claim to evidence and showing scan coverage and uncertainty. Automatic inventory and reconciliation reduce routine catalog maintenance. Engineers still decide what the evidence means, and owners still make policy, release, and incident decisions.

The proposal should be tested against real tasks. Measure how long an engineer takes to identify a caller or source line, how reliably the map represents known dependencies, and how often users can complete the task without another handoff. Compare against the current workflow on the same tasks before committing to organization-wide rollout.

## 3. Who is it for?

| Audience | Questions Atlas helps answer | Expected detail |
|---|---|---|
| Developers and new joiners | Where does this request enter? Which service handles it? How do I see the contract or the source evidence? | Routes, symbols, request and response shapes, line references, candidate paths |
| Leads and senior engineers | Who calls an API I plan to change? Which teams ought to review a change? | Incoming and outgoing edges, evidence status, dependency coverage, contract change signals |
| Architects | How is a journey distributed across services? Which calls are synchronous or event-driven? | Service boundaries, sequence diagrams, data movement, coverage by adapter |
| PMs and POs | What technical capabilities support this journey? Which dependencies could affect its delivery? | Plain-language functional overview, known dependencies, uncertainty and owner references when available |
| Directors and engineering leaders | Where are the largest visibility gaps, common dependencies, and areas needing cross-team coordination? | Scope and coverage summaries, evidence quality, critical dependencies and pilot outcomes |
| Platform, security, and operations teams | What data is used, who can see it, and where are the operational or security boundaries? | Provider scope, audit and permission decisions, data provenance, operational health |

Role-specific presentation changes wording and depth. Repository-level authorization must independently determine visibility for every result, diagram, export, and explanation. The local demo uses fixtures and is not an enterprise permission test.

## 4. How can it help the entire organization?

- **Discover systems across teams.** Approved Git providers can supply inventory and source metadata. Language and framework adapters publish their coverage and explicitly report unsupported or unavailable inputs. GitHub is an initial adapter; support for additional Git hosts depends on implementation and validation.
- **Find change impact earlier.** Walk upstream callers and downstream dependencies before changing a shared API, database contract, or event. Use source references and confidence to select reviewers and test cases. Treat the map as bounded by indexed scope and analyzer support.
- **Make onboarding repeatable.** Give a new engineer a service map, a starting route, and evidence-linked examples. Use the same view during support handovers and design reviews.
- **Improve cross-team collaboration.** Use shared vocabulary for systems, journeys, and candidate relationships. Where authorized ownership and catalog data exist, connect a finding to the group responsible.
- **Support incident investigation.** An approved observability integration could align traces and service changes with the map. Static source relationships alone cannot establish the cause of an incident or confirm deployed behavior.
- **Scale discovery without creating a second catalog to maintain.** Event signals and periodic reconciliation are designed to find additions, changes, removals, and missed events. Enterprise operation also needs rate controls, recovery, monitoring, and permission revocation tests.

Suggested pilot measures include time to answer a dependency question, route coverage against a curated reference set, precision of candidate links sampled by service owners, time from an approved repository change to publication, permission revocation delay, and user task success by role. Establish baselines, owners, and review dates before setting targets.

## 5. How can it help Samsung Account?

Start with a high-value journey such as Sign In. The current synthetic explorer follows three HTTP hops and shows Account Web, the BFF, Identity, Token, and Audit workspaces. Users can see where request fields change, inspect response contracts, compare success, failure and MFA paths, and follow the asynchronous audit consumer. The synthetic simulator exercises sample responses locally.

Examples for an approved pilot:

- Before changing the BFF authentication API, identify its UI caller, downstream consumers, impacted DTO fields, and reviewers. Compare the candidate map against known test or staging evidence.
- When investigating an MFA issue, inspect where the MFA outcome branches and which downstream work is expected for each outcome. Confirm deployed behavior with approved logs or traces.
- Before changing the audit event schema, review producers, consumer dependencies, and candidate async paths. Confirm the change with the owning teams.
- When onboarding, let an engineer follow the journey end to end, then open the relevant contract and source. Give PMs and POs the same journey in plain language with evidence links.

An enterprise pilot should request access only to approved repositories and metadata, establish repository grants and source handling with security and service owners, and exclude credentials, account records, customer payloads, and production API execution from the demo. No real Samsung Account repository or production traffic was used in the V5 launch.

## 6. What is the role of AI?

The scanner and evidence store establish what the system observed. AI can add a reader-facing layer: summarize a path, explain a contract in English or Korean, suggest possible business capabilities, and help answer natural-language questions by retrieving authorized evidence. For example, a PM could ask which components a Sign In change may touch, and an engineer could follow the cited route, handler, and contract. Any business capability inferred from code remains a candidate until validated.

An approved model integration should retrieve only evidence the user may read, send the minimum fields authorized for that provider, treat repository text as data, validate cited IDs, and surface missing evidence. A citation confirms that a reference exists. The referenced evidence must still support the claim. Operational checks should cover hallucinations, low-evidence abstention, authorization boundaries, information leakage, prompt injection from repository content, auditability, and quality in both languages.

V5 currently provides deterministic English and Korean explanations in the local UI. The source includes an optional approved-endpoint adapter for the restricted operator workflow. A live corporate model, production retrieval and permission enforcement, and enterprise model evaluations have not been verified in this environment.

## Proposal and decision

Request a scoped synthetic demonstration and service-owner review first. An authorized pilot can then validate a limited set of approved repositories and one agreed journey. Use reviewed coverage, access controls, operational cost, and measurable workflow improvement to decide whether to expand. For an executive walkthrough, open Repository Intelligence, explain evidence and coverage, then switch to Sign In & API Explorer and show a route, contract, and sequence.

| Available in the V5 local demo | Requires an approved pilot or further work |
|---|---|
| Automatic local sample discovery, candidate journey graph, directional playback, evidence, and deterministic English/Korean explanations | Real Git organization inventory and lifecycle checks, production permissions and revocation, and broader language/provider coverage |
| Synthetic Sign In API explorer, source-linked diagrams, sequence variants, and local simulation | Live Samsung Account source and authorized runtime evidence |
| One application and consistent branding on localhost | Enterprise deployment, security and scale validation, and guarded corporate AI |

See [master architecture](24-MASTER-ARCHITECTURE.md), [implementation ledger](37-V5-IMPLEMENTATION-LEDGER.md), [V5 runbook](../V5-RUNBOOK.md), and [phase documentation guide](40-PHASE-DOCUMENTATION.md).

For the proposed administrative experience and acceptance checks, see [organization and repository settings](41-ORGANIZATION-SETTINGS.md).
