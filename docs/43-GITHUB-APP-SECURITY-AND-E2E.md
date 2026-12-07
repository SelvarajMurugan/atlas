# GitHub App security and end-to-end verification

## Who authorizes what

An authorized GitHub organization administrator approves and installs the Atlas GitHub App for the selected repositories. The managed operator service signs an App JWT with the App private key. It verifies the installation identity and organization with GitHub before requesting short-lived installation tokens. Repository reads use a token scoped to one repository with read-only contents and metadata. Inventory and repository access are subject to the installation permissions. Users do not give Atlas a personal access token. Future Atlas viewer sign-in and repository grants are separate from this service integration.

See [GitHub App installation authentication](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/authenticating-as-a-github-app-installation) and [GitHub App installation](https://docs.github.com/en/apps/using-github-apps/installing-your-own-github-app).

## Operator deployment boundary

- Use an organization-approved GitHub App, an approved API host, and selected repositories first. The browser accepts only simulated settings at localhost. Configure the real restricted workflow through the approved operator environment and keep that environment separate from the demo.
- Inject the App key from the organization's secret manager into a file readable only by the authorized service account. The existing adapter reads the file reference. Use an approved restricted runtime and filesystem ACLs for the key, SQLite state, and exports. Treat repository names, routes, identifiers, and source metadata as sensitive. Use approved rotation and revocation procedures.
- Configure the organization, App ID and installation ID separately from the key reference. Do not paste key material or tokens into the Atlas demo, chat, or shell history. There is no credential entry on the simulated settings page.
- Pass an explicit selected repository scope. Each scan verifies that the installation matches the configured organization and is not suspended. The adapter uses an explicit repository-ID set or an explicitly approved all-authorized scope. It binds the state database to the provider and selected IDs.
- Read a pinned commit and validate blob content against Git's object hash. Recheck GitHub inventory before publication. A failed verification invalidates the publication. The restricted operator workflow keeps private output outside the demo and uses deterministic explanations even if model credentials exist in the environment.
- Repository access through a GitHub App is service access. A production multi-user Atlas requires an authenticated enterprise surface that enforces the individual viewer's Git and organizational grants across lookup, diagrams, exports, and AI. The restricted operator workflow does not provide that surface.

## Local verification with a mock GitHub transport

The mocked endpoint checks App JWT signatures and the read-only token request. The test runs the existing HTTPS client request setup, GitHub provider, repository-scoped acquisition, and indexing through to restricted SQLite publication. It verifies selected-repository filtering, commit and evidence handling, absence of raw fixture source and tokens in the published snapshot, and withdrawal after repository access removal. It also verifies that a mismatched installation fails before token minting and withdraws the previous publication. No requests are sent to GitHub and this does not validate a live TLS endpoint or GitHub installation policy.

## Live pilot acceptance

1. Obtain written approval for the App and named pilot repositories. Confirm the approved API host, service identity, repository IDs, and protected key and data locations.
2. Run the restricted operator flow using the approved GitHub installation. Verify the organization and selected scope, a known route and commit, attributable request authentication, and that an out-of-scope repository is absent from the restricted results.
3. Have an authorized administrator revoke a designated test repository grant. Verify that the repository disappears from subsequent publication and measure the revocation delay. Verify unauthenticated and unauthorized users cannot retrieve any restricted results from the demo.
4. Before offering a multi-user product, verify independent enterprise identity and individual grants, tenant isolation, revocation for existing sessions, and scoped retrieval with separate test users. Run organizational security review and document the results. An approved model integration requires a separate review of evidence, prompt handling, and data disclosure.

See the [restricted operator runbook](../V5-RUNBOOK.md), [organization settings design](41-ORGANIZATION-SETTINGS.md), and [simulated onboarding guide](42-V6.1-SIMULATED-GITHUB-ONBOARDING.md).

## Windows verification record

All 18 targeted GitHub tests passed, including both mocked end-to-end tests. The full suite passed 80 of 81, with the existing symlink test blocked by Windows error 1314. Separate CLI checks confirmed that omitted or duplicate repository selections fail before state creation. Live GitHub authorization, TLS and installation validation, and enterprise viewer authorization remain unverified.
