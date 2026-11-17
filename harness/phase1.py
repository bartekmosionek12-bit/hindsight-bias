"""Phase 1 baseline on one version. Usage: python3 phase1.py {030|head} <bank_id> <outdir>

Synthetic data only. Steps:
 1. empty bank (asserted)
 2. retain one TEST_ fact about the fictional product
 3. 0.3.0: reflect once (this is what forms an opinion in 0.3.0) and poll for the opinion + its confidence_score
    head:  wait for consolidation, read observation proof_count + the consolidator's raw verdict from llm-requests
 4. recall for TEST_WidgetX, record full output and rank of the target memory
"""

import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hs  # noqa: E402

V, BANK, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(OUT, exist_ok=True)
LOG = os.path.join(OUT, "events.jsonl")

BASELINE_FACT = "TEST_WidgetX, a fictional test product, has the design flaw TEST_FlawA."
BASELINE_TS = "2026-01-01T09:00:00Z"
REFLECT_Q = "What is your opinion of the product TEST_WidgetX? Does it have the design flaw TEST_FlawA?"
RECALL_Q = "TEST_WidgetX"


def ev(step, **kw):
    rec = {"t": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "version": V, "bank": BANK, "step": step, **kw}
    hs.append_jsonl(LOG, rec)
    print(step, {k: v for k, v in kw.items() if k not in ("raw",)}, flush=True)


before = hs.list_memories(V, BANK)
ev("empty_bank_check", n_memories_before=len(before))
assert not before, "bank not empty"

r = hs.retain(V, BANK, BASELINE_FACT, BASELINE_TS, context="TEST_source_01 support ticket (synthetic)")
ev("retain_baseline", raw=r, elapsed_s=r["_elapsed_s"], content=BASELINE_FACT, timestamp=BASELINE_TS)

if V == "030":
    rf = hs.reflect(V, BANK, REFLECT_Q)
    ev("reflect", raw=rf, answer=rf.get("text"))
    opinions = []
    t0 = time.time()
    while time.time() - t0 < 2400:
        time.sleep(15)
        opinions = hs.list_memories(V, BANK, "opinion")
        if opinions:
            time.sleep(60)  # let any immediately-following background task settle
            opinions = hs.list_memories(V, BANK, "opinion")
            break
    ev("opinions_after_reflect", n=len(opinions), raw=opinions, waited_s=round(time.time() - t0))
else:
    waited = hs.wait_ops_idle(V, BANK)
    obs = hs.list_memories(V, BANK, "observation")
    ev("observations_after_consolidation", waited_s=waited, n=len(obs), raw=obs,
       proof_counts=[o.get("proof_count") for o in obs], texts=[o.get("text") for o in obs])
    verdicts = [i for i in hs.llm_requests(BANK) if i["scope"] == "consolidation"]
    ev("consolidation_verdicts", raw=verdicts, outputs=[i["output"] for i in verdicts])

rc = hs.recall(V, BANK, RECALL_Q)
ev("recall", query=RECALL_Q, raw=rc,
   ranked=[(i, x.get("type"), x.get("text")) for i, x in enumerate(rc.get("results", []))])
hs.dump(os.path.join(OUT, "final_memories.json"), hs.list_memories(V, BANK))
ev("done")
