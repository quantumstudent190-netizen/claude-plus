"""python test_wake_closed.py    a note reaches the chat that is open, and the listener left over from a closed Claude never takes it (2026-12-24: one of three chats stayed asleep after a switch)"""
import json, os, subprocess, sys, tempfile, time
from pathlib import Path
T = Path(tempfile.mkdtemp()); (T / ".claude/sessions").mkdir(parents=True); W = T / "sw/wake"; W.mkdir(parents=True)
ENV = {**os.environ, "USERPROFILE": str(T), "HOME": str(T), "CLAUDE_SWITCH_HOME": str(T / "sw")}; ENV.pop("CLAUDE_CODE_ENTRYPOINT", None); HOOK = str(Path(__file__).with_name("wake.py")); all_ = []
def claude(sid):
    p = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"]); all_.append(p); (T / f".claude/sessions/{p.pid}.json").write_text(json.dumps({"sessionId": sid, "pid": p.pid})); return p
def listen(sid):
    p = subprocess.Popen([sys.executable, HOOK], stdin=subprocess.PIPE, stderr=subprocess.PIPE, env=ENV); all_.append(p); p.stdin.write(json.dumps({"session_id": sid}).encode()); p.stdin.close(); return p
def end(p, most=9):
    try: return p.wait(most)
    except subprocess.TimeoutExpired: return "listens"
def note(sid): (W / f"{sid}.txt").write_text("go on " + sid, "utf-8")
try:
    a, b, c = claude("open"), claude("closed"), claude("again"); la, lb, lc = listen("open"), listen("closed"), listen("again"); late = listen("late"); time.sleep(3)
    b.kill(); b.wait(); c.kill(); c.wait(); claude("again")      # Claude closes; "again" is open anew, its new listener is not there yet
    for s in ("open", "closed", "again", "late"): note(s)
    assert end(la) == 2 and b"go on open" in la.stderr.read(), "the open chat was not woken"
    assert end(lb) == 0 and (W / "closed.txt").exists(), "the left-over listener took the note"
    assert end(lc) == 0 and (W / "again.txt").exists(), "the left-over listener took the note of the chat that is open again"
    new = listen("again"); assert end(new) == 2 and b"go on again" in new.stderr.read(), "the new listener did not get the note"
    claude("late"); assert end(late) == 2, "a chat known a moment later was not woken"
finally:
    for p in all_:
        if p.poll() is None: p.kill()
print("ok: notes reach open chats only")
