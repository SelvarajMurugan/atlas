# Phase documentation and release evidence

This guide applies when work on a future phase is approved. V5 is the local foundation. V6.1 adds a simulated GitHub administration workflow to the same application. Further V6 work and V7–V8 remain pending.

## Before implementation

- Add a phase entry to this document, recording status, date, scope, owners or roles, decisions, dependencies, and how the phase will be accepted.
- Add a phase plan under docs when the scope warrants its own file. Record the user problem, audience, intended change, alternatives, boundaries, and migrations or rollback paths.
- Update the master architecture and requirements traceability when a decision changes a component, trust boundary, capability, or requirement. Maintain prior phase history and label changes in status explicitly.
- Decide how to verify old entry points and data alongside the new behavior. Include the same-app navigation and sample-only boundary where applicable.

## Before calling a phase complete

- Update the implementation ledger with what shipped, what was verified, and what is blocked or deferred. Link to tests and exact evidence where useful.
- Update the runbook for actual setup, environment assumptions, credentials handling, local launch, data migration, and rollback. Avoid storing credentials or production data in the docs.
- Update the product proposal when the audience, use cases, AI capabilities, evidence, or pilot readiness changes. Mark claims as verified, planned, or blocked.
- Record the environment, dependency versions, commands, test counts, exclusions, and remaining known gaps. Distinguish browser results, unit tests, mocked integrations, and approved live verification.
- Check the docs index and relative links. Keep the application runnable from its documented entry point and preserve independently useful phase records.

## Phase register

| Phase | Status | Documentation |
|---|---|---|
| V1–V4 | Historical design and sample implementations | Design documents 00–23 and retained source |
| V5 | Standalone sample demo verified. Unified navigation and shared brand applied. Enterprise deployment and corporate AI pending validation. | [Proposal](39-PRODUCT-PROPOSAL.md), [runbook](../V5-RUNBOOK.md), [implementation ledger](37-V5-IMPLEMENTATION-LEDGER.md) |
| V6.1 | Simulated GitHub onboarding implemented locally. Corporate pilot and organization-wide onboarding remain pending. | [V6.1 implementation](42-V6.1-SIMULATED-GITHUB-ONBOARDING.md) |
| V7 | Pending approval | Add plan when scoped |
| V8 | Pending approval | Add plan when scoped |

## Template for a future phase entry

1. Phase, status, date, owners and approval.
2. User problem, target roles and outcomes.
3. Scope, exclusions, dependencies and previous behaviors to preserve.
4. Architecture and decision links, including permissions, data and AI boundaries where applicable.
5. Implementation details, setup, migration and rollback.
6. Test evidence, acceptance results and open blockers.
7. Follow-up and links to changed proposal, runbook, architecture, and ledger pages.

Further V6 work is on hold pending review of the [V5 scope audit and remaining gates](45-V5-SCOPE-AUDIT-AND-V6-HOLD.md).
