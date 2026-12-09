import pytest

from aegis_coverage.knowledge_base import ROLE_DETECTION_ENGINEER, ROLE_SOC_ANALYST


def test_soc_analyst_cannot_retrieve_control_inventory(controls):
    with pytest.raises(PermissionError):
        controls.get_controls_for_technique("TQ-1004", ROLE_SOC_ANALYST)


def test_unknown_role_cannot_retrieve_control_inventory(controls):
    with pytest.raises(PermissionError):
        controls.get_controls_for_technique("TQ-1004", "some_other_role")


def test_detection_engineer_can_retrieve_matching_controls(controls):
    result = controls.get_controls_for_technique("TQ-1004", ROLE_DETECTION_ENGINEER)
    assert {c["control_id"] for c in result} == {"CTL-02"}


def test_detection_engineer_gets_empty_list_for_uncovered_technique(controls):
    assert controls.get_controls_for_technique("TQ-1001", ROLE_DETECTION_ENGINEER) == []


def test_technique_corpus_is_public_regardless_of_role(techniques):
    # TechniqueCorpus has no role parameter at all: it is public knowledge,
    # queryable by any role (DR-4 only restricts the control inventory).
    results = techniques.dense_search("registry run key", top_k=1)
    assert results[0]["technique_id"] == "TQ-1004"


def test_retrieval_evidence_matches_real_queries(techniques):
    """Sanity check standing in for 'measured against the labelled query set' —
    the full breakdown lives in evaluate_retrieval.py."""
    results = techniques.production_search("HKLM Run key autorun registry", top_k=1)
    assert results[0]["technique_id"] == "TQ-1004"
