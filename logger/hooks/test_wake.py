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
# what runs shows no sign of life: Claude is woken. A sign, or Claude at work, or a chat that does not rest: not
import shutil, sqlite3
D = os.path.join(T, "hooks"); shutil.copytree(H, D, ignore=shutil.ignore_patterns("*.db*", "__pycache__")); chat = os.path.join(T, "p", "s3.jsonl"); os.makedirs(os.path.dirname(chat))
def rest(on):
    c = sqlite3.connect(os.path.join(D, "door.db")); c.execute("CREATE TABLE IF NOT EXISTS chat (sid TEXT PRIMARY KEY, at REAL, v TEXT)"); c.execute("INSERT OR REPLACE INTO chat VALUES ('s3',1,?)", (json.dumps({"rest": on, "of": {"b1": "7"}}),)); c.commit(); c.close()
def wait(tasks, during=lambda p: None, secs=14):
    """the listener with a limit of 6 seconds: its words, or None when it stayed silent"""
    with open(chat, "w") as f: f.write('{"type":"assistant"}\n')
    with open(os.path.join(T, ".claude/sessions/1.json"), "w") as f: json.dump({"sessionId": "s3", "pid": os.getpid()}, f)
    p = subprocess.Popen([sys.executable, os.path.join(D, "wake.py")], stdin=subprocess.PIPE, stderr=subprocess.PIPE, env={**env, "TEMP": T, "TMP": T, "TMPDIR": T, "CLAUDEPLUS_STILL": "6", "CLAUDEPLUS_LOOK": "1"}); p.stdin.write(json.dumps({"session_id": "s3", "hook_event_name": "Stop", "transcript_path": chat, "background_tasks": tasks}).encode()); p.stdin.close(); end = time.time() + secs
    while p.poll() is None and time.time() < end: during(p); time.sleep(.3)
    if p.poll() is None: p.kill(); p.wait(); return None
    assert p.returncode == 2; return p.stderr.read().decode()
out = os.path.join(T, "claude", "x", "s3", "tasks", "b1.output"); os.makedirs(os.path.dirname(out)); open(out, "w").close(); helper = os.path.join(T, "p", "s3", "subagents", "agent-a1.jsonl"); os.makedirs(os.path.dirname(helper)); open(helper, "w").close()
def add(f):
    with open(f, "a") as x: x.write("line\n")
B = [{"id": "b1", "type": "shell", "status": "running", "description": "bake", "command": "sleep 600"}]; rest(True)
r = wait(B, secs=40); assert "b1 bake (goal 7)" in r and "no sign of life" in r, r
assert wait([]) is None and wait([{"id": "a1", "type": "subagent"}], lambda p: add(helper)) is None and wait(B, lambda p: add(out)) is None      # nothing runs; a helper writes; a command writes
assert "b1" in wait(B + [{"id": "a1", "type": "subagent"}], lambda p: add(helper), 40)                    # one works, the other hangs
assert wait(B, lambda p: os.path.getsize(chat) < 40 and add(chat) or open(chat, "a").write('{"type":"user"}')) is None                         # Claude is at work again
rest(False); assert wait(B) is None; rest(True)
try: import psutil
except ImportError: psutil = None
if psutil:
    busy = subprocess.Popen([sys.executable, "-c", "while True: sum(range(9999)) # bakery"]); idle_ = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(600) # nothing"])
    try: assert wait([{**B[0], "command": "while True: sum(range(9999)) # bakery"}]) is None and "b1" in wait([{**B[0], "command": "import time; time.sleep(600) # nothing"}], secs=40)      # silent but at work; silent and idle
    finally: busy.kill(); idle_.kill()
print("ok: what hangs wakes Claude, what works does not; an idle chat hears its note, once; the wake mark goes on and off")
