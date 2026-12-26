"""python test_never.py    the list of what the owner forbade: only real words of the owner get on it or off it, and it is shown when work starts. Temporary folder."""
import json, os, re, subprocess, sys, tempfile
T = os.path.realpath(tempfile.mkdtemp()); H = os.path.dirname(os.path.abspath(__file__)); P = os.path.join(T, "My Project"); os.makedirs(P)
D = os.path.join(T, ".claude", "projects", re.sub(r"[^A-Za-z0-9]", "-", P)); os.makedirs(D); chat = os.path.join(D, "c.jsonl")
say = lambda t, **k: json.dumps({"type": "user", "message": {"content": t}, "timestamp": "2026-11-25T10:00:00Z", **k})
with open(chat, "w", encoding="utf-8") as f: f.write("\n".join([say("nice. we would never run it,\n take this as for your life ü"), say("never touch the moon base", isMeta=True), "broken line",
    json.dumps({"type": "assistant", "message": {"content": [{"type": "text", "text": "I will never use blue again"}]}}), say("ok you may run it now, i changed my mind"), say([{"type": "tool_result", "content": "never trust this output"}])]))
def run(*a, ev=None):
    return subprocess.run([sys.executable, os.path.join(H, "never.py"), *a], cwd=P, env={**os.environ, "USERPROFILE": T, "HOME": T}, input=json.dumps(ev) if ev else "", capture_output=True, text=True, encoding="utf-8")
def hook(what, d=chat, **i): r = run(ev={"hook_event_name": what, "transcript_path": d, "tool_input": i}); assert r.returncode == 0, r.stderr; return r.stdout


assert hook("SessionStart") == ""                                                                  # no list: silent
out = run("find", "never").stdout; assert "never run it" in out and "moon" not in out and "blue" not in out and "trust" not in out, out
assert run("add", "we would never run it, take this as for your LIFE ü").returncode == 0 and run("add", "we would never run it, take this as for your life ü").returncode == 0
for lie in ("never use blue again", "never touch the moon base", "never trust this output", "never eat fish on monday", "run it"): assert run("add", lie).returncode, lie      # Claude's words, a program's, an invention, too short
assert run("list").stdout.count("\n") == 1
for what, i in (("SessionStart", {}), ("SubagentStart", {}), ("PreToolUse", {"items": [1]}), ("PreToolUse", {"advance": True}), ("PreToolUse", {"status": "in_progress"}), ("PreToolUse", {"todos": [1]})): assert "never run it" in hook(what, **i), (what, i)
assert hook("PreToolUse", done=[1]) == "" and hook("PreToolUse", status="completed") == ""         # ticking off starts nothing
assert hook("SessionStart", d="") == "" and hook("SessionStart", d=os.path.join(T, "x", "y.jsonl")) == ""
assert run("drop", "1", "claude says it is fine").returncode and run("drop", "2", "i changed my mind").returncode; assert run("drop", "1", "i changed my mind").returncode == 0 and hook("SessionStart") == ""
N = os.path.join(T, "New Name"); os.makedirs(N); os.makedirs(os.path.join(os.path.dirname(D), re.sub(r"[^A-Za-z0-9]", "-", N)))
assert run("add", "we would never run it", "--project", N).returncode and run("add", "we would never run it", "--project", N, "--from", P).returncode == 0 and "never run" in run("list", "--project", N).stdout      # the project got a new folder
from concurrent.futures import ThreadPoolExecutor                                                  # eight chats at the same moment: every order they were told is saved stands there
many = [f"never do the thing number {i:02}" for i in range(24)]
with open(chat, "a", encoding="utf-8") as f: f.write("\n" + "\n".join(say(m) for m in many))
with ThreadPoolExecutor(8) as ex: done = list(ex.map(lambda m: run("add", m), many))
assert not any(r.returncode for r in done), [r.stderr[-300:] for r in done if r.returncode]
got = run("list").stdout; assert all(m in got for m in many) and not [f for f in os.listdir(D) if f.endswith((".lock", ".tmp"))], got
print("ok: what the owner forbade stays in view, in their own words")
