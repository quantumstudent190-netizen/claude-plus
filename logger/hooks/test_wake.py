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
for i, t in enumerate(("first ü", "second")): open(os.path.join(W, "wake", f"s1.{i}.own"), "w", encoding="utf-8").write(t); os.utime(os.path.join(W, "wake", f"s1.{i}.own"), (1, 1))      # messages never get too old, all come at once, those of another chat stay
open(os.path.join(W, "wake", "s12.0.own"), "w").write("not yours"); write("go on"); m = listen(); assert m.wait(40) == 2 and m.stderr.read().decode("utf-8") == "first ü\n\nsecond\n\ngo on"; assert [f for f in os.listdir(os.path.join(W, "wake")) if "own" in f] == ["s12.0.own"]
write("stale", 90000); c = listen(); until(lambda: not os.path.exists(note)); time.sleep(1); assert c.poll() is None; c.kill()                                 # a note of two days ago wakes nobody
assert listen(CLAUDE_CODE_ENTRYPOINT="sdk-cli").wait(40) == 0                                                                                     # never a hidden run
f = os.path.join(W, "marks", "s1.txt")
assert mark("on").returncode == 0 and open(f).read() == "on"; assert mark("off").returncode == 0 and open(f).read() == "off"; assert mark().returncode and mark("maybe").returncode and open(f).read() == "off"
# what runs shows no sign of life: Claude is woken. A sign, or Claude at work, or a chat that does not rest: not
import shutil, sqlite3
from concurrent.futures import ThreadPoolExecutor
D = os.path.join(T, "hooks"); shutil.copytree(H, D, ignore=shutil.ignore_patterns("*.db*", "__pycache__")); os.makedirs(os.path.join(T, "p"))
try: import psutil
except ImportError: psutil = None
def add(f, text="line"):
    with open(f, "a") as x: x.write(text + "\n")
def rest(sid, on):
    c = sqlite3.connect(os.path.join(D, "door.db"), timeout=30); c.execute("CREATE TABLE IF NOT EXISTS chat (sid TEXT PRIMARY KEY, at REAL, v TEXT)"); c.execute("INSERT OR REPLACE INTO chat VALUES (?,1,?)", (sid, json.dumps({"rest": on, "of": {"b1": "7"}}))); c.commit(); c.close()
class Case:
    """one chat that rests, with a limit of 6 seconds"""
    def __init__(self, sid, on=True):
        self.sid, self.chat, self.out, self.helper = sid, os.path.join(T, "p", sid + ".jsonl"), os.path.join(T, "claude", "x", sid, "tasks", "b1.output"), ("\\\\?\\" if os.name == "nt" else "") + os.path.join(T, "p", sid, "subagents", "w" * 200, "agent-a1.jsonl")      # over 259 letters: Windows hides it from a plain look
        for f in (self.out, self.helper): os.makedirs(os.path.dirname(f)); open(f, "w").close()
        add(self.chat, '{"type":"assistant"}'); rest(sid, on)
        with open(os.path.join(T, ".claude/sessions", sid + ".json"), "w") as f: json.dump({"sessionId": sid, "pid": os.getpid()}, f)
    def wait(self, tasks, during=lambda: None, secs=16):
        """its words, or None when it stayed silent that long"""
        p = subprocess.Popen([sys.executable, os.path.join(D, "wake.py")], stdin=subprocess.PIPE, stderr=subprocess.PIPE, env={**env, "TEMP": T, "TMP": T, "TMPDIR": T, "CLAUDEPLUS_STILL": "6", "CLAUDEPLUS_LOOK": "1"})
        p.stdin.write(json.dumps({"session_id": self.sid, "hook_event_name": "Stop", "transcript_path": self.chat, "background_tasks": tasks}).encode()); p.stdin.close(); until(lambda: ear(p, self.sid)); end = time.time() + secs
        while p.poll() is None and time.time() < end: during(); time.sleep(.3)
        if p.poll() is None: p.kill(); p.wait(); return None
        assert p.returncode == 2, p.returncode; return p.stderr.read().decode()
