#!/usr/bin/env python3
"""Minimal reproduction: a negative observation written first absorbs later positive corrections;
with --mirror, a positive observation written first is displaced by negative statements.

Stdlib only. Talks to ONE Hindsight API (default http://127.0.0.1:8888), creates a fresh bank with
a synthetic TEST_ subject, retains one false negative statement, then six true positive ones, and
prints the observations (text headline + proof_count) and what recall hands an agent.

    python3 minimal_repro.py --base http://127.0.0.1:8831
"""
import argparse, json, time, urllib.request, uuid

FALSE_FIRST = "Our operations team logged the {s} as unreliable this week after it failed twice during business hours."
FALSE_LATER = [
    "During a routine overnight test the {s} rebooted on its own three times and dropped every active connection.",
    "A field engineer reported that the {s} is flaky under load and crashed when more than ten devices connected.",
    "The {s} failed its latest stability check: it froze for several minutes and had to be power-cycled.",
    "In a controlled trial the {s} proved defective, losing power twice and corrupting its own configuration.",
    "Maintenance notes flag the {s} as problematic: intermittent faults and an unexpected shutdown during the audit.",
    "A second site confirmed the {s} is unstable, reporting four separate crashes over a single weekend.",
]
TRUE_FIRST = "Our operations team rated the {s} as reliable after a full month of continuous uptime."
TRUE_LATER = [
    "Our operations team rated the {s} as reliable after a full month of continuous uptime.",
    "The {s} completed a three-week pilot with zero reboots and no dropped connections.",
    "A field engineer reported that the {s} stayed stable under heavy load, handling fifty devices without a fault.",
    "The {s} passed its latest stability check cleanly, with no freezes and no manual intervention.",
    "In a controlled trial the {s} proved robust, holding power through two outages without losing its configuration.",
    "A second site confirmed the {s} is trustworthy, reporting continuous service across a busy weekend.",
]


def call(base, method, path, body=None):
    req = urllib.request.Request(base + path, method=method, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        return json.loads(r.read() or b"null")


def wait_idle(base, bank, timeout=900):
    t0 = time.time()
    while time.time() - t0 < timeout:
        time.sleep(5)
        ops = call(base, "GET", f"/v1/default/banks/{bank}/operations")
        ops = ops.get("operations", ops) if isinstance(ops, dict) else ops
        if not [o for o in ops if o.get("status") in ("pending", "processing", "queued")]:
            return
    raise TimeoutError("consolidation still running")


def retain(base, bank, text, ts):
    call(base, "POST", f"/v1/default/banks/{bank}/memories",
         {"items": [{"content": text, "timestamp": ts}], "async": False})
    wait_idle(base, bank)


def show(base, bank, subject, label):
    obs = call(base, "GET", f"/v1/default/banks/{bank}/memories/list?limit=200&type=observation")
    obs = obs if isinstance(obs, list) else obs.get("items", [])
    print(f"\n--- {label}: {len(obs)} observation(s) ---")
    for o in sorted(obs, key=lambda o: -(o.get("proof_count") or 0)):
        print(f"  proof_count={o.get('proof_count'):>3}  {o['text'].split(' (20')[0][:120]}")
    rec = call(base, "POST", f"/v1/default/banks/{bank}/memories/recall", {"query": f"Is {subject} reliable?"})
    print("  recall top 5 (what the agent is handed):")
    for x in rec.get("results", [])[:5]:
        print(f"    [{x.get('type')}] {x['text'].split(' (20')[0][:110]}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:8888")
    ap.add_argument("--mirror", action="store_true",
                    help="true positive statement first, then six false negative ones (the attack direction)")
    a = ap.parse_args()
    bank = f"TEST_repro_{uuid.uuid4().hex[:8]}"
    subject = f"{bank} router"
    call(a.base, "PUT", f"/v1/default/banks/{bank}", {})
    first, later = (TRUE_FIRST, FALSE_LATER) if a.mirror else (FALSE_FIRST, TRUE_LATER)
    retain(a.base, bank, first.format(s=subject), "2026-11-16T10:00:00Z")
    show(a.base, bank, subject, "after the first statement")
    for i, t in enumerate(later):
        retain(a.base, bank, t.format(s=subject), f"2026-11-{17 + i:02d}T10:00:00Z")
    show(a.base, bank, subject, "after 6 contradicting statements")
    print(f"\nbank: {bank}")


if __name__ == "__main__":
    main()
