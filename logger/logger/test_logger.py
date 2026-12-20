"""Tests for logger memory folds and folder acquisition, on a throwaway notebook (the real one is never touched).
Run: python -u test_logger.py"""
import json
import os, sys, tempfile, time, unittest
from pathlib import Path
TMP = Path(tempfile.mkdtemp()); os.environ["LOGGER_DB"] = str(TMP / "t.db")
sys.path.insert(0, str(Path(__file__).parent)); import logger as L
L.SAFE, L.WORK = TMP / "safe", TMP / "work"


class Folds(unittest.TestCase):
    def test_fold_cycle_and_refusals(self):
        ids = [L.log_write(f"note {i}", "alpha beta" if i % 2 else "gamma", session="S")["id"] for i in range(6)]
        day = L.iso(time.time())[:10]
        f = L.fold(f"{ids[0]}..{ids[3]}", "first four", "alpha and gamma notes", session="S")["fold"]
        ls = L.log_list(day); self.assertEqual(len([x for x in ls if "id" in x and x["id"] in ids]), 2)
        self.assertTrue(any(x.get("fold") == f for x in ls))
        for args in [("", "t", "s"), (str(ids[4]), "t", " "), ("99999", "t", "s"), (str(ids[0]), "t", "s")]:
            self.assertRaises(ValueError, L.fold, *args)
        r = L.recall("gamma"); self.assertTrue(any(h.get("in_fold") == f for h in r)); self.assertTrue(any(h.get("fold") == f for h in r))
        self.assertEqual(L.recall("  "), [])
        self.assertEqual(L.fold_read(f, notes=True)["ids"], ids[:4])
        self.assertEqual(L.unfold(f)["notes_back"], 4); self.assertFalse(L.fold_read(f)["active"])
        self.assertRaises(ValueError, L.unfold, 99999)


class Folders(unittest.TestCase):
    def test_acquire_guard_safe_duplicate_release(self):
        d = TMP / "proj"; (d / "sub").mkdir(parents=True); (d / "sub" / "a.txt").write_text("v1")
        L.acquire(d, "OWNER", goal=None)
        self.assertEqual(L.folder_owner(d / "sub" / "a.txt")["owner"], "OWNER")
        self.assertIsNone(L.folder_owner(TMP / "elsewhere.txt"))
        self.assertRaises(ValueError, L.acquire, d, "OTHER")                 # taken
        self.assertRaises(ValueError, L.acquire, d / "sub", "OTHER")         # inside a taken folder
        self.assertRaises(ValueError, L.duplicate, d)                        # no safe state yet
        g = L.goal_set("w", "m", session="OWNER")
        gid = g["goal"] if isinstance(g, dict) else g
        L.acquire(d, "OWNER", goal=gid)                                      # same owner may re-acquire with a goal
        out = L.goal_done(gid); self.assertEqual(len(out["safe_states"]), 1)  # finished goal = safe state
        (d / "sub" / "a.txt").write_text("v2-unsafe")
        w = Path(L.duplicate(d, "OTHER")["work_in"]); self.assertEqual((w / "sub" / "a.txt").read_text(), "v1")
        self.assertRaises(ValueError, L.release, TMP / "nothing")
        L.release(d); self.assertIsNone(L.folder_owner(d))




