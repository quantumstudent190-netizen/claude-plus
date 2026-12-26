"""The door: every rule on its own, then 4,000 random chats against the rules, then eight calls at the same moment."""
import json, os, random, shutil, sqlite3, subprocess, sys, tempfile
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import door as d
T = Path(tempfile.mkdtemp()); d.STORE, d.NOTEBOOK, d.FOLDERS, d.QUIET = str(T / "door.db"), str(T / "no.db"), (str(T / "skills"),), str(T / "quiet")
ALL = d.START + ("tasks-true",); MORE = ("new-goal", "tasks-true")
for n in ALL + d.END: (T / "skills" / n).mkdir(parents=True); (T / "skills" / n / "SKILL.md").write_text("x")
def ev(what, sid="a", word="yes", **k):
    if what == "UserPromptSubmit" and word: os.makedirs(d.QUIET, exist_ok=True); (T / "quiet" / (sid.replace("/", "") + ".goal")).write_text(word)      # what the small model said: work, if nothing else is written here
    return d.on({"hook_event_name": what, "session_id": sid, **k})
use = lambda tool="Bash", sid="a", command="ls", **k: ev("PreToolUse", sid, tool_name=tool, tool_input={"command": command}, **k)
done = lambda n, sid="a": ev("PostToolUse", sid, tool_name="Skill", tool_input={"skill": n})
reply = lambda names, yes=(): f'python "{d.ME}" ' + " ".join(f"{n}={'yes' if n in yes else 'no'}" for n in names)
open_q = lambda sid: (lambda c: (c.__enter__(), list(c.v["ask"]), c.__exit__(None))[1])(d.Chat(sid))
no = lambda r: bool(r) and r.get("do") == "deny"
# a fault of the door stops nothing and is written down
(T / "x").mkdir(); shutil.copy(d.__file__, T / "x/door.py"); r = subprocess.run([sys.executable, str(T / "x/door.py")], input="no json", capture_output=True, text=True); assert (r.returncode, r.stdout, r.stderr) == (0, "", "") and "JSONDecodeError" in (T / "x/door.err").read_text()
# nobody asked: planned runs, notices, helpers
assert use() is None and ev("Stop") is None and ev("SessionStart", source="compact") is None
note = "<system-reminder>\nLinked chats <b>\n</system-reminder>\n"
assert d.said(note * 2 + " hi <system-reminder>x</system-reminder>") == "hi <system-reminder>x</system-reminder>" and d.said("hi") == "hi" and not any(map(d.said, ("", None, note, note * 2, "<system-reminder> cut off", note + "<task-notification>x")))
assert "laziness=" in ev("UserPromptSubmit", "first", prompt=note * 2 + "build it")["text"]      # the first message of a new chat
for p in [x + " x" for x in d.AUTO] + [note, note + d.AUTO[0]]: assert ev("UserPromptSubmit", prompt=p) is None and use() is None
r = ev("UserPromptSubmit", prompt="build it"); assert all(n + "=yes|no" in r["text"] for n in ALL) and len(r["text"]) < 2100 and d.TIPS[0] in r["text"], r
assert use(agent_id="h") is None and no(use()) and use("Read") is None and use("Skill") is None
# only one full, exact answer opens
for bad in ("", "echo planmode=no", reply(ALL[1:]), reply(ALL) + " planmode=no", reply(ALL) + "; rm x", reply(ALL) + "\nls", reply(ALL).replace("planmode=no", "planmode=maybe"), reply(ALL).replace(d.ME, "/tmp/door.py"), reply(ALL).replace(d.ME, d.ME.replace("/hooks/", "/&touch${IFS}x&/../hooks/")), reply(ALL).replace(d.ME, d.ME.replace("/hooks/", "/$(touch${IFS}x)/../hooks/")), reply(ALL).replace(f'"{d.ME}"', d.ME.replace("/hooks/", "/&touch${IFS}x&/../hooks/")), reply(ALL) + " & rm x", reply(ALL) + " `rm x`", reply(ALL) + " $(rm x)", reply(ALL) + " > f", reply(ALL) + " x=no"): assert no(use(command=bad)), bad
assert use(command=reply(ALL[::-1], {"planmode"}))["do"] == "allow" and no(use()); done("other"); assert no(use()); done("claude-plus:planmode"); assert use() is None
# a skill that was opened but could not load never locks the chat, and it does not count as loaded
with d.Chat("a") as c: c.v["loaded"] = []
ev("UserPromptSubmit", prompt="odd"); use(command=reply(ALL, {"planmode"})); assert no(use()); ev("PreToolUse", tool_name="Skill", tool_input={"skill": "claude-plus:planmode"}); assert use() is None
with d.Chat("a") as c: assert "planmode" not in c.v["loaded"]
# all no: free at once; a slash command counts; what is loaded counts also after the next message
ev("UserPromptSubmit", prompt="and this"); assert use(command=reply(ALL))["do"] == "allow" and use() is None
ev("UserPromptSubmit", prompt="/planmode it"); use(command=reply(ALL, {"planmode", "laziness"})); assert no(use()); done("laziness"); assert use() is None
r = ev("UserPromptSubmit", prompt="go on"); assert "planmode=" in r["text"] and "laziness=" in r["text"] and d.NONE in r["text"]; use(command=reply(ALL, {"laziness"})); assert use() is None      # loaded once is enough
ev("UserPromptSubmit", prompt="more"); use(command=reply(ALL, {"planmode"})); assert use() is None
# every 12th action, and after a tidy-up
ev("UserPromptSubmit", "b", prompt="x"); use(sid="b", command=reply(ALL)); got = [bool(use(sid="b")) for _ in range(d.EVERY)]; assert got == [False] * (d.EVERY - 1) + [True] and no(use(sid="b"))
turns = [open_q("b")]
for _ in range(len(d.TURN) - 1): use(sid="b", command=reply(open_q("b"))); [use(sid="b") for _ in range(d.EVERY)]; turns.append(open_q("b"))
checks = [[x for x in t if x in d.CHECKS] for t in turns]; turns = [[x for x in t if x not in d.CHECKS] for t in turns]; assert all(c[0] == "tasks-true" and len(c) == 2 for c in checks) and {x for c in checks for x in c} == set(d.CHECKS), checks
assert sorted(sum(turns, [])) == sorted(d.TURN * 2) and all(len(t) == 2 for t in turns), turns                                                                 # two at a time, every one gets its turn
use("TodoWrite", "b"); use(sid="b", command=reply(open_q("b"), open_q("b")))
for n in d.TURN: done(n, "b")
got = [use(sid="b") for _ in range(d.EVERY)]; assert got[-1]["do"] is None and "door" in got[-1]["say"] and no(use(sid="b"))
ev("UserPromptSubmit", "b", prompt="y"); r = ev("SessionStart", "b", source="compact")["text"]; assert "planmode=yes|no" in r and no(use(sid="b", command=reply(d.TURN))) and set(ALL) | set(d.CHECKS) == set(open_q("b")) and use(sid="b", command=reply(open_q("b")))["do"] == "allow"      # the question that was open stays whole
r = ev("SessionStart", "b", source="compact")["text"]; assert "laziness=yes|no" in r and "planmode=" not in r and any(t in r for t in d.TIPS) and no(use(sid="b")) and ev("SessionStart", "b", source="resume") is None
# what the person wrote to a skill is printed with it; none, or a very long one, is no fault
old_, d.OWN = d.OWN, str(T / "their"); assert d.theirs("tools") == d.theirs("laziness") == ""; (T / "their").mkdir(); (T / "their/tools.md").write_bytes(b"\xff my hammer"); assert "my hammer" in d.text("tools") and "hammer" not in d.text("laziness")
(T / "their/tools.md").write_text("x" * 13000); assert "read the rest" in d.text("tools") and len(d.text("tools")) < 12600; d.OWN = old_
# counted from the last answer: nothing is asked twice in a row
ev("UserPromptSubmit", "k", prompt="x"); use(sid="k", command=reply(ALL)); [use(sid="k") for _ in range(d.EVERY - 2)]; ev("UserPromptSubmit", "k", "odd", prompt="y"); use(sid="k", command=reply(open_q("k"))); assert not any(use(sid="k") for _ in range(d.EVERY - 1)) and use(sid="k")
# "the task list is true" is believed when the list was touched since the last question; else it is sent back, once
ev("UserPromptSubmit", "t", "odd", prompt="x"); yes_ = reply(open_q("t"), ("tasks-true",)); assert not no(use(sid="t", command=yes_)); [use(sid="t") for _ in range(d.EVERY)]; yes_ = reply(open_q("t"), ("tasks-true",)); assert "not touched" in use(sid="t", command=yes_)["say"] and open_q("t") and not no(use(sid="t", command=yes_))
for x in d.LISTS: [use(sid="t") for _ in range(d.EVERY)]; use(x, "t"); assert not no(use(sid="t", command=reply(open_q("t"), ("tasks-true",)))), x
# the end of a job: its two habits once, not when nothing was done
# the gate. Quiet from the first message on; nobody asked = never quiet
import wakemark; marks = []; wakemark.wake = lambda sid, how: marks.append((sid, how))
quiet = lambda sid="c": (T / "quiet" / sid).exists()
one_call = lambda kind, sid="c": use(sid=sid, command=f'python "{d.ME}" report={kind}')
def ask_gate(kind, sid="c"):
    r = one_call(kind, sid)
    return one_call("done-checked", sid) if kind == "done" and "final gate is still shut" in r["say"] else r
