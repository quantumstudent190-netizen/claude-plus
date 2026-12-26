"""python test_full_log.py    real parts started through run.py in a temporary folder"""
import json, os, shutil, subprocess, sys, tempfile, time
from pathlib import Path
SRC = Path(__file__).resolve().parent.parent; T = Path(tempfile.mkdtemp()); [(T / d).mkdir(parents=True) for d in ("logger", "hooks", "plugin/hooks")]
shutil.copy2(SRC / "run.py", T); shutil.copy2(SRC / "logger/full_log.py", T / "logger"); sys.path.insert(0, str(T / "logger")); import full_log as L
P = {"quiet": "", "says": "print('hello token=abcd1234efgh')", "plain": "import json;print(json.dumps({'hookSpecificOutput':{'hookEventName':'PreToolUse','additionalContext':'note \\u00fc'}}))",
     "denies": "import json;print(json.dumps({'hookSpecificOutput':{'hookEventName':'PreToolUse','permissionDecision':'deny','permissionDecisionReason':'not this'}}))",
     "stops": "import sys;print('first the list',file=sys.stderr);sys.exit(2)", "breaks": "x = 1/0", "raw": "import sys;sys.stdout.reconfigure(encoding='utf-8');sys.stderr.buffer.write('go \\u00fc'.encode());sys.stderr.flush();sys.exit(2)",
     "blocks": "import json;print(json.dumps({'decision':'block','reason':'work left'}))", "hangs": "import time;time.sleep(60)", "away": "print('never')", "reads": "import json,sys;print(json.load(sys.stdin)['tool_name'])"}
for n, c in P.items(): (T / f"hooks/{n}.py").write_text(c, encoding="utf-8")
(T / "off.txt").write_text("away"); (T / "strict").write_text("")
def run(*names, **ev): return subprocess.run([sys.executable, str(T / "run.py"), *[f"hooks/{n}.py" for n in names]], input=json.dumps({"hook_event_name": "PreToolUse", "tool_name": "Bash", "session_id": "chat-1234", **ev}).encode(), capture_output=True)
def last(part): return [x for x in L.lines() if x["part"] == part][-1]


for part, what, text in [("quiet", "quiet", None), ("says", "spoke", "hello token=[hidden]"), ("plain", "spoke", "note ü"), ("denies", "stopped", "not this"), ("stops", "stopped", "first the list"), ("blocks", "stopped", "work left"), ("raw", "stopped", "go ü"), ("reads", "spoke", "Bash")]:
    r = run(part); x = last(part); assert (x["what"], x.get("text")) == (what, text), x; assert r.returncode == (2 if part in ("stops", "raw") else 0), r
    alone = subprocess.run([sys.executable, str(T / f"hooks/{part}.py")], input=b'{"tool_name": "Bash"}', capture_output=True, env={**os.environ, "PYTHONIOENCODING": "utf-8"}); assert (r.stdout, r.stderr) == (alone.stdout, alone.stderr), (part, r, alone)      # the log changes nothing
