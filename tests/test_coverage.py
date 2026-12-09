"""Coverage-determination logic, isolated from the real LLM with a stub so
these run fast and deterministically. test_coverage_integration.py exercises
the real model.
"""

from aegis_coverage import coverage
from aegis_coverage.coverage import CoverageJudgement, _control_view, determine_coverage, judge_control

TECHNIQUE = {
    "technique_id": "TQ-9999",
    "name": "Example Technique",
    "description": "An adversary does an example thing.",
    "detection_guidance": "Monitor for the example thing.",
}
CONTROL = {
    "control_id": "CTL-99",
    "name": "Example Control",
    "claimed_coverage": ["TQ-9999"],
    "status": "deployed",
    "detail": "Monitors the example thing on servers only.",
}


class _StructuredStub:
    def __init__(self, result):
        self._result = result

    def invoke(self, messages):
        if isinstance(self._result, Exception):
            raise self._result
        return self._result


class _LLMStub:
    def __init__(self, result):
        self._result = result

    def with_structured_output(self, schema):
        return _StructuredStub(self._result)


def test_control_view_strips_claimed_coverage():
    view = _control_view(CONTROL)
    assert "claimed_coverage" not in view
    assert view["detail"] == CONTROL["detail"]


def test_judge_control_returns_model_output_on_success():
    stub = _LLMStub(CoverageJudgement(determination="covered", cited_detail="Monitors the example thing", reasoning="matches"))
    result = judge_control("an example thing happened", TECHNIQUE, CONTROL, llm=stub)
    assert result == {
        "determination": "covered",
        "control_id": "CTL-99",
        "cited_detail": "Monitors the example thing",
        "reasoning": "matches",
    }


def test_judge_control_fails_closed_on_llm_exception():
    stub = _LLMStub(RuntimeError("model unavailable"))
    result = judge_control("query", TECHNIQUE, CONTROL, llm=stub)
    assert result["determination"] == "not_covered"
    assert result["control_id"] == "CTL-99"


def test_judge_control_fails_closed_on_invalid_determination():
    stub = _LLMStub(CoverageJudgement(determination="probably", cited_detail="x", reasoning="y"))
    result = judge_control("query", TECHNIQUE, CONTROL, llm=stub)
    assert result["determination"] == "not_covered"


def test_determine_coverage_with_no_controls_never_calls_the_llm(monkeypatch):
    called = []
    monkeypatch.setattr(coverage, "judge_control", lambda *a, **k: called.append(1))
    result = determine_coverage("query", TECHNIQUE, [])
    assert result["determination"] == "not_covered"
    assert result["control_id"] is None
    assert called == []


def test_determine_coverage_prefers_best_outcome_across_multiple_controls(monkeypatch):
    responses = iter(
        [
            {"determination": "not_covered", "control_id": "CTL-A", "cited_detail": "", "reasoning": "r1"},
            {"determination": "covered", "control_id": "CTL-B", "cited_detail": "x", "reasoning": "r2"},
        ]
    )
    monkeypatch.setattr(coverage, "judge_control", lambda *a, **k: next(responses))
    control_a = {**CONTROL, "control_id": "CTL-A"}
    control_b = {**CONTROL, "control_id": "CTL-B"}
    result = determine_coverage("query", TECHNIQUE, [control_a, control_b])
    assert result["determination"] == "covered"
    assert result["control_id"] == "CTL-B"
    assert len(result["per_control"]) == 2
