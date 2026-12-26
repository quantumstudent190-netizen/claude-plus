"""Tests for notes, goals, folders and search, on a throwaway notebook (the real one is never touched).
Run: python -u test_logger.py"""
import concurrent.futures, sqlite3, json
import os, sys, tempfile, time, unittest
from pathlib import Path
TMP = Path(tempfile.mkdtemp()); os.environ["LOGGER_DB"] = str(TMP / "t.db")
sys.path.insert(0, str(Path(__file__).parent)); import logger as L
L.SAFE, L.WORK = TMP / "safe", TMP / "work"


class Notes(unittest.TestCase):
    def test_list_and_read(self):
        ids = [L.log_write(f"note {i}", "alpha beta" if i % 2 else "gamma", session="S", project="P1")["id"] for i in range(6)]; day = L.iso(time.time())[:10]
        self.assertEqual([x["id"] for x in L.log_list(day, project="P1")], ids); self.assertEqual(L.log_list(project="P1"), [{"day": day, "notes": 6}]); self.assertEqual(L.log_list("2020-01-01"), [])
        got = L.log_list(day, project="P1", limit=4); self.assertEqual([x.get("id") for x in got], ids[:4] + [None]); self.assertIn("more than 4", got[-1]["cut"])      # never cut without a word
        self.assertEqual(len(L.log_list(day, project="P1", limit=6)), 6); self.assertEqual(len(L.log_list(day, "gamma", "P1")), 3)
        self.assertEqual([x["title"] for x in L.log_read(f"{ids[0]}, {ids[2]}")], ["note 0", "note 2"]); self.assertEqual(L.log_read(ids[1])[0]["body"], "alpha beta"); self.assertIn("error", L.log_read("99999")[0])
        with L.db() as c:                                                 # a day summary made by an older version: it still opens, and its notes are in the list
            f = c.execute("INSERT INTO folds (at, session, title, summary, first, last, n) VALUES (1,'S','old day','all of it',1,2,2)").lastrowid; c.execute("UPDATE logs SET folded=? WHERE id IN (?,?)", (f, ids[0], ids[1]))
        r = L.log_read([f"fold:{f}"])[0]; self.assertEqual((r["summary"], r["notes"]), ("all of it", ids[:2])); self.assertEqual(len(L.log_list(day, project="P1")), 6)

    def test_goals_show_their_steps(self):
        g = L.goal_set("a shed", "build it", session="G")["goal"]; L.state_set("todo", f"goal {g}/2-paint", "paint it; skills: none"); L.state_set("todo", f"goal {g}/1-wood", "buy wood; skills: saw, plug:nail; waits: x"); L.state_set("todo", f"goal {g}0/1-other", "x; skills: none")
        self.assertEqual(list(L.goal_get(session="G")[0]["steps"].items()), [("1-wood", "buy wood; skills: saw, plug:nail; waits: x"), ("2-paint", "paint it; skills: none")])
        for bad in ("x", "x; skills:", "x; skills: ;", "good skills: a", "", "x; skills: none needed", "x; skills: a b", "x; skills: a, b waits: owner", "x; skills: none, a", "x; skills: a, none", "x; skills: a, None", "x; skills: a,"):      # a step without them is refused, nothing is written
            with self.assertRaises(ValueError): L.state_set("todo", f"goal {g}/3-no", bad)
        L.state_set("todo", "a loose note", "x"); self.assertEqual(len(L.goal_get(session="G")[0]["steps"]), 2)

    def test_goals_close_one_after_the_other(self):
        new = lambda n: L.goal_set(n, n, session="O")["goal"]; step = lambda g, n, more="": L.state_set("todo", f"goal {g}/{n}", f"x; skills: none{more}"); gone = lambda g, n: L.state_del("todo", f"goal {g}/{n}")
        def no(g, word):
            with self.assertRaisesRegex(ValueError, word): L.goal_done(g)
        a, b, c = new("a"), new("b"), new("c"); other = L.goal_set("z", "z", session="P")["goal"]; no(99999, "no goal")
        step(b, "1-x"); no(b, "open steps: 1-x"); gone(b, "1-x"); no(b, f"older goal {a}:"); step(a, "1-x"); no(b, f"older goal {a}:")
        for w in ("; waits: a job", "; waits: goal 99999", f"; waits: goal {other}"): step(a, "1-x", w); no(b, f"older goal {a}:")      # not the person, not an open goal of this chat
        step(a, "1-x", f"; waits: goal {c}"); step(a, "2-y"); no(b, f"older goal {a}:"); gone(a, "2-y"); L.goal_done(b); L.goal_done(b)      # everything of the older one waits for a later one
        L.goal_done(c); no(a, "open steps"); gone(a, "1-x"); L.goal_done(a); L.goal_done(other)
        for words in ("make it perfect", "Perfekt, bitte", "it is flawless when done"):
            p = new(words); no(p, "asked for perfect"); L.state_set("perfect", f"goal {p}", "asked"); no(p, "asked for perfect"); L.state_set("perfect", f"goal {p}", "clean: x"); no(p, "asked for perfect")
            L.state_set("perfect", f"goal {p}", "clean: helper 3, 12:00, searched every use and text, nothing found"); L.goal_done(p)
        p = new("the best there is"); L.state_set("perfect", f"goal {p}", "asked"); no(p, "asked for perfect"); L.goal_done(p, aside=True); L.goal_done(new("imperfect is fine"))
        d, e = new("d"), new("e"); step(d, "1-x"); step(d, "2-y", "; waits: owner"); no(e, f"older goal {d}:"); step(d, "1-x", "; waits: owner"); L.goal_done(e); L.goal_done(d, aside=True)
        f = new("f"); [step(f, f"{i}-s") for i in range(6)]; step(f, "3-s", "; again")                  # small goals: the seventh open step is refused
        with self.assertRaisesRegex(ValueError, "two goals"): step(f, "7-s")
        with L.db() as c: c.execute("INSERT INTO state VALUES ('todo',?,'old',1,'O','')", (f"goal {f}/8-old",))
        step(f, "8-old", "; waits: owner")                                                            # an old goal with more steps can still be corrected
        h, i = new("h"), new("i"); [L.state_del("todo", f"goal {f}/{k}") for k in ("0-s", "1-s", "2-s", "3-s", "4-s", "5-s", "8-old")]; L.goal_done(f); step(i, "1-x", f"; waits: goal {h}"); step(h, "1-x", f"; waits: goal {h}"); gone(i, "1-x"); no(i, f"older goal {h}:")      # waiting for itself or for an older one is no waiting

    def test_every_command_runs(self):
        import re, subprocess; run = lambda *a: subprocess.run([sys.executable, L.__file__, "--session", "S", *a], capture_output=True, text=True, encoding="utf-8")
        names = re.search(r"\{([\w,-]+)\}", run("-h").stdout)[1].split(","); self.assertEqual(len(names), 29)
        for a in (["time"], ["list"], ["list", "2026-12-24..2026-12-25"], ["goals", "--all"], ["states"], ["calls", "3"], ["timers"], ["folders"], ["folders", str(TMP)], ["sessions"], ["read", "1"], ["write", "日本 'x'"], ["search", "gamma", "--where", "notes"]):
            r = run(*a); self.assertEqual(r.returncode, 0, r.stderr); json.loads(r.stdout)
        shown = json.loads(subprocess.run([sys.executable, L.__file__, "serve"], input='{"jsonrpc":"2.0","id":1,"method":"tools/list"}\n', capture_output=True, text=True, encoding="utf-8").stdout)["result"]["tools"]
        self.assertEqual(len(shown), 15); self.assertTrue(all(t["description"] != t["name"] for t in shown), [t["name"] for t in shown])


