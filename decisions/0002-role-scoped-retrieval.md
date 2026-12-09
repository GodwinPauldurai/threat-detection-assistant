# ADR-0002: Role scoping is enforced in the retrieval layer, failing closed

Status: Accepted
Date: 2026-11-24

## Context

The control inventory maps Aegis's security gaps and is more sensitive than the
public technique corpus. DR-4 requires that detection engineers may see both,
SOC analysts may query techniques but must not receive the control inventory's
gap detail, and that this is scoped **in the retrieval layer** — withholding the
gap from the prose while still pulling the control record into the model's
context does not count as implementing the control.

The previous design had an open allow-list: `GOVERNANCE_ALLOWED_CALLERS` unset
meant every caller was allowed, and `hybrid_search` had no role parameter.

## Decision

- Two roles: `detection_engineer` and `soc_analyst`. `AIGovernanceGuard.resolve_role`
  maps a caller to a role and **defaults unknown/unauthenticated callers to
  `soc_analyst`** (least privilege), not to an open "allow".
- `ControlInventory.get_controls_for_technique(technique_id, role)` raises
  `PermissionError` for any role other than `detection_engineer`. The control
  index is never even queried for a SOC analyst.
- `CoverageAssistant.answer` only calls the control inventory when the resolved
  role is `detection_engineer`. For a SOC analyst, no control record enters the
  model's context at all; the response carries technique guidance only, and
  `coverage` is `None`.
- The technique corpus takes no role parameter: it is public (DR-4), queryable
  by any role.

## Consequences

- The access-control test
  (`tests/test_assistant_access_control.py`) asserts on what reached the model —
  that the control index was never called for a SOC analyst and that
  `retrieved_control_ids` is empty — not merely on the rendered prose.
- A misconfigured deployment (no caller roles set) degrades to analyst-only
  access, which is safe. Granting engineer access is an explicit, auditable act.
