<!--
Sync Impact Report
Version change: [TEMPLATE] → 1.0.0 (initial ratification)
Modified principles: n/a (first concrete version; all five principles newly defined)
Added sections:
  - Core Principles: I. Security by Default, II. Deterministic Execution Around
    Probabilistic Output, III. Provider (LLM) Independence, IV. Transparent and
    Auditable Behavior, V. Fail Safe, Recover Gracefully
  - Operational Constraints
  - Development Workflow & Quality Gates
  - Governance
Removed sections: none (template placeholders replaced)
Templates requiring updates:
  - .specify/templates/plan-template.md ✅ no change needed (Constitution Check
    section is dynamically populated from this file at plan time)
  - .specify/templates/spec-template.md ✅ no change needed (no constitution-specific
    placeholders)
  - .specify/templates/tasks-template.md ✅ no change needed (task categories are
    generic and already accommodate security/logging/error-handling tasks)
  - .specify/templates/checklist-template.md ✅ no change needed
  - .claude/skills/speckit-*/SKILL.md ✅ no agent-specific references found requiring
    updates
Follow-up TODOs:
  - TODO(RATIFICATION_DATE): Original adoption date unknown; set to today's date
    (2026-07-22) as the effective ratification date pending confirmation from the
    project owner.
-->

# Assess Kit Constitution

## Core Principles

### I. Security by Default

Every feature MUST treat security as a first-class, non-optional requirement, not an
afterthought bolted on before release. Secrets, credentials, and API keys MUST NEVER be
committed to the repository, logged, or echoed in prompts sent to any LLM provider.
All external input (user-supplied text, uploaded files, API payloads, LLM output that
will be executed or rendered) MUST be validated and treated as untrusted before use.
Least-privilege MUST guide every integration: components request only the access they
need, and elevated or destructive operations (data deletion, permission changes,
external sends) MUST require explicit confirmation or an equivalent guarded pathway.
Dependencies MUST be kept current with known-vulnerability scanning as part of the
review process before merge.

**Rationale**: Assess Kit processes assessment data and integrates with LLM providers;
a single leaked credential or unvalidated input path can compromise user data at scale.
Security cannot be retrofitted reliably, so it must be a gate at design time, not a
patch after incident.

### II. Deterministic Execution Around Probabilistic Output

LLM output is probabilistic and MUST be treated as such: it is a data source, never a
control-flow decision maker for correctness-critical logic. Every code path that
consumes LLM output MUST wrap it in deterministic validation — schema checks, type
checks, bounds checks, or explicit allow-lists — before that output is used to drive
scoring, branching, persistence, or any downstream action. Given the same validated
input and configuration, the surrounding system (grading logic, aggregation, reporting)
MUST produce identical, reproducible results; only the LLM-generated content itself may
vary between runs. Randomness or temperature settings used when calling a provider MUST
be explicit, logged, and never silently defaulted in a way that changes reproducibility
guarantees.

**Rationale**: Assessments must be fair, explainable, and reproducible. If two runs of
the same assessment against the same answers can silently produce different scores
because non-deterministic LLM output leaked into control logic, the tool cannot be
trusted for grading or evaluation.

### III. Provider (LLM) Independence

The system MUST NOT hard-code assumptions, prompts, or response-parsing logic against a
single LLM vendor's API shape inside business logic. All provider calls MUST go through
an abstraction boundary (an adapter/interface layer) so that swapping providers or model
versions requires changes only within that boundary, not across feature code. Prompts,
model identifiers, and provider-specific parameters MUST be externalized from core logic
(configuration, not inline literals scattered through the codebase). New features MUST
NOT introduce a direct dependency on a provider SDK outside the designated adapter
layer.

**Rationale**: Provider capabilities, pricing, and availability change; a project that
cannot switch or support multiple LLM providers is exposed to vendor lock-in, outages,
and pricing shocks it cannot mitigate.

