"""hooks/plus.py on a notebook and a projects folder of its own: never the real ones."""
import json, os, shutil, sqlite3, subprocess, sys, tempfile, time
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
    # chats without a folder: the app gives each one an empty folder of its own, so none takes the answers of another
    S = [{"cwd": os.path.join(d, "scratch-workspaces", x, "scratch-2026-12-30-" + x)} for x in "ab"]; talk = ["Program or other", "Only questions and texts"]
    assert do("answers", S[0]) == {"answers": None} and do("answers", {**S[0], "answers": talk}) == {"answers": talk} == do("answers", S[0]) and do("answers", S[1]) == {"answers": None} and do("answers", P) == {"answers": big}
    os.unlink(max((os.path.join(env["CLAUDEPLUS_PROJECTS"], x) for x in os.listdir(env["CLAUDEPLUS_PROJECTS"])), key=os.path.getmtime))
    f = os.path.join(env["CLAUDEPLUS_PROJECTS"], os.listdir(env["CLAUDEPLUS_PROJECTS"])[0])
    with open(f, "w") as h: h.write("{broken")
    r = do("answers", P); assert r["answers"] is None and "error" in r and os.path.isfile(f + ".bad"); assert do("answers", P) == {"answers": None}
    with __import__("concurrent.futures").futures.ThreadPoolExecutor(8) as pool: list(pool.map(lambda i: do("answers", {**P, "answers": [*big[:2], ("Small", "Big")[i % 2], "No"]}), range(16)))      # chats of one project at the same moment: always one whole answer, never a half file
    assert do("answers", P)["answers"][2] in ("Small", "Big") and not [x for x in os.listdir(env["CLAUDEPLUS_PROJECTS"]) if not x.endswith((".json", ".bad"))]
    # skills: each once, never one that is in memory, the blockers of the answers
    r = do("skills", {**P, "ways": [big], "loaded": []}); names = [x["name"] for x in r["put"]] + r["gone"]
    assert len(names) == len(set(names)) == 10 and r["blocks"][0] == ["keeper", "plan"] and all(x["text"].strip() for x in r["put"]), names
    r2 = do("skills", {**P, "ways": [big], "loaded": names[1:]}); assert [x["name"] for x in r2["put"]] + r2["gone"] == names[:1]
    assert do("skills", {**P, "ways": [["Program or other", "Only questions and texts"]], "loaded": []})["blocks"] == [[]]
    # several answers to one question: every set of them, in any order of the clicks, on every way through the tree; each ends, no question comes twice
    import itertools; sys.path.insert(0, HERE); import plus as M; T = M.tree(); M.tree = lambda: T; W = M.say.sayer(); M.say.sayer = lambda cwd: W; ways = 0; todo = [[]]; been = set()
    while todo:
        a = todo.pop(); at_ = (len(a), *dict.fromkeys(o.get("next") for o in M.walk(a)[0]))      # what comes next hangs on nothing but this, so each such place is tried once: all ways would be millions
        if at_ in been: continue
        been.add(at_); r = M.step({"answers": a}); assert "error" not in r, r
        if "next" not in r: assert M.picked(a) is not None; ways += 1; continue
        assert M.picked(a) is None; L = r["next"]["options"]
        for n in range(1, len(L) + 1 if r["next"]["several"] else 2):
            for c in itertools.combinations(L, n):
                got = {json.dumps(M.step({"answers": a, "said": ", ".join(p)})["answers"]) for p in itertools.permutations(c)}; assert len(got) == 1, (a, c); todo.append(json.loads(got.pop()))
    assert ways > 100, ways
    old = lambda *a: M.picked(list(a)) is not None      # answers from before the extra questions still hold; any other gap does not
    assert old("Website or design", "Website", "Medium", "No") and old("Game or 3D", "Other game", "Big", "Yes") and old("Film or music", "Film", "Small", "No") and old(["Game or 3D", "Website or design"], ["Roblox", "Other game"], "Website", "Small", "No") and old("Game or 3D", "Other game", "Unreal Engine", "Big", "Yes")
    # every way of the tree without its extra questions, one for each order in which the questions can come: the new tree takes it, with the same questions behind it
    before = json.loads(json.dumps(T)); extra = {k: next(iter(x["options"].values()))["next"] for k, x in T["questions"].items() if x.get("extra")}
    for x in before["questions"].values():
        for o in x["options"].values(): o["next"] = extra.get(o.get("next"), o.get("next"))
    todo, been, held = [[]], set(), 0; uniq = lambda out: tuple(dict.fromkeys(o.get("next") for o in out))
    while todo:
        a = todo.pop(); M.tree = lambda: before; out, n = M.walk(a); M.tree = lambda: T
        if not n: assert M.picked(a) is not None, a; held += 1; continue
        labels = [l for x in a for l in (x if isinstance(x, list) else [x])]; place = (len(a), uniq(out), uniq([T["questions"][k]["options"][l] for l in labels for k in T["questions"] if l in T["questions"][k]["options"]]))
        if place in been: continue
        been.add(place); x = before["questions"][n]; L = list(x["options"])
        todo += [[*a, list(c) if len(c) > 1 else c[0]] for k in range(1, len(L) + 1 if x.get("several") else 2) for c in itertools.combinations(L, k)]
    assert held > 100 and old("Game or 3D", ["Other game", "3D, no game"], "Big", "Simple 3D model", "No"), held
    assert not old("Website or design", "Website", "No") and not old("Website or design", "Website") and not old("Website or design", "Medium", "No") and not old("Website or design", "Website", "x", "Medium", "No") and not old("Website or design", "Website", ["Small", "Big"], "No")
    assert M.step({"answers": [], "said": "a game, please"}) == {"answers": [], "own": "a game, please"} and M.step({"answers": [], "said": ""})["own"] == "" and "error" in M.step({"answers": ["x"]}) and "error" in M.step({"answers": ["Film or music", "Song", "Small", "No"], "said": "No"})
    for no in ([[]], [["Game or 3D", "Game or 3D"]], [["Film or music", 5]], "Small", None, [{}]): assert M.picked(no) is None, no
    two = [["Website or design", "Program or other"], "Website", "Program that exists", "Medium", "No"]; r = do("skills", {**P, "ways": [two], "loaded": []}); both = [x["name"] for x in r["put"]] + r["gone"]
    assert do("answers", {**P, "answers": two}) == {"answers": two} == do("answers", P) and "design-proof" in both and "ponytail" in both and len(both) == len(set(both)) and r["blocks"][0] == ["keeper"], both
    r = do("skills", {**P, "ways": [big, two, big], "loaded": []}); both = [x["name"] for x in r["put"]] + r["gone"]; assert len(both) == len(set(both)) and set(names) | {"design-proof"} <= set(both) and r["blocks"] == [["keeper", "plan"], ["keeper"], ["keeper", "plan"]]      # three messages: each skill once, each its own blockers
    do("answers", {**P, "answers": big})
    # a stranger's PC: the skills lie in the plugin, a part inside a bigger one; one of their own wins
    home = os.path.join(d, "J Doe"); P2, C2 = os.path.join(home, ".claude-plus"), os.path.join(home, ".claude"); ROOT = os.path.dirname(HERE); shutil.copytree(HERE, P2 + "/hooks", ignore=shutil.ignore_patterns("*.db*", "__pycache__")); shutil.copytree(ROOT + "/packs", P2 + "/packs")
    for n in ("one-piece", "ponytail", "good-habits", "ownership", "ponytail/parts/ponytail-review"): os.makedirs(f := f"{P2}/plugin/skills/{n}"); open(f + ("/GUIDE.md" if "parts" in n else "/SKILL.md"), "w").write(f"---\nname: x\ndescription: about it, ours\n---\nOURS {n}")
    os.makedirs(C2 + "/plugins"); os.makedirs(C2 + "/skills/one-piece"); os.makedirs(C2 + "/skills/baking"); open(C2 + "/skills/baking/SKILL.md", "w").write("---\nname: x\ndescription: bakes the bread\n---\nB"); open(C2 + "/skills/one-piece/SKILL.md", "w").write("---\nname: x\ndescription: about it, theirs\n---\nTHEIRS"); json.dump({"plugins": {"claude-plus@claude-plus": [{"installPath": P2 + "/plugin"}]}}, open(C2 + "/plugins/installed_plugins.json", "w"))
    r = subprocess.run([sys.executable, P2 + "/hooks/plus.py", "skills"], input=json.dumps({**P, "ways": [["Program or other", "New program", "Small", "No"]], "loaded": []}), capture_output=True, text=True, encoding="utf-8", env={**env, "HOME": home, "USERPROFILE": home}); r = json.loads(r.stdout)
    assert not r["gone"] and [x["name"] for x in r["put"]] == ["ponytail", "one-piece", "good-habits", "ownership"] and "OURS" in r["put"][0]["text"] and "THEIRS" in r["put"][1]["text"], r
    assert any(x.startswith("- ponytail-review: ") for x in r["more"]) and "Inside ponytail, each a guide of its own, by the command guide NAME:" in r["more"], r["more"]
    # the first message of a day: once, by one chat, only what has no place; a placed skill comes with its branch
    at = lambda what, e: json.loads(subprocess.run([sys.executable, P2 + "/hooks/plus.py", what], input=json.dumps({**P, **e}), capture_output=True, text=True, encoding="utf-8", env={**env, "HOME": home, "USERPROFILE": home}).stdout)
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(6) as pool: said = [r["say"] for r in pool.map(lambda _: at("daily", {}), range(6))]
    mine = max(said); theirs = mine.index("The person's own"); assert sorted(map(bool, said)) == [False] * 5 + [True] and "- baking: " in mine and "one-piece" not in mine[:theirs] and "ponytail-review" not in mine, said
    assert "Their skills: baking, one-piece." in mine and "win over Claude+" in mine and "since the last look" not in mine, mine      # the first look: nothing counts as new
    day = os.path.join(P2, "days"); assert os.listdir(day) == [time.strftime("%Y-%m-%d")]; os.rename(os.path.join(day, os.listdir(day)[0]), os.path.join(day, "2020-01-01")); assert "baking" in at("daily", {})["say"] and len(os.listdir(day)) == 1
    assert "no such branch: Cake" in at("place", {"names": ["baking"], "branches": ["Cake"]})["error"] and "not on this PC: x" in at("place", {"names": ["x"], "branches": ["Small"]})["error"] and "error" in at("place", {"names": [], "branches": []})
    assert at("place", {"names": ["baking"], "branches": ["Small", "Website"]})["left"] == 0; shutil.rmtree(day); quiet = at("daily", {})["say"]; assert quiet.startswith("First message of the day.\nThe person's own") and "place in the questions" not in quiet and "since the last look" not in quiet, quiet
    os.makedirs(C2 + "/rules"); open(C2 + "/rules/bread.md", "w").write("salt"); open(C2 + "/CLAUDE.md", "w").write("be kind")
    for i in range(300): os.makedirs(C2 + f"/skills/many-{i:03}"); open(C2 + f"/skills/many-{i:03}/SKILL.md", "w").write("x")      # no head: named, and asks for no place
    shutil.rmtree(day); lot = at("daily", {})["say"]; assert len(lot) < 1200 and "Their rules (in ~/.claude): CLAUDE.md, rules/bread.md." in lot and "New or changed since the last look: CLAUDE.md, rules/bread.md," in lot and " more" in lot, lot
    open(C2 + "/CLAUDE.md", "w").write("be very kind"); shutil.rmtree(day); assert "since the last look: CLAUDE.md." in at("daily", {})["say"]
    open(P2 + "/own-seen.json", "w").write("[oops"); shutil.rmtree(day); assert "own skills" in at("daily", {})["say"]
    for i in range(300): shutil.rmtree(C2 + f"/skills/many-{i:03}")
    shutil.rmtree(C2 + "/rules"); os.remove(C2 + "/CLAUDE.md")
    way = lambda size: at("skills", {"ways": [["Program or other", "New program", size, "No"]], "loaded": []})["more"]; assert any(x.startswith("- baking: ") for x in way("Small")) and not any("baking" in x for x in way("Big"))
    shutil.rmtree(C2 + "/skills/baking"); shutil.rmtree(day); assert "not on this PC any more: baking" in at("daily", {})["say"]
    own = C2 + "/claude-plus/tree.json"; open(own, "w").write("[1"); assert "error" not in at("skills", {"ways": [["Program or other", "New program", "Small", "No"]], "loaded": []}) and os.path.isfile(own + ".bad")
    # choices: written by the add-on, listed and removed by the keeper's commands, gone for the add-on then; a chat sees only its own
    way = {"answers": [["Website or design", "Program or other"]], "text": "build it", "block": ["keeper"], "since": 5.5}; C = lambda sid, **k: do("choices", {"sid": sid, **k})
    L_ = lambda *a: json.loads(subprocess.run([sys.executable, os.path.join(os.path.dirname(HERE), "logger", "logger.py"), *a], capture_output=True, text=True, encoding="utf-8", env=env, check=True).stdout)
    k = C("ch1", add=[way])["keys"][0]; C("ch10", add=[way]); two = C("ch1", add=[{**way, "answers": [["Program or other", "Website or design"]], "text": "and this", "since": 6.5}])
    assert two["keys"] == [k] and len(two["trees"]) == 1 and two["trees"][0]["text"] == "build it | and this" and two["trees"][0]["since"] == 6.5, two
    other = C("ch1", add=[{**way, "answers": ["x"]}]); assert len(other["trees"]) == 2 and other["keys"][0] != k and C("ch1", plan=True, lift=[k])["trees"][0]["plan"]
    assert sorted(len(t["block"]) for t in C("ch1")["trees"]) == [0, 1] and sorted(r["session"] for r in L_("states", "choice", "--query", "ch1/")) == ["ch1", "ch1"]
    assert L_("state-del", "choice", k) == {"removed": 1} and [t["key"] for t in C("ch1")["trees"]] == other["keys"] and len(C("ch10")["trees"]) == 1
    # served: a goal or a step of a goal of this chat, from that moment on; the goals of other chats do not count
    G = "INSERT INTO goals(id, session, at, words, meaning) VALUES(?,?,?,'w','m')"; S = "INSERT INTO state(kind, key, value, at) VALUES('todo',?,'x',?)"; now = time.time(); served = lambda since: do("served", {"sid": "s", "since": since})["served"]
    put(G, (1, "s", now), (2, "other", now + 50)); assert served(now) and served(now - 1) and not served(now + 1)
    put(S, ("goal 2/1-a", now + 90)); assert not served(now + 1); put(S, ("goal 1/1-a", now + 90)); assert served(now + 1)
    put("DELETE FROM goals", ())
    # what is open: not a goal that waits, not one a helper has; a circle hides nothing. The goal in work and the keeper's skills for its step
    def book(goals, state):
        put("DELETE FROM goals", ()); put("DELETE FROM state", ()); put("INSERT INTO goals(id, session, at, words, meaning, done) VALUES(?,'s',1,'w','m',?)", *[(g, 5 if x else None) for g, x in goals]); put("INSERT INTO state(kind, key, value, at) VALUES(?,?,?,1)", *state)
    O = lambda: do("open", {"sid": "s"})["goals"]; T = lambda k, v: ("todo", k, v)
    book([(1, None), (2, None), (3, "x"), (4, None)], [T("goal 1/1-a", "x; waits: owner"), T("goal 2/1-a", "x"), ("handed", "4", "h")]); assert O() == [2] and do("open", {"sid": "z"})["goals"] == []
    book([(1, None), (2, None)], [T("goal 1/1-a", "x; waits: goal 2"), T("goal 2/1-a", "x; waits: goal 1")]); assert O() == [2]
    book([(1, None)], [T("goal 1/1-a", "x; waits: goal 9")]); assert O() == [1]
    book([(1, None)], [T("goal 1/1-a", "x; waits: owner"), T("goal 1/2-b", "bake; skills: quick-3d, none; done when: y")]); r = do("skills", {**P, "sid": "s", "ways": [big], "loaded": names})
    assert r["goal"] == "Goal in work 1: m Step: 2-b." and [x["name"] for x in r["put"]] + r["gone"] == ["quick-3d"], r
    book([], []); assert O() == [] and do("skills", {**P, "sid": "s", "ways": [big], "loaded": names})["goal"] == ""
    os.remove(db); assert do("skills", {**P, "sid": "s", "ways": [big], "loaded": names})["put"] == []; assert "error" in do("served", {"sid": "s", "since": "x"}); assert "error" in do("nothing", {})
print("ALL OK")
