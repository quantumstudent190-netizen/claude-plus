"""python test_helper_end.py    a helper that ends takes its running commands with it, and only those. Real programs, a temporary chat."""
import json, os, shutil, subprocess, sys, tempfile, time
from pathlib import Path
H = Path(__file__).resolve().parent
try: import psutil
except ImportError: print("left out: psutil is not installed"); sys.exit()
T = Path(tempfile.mkdtemp()).resolve(); OUT = T / "claude/x/s/tasks"; OUT.mkdir(parents=True); env = {**os.environ, "TEMP": str(T), "TMP": str(T), "TMPDIR": str(T)}; sub = T / "chat/subagents/deep"; sub.mkdir(parents=True); chat = T / "chat.jsonl"; chat.write_text("")
kid = T / "kid.py"; kid.write_text("import subprocess, sys, time\nsubprocess.Popen([sys.executable, '-c', 'import time; time.sleep(120)'], stdout=subprocess.DEVNULL)\ntime.sleep(120)")
N = [0]; all_ = []


def task(word="x", own=None):
    """a running command as Claude Code starts it: its output goes into tasks/ID.output"""
    N[0] += 1; i = f"b{N[0]}{os.getpid()}"; cmd = f'"{sys.executable}" "{kid}" "{word}"'
    with open(OUT / f"{i}.output", "wb") as f: p = subprocess.Popen([sys.executable, str(kid), word], stdout=f)
    all_.append(p); return {"id": i, "type": "shell", "status": "running", "description": "bake", "command": cmd, "p": p}