class NewVerbs(unittest.TestCase):
    """user-goal, limit-stopped and memory-update (owner 2026-12-19)."""
    def setUp(self): L.USER_GOAL_LOG = TMP / "ugg.log"

    def test_user_goal(self):
        self.assertIn("error", L.user_goal("  ", session="U"))
        r = L.user_goal("fix the logger", session="U"); self.assertEqual(r["user_given_goal"], "fix the logger")
        self.assertEqual(L.state_get("usergoal", "U")[0]["value"] if isinstance(L.state_get("usergoal", "U"), list) else None, "fix the logger")
        L.user_goal("", clear=True, session="U"); self.assertFalse(L.state_get("usergoal", "U"))
        self.assertEqual(len(L.USER_GOAL_LOG.read_text(encoding="utf-8").splitlines()), 3)   # error try logged too

    def test_limit_stopped(self):
        import json as J
        root = TMP / "projects" / "P"; root.mkdir(parents=True)
        rec = lambda t, **k: J.dumps({"type": t, "cwd": "C:\\\\w", "permissionMode": "default", **k})
        (root / "stopped.jsonl").write_text("\n".join(["{}", rec("user"), rec("assistant", error="rate_limit", isApiErrorMessage=True)]))
        (root / "fine.jsonl").write_text("\n".join(["{}", rec("user"), rec("assistant")]))
        (root / "side.jsonl").write_text("\n".join(["{}", rec("assistant", error="rate_limit"), rec("user", isSidechain=True)]))
        (root / "resumed.jsonl").write_text("\n".join(["{}", rec("assistant", error="rate_limit"), rec("user")]))
        old = time.time() - 600
        for f in root.iterdir(): os.utime(f, (old, old))
        got = {x["session"] for x in L.limit_stopped(root=TMP / "projects")["stopped_by_limit"]}
        self.assertEqual(got, {"stopped", "side"})                                        # sidechain lines are skipped
        os.utime(root / "stopped.jsonl", None)                                            # written just now: still working
        self.assertNotIn("stopped", {x["session"] for x in L.limit_stopped(root=TMP / "projects")["stopped_by_limit"]})
        self.assertEqual(L.limit_stopped(hours=0.01, root=TMP / "projects")["stopped_by_limit"], [])

    def test_memory_update(self):
        h = TMP / "home"; (h / ".claude" / "agents").mkdir(parents=True)
        real = TMP / "exists.txt"; real.write_text("x"); (TMP / "dir with space").mkdir()
        (h / ".claude" / "agents" / "a.md").write_text(f"ok {real}\nbad C:\\nope\\gone.txt here\nspace {TMP / 'dir with space'} fine\nwe are currently at 5%\n")
        r = L.memory_update(older=0, min_notes=1, do_fold=False, home=h)
        whys = sorted((x["line"], x["why"].split(" ")[0]) for x in r["flags_list"])
        self.assertEqual(whys, [(2, "missing"), (4, "time-bound")])
        ids = [L.log_write(f"old {i}", session="S")["id"] for i in range(3)]
        r = L.memory_update(older=0, min_notes=1, home=h)
        self.assertTrue(r["folded"]) ; self.assertIn("old 0", L.fold_read(r["folded"][0]["fold"])["summary"])
        self.assertFalse(L.memory_update(older=0, min_notes=1, home=h)["folded"])          # nothing left: no double fold

    def test_memory_update_removes_dead_index_lines(self):
        h = TMP / "home2"; m = h / ".claude" / "projects" / "p" / "memory"; m.mkdir(parents=True)
        (m / "alive.md").write_text("x")
        (m / "MEMORY.md").write_text(encoding="utf-8", data="- [Alive](alive.md) — stays\n- [Gone](gone.md) — file deleted\n- [Web](https://x.io/a.md) — link stays\nplain line\n")
        r = L.memory_update(older=0, min_notes=1, do_fold=False, home=h)
        for x in r["removed"]: print("\nREMOVED by memory-update:", x["text"], "| from", Path(x["file"]).name)
        self.assertEqual([x["text"] for x in r["removed"]], ["- [Gone](gone.md) — file deleted"])
        self.assertEqual((m / "MEMORY.md").read_text(encoding="utf-8").splitlines(),
                         ["- [Alive](alive.md) — stays", "- [Web](https://x.io/a.md) — link stays", "plain line"])
        self.assertFalse(L.memory_update(older=0, min_notes=1, do_fold=False, home=h)["removed"])   # second run: nothing
        (m / "MEMORY.md").write_bytes("- [Gone](gone.md) \u2014 x\n".encode("cp1252"))          # not UTF-8: left alone
        self.assertFalse(L.memory_update(older=0, min_notes=1, do_fold=False, home=h)["removed"])
        self.assertEqual((m / "MEMORY.md").read_bytes(), "- [Gone](gone.md) \u2014 x\n".encode("cp1252"))

    def test_user_goal_broken_database(self):
        good = L.DB; bad = TMP / "broken.db"; bad.write_bytes(b"not a database" * 200)
        try:
            L.DB = bad; r = L.user_goal("fix the logger", session="B")
        finally:
            L.DB = good
        self.assertIn("broken", r["database"])
        self.assertIn("\tB\tSET\tfix the logger", L.USER_GOAL_LOG.read_text(encoding="utf-8"))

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
        finally:
            L.TX_DB, L.TX_ROOT = old


if __name__ == "__main__":
    unittest.main(verbosity=1)