r = run("breaks"); x = last("breaks"); assert x["what"] == "failed" and "ZeroDivisionError" in x["text"] and r.returncode == 1 and b"ZeroDivisionError" in r.stderr
run("away"); assert last("away")["what"] == "off"; run("gone"); assert last("gone")["what"] == "missing"
r = run("plain", "breaks", "denies", "quiet"); assert b"not this" in r.stdout and [last(p)["what"] for p in ("plain", "breaks", "denies")] == ["spoke", "failed", "stopped"], r      # several in one go
p = subprocess.Popen([sys.executable, str(T / "run.py"), "hooks/hangs.py"], stdin=subprocess.PIPE); p.stdin.write(b"{}"); p.stdin.close(); end = time.time() + 60
while not [x for x in L.lines() if x["part"] == "hangs"] and time.time() < end: time.sleep(.1)      # on a busy PC a program takes its time to start
assert last("hangs")["what"] == "running"; p.kill(); p.wait()
now = time.time; L.time.time = lambda: now() + 90; assert last("hangs")["what"] == "cut off"
(T / "plugin/hooks/hooks.json").write_text(json.dumps({"hooks": {"PreToolUse": [{"hooks": [{"command": 'python "x/run.py" hooks/says.py hooks/forgotten.py'}]}, {"matcher": "Agent", "hooks": [{"command": "python x/run.py hooks/helper.py"}]}], "Stop": [{"hooks": [{"command": "python x/run.py hooks/end.py"}]}]}}))
assert L.never(L.lines()) == [("forgotten", "PreToolUse")], L.never(L.lines())                                    # its event took place, it left no line; the others had no reason to run
def show(*a): return subprocess.run([sys.executable, str(T / "logger/full_log.py"), *a], capture_output=True, text=True, encoding="utf-8").stdout
assert "away" in show("problems") and "forgotten (PreToolUse)" in show("problems") and "ZeroDivisionError" in show("problems") and "not this" in show("denies") and len(show("last", "3").splitlines()) == 3 and "stops" in show()
for s in ("sk-ant-REDACTED", "ghp_abcdefghijklmnopqrstuvwxyz0123456789", 'password: "hunter22x"', "Authorization: Bearer abcdefgh1234", "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.abc", "aB3" * 16): assert "[hidden]" in L.clean("x " + s) and s.split()[-1].strip('"') not in L.clean("x " + s), L.clean(s)
assert L.clean("Read C:/Users/me/project/src/components/header.tsx first") == "Read C:/Users/me/project/src/components/header.tsx first"
L.LIMIT = 2000; [L.write(part="p", id=str(i), what="quiet") for i in range(200)]; assert L.F.stat().st_size + L.F.with_suffix(".old.log").stat().st_size < 4400                                     # it stays small
(T / "strict").unlink(); L.LIMIT = 4 << 20                                                                                # friendly: the same parts, nothing is stopped
for part, why in (("denies", "not this"), ("stops", "first the list"), ("blocks", "work left")):
    r = run(part); h = json.loads(r.stdout)["hookSpecificOutput"]; assert r.returncode == 0 and not r.stderr and "permissionDecision" not in h and why in h["additionalContext"] and "HINT" in h["additionalContext"], r; assert last(part)["what"] == "stopped"
r = run("blocks", hook_event_name="Stop"); assert r.returncode == 0 and list(json.loads(r.stdout)) == ["systemMessage"], r
r = run("raw"); assert r.returncode == 0; (T / "hooks/wake.py").write_text(P["raw"], encoding="utf-8"); r = run("wake"); assert r.returncode == 2 and r.stderr.decode() == "go ü", r      # waking a chat is no refusal
r = run("plain", "denies", "stops"); h = json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"]; assert r.returncode == 0 and "note ü" in h and "not this" in h and "first the list" in h, r
(T / "hooks/changes.py").write_text("print('{\"hookSpecificOutput\": {\"hookEventName\": \"PreToolUse\", \"permissionDecision\": \"allow\", \"updatedInput\": {\"a\": 1}}}')"); assert json.loads(run("changes").stdout)["hookSpecificOutput"]["updatedInput"] == {"a": 1}
assert run("says").stdout.decode().strip() == "hello token=abcd1234efgh" and run("breaks").returncode == 1
(T / "off.txt").write_text("full_log"); n = len(L.lines()); run("quiet"); assert len(L.lines()) == n
(T / "watchdog").mkdir(); (T / "watchdog/watchdog.log").write_text("a\nlast word token=abcd1234efgh\n"); (T / "jobs").mkdir(); (T / "jobs/registry.json").write_text('{"a": {"started": "1"}, "b": {"started": "2"}, "c": {"started": "3"}}'); (T / "jobs/a.exit").write_text("0"); (T / "jobs/b.exit").write_text("3")
def state(name, *running): return next(x[1:] for x in L.beside(list(running)) if x[0] == name)
assert state("PC watchdog") == ("NOT RUNNING", "last word token=[hidden]") and state("PC watchdog", r"pythonw C:\x\watchdog\watchdog.py")[0] == "running"
(T / "watchdog/no").write_text(""); assert state("PC watchdog")[0] == "off"; assert [state("job " + j)[0] for j in "abc"] == ["done", "FAILED (3)", "not ended"]
print("ok")
