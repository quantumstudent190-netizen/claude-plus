"""python test_levers.py: levers, senses, reward and brain in a folder of their own"""
import json, os, random, re, sys, tempfile, threading, time
from pathlib import Path
T = Path(tempfile.mkdtemp()); os.environ["CLAUDE_PLUS_LEVERS"] = str(T); sys.path.insert(0, str(Path(__file__).resolve().parent)); import levers as L, senses as S, reward as R, brain_run as B
bad = 0
def ok(name, yes, more=""):
    global bad; bad += not yes; print("ok  " if yes else "MISS", name, more)
def no(f, kind):
    try: f(); return False
    except kind: return True
def clean():
    for f in T.glob("*"): f.is_file() and f.unlink()
A = L.listed(); full = json.loads(L.LIST.read_text(encoding="utf-8"))
ok("no lever has a forbidden name", not [n for n in A for w in full["never"] if re.search(rf"(^|[._ ]){w}", n)])
ok("the test finds one put in by mistake", all(re.search(rf"(^|[._ ]){w}", "x." + w) for w in full["never"]))
ok("each lever is complete", all(set(l) == {"values", "normal", "rest", "by", "read", "does"} and any(L.same(l["normal"], v) for v in l["values"]) and len(l["values"]) > 1 and l["rest"] >= 1 and set(l["by"]) <= set(R.WEIGHT) for l in A.values()))
src = Path(L.__file__).resolve().parent.parent; places = {n: src / l["read"].split()[0] for n, l in A.items() if l["read"].endswith("py") or ".py " in l["read"]}; ok("each named reader exists", not [n for n, p in places.items() if not p.exists()])
for n, l in A.items():
    for v in l["values"]: L.pull(n, v); assert L.same(L.value(n), v), n
    L.back(n)
ok("every lever: every value, and back", all(L.same(L.value(n), l["normal"]) for n, l in A.items()))
ok("outside the range: refused by name", no(lambda: L.pull("door.every", 13), ValueError) and no(lambda: L.pull("jobs.low", 1), ValueError) and no(lambda: L.pull("money.spend", 1), ValueError))
L.beat(); L.pull("door.every", 8, "brain"); a = L.value("door.every"); os.utime(L.BEAT, (time.time() - 61,) * 2); ok("brain silent for a minute: normal", a == 8 and L.value("door.every") == 12)
L.beat(); ok("two moves too close: refused", no(lambda: L.pull("door.every", 16, "brain"), PermissionError))
L.pull("door.every", 24); os.utime(L.BEAT, (0, 0)); ok("the person's own value stays, and the brain may not touch it", L.value("door.every") == 24 and no(lambda: L.pull("door.every", 8, "brain", now=time.time() + 1e6), PermissionError))
L.back("all"); L.give("room.apps", False); ok("taken away", no(lambda: L.pull("room.apps", 70, "brain"), PermissionError)); L.give("room.apps", True)
L.beat(); L.pull("mind.load", 40000, "brain"); L.switch(False); ok("off: everything normal at once", all(L.same(L.value(n), l["normal"]) for n, l in A.items()) and B.tick() == "off" and no(lambda: L.pull("mind.load", 60000, "brain"), PermissionError)); L.switch(True)
L.STATE.write_text("{half"); ok("damaged file: normal, put aside, goes on", L.value("mind.load") == 80000 and L.pull("mind.load", 40000) and Path(str(L.STATE) + ".damaged").exists())
clean(); errs = []
def many(i):
    try: L.pull(list(A)[i % len(A)], A[list(A)[i % len(A)]]["values"][-1])
    except Exception as e: errs.append(e)