def gate(kind, sid="c"):
    r = ask_gate(kind, sid)
    if r["say"].startswith(d.WAIT): use(sid=sid, command=reply(open_q(sid))); r = ask_gate(kind, sid)      # the 12th action came by
    if "its two habits" in r["say"]: assert kind == "done" and no(r) and quiet(sid) and open_q(sid) == list(d.END) and no(use(sid=sid)); use(sid=sid, command=reply(d.END)); r = ask_gate(kind, sid)
    return r
idle = {"background_tasks": [], "session_crons": []}; busy = {"background_tasks": [{"id": "b7", "description": "bake"}]}
def start(sid="c", work=True): ev("UserPromptSubmit", sid, prompt="x"); use(sid=sid, command=reply(open_q(sid))); work and use(sid=sid)
status = lambda sid="c": ev("PostToolUse", sid, tool_name="mcp__visualize__show_widget", tool_input={"title": "shop_status"})
start("w"); assert "its two habits" in ask_gate("done", "w")["say"]; use(command=reply(d.END), sid="w"); assert ask_gate("done", "w")["do"] == "allow"; ev("Stop", "w", **idle); ev("Stop", "w", **idle)
start("w", work=False); assert ask_gate("done", "w")["do"] == "allow"
assert not quiet("nobody") and not quiet("b/../c"); ev("PreToolUse", "nobody", tool_name="Bash", tool_input={}); assert not quiet("nobody")
ev("UserPromptSubmit", "c", prompt="x"); assert quiet()
for t in d.SHOWN: assert no(use(t, "c")), t                                                                     # no picture, file or question card past the gate
for bad in ("done; ls", "no", "maybe", "done done", "", "done > f", "done\nls"): assert no(ask_gate(bad)) and quiet(), bad
assert gate("answer")["do"] == "allow" and not quiet() and use("SendUserFile", "c") is None and ev("Stop", "c", **idle) is None and quiet()      # a plain question; the open door question does not stand in the way
assert no(gate("answer"))                                                                                       # once for each message
start(); assert gate("answer")["do"] == "allow" and not quiet(); assert use(sid="c") is None and quiet()         # answered in the middle, then on: quiet again
assert ev("Stop", "c", **busy) is None and quiet() and "b7 bake" in gate("done")["say"] and no(gate("blocked"))                   # something runs: silent end, no report
assert "stop" in ev("Stop", "c", **idle) and gate("done")["do"] == "allow" and not quiet()                       # nothing runs any more: asked, and now it may
assert "visual" in ev("Stop", "c", **idle)["stop"] and not quiet() and ev("Stop", "c", **idle) is None and quiet()      # asked once for the picture, never locked
marks.clear(); start(); gate("done"); status(); assert ev("Stop", "c", **idle) is None and marks == [("c", "off")]
marks.clear(); start(); gate("done"); status(); assert ev("Stop", "c", background_tasks=[]) is None and not marks      # not told all of it: the chat stays marked
start(); assert ev("Stop", "c", **idle) and gate("done")["do"] == "allow"; ev("UserPromptSubmit", "c", prompt="y"); use(sid="c", command=reply(ALL))
for kind in ("done", "blocked", "answer"):                                                                       # work shuts any open gate, a report does not
    for t in d.REPORTS: start(); gate(kind); use(t, "c"); assert not quiet(), (kind, t)
    for t in ("Read", "Bash", "Edit", "Agent", "Grep"): start(); gate(kind); use(t, "c"); assert quiet() and "stop" in ev("Stop", "c", **idle), (kind, t)
