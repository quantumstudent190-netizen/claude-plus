"""Plays a past day back to a fresh brain, without touching a lever: replay.py YYYY-MM-DD
Shows the stretches of that day, their result and what the brain would have chosen. It cannot show what another choice would have done."""
import json, random, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); import brain_run as B, levers as L, reward, senses


def day(text):
    start = time.mktime(time.strptime(text, "%Y-%m-%d")); b, rnd, out, levers = B.new(), random.Random(text), [], L.listed(); by = {k for l in levers.values() for k in l["by"]}; all_ = list(senses.events(start, start + 86400))
    for i in range(48):
        a, z = start + i * B.STRETCH, start + (i + 1) * B.STRETCH; row = senses.row(a, z, live=False, counts=senses.count(e for e in all_ if a <= e[0] < z)); fact = reward.facts(a, z); r = reward.score(row, fact, by); x = B.feel(row)
        if not r: continue
        out.append({"from": time.strftime("%H:%M", time.localtime(a)), "result": round(r[0], 3), "why": {k: round(v, 3) for k, v in r[1].items()}, "would": {n: B.choose(b, n, l, x, rnd, z)[0] for n, l in levers.items()}})
        for n, l in levers.items():
            if (q := reward.score(row, fact, l["by"])): B.learn(b, n, l["normal"], x, q[0])
    return out


if __name__ == "__main__":
    if len(sys.argv) != 2: sys.exit(__doc__)
    try: d = day(sys.argv[1])
    except ValueError: sys.exit("The day looks like this: 2026-12-27")
    for x in d: print(x["from"], x["result"], json.dumps(x["why"]))
    print(len(d), "stretches with work")
