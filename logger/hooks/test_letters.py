"""python test_letters.py    every letter of the world passes through the hooks unharmed, also when Windows starts them with its old alphabet. A copy in a temporary folder."""
import json, os, shutil, sqlite3, subprocess, sys, tempfile
T = os.path.realpath(tempfile.mkdtemp()); H = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(T, "claude-plus")
for d in ("hooks", "logger"): shutil.copytree(os.path.join(os.path.dirname(H), d), os.path.join(R, d), ignore=shutil.ignore_patterns("*.db*", "__pycache__"))
W = "“quoted” → ✅ 检查 é Łódź"
os.makedirs(os.path.join(T, ".claude", "claude-plus"))
with open(os.path.join(T, ".claude", "claude-plus", "rules.md"), "w", encoding="utf-8") as f: f.write(W)
with open(os.path.join(R, "hooks", "places.py"), "a", encoding="utf-8") as f: f.write("\ndef idle_minutes(): return 99\n")      # nobody at the keyboard
DB = os.path.join(T, "n.db"); env = {k: v for k, v in os.environ.items() if k not in ("PYTHONUTF8", "PYTHONIOENCODING")} | {"USERPROFILE": T, "HOME": T, "LOGGER_DB": DB, "PYTHONIOENCODING": "cp1252"}
def hook(name, **ev):
    r = subprocess.run([sys.executable, os.path.join(R, "hooks", name.split()[0]), *name.split()[1:]], env=env, input=json.dumps({"session_id": "t", "cwd": T, **ev}, ensure_ascii=False).encode(), capture_output=True)
    assert r.returncode == 0, (name, r.stderr.decode(errors="replace")); return r.stdout.decode("utf-8")


for source in ("startup", "resume", "compact", "clear"): assert W in hook("after_compact.py theirs", source=source, hook_event_name="SessionStart"), source
hook("log_calls.py", tool_name="Bash", tool_input={"command": f"echo {W}"}, hook_event_name="PostToolUse")
c = sqlite3.connect(DB); assert [x for x, in c.execute("SELECT summary FROM calls")] == [f"echo {W}"]; c.close()
got = json.loads(hook("afk_answer.py", tool_name="AskUserQuestion", tool_input={"questions": [{"question": W, "options": [{"label": W}]}]}, hook_event_name="PreToolUse"))
assert f"{W} -> {W}" in got["hookSpecificOutput"]["permissionDecisionReason"], got
shutil.rmtree(T, ignore_errors=True)
print("ok: every letter passes through the hooks unharmed")
