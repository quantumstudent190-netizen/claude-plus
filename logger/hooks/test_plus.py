"""hooks/plus.py on a notebook and a projects folder of its own: never the real ones."""
import json, os, sqlite3, subprocess, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
with tempfile.TemporaryDirectory() as d:
    db = os.path.join(d, "n b.db")
    env = {**os.environ, "LOGGER_DB": db, "CLAUDEPLUS_PROJECTS": os.path.join(d, "projects")}
    # the notebook is made by the notebook itself, so its shape is always the real one
    subprocess.run([sys.executable, os.path.join(HERE, "..", "logger", "logger.py"), "write", "a", "b"], env=env, check=True, capture_output=True)

    def put(sql, *rows):
        c = sqlite3.connect(db); c.executemany(sql, rows); c.commit(); c.close()

    def do(what, e):
        r = subprocess.run([sys.executable, os.path.join(HERE, "plus.py"), what], input=json.dumps(e), capture_output=True, text=True, encoding="utf-8", env=env)
        assert r.returncode == 0, r.stderr; r = json.loads(r.stdout); assert "error" in r or abs(r.pop("now") - time.time()) < 60; r.pop("now", 0); return r

    # answers: kept per project, only a whole way through the tree, a broken file is named and set aside
    P = {"cwd": os.path.join(d, "fish é")}; big = ["Program or other", "New program", "Big", "No"]
    assert do("answers", P) == {"answers": None}
    assert do("answers", {**P, "answers": big}) == {"answers": big} == do("answers", P)
    for bad in ([], ["Big"], big[:3], big + ["No"], ["x"] * 4): assert "error" in do("answers", {**P, "answers": bad}), bad
    assert do("answers", P) == {"answers": big} and do("answers", {"cwd": d}) == {"answers": None}
    f = os.path.join(env["CLAUDEPLUS_PROJECTS"], os.listdir(env["CLAUDEPLUS_PROJECTS"])[0])
    with open(f, "w") as h: h.write("{broken")
    r = do("answers", P); assert r["answers"] is None and "error" in r and os.path.isfile(f + ".bad"); assert do("answers", P) == {"answers": None}
    # skills: each once, never one that is in memory, the blockers of the answers
    r = do("skills", {**P, "answers": big, "loaded": []}); names = [x["name"] for x in r["put"]] + r["gone"]
    assert len(names) == len(set(names)) == 10 and r["block"] == ["keeper", "plan"] and all(x["text"].strip() for x in r["put"]), names
    r2 = do("skills", {**P, "answers": big, "loaded": names[1:]}); assert [x["name"] for x in r2["put"]] + r2["gone"] == names[:1]
    assert do("skills", {**P, "answers": ["Program or other", "Only questions and texts"], "loaded": []})["block"] == []
    assert do("tree", {})["again"] in open(os.path.join(HERE, "..", "quiet", "hooks", "register.ts"), encoding="utf-8").read()      # afk_answer.py knows the card by this question
    # served: a goal or a step of a goal of this chat, from that moment on; the goals of other chats do not count
    G = "INSERT INTO goals(id, session, at, words, meaning) VALUES(?,?,?,'w','m')"; S = "INSERT INTO state(kind, key, value, at) VALUES('todo',?,'x',?)"; now = time.time(); served = lambda since: do("served", {"sid": "s", "since": since})["served"]
    put(G, (1, "s", now), (2, "other", now + 50)); assert served(now) and served(now - 1) and not served(now + 1)
    put(S, ("goal 2/1-a", now + 90)); assert not served(now + 1); put(S, ("goal 1/1-a", now + 90)); assert served(now + 1)
    # what is open: not a goal that waits, not one a helper has; a circle hides nothing. The goal in work and the keeper's skills for its step
    def book(goals, state):
        put("DELETE FROM goals", ()); put("DELETE FROM state", ()); put("INSERT INTO goals(id, session, at, words, meaning, done) VALUES(?,'s',1,'w','m',?)", *[(g, 5 if x else None) for g, x in goals]); put("INSERT INTO state(kind, key, value, at) VALUES(?,?,?,1)", *state)
    O = lambda: do("open", {"sid": "s"})["goals"]; T = lambda k, v: ("todo", k, v)
    book([(1, None), (2, None), (3, "x"), (4, None)], [T("goal 1/1-a", "x; waits: owner"), T("goal 2/1-a", "x"), ("handed", "4", "h")]); assert O() == [2] and do("open", {"sid": "z"})["goals"] == []
    book([(1, None), (2, None)], [T("goal 1/1-a", "x; waits: goal 2"), T("goal 2/1-a", "x; waits: goal 1")]); assert O() == [2]
    book([(1, None)], [T("goal 1/1-a", "x; waits: goal 9")]); assert O() == [1]
    book([(1, None)], [T("goal 1/1-a", "x; waits: owner"), T("goal 1/2-b", "bake; skills: quick-3d, none; done when: y")]); r = do("skills", {**P, "sid": "s", "answers": big, "loaded": names})
    assert r["goal"] == "Goal in work 1: m Step: 2-b." and [x["name"] for x in r["put"]] + r["gone"] == ["quick-3d"], r
    book([], []); assert O() == [] and do("skills", {**P, "sid": "s", "answers": big, "loaded": names})["goal"] == ""
    os.remove(db); assert do("skills", {**P, "sid": "s", "answers": big, "loaded": names})["put"] == []; assert "error" in do("served", {"sid": "s", "since": "x"}); assert "error" in do("nothing", {})
print("ALL OK")
