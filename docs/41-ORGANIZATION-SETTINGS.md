# Organization and repository settings

## Status and purpose

Proposed enterprise product design. V5 exposes local sample views and a separate operator-only GitHub workflow. The sample application has no organization administration screen and does not publish private GitHub data. This design can be scheduled in a later approved phase.

Atlas should distinguish **provider access**, **indexing scope**, and **viewer access**. A provider grants Atlas access to a set of repositories. An Atlas administrator can select a narrower set for indexing. Each viewer can access only the information permitted by that viewer's enterprise grants. No setting may widen provider or viewer rights.

## Information architecture

| Setting | Administrator input | Product behavior |
|---|---|---|
| Provider connection | Provider type, approved host, organization slug, and installation selection | Verify the selected installation belongs to the intended organization. Display connection status, permission coverage, and the last successful check. |
| Repository scope | Selected repositories for a pilot, or all repositories authorized for the installation. Optional exclusions can narrow either scope. | Read repository names and stable IDs from provider inventory. Offer a searchable selector. A repository name or URL alone never grants access. |
| Repository policies | Optional archive, fork, visibility, and branch rules | Preview eligible and excluded repositories with a reason. Use the provider's default branch unless an approved policy overrides it. |
| Discovery and updates | Automatic onboarding policy, reconciliation interval, and optional approved webhook integration | Incrementally update indexed state based on verified signals and periodic inventory. Keep the last successful scan, next scan, and failure details visible to admins. |
| People and permissions | Enterprise identity groups, connection administrators, viewer access policy | Enforce tenant and repository grants across search, diagrams, exports, evidence, and AI. Treat role-based presentation as a display preference. |
| AI provider | Approved connection reference, allowed metadata fields, and model policy | Start with deterministic explanations. A separately enabled model can receive only authorized fields and must use evidence within the user's scope. |

Organization and host should be editable during setup. After binding a connection, changing identity or scope requires a verified transition and audit entry. Prefer the stable provider organization and repository IDs for storage, with slugs and names as display values. Keep repository IDs scoped by provider, installation, and tenant.

## Samsung Account onboarding example

1. An authorized organization administrator opens **Settings → Source connections → Add connection**, selects GitHub, and enters the approved host and organization slug.
2. The administrator selects or completes an approved GitHub App installation. Atlas verifies the organization identity and repository inventory using server-side authentication. The settings page stores a reference to managed configuration. Private keys and installation tokens remain server-side.
3. Atlas lists the eligible repositories. The admin chooses **Selected repositories** for the initial Samsung Account pilot, previews the scope, and selects the approved service repositories. Scope errors explain whether the installation lacks access, an Atlas filter excluded a repository, or validation failed.
4. Atlas indexes the selected scope and reports scan status, unsupported inputs, evidence coverage, and timing. The dashboard reads the authorized results once the publication is ready.
5. After pilot approval the organization can enable **All authorized repositories**. Atlas automatically onboards a new repository when it appears in the installation inventory and passes the configured rules. A selected-repository pilot continues to honor its explicit selection.

A repository inside the GitHub organization is eligible only when the installation can see it. When a GitHub App installation covers selected repositories, an administrator must grant access to additional repositories through the provider before Atlas can discover them. Atlas should show that distinction in the scope picker and onboarding status.

## Lifecycle and operational behavior

- **Rename or transfer.** Resolve continuity by stable identity. Recheck eligibility on a transfer. Update display names and invalidate references if the repository leaves scope.
- **Removal or access revocation.** Stop publishing affected results when authorization is revoked. Remove affected graph, evidence, search, exports, and AI retrieval from visible results. Handle retained data under the approved retention policy.
- **Missed, duplicate, or out-of-order events.** Verify and deduplicate deliveries, use them as scan signals, and reconcile periodically against the authoritative inventory. Update the visible snapshot coherently.
- **Rate limits, partial inventory, and provider outages.** Use bounded retries and backoff. Show the last successful reconciliation and distinguish unknown authorization from a verified empty inventory. Treat permission freshness as a publication condition.
- **Multiple organizations.** Give each organization connection, state, audit trail, and secrets references its own tenant scope. Test same repository names and IDs from different hosts and organizations.
- **Disconnect.** Confirm administrative intent, stop jobs and webhook processing, revoke or remove the managed connection, withdraw visible data, and apply the configured retention policy.

## Acceptance evidence

- Connect an approved sample organization. Show only installation-authorized repositories and expose permission or provider errors clearly.
- Use selected-repository and all-authorized modes. Verify that selecting a repository outside provider scope fails and a repository outside the Atlas allowlist stays unindexed.
- Add, update, rename, remove, and revoke access to a test repository. Verify inventory, published APIs, search, diagrams, exports, and AI visibility. Verify periodic reconciliation when webhook delivery is missed.
- Verify an administrator cannot connect an unapproved host and a viewer cannot manage connections or recover restricted results indirectly.
- Verify retry, partial inventory, duplicate deliveries, tenant isolation, audited changes, and absence of secrets from logs, URLs, and browser storage.

## Current V5 reference

The GitHub pilot CLI takes organization, app, installation, and key-file references via environment configuration. It uses restricted state and keeps its results outside the sample UI. See the [V5 runbook](../V5-RUNBOOK.md). The [product proposal](39-PRODUCT-PROPOSAL.md) explains the pilot rationale, and the [phase guide](40-PHASE-DOCUMENTATION.md) records implementation and verification when a phase is approved.

GitHub references: [Installing a GitHub App](https://docs.github.com/en/apps/using-github-apps/installing-your-own-github-app) and [Authenticating as a GitHub App installation](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/authenticating-as-a-github-app-installation).
