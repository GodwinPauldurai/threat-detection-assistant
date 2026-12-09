import pytest

from aegis_coverage.governance import AIGovernanceGuard
from aegis_coverage.knowledge_base import ControlInventory, TechniqueCorpus


@pytest.fixture(scope="session")
def techniques() -> TechniqueCorpus:
    """Builds the real retrieval stack once per test session.

    Requires Portkey credentials in .env (see README): semantic ("dense")
    ranking is done by the Claude chat model through the Portkey gateway (the
    integration exposes no embedding model), alongside local BM25. These tests
    exercise the real retriever rather than a mock. Tests that do not request
    this fixture (governance, query-type, stubbed coverage) run offline with no
    credentials.
    """
    return TechniqueCorpus()


@pytest.fixture(scope="session")
def controls() -> ControlInventory:
    return ControlInventory()


@pytest.fixture
def guard(tmp_path) -> AIGovernanceGuard:
    return AIGovernanceGuard(audit_log_path=tmp_path / "audit_log.jsonl")
