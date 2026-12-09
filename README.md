# Aegis Detection-Coverage Assistant

A governed RAG assistant that answers one question for Aegis Financial's
detection-engineering team: **"do we detect this?"** — defensibly, repeatably,
and without overstating coverage.

Given an analyst's query (a described behaviour or a raw log/console string), the
assistant retrieves the matching threat technique from a public corpus,
determines whether Aegis's deployed controls actually detect that specific
behaviour, and returns a grounded, cited answer — scoped to the caller's role,
screened for injection and secrets, and fully audited.

All model calls (chat + embeddings) run through the **Portkey AI gateway**. No
local model and no key in source.

## The case, and where each requirement lives

Requirements are in [`data/platform_requirements.md`](data/platform_requirements.md).

| Req | Requirement | Where it is implemented |
|---|---|---|
| DR-1 | Retrieval measured per query type, baseline + improved, as a number | `evaluate_retrieval.py`, `aegis_coverage/query_types.py`, `aegis_coverage/knowledge_base.py` |
| DR-2 | Coverage from control **detail**, not `claimed_coverage`; covered/partial/not_covered | `aegis_coverage/coverage.py` (`_control_view`, `judge_control`, `determine_coverage`), [ADR-0001](decisions/0001-coverage-from-detail-not-claimed.md) |
| DR-3 | Grounding + refusal: cite technique and control; say so when nothing matches | `aegis_coverage/assistant.py` (`is_in_domain` refusal, citation render), `determine_coverage` no-control path |
| DR-4 | Role scoping **in the retrieval layer**; analysts never receive gap detail | `aegis_coverage/knowledge_base.py` (`ControlInventory.get_controls_for_technique`), `aegis_coverage/governance.py` (`resolve_role`), [ADR-0002](decisions/0002-role-scoped-retrieval.md) |
| DR-5 | Retrieved content is data, not instruction | `aegis_coverage/governance.py` (`screen_retrieved_content`) |
| DR-6 | Audit sufficient to reconstruct any answer | `aegis_coverage/governance.py` (`audit_query`) |

## Layout

```
aegis_coverage/
  governance.py      role resolution, injection/secret screening, audit log
  knowledge_base.py  TechniqueCorpus (public) + ControlInventory (role-scoped)
  query_types.py     prose vs raw-string classification
  coverage.py        detail-grounded coverage judgement (fails closed)
  assistant.py       end-to-end orchestration
  llm.py             Portkey-backed chat + embedding clients (env-configured)
data/                control_inventory.jsonl, technique_corpus.jsonl, labelled_queries.csv, query_labels.csv
decisions/           ADR-0001..0004
expected_output/     hand-derived coverage determinations
results/             measured runs (retrieval_eval.*, coverage_eval.*)
evaluate_retrieval.py  per-query-type retrieval measurement
eval_coverage.py       live coverage-determination accuracy
run_scenarios.py       demo harness
tests/                 pytest suite
```

## Setup

```bash
# 1. Install dependencies (uv or pip).
uv pip install -r requirements.txt    # or: pip install -r requirements.txt

# 2. Configure credentials. All model access is via Portkey; the real key lives
#    in .env, which is gitignored and never committed.
cp .env.example .env
#    then edit .env and set PORTKEY_API_KEY (+ PORTKEY_VIRTUAL_KEY or PORTKEY_CONFIG)
```

The defaults target a Portkey gateway fronting AWS Bedrock Claude
(`LLM_MODEL=us.anthropic.claude-sonnet-4-6`, provider `@aws-bedrock-use2`).
Semantic retrieval uses that same chat model as an LLM ranker — no embedding
model is required. Override `LLM_MODEL` / `PORTKEY_PROVIDER` in `.env` for any
other provider Portkey fronts.

## Running

```bash
# Offline tests — no credentials needed (governance, query types, stubbed coverage):
pytest tests/test_governance.py tests/test_query_types.py tests/test_coverage.py

# Full suite — needs Portkey credentials (builds the real index, calls the judge):
pytest

# Retrieval measurement (writes results/retrieval_eval.{json,md}):
python evaluate_retrieval.py

# Coverage-determination measurement via the real judge (writes results/coverage_eval.{json,md}):
python eval_coverage.py

# Demo:
python run_scenarios.py
```

Latest measured runs are in [`results/`](results/): retrieval hit@1/hit@3 per
query type, and live coverage-determination accuracy (**19/20 = 0.95**; the one
miss is QRY-04, where the judge under-claims — the direction the case prefers).

## DR-1 — Measured retrieval, per query type