start(work=False); use("Edit", "c"); gate("answer"); assert "stop" in ev("Stop", "c", **idle)                     # something was changed: an answer is no way out
start("q"); gate("answer", "q"); assert ev("Stop", "q", **idle) is None                                                  # only looked and answered
start(); ev("PreCompact", "c"); assert "stop" in ev("Stop", "c", **idle) and quiet()                             # a summary that never came
start(); gate("blocked"); assert not quiet() and use("AskUserQuestion", "c") is None and ev("Stop", "c", **idle) is None and quiet()
start("w"); gate("blocked", "w"); ev("PostToolUse", "w", tool_name="AskUserQuestion", tool_input={}); assert quiet("w") and "stop" in ev("Stop", "w", **idle)      # they answered on the card: on with it
start(work=False); assert "stop" in ev("Stop", "c", **idle) and gate("done")["do"] == "allow" and ev("Stop", "c", **idle) is None      # nothing was done: no picture needed
for t, i in [(t, {}) for t in d.STARTS] + [("Bash", {"run_in_background": True})]:
    start(); ev("PreToolUse", "c", tool_name=t, tool_input=i); assert no(gate("done")) and no(gate("blocked")) and gate("answer")["do"] == "allow", t
    assert ev("Stop", "c", **busy) is None and "stop" in ev("Stop", "c", **idle) and gate("done")["do"] == "allow"; status(); assert ev("Stop", "c", **idle) is None