class Folders(unittest.TestCase):
    def test_acquire_guard_safe_duplicate_release(self):
        d = TMP / "proj"; (d / "sub").mkdir(parents=True); (d / "sub" / "a.txt").write_text("v1")
        L.acquire(d, "OWNER", goal=None)
        self.assertEqual(L.folder_owner(d / "sub" / "a.txt")["owner"], "OWNER")
        self.assertIsNone(L.folder_owner(TMP / "elsewhere.txt"))
        self.assertRaises(ValueError, L.acquire, d, "OTHER")                 # taken
        self.assertRaises(ValueError, L.acquire, d / "sub", "OTHER")         # inside a taken folder
        g = L.goal_set("w", "m", session="OWNER")
        gid = g["goal"] if isinstance(g, dict) else g
        L.acquire(d, "OWNER", goal=gid)                                      # same owner may re-acquire with a goal
        out = L.goal_done(gid); self.assertEqual(len(out["safe_states"]), 1)  # finished goal = safe state
        (d / "sub" / "a.txt").write_text("v2-unsafe")
        w = Path(L.duplicate(d, "OTHER")["work_in"]); self.assertEqual((w / "sub" / "a.txt").read_text(), "v1")
        self.assertRaises(ValueError, L.release, TMP / "nothing")
        L.release(d); self.assertIsNone(L.folder_owner(d))




