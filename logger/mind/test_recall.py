"""Run: python test_recall.py   (needs `recall.py install` once; its own temp folders, touches nothing real)"""
import json, os, subprocess, sys, tempfile, time, unittest
from pathlib import Path
HERE = Path(__file__).parent; MODEL = Path(os.environ.get("MIND_MODEL") or Path.home() / ".claude-plus/mind/model")
if not (MODEL / "model.onnx").is_file(): print(f"left out: no search model in {MODEL} (`recall.py install`, or MIND_MODEL)"); sys.exit()


class T(unittest.TestCase):
    def test_all(s):
        with tempfile.TemporaryDirectory() as t:
            s.assertTrue((MODEL / "model.onnx").is_file(), f"no model in {MODEL}: run `recall.py install`, or set MIND_MODEL")
            home, cl = Path(t) / "m", Path(t) / "c"; mem = cl / "projects/p/memory"; mem.mkdir(parents=True); home.mkdir()
            env = {**os.environ, "MIND_HOME": str(home), "MIND_CLAUDE": str(cl), "MIND_MODEL": str(MODEL), "PYTHONIOENCODING": "utf-8"}
            for n, x in {"shutdown": "The PC shuts down every night at 22:00, always respect it.", "prices": "We only sell in reais, never in dollars.", "cat": "The cat eats at noon."}.items(): (mem / f"{n}.md").write_text(x)
            import sqlite3; real = Path(t) / "shop.py"; real.write_text("x"); q0 = sqlite3.connect(home / "mind.db"); q0.execute("CREATE TABLE packs (name TEXT PRIMARY KEY, items TEXT, at REAL, notes TEXT)")
            q0.execute("INSERT INTO packs VALUES ('card-payments-fail', ?, 1, '- the checkout refuses credit cards because the total ignores the shipping cost')", (json.dumps([f"{real.as_posix()}:1-9"]),))
            q0.execute("INSERT INTO packs VALUES ('card-payments-old', ?, 1, '- credit cards at the checkout, its files are gone')", (json.dumps(["C:/gone/x.py"]),)); q0.commit(); q0.close()
            (mem / "MEMORY.md").write_text("The PC shuts down every night at 22:00 index")
            def hook(prompt, sid="s1", *a):
                t0 = time.time(); r = subprocess.run([sys.executable, "-S", str(HERE / "mind.py"), "hook", *a], input=json.dumps({"hook_event_name": "UserPromptSubmit", "session_id": sid, "prompt": prompt}), capture_output=True, text=True, encoding="utf-8", env=env)
                s.assertEqual((r.returncode, r.stderr), (0, "")); s.took = time.time() - t0; return json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"] if r.stdout else ""
            q = "Please remind me when the computer turns off at night"
            s.assertEqual(hook(q), ""); s.assertFalse(list(home.glob("recall*")))                 # never installed: off, starts nothing
            (home / "model").mkdir()
            s.assertEqual(hook(q), "")                                                             # first message: starts it and does not wait
            for _ in range(60):
                got = hook(q)
                if got: break
                time.sleep(1)
            log = home / "mind.log"; s.assertIn("22:00", got, log.read_text("utf-8") if log.exists() else "no word from the search program"); s.assertIn("shutdown.md", got); s.assertNotIn("cat eats", got); s.assertNotIn("index", got); s.assertLess(s.took, 3)
            s.assertEqual(hook(q), ""); s.assertIn("22:00", hook(q, "s2"))                         # once per chat
            for x in ("ok", "<task-notification>the computer turns off at night", "[SYSTEM NOTIFICATION] the computer turns off", "What is the capital of Mongolia, and how far is it?"): s.assertEqual(hook(x, "s3"), "", x)
            s.assertEqual(hook(q, "s4", "2"), "")                                                  # only one of the three hooks asks
            s.assertIn("reais", hook("Em que moeda vendemos os nossos produtos? Dólar ou real?", "s5"))  # another language
            got = hook("Customers say the checkout refuses their credit card", "s6"); s.assertIn("load @card-payments-fail", got); s.assertNotIn("card-payments-old", got)      # the fitting work pack; one whose files are gone stays away
            def brief(prompt, **k):
                r = subprocess.run([sys.executable, str(HERE / "mind.py"), "hook"], input=json.dumps({"hook_event_name": "PreToolUse", "session_id": "s7", "tool_name": "Agent", "tool_input": {"prompt": prompt}, **k}), capture_output=True, text=True, encoding="utf-8", env=env); s.assertEqual((r.returncode, r.stderr), (0, "")); return r.stdout
            b = "Find out why the checkout refuses credit cards and repair it"
            s.assertIn("load @card-payments-fail", json.loads(brief(b))["hookSpecificOutput"]["updatedInput"]["prompt"]); s.assertEqual(brief(b, permission_mode="auto"), ""); s.assertEqual(brief("What is the capital of Mongolia, and how far is it?"), "")
            two = [subprocess.Popen([sys.executable, str(HERE / "recall.py"), "serve"], env=env) for _ in range(2)]
            for p in two: s.assertEqual(p.wait(30), 0)                                             # never a second copy
            s.assertIn("stopped", subprocess.run([sys.executable, str(HERE / "recall.py"), "stop"], capture_output=True, text=True, env=env).stdout); time.sleep(1)
            log = home / "mind.log"; s.assertFalse(log.exists(), log.read_text() if log.exists() else "")


if __name__ == "__main__": unittest.main()