two = {"background_tasks": [{"id": "b7", "description": "bake"}, {"id": "b8"}]}; back = lambda x: ev("UserPromptSubmit", "c", prompt=note + f"<task-notification>\n<task-id>{x}</task-id>")
start(); assert ev("Stop", "c", **two) is None and back("b7") is None and no(gate("done")) and back("b9") is None and no(gate("done")) and back("b8") is None and gate("done")["do"] == "allow"      # the last one is back: the report may come at once
start(); ev("Stop", "c", **busy); back("b7"); use("SendMessage", "c"); assert no(gate("done"))                    # something new was started since
start(); assert ev("Stop", "c", background_tasks=[], session_crons=[{"id": 1}]) is None and quiet() and gate("done")["do"] == "allow"      # a wake-up is set: that is waiting, and no hindrance for a report
start(); said = [ev("Stop", "c", **idle)["stop"] for _ in range(d.TRIES)]; assert "two short lines" in said[-1] and not quiet() and ev("Stop", "c", **idle) is None and quiet()      # never a circle
start(); [(ev("Stop", "c", **idle), use(sid="c")) for _ in range(9)]; assert quiet()                              # but as long as it works it is sent on
start(); ev("PreCompact", "c"); assert not quiet(); ev("SessionStart", "c", source="compact"); assert quiet()     # the summary of a tidy-up is never held back
F = T / "shop-status.html"
def shows(f): start(); gate("done"); F.exists() and os.utime(F, (when(),) * 2); ev("PostToolUse", "c", tool_name="SendUserFile", tool_input={"files": [f]}); return ev("Stop", "c", **idle) is None
F.write_text("x"); when = lambda: d.time.time() + 2; assert shows(str(F)); when = lambda: d.time.time() - 60; assert not any(map(shows, ("notes.html", str(F), "C:/nothing/fake-status.html")))      # another file, an old one, none
old = T / "quiet/old"; old.write_text(""); os.utime(old, (1, 1)); start("new"); assert not old.exists() and quiet("new")
with sqlite3.connect(d.STORE) as c: c.execute("UPDATE chat SET v=? WHERE sid='c'", (json.dumps({"n": 1, "tip": 0, "ask": [], "owed": [], "loaded": [], "shown": False, "from": 0, "since": 0}),))
c.close(); assert "stop" in ev("Stop", "c", **idle)                                                              # a chat from before the gate
# a skill that is not installed is not asked for
(T / "skills/second-check/SKILL.md").unlink(); ev("UserPromptSubmit", "c", prompt="x"); use(sid="c", command=reply(open_q("c"))); use(sid="c"); assert "second-check" not in ask_gate("done")["say"] and open_q("c") == ["good-habits"]; (T / "skills/second-check/SKILL.md").write_text("x")
# the current goal is shown
c = sqlite3.connect(d.NOTEBOOK); c.execute("CREATE TABLE goals (id INTEGER, words TEXT, meaning TEXT, session TEXT, done REAL)"); c.execute("CREATE TABLE state (kind TEXT, key TEXT, value TEXT, at REAL)")
c.executemany("INSERT INTO goals VALUES (?,?,?,?,?)", [(1, "w", "old", "c", 5), (2, "w", "paint the shed", "c", None), (3, "w", "later", "c", None), (20, "w", "x", "z", None)])
c.executemany("INSERT INTO state VALUES ('todo',?,'',1)", [("goal 20/no",), ("goal 2/brush",)]); c.commit(); c.close()
use(sid="c", command=reply(open_q("c")))
for w in ("yes", None):                                                                                          # a goal is open: one question
    r = ev("UserPromptSubmit", "c", w, prompt="x"); assert "Current goal 2: paint the shed Step: brush." in r["text"] and open_q("c") == [*MORE] and "laziness" not in r["text"] and d.NONE not in r["text"] and d.goal("nobody") == ""
    use("TodoWrite", "c"); assert no(use(sid="c", command=reply(ALL))) and no(use(sid="c")) and not use(sid="c", command=reply(MORE, ("tasks-true",)))["say"] and use(sid="c") is None
use("TodoWrite", "c"); r = use(sid="c", command=reply(MORE, MORE)) if ev("UserPromptSubmit", "c", prompt="x") else 0; assert r["do"] == "allow" and d.NEED in r["say"] and open_q("c") == list(d.START) and no(use(sid="c"))      # a new goal: now the habits
assert not use(sid="c", command=reply(d.START))["say"] and use(sid="c") is None
for x in range(2):                                                                                               # not on the goal: told, never locked
    while not open_q("c"): use(sid="c")
    q = open_q("c"); assert len(q) == 5 and q[2:4] == ["on-goal", "tasks-true"]; use("TodoWrite", "c"); say_ = use(sid="c", command=reply(q, q[2:] * x))["say"]; assert (say_ == " ".join([d.BACK, *(d.CHECKS[k][1] for k in q[3:])])) == (not x) and bool(say_) == (not x) and use(sid="c") is None
