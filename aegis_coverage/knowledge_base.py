# ABOUTME: Retrieval over the public technique corpus and the role-scoped control
# ABOUTME: inventory — LLM semantic ranking, BM25, and hybrid search (DR-1, DR-4).
import json
import re
from pathlib import Path

import numpy as np
from rank_bm25 import BM25Okapi  # type: ignore[import-untyped]

from aegis_coverage.governance import ROLE_DETECTION_ENGINEER, ROLE_SOC_ANALYST
from aegis_coverage.query_types import PROSE, RAW_STRING, classify_query_type

DATA_DIR = Path(__file__).parent.parent / "data"

# Hybrid weights by query type (DR-1): prose leans on LLM semantic ranking, raw
# strings lean on exact lexical matches against the detection guidance.
_WEIGHTS = {
    PROSE: (0.7, 0.3),
    RAW_STRING: (0.3, 0.7),
}


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def _minmax(scores: np.ndarray) -> np.ndarray:
    lo, hi = float(scores.min()), float(scores.max())
    if hi - lo < 1e-12:
        return np.zeros_like(scores)
    return (scores - lo) / (hi - lo)


def _load_jsonl(path: Path) -> list[dict]:
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


class TechniqueCorpus:
    """Public knowledge base of threat techniques. No role parameter: the
    corpus is public (DR-4), so every role may query it.

    Semantic ("dense") ranking is done by the Claude chat model through the
    Portkey gateway (the integration exposes no embedding model); BM25 provides
    the lexical signal. `ranker` can be injected for offline testing.
    """

    def __init__(self, path: Path | str = DATA_DIR / "technique_corpus.jsonl", ranker=None):
        self.techniques = _load_jsonl(Path(path))
        self._by_id = {t["technique_id"]: t for t in self.techniques}
        self._index = {t["technique_id"]: i for i, t in enumerate(self.techniques)}
        self._texts = [self._format(t) for t in self.techniques]
        self._doc_token_sets = [set(_tokenize(t)) for t in self._texts]
        self.bm25 = BM25Okapi([_tokenize(t) for t in self._texts])
        self._candidates = [
            {"technique_id": t["technique_id"], "name": t["name"], "description": t["description"]}
            for t in self.techniques
        ]
        self._ranker = ranker
        self._rank_cache: dict[str, list[str]] = {}

    @staticmethod
    def _format(doc: dict) -> str:
        return (
            f"{doc['technique_id']} {doc['name']} ({doc['tactic']}): "
            f"{doc['description']} {doc['detection_guidance']}"
        )

    def get_by_id(self, technique_id: str) -> dict | None:
        return self._by_id.get(technique_id)

    # --- scoring primitives --------------------------------------------
    def _rank_ids(self, query: str) -> list[str]:
        """LLM semantic ranking: technique IDs best-first, or [] if none are
        relevant (grounds the out-of-domain refusal, DR-3)."""
        if query not in self._rank_cache:
            if self._ranker is None:
                from aegis_coverage.llm import build_ranker
                self._ranker = build_ranker()
            ranked = self._ranker(query, self._candidates, top_k=10)
            self._rank_cache[query] = [tid for tid in ranked if tid in self._index]
        return self._rank_cache[query]

    def _dense_scores(self, query: str) -> np.ndarray:
        """Pseudo-scores from the LLM ranking: higher = ranked earlier."""
        ranked = self._rank_ids(query)
        scores = np.zeros(len(self.techniques))
        n = len(ranked)
        for position, tid in enumerate(ranked):
            scores[self._index[tid]] = float(n - position)
        return scores

    def _sparse_scores(self, query: str) -> np.ndarray:
        return np.asarray(self.bm25.get_scores(_tokenize(query)), dtype=float)

    # --- search methods -------------------------------------------------
    def dense_search(self, query: str, top_k: int = 3) -> list[dict]:
        ranked = self._rank_ids(query)
        if ranked:
            return [self._by_id[tid] for tid in ranked[:top_k]]
        return self.techniques[:top_k]  # graceful fallback if nothing ranked

    def sparse_search(self, query: str, top_k: int = 3) -> list[dict]:
        order = np.argsort(self._sparse_scores(query))[::-1][:top_k]
        return [self.techniques[i] for i in order]

    def hybrid_search(self, query: str, top_k: int = 3, rrf_k: int = 60) -> list[dict]:
        """Equal-weight Reciprocal Rank Fusion of the semantic and lexical
        rankings — the untuned hybrid baseline the production config is measured
        against."""
        dense_order = list(np.argsort(self._dense_scores(query))[::-1])
        sparse_order = list(np.argsort(self._sparse_scores(query))[::-1])
        scores = np.zeros(len(self.techniques))
        for rank, idx in enumerate(dense_order, start=1):
            scores[idx] += 1.0 / (rrf_k + rank)
        for rank, idx in enumerate(sparse_order, start=1):
            scores[idx] += 1.0 / (rrf_k + rank)
        order = np.argsort(scores)[::-1][:top_k]
        return [self.techniques[i] for i in order]

    def production_search(self, query: str, top_k: int = 3) -> list[dict]:
        return [t for t, _ in self.production_search_scored(query, top_k)]

    def production_search_scored(self, query: str, top_k: int = 3) -> list[tuple[dict, float]]:
        """Query-type-aware weighted hybrid — the tuned production retriever."""
        w_dense, w_sparse = _WEIGHTS[classify_query_type(query)]
        combined = w_dense * _minmax(self._dense_scores(query)) + w_sparse * _minmax(self._sparse_scores(query))
        order = np.argsort(combined)[::-1][:top_k]
        return [(self.techniques[i], float(combined[i])) for i in order]

    def is_in_domain(self, query: str) -> bool:
        """Whether the corpus plausibly contains a technique for this query.

        Grounds the refusal path (DR-3): if the semantic ranker finds nothing
        relevant and there is no meaningful lexical overlap, the query is out of
        domain and the assistant must say so rather than return a nearest row."""
        if self._rank_ids(query):
            return True
        query_tokens = {t for t in _tokenize(query) if len(t) >= 4}
        return any(query_tokens & doc_tokens for doc_tokens in self._doc_token_sets)


class ControlInventory:
    """Role-scoped inventory of Aegis's deployed controls. Sensitive: it maps
    Aegis's security gaps, so retrieval is gated by role (DR-4)."""

    def __init__(self, path: Path | str = DATA_DIR / "control_inventory.jsonl"):
        self.controls = _load_jsonl(Path(path))

    def get_controls_for_technique(self, technique_id: str, role: str) -> list[dict]:
        """Returns the controls that claim to address a technique — but only
        for a detection engineer. Any other role (including the default SOC
        analyst and unknown roles) is refused before any control record is
        read into scope, not merely omitted from the prose answer.

        The returned controls are candidates for coverage judgement; whether
        they actually detect the queried behaviour is decided from each
        control's `detail`, never from this `claimed_coverage` index (DR-2).
        """
        if role != ROLE_DETECTION_ENGINEER:
            raise PermissionError(
                f"Role {role!r} is not permitted to retrieve the control inventory."
            )
        return [c for c in self.controls if technique_id in c.get("claimed_coverage", [])]