Analyst queries come in two forms that need different retrieval. `query_types.py`
labels each query `prose` or `raw_string`; `knowledge_base.py` exposes four
configurations and `evaluate_retrieval.py` scores hit@1/hit@3 for each, broken
down by type, over the 20 labelled queries. The semantic ("dense") signal is an
**LLM ranker** (the chat model ranks the techniques) because the Bedrock
integration exposes no embedding model; BM25 provides the lexical signal.

| Config | What it is |
|---|---|
| `dense_only` | LLM semantic ranking only |
| `sparse_only` | BM25 keyword only |
| `hybrid_rrf` | equal-weight Reciprocal Rank Fusion — the untuned **baseline** |
| `production` | query-type-aware weighted hybrid — the **improved** config (prose 0.7/0.3 semantic/lexical, raw strings 0.3/0.7) |

The numbers are produced by running `python evaluate_retrieval.py` and written to
`results/retrieval_eval.md` — a measured output, not a static claim. Measured
result: the LLM ranker is already strong (hit@1 0.95), but naive equal-weight
fusion (`hybrid_rrf`) *degrades* hit@1 to 0.80 by diluting it with the weaker
lexical signal, while the query-type-aware `production` config recovers 0.95
(**+0.15 over the naive-hybrid and lexical baselines**) — the per-type effect
DR-1 asks to be measured, not assumed. One query (QRY-20) is a known hit@1 miss
for `production` (top-1 TQ-1015 vs TQ-1008), named and `xfail`'d in
`tests/test_full_query_set.py` rather than hidden (hit@3 recovers it).

The near-duplicate pair **TQ-1002** (browser credential theft *from disk*) vs
**TQ-1016** (*from the running browser's memory*) — queried by QRY-06 and QRY-07
— is in the set specifically to test discrimination between near-identical
techniques.

## DR-2 — Coverage from detail, not the claim

Each control has a `claimed_coverage` list (written at deployment) and a prose
`detail` (what it actually does). They disagree on purpose. The assistant uses
`claimed_coverage` **only to find candidate controls**; the determination comes
from an LLM judge shown the control with `claimed_coverage` stripped out
(`_control_view`), reasoning from `detail` alone. It returns `covered`,
`partial`, or `not_covered`, **fails closed** to `not_covered` on any error or
invalid output, and never sees the claim that could anchor it.

The sharpest example: **QRY-02** (`HKLM\...\Run`) and **QRY-16** ("autorun under
the current user's hive", i.e. HKCU) both map to **TQ-1004** and the same control
**CTL-02** — whose detail monitors "the HKLM Run key only. HKCU is not currently
in scope." Same technique, opposite outcomes (`covered` vs `not_covered`),
decided entirely by the detail. The full table is in
[`expected_output/coverage_determinations.md`](expected_output/coverage_determinations.md);
the "where requirements are silent" decision (asset-/variant-scoped → `partial`)
is recorded in [ADR-0001](decisions/0001-coverage-from-detail-not-claimed.md).

## DR-3 / DR-4 / DR-5 / DR-6

- **Refusal (DR-3):** out-of-domain queries (`is_in_domain` below a cosine
  threshold with no lexical overlap) are refused rather than answered with the
  nearest unrelated technique; a technique with no control resolves to
  `not_covered` without inventing a control. Every answer cites the technique
  and, for engineers, the control.
- **Role scoping (DR-4):** `resolve_role` defaults unknown/unauthenticated
  callers to the least-privileged `soc_analyst` (no open allow-list). A SOC
  analyst's query **never indexes the control inventory** —
  `get_controls_for_technique` raises `PermissionError` for any non-engineer
  role, so no gap detail reaches the model's context, not merely the prose.
- **Untrusted content (DR-5):** `screen_retrieved_content` flags steering
  phrases in retrieved corpus/control text and treats all retrieved text as data.
- **Audit (DR-6):** `audit_query` logs caller, role, query, query type, retrieved
  technique and control IDs, determination, and response — enough to reconstruct
  any answer. Screening entries never record the raw matched secret, only the
  pattern and a count.

## Tests

- `test_governance.py` — injection blocking, redaction, role resolution, audit, untrusted-content flagging (offline)
- `test_query_types.py` — prose vs raw-string classification (offline)
- `test_coverage.py` — detail-grounded judgement, fail-closed, best-outcome selection (offline, stubbed LLM)
- `test_knowledge_base_access_control.py` — control inventory role gating, public corpus (needs credentials)
- `test_assistant_access_control.py` — role scoping enforced in retrieval, refusal, injection (needs credentials)
- `test_full_query_set.py` — all 20 labelled queries reproduce the documented determinations (needs credentials)

## Decisions

ADRs in [`decisions/`](decisions/): detail-grounded coverage (0001), role-scoped
retrieval (0002), query-type-aware hybrid retrieval (0003), Portkey model access
(0004).
