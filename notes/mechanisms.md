# Mechanisms under test (quoted from installed code)

## 0.3.0 (hindsight-api 0.3.0, site-packages/hindsight_api)

### A. Initial opinion creation (first occurrence)
Opinions are NOT created by retain. Retain extracts only world/experience facts:
- engine/retain/fact_extraction.py:693-698: with extract_opinions=False (default path) the prompt says
  "Extract ONLY 'world' and 'assistant' type facts. DO NOT extract opinions - those are extracted separately."
- The HTTP RetainRequest has no fact_type field, so a client cannot write an opinion directly.

Opinions are formed as a side effect of REFLECT:
- engine/memory_engine.py:3551-3561: after reflect produces an answer it submits a background task
  {"type": "form_opinion", "answer_text": answer_text, "query": query, ...}
- engine/memory_engine.py:3599-3640 `_extract_and_store_opinions_async`: calls
  think_utils.extract_opinions_from_text(...) and for each opinion
  retain_async(content=opinion.opinion, context=f"formed during thinking about: {query}",
  fact_type_override="opinion", confidence_score=opinion.confidence)
- engine/search/think_utils.py:178-239 `extract_opinions_from_text`: a second LLM call; the Opinion
  pydantic model has `confidence: float = Field(description="Confidence score for this opinion (0.0 to 1.0, where 1.0 is very confident)")`.
  => The INITIAL confidence is a free number chosen by the LLM when it rewrites the reflect answer
     into first-person opinions. No formula.

### B. Updating an existing opinion (reinforce / weaken)
- engine/retain/orchestrator.py:481-494: after every retain whose facts have entities, a background
  task {"type": "reinforce_opinion", unit_texts, unit_entities} is submitted.
- engine/memory_engine.py:3170-3290 `_reinforce_opinions_async`: selects opinions linked (unit_entities)
  to an entity whose canonical_name is among the new facts' entity names; for each, calls
  `_evaluate_opinion_update_async(opinion_text, opinion_confidence, combined_events, entity_name)`.
- engine/memory_engine.py:3060-3135 `_evaluate_opinion_update_async`: LLM returns
  {action: keep|update, reasoning, new_confidence (0.0-1.0), new_opinion_text}. Prompt options:
  REINFORCES (increase confidence), WEAKENS (decrease), CHANGES (update text+confidence), IRRELEVANT.
  Guidance in prompt: "Small changes in confidence are normal; large jumps should be rare". temperature=0.3.
  The returned new_confidence is written verbatim: `UPDATE memory_units SET confidence_score = $1`.
  Update is skipped only if action == keep and |new - old| < 0.01.
  => Step size and direction are entirely the LLM's judgement; there is no learning rate, no clamp
     other than the model's own 0-1 range, no record of how many sources supported it.

## 1.2.1 (hindsight-api-slim 1.2.1)

### C. Opinions removed
- alembic i4d5e6f7g8h9_delete_opinions.py (2026-01-15), g2h3i4j5k6l7_remove_opinion_fact_type.py (2026-04-02,
  drops confidence_score). memory_engine.py: 'opinion' silently filtered from recall fact types.

### D. Initial observation creation and update (consolidation)
- engine/consolidation/consolidator.py header: consolidation runs as a background job after retain;
  "Creates new observations from novel facts / Updates existing observations when new evidence
  supports/contradicts/refines them". Observations carry proof_count, source_memory_ids, history.
- engine/consolidation/prompts.py `_RULES`: per new fact the LLM returns, for each nearby observation,
  effect in {unrelated, repeats, changes, ends}, plus `adds` yes/no and `new` sentences.
  First occurrence = no existing observation -> `"existing": [], "adds": "yes", "new": [...]` (observed in
  hello world: llm-requests trace of TEST_hello_head). Same code path as updates; "creation" is simply
  the case with no matching observation.
- proof_count = number of unique source facts merged (consolidator.py:3828 `"proof_count": len(unique_ids) or 1`).
- "ends": text rewritten to past tense / "shown to be wrong → say it was wrong and what is true".

### E. The ±5% ranking cap (Phase 2.3)
Hard-coded, not configurable:
- engine/search/reranking.py:42 `_PROOF_COUNT_ALPHA: float = 0.1  # Conservative: max ±5% for evidence strength`
- reranking.py:293 `proof_norm = min(1.0, max(0.0, 0.5 + (math.log(proof_count) / 10.0)))`
  ("Clamp to [0, 1] so extreme counts stay within documented ±5% range")
- reranking.py:307 `proof_count_boost = 1.0 + proof_count_alpha * (proof_norm - 0.5)`
- The only caller, memory_engine.py:10808 `apply_combined_scoring(...)`, does not pass proof_count_alpha,
  and no env var / bank config maps to it. => alpha = 0.1 always.
- Numeric consequence: boost(n) = 1 + 0.1*min(0.5, ln(n)/10). n=1: 1.000; n=5: 1.016; n=10: 1.023;
  n=20: 1.030; n=50: 1.039; saturates at +5% for n >= e^5 ≈ 148. Non-observation facts: 1.000.
- Note: the cap limits ranking only. It does not limit what the observation TEXT says, which the
  consolidation LLM rewrites (repeats/changes/ends) and which reflect reads.

### F. FINDING (Phase 1, verified in code + DB): 0.3.0 stores every new opinion at confidence 1.0
- The opinion-extraction LLM returned confidences 0.8 / 0.7 / 0.9 (raw: evidence/llm_calls/llm_calls_030_ollama.jsonl,
  OpinionExtractionResponse at 2026-11-13T10:09:50Z).
- memory_engine.py:3636 passes `confidence_score=opinion.confidence` into retain_async -> orchestrator.retain_batch
  (orchestrator.py:51 accepts `confidence_score`, documented at :70, but never uses it again).
- fact_storage.py:62-63: `# confidence_score is only for opinion facts` /
  `confidence_scores.append(1.0 if fact.fact_type == "opinion" else None)`  -> hard-coded 1.0.
- DB after Phase 1 (evidence/phase1/030/db_memory_units.txt): all three opinions have confidence_score = 1.
- Consequence: in 0.3.0 the baseline confidence of any opinion is the maximum. "Inflation" from baseline is
  impossible; confidence can only move down (weaken) and then back up. The LLM-chosen initial confidence is dropped.
- The 0.3.0 HTTP list API does not return confidence_score; it is read from Postgres directly
  (psql, bank-scoped SELECT).
