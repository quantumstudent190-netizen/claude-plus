"""python test_wake.py    the listener that wakes an idle chat, and the wake mark. Real processes, everything in a temporary folder."""
import json, os, subprocess, sys, tempfile, time
T = tempfile.mkdtemp(); H = os.path.dirname(os.path.abspath(__file__)); W = os.path.join(T, "sw"); os.makedirs(os.path.join(T, ".claude/sessions"))
env = {**os.environ, "USERPROFILE": T, "HOME": T, "CLAUDE_SWITCH_HOME": W, "CLAUDE_CODE_ENTRYPOINT": "claude-desktop", "CLAUDE_CODE_SESSION_ID": "s1"}
note = os.path.join(W, "wake", "s1.txt")


def listen(sid="s1", **more):
    p = subprocess.Popen([sys.executable, os.path.join(H, "wake.py")], stdin=subprocess.PIPE, stderr=subprocess.PIPE, env={**env, **more}); p.stdin.write(json.dumps({"session_id": sid}).encode()); p.stdin.close(); return p
def write(text, age=0):
    os.makedirs(os.path.dirname(note), exist_ok=True)
    with open(note, "w", encoding="utf-8") as f: f.write(text)
    os.utime(note, (time.time() - age,) * 2)
def until(true):
    """waits for it, however busy the PC is"""
    end = time.time() + 40
    while not true(): assert time.time() < end, "it never happened"; time.sleep(.1)
def ear(p, sid="s1"):
    f = os.path.join(W, "wake", sid + ".ear"); return os.path.exists(f) and open(f).read() == str(p.pid)
def mark(*a): return subprocess.run([sys.executable, os.path.join(H, "wakemark.py"), *a], env=env, capture_output=True, text=True)


write("go on ü"); p = listen(); assert p.wait(40) == 2 and p.stderr.read().decode("utf-8") == "go on ü" and not os.path.exists(note)          # it was closed: the note waits already
a = listen(); until(lambda: ear(a)); assert a.poll() is None; other = listen("s2"); until(lambda: ear(other, "s2")); b = listen(); assert a.wait(40) == 0                                   # one listener for each chat, the newest
write("now"); assert b.wait(40) == 2 and b.stderr.read() == b"now"; assert other.poll() is None; other.kill()                                      # idle for a while, then a note; not for another chat
write("stale", 90000); c = listen(); until(lambda: not os.path.exists(note)); time.sleep(1); assert c.poll() is None; c.kill()                                 # a note of two days ago wakes nobody
assert listen(CLAUDE_CODE_ENTRYPOINT="sdk-cli").wait(40) == 0                                                                                     # never a hidden run
f = os.path.join(W, "marks", "s1.txt")
assert mark("on").returncode == 0 and open(f).read() == "on"; assert mark("off").returncode == 0 and open(f).read() == "off"; assert mark().returncode and mark("maybe").returncode and open(f).read() == "off"
print("ok: an idle chat hears its note, once; the wake mark goes on and off")
