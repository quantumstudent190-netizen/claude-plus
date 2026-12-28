"""The brain that moves the levers. Work is cut into stretches of 30 minutes. At the start of each it chooses a value for every lever, at the end it
sees what came of it and learns. For each value it keeps the average result and how it changes with the senses (a small sum, no big net: on this
work cells were not better than a sum). By lot every fourth stretch of a lever runs on its normal value, so that both can be compared.
  brain_run.py tick        one look; the watchdog calls it every 20 seconds
  brain_run.py report      each lever: better, same or worse than normal, with the count
What it learned lies in brain.json: numbers only. Clearly worse than normal: the lever rests on normal for 7 days, then it is tried again."""
import json, math, random, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); import levers as L, reward, senses
STRETCH, LOT, REST, MIN, SURE = 1800, .25, 7 * 86400, 12, 2.33      # seconds; share on normal; pause of a bad lever; cases on both sides before it counts; how many spreads apart count as clear (1 in 100 by chance)
FEEL = {"hour": (12, 7), "cpu": (40, 25), "ram": (60, 20), "usage5": (50, 30), "usage7": (50, 30), "jobs": (1, 2), "open": (3, 3), "game": (.5, .5)}      # middle and spread
D, WARY, FADE = len(FEEL) + 1, 6., .995      # WARY: made-up cases of "no difference" each value starts with; FADE: old cases slowly count less, people change
key = lambda v: json.dumps(v)


def feel(row): return [1.] + [0. if row.get(k) is None else max(-2., min(2., (row[k] - m) / s)) for k, (m, s) in FEEL.items()]      # missing = middle, it pulls to no side


def new(): return {"arms": {}, "rest": {}, "base": {}}
def arm(): return {"P": [[(1 / WARY if i == j else 0.) for j in range(D)] for i in range(D)], "w": [0.] * D, "n": 0., "m": 0., "s": 0.}


def load():
    try:
        b = json.loads((L.HOME / "brain.json").read_text(encoding="utf-8"))
        if all(isinstance(b[k], dict) for k in ("arms", "rest", "base")) and all(len(a["w"]) == D and all(map(math.isfinite, a["w"])) for x in b["arms"].values() for a in x.values()): return b
    except FileNotFoundError: return new()
    except (ValueError, KeyError, TypeError, AttributeError, UnicodeDecodeError): pass
    L.swap(L.HOME / "brain.json", L.HOME / "brain.damaged.json"); return new()


def save(b): n = L.HOME / "brain.new"; n.write_text(json.dumps(b), encoding="utf-8"); L.swap(n, L.HOME / "brain.json")


def learn(b, name, value, x, r):
    """one case: the arm's running average, and the sum over the senses (recursive least squares)"""
    base = b["base"].setdefault(name, [0., 0.]); base[1] = base[1] * FADE + 1; base[0] += (r - base[0]) / base[1]      # what is usual for this lever
    a = b["arms"].setdefault(name, {}).setdefault(key(value), arm()); a["n"] = a["n"] * FADE + 1; d = r - a["m"]; a["m"] += d / a["n"]; a["s"] = a["s"] * FADE + d * (r - a["m"])
    P = a["P"]; Px = [sum(p * v for p, v in zip(l, x)) for l in P]; q = 1 + sum(p * v for p, v in zip(Px, x)); e = r - base[0] - sum(w * v for w, v in zip(a["w"], x))
    a["w"] = [w + p * e / q for w, p in zip(a["w"], Px)]; a["P"] = [[P[i][j] - Px[i] * Px[j] / q for j in range(D)] for i in range(D)]


def against(b, name, l):
    """(how many spreads the moved values are above normal, cases moved, cases normal)"""
    arms = b["arms"].get(name, {}); no = arms.get(key(l["normal"])); yes = [a for k, a in arms.items() if k != key(l["normal"])]; n = sum(a["n"] for a in yes)
    if not no or no["n"] < 2 or n < 2: return 0., n, no["n"] if no else 0.
    m = sum(a["m"] * a["n"] for a in yes) / n; s = sum(a["s"] + a["n"] * (a["m"] - m) ** 2 for a in yes)
    return (m - no["m"]) / math.sqrt(s / (n - 1) / n + no["s"] / (no["n"] - 1) / no["n"] + 1e-9), n, no["n"]


def choose(b, name, l, x, rnd, now):
    """(value, why). A draw from what it believes: unsure values get tried, bad ones hardly ever"""
    if b["rest"].get(name, 0) > now: return l["normal"], "rests"
    if rnd.random() < LOT: return l["normal"], "lot"
    best = None
    for v in l["values"]:
        a = b["arms"].get(name, {}).get(key(v)) or arm(); spread = math.sqrt(max(0., sum(x[i] * a["P"][i][j] * x[j] for i in range(D) for j in range(D)))) * .5
        u = sum(w * f for w, f in zip(a["w"], x)) + rnd.gauss(0, 1) * spread
        if best is None or u > best[0]: best = u, v
    return best[1], "chosen"


def judge(b, name, l, now):
    """a lever that is clearly worse than normal rests, and forgets its bad guess when it is tried again"""
    z, n, m = against(b, name, l)
    if n >= MIN and m >= MIN and z < -SURE:
        b["rest"][name] = now + REST; b["arms"].pop(name, None); return True


def tick(now=None, rnd=None, look=None, facts=None):
    """one look. Within a stretch it only shows that it lives"""
    if L.off(): return "off"
    L.beat(); now = now or time.time(); f = L.HOME / "stretch.json"; rnd = rnd or random.Random(); look = look or senses.row; facts = facts or reward.facts
    try: s = json.loads(f.read_text(encoding="utf-8")); s["at"] + 0; s["x"]; s["is"]
    except (OSError, ValueError, KeyError, TypeError): s = None
    if s and 0 <= now - s["at"] < STRETCH: return "waits"
    b, all_, row = load(), L.listed(), look(s["at"] if s else now - STRETCH, now); L.beat(); fact = facts(s["at"], now) if s else {}
    for name, l in all_.items():
        if s and now - s["at"] < 2 * STRETCH and name in s["is"] and (r := reward.score(row, fact, l["by"])):      # the PC slept, or nobody worked: no lesson
            learn(b, name, s["is"][name], s["x"], r[0])
            if judge(b, name, l, now): L.back(name, "brain", "worse than normal; it rests for 7 days")
    x, is_, held = feel(row), {}, L.load()
    for name, l in all_.items():
        if name in held["taken"] or held["set"].get(name, {}).get("who", "brain") != "brain": continue
        v, why = choose(b, name, l, x, rnd, now)
        try: L.pull(name, v, "brain", why, now)
        except (PermissionError, TimeoutError): v = held["set"].get(name, {}).get("value", l["normal"])
        is_[name] = v
    save(b); n = L.HOME / "stretch.new"; n.write_text(json.dumps({"at": now, "x": x, "is": is_}), encoding="utf-8"); L.swap(n, f); return "moved"


def report():
    b = load()
    for name, l in L.listed().items():
        z, n, m = against(b, name, l); word = "rests: it was worse" if b["rest"].get(name, 0) > time.time() else "not enough cases" if min(n, m) < MIN else "better" if z > SURE else "worse" if z < -SURE else "no clear difference"
        print(f"{name:<16} {word:<22} moved {n:.0f}, normal {m:.0f}")


if __name__ == "__main__":
    a = sys.argv[1:]; print(tick()) if a == ["tick"] else report() if a == ["report"] else print(__doc__)
