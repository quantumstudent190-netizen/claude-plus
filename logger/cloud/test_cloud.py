"""python test_cloud.py      the copy of the setup: what goes along, what never does, and the paths on the other side. Made-up homes only"""
import json, os, re, subprocess, sys, tempfile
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
    w(".claude/projects/" + re.sub(r"\W", "-", h) + "/memory/MEMORY.md", "m")
    import sqlite3; db = sqlite3.connect(pc / ".claude/logger/logger.db") if (pc / ".claude/logger/logger.db").unlink() is None else 0
    db.execute("CREATE TABLE goals (id INTEGER PRIMARY KEY, words TEXT)"); db.execute("CREATE TABLE state (kind TEXT, key TEXT, value TEXT)")
    db.executemany("INSERT INTO goals VALUES (?,?)", [(1, f"fix {h}/x"), (2, "my password is hunter2"), (3, KEY)]); db.execute("INSERT INTO state VALUES ('account','a','ann')"); db.commit(); db.close()
    w(".claude/logger/logger.py", "import sqlite3, pathlib\nc = sqlite3.connect(pathlib.Path(__file__).with_name('logger.db')); c.execute('CREATE TABLE IF NOT EXISTS goals (id INTEGER PRIMARY KEY, words TEXT)'); c.execute('CREATE TABLE IF NOT EXISTS state (kind TEXT, key TEXT, value TEXT)'); c.commit()")
    r = run(pc, "out", box); assert r.returncode == 0, r.stderr; got = {f.relative_to(box / "home").as_posix(): f.read_text(encoding="utf-8") for f in (box / "home").rglob("*") if f.is_file()}
    assert not [f for f, x in got.items() if "NEVER" in x or KEY in x or "ann@" in x or "Bearer" in x or "node_modules" in f], sorted(got)
    d = json.loads((box / "setup.json").read_text(encoding="utf-8")); assert d["servers that need the PC"] == ["win"] and len(d["left out"]) == 1 and "skills/k" in d["left out"][0]
    assert run(pc, "out", box).returncode == 0      # twice: the same again
    full = t / "full"; full.mkdir(); (full / "mine.txt").write_text("x"); assert run(pc, "out", full).returncode and (full / "mine.txt").exists()
    cl.mkdir(); (cl / ".claude").mkdir(); (cl / ".claude/settings.json").write_text(json.dumps({"model": "cloud", "hooks": {"Stop": [{"hooks": []}]}}))
    for _ in 1, 2: r = run(cl, "in", box); assert r.returncode == 0, r.stderr
    db = sqlite3.connect(cl / ".claude/logger/logger.db"); assert db.execute("SELECT * FROM goals").fetchall() == [(1, f"fix {cl.as_posix()}/x")] and not db.execute("SELECT * FROM state").fetchall(); db.close()
    c = cl.as_posix(); assert (cl / ".claude/CLAUDE.md").read_text(encoding="utf-8") == f"Read {c}/.claude/a.md, {c}/.claude/b.md; grüße"
    s = json.loads((cl / ".claude/settings.json").read_text(encoding="utf-8")); assert s["permissions"] == {"deny": ["WebFetch"]} and s["model"] == "cloud" and len(s["hooks"]["Stop"]) == 2, s
    assert s["hooks"]["Stop"][1]["hooks"][0]["command"] == f'"{Path(sys.executable).as_posix()}" "{c}/.claude/hooks/a.py"', s
    m = json.loads((cl / ".claude.json").read_text(encoding="utf-8"))["mcpServers"]; assert m["own"]["args"] == [f"{c}/.claude/s.py"] and "headers" not in m["net"] and "win" not in m
    assert (cl / ".claude/projects" / re.sub(r"\W", "-", c) / "memory/MEMORY.md").exists()
sys.path.insert(0, str(HERE.parent)); import cloud, calendar, time; at = calendar.timegm((2027, 1, 1, 23, 55, 0))
for text, mins, want in (("x PC seen 2027-01-01T23:55Z", 0, "ON"), ("PC seen 2027-01-01T23:55Z", 12, "ON"), ("PC seen 2027-01-01T23:55Z", 13, "OFF"), ("PC seen 2027-01-01T23:55Z", -3, "ON"), ("", 0, "not known"), (None, 0, "not known")): assert f"PC: {want}" in cloud.state(text, at + mins * 60), (text, mins)
from unittest import mock
with mock.patch.object(cloud, "servers", lambda: ({"o": {"command": cloud.OB, "args": ["--identity", "me", "mcp"]}, "p": {"command": "node", "args": ["--identity", "no"]}, "q": {"command": cloud.OB, "args": ["mcp", "--identity"]}, "n": {"url": "x"}}, [])): assert cloud.identities() == ["me"], cloud.identities()
with mock.patch.dict(os.environ): os.environ.pop("CLAUDE_CODE_REMOTE", None); r = run(Path(tempfile.gettempdir()), "check"); assert r.returncode and "for a cloud session" in r.stderr
with tempfile.TemporaryDirectory() as t:      # people without git, without gh, without a sign-in, without internet: a clear sentence, nothing sent, and nothing at all by itself before the first push
    cloud.HOME = Path(t); last = cloud.HOME / ".claude/cloud/last.txt"; cloud.auto(); assert not last.exists()
    def tried(which, rc, boom=None):
        with mock.patch.object(cloud.shutil, "which", lambda n: n if n in which else None), mock.patch.object(cloud, "sh", lambda *a, **k: (_ for _ in ()).throw(boom) if boom else subprocess.CompletedProcess(a, rc, "", "no")):
            try: cloud.push(); return "sent"
            except SystemExit as e: return str(e)
    assert "Git is not" in tried((), 0) and "gh is not there" in tried(("git",), 0) and "gh is not there" in tried(("git", "gh"), 1) and not (last.parent / "push.lock").exists()
    (last.parent / "push.lock").write_text(""); assert "Another push" in tried(("git", "gh"), 0); os.utime(last.parent / "push.lock", (1, 1)); assert "gh is not there" in tried(("git", "gh"), 1)
    (last.parent / "x").mkdir(); (last.parent / "x/setup.json").write_text('{"repo": "a/b"}')
    with mock.patch.object(cloud, "seen", lambda: None), mock.patch.object(cloud, "push", side_effect=SystemExit("no git")) as m: cloud.auto(); cloud.auto(); assert m.call_count == 1 and "NOT sent: no git" in last.read_text(encoding="utf-8")
    os.utime(last, (1, 1))
    with mock.patch.object(cloud, "seen", side_effect=subprocess.TimeoutExpired("gh", 300)): cloud.auto(); assert "NOT sent: TimeoutExpired" in last.read_text(encoding="utf-8")
p = HERE.parent.parent / "setup.py"
if p.exists(): src = HERE.read_text(encoding="utf-8"); u, h = re.search(r'OBSCURA = \("([^"]+)", "([0-9a-f]{64})"\)', src).groups(); assert f'"linux-x64": (("{u}", "{h}")' in p.read_text(encoding="utf-8"), "the browser of setup.py is another one"
print("ALL OK")
