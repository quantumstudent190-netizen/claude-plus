"""python test_cloud.py      the copy of the setup: what goes along, what never does, and the paths on the other side. Made-up homes only"""
import json, os, subprocess, sys, tempfile
from pathlib import Path
HERE = Path(__file__).with_name("cloud.py"); KEY = "ghp_" + "a1B2" * 9
def run(home, *a): return subprocess.run([sys.executable, str(HERE), *map(str, a)], env={**os.environ, "CLAUDEPLUS_HOME": str(home), "PYTHONUTF8": "1"}, capture_output=True, text=True, encoding="utf-8")
with tempfile.TemporaryDirectory() as t:
    t = Path(t).resolve(); pc, cl, box = t / "Ann Lee", t / "root", t / "box"; h = pc.as_posix(); b = h.replace("/", "\\")
    def w(rel, text): f = pc / rel; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(text, encoding="utf-8")
    w(".claude/CLAUDE.md", f"Read {h}/.claude/a.md, {b}\\.claude\\b.md; grüße"); w(".claude/skills/x/SKILL.md", "x"); w(".claude/skills/x/node_modules/y.js", "y"); w(".claude/skills/k/SKILL.md", f"key {KEY}")
    w(".claude/settings.json", json.dumps({"permissions": {"defaultMode": "bypassPermissions", "allow": ["Bash"], "deny": ["WebFetch"]}, "hooks": {"Stop": [{"hooks": [{"type": "command", "command": f'"{sys.executable}" "{b}\\.claude\\hooks\\a.py"'}]}]}}))
    w(".claude.json", json.dumps({"oauthAccount": {"emailAddress": "ann@example.com"}, "mcpServers": {"own": {"command": "python", "args": [f"{b}\\.claude\\s.py"]}, "win": {"command": "cmd.exe"}, "net": {"type": "http", "url": "https://x", "headers": {"Authorization": "Bearer z"}}}}))
    for f in (".claude/.credentials.json", ".claude/PERMANENT.md", ".claude/logger/logger.db", ".claude/mind/recall.key", ".claude/claude-switch/accounts/A/Cookies.json", ".claude/projects/p/chat.jsonl", ".claude/projects/p/memory/my-recovery-codes.md", ".claude/hooks/cookies.json", ".ssh/id.txt"): w(f, "NEVER")
    w(f".claude/projects/{__import__('re').sub(r'\W', '-', h)}/memory/MEMORY.md", "m")
    r = run(pc, "out", box); assert r.returncode == 0, r.stderr; got = {f.relative_to(box / "home").as_posix(): f.read_text(encoding="utf-8") for f in (box / "home").rglob("*") if f.is_file()}
    assert not [f for f, x in got.items() if "NEVER" in x or KEY in x or "ann@" in x or "Bearer" in x or "node_modules" in f], sorted(got)
    d = json.loads((box / "setup.json").read_text(encoding="utf-8")); assert d["servers that need the PC"] == ["win"] and len(d["left out"]) == 1 and "skills/k" in d["left out"][0]
    assert run(pc, "out", box).returncode == 0      # twice: the same again
    full = t / "full"; full.mkdir(); (full / "mine.txt").write_text("x"); assert run(pc, "out", full).returncode and (full / "mine.txt").exists()
    cl.mkdir(); (cl / ".claude").mkdir(); (cl / ".claude/settings.json").write_text(json.dumps({"model": "cloud", "hooks": {"Stop": [{"hooks": []}]}}))
    for _ in 1, 2: r = run(cl, "in", box); assert r.returncode == 0, r.stderr
    c = cl.as_posix(); assert (cl / ".claude/CLAUDE.md").read_text(encoding="utf-8") == f"Read {c}/.claude/a.md, {c}/.claude/b.md; grüße"
    s = json.loads((cl / ".claude/settings.json").read_text(encoding="utf-8")); assert s["permissions"] == {"deny": ["WebFetch"]} and s["model"] == "cloud" and len(s["hooks"]["Stop"]) == 2, s
    assert s["hooks"]["Stop"][1]["hooks"][0]["command"] == f'"{Path(sys.executable).as_posix()}" "{c}/.claude/hooks/a.py"', s
    m = json.loads((cl / ".claude.json").read_text(encoding="utf-8"))["mcpServers"]; assert m["own"]["args"] == [f"{c}/.claude/s.py"] and "headers" not in m["net"] and "win" not in m
    assert (cl / ".claude/projects" / __import__("re").sub(r"\W", "-", c) / "memory/MEMORY.md").exists()
print("ALL OK")
