# ADR-0003: Query-type-aware weighted hybrid retrieval

Status: Accepted
Date: 2026-11-24

## Context

DR-1 requires retrieval quality to be measured against the labelled query set,
with a baseline and an improved configuration, reported as a number — and
measured **per query type**, because analyst queries arrive in two forms that do
not respond to the same approach:

- **Prose** — described behaviour or questions ("An attacker is reading memory
  from the process that caches logon secrets.").
- **Raw strings** — pasted from a log or console: registry paths
  (`HKLM\...\Run`), encoded command lines (`powershell -enc ...`), terse log
  fragments (`logon type 9 NTLM`).

A configuration tuned for one degrades on the other: semantic ranking captures
prose meaning but can blur exact tokens; BM25 nails exact tokens but misses
paraphrase.

## Semantic ranking without embeddings

The available Portkey/Bedrock integration exposes a Claude chat model but **no
embedding model** (Titan/Cohere all return 412 "not allowed for this
integration"). The semantic ("dense") signal is therefore produced by an **LLM
ranker** (`llm.build_ranker`): the chat model is given the query and the 20
candidate techniques and returns technique IDs best-first, or an empty list when
none are relevant (which also grounds the DR-3 out-of-domain refusal). No local
model is introduced.

## Decision

- `query_types.classify_query_type` labels each query `prose` or `raw_string`
  from surface features (sentence punctuation, path separators, CLI flags /
  encoded blobs, length).
- `TechniqueCorpus` exposes `dense_search` (LLM ranking), `sparse_search`
  (BM25), `hybrid_search` (equal-weight Reciprocal Rank Fusion), and
  `production_search`.
- `production_search` is a **query-type-aware weighted hybrid** of min-max
  normalized semantic and lexical scores: prose weights semantic 0.7 / lexical
  0.3; raw strings weight semantic 0.3 / lexical 0.7.
- `evaluate_retrieval.py` reports hit@1 and hit@3 for all four configs, broken
  down by `all` / `prose` / `raw_string`, and writes the table to
  `results/retrieval_eval.{json,md}`.

## Rerank note

Fusion is **Reciprocal Rank Fusion / weighted score fusion**, not a vote-based
reranker. The production retriever is the weighted fusion; RRF is reported
alongside as the untuned hybrid baseline. (This ADR exists partly to keep the
deck, the README, and the code describing the same mechanism.)

## Consequences

- The improvement is a measured delta per query type, not an assertion that
  "we added hybrid search." Measured (see `results/retrieval_eval.md`): the LLM
  ranker (`dense_only`) is strong on its own (hit@1 0.95); naive equal-weight
  fusion (`hybrid_rrf`) *degrades* to 0.80 by diluting it with the weaker
  lexical signal, while the query-type-aware `production` config recovers 0.95 —
  the per-type effect DR-1 asks to be measured.
- One query (QRY-20) is a known hit@1 miss for `production` (top-1 TQ-1015 vs
  TQ-1008) and is named and `xfail`'d in `tests/test_full_query_set.py` rather
  than hidden; hit@3 still recovers the correct technique.
- The measured numbers depend on the configured chat model and are regenerated
  by running `evaluate_retrieval.py`.