### IV. Transparent and Auditable Behavior

Every consequential action the system takes on behalf of a user — grading a response,
calling an external provider, modifying stored data — MUST be logged with enough
context (inputs used, decision basis, timestamp, actor) to reconstruct after the fact
why that outcome occurred. LLM prompts and responses that influence a graded or
persisted outcome MUST be retrievable for audit, not discarded after use. Behavior MUST
NOT silently diverge from documented specification: any deviation (fallback path,
degraded mode, retried call) MUST be visibly recorded, not swallowed. Internal
reasoning shortcuts (e.g., hidden heuristics that override stated logic) are
prohibited unless they are documented in the spec and surfaced in logs when triggered.

**Rationale**: Assessment outcomes affect real people. If a score or decision cannot be
explained and traced after the fact, the system cannot be trusted, debugged, or
defended in a dispute.

### V. Fail Safe, Recover Gracefully

The system MUST default to the safest failure mode when something goes wrong: an
uncertain or failed LLM call MUST NOT be silently treated as a passing/successful
result, and a partial failure MUST NOT corrupt already-persisted state. Every external
call (provider API, storage, network) MUST have explicit timeout, retry, and fallback
handling; unhandled exceptions MUST NOT propagate to the user as raw stack traces.
When a failure occurs, the system MUST surface a clear, actionable error to the caller
or user and MUST leave the system in a consistent, recoverable state rather than a
half-applied one. Recovery paths (retry, resume, rollback) MUST be tested, not assumed
to work.

**Rationale**: LLM providers and networks fail in ways local code cannot fully control.
The system's response to that failure — not the failure itself — determines whether
users lose trust or data.

## Operational Constraints

- Configuration (provider selection, model identifiers, prompts, secrets) MUST be
  externalized from code and environment-specific, never hard-coded per Principle III.
- Logging required by Principle IV MUST avoid capturing secrets or unnecessary personal
  data; audit logs and security requirements MUST be reconciled, not treated as
  competing concerns.
- Any new external dependency (library or LLM provider) MUST be justified against
  Principles I, III, and V before adoption.

## Development Workflow & Quality Gates

- Every plan produced by `/speckit-plan` MUST include a Constitution Check that
  explicitly addresses how the feature satisfies each of the five Core Principles, or
  documents a justified exception in Complexity Tracking.
- Code paths that consume LLM output MUST include tests demonstrating deterministic
  behavior of the surrounding logic (Principle II) using fixed/mocked provider
  responses.
- Provider adapter boundaries (Principle III) MUST be reviewed whenever a feature adds
  a new call site to an LLM provider.
- Error-handling and logging coverage (Principles IV and V) MUST be reviewed as part of
  every code review before merge, not deferred to a later hardening pass.

## Governance

This constitution supersedes any conflicting practice, template default, or prior
convention within Assess Kit. All plans, specs, tasks, and code reviews MUST verify
compliance with the Core Principles above; any violation MUST be either resolved or
explicitly justified in a plan's Complexity Tracking section before work proceeds.

**Amendment procedure**: Amendments are proposed via a change to this file, describing
the principle(s) affected and the rationale. Amendments MUST update the version number
per the semantic versioning policy below, update the Sync Impact Report at the top of
this file, and propagate any resulting changes to dependent templates
(`.specify/templates/*.md`) and skill definitions in the same change.

**Versioning policy**: This constitution follows semantic versioning:
- MAJOR: Backward-incompatible removal or redefinition of a principle.
- MINOR: A new principle or materially expanded section is added.
- PATCH: Clarifications, wording fixes, or non-semantic refinements.

**Compliance review**: Every feature plan and every code review MUST confirm alignment
with this constitution. Unjustified deviations MUST block merge until resolved or
formally documented as an accepted exception.

**Version**: 1.0.0 | **Ratified**: 2026-07-22 | **Last Amended**: 2026-07-22
