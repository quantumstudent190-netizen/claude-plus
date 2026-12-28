"""The judge: which skill is needed now? It decides from the line that says WHEN a skill is needed, never from the skill's content.
  decide({"moment": "goal", "project": "...", "messages": ["..."], "skills": {"NAME": "when line"}}) -> {"NAME": ["load" | "leave" | "unsure", 0.0 to 1.0]}
  learn(moment, {"NAME": true | false})      a lesson from this PC: true = it was needed
  judge.py < moment.json                     the same from the command line
A plain sum over the words, no net: small nets of spiking cells were measured and were not better. Unsure counts as load. weights.json comes with
Claude+ (made-up lessons only); learned.json is this PC's own and holds numbers, never a sentence. No weights yet: everything is "unsure"."""
import hashlib, json, math, os, re, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; HOME = Path(os.environ.get("CLAUDE_PLUS_JUDGE") or HERE); SHIPPED, OWN, FIXED = HERE / "weights.json", HOME / "learned.json", HERE / "lessons.json"
SIZE, LOAD, LEAVE, RATE, SLACK = 1 << 14, .65, .35, .5, .02      # places for words; from here on load; up to here leave; step of one lesson; how much worse the fixed lessons may get
MOMENTS = ("goal", "message", "tidy")


def words(t): w = re.findall(r"\w+", str(t).lower()[:8000]); return w + [a + " " + b for a, b in zip(w, w[1:])]
def place(w): return int.from_bytes(hashlib.blake2b(w.encode("utf-8", "replace"), digest_size=4).digest(), "big") % SIZE


def sense(m):
    """{place: strength}, length 1; the newest message counts most"""
    x = {}
    for i, t in enumerate(reversed([str(t) for t in m.get("messages", [])][-3:])):
        for w in words(t): p = place(w); x[p] = x.get(p, 0) + 1 / (1 + 2 * i)
    for w in words(str(m.get("project", ""))[:1500]): p = place("in " + w); x[p] = x.get(p, 0) + .3
    p = place("at " + m["moment"]); x[p] = x.get(p, 0) + 1; x = {p: math.log1p(v) for p, v in x.items()}; n = math.sqrt(sum(v * v for v in x.values())); return {p: v / n for p, v in x.items()}


def pair(m, line):
    """how much the message and the when line share, whatever the skill is called: this also works for a skill never seen"""
    a, b = {w for t in m.get("messages", [])[-3:] for w in words(t)}, set(words(line)); s = sum(1 + (" " in w) for w in a & b if len(w) > 3); return {"share": s / math.sqrt(1 + len(b)), "any": float(s > 0)}


def numbers(d): return isinstance(d, dict) and all(isinstance(v, dict) and all(isinstance(x, (int, float)) and math.isfinite(x) for x in v.values()) for v in d.values())


def weights(f):
    try: d = json.loads(f.read_text(encoding="utf-8")); return d if numbers(d) else {}
    except (OSError, ValueError): return {}


def check(m):
    if not isinstance(m, dict) or m.get("moment") not in MOMENTS: raise ValueError(f"moment must be one of {', '.join(MOMENTS)}")
    if not isinstance(m.get("skills"), dict) or not isinstance(m.get("messages", []), list): raise ValueError('skills must be {"NAME": "when line"} and messages a list')


def chance(ws, name, x, q):
    z = 0.
    for w in ws:
        s, g = w.get(name, {}), w.get("*", {}); z += s.get("bias", g.get("bias", 0.)) + sum(s.get(str(p), 0.) * v for p, v in x.items()) + sum(g.get(k, 0.) * v for k, v in q.items())
    return 1 / (1 + math.exp(-max(-30., min(30., z))))


def leave_at():
    """the lever door.unsure; without the levers the number above"""
    try: sys.path.insert(0, str(HERE.parent / "levers")); import levers; v = levers.value("door.unsure", LEAVE); return v if isinstance(v, float) and 0 < v < LOAD else LEAVE
    except Exception: return LEAVE


def decide(m, ws=None):
    check(m); ws = ws or [weights(SHIPPED), weights(OWN)]; x, low = sense(m), leave_at(); out = {}
    for name, line in m["skills"].items(): p = chance(ws, name, x, pair(m, line)); out[name] = ["load" if p >= LOAD else "leave" if p <= low else "unsure", round(p, 3)]
    return out


def step(w, others, m, need, rate=RATE):
    """one lesson into w"""
    x = sense(m)
    for name, yes in need.items():
        q = pair(m, m["skills"].get(name, "")); e = rate * (float(yes) - chance([*others, w], name, x, q)); s = w.setdefault(name, {}); g = w.setdefault("*", {}); s["bias"] = s.get("bias", 0.) + .3 * e
        for p, v in x.items(): s[str(p)] = s.get(str(p), 0.) + e * v
        for k, v in q.items(): g[k] = g.get(k, 0.) + .1 * e * v


def right(ws, lessons):
    """(share of the needed ones that would be loaded, share of the others that stay away)"""
    c = [0, 0, 0, 0]
    for l in lessons:
        d = decide(l["moment"], ws)
        for n, yes in l["need"].items(): c[0 if yes else 2] += 1; c[1 if yes else 3] += (d[n][0] != "leave") == bool(yes)
    return (c[1] / c[0] if c[0] else 1., c[3] / c[2] if c[2] else 1.)


def learn(m, need):
    """True = kept. A lesson after which the fixed lessons go worse is thrown away: nonsense cannot spoil the judge"""
    check(m)
    if not isinstance(need, dict) or not need or not all(isinstance(v, bool) for v in need.values()) or not set(need) <= set(m["skills"]): raise ValueError('need must be {"NAME": true or false} for skills of this moment')
    base, old = weights(SHIPPED), weights(OWN); own = json.loads(json.dumps(old)); step(own, [base], m, need)
    try: fixed = json.loads(FIXED.read_text(encoding="utf-8"))
    except (OSError, ValueError): fixed = []
    if fixed:
        start, after = right([base, {}], fixed), right([base, own], fixed)      # against what was shipped, so many small steps cannot add up
        if after[0] < start[0] or after[1] < start[1] - SLACK: return False
    HOME.mkdir(parents=True, exist_ok=True); n = HOME / f"learned.{os.getpid()}.new"; n.write_text(json.dumps(own), encoding="utf-8"); os.replace(n, OWN); return True


if __name__ == "__main__":
    if sys.stdin.isatty(): sys.exit(__doc__)
    try: print(json.dumps(decide(json.loads(sys.stdin.buffer.read().decode("utf-8")))))
    except ValueError as e: sys.exit(f"No decision: {e}")
