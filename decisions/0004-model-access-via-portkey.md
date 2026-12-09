# ADR-0004: Model access through the Portkey gateway, configured from the environment

Status: Accepted
Date: 2026-11-24

## Context

The assistant needs a semantic retriever and a chat model (to judge coverage).
The earlier version ran local Ollama models. This deployment routes all model
calls through the Portkey AI gateway (Perficient's gateway fronting AWS Bedrock)
instead, and a hard constraint from review is that **no live key may appear in
source**. The Bedrock integration exposes a Claude chat model but no embedding
model, so semantic retrieval is done by an LLM ranker (ADR-0003), not
embeddings.

## Decision

- All chat and embedding calls go through Portkey via the OpenAI-compatible SDK
  (`aegis_coverage/llm.py`), pointed at the Portkey gateway base URL with the
  gateway token sent as the Bearer credential and the upstream provider selected
  by the `x-portkey-provider` header (e.g. `@aws-bedrock-use2`).
- Every credential is read from the environment (`.env`, loaded via
  `python-dotenv`). `.env` is gitignored; `.env.example` documents the variables
  with placeholders. No key, token, or provider secret is written in source.
- The chat model uses `temperature=0` for near-deterministic coverage
  determinations (a defensible audit trail). `seed` is opt-in because some
  Bedrock models reject it; the OpenAI `response_format` JSON mode is likewise
  avoided in favour of a portable "JSON-only + robust extract" parse.
- Structured coverage output is validated into a Pydantic `CoverageJudgement`;
  invalid output or any call failure fails closed to `not_covered` (see
  ADR-0001).
- Client construction is lazy: importing the package needs no credentials, so
  governance, query-type, and stubbed-coverage tests run fully offline. Only the
  real-retrieval tests (`techniques`/`controls` fixtures) and
  `evaluate_retrieval.py` need credentials.

## Consequences

- Swapping providers or models is a `.env` change, not a code change.
- The one fake secret that must exist (the redaction demo in `run_scenarios.py`
  and the governance tests) is written as an obvious placeholder, not a
  live-looking key.
- Running the online tests and the retrieval evaluation requires valid Portkey
  credentials and network access.
