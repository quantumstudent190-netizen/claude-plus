"""the guards run as one program and still say what each says alone; no Claude needed, everything happens in a temporary home"""
import json, os, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path
SRC = Path(__file__).resolve().parent.parent
FOUR = ["hooks/goal_gate.py", "hooks/logger_guard.py", "hooks/folder_guard.py", "hooks/advisor_gate.py"]


class T(unittest.TestCase):
    @classmethod
    def setUpClass(c):
        c.home = Path(tempfile.mkdtemp())
        for d in ("hooks", "logger", "jobs"): shutil.copytree(SRC / d, c.home / d, ignore=shutil.ignore_patterns("*.db*", ".*", "req-*", "__pycache__", "*.log", "registry.json"))
        shutil.copy(SRC / "run.py", c.home); (c.home / "strict").write_text(""); (c.home / "none.jsonl").write_text("")
    @classmethod
    def tearDownClass(c): shutil.rmtree(c.home, ignore_errors=True)
    def go(s, *parts, tool="Bash", **i):
        r = subprocess.run([sys.executable, str(s.home / "run.py"), *parts], input=json.dumps({"hook_event_name": "PreToolUse", "session_id": "t", "tool_name": tool, "tool_input": i, "transcript_path": str(s.home / "none.jsonl")}), capture_output=True, text=True, encoding="utf-8")
        return r.returncode, r.stdout.strip(), r.stderr
    def denied(s, cmd): return "logger-keeper subagent only" in s.go("hooks/logger_guard.py", "hooks/folder_guard.py", command=cmd)[1]
    def test_goals_stay_with_the_keeper(s):
        for c in ('python logger.py goal "a b" "c"', "python ~/.claude-plus/logger/logger.py goal-done 3", "python logger.py state todo 'goal 1/a' x", "python logger.py --session x goal-adopt 4",
                  "sqlite3 logger.db \"UPDATE goals SET done=1\"", "python -c \"c.execute('insert or replace into state values (1)') # logger.db\"", "sqlite3 logger.db 'delete from \"goals\"'",
                  "sqlite3 logger.db 'drop table if exists state'", "sqlite3 logger.db 'REPLACE INTO state VALUES(1)'"):
            s.assertTrue(s.denied(c), c)
    def test_looking_and_writing_about_it_is_free(s):
        for c in ("python logger.py goals", "python logger.py goal-adopt --help", "python logger.py write 'note' 'the guard reads logger.db, state and INSERT too strictly'",
                  "python -c \"t = open('logger.db.txt').read().replace('a', 'b'); print('goals', t)\"", "sqlite3 logger.db 'select * from goals'"):
            s.assertFalse(s.denied(c), c); code, _, err = s.go(*FOUR, command=c); s.assertEqual((code, err), (0, ""), c)
    def test_a_goal_stays_with_its_chat(s):
        import sqlite3; log = str(s.home / "logger/logger.py"); env = {**os.environ, "LOGGER_DB": str(s.home / "logger/logger.db")}
        make = lambda *a: subprocess.run([sys.executable, log, "--session", "maker", "goal", "some words", "a meaning", *a], capture_output=True, text=True, encoding="utf-8", env=env).stdout
        def after(command, response, tool="Bash", chat="chat"):
            subprocess.run([sys.executable, str(s.home / "hooks/log_calls.py")], input=json.dumps({"hook_event_name": "PostToolUse", "session_id": chat, "tool_name": tool, "tool_input": {"command": command}, "tool_response": response}), capture_output=True, text=True, encoding="utf-8", env=env)
            q = sqlite3.connect(env["LOGGER_DB"]); o = q.execute("SELECT session FROM goals ORDER BY id DESC LIMIT 1").fetchone()[0]; q.close(); return o
        run = f'python {log} goal "some words" "a meaning"'
        out = make(); s.assertIn("session_goal", out)
        s.assertEqual(after(f"{run} -h", {"stdout": "usage: logger goal"}), "maker")                  # help, a quote or a mention claims nothing, however new the goal is
        s.assertEqual(after("python logger.py write 'see logger.py goal x'", {"stdout": '{"id": 3}'}), "maker")
        s.assertEqual(after(run, {"stdout": out}), "chat")
        out = make("--for", "other"); s.assertEqual(after(run, {"stdout": out}), "other")              # made for another chat on purpose
        out = make(); s.assertEqual(after("", [{"type": "text", "text": out}], "mcp__logger__goal_set", "chat2"), "chat2")
    def test_failed_actions_are_logged(s):
        import sqlite3; env = {**os.environ, "LOGGER_DB": str(s.home / "logger/logger.db")}
        for event, r in (("PostToolUse", {"stdout": "x"}), ("PostToolUseFailure", None), ("PostToolUse", {"is_error": True})):
            subprocess.run([sys.executable, str(s.home / "hooks/log_calls.py")], input=json.dumps({"hook_event_name": event, "session_id": "f", "tool_name": "Bash", "tool_input": {"command": "x"}, "tool_response": r}), capture_output=True, text=True, encoding="utf-8", env=env)
        q = sqlite3.connect(env["LOGGER_DB"]); got = [x[0] for x in q.execute("SELECT ok FROM calls WHERE session='f' ORDER BY id")]; q.close(); s.assertEqual(got, [1, 0, 0])
    def test_a_new_job_is_not_lost(s):
        import time; sys.path.insert(0, str(s.home / "jobs")); import jobs
        now = lambda ago: time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(time.time() - ago)); jobs.HOME = s.home / "jobs"
        s.assertEqual(jobs.state("fresh", {"started": now(5)}), "running")                             # its runner has not written its number yet
        s.assertTrue(jobs.state("old", {"started": now(300)}).startswith("lost")); s.assertTrue(jobs.state("dead", {"started": now(300), "pid": 2 ** 30}).startswith("lost"))
    def test_stop_ends_a_job_and_all_it_started(s):
        import psutil, time; sys.path.insert(0, str(s.home / "jobs")); import jobs
        p = subprocess.Popen([sys.executable, "-c", "import subprocess,sys; subprocess.run([sys.executable, '-c', 'import time; time.sleep(60)'])"]); one = psutil.Process(p.pid)
        for _ in range(40):
            if one.children(): break
            time.sleep(.25)
        below = one.children(recursive=True); s.assertTrue(below); old, jobs.HOME, jobs.load = jobs.load, s.home / "jobs", lambda: {"long": {"pid": p.pid, "started": time.strftime("%Y-%m-%d %H:%M:%S"), "log": "x"}}
        try: s.assertEqual(jobs.main(["stop", "long"]), 0); s.assertFalse(any(x.is_running() for x in below)); s.assertTrue(jobs.state("long", jobs.load()["long"]).startswith("failed (exit stopped")); s.assertEqual(jobs.main(["stop", "long"]), 0)
        finally: jobs.load = old; p.wait(5)
    def test_checks_lists_the_latest_result(s):
        rows, n = [], 0
        for what, bad in (("Run the login tests", True), ("Run the login tests", False), ("Check the export", True), ("List files", True)):
            n += 1; rows += [{"type": "assistant", "message": {"content": [{"type": "tool_use", "id": str(n), "name": "Bash", "input": {"description": what}}]}}, {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": str(n), "is_error": bad}]}}]
        f = s.home / "chat.jsonl"; f.write_text("broken line\n" + "\n".join(map(json.dumps, rows + [{"type": "assistant", "message": {"content": [{"type": "text", "text": "All done."}]}}])))
        r = subprocess.run([sys.executable, str(s.home / "hooks/checks.py"), str(f)], capture_output=True, text=True, encoding="utf-8", env={**os.environ, "BRAIN_HOME": str(s.home / "none")}); o = r.stdout.splitlines()
        s.assertTrue(o[0].startswith("ok") and "2 times" in o[0] and o[1].startswith("FAILED") and o[2].startswith("2 checks, 1 ended"), r.stdout + r.stderr); s.assertIn("not sure", o[3])
    def test_off_missing_and_broken_parts(s):
        (s.home / "off.txt").write_text("logger_guard")
        try: s.assertFalse(s.denied("python logger.py goal-done 3"))
        finally: (s.home / "off.txt").unlink()
        (s.home / "off.txt").write_text("full_log")                            # without the log every guard still holds (2026-12-24: it crashed, and a crashed guard stops nothing)
        try:
            for parts in (("hooks/logger_guard.py",), ("hooks/logger_guard.py", "hooks/folder_guard.py")): code, out, err = s.go(*parts, command="python logger.py goal-done 3"); s.assertEqual((code, '"deny"' in out, err), (0, True, ""), parts)
        finally: (s.home / "off.txt").unlink()
        (s.home / "hooks/zz.py").write_text("raise ValueError('broken')")
        _, out, err = s.go("hooks/zz.py", "hooks/gone.py", "hooks/logger_guard.py", command="python logger.py goal-done 3"); s.assertIn('"deny"', out); s.assertIn("broken", err)
    def test_notes_and_refusals_are_put_together(s):
        for n, t in (("n1", "one"), ("n2", "two")): (s.home / f"hooks/{n}.py").write_text(f"import json; print(json.dumps({{'hookSpecificOutput': {{'hookEventName': 'PreToolUse', 'additionalContext': '{t}'}}}}))")
        (s.home / "hooks/no.py").write_text("import sys; print('because', file=sys.stderr); sys.exit(2)")
        s.assertEqual(json.loads(s.go("hooks/n1.py", "hooks/n2.py", command="x")[1])["hookSpecificOutput"], {"hookEventName": "PreToolUse", "additionalContext": "one\n\ntwo"})
        s.assertEqual(s.go("hooks/n1.py", "hooks/no.py", command="x"), (2, "", "because\n"))


if __name__ == "__main__": unittest.main()
