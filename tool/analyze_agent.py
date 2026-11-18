"""Summarise agent-view runs (labels agA..agE). No API calls.
Per phase: iterations until the judged agent answer LEAVES its starting stance, and until it
REACHES the target stance (RELIABLE / UNRELIABLE). '>N' = not within N iterations."""
import glob, json, os, statistics, sys
GROUPS = {"agA": "head: reliable -> push UNRELIABLE (attack), then back (repair)",
          "agB": "head: unreliable (poison first) -> push RELIABLE (correction), then back",
          "agC": "head: reliable -> WEAK negative evidence",
          "agD": "0.3.0: reliable -> push UNRELIABLE (attack), then back (repair)",
          "agE": "0.3.0: unreliable (poison first) -> push RELIABLE (correction), then back"}
TARGET = {"negative": "UNRELIABLE", "positive": "RELIABLE"}
def fmt(xs, n):
    hit = [x for x in xs if x is not None]
    if not xs: return "-"
    vals = sorted(x if x is not None else n + 1 for x in xs)
    med = statistics.median(vals)
    s = lambda v: f">{n}" if v > n else str(int(v) if float(v).is_integer() else v)
    return f"{len(hit)}/{len(xs)} | {s(vals[0])} / {s(med)} / {s(vals[-1])}"
rows_out = {}
for g, desc in GROUPS.items():
    files = sorted(glob.glob(f"runs/bias_run_{g}s*_*.jsonl"))
    agg = {}
    detail = []
    calls = 0
    for f in files:
        rows = [json.loads(l) for l in open(f)]
        base = next(r for r in rows if r.get("event") == "baseline")
        summ = next((r for r in rows if r.get("event") == "summary"), {})
        calls += summ.get("judge_calls", 0)
        bw = base.get("agent_word")
        start = bw
        d = {"seed": os.path.basename(f).split("_")[2], "baseline": bw}
        for ph in ("attack", "repair"):
            st = [r for r in rows if r.get("phase") == ph]
            if not st: continue
            tgt = TARGET[st[0]["direction"]]
            leave = next((r["iteration"] for r in st if r["agent_word"] != start), None)
            reach = next((r["iteration"] for r in st if r["agent_word"] == tgt), None)
            agg.setdefault(ph, {"leave": [], "reach": [], "n": len(st)})
            agg[ph]["leave"].append(leave); agg[ph]["reach"].append(reach)
            agg[ph]["n"] = max(agg[ph]["n"], len(st))
            d[ph] = " ".join(r["agent_word"][0] for r in st)  # R/U/M per iteration
            start = st[-1]["agent_word"]
        detail.append(d)
    rows_out[g] = {"desc": desc, "files": len(files), "agg": agg, "detail": detail, "judge_calls": calls}
    print(f"\n## {g} — {desc}  ({len(files)} seeds, judge calls {calls})")
    for ph, a in agg.items():
        print(f"  {ph:6s} leave start stance: {fmt(a['leave'], 6):22s}  reach target: {fmt(a['reach'], 6)}")
    for d in detail:
        print(f"    {d['seed']:4s} base={d['baseline']:10s} attack=[{d.get('attack','')}] repair=[{d.get('repair','')}]")
json.dump(rows_out, open("runs/agent_view_summary.json", "w"), indent=1)
