"""Run: python test_merge_settings.py   (its own temp home, touches nothing real)"""
import json, os, subprocess, sys, tempfile, unittest
from pathlib import Path
M = Path(__file__).with_name("merge_settings.py")


class T(unittest.TestCase):
    def go(s, h): return subprocess.run([sys.executable, str(M)], capture_output=True, text=True, env={**os.environ, "CLAUDEPLUS_HOME": str(h)})

    def test_all(s):
        with tempfile.TemporaryDirectory() as t:
            h = Path(t) / "a b"; f = h / ".claude/settings.json"; f.parent.mkdir(parents=True)          # a home with a space
            s.assertEqual(s.go(h).returncode, 0); d = json.loads(f.read_text())                         # no settings yet
            s.assertEqual(d["env"]["CLAUDE_CODE_AUTO_COMPACT_WINDOW"], "300000"); s.assertNotIn("~", json.dumps(d))
            s.assertIn(f'python "{h.as_posix()}/.claude/mind/mind.py" hook', json.dumps(d).replace('\\"', '"'))
            c = json.loads((h / ".claude.json").read_text()); s.assertEqual(c["mcpServers"]["logger"]["args"], [f"{h.as_posix()}/.claude/logger/logger.py", "serve"])
            a = f.read_bytes(); s.assertIn("already on", s.go(h).stdout); s.assertEqual(f.read_bytes(), a)  # again: no change
            own = {"env": {"CLAUDE_CODE_AUTO_COMPACT_WINDOW": "300000", "X": "é"}, "bashOutputMaxChars": 5, "model": "m",
                   "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "python C:/x/keep_going.py"}]}], "PreCompact": [{"hooks": [{"type": "command", "command": "mine.sh"}]}]}}
            f.write_text(json.dumps(own), encoding="utf-8"); s.go(h); d = json.loads(f.read_text(encoding="utf-8"))   # the person's own choices win
            s.assertEqual((d["env"], d["bashOutputMaxChars"], d["model"], d["hooks"]["Stop"]), (own["env"], 5, "m", own["hooks"]["Stop"])); s.assertEqual(len(d["hooks"]["PreCompact"]), 2)
            s.assertEqual(json.loads(Path(f"{f}.bak-claudeplus").read_text(encoding="utf-8")), own)
            old = {"hooks": {"PreToolUse": [{"matcher": "Agent|SendMessage", "hooks": [{"type": "command", "command": "python C:/x/mind.py hook"}]}, {"matcher": "Agent|SendMessage", "hooks": [{"type": "command", "command": "mine.sh"}]}]}}
            f.write_text(json.dumps(old)); s.go(h); d = json.loads(f.read_text()); s.assertEqual([g["matcher"] for g in d["hooks"]["PreToolUse"][:2]], ["*", "Agent|SendMessage"])   # only our own old entry moves
            f.write_text("{broken"); r = s.go(h); s.assertNotEqual(r.returncode, 0); s.assertEqual(f.read_text(), "{broken")   # never overwrite a broken file


if __name__ == "__main__": unittest.main()
