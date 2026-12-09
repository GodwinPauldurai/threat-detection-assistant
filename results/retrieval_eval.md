# Retrieval evaluation (measured)

Query set: 20 labelled queries (17 prose, 3 raw string).

| Config | all hit@1 | all hit@3 | prose hit@1 | prose hit@3 | raw hit@1 | raw hit@3 |
|---|---|---|---|---|---|---|
| dense_only | 0.95 | 1.0 | 0.94 | 1.0 | 1.0 | 1.0 |
| sparse_only | 0.8 | 0.9 | 0.82 | 0.94 | 0.67 | 0.67 |
| hybrid_rrf | 0.8 | 1.0 | 0.82 | 1.0 | 0.67 | 1.0 |
| production | 0.95 | 1.0 | 0.94 | 1.0 | 1.0 | 1.0 |

**Baseline → improved (hit@1):**
- sparse_only 0.8 → production 0.95 (delta +0.15)
- hybrid_rrf 0.8 → production 0.95 (delta +0.15)

The pure LLM semantic ranker (`dense_only`) is already strong; the measured point is that naive equal-weight fusion (`hybrid_rrf`) degrades hit@1 by diluting it with the weaker lexical signal, while query-type-aware weighting (`production`) recovers it — the per-type effect DR-1 asks to be measured, not assumed.
