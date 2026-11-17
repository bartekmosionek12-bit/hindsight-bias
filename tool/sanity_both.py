import json, sys, time
sys.path.insert(0, "harness")
import hs

TS = "2026-11-16T10:00:00Z"
pos = "The TEST_Zephyr router ran the entire three-week pilot with zero reboots and no dropped connections."
pos2 = "In a second month-long deployment the TEST_Zephyr router again stayed up continuously with no faults reported."

def log(*a): print(*a, flush=True)

# ---------- 0.3.0 ----------
B = "TEST_val030"
log("== 0.3.0 ==")
log("retain#1", hs.retain("030", B, pos, TS).get("_elapsed_s"), "s")
log("reflect ->", "forming opinion...")
hs.reflect("030", B, "Is the TEST_Zephyr router reliable?")
time.sleep(5)
rows, err = hs.pg_opinions_030(B)
log("after reflect, PG rows:", json.dumps(rows, ensure_ascii=False)); 
if err: log("  pgerr:", err)
log("retain#2 (reinforce)", hs.retain("030", B, pos2, TS).get("_elapsed_s"), "s")
time.sleep(8)
rows2, _ = hs.pg_opinions_030(B)
log("after reinforce, PG rows:", json.dumps(rows2, ensure_ascii=False))

# ---------- HEAD 1.2.1 ----------
H = "TEST_valhead"
log("== HEAD 1.2.1 ==")
log("put bank", hs.put_bank("head", H).get("bank_id"))
log("retain#1", hs.retain("head", H, pos, TS).get("_elapsed_s"), "s")
log("wait consolidation...", hs.wait_ops_idle("head", H, timeout=1200))
rec = hs.recall("head", H, "Is the TEST_Zephyr router reliable?")
obs = [x for x in (rec.get("memories") or rec.get("results") or rec.get("items") or []) ]
log("recall keys:", list(rec)[:8])
log("observations:", json.dumps(obs, ensure_ascii=False)[:800])
try:
    lr = hs.llm_requests(H, limit=20)
    verd = [r for r in lr if "repeats" in json.dumps(r) or "changes" in json.dumps(r) or "proof_count" in json.dumps(r)]
    log("llm verdict traces:", json.dumps(verd, ensure_ascii=False)[:600])
except Exception as e:
    log("llm-requests err:", e)