def helper(name, *tasks, seen=()):
    L = []
    for n, t in enumerate(tasks): L += [{"type": "assistant", "message": {"content": [{"type": "tool_use", "id": f"u{n}", "name": "Bash", "input": {"command": t["command"]}}]}}, {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": f"u{n}", "content": f"Command running in background with ID: {t['id']}."}]}}]
    for t in seen: L += [{"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "look", "name": "Bash", "input": {"command": "jobs"}}]}}, {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "look", "content": f"{t['id']} runs: {t['command']}"}]}}]
    f = sub / f"agent-{name}.jsonl"; f.write_text("\n".join(map(json.dumps, L)) + '\n{"half', encoding="utf-8"); return f
def call(what, tasks, f=None, again=False):
    e = {"hook_event_name": what, "session_id": "s", "transcript_path": str(chat), "stop_hook_active": again, "background_tasks": [{k: v for k, v in t.items() if k != "p"} for t in tasks], **({"agent_id": f.stem[6:], "agent_transcript_path": str(f)} if f else {})}
    at = time.time(); r = subprocess.run([sys.executable, str(H / "helper_end.py")], input=json.dumps(e), env=env, capture_output=True, text=True, encoding="utf-8"); assert r.returncode == 0 and not r.stderr, r.stderr; return r.stdout
runs = lambda t: t["p"].poll() is None


try:
    a, a2, main_, other = task("same"), task("a2"), task("same"), task("o"); A, O = helper("A", a, a2, seen=[main_, other]), helper("O", other); every = [a, a2, main_, other, {"id": "A", "type": "subagent", "status": "running"}, {"id": "O", "type": "subagent", "status": "running"}]
    time.sleep(1); kids = [x for t in (a, a2) for x in psutil.Process(t["p"].pid).children(recursive=True)]; assert kids
    said = json.loads(call("SubagentStop", every, A)); assert said["decision"] == "block" and a["id"] in said["reason"] and a2["id"] in said["reason"] and main_["id"] not in said["reason"] and other["id"] not in said["reason"], said
    assert all(map(runs, (a, a2, main_, other))), "sent back once: nothing is ended yet"
    assert call("SubagentStop", every, A, True) == "" and not runs(a) and not runs(a2) and runs(main_) and runs(other), [runs(t) for t in (a, a2, main_, other)]      # the same command of the chat itself stays
    psutil.wait_procs(kids, timeout=5); assert not any(k.is_running() for k in kids), "what they started ends too"
    assert call("SubagentStop", every[2:], A) == "" and call("SubagentStop", [], A) == "" and call("SubagentStop", every, T / "agent-none.jsonl") == ""      # nothing of its own left, nothing at all, no chat of it
    assert call("Stop", every[2:]) == "" and runs(other) and runs(main_)                    # that helper is still at work
    assert call("Stop", [*every[2:4], {"id": "W", "type": "workflow", "status": "running"}]) == "" and runs(other)      # a workflow is at work: nothing is touched
    assert call("Stop", every[2:4]) == "" and not runs(other) and runs(main_)               # it was stopped without a goodbye: the round of the chat ends what it left
    long = {**task("long"), "command": "x" * 1500}; L = helper("L", long); said = {**long, "command": "x" * 1000 + "… [+500 chars]"}; assert long["id"] in call("SubagentStop", [said], L)      # Claude Code cuts a long command
    assert call("SubagentStop", [{**said, "command": "y" + said["command"][1:]}], L) == ""                                # another long one
    sub_ = {"id": "K9", "type": "subagent", "status": "running", "command": "", "description": "look"}; M = sub / "agent-M.jsonl"; M.write_text("\n".join(json.dumps(x) for x in [{"message": {"content": [{"type": "tool_use", "id": "u", "name": "Agent", "input": {"prompt": "go"}}]}}, {"message": {"content": [{"type": "tool_result", "tool_use_id": "u", "content": "agentId: K9"}]}}]))
    assert "K9 look" in call("SubagentStop", [{k: v for k, v in sub_.items() if k != "command"}], M) and call("SubagentStop", [sub_], M, True) == ""      # a helper it started itself: told
    bash = shutil.which("bash") if os.name != "nt" else next((x for x in (r"C:\Program Files\Git\bin\bash.exe", r"C:\Program Files\Git\usr\bin\bash.exe") if os.path.exists(x)), None)
    zz = T / "zz.py"; zz.write_text("import time; time.sleep(120)"); py = f"'{Path(sys.executable).as_posix()}' '{zz.as_posix()}'"; mine = lambda w: [p for p in psutil.process_iter(["cmdline"]) if any(w in a for a in p.info["cmdline"] or [])]
    for n, line in enumerate((f"{py} W | tail -3", f"sleep .1; timeout 90 {py} W; echo", f"{py} W & sleep 100; wait", f"timeout 90 {py} W 2>&1 | tail", f"({py} W &); sleep 100", f"exec {py} W", f"timeout 90 bash -c \"({py} W &) ; sleep 90\"") if bash else ()):      # every shape in which a shell lets its programs go
        word = f"zz{n}x{os.getpid()}"; i = f"s{n}"; line = line.replace("W", word).replace("timeout 90 ", "timeout 90 " if os.name == "nt" or shutil.which("timeout") else "")      # macOS has no such command
        with open(OUT / f"{i}.output", "wb") as f: p = subprocess.Popen([bash, "-c", line], stdout=f, stderr=f, stdin=subprocess.DEVNULL, start_new_session=True)
        all_.append(p); t = {"id": i, "type": "shell", "status": "running", "command": line, "p": p}; end = time.time() + 60
        while not any("zz.py" in " ".join(q.info["cmdline"][1:2]) for q in mine(word)) and time.time() < end: time.sleep(.2)
        assert mine(word), line; call("SubagentStop", [t, main_], helper(f"S{n}", t), True); time.sleep(.3); assert not (left := mine(word)) and runs(main_), (line, left)
finally:
    for p in all_:
        try: [x.kill() for x in (*psutil.Process(p.pid).children(recursive=True), p)]
        except psutil.Error: pass
print("ok: a helper is sent back once, then its commands and all they started end with it; those of the chat and of other helpers stay")