ev("UserPromptSubmit", "c", prompt="x"); r = ev("SessionStart", "c", source="compact")["text"]; assert open_q("c") == [*d.TURN, *d.WORDS]; use(sid="c", command=reply(open_q("c")))      # a tidy-up drops no open question
n = len(marks); assert "2, 3" in gate("done")["say"] and quiet() and gate("answer")["do"] == "allow" and "Current goal 2" in ev("Stop", "c", **idle)["stop"] and quiet()      # goals are open: no final report; an answer does not end the work
def put(*rows): c = sqlite3.connect(d.NOTEBOOK); c.execute("DELETE FROM state"); c.executemany("INSERT INTO state VALUES ('todo',?,?,1)", rows); c.commit(); c.close()
put(("goal 2/brush", "x; waits: owner"), ("goal 3/a", "waits: owner"), ("goal 3/b", "waits: job 5")); assert d.left("c") == ["3"]
put(("goal 2/brush", "x; waits: owner"), ("goal 3/a", "waits: owner")); assert d.left("c") == [] and d.left("nobody") == []; use(sid="c"); assert gate("done")["do"] == "allow"; status(); assert ev("Stop", "c", **idle) is None and len(marks) == n      # only the person can go on: the report may come, the chat stays marked
# the small model's word: no = no questions; yes = work: a goal, reminded once at the first change and once at the end, never a lock; old or odd words count as none
def word(w, sid="g", age=0): os.makedirs(d.QUIET, exist_ok=True); f = T / "quiet" / (sid + ".goal"); f.write_text(w); os.utime(f, (d.time.time() - age,) * 2); r = ev("UserPromptSubmit", sid, None, prompt="x")["text"]; assert not f.exists(); return r
new_goal = lambda sid, done=None: (lambda c: (c.execute("INSERT INTO goals (id,session,meaning,at,done) VALUES (99,?,'m',?,?)", (sid, d.time.time() + 1, done)), c.commit(), c.close()))(sqlite3.connect(d.NOTEBOOK))
c = sqlite3.connect(d.NOTEBOOK); c.execute("ALTER TABLE goals ADD COLUMN at REAL"); c.commit(); c.close()
r = word("no"); assert "yes|no" not in r and d.RULE in r and use(sid="g") is None and quiet("g")
for n_, (w, age) in enumerate((("maybe", 0), ("", 0), ("new", 0), ("yes", 99), ("no", 99))): r = word(w, f"o{n_}", age); assert open_q(f"o{n_}") == [*MORE] and d.NEED not in r, w      # no clear word: Claude is asked
assert d.NEED in word("yes"); use(sid="g", command=reply(ALL)); assert d.NEED in use("Edit", "g")["say"] and use("Edit", "g") is None and gate("done", "g")["do"] == "allow"
word("yes"); use(sid="g", command=reply(ALL)); use(sid="g"); assert d.NEED in gate("done", "g")["say"] and gate("done", "g")["do"] == "allow"
word("yes"); use(sid="g", command=reply(ALL)); new_goal("g", 9e9); assert use("Write", "g") is None and gate("done", "g")["do"] == "allow"
assert d.NEED in word("yes"); r = word("no"); assert "laziness=yes|no" in r and "new-goal" not in r; use(sid="g", command=reply(ALL))      # "thanks" right after the wish: the open questions stay
word("yes", "h"); word("no", "h"); use(sid="h", command=reply(ALL)); assert d.NEED in use("Edit", "h")["say"]
word("odd", "h"); r = word("no", "h"); assert open_q("h") == [*MORE]                                        # so does this one
# no question and no yes gets lost: whatever comes between
def between(sid): return [lambda: ev("UserPromptSubmit", sid, "no", prompt="thanks"), lambda: ev("UserPromptSubmit", sid, prompt="more"), lambda: (ev("PreCompact", sid), ev("SessionStart", sid, source="compact")), lambda: (ask_gate("answer", sid), ev("Stop", sid, **idle)), lambda: ask_gate("blocked", sid), lambda: ask_gate("done", sid), lambda: ev("Stop", sid, **idle)]
c = sqlite3.connect(d.NOTEBOOK); c.execute("INSERT INTO goals (id,session,meaning,words,at) VALUES (6,'G','','OWNERWORDS',1)"); c.commit(); c.close()
for i in range(7):
    for q, before in (("START", lambda x: ev("UserPromptSubmit", x, prompt="x")), ("new-goal", lambda x: ev("UserPromptSubmit", x, "odd", prompt="x")), ("END", lambda x: (start(x), ask_gate("done", x)))):
        x = f"{q}{i}"; before(x); had = set(open_q(x)); assert had; between(x)[i](); assert had <= set(open_q(x)) and no(use("Edit", x)) and no(ask_gate("done", x)), (q, i)
    x = f"yes{i}"; ev("UserPromptSubmit", x, prompt="x"); use(sid=x, command=reply(open_q(x), {"planmode"})); between(x)[i](); use(sid=x, command=reply(open_q(x))) if open_q(x) else 0; assert no(use("Edit", x)) and "planmode" in use("Edit", x)["say"], i      # said yes, never printed: still owed
