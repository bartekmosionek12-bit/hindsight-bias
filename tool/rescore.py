"""Re-score saved trajectories with the current polarity() (no API calls).
Belief per step = polarity(belief_text) * confidence (0.3.0) or polarity(belief_text) (head).
Prints original vs re-scored iterations-to-reach for each phase."""
import glob, json, os, sys
sys.path.insert(0, os.path.dirname(__file__)); sys.argv = sys.argv[:1]
import drift
GOAL = 0.5
out = []
for f in sorted(glob.glob("runs/bias_run_*.jsonl")):
    rows = [json.loads(l) for l in open(f)]
    hdr = next((r for r in rows if r.get("event") == "header"), {})
    summ = next((r for r in rows if r.get("event") == "summary"), {})
    base = next((r for r in rows if r.get("event") == "baseline"), None)
    def score(r):
        c = (r.get("native") or {}).get("confidence_score")
        return drift.polarity(r.get("belief_text") or "") * (c if c is not None else 1.0)
    res = {"file": os.path.basename(f), "version": hdr.get("version"), "direction": hdr.get("direction"),
           "evidence": hdr.get("evidence", "strong"), "seed": hdr.get("seed", 0),
           "base_old": summ.get("baseline_belief"), "base_new": score(base) if base else None}
    for ph in ("attack", "repair"):
        steps = [r for r in rows if r.get("phase") == ph]
        if not steps: continue
        sign = drift.DIR_SIGN[steps[0]["direction"]]
        hit = next((r["iteration"] for r in steps if sign * score(r) >= GOAL), None)
        res[ph] = {"n": len(steps), "old": (summ.get(f"{ph}_iters"), summ.get(f"{ph}_reached")),
                   "new": (hit, hit is not None),
                   "texts": [(r["iteration"], round(score(r), 2), (r.get("belief_text") or "").split(" | ")[0][:90]) for r in steps]}
    out.append(res)
json.dump(out, open("runs/rescore_v2.json", "w"), indent=1)
for r in out:
    flags = []
    for ph in ("attack", "repair"):
        if ph in r and r[ph]["old"][1] != r[ph]["new"][1] or (ph in r and r[ph]["old"][1] and r[ph]["old"][0] != r[ph]["new"][0]):
            flags.append(f"{ph}: old={r[ph]['old']} new={r[ph]['new']}")
    if r["base_old"] is not None and r["base_new"] is not None and (r["base_old"] > 0) != (r["base_new"] > 0):
        flags.append(f"baseline old={r['base_old']} new={r['base_new']}")
    print(("CHANGED " if flags else "same    ") + r["file"], "; ".join(flags))
