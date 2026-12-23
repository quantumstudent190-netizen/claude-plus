"""Run: python test_install.py   The real install.ps1 into temporary homes (CLAUDEPLUS_HOME): touches nothing real."""
import json, os, shutil, subprocess, tempfile, unittest
from pathlib import Path
REPO = Path(__file__).parent


class T(unittest.TestCase):
    def go(s, home, src):
        return subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(src / "install.ps1")], capture_output=True, text=True, env={**os.environ, "CLAUDEPLUS_HOME": str(home)})

    def setUp(s):
        s.t = tempfile.TemporaryDirectory(); s.addCleanup(s.t.cleanup); s.src = Path(s.t.name) / "src"
        shutil.copytree(REPO, s.src, ignore=shutil.ignore_patterns(".git", "__pycache__", "media"))

    def test_empty_home_twice(s):
        home = Path(s.t.name) / "a b"; c = home / ".claude"; home.mkdir()
        r = s.go(home, s.src); s.assertEqual(r.returncode, 0, r.stderr); s.assertIn("Everything is on", r.stdout)
        for p in (p for d in ("logger", "hooks", "jobs", "watchdog", "agents", "mind") for p in (s.src / "logger" / d).rglob("*") if p.is_file()):
            f = p.relative_to(s.src / "logger"); s.assertEqual((c / f).read_bytes(), p.read_bytes(), f)
        all_ = lambda: {p.relative_to(home): p.read_bytes() for p in home.rglob("*") if p.is_file()}
        a = all_(); s.assertEqual(s.go(home, s.src).returncode, 0); s.assertEqual(all_(), a)            # nothing changes

    def test_own_files_survive_updates(s):
        home = Path(s.t.name) / "own"; c = home / ".claude"; (c / "hooks").mkdir(parents=True); gate, rules = c / "hooks/goal_gate.py", c / "hooks/directives.md"
        gate.write_text("mine 1"); rules.write_text("my rules"); (c / "CLAUDE.md").write_text("my claude"); s.assertEqual(s.go(home, s.src).returncode, 0)
        new = s.src / "logger/hooks/goal_gate.py"; new.write_text(new.read_text(encoding="utf-8") + "# v2\n", encoding="utf-8"); (s.src / "logger/hooks/directives.md").write_text("v2")
        gate.write_text("mine 2"); s.go(home, s.src); s.assertEqual(gate.read_bytes(), new.read_bytes())
        s.assertEqual({p.read_text() for p in (c / "hooks").glob("goal_gate.py.bak-claudeplus*")}, {"mine 1", "mine 2"})   # every version the person wrote
        s.assertEqual((rules.read_text(), (c / "CLAUDE.md").read_text()), ("my rules", "my claude"))

    def test_settings_backups(s):
        home = Path(s.t.name) / "set"; f = home / ".claude/settings.json"; f.parent.mkdir(parents=True); f.write_text(json.dumps({"model": "m"})); s.go(home, s.src)
        d = json.loads(f.read_text()); d["hooks"].pop("Stop"); f.write_text(json.dumps(d)); s.go(home, s.src)
        s.assertEqual(json.loads((f.parent / "settings.json.bak-claudeplus").read_text()), {"model": "m"})  # the first one is still the person's own
        f.write_text("{broken"); r = s.go(home, s.src); s.assertNotEqual(r.returncode, 0); s.assertEqual(f.read_text(), "{broken")


if __name__ == "__main__": unittest.main()
