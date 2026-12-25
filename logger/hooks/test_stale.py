"""python test_stale.py    forgotten background tasks, with real programs of made-up chats in a home of their own"""
import json, os, shutil, subprocess, sys, tempfile, time
from pathlib import Path
try: import psutil
except ImportError: print("ok (skipped: no psutil)"); sys.exit()
T = Path(tempfile.mkdtemp()) / ("a-long-folder-name-" * 5); T.mkdir();      # a Mac has such long paths: two programs must not look the same
shutil.copy(Path(__file__).parent / "stale.py", T); (T / "u/.claude/sessions").mkdir(parents=True); os.environ["USERPROFILE"] = os.environ["HOME"] = str(T / "u"); sys.path.insert(0, str(T)); import stale
me = os.getpid(); (T / "u/.claude/sessions/a.json").write_text(json.dumps({"sessionId": "open-1", "pid": me})); runs = []
def start(sid, code, name="x.py"):
    """a program whose starter has ended, as with a detached command"""
    f = T / name; f.write_text(code); out = subprocess.run([sys.executable, "-c", f"import subprocess,sys; print(subprocess.Popen([sys.executable, {str(f)!r}], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL).pid)"], capture_output=True, text=True, env={**os.environ, "CLAUDE_CODE_SESSION_ID": sid}); runs.append(int(out.stdout)); return runs[-1]
try:
    waits, works, gone, serve = start("open-1", "import time; time.sleep(900)", "quiet.py"), start("open-1", "import time; t = time.time()\nwhile time.time() - t < 900: sum(range(9999))", "works.py"), start("closed-1", "import time; t = time.time()\nwhile time.time() - t < 900: sum(range(9999))", "gone.py"), start("open-1", "import time; time.sleep(900)", "server.py")
    time.sleep(2); now = time.time(); mine = lambda out: {next((n for n, p in (("waits", waits), ("works", works), ("gone", gone), ("serve", serve)) if key.startswith(f"{p}:")), None): (sid, text) for sid, key, text in out if sid in ("open-1", "closed-1")}
    stays = lambda what: "server" in what
    assert not mine(stale.look(stays, now, True)), "a young task is not stale"
    first = mine(stale.look(stays, now + 1000, True)); assert set(first) == {"gone"}, first                       # seen for the first time as a task of this age: how quiet it is shows at the next look
    cpu = lambda p: sum(psutil.Process(p).cpu_times()[:2]); start_cpu = cpu(works)
    for _ in range(120):                                    # a busy PC gives it little: 2.5 seconds of real work, however long that takes
        if cpu(works) - start_cpu > 2.5: break
        time.sleep(.25)
    assert stale.look(stays, now + 1010) == [], "it looks once in five minutes"
    second = mine(stale.look(stays, now + 1700, True)); assert set(second) == {"waits"}, second; assert second["waits"][0] == "open-1" and str(waits) in second["waits"][1] and "done nothing" in second["waits"][1], second
    assert not mine(stale.look(stays, now + 1800, True)), "told twice"
    late = mine(stale.look(stays, now + 12000, True)); assert set(late) <= {"serve", "works"} and "serve" in late, late       # after three hours a server is named too
    J = lambda what, **k: {"sid": "open-1", "what": what, "start": now - 3600, "cpu": 0, "seen": now - 3000, "left": True, "pid": 1, **k}; real = stale.found          # 2026-12-24: 9 messages about jobs that wait on purpose
    log = T / "jobs/long.log"; log.parent.mkdir(); log.write_text("x"); told = lambda t: (setattr(stale, "found", lambda old, n: {f"k{time.time()}": t}), len(stale.look(stays, now, True)))[1]
    assert told(J("python get.py")) == 1 and told(J("python get2x.py", waits=True)) == 0 and told(J("python late.py", waits=True, seen=now - 12000)) == 1 and told(J(f"python {T.as_posix()}/jobs/jobs.py _wrap long")) == 0, "a job that waits, or still writes to its log, is not forgotten"
    os.utime(log, (now - 3000, now - 3000)); assert told(J(f"python {T.as_posix()}/jobs/jobs.py _wrap long")) == 1; stale.found = real
    assert stale.WAITS.search("until jobs.py done x; do sleep 15; done") and stale.WAITS.search("kaggle_run.py wait NAME") and not stale.WAITS.search("python train.py --epochs 9")
    assert all(psutil.pid_exists(p) for p in runs), "it must stop nothing"
    d = T / "u/.claude/projects/p/open-1/subagents"; d.mkdir(parents=True); row = lambda t, c: json.dumps({"type": t, "message": {"content": c}}) + "\n"
    (d / "agent-stuck.jsonl").write_text(row("assistant", [{"type": "tool_use"}])); (d / "agent-done.jsonl").write_text(row("user", [{"type": "tool_result"}]) + row("assistant", [{"type": "text"}])); os.utime(T / "u/.claude/sessions/a.json")
    got = [a for s, a, q in stale.helpers(time.time() + 1200)]; assert got == ["stuck"], got
finally:
    for p in runs:
        try: psutil.Process(p).kill()
        except psutil.Error: pass
    shutil.rmtree(T.parent, ignore_errors=True)
print("ok")