class Search(unittest.TestCase):
    def test_what_was_safe_stays_safe(self):
        d = TMP / "it's Ł safe"; d.mkdir(); f = d / "a.txt"; f.write_text("good"); g = L.goal_set("build it", "x", session="S1")["goal"]; L.acquire(d, "S1", g); L.acquire(d, "S1")
        self.assertEqual(L.folders()[-1]["goal"], g); L.goal_done(g); f.write_text("BROKEN"); L.goal_done(g); copy = lambda: (Path(L.duplicate(d, "ME")["work_in"]) / "a.txt").read_text()
        self.assertEqual(copy(), "good"); (L._safe(L._norm(d)) / "99999999-000000").mkdir()      # half a copy, left by a crash
        L.release(d); L.acquire(d, "S1"); self.assertEqual(copy(), "good")
        h = L.goal_set("and more", "x", session="S1")["goal"]; L.acquire(d, "S1", h); L.goal_done(h, aside=True); self.assertEqual(copy(), "good")
        deep = d
        while len(str(deep)) < 240: deep = deep / "deeper"
        L.far(deep).mkdir(parents=True); L.far(deep / "end.txt").write_text("deep"); L.snapshot(d); w = Path(L.duplicate(d, "ME")["work_in"]); self.assertEqual(L.far(w / deep.relative_to(d) / "end.txt").read_text(), "deep"); L.release(d)

    def test_a_clean_search_counts_only_for_what_it_saw(self):
        g = L.goal_set("make it perfect", "x", session="S2")["goal"]; L.state_set("todo", f"goal {g}/1-a", "a; skills: none"); L.state_set("perfect", f"goal {g}", "clean: helper, 12:00, searched every use, nothing found"); L.state_set("todo", f"goal {g}/1-a", "a; skills: none")
        L.state_set("todo", f"goal {g}/2-b", "b; skills: none"); [L.state_del("todo", f"goal {g}/{x}") for x in ("1-a", "2-b")]; self.assertRaisesRegex(ValueError, "perfect", L.goal_done, g)
        L.state_set("perfect", f"goal {g}", "clean: helper, 13:00, searched every use, nothing found"); L.goal_done(g)

    @unittest.skipIf(os.name == "nt", "Windows keeps small letters")
    def test_a_folder_kept_by_an_old_version(self):
        d = TMP / "My App"; d.mkdir(); L.acquire(d, "OLD")
        with L.db() as c: c.execute("UPDATE folders SET path=lower(path) WHERE owner='OLD'")
        self.assertEqual(L.folder_owner(d / "x")["owner"], "OLD"); self.assertRaises(ValueError, L.acquire, d, "NEW"); self.assertTrue(L.duplicate(d, "ME")["work_in"]); L.release(d)

    def test_adopt_and_all_goals(self):
        L.TX_ROOT, was = TMP / "tx9", L.TX_ROOT; (TMP / "tx9/p").mkdir(parents=True); (TMP / "tx9/p/new9.jsonl").write_text("old9"); gs = [L.goal_set(f"w{i}", "x", session="old9")["goal"] for i in range(8)]; d = TMP / "mine9"; L.acquire(d, "old9", gs[0])
        try: self.assertEqual(L.goal_adopt(gs[0], "old9", "new9")["moved"], 1)
        finally: L.TX_ROOT = was
        L.acquire(d, "new9"); L.release(d); self.assertEqual(len(L.goal_get(session="old9")), 7); self.assertGreaterEqual(len(L.goal_get(everyone=True)), 8); self.assertEqual(len(L.goal_get(session="old9", n=2)), 2)
        for i in gs: L.goal_done(i, aside=True)

    def test_many_at_the_same_moment(self):
        """a new notebook opened by many chats at once loses nothing; copies at the same moment each stand alone; half a copy never stays"""
        import subprocess; from concurrent.futures import ThreadPoolExecutor
        for k in range(4):
            env = {**os.environ, "LOGGER_DB": str(TMP / f"new{k}" / "logger.db")}; go = lambda i: subprocess.run([sys.executable, str(Path(L.__file__)), "write", f"n{i}", "x"], env=env, capture_output=True, text=True)
            with ThreadPoolExecutor(8) as ex: r = list(ex.map(go, range(8)))
            self.assertEqual([x.returncode for x in r], [0] * 8, [x.stderr[-300:] for x in r])
        d = TMP / "many"; d.mkdir(); (d / "a.txt").write_text("v"); L.acquire(d, "OWNER")
        with ThreadPoolExecutor(6) as ex: got = [*ex.map(lambda i: L.snapshot(d)["safe"], range(6)), *ex.map(lambda i: L.duplicate(d, "ME")["work_in"], range(6))]
        self.assertEqual(len(set(got)), 12); self.assertTrue(all((Path(g) / "a.txt").read_text() == "v" for g in got))
        code = "import sys, time; sys.path.insert(0, sys.argv[1]); import logger as L; L.db(); time.sleep(max(0, float(sys.argv[3]) - time.time())); L.acquire(sys.argv[2], sys.argv[4])"
        for k in range(3):
            at = time.time() + 1.5; ps = [subprocess.Popen([sys.executable, "-c", code, str(Path(L.__file__).parent), str(TMP / f"one{k}"), str(at), f"chat{i}"], env={**os.environ, "LOGGER_DB": str(TMP / f"new{k}" / "logger.db")}, stderr=subprocess.DEVNULL) for i in range(5)]
            self.assertEqual(sorted(p.wait() for p in ps), [0, 1, 1, 1, 1])
        before = set(TMP.rglob("*")); import shutil; old = shutil.copytree
        def broken(src, to, **k): (Path(to) / "half").write_text("x"); (Path(to) / "half").chmod(0o400); raise shutil.Error([("a", "b", "is in use")])
        shutil.copytree = broken
        try: self.assertRaisesRegex(ValueError, "is in use", L.snapshot, d)
        finally: shutil.copytree = old
        self.assertFalse([f for f in set(TMP.rglob("*")) - before if f.name == "half"]); L.release(d)
    def test_search_everywhere(self):
        # a fake chat transcript tree, indexed in its own temporary database
        root = TMP / "tx"; (root / "proj").mkdir(parents=True)
        lines = [{"type": "user", "sessionId": "S1", "timestamp": "2026-12-19T10:00:00Z", "message": {"role": "user", "content": "please add Zebracorn parsing"}},
                 {"type": "assistant", "sessionId": "S1", "timestamp": "2026-12-19T10:01:00Z", "message": {"role": "assistant", "content": [
                     {"type": "text", "text": "Adding the zebracorn reader now."}, {"type": "tool_use", "name": "Bash", "input": {"command": "grep zebracorn x"}}]}},
                 {"type": "user", "sessionId": "S1", "timestamp": "2026-12-19T10:02:00Z", "message": {"role": "user", "content": [
                     {"type": "tool_result", "tool_use_id": "t", "content": "found 3 zebracorn lines"}]}}]
        f = root / "proj" / "S1.jsonl"; f.write_text("".join(json.dumps(x) + "\n" for x in lines) + '{"type":"user","message":{"content":"half a line', encoding="utf-8")
        old = L.TX_DB, L.TX_ROOT
        L.TX_DB, L.TX_ROOT = TMP / "tx.db", root
        try:
            L.log_write("zebracorn plan", "the reader takes zebracorn files", session="S1")
            L.state_set("fact", "zebracorn-format", "one record per line", "S1")
            L.log_write("Übung in Łódź", r"look at C:\Users\x\file_1.txt, it's 100% done"); L.log_write("Straße", "x"); L.log_write("other", "C:/Users/x/fileA1.txt, 100 done")
            for w in (r"C:\Users\x\file_1.txt", "übung", "ÜBUNG", "ŁÓDŹ", "it's", "100%", "file_1", "straße", "'it's 100%'", '"in Łódź"', "Übung DONE"): self.assertEqual(L.search(w, where="notes")["found"], 1, w)
            r = L.search("zebracorn")
            where = sorted(h["in"] for h in r["hits"])
            self.assertEqual(where.count("chat"), 3, r)            # user words, Claude's text + tool call, tool result
            self.assertIn("note", where); self.assertIn("state", where)
            self.assertEqual(L.search('"zebracorn reader"', where="chats")["found"], 1)   # exact phrase
            self.assertEqual(L.search("zebracorn grep", where="chats")["found"], 1)        # all words must appear
            self.assertEqual(L.search("nothinglikethis")["found"], 0)
            self.assertEqual(L.tx_index()["lines_added"], 0)        # second run reads nothing new (half line waits)
            with open(f, "a", encoding="utf-8") as h: h.write('"}}\n')   # the half line is finished: read once
            self.assertEqual(L.tx_index()["lines_added"], 1)
            self.assertIn("error", L.search("  "))
            for i in range(60): (root / "proj" / f"T{i}.jsonl").write_text("".join(json.dumps({"type": "user", "sessionId": f"T{i}", "timestamp": f"2026-01-01T00:00:{n:02}Z", "message": {"content": f"twinword {n}"}}) + "\n" for n in range(20)), encoding="utf-8")      # three at once: every line once
            with concurrent.futures.ThreadPoolExecutor(3) as p: self.assertEqual(sum(r["lines_added"] for r in p.map(lambda _: L.tx_index(), range(3))), 1200)
            k = sqlite3.connect(L.TX_DB); self.assertEqual(k.execute("SELECT count(*), count(DISTINCT session||at) FROM tx WHERE text LIKE 'twinword%'").fetchone(), (1200, 1200)); k.execute("INSERT INTO tx SELECT * FROM tx WHERE session='T7'"); k.commit(); k.close()
            self.assertEqual(L.search("twinword 13", where="chats", session="T7")["found"], 1)      # doubled by an older version: shown once
            deep = L.far(root) / ("a" * 90) / ("b" * 90) / "subagents"; deep.mkdir(parents=True); g = deep / ("agent-" + "c" * 60 + ".jsonl")      # over 259 letters: Windows hides it from a plain look
            g.write_text(json.dumps({"type": "user", "sessionId": "s9", "timestamp": "2026-01-01T00:00:00Z", "message": {"content": "deepwalrus found"}}) + "\n", encoding="utf-8")
            self.assertEqual((L.tx_index()["lines_added"], L.tx_index()["lines_added"]), (1, 0)); self.assertEqual(L.search("deepwalrus", where="chats")["found"], 1)
        finally:
            L.TX_DB, L.TX_ROOT = old


if __name__ == "__main__":
    unittest.main(verbosity=1)
