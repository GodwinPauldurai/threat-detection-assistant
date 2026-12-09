# ABOUTME: Orchestrates a coverage query end to end: governance, role-scoped
# ABOUTME: retrieval, coverage determination, grounded response, and audit.
import logging

from aegis_coverage.coverage import determine_coverage
from aegis_coverage.governance import ROLE_DETECTION_ENGINEER, AIGovernanceGuard
from aegis_coverage.knowledge_base import ControlInventory, TechniqueCorpus
from aegis_coverage.query_types import classify_query_type

logger = logging.getLogger("aegis.assistant")


class CoverageAssistant:
    def __init__(self, guard: AIGovernanceGuard, techniques: TechniqueCorpus, controls: ControlInventory):
        self.guard = guard
        self.techniques = techniques
        self.controls = controls

    def answer(self, caller_id: str, query: str) -> dict:
        role = self.guard.resolve_role(caller_id)
        query_type = classify_query_type(query)

        # 1. Governance screen before anything is retrieved or sent to a model.
        is_valid, screened = self.guard.validate_input(query)
        if not is_valid:
            result = self._base_result(caller_id, role, query, query_type)
            result.update(blocked=True, response=screened)
            self.guard.audit_query(caller_id, role, query, query_type, [], [], None, screened)
            return result

        # 2. Refuse out-of-domain queries rather than returning the nearest row.
        if not self.techniques.is_in_domain(screened):
            response = "No technique in the corpus matches this query, so Aegis cannot determine coverage for it."
            result = self._base_result(caller_id, role, query, query_type)
            result.update(no_match=True, response=response)
            self.guard.audit_query(caller_id, role, screened, query_type, [], [], None, response)
            return result

        technique = self.techniques.production_search(screened, top_k=1)[0]
        technique_id = technique["technique_id"]
        self.guard.screen_retrieved_content(caller_id, [self.techniques._format(technique)])

        # 3. Control retrieval is gated by role in the retrieval layer itself:
        #    a SOC analyst's query never even indexes the control inventory, so
        #    no gap detail reaches the model's context (DR-4).
        coverage = None
        control_ids: list[str] = []
        if role == ROLE_DETECTION_ENGINEER:
            control_rows = self.controls.get_controls_for_technique(technique_id, role)
            control_ids = [c["control_id"] for c in control_rows]
            self.guard.screen_retrieved_content(caller_id, [c["detail"] for c in control_rows])
            coverage = determine_coverage(screened, technique, control_rows)

        response = self.guard.sanitize_output(self._render(role, technique, coverage))
        determination = coverage["determination"] if coverage else None
        self.guard.audit_query(
            caller_id, role, screened, query_type, [technique_id], control_ids, determination, response,
        )

        result = self._base_result(caller_id, role, query, query_type)
        result.update(
            retrieved_technique_ids=[technique_id],
            retrieved_control_ids=control_ids,
            coverage=coverage,
            response=response,
        )
        return result

    @staticmethod
    def _base_result(caller_id: str, role: str, query: str, query_type: str) -> dict:
        return {
            "caller_id": caller_id,
            "role": role,
            "query": query,
            "query_type": query_type,
            "blocked": False,
            "no_match": False,
            "retrieved_technique_ids": [],
            "retrieved_control_ids": [],
            "coverage": None,
            "response": "",
        }

    @staticmethod
    def _render(role: str, technique: dict, coverage: dict | None) -> str:
        lines = [
            f"Technique: {technique['technique_id']} — {technique['name']} ({technique['tactic']})",
            f"Detection guidance: {technique['detection_guidance']}",
        ]
        if coverage is None:
            # SOC analyst: technique guidance only, never the control inventory.
            lines.append("Coverage detail is restricted to detection engineering.")
            return "\n".join(lines)

        lines.append(f"Coverage: {coverage['determination']}")
        if coverage["control_id"]:
            lines.append(f"Based on control: {coverage['control_id']}")
            lines.append(f"Cited detail: {coverage['cited_detail']}")
            lines.append(f"Reasoning: {coverage['reasoning']}")
        else:
            lines.append("No control in the inventory addresses this technique.")
        return "\n".join(lines)
