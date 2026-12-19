"""Tests for logger memory folds and folder acquisition, on a throwaway notebook (the real one is never touched).
Run: python -u test_logger.py"""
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


if __name__ == "__main__":
    unittest.main(verbosity=1)
