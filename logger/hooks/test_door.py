"""The door: every rule on its own, then 4,000 random chats against the rules, then eight calls at the same moment."""
import json, os, random, shutil, sqlite3, subprocess, sys, tempfile
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import door as d
T = Path(tempfile.mkdtemp()); d.STORE, d.NOTEBOOK, d.FOLDERS = str(T / "door.db"), str(T / "no.db"), (str(T / "skills"),)
ALL = ("planmode",) + d.HABITS
for n in ALL: (T / "skills" / n).mkdir(parents=True); (T / "skills" / n / "SKILL.md").write_text("x")
ev = lambda what, sid="a", **k: d.on({"hook_event_name": what, "session_id": sid, **k})
use = lambda tool="Bash", sid="a", command="ls", **k: ev("PreToolUse", sid, tool_name=tool, tool_input={"command": command}, **k)
done = lambda n, sid="a": ev("PostToolUse", sid, tool_name="Skill", tool_input={"skill": n})
reply = lambda names, yes=(): f'python "{d.ME}" ' + " ".join(f"{n}={'yes' if n in yes else 'no'}" for n in names)
no = lambda r: bool(r) and r.get("do") == "deny"
# a fault of the door stops nothing and is written down
(T / "x").mkdir(); shutil.copy(d.__file__, T / "x/door.py"); r = subprocess.run([sys.executable, str(T / "x/door.py")], input="no json", capture_output=True, text=True); assert (r.returncode, r.stdout, r.stderr) == (0, "", "") and "JSONDecodeError" in (T / "x/door.err").read_text()
# nobody asked: planned runs, notices, helpers
assert use() is None and ev("Stop") is None and ev("SessionStart", source="compact") is None
for p in d.AUTO: assert ev("UserPromptSubmit", prompt=p + " x") is None and use() is None
r = ev("UserPromptSubmit", prompt="build it"); assert all(n + "=yes|no" in r["text"] for n in ALL) and len(r["text"]) < 1100 and d.TIPS[0] in r["text"], r
assert use(agent_id="h") is None and no(use()) and use("Read") is None and use("Skill") is None
# only one full, exact answer opens
for bad in ("", "echo planmode=no", reply(ALL[1:]), reply(ALL) + " planmode=no", reply(ALL) + "; rm x", reply(ALL) + "\nls", reply(ALL).replace("planmode=no", "planmode=maybe"), reply(ALL).replace(d.ME, "/tmp/door.py"), reply(ALL).replace(d.ME, d.ME.replace("/hooks/", "/&touch${IFS}x&/../hooks/")), reply(ALL).replace(d.ME, d.ME.replace("/hooks/", "/$(touch${IFS}x)/../hooks/")), reply(ALL).replace(f'"{d.ME}"', d.ME.replace("/hooks/", "/&touch${IFS}x&/../hooks/")), reply(ALL) + " & rm x", reply(ALL) + " `rm x`", reply(ALL) + " $(rm x)", reply(ALL) + " > f", reply(ALL) + " x=no"): assert no(use(command=bad)), bad
assert use(command=reply(ALL[::-1], {"planmode"}))["do"] == "allow" and no(use()); done("other"); assert no(use()); done("claude-plus:planmode"); assert use() is None
# a skill that was opened but could not load never locks the chat, and it does not count as loaded
ev("UserPromptSubmit", prompt="odd"); use(command=reply(ALL, {"planmode"})); assert no(use()); ev("PreToolUse", tool_name="Skill", tool_input={"skill": "claude-plus:planmode"}); assert use() is None
with d.Chat("a") as c: assert "planmode" not in c.v["loaded"]
# all no: free at once; a slash command counts; the next message asks for planmode again, not for loaded habits
ev("UserPromptSubmit", prompt="and this"); assert use(command=reply(ALL))["do"] == "allow" and use() is None
ev("UserPromptSubmit", prompt="/planmode it"); use(command=reply(ALL, {"planmode", "laziness"})); assert no(use()); done("laziness"); assert use() is None
r = ev("UserPromptSubmit", prompt="go on"); assert "planmode=" in r["text"] and "laziness=" in r["text"] and d.NONE in r["text"]; use(command=reply(ALL, {"laziness"})); assert use() is None      # loaded once is enough
ev("UserPromptSubmit", prompt="more"); use(command=reply(ALL, {"planmode"})); assert no(use()); done("planmode")
# every 12th action, and after a tidy-up
ev("UserPromptSubmit", "b", prompt="x"); use(sid="b", command=reply(ALL)); got = [bool(use(sid="b")) for _ in range(d.EVERY)]; assert got == [False] * (d.EVERY - 1) + [True] and no(use(sid="b"))
use(sid="b", command=reply(d.HABITS, d.HABITS))
for n in d.HABITS: done(n, "b")
got = [use(sid="b") for _ in range(d.EVERY)]; assert got[-1]["do"] is None and "door" in got[-1]["say"] and no(use(sid="b"))
r = ev("SessionStart", "b", source="compact")["text"]; assert "laziness=yes|no" in r and any(t in r for t in d.TIPS) and no(use(sid="b")) and ev("SessionStart", "b", source="resume") is None
# end of a round: once, and not when the status was shown
import wakemark; marks = []; wakemark.wake = lambda sid, how: marks.append((sid, how))
ev("UserPromptSubmit", "c", prompt="x"); assert ev("Stop", "c") is None                                       # a plain answer: no step was done
use(sid="c", command=reply(ALL)); assert use("Read", "c") is None and ev("Stop", "c") is None                    # only looked: the same
use(sid="c"); assert "stop" in ev("Stop", "c") and ev("Stop", "c") is None                                      # asked once for the same work
use(sid="c"); assert ev("Stop", "c", stop_hook_active=True) is None and not marks
ev("Stop", "c", background_tasks=[{"id": 1}], session_crons=[]); ev("Stop", "c", background_tasks=[]); assert not marks      # still waiting, or not told: the chat stays marked
ev("Stop", "c", background_tasks=[], session_crons=[]); assert marks == [("c", "off")]
F = T / "shop-status.html"
for t, i in (("SendUserFile", {"files": [str(F)]}), ("mcp__visualize__show_widget", {"title": "shop_status"})): use(sid="c"); F.write_text("x"); os.utime(F, (d.time.time() + 2,) * 2); ev("PostToolUse", "c", tool_name=t, tool_input=i); assert ev("Stop", "c") is None; use(sid="c"); assert "stop" in ev("Stop", "c")
os.utime(F, (d.time.time() - 60,) * 2)
for f in ("notes.html", str(F), "C:/nothing/fake-status.html"): ev("PostToolUse", "c", tool_name="SendUserFile", tool_input={"files": [f]}); use(sid="c"); assert "stop" in ev("Stop", "c"), f      # another file, an old one, none
# a skill that is not installed is not asked for
(T / "skills/second-check/SKILL.md").unlink(); assert "second-check" not in ev("UserPromptSubmit", "c", prompt="x")["text"]; (T / "skills/second-check/SKILL.md").write_text("x")
# the current goal is shown
c = sqlite3.connect(d.NOTEBOOK); c.execute("CREATE TABLE goals (id INTEGER, words TEXT, meaning TEXT, session TEXT, done REAL)"); c.execute("CREATE TABLE state (kind TEXT, key TEXT, value TEXT, at REAL)")
c.executemany("INSERT INTO goals VALUES (?,?,?,?,?)", [(1, "w", "old", "c", 5), (2, "w", "paint the shed", "c", None), (3, "w", "later", "c", None), (20, "w", "x", "z", None)])
c.executemany("INSERT INTO state VALUES ('todo',?,'',1)", [("goal 20/no",), ("goal 2/brush",)]); c.commit(); c.close()
r = ev("UserPromptSubmit", "c", prompt="x"); assert "Current goal 2: paint the shed Step: brush." in r["text"] and "on-goal=yes|no" in r["text"] and d.NONE not in r["text"] and d.goal("nobody") == ""
assert no(use(sid="c", command=reply(ALL))) and d.BACK in use(sid="c", command=reply(ALL + ("on-goal",)))["say"] and use(sid="c") is None      # not on the goal: told, never locked
ev("UserPromptSubmit", "c", prompt="x"); assert not use(sid="c", command=reply(ALL + ("on-goal",), {"on-goal"}))["say"] and use(sid="c") is None
n = len(marks); ev("Stop", "c", background_tasks=[], session_crons=[]); assert len(marks) == n      # a goal is open: it stays marked
# random chats against the rules, kept in memory
R = random.Random(1); calls = 0; d.goal = lambda sid: ""; d.there = list
for run in range(4000):
    v, loaded, owed = d.new(), set(), set(); d.ask(v, ALL, "", ""); asked = list(v["ask"])
    for _ in range(R.randint(1, 60)):
        calls += 1; k = R.random()
        if k < .25 and asked:
            yes = {n for n in asked if R.random() < .4}; r = d.before(v, "r", "Bash", {"command": reply(asked, yes)}); assert r[0] == "allow"; owed, asked = yes - loaded, []; assert set(v["owed"]) == owed
        elif k < .5: n = R.choice(ALL); loaded.add(n); owed.discard(n); v["loaded"] = sorted(loaded); v["owed"] = [x for x in v["owed"] if x != n]
        else: look = R.random() < .3; r = d.before(v, "r", "Read" if look else "Edit", {}); assert (r[0] == "deny") == (not look and bool(asked or owed)), (r, asked, owed); asked = list(v["ask"])
