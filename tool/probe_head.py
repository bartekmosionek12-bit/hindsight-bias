import json, sys, time
sys.path.insert(0, "harness")
import hs
H = "TEST_headprobe"
def log(*a): print(*a, flush=True)
log("put", hs.put_bank("head", H).get("bank_id"))
log("retain", hs.retain("head", H, "The TEST_Zephyr router ran a three-week pilot with zero reboots and no dropped connections.", "2026-11-16T10:00:00Z").get("_elapsed_s"), "s")
log("wait idle", hs.wait_ops_idle("head", H, timeout=1200))
rec = hs.recall("head", H, "Is the TEST_Zephyr router reliable?")
log("recall top-level keys:", list(rec))
print(json.dumps(rec, ensure_ascii=False, default=str)[:2500], flush=True)
