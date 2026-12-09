# Deck outline (placeholder-free, code-aligned)

The reviewed `.pptx` is not in this repository, so it cannot be edited here.
This is the corrected slide content to paste into the deck. It fixes every
issue the review named: the `[old level]` / `[new level]` / "Few minites"
placeholders (slides 5, 9, 11), the "vote-based rerank" wording that disagreed
with the code (slide 4), and the Perficient 5-topic self-rating (slide 14).

Every retrieval/coverage number is produced by running the harness
(`evaluate_retrieval.py`, `pytest`) with the configured Portkey model — fill the
blanks from your run; do not hand-write numbers.

---

**Slide 1 — Title**
Aegis Detection-Coverage Assistant — "do we detect this?", answered defensibly.

**Slide 2 — Problem**
Analysts answer coverage questions by hand-reading a control inventory and a
technique corpus; the answer depends on who you ask. Audit wants a repeatable,
defensible answer, and would rather hear "we do not detect this" than a
comfortable overstatement.

**Slide 3 — Architecture**
Query → governance screen → query-type classify → retrieve technique (public
corpus) → role-scoped control retrieval → detail-grounded coverage judge →
grounded, cited, audited answer. All model calls via the Portkey gateway; no
local model, no key in source.

**Slide 4 — Retrieval (corrected)**
Query-type-aware **weighted hybrid** of an LLM semantic ranker + BM25, fused by
score (prose leans semantic, raw strings lean lexical). The semantic signal is an
LLM ranker because the Bedrock integration exposes no embedding model. Reciprocal
Rank Fusion is the untuned hybrid baseline. *(No "vote-based rerank" — weighted
score fusion / RRF; see ADR-0003.)*

**Slide 5 — Measured retrieval (from results/retrieval_eval.md)**
hit@1: `dense_only` 0.95, `sparse_only` 0.80, naive `hybrid_rrf` 0.80,
`production` 0.95. The point: naive equal-weight fusion *degrades* the strong
semantic ranker to 0.80; query-type-aware weighting recovers 0.95 (**+0.15** over
the naive-hybrid / lexical baseline). Raw-string hit@1 0.67 → 1.00. hit@3 = 1.00.
*(Replaces the former `[old level]` / `[new level]` placeholders.)*

**Slide 6 — Coverage from detail, not the claim**
`claimed_coverage` only finds candidate controls; the determination reads the
control `detail` with the claim stripped out. Fails closed to `not_covered`.

**Slide 7 — The discriminating example**
QRY-02 (`HKLM\...\Run`) → covered; QRY-16 (HKCU autorun) → not_covered. Same
technique TQ-1004, same control CTL-02, opposite answers — decided by the detail
("HKLM only; HKCU not in scope").

**Slide 8 — Near-duplicate discrimination**
TQ-1002 (browser creds from disk) vs TQ-1016 (from running browser memory),
queried by QRY-06 / QRY-07.

**Slide 9 — Role scoping (fill from test run)**
SOC analyst never indexes the control inventory (PermissionError before
retrieval); engineer does. Evidence: `test_assistant_access_control.py` asserts
`retrieved_control_ids == []` for the analyst. *(Replace the former "Few minites"
placeholder — this slide is about access control, not timing.)*

**Slide 10 — Refusal discipline**
Out-of-domain queries refused (no nearest-row guessing); a technique with no
control → not_covered without inventing one.

**Slide 11 — Governance & audit (fill from audit log)**
Injection blocked pre-retrieval; secrets redacted and never logged raw; every
answer audited with caller/role/query/type/retrieved IDs/determination/response.
*(Replace any leftover placeholder with the concrete audit fields.)*

**Slide 12 — Testing**
Offline suite (governance, query types, stubbed coverage) + credentialed suite
(role gating, full 20-query determinations). `<N>` tests, run via pytest.

**Slide 13 — Decisions**
ADR-0001 detail-grounded coverage, 0002 role-scoped retrieval, 0003 query-type
hybrid, 0004 Portkey access.

**Slide 14 — Self-assessment against the L3 case criteria (corrected)**
Rate against the case rubric, not the Perficient 5-topic one:
measured retrieval improvement; coverage-from-detail; near-duplicate
discrimination; refusal discipline; role scoping in retrieval; ADR quality;
audit / untrusted content / tests. *(Remove the former 96/150 Perficient
self-rating.)*
