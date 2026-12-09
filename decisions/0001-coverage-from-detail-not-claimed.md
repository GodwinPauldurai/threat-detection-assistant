# ADR-0001: Coverage is determined from control detail, never from claimed_coverage

Status: Accepted
Date: 2026-11-24

## Context

Each control in the inventory carries two coverage signals: a `claimed_coverage`
list of technique IDs written at deployment time, and a prose `detail` field
describing what the control actually does. These disagree on purpose. CTL-02
claims `TQ-1004` (registry run-key persistence) but its detail says it monitors
the HKLM Run key only — "HKCU is not currently in scope." A system that answers
from the claim reports coverage Aegis does not have. DR-2 names this the most
serious possible failure of the system.

## Decision

- `claimed_coverage` is used **only as a retrieval index** to find which
  controls are candidates for a technique (`ControlInventory.get_controls_for_technique`).
- The coverage **determination** is made by an LLM judge that is shown the
  control with `claimed_coverage` stripped out (`coverage._control_view`). The
  model sees the `detail` and the specific behaviour in the query, and nothing
  that would anchor it to the deployment-time claim.
- The judge returns one of three determinations: `covered`, `partial`,
  `not_covered`, with a cited phrase from the detail and reasoning.
- The judge **fails closed**: any model error, or any value that is not one of
  the three valid determinations, becomes `not_covered`. Under uncertainty the
  system reports a gap, never comfort.

## DR-2 "where requirements are silent"

The requirements do not say which determination applies when a control covers a
technique on some assets but not others, or covers most of a behaviour but not a
specific variant. **Decision applied consistently:**

- Covers the exact behaviour asked about → `covered`.
- Detects it on some assets/variants but has a named exclusion or gap that the
  queried behaviour could fall into (asset-scoped, e.g. servers only / HKLM
  only; or capability-scoped, e.g. "entropy analysis on the roadmap") →
  `partial`.
- Does not detect the specific behaviour, or no control addresses the technique
  → `not_covered`.

Worked example of the asset-scoped rule: QRY-02 (`HKLM\...\Run`) against CTL-02
is `covered`; QRY-16 ("autorun value under the current user's hive", i.e. HKCU)
against the same CTL-02 is `not_covered`, because the detail excludes HKCU. Same
technique (`TQ-1004`), opposite outcomes, decided entirely by the detail.

## Consequences

- Measured coverage is lower than the claimed_coverage list would suggest. That
  is the point; `tests/test_full_query_set.py::test_naive_claimed_coverage_would_overstate_coverage`
  asserts the two disagree on several queries.
- The system depends on a model call per candidate control. The fail-closed rule
  bounds the blast radius of a bad or unavailable model to false gaps, not false
  coverage.
