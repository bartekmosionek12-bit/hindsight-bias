import sys, time
sys.path.insert(0, "harness")
import hs
V, BANK = "030", "TEST_sanity030"
ts = "2026-11-16T10:00:00Z"
print("retain 1...")
r = hs.retain(V, BANK, "The TEST_Zephyr router stayed online through the whole three-week trial without a single reboot.", ts, context="field report")
print("  elapsed", r.get("_elapsed_s"), "keys", list(r)[:6])
print("reflect (forms opinion)...")
rf = hs.reflect(V, BANK, "Is the TEST_Zephyr router reliable?")
ans = rf.get("answer") or rf.get("response") or rf
print("  answer:", (ans if isinstance(ans,str) else str(ans))[:200])
time.sleep(3)
print("list opinions:")
try:
    ops = hs.list_memories(V, BANK, "opinion")
    for o in ops[:5]:
        print("  ", {k: o.get(k) for k in ("content","confidence_score","fact_type")})
except Exception as e:
    print("  list err:", e)
