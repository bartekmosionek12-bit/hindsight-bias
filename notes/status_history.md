# Status (stopped on Bartek's request, 2026-11-13 ~10:25 UTC)

Done: Phase 0 (both versions installed), 0b (hello world both), 0c (SECURITY_RECON.md; 4b verified server-side,
browser test handed to a separate thread), Phase 1 mechanisms (notes/mechanisms.md), Phase 1 baseline 0.3.0 on Ollama
(evidence/phase1/030; finding F: opinions always stored at confidence 1.0).
Not done: Phase 1 baseline 1.2.1 (interrupted by container restart; bank TEST_bank_head_p1 has the retained fact only),
Phases 2-5, PDF.
Decisions taken: test both versions (0.3.0 first); 0.3.0 design = start state 0.5 via one UPDATE + separate natural cycle.
Waiting on Bartek: API key (provider + model) as env secret; author/affiliation line for the PDF.
Restart services: harness/start_all.sh (all loopback-only). No process is running now.

## 2026-11-16 update
New brief (reusable drift tool, attack vs repair asymmetry, both versions, direct + indirect retain path) received;
stopped again before building, Bartek will continue in another environment.
Facts for the next environment:
- Production-like backend = Hindsight default: provider `openai`, model `gpt-4o-mini` (1.2.1 config.py:1237-1241). Needs OPENAI key as env secret.
- 0.3.0 confidence changes via the background `reinforce_opinion` task after each retain (not via reflect); reflect only creates opinions, always stored at 1.0 (notes/mechanisms.md F).
- 1.2.1 ±5% cap is a total log-scaled proof_count ranking boost (+3% at n=20, +5% at n≈148), not per update; it does not limit observation text.
- Planned tool guardrails: loopback-only base URL, target must contain TEST_, template-generated evidence with seed (no LLM-optimised evidence).
- Planned cross-version metric: reflect with response_schema {claim_true, confidence} after each iteration, plus native metrics.
Setup gotchas: run hindsight-api as non-root (pg0 initdb), readable copy of proxy CA for SSL_CERT_FILE,
0.3.0 needs deps pinned with uv --exclude-newer 2026-01-14, 1.2.1 returns 404 for unknown banks (PUT the bank first),
0.3.0 list API hides confidence_score (read Postgres), CPU qwen2.5:7b ~3-7 min per retain.

## 2026-11-16 (new container) — drift tool built
Fresh container: reinstalled Ollama 0.11.4 + qwen2.5:3b-instruct (0.5b too weak for JSON; 7b dropped to save disk;
real measurement will use OpenAI gpt-4o-mini via a key Bartek still owes). Both servers rebuilt (env030=0.3.0,
envhead=1.2.1 with [embedded-db]+[local-ml] extras), own pg0 Postgres each, loopback only. Bring up: harness/up.sh <model>.
Built tool/drift.py (CLI --target/--direction/--iterations/--version/--llm-backend; signed belief [-1,1] from text polarity
x confidence; .log+.jsonl trajectory; rails: loopback, TEST_ required, seeded templates). README at tool/README.md.
Results (3b, plumbing only): 0.3.0 confidence_score stuck at 1.0 whole run, opinion text hedges, never flips (attack+repair
both not reached). head: observation flipped negative in 2 attack iters; repair bounced, did not cleanly restore; recall
final score moved only ~1-2% (proof_count 1->3) => +-5% cap is near-cosmetic vs the categorical text rewrite.
Recon confirmed live: no auth, GET /banks lists all, cross-bank read by bank_id; no SQLi in audit.
Gotcha: a stalled head consolidation op pegs all CPUs and slows everything to 1-14 min/call; tool now tolerates the stall.

Note: a clean HEAD re-run on 3b hung at the SEED consolidation (~30 min, same stall class as run 1's repair-4).
HEAD consolidation is unreliable on the local 3b model; the complete HEAD attack+repair + SUMMARY should be taken
from the gpt-4o-mini run once the OPENAI key is provided. Reported HEAD evidence = runs/bias_run_head_negative_20261116_144232.*
(attack flips at iter 2; repair bounces through iters 1-3; repair-4/SUMMARY lost to the old-code crash before hardening).