# eight at once: none lost, and the real program answers in the form the app reads
d.there = lambda names: [n for n in names if (T / "skills" / n / "SKILL.md").is_file()]
ev("UserPromptSubmit", "e", prompt="x"); use(sid="e", command=reply(ALL))
code = f"import sys; sys.path.insert(0,{str(Path(d.__file__).parent)!r}); import door as d; d.STORE,d.NOTEBOOK,d.FOLDERS={d.STORE!r},{str(T / 'no2.db')!r},({str(T / 'skills')!r},); sys.argv=['door']; d.main()"
def run(e): return subprocess.Popen([sys.executable, "-c", code], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf8"), json.dumps({"session_id": "e", **e})
E = {"hook_event_name": "PreToolUse", "tool_name": "Edit", "tool_input": {}}; ps = [run(E) for _ in range(8)]
for p, i in ps: p.stdin.write(i); p.stdin.close()
for p, _ in ps: assert p.wait(30) == 0 and not p.stderr.read()
with d.Chat("e") as c: assert c.v["n"] == 8, c.v
said = lambda e: (lambda p: p[0].communicate(p[1])[0])(run(e))
assert "door" in said({"hook_event_name": "UserPromptSubmit", "prompt": "x"}) and json.loads(said(E))["hookSpecificOutput"]["permissionDecision"] == "deny"
assert json.loads(said({"hook_event_name": "Stop"}))["decision"] == "block"
shutil.rmtree(T, ignore_errors=True)
print(f"ok: every rule of the door, {calls} steps in 4000 random chats, 8 calls at once")