ev("UserPromptSubmit", "bg", prompt="x"); assert no(ev("PreToolUse", "bg", tool_name="Bash", tool_input={"command": reply(ALL), "run_in_background": True})) and use(sid="bg", command=reply(ALL))["do"] == "allow"
ev("UserPromptSubmit", "G", prompt="x"); assert open_q("G") == [*MORE]; use("TodoWrite", "G"); use(sid="G", command=reply(MORE, MORE)); use(sid="G", command=reply(d.START)); assert d.NEED in use("Edit", "G")["say"] and use("Edit", "G") is None      # the old open goal does not count for a new wish
ev("UserPromptSubmit", "G", prompt="x"); use("TodoWrite", "G"); use(sid="G", command=reply(MORE, MORE)); use(sid="G", command=reply(d.START)); c = sqlite3.connect(d.NOTEBOOK); c.execute("INSERT INTO state VALUES ('todo','goal 6/more','',?)", (d.time.time() + 1,)); c.commit(); c.close(); assert use("Edit", "G") is None      # a new step does
assert "OWNERWORDS" in ev("Stop", "G", **idle)["stop"]; c = sqlite3.connect(d.STORE); L = c.execute("SELECT what, said FROM log").fetchall(); c.close(); assert not any("OWNERWORDS" in x for _, x in L) and any(w == "tidy-up" for w, _ in L)      # the log holds nobody's words
# the end question belongs to the work, not to one round
start("A"); use("Edit", "A"); ask_gate("blocked", "A"); ev("Stop", "A", **idle); ev("UserPromptSubmit", "A", "no", prompt="ok"); assert "its two habits" in ask_gate("done", "A")["say"]      # a question to the person in between
use(sid="A", command=reply(d.END)); use(sid="A"); assert ask_gate("done", "A")["do"] == "allow"                  # looked again after the check: not asked twice
for more in (lambda: use("Edit", "A"), lambda: (ev("UserPromptSubmit", "A", prompt="more"), use(sid="A", command=reply(open_q("A"))), use(sid="A"))): more(); assert "its two habits" in ask_gate("done", "A")["say"]; use(sid="A", command=reply(d.END)); r = ask_gate("done", "A"); assert r["do"] == "allow" or d.NEED in r["say"] and ask_gate("done", "A")["do"] == "allow"      # changed, or a new wish: again
ev("UserPromptSubmit", "R", prompt="x"); ev("PreToolUse", "R", tool_name="Bash", tool_input={"command": reply(ALL), "run_in_background": True}); no(use("Agent", "R")); use(sid="R", command=reply(ALL)); use(sid="R"); assert "may still run" not in gate("done", "R")["say"] and gate("done", "R")["do"] == "allow"      # what was refused does not run
start("H"); use("Edit", "H"); ask_gate("blocked", "H"); ev("Stop", "H", **idle); ev("UserPromptSubmit", "H", "no", prompt="ok"); ask_gate("answer", "H"); ev("Stop", "H", **idle); ev("UserPromptSubmit", "H", "no", prompt="ok"); assert "its two habits" in ask_gate("done", "H")["say"]      # an answer in between ends no job
ev("UserPromptSubmit", "H", prompt="x"); use(sid="H", command=reply(open_q("H"))); r = ask_gate("done", "H"); assert "its two habits" not in r["say"]      # no work since: not asked twice
# the midway report: two calls, once for each message, also while something runs or goals are open; then on with the work
start("M"); use("Agent", "M"); assert no(ask_gate("done", "M")) and no(ask_gate("midway-asked", "M")) and quiet("M")      # never opened without its condition shown
start("M"); use("Agent", "M"); r = ask_gate("midway", "M"); assert no(r) and "own words" in r["say"] and "report=midway-asked" in r["say"] and quiet("M") and no(use("SendUserFile", "M")) and no(ask_gate("midway", "M"))
assert ask_gate("midway-asked", "M")["do"] == "allow" and not quiet("M") and use("mcp__visualize__show_widget", "M") is None and use("Bash", "M") is None and quiet("M")
assert no(ask_gate("midway", "M")) and no(ask_gate("midway-asked", "M")) and quiet("M")                            # once
ev("UserPromptSubmit", "M", "no", prompt="how far are you?"); ask_gate("midway", "M"); assert ask_gate("midway-asked", "M")["do"] == "allow" and ev("Stop", "M", **busy) is None and quiet("M")      # told, and it waits on
ev("UserPromptSubmit", "M", "no", prompt="and now?"); assert no(ask_gate("midway-asked", "M")) and ask_gate("midway-asked", "M")["do"] == "allow"; use("Edit", "M"); ev("UserPromptSubmit", "M", "no", prompt="again"); ask_gate("midway", "M"); ask_gate("midway-asked", "M"); assert "Your answer was shown" in ev("Stop", "M", **idle)["stop"] and quiet("M")      # nothing runs, not done: on with it
start("N"); ask_gate("midway", "N"); ask_gate("midway-asked", "N"); status("N"); assert "stop" in ev("Stop", "N", **idle) and quiet("N")      # midway ends no job, also a small one
use(sid="N"); gate("done", "N"); gate("done", "N"); assert not quiet("N") and "visual" in ev("Stop", "N", **idle)["stop"]                              # and its picture is not the final one
# a chat it started runs until its note comes, for two hours at most
new_chat = lambda x: ev("PostToolUse", "S", tool_name="mcp__ccd_session__start_session", tool_input={}, tool_response=[{"type": "text", "text": f'Started session "x" (session_id: {x}, name: x).'}])
ends = lambda x: ev("UserPromptSubmit", "S", prompt=f'<system-reminder>\nThe session "x" you started ({x}) finished a turn. Read it\n</system-reminder>')
start("S"); use("mcp__ccd_session__start_session", "S"); new_chat("local_a-1"); new_chat("local_b-2"); assert ev("Stop", "S", **idle) is None and quiet("S") and "local_a-1" in ask_gate("done", "S")["say"]
ends("local_a-1"); assert ev("Stop", "S", **idle) is None and "local_b-2" in ask_gate("done", "S")["say"]; ends("local_b-2"); assert "stop" in ev("Stop", "S", **idle)
new_chat("local_d"); assert ev("Stop", "S", **idle) is None; ev("PreToolUse", "S", tool_name="mcp__ccd_session_mgmt__archive_session", tool_input={"session_id": "local_d"}); assert "stop" in ev("Stop", "S", **idle)      # archived = no longer waited for
new_chat("local_c"); now_ = d.time.time; d.time.time = lambda: now_() + 7300; assert "stop" in ev("Stop", "S", **idle); d.time.time = now_
# the final gate: the first call only shows the list, the second opens, work in between brings the list back; nothing done = no list
start("L"); use(sid="L"); assert "its two habits" in one_call("done-checked", "L")["say"]; use(sid="L", command=reply(d.END))
one_call("done", "L")["say"].startswith(d.NEED); r = one_call("done-checked", "L"); assert no(r) and quiet("L"), r; assert all(x in r["say"] for x in d.LAST), r
use(sid="L"); assert no(one_call("done-checked", "L")) and no(one_call("done", "L")) and use("Read", "L") is None and one_call("done-checked", "L")["do"] == "allow" and not quiet("L")
use(sid="L"); one_call("done", "L"); ev("UserPromptSubmit", "L", "no", prompt="also this"); assert no(one_call("done-checked", "L")) and one_call("done-checked", "L")["do"] == "allow"      # a new message after the list: the list again
use(sid="L"); one_call("done", "L"); ev("SessionStart", "L", source="compact"); use(sid="L", command=reply(open_q("L"))); assert no(one_call("done-checked", "L")) and one_call("done-checked", "L")["do"] == "allow"      # so does a tidy-up
start("L0", work=False); r = one_call("done", "L0"); assert r["do"] == "allow" or d.NEED in r["say"] and one_call("done", "L0")["do"] == "allow", r
# wishes in a row: the habits of a start are asked once
ev("UserPromptSubmit", "W", prompt="one"); put_ = {"new-goal", "planmode"} & set(open_q("W")); use(sid="W", command=reply(open_q("W"))); assert put_
with d.Chat("W") as c: c.v["ask"] = ["new-goal"]
use(sid="W", command=reply(["new-goal"], {"new-goal"})); first_ = open_q("W"); use(sid="W", command=reply(first_)); 
with d.Chat("W") as c: c.v["ask"] = ["new-goal"]
use(sid="W", command=reply(["new-goal"], {"new-goal"})); assert "planmode" in first_ and open_q("W") == []
# random chats against the rules, kept in memory
R = random.Random(1); calls = 0; d.goal = lambda sid: ""; d.there = list
for run in range(4000):
    v, loaded, owed = d.new(), set(), set(); d.ask(v, ALL, "", ""); asked = list(v["ask"])
    for _ in range(R.randint(1, 60)):
        calls += 1; k = R.random()
        if k < .25 and asked:
            yes = {n for n in asked if R.random() < .4}; v["listed"] = True; r = d.before(v, "r", "Bash", {"command": reply(asked, yes)}); assert r[0] == "allow"; owed, asked = owed | yes - loaded - set(d.WORDS), []; assert set(v["owed"]) == owed
        elif k < .5: n = R.choice(ALL); loaded.add(n); owed.discard(n); v["loaded"] = sorted(loaded); v["owed"] = [x for x in v["owed"] if x != n]
        else: look = R.random() < .3; r = d.before(v, "r", "Read" if look else "Edit", {}); assert (r[0] == "deny") == (not look and bool(asked or owed)), (r, asked, owed); asked = list(v["ask"])
