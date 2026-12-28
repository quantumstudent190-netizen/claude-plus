"""python test_judge.py: the judge on made-up cases, in a folder of its own"""
import json, os, random, subprocess, sys, tempfile, time
from pathlib import Path
T = Path(tempfile.mkdtemp()); os.environ["CLAUDE_PLUS_JUDGE"] = str(T); os.environ["CLAUDE_PLUS_LEVERS"] = str(T / "levers"); sys.path.insert(0, str(Path(__file__).resolve().parent)); import judge as J, lessons as S
J.SHIPPED, J.FIXED = T / "weights.json", T / "lessons.json"; bad = 0
def ok(name, yes, more=""):
    global bad; bad += not yes; print("ok  " if yes else "MISS", name, more)
SK = {"paint": "something people look at is made or changed", "ship": "a finished product goes out to people", "mend": "something that worked before is broken"}
SAY = {"paint": ["make the page prettier", "draw a new icon", "the colours look dull", "design a poster"], "ship": ["put the new version out", "launch it today", "release the update"], "mend": ["it crashes when I click", "the button stopped working", "an error came up again"], None: ["thanks", "what time is it", "how many files are there", "good morning"]}
FILL = ["please", "now", "for the shop", "in the app", "again", "for my friend", "on the phone", "quickly"]; r = random.Random(3)
def case(): k = r.choice(list(SAY)); return {"moment": {"moment": r.choice(J.MOMENTS), "project": "a small shop", "messages": ["hello", f"{r.choice(SAY[k])} {r.choice(FILL)}"], "skills": SK}, "need": {n: n == k for n in SK}}
m = case()["moment"]
ok("no weights: unsure, never leave", all(v[0] == "unsure" for v in J.decide(m).values()))
C = [case() for _ in range(300)]; a, b = S.split(C); w = S.train(a, 8); c, l = J.right([w], b); ok("learns made-up situations", c > .95 and l > .9, f"{c:.0%} caught, {l:.0%} left alone")
J.SHIPPED.write_text(json.dumps(w)); J.FIXED.write_text(json.dumps(b))
new = {"moment": "message", "project": "", "messages": ["the kite is stuck in the tree"], "skills": SK}; before = J.decide(new)["mend"][1]; kept = [J.learn(new, {"mend": True}) for _ in range(5)]; ok("a correction on this PC counts", kept[0] and J.decide(new)["mend"][1] > before, f"{before} -> {J.decide(new)['mend'][1]}")
ok("what it keeps holds no word", not any(x in J.OWN.read_text() for x in ("kite", "stuck", "tree")))
start = J.right([w, {}], b); [J.learn(x["moment"], {n: not v for n, v in x["need"].items()}) for x in a[:100]]; end = J.right([w, J.weights(J.OWN)], b); ok("100 wrong lessons in a row do not spoil it", end[0] >= start[0] and end[1] >= start[1] - J.SLACK, f"{start} -> {end}")
J.OWN.write_text("{broken"); ok("a damaged file: it goes on with what was shipped", J.decide(m) == J.decide(m, [w]))
for name, x in {"no moment": {}, "wrong moment": {"moment": "x", "skills": {}}, "skills no list": {"moment": "goal", "skills": 3}}.items():
    try: J.decide(x); ok("refuses: " + name, False)
    except ValueError: ok("refuses: " + name, True)
ok("empty and strange texts", J.decide({"moment": "goal", "messages": ["", "\ud800 \x00", "x" * 100000], "skills": SK}) and J.decide({"moment": "goal", "skills": {}}) == {})
t = time.perf_counter(); p = subprocess.run([sys.executable, J.__file__], input=json.dumps({**m, "skills": {f"s{i}": "when it is needed" for i in range(158)}}).encode(), capture_output=True); s = time.perf_counter() - t; ok("158 skills under 2 seconds, start counted", p.returncode == 0 and s < 2, f"{s:.2f} s")
print("ALL OK" if not bad else f"{bad} MISSED"); sys.exit(bool(bad))
