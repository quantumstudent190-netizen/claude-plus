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
        shutil.copy(SRC / "run.py", c.home); (c.home / "none.jsonl").write_text("")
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
    def test_off_missing_and_broken_parts(s):
        (s.home / "off.txt").write_text("logger_guard")
        try: s.assertFalse(s.denied("python logger.py goal-done 3"))
        finally: (s.home / "off.txt").unlink()
        (s.home / "hooks/zz.py").write_text("raise ValueError('broken')")
        _, out, err = s.go("hooks/zz.py", "hooks/gone.py", "hooks/logger_guard.py", command="python logger.py goal-done 3"); s.assertIn('"deny"', out); s.assertIn("broken", err)
    def test_notes_and_refusals_are_put_together(s):
        for n, t in (("n1", "one"), ("n2", "two")): (s.home / f"hooks/{n}.py").write_text(f"import json; print(json.dumps({{'hookSpecificOutput': {{'hookEventName': 'PreToolUse', 'additionalContext': '{t}'}}}}))")
        (s.home / "hooks/no.py").write_text("import sys; print('because', file=sys.stderr); sys.exit(2)")
        s.assertEqual(json.loads(s.go("hooks/n1.py", "hooks/n2.py", command="x")[1])["hookSpecificOutput"], {"hookEventName": "PreToolUse", "additionalContext": "one\n\ntwo"})
        s.assertEqual(s.go("hooks/n1.py", "hooks/no.py", command="x"), (2, "", "because\n"))


if __name__ == "__main__": unittest.main()