# yes = the real command prints the skill, once; too long = it stays owed
for n in ALL: (T / "skills" / n / "SKILL.md").write_text(f"---\nname: {n}\n---\n# Text of {n} \u00fc\n", encoding="utf8")
(T / "skills/ponytail/SKILL.md").write_text("long " * d.ROOM)
say = lambda sid, *a: subprocess.run([sys.executable, "-c", code.replace("sys.argv=['door']", f"sys.argv={['door', *a]!r}")], capture_output=True, text=True, encoding="utf8", env={**os.environ, "CLAUDE_CODE_SESSION_ID": sid, "PYTHONUTF8": "1"}).stdout
# eight at once: none lost, and the real program answers in the form the app reads
d.there = lambda names: [n for n in names if (T / "skills" / n / "SKILL.md").is_file()]
ev("UserPromptSubmit", "e", prompt="x"); use(sid="e", command=reply(ALL))
code = f"import sys; sys.path.insert(0,{str(Path(d.__file__).parent)!r}); import door as d; d.STORE,d.NOTEBOOK,d.FOLDERS,d.QUIET={d.STORE!r},{str(T / 'no2.db')!r},({str(T / 'skills')!r},),{d.QUIET!r}; sys.argv=['door']; d.main()"
d.there = lambda names: [n for n in names if (T / "skills" / n / "SKILL.md").is_file()]
ev("UserPromptSubmit", "p", prompt="x"); use(sid="p", command=reply(open_q("p"), {"planmode", "robustness", "ponytail"})); out = say("p", "planmode=yes")
assert "# Text of planmode \u00fc" in out and "# Text of robustness" in out and "name: planmode" not in out and "Text of laziness" not in out and "long long" not in out and out.endswith("Heard.\n"), out
assert "ponytail" in use(sid="p")["say"]; done("ponytail", "p"); assert use(sid="p") is None and "Text" not in say("p", "planmode=yes")
ev("UserPromptSubmit", "p", prompt="x"); use(sid="p", command=reply(open_q("p"), {"planmode"})); assert say("p", "planmode=yes") == "Heard.\n" and say("", "a=yes") == "Heard.\n" and use(sid="p") is None      # loaded: not again
# the log holds all of it, and no word of a person
ev("UserPromptSubmit", "p", prompt="SECRETWISH"); no(use("Edit", "p")); use(sid="p", command=reply(open_q("p"))); use(sid="p"); ask_gate("done", "p"); ev("Stop", "p", **busy); ev("Stop", "p", **idle); out = say("p", "log", "p")
for x in ("message  small model: yes", "asked    planmode laziness", "answer   planmode=yes", "printed  planmode", "skill    ponytail", "refused  Edit: no.", "gate     report=done: no.", "end      waits: bake", "end      sent back"): assert x in out, (x, out)
assert "SECRETWISH" not in out and " c " not in out and "0 lines: nothing" in say("p", "log", "nochat") and len(say("", "log", "all").splitlines()) > len(out.splitlines())
def run(e): return subprocess.Popen([sys.executable, "-c", code], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf8"), json.dumps({"session_id": "e", **e})
E = {"hook_event_name": "PreToolUse", "tool_name": "Edit", "tool_input": {}}; ps = [run(E) for _ in range(8)]
for p, i in ps: p.stdin.write(i); p.stdin.close()
for p, _ in ps: assert p.wait(30) == 0 and not p.stderr.read()
with d.Chat("e") as c: assert c.v["n"] == 8, c.v
said = lambda e: (lambda p: p[0].communicate(p[1])[0])(run(e))
assert "door" in said({"hook_event_name": "UserPromptSubmit", "prompt": "x"}) and json.loads(said(E))["hookSpecificOutput"]["permissionDecision"] == "deny"
assert json.loads(said({"hook_event_name": "Stop", **idle}))["decision"] == "block"
ev("UserPromptSubmit", "k", prompt="x"); ev("UserPromptSubmit", "c", prompt="x"); assert quiet("k") and quiet(); Path(d.STORE).write_bytes(b"junk" * 999); p = run({"hook_event_name": "Stop", "session_id": "k"}); p[0].communicate(p[1])
assert not quiet("k") and not quiet("c") and os.path.exists(d.STORE + ".broken") and "laziness=" in ev("UserPromptSubmit", "k", prompt="x")["text"]      # a broken store: words show again, the next message starts anew
shutil.rmtree(T, ignore_errors=True)
print(f"ok: every rule of the door and its gate, {calls} steps in 4000 random chats, 8 calls at once")