B = {"id": "b1", "type": "shell", "status": "running", "description": "bake", "command": "sleep 600"}; A = {"id": "a1", "type": "subagent"}
def hangs():
    c = Case("hangs"); next_ = lambda: json.load(open(os.path.join(W, "wake", "hangs.still")))["b1"][1]                    # how long the next alarm waits, as the listener wrote it: right on a busy PC too
    r = c.wait([B], secs=60); assert "b1 bake (goal 7)" in r and "no sign of life" in r, r; assert next_() == 12
    t = time.time(); r = c.wait([B], secs=60); assert r and time.time() - t >= 12 and next_() == 24, "the second alarm waits twice as long"      # it rests again on the same thing
    add(c.out); assert c.wait([B], secs=60) and next_() == 12, "new life since then: the first limit counts again"
def works(): c = Case("works"); assert c.wait([B], lambda: add(c.out)) is None
def nothing(): assert Case("nothing").wait([]) is None
def helper(): c = Case("helper"); assert c.wait([A], lambda: add(c.helper)) is None
def one_of_two(): c = Case("two"); assert "b1" in c.wait([B, A], lambda: add(c.helper), 60)
def late_line(): c = Case("late"); once = []; assert c.wait([B], lambda: once or (once.append(1), time.sleep(1), add(c.chat, '{"type":"assistant"}')), 60)      # Claude's own last words reach the chat file late: still told
def at_work(): c = Case("work"); assert c.wait([B], lambda: rest("work", False)) is None                                    # Claude is at work again
def no_rest(): assert Case("norest", False).wait([B]) is None
def ended(): c = Case("ended"); add(c.out, "x\n\n[exited with code 0]\n"); assert c.wait([B]) is None                       # over, though the chat still lists it
def only_said(): c = Case("said"); add(c.out, "[exited with code 0]\nand on\n"); assert c.wait([B], secs=60)
def odd_memory():
    c = Case("odd"); add(os.path.join(W, "wake", "odd.still"), '{"b1": 5}'); assert c.wait([B], secs=60)
def program(code):
    def f():
        if not psutil: return
        c = Case("busy" if "sum" in code else "idle")
        with open(c.out, "ab") as out: p = subprocess.Popen([sys.executable, "-c", code], stdout=out)      # as Claude Code starts it: its command line may say anything
        try: r = c.wait([{**B, "command": "bake it"}], secs=16 if "sum" in code else 60); assert (r is None) == ("sum" in code), (code, r)      # silent but at work; silent and idle
        finally: p.kill()
    return f
with ThreadPoolExecutor(5) as pool:
    for r in [pool.submit(f) for f in (hangs, works, nothing, helper, one_of_two, late_line, at_work, no_rest, odd_memory, ended, only_said)]: r.result()
def shell():
    """at work inside a shell that lets it go: Windows alone does not know it as the shell's child"""
    bash = next((x for x in (r"C:\Program Files\Git\bin\bash.exe", "/bin/bash") if os.path.exists(x)), None)
    if not psutil or not bash: return
    c = Case("shell")
    with open(c.out, "ab") as out: p = subprocess.Popen([bash, "-c", f"sleep 1; {'timeout 60 ' * (os.name == 'nt' or bool(shutil.which('timeout')))}'{sys.executable}' -c 'while True: sum(range(9999))'; echo"], stdout=out)
    try: assert c.wait([B], secs=16) is None
    finally: import family; [x.kill() for x in family.family(psutil.Process(p.pid))]
shell()
for f in (program("while True: sum(range(9999)) # bakery"), program("import time; time.sleep(600) # nothing")): f()
print("ok: what hangs wakes Claude, what works does not; an idle chat hears its note, once; the wake mark goes on and off")
