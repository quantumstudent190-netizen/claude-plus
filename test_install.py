"""Run: python test_install.py [T.test_name]   The real installer and the real `claude plugin` commands, in temporary homes (CLAUDEPLUS_HOME)."""
import json, os, shutil, subprocess, sys, tempfile, types, unittest
from pathlib import Path
REPO = Path(__file__).parent


class T(unittest.TestCase):
    def setUp(s):
        t = tempfile.mkdtemp(); s.t = types.SimpleNamespace(name=t); s.addCleanup(shutil.rmtree, t, ignore_errors=True); s.src = Path(t) / "src"      # a program in the background may still write there
        shutil.copytree(REPO, s.src, ignore=shutil.ignore_patterns(".git", "__pycache__", "media"))
        s.home = Path(s.t.name) / "a b"; s.c, s.p = s.home / ".claude", s.home / ".claude-plus"; s.c.mkdir(parents=True)

    def ps(s, name, *a, ok=True):
        r = subprocess.run([sys.executable, str(s.src / "logger/setup.py"), "install"] if os.name != "nt" else ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(s.src / name), *a], capture_output=True, text=True, env={**os.environ, "CLAUDEPLUS_HOME": str(s.home)})
        s.assertEqual(r.returncode == 0, ok, r.stdout + r.stderr); return r.stdout + r.stderr

    def out(s, *a):
        """uninstalled with the copy that lies on the person's PC"""
        r = subprocess.run([sys.executable, str(s.p / "setup.py"), "uninstall", *a], capture_output=True, text=True, env={**os.environ, "CLAUDEPLUS_HOME": str(s.home)}); s.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def mine(s):
        """a home full of somebody's own things, with the same names as ours"""
        own = {"hooks/goal_gate.py": "mine", "hooks/keep_going.py": "mine", "mind/mind.py": "mine", "agents/logger-keeper.md": "---\nname: logger-keeper\ndescription: mine\n---\nmine",
               "skills/robustness/SKILL.md": "---\nname: robustness\ndescription: mine\n---\nmine", "commands/account.md": "mine", "CLAUDE.md": "my rules",
               "settings.json": json.dumps({"model": "m", "env": {"X": "\u00e9"}, "enabledPlugins": {}, "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "python D:/me/keep_going.py"}]}]}}, indent=2)}
        for n, x in own.items(): f = s.c / n; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(x, encoding="utf-8")
        (s.home / ".claude.json").write_text(json.dumps({"mcpServers": {"logger": {"command": "mine"}}})); return own

    def same(s, own):
        for n, x in own.items():
            if n != "settings.json": s.assertEqual((s.c / n).read_text(encoding="utf-8"), x, n)
        s.assertEqual(json.loads((s.home / ".claude.json").read_text())["mcpServers"]["logger"], {"command": "mine"})

    def test_beside_someone_elses_setup(s):
        own = s.mine(); raw = b"\xef\xbb\xbf" + own["settings.json"].replace("  ", "\t").encode() + b"\r\n\n"; (s.c / "settings.json").write_bytes(raw)      # their own layout
        s.assertIn("is on", s.ps("install.ps1")); s.same(own)
        d = json.loads((s.c / "settings.json").read_text(encoding="utf-8")); s.assertEqual((d["model"], d["env"]["X"], d["hooks"]), ("m", "\u00e9", json.loads(own["settings.json"])["hooks"]))
        s.assertTrue(d["enabledPlugins"]["claude-plus@claude-plus"])
        s.out("--all"); s.same(own); s.assertFalse(s.p.exists())
        s.assertEqual((s.c / "settings.json").read_bytes(), raw)      # their settings are back byte for byte

    def test_empty_home(s):
        s.ps("install.ps1"); s.ps("install.ps1"); s.out("--all"); s.assertFalse(s.p.exists()); s.assertFalse((s.c / "settings.json").exists())

    def test_hooks_work_and_updates_keep_changes(s):
        s.ps("install.ps1"); hooks = json.loads((s.p / "plugin/hooks/hooks.json").read_text())["hooks"]
        for ev, groups in hooks.items():                                                        # every command really starts, from a home with a space
            for h in (h for g in groups for h in g["hooks"]):
                e = {"hook_event_name": ev, "session_id": "t", "transcript_path": str(s.home / "none.jsonl"), "tool_name": "Read", "tool_input": {}, "tool_response": {}, "prompt": "hi", "cwd": str(s.home), "source": "compact"}
                r = subprocess.run(["bash", "-c", h["command"]], input=json.dumps(e), capture_output=True, text=True, encoding="utf-8", env={**os.environ, "USERPROFILE": str(s.home), "HOME": str(s.home), "CLAUDE_CODE_ENTRYPOINT": "sdk-cli"}); s.assertEqual((r.returncode, r.stderr), (0, ""), h["command"])
        gate = s.p / "hooks/logger_guard.py"; rules = s.p / "hooks/directives.md"; gate.write_text("changed"); rules.write_text("my rules")
        s.ps("install.ps1"); s.assertEqual(gate.read_bytes(), (s.src / "logger/hooks/logger_guard.py").read_bytes()); s.assertEqual(Path(f"{gate}.bak-claudeplus").read_text(), "changed"); s.assertEqual(rules.read_text(), "my rules")
        d = json.loads((s.c / "settings.json").read_text()); d["bashOutputMaxChars"] = 7; (s.c / "settings.json").write_text(json.dumps(d))
        s.out(); d = json.loads((s.c / "settings.json").read_text()); s.assertEqual(d, {"bashOutputMaxChars": 7})   # changed later = the person's
        s.assertTrue(rules.exists()); s.assertFalse(gate.exists())

    def test_from_the_old_claude_plus(s):
        for d in ("logger", "hooks", "mind"): shutil.copytree(REPO / "logger" / d, s.c / d, ignore=shutil.ignore_patterns("__pycache__"))
        import sqlite3; q = sqlite3.connect(s.c / "logger/logger.db"); q.execute("CREATE TABLE x(a)"); q.execute("INSERT INTO x VALUES(5)"); q.commit(); q.close()
        (s.c / "hooks/directives.md").write_text("my rules"); old = f"python {s.c.as_posix()}/hooks/goal_gate.py"
        (s.c / "settings.json").write_text(json.dumps({"hooks": {"Stop": [{"hooks": [{"type": "command", "command": old}, {"type": "command", "command": "python D:/me/goal_gate.py"}]}]}}))
        (s.home / ".claude.json").write_text(json.dumps({"k": 1, "mcpServers": {"logger": {"args": [f"{s.c.as_posix()}/logger/logger.py", "serve"]}}}))
        (s.src / "logger/logger/logger.db").write_text("a used copy"); s.assertIn("Moved the old", s.ps("install.ps1")); d = json.loads((s.c / "settings.json").read_text())
        s.assertEqual([h["command"] for g in d["hooks"]["Stop"] for h in g["hooks"]], ["python D:/me/goal_gate.py"]); s.assertEqual(json.loads((s.home / ".claude.json").read_text()), {"k": 1, "mcpServers": {}})
        q = sqlite3.connect(s.p / "logger/logger.db"); s.assertEqual(q.execute("SELECT a FROM x").fetchall(), [(5,)]); q.close(); s.assertEqual((s.p / "hooks/directives.md").read_text(), "my rules")

    def test_someones_own_files_with_our_names(s):                  # 2026-12-24: their hook was taken out of their settings, only because of the names
        for n in ("logger/logger.py", "hooks/goal_gate.py"): (s.c / n).parent.mkdir(parents=True, exist_ok=True); (s.c / n).write_text("print('mine')")
        mine = {"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": f"python {s.c.as_posix()}/hooks/goal_gate.py"}]}]}}; (s.c / "settings.json").write_text(json.dumps(mine))
        srv = {"mcpServers": {"logger": {"args": [f"{s.c.as_posix()}/logger/logger.py", "serve"]}}}; (s.home / ".claude.json").write_text(json.dumps(srv))
        s.assertNotIn("Moved the old", s.ps("install.ps1")); s.assertEqual(json.loads((s.c / "settings.json").read_text())["hooks"], mine["hooks"]); s.assertEqual(json.loads((s.home / ".claude.json").read_text())["mcpServers"], srv["mcpServers"])

    def test_strict_and_friendly(s):
        """a new install holds Claude to the rules; one command makes it give hints only, and an update keeps that; the log tells what ran"""
        def py(*a, **k): return subprocess.run([sys.executable, *map(str, a)], capture_output=True, text=True, encoding="utf-8", env={**os.environ, "CLAUDEPLUS_HOME": str(s.home), "USERPROFILE": str(s.home), "HOME": str(s.home)}, **k)
        s.ps("install.ps1"); f = s.p / "friendly"; s.assertFalse(f.exists()); (s.p / "hooks/planted.py").write_text("import sys; print('do the goal first', file=sys.stderr); sys.exit(2)")
        call = lambda: py(s.p / "run.py", "hooks/planted.py", input='{"hook_event_name": "PreToolUse", "tool_name": "Bash", "session_id": "t"}')
        s.assertEqual(call().returncode, 2); py(s.p / "setup.py", "strict", "off"); s.assertTrue(f.exists()); r = call(); s.assertEqual(r.returncode, 0); s.assertIn("do the goal first", json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"])
        py(s.p / "setup.py", "strict", "on"); s.assertEqual(call().returncode, 2); py(s.p / "setup.py", "strict", "off"); s.assertEqual(call().returncode, 0)
        q = s.p / "quiet"; q.mkdir(exist_ok=True); (q / "t").write_text(""); py(s.p / "setup.py", "off", "door"); s.assertFalse(q.exists()); py(s.p / "setup.py", "on", "door")      # without the door no chat stays silent
        s.assertIn((s.p.as_posix() + "/quiet/").lower(), (s.p / "quiet-addon/hooks/register.ts").read_text(encoding="utf-8").lower())
        r = py(s.p / "logger/full_log.py", "planted").stdout; s.assertEqual(r.count("stopped"), 4, r)
        d = json.loads((s.p / "installed.json").read_text()); d["version"] = "2.6.0"; (s.p / "installed.json").write_text(json.dumps(d)); s.ps("install.ps1"); s.assertTrue(f.exists())

    def test_packs(s):
        """a pack is fetched when it is switched on, an update keeps it, your own skill of the same name stays, and all of it can go again"""
        own = s.c / "skills/chord-lab-with-pytheory/SKILL.md"; own.parent.mkdir(parents=True); own.write_text("mine")
        def setup(*a): return subprocess.run([sys.executable, str(s.p / "setup.py"), *a], capture_output=True, text=True, env={**os.environ, "CLAUDEPLUS_HOME": str(s.home)})
        def there(): return len(list((s.p / "plugin/skills").glob("make-music/parts/*pytheory")))
        s.ps("install.ps1"); s.assertEqual(there(), 0); s.assertTrue((s.p / "kaggle/kaggle_run.py").is_file()); s.assertIn("roblox", setup("pack", "list").stdout)
        s.assertNotEqual(setup("pack", "on", "nothing").returncode, 0); r = setup("pack", "on", "music"); s.assertEqual(r.returncode, 0, r.stderr); s.assertIn("yours stay: chord-lab", r.stdout); s.assertEqual(there(), 5); s.assertTrue((s.p / "plugin/skills/make-music/music.py").is_file())
        s.ps("install.ps1"); s.assertEqual(there(), 5)
        s.assertEqual(setup("pack", "off", "music").returncode, 0); s.assertEqual(there(), 0); setup("pack", "on", "music"); s.out(); s.assertFalse((s.p / "packs/kept").exists()); s.assertEqual(own.read_text(), "mine")

    def test_uninstall_stops_a_running_watchdog(s):
        s.ps("install.ps1"); w = s.p / "watchdog/watchdog.py"
        w.write_text("import sys, time, pathlib\nif 'off' in sys.argv: pathlib.Path(__file__).with_name('was-off').touch()\nelse: time.sleep(90)")      # a stand-in: a second real one would rule this PC
        p = subprocess.Popen([sys.executable, str(w)]); (s.p / "watchdog/watchdog.pid").write_text(str(p.pid)); s.addCleanup(p.kill)
        s.out(); s.assertIsNotNone(p.poll()); s.assertTrue((s.p / "watchdog/was-off").exists())
        other = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(90)"]); s.addCleanup(other.kill)
        s.ps("install.ps1"); (s.p / "watchdog/watchdog.pid").write_text(str(other.pid)); s.out(); s.assertIsNone(other.poll())      # an old number that is another program now

    def test_uninstall_waits_for_jobs_and_off_is_told(s):
        s.assertNotIn("Still off", s.ps("install.ps1")); py = lambda *a: subprocess.run([sys.executable, *map(str, a)], capture_output=True, text=True, env={**os.environ, "CLAUDEPLUS_HOME": str(s.home)})
        s.assertEqual(py(s.p / "setup.py", "parts").stdout.strip(), "off: nothing"); py(s.p / "setup.py", "off", "door"); s.assertEqual(py(s.p / "setup.py", "parts").stdout.strip(), "off: door")
        s.assertIn("Still off, as you left it: door", s.ps("install.ps1")); py(s.p / "setup.py", "on", "door"); s.assertEqual(py(s.p / "setup.py", "parts").stdout.strip(), "off: nothing")
        import time; job = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(90)"]); s.addCleanup(job.kill)
        (s.p / "jobs/registry.json").write_text(json.dumps({"long": {"cmd": "x\ny", "cwd": ".", "low": False, "goal": 1, "started": time.strftime("%Y-%m-%d %H:%M:%S"), "log": "x", "pid": job.pid}}))
        for a in ([], ["--all"]): r = py(s.p / "setup.py", "uninstall", *a); s.assertEqual(r.returncode, 1); s.assertIn("still run: long", r.stderr); s.assertTrue((s.p / "installed.json").exists())
        job.kill(); job.wait(); s.out("--all"); s.assertFalse(s.p.exists())

    def test_broken_settings_stop_it(s):
        (s.c / "settings.json").write_text("{broken"); s.assertIn("not valid JSON", s.ps("install.ps1", ok=False)); s.assertEqual((s.c / "settings.json").read_text(), "{broken"); s.assertFalse(s.p.exists())


if __name__ == "__main__": unittest.main()