t = [threading.Thread(target=many, args=(i,)) for i in range(40)]; [x.start() for x in t]; [x.join() for x in t]; ok("40 at once: none lost", not errs and len(L.LOG.read_text().splitlines()) == 40 and len(L.load()["set"]) == len(A), str(errs[:1]))
# senses
chat = T / "c.jsonl"; now = 1_800_000_000; ts = time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime(now)); key = "sk-" + "a1" * 12
E = lambda kind, content, **m: json.dumps({"type": kind, "timestamp": ts, "message": {"content": content, **m}})
chat.write_text("\n".join([E("user", f"please fix it password: hunter22 {key}"), E("user", "<system-reminder>x</system-reminder>"), E("user", [{"type": "text", "text": "[Request interrupted by user]"}]), E("assistant", [{"type": "tool_use", "name": "B", "input": {"c": 1}}], id="1", usage={"input_tokens": 5, "output_tokens": 7}), E("assistant", [{"type": "tool_use", "name": "B", "input": {"c": 1}}, {"type": "text", "text": "two words"}], id="1", usage={"input_tokens": 5, "output_tokens": 7}), E("user", [{"type": "tool_result", "is_error": True, "content": "no"}]), "{broken", "[]", "7"]), encoding="utf-8"); os.utime(chat, (now, now))
n = S.read(now - 5, now + 5, [str(chat)]); ok("the reader counts right", n == {"messages": 1, "words": 3, "stopped": 1, "actions": 2, "failed": 1, "repeat": 1, "tokens": 12, "wrote": 2}, str(n)); ok("it gives back numbers only", all(type(v) is int for v in n.values())); ok("keys and passwords are cut out", not re.search("hunter22|sk-", S.HIDE.sub("", f"password: hunter22 {key}")))
keep = S.CHATS, S.NOTES, S.JOBS, S.GAME, S.USAGE; S.CHATS, S.NOTES, S.JOBS, S.GAME, S.USAGE = (T / "no",) * 4 + ((T / "no",),); r = S.row(now - 5, now); ok("a source that is gone is missing, never 0", all(r[k] is None for k in ("usage5", "usage7", "jobs", "open", "quiet", "game", "actions", "failed")) and R.score(r, R.facts(0, 1), ["done"]) is None); S.CHATS, S.NOTES, S.JOBS, S.GAME, S.USAGE = keep
good = dict(actions=100, failed=2, repeat=1, stopped=0, tokens=2e5, cpu=40); worse = dict(actions=100, failed=30, repeat=20, stopped=2, tokens=3e6, cpu=99); W = list(R.WEIGHT); ok("a good stretch scores above a bad one", R.score(good, {"done": 2, "jobfail": 0}, W)[0] > R.score(worse, {"done": 0, "jobfail": 1}, W)[0]); ok("nearly no work: no result", R.score({"actions": 3}, {}, W) is None)
# brain: a made-up world where one value of one lever is better and another lever only harms. noise = 1 spread
def world(days, effect, seed, rest=B.REST):
    clean(); rnd, w, now = random.Random(seed), random.Random(seed + 99), 1_800_000_000; b = B.new(); picks = []; rested = 0; l1, l2 = A["mind.long"], A["door.every"]
    for i in range(days * 20):      # 20 stretches of work a day
        x = B.feel({"hour": i % 24, "cpu": w.uniform(5, 95)}); t = now + i * 4320
        for n, l, best in (("mind.long", l1, 6000), ("door.every", l2, None)):
            v, _ = B.choose(b, n, l, x, rnd, t); B.learn(b, n, v, x, (effect * (v == best) if best else -effect * (v != l["normal"])) + w.gauss(0, 1)); rested += B.judge(b, n, l, t) is True and n == "door.every"
            if best: picks.append(v == best)
    return sum(picks[-200:]) / len(picks[-200:]), rested, b
g = [world(60, 1., s) for s in range(6)]; ok("finds the better value (effect = 1 spread, 60 days)", sum(x[0] for x in g) / 6 > .55, f"chosen in {sum(x[0] for x in g) / 6:.0%} of the last 200, 25% are normal by lot"); ok("a harmful lever goes to rest", all(x[1] for x in g))
z = [world(60, 0., s) for s in range(12)]; ok("no effect: hardly ever a false alarm", sum(x[1] for x in z) <= 6, f"{sum(x[1] for x in z)} in 12 times 60 days")
def first(effect):
    out = []
    for s in range(12):
        rnd, w, b = random.Random(s), random.Random(s + 5), B.new(); out.append(next((i + 1 for i in range(4000) if (v := B.choose(b, "door.every", A["door.every"], B.feel({}), rnd, 0)[0], B.learn(b, "door.every", v, B.feel({}), -effect * (v != 12) + w.gauss(0, 1))) and B.judge(b, "door.every", A["door.every"], 0)), 4000))
    return sorted(out)[6]
print("      stretches until harm is seen (middle of 12):", {e: first(e) for e in (1., .5, .25)}, "about 20 a day")
clean(); clock = [1_800_000_000.]; look = lambda s, n: {**dict.fromkeys(S.NAMES), **good, "hour": 9}; fact = lambda a, z: {"done": 1, "jobfail": 0}; r1 = random.Random(1); first_ = B.tick(clock[0], r1, look, fact); mid = B.tick(clock[0] + 20, r1, look, fact); nxt = B.tick(clock[0] + B.STRETCH, r1, look, fact); b = B.load()
ok("moves from the first minute, waits, then learns", (first_, mid, nxt) == ("moved", "waits", "moved") and all(sum(a["n"] for a in x.values()) == 1 for x in b["arms"].values()) and len(b["arms"]) == len(A), f"{first_} {mid} {nxt}")
B.tick(clock[0] + 9 * B.STRETCH, r1, look, fact); ok("the PC slept: no lesson", all(sum(a["n"] for a in x.values()) == 1 for x in B.load()["arms"].values()))
(T / "brain.json").write_text('{"arms": 3}'); ok("damaged brain: starts anew", B.load() == B.new())
print("ALL OK" if not bad else f"{bad} MISSED"); sys.exit(bool(bad))
