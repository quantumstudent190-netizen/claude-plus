"""python test_skill_list.py    the list of this person's skills, whatever is installed; and the proposal at the door"""
import json, os, sys, tempfile, time
from pathlib import Path
T = Path(tempfile.mkdtemp()); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import skill_list as S, door as d
S.CLAUDE = str(T / ".claude"); assert S.skills() == {} and S.skills(str(T / "none")) == {}                      # nothing installed
def put(where, name, head, body="text"): f = T / where / "skills" / name / "SKILL.md"; f.parent.mkdir(parents=True); f.write_text(f"---\n{head}\n---\n{body}", encoding="utf-8")
put(".claude", "bake", 'name: bake\ndescription: "Bread: every kind"'); put(".claude", "fold", "name: fold\ndescription: >-\n  Paper\n  birds\nlicense: x"); put(".claude", "mine", "description: x\ndisable-model-invocation: true")
put(".claude", "planmode", "description: asked anyway"); put(".claude", "empty", "name: empty"); (T / ".claude/skills/bare").mkdir(); (T / ".claude/skills/bare/SKILL.md").write_bytes(b"\xff\xfe no head"); (T / ".claude/skills/loose.md").write_text("x")
put("work [1]/.claude", "bake", "description: for this project"); put("p1", "sew", "description: Söcks"); put("p2", "off", "description: never")
(T / ".claude/plugins").mkdir(); (T / ".claude/plugins/installed_plugins.json").write_text(json.dumps({"plugins": {"tailor@shop": [{"installPath": str(T / "p1")}], "gone@shop": [{"installPath": str(T / "p2")}], "odd@shop": "x", "odd2@shop": [5], "lost@shop": [{"installPath": str(T / "p9")}]}})); (T / ".claude/settings.json").write_text(json.dumps({"enabledPlugins": {"gone@shop": False}}))
assert S.skills() == {"bake": "Bread: every kind", "fold": "Paper birds", "tailor:sew": "Söcks"}, S.skills()
assert S.skills(str(T / "work [1]"))["bake"] == "for this project"
for broken in ("{", "[]", '{"plugins": 5}'): (T / ".claude/plugins/installed_plugins.json").write_text(broken); assert set(S.skills()) == {"bake", "fold"}, broken
for i in range(450): put(".claude", f"many{i}", "description: " + "x" * 900)
S.save(str(T / "q/a.skills")); L = (T / "q/a.skills").read_text(encoding="utf-8").split("\n"); assert len(L) == S.MOST and max(map(len, L)) < 200 and os.listdir(T / "q") == ["a.skills"]
# the door: a proposal is asked with the message, named, taken once; a loaded one is not proposed again; old ones count as none
d.STORE, d.NOTEBOOK, d.FOLDERS, d.QUIET, d.OWN = str(T / "door.db"), str(T / "no.db"), (str(T / "none"),), str(T / "q"), str(T / "own")
def say(fit, age=0):
    if fit: (T / "q/c.fit").write_text(fit); os.utime(T / "q/c.fit", (time.time() - age,) * 2)
    return d.on({"hook_event_name": "UserPromptSubmit", "session_id": "c", "prompt": "build it"})["text"]
reply = lambda *yes: d.on({"hook_event_name": "PreToolUse", "session_id": "c", "tool_name": "Bash", "tool_input": {"command": f'python "{d.ME}" ' + " ".join(f"{q}={'yes' if q in yes else 'no'}" for q in ask())}})
def ask():
    with d.Chat("c") as c: return list(c.v["ask"])
assert "skills-fit" not in say("") and (T / "q/c.skills").exists(); reply()
t = say("bake\ntailor:sew"); assert "skills-fit=yes|no" in t and "proposed for the newest message: bake, tailor:sew" in t and not (T / "q/c.fit").exists(); assert "Load what fits" in reply()["say"]
d.on({"hook_event_name": "PostToolUse", "session_id": "c", "tool_name": "Skill", "tool_input": {"skill": "tailor:sew"}})
with d.Chat("c") as c: assert c.v["fit"] == ["bake"]
assert "skills-fit" not in say("bake", 90); reply(); assert "skills-fit" not in say("")
# the keeper's skills of the current step: named with it, asked while they are not loaded, a wrong yes is told so once
import sqlite3
assert [d.chosen(x) for x in ("", None, "a; skills: none", "a; done when: b; skills: bake, tailor:sew; waits: c", "a; skills: None", "a; skills: none needed", "soft skills: no", "a; skills:", "skills: a, b waits: owner")] == [[], [], [], ["bake", "tailor:sew"], [], [], [], [], ["a"]]
assert d.chosen("a; skills: anti-overengineering, bake") == ["one-piece", "bake"]      # the name of that skill until 3.1
d.NOTEBOOK = str(T / "n.db"); n = sqlite3.connect(d.NOTEBOOK); n.executescript("CREATE TABLE goals(id INTEGER, meaning TEXT, words TEXT, session TEXT, at REAL, done REAL); CREATE TABLE state(kind TEXT, key TEXT, value TEXT, at REAL)")
n.execute("INSERT INTO goals VALUES (1,'a cake','w','c',1,NULL)"); step = lambda key, value: (n.execute("DELETE FROM state"), n.execute("INSERT INTO state VALUES ('todo',?,?,1)", (key, value)), n.commit())
load = lambda name: d.on({"hook_event_name": "PostToolUse", "session_id": "c", "tool_name": "Skill", "tool_input": {"skill": name}})
def everything_yes():
    d.on({"hook_event_name": "PreToolUse", "session_id": "c", "tool_name": "TodoWrite", "tool_input": {}}); return reply(*ask())
step("goal 1/1-dough", "mix; done when: soft; skills: fold, tailor:knit"); t = say("")
assert "Step: 1-dough. Skills for it: fold, tailor:knit." in t and "the keeper chose for this step: fold, tailor:knit" in t and "skills-fit" in ask(), t
r = everything_yes(); assert r["do"] == "allow" and "this step: fold, tailor:knit. Load it" in r["say"]; load("fold"); say(""); r = everything_yes(); assert r["do"] == "allow" and "this step: tailor:knit." in r["say"]; say(""); r = everything_yes(); assert r["do"] == "allow" and "tailor" not in r["say"]      # one that is not there never locks
load("tailor:knit"); t = say(""); assert "skills-fit" not in ask() and "Skills for it: fold, tailor:knit." in t; reply()
step("goal 1/2-bake", "bake; skills: bake"); say(""); assert "skills-fit" in ask(); assert reply()["do"] == "allow"      # an honest no is taken
step("goal 1/3-eat", "eat; skills: none"); t = say(""); assert "Skills for it" not in t and "skills-fit" not in ask()
# the current goal is the oldest one with work left: one that waits for the person or for another open goal is passed over; a circle hides nothing; rest ends with the next action
n.execute("INSERT INTO goals VALUES (2,'a tea','w','c',2,NULL)"); n.commit()
for value, first in (("x; waits: owner", 2), ("x; waits: goal 2", 2), ("x; waits: goal 9", 1), ("x; waits: goal 1", 1), ("x; waits: a job", 1), ("x", 1)): step("goal 1/1-x", value); assert d.goal("c").startswith(f"Current goal {first}:"), value
# what runs belongs to the goal that was current when its round ended; all of it for another goal than the current one: sent back, once
stop = lambda *ids: d.on({"hook_event_name": "Stop", "session_id": "c", "background_tasks": [{"id": i, "description": "oven"} for i in ids], "session_crons": []})
def of():
    with d.Chat("c") as c: return dict(c.v["of"]), c.v["rest"]
step("goal 1/1-x", "x; skills: none"); say(""); reply(); assert stop("b1") is None and of() == ({"b1": "1"}, True)
step("goal 1/1-x", "x; waits: owner"); r = stop("b1"); assert "belongs to another goal" in r["stop"] and "b1 oven (goal 1)" in r["stop"] and "Current goal 2" in r["stop"] and of()[1] is False      # the current goal is another one now
assert stop("b1") is None and of() == ({"b1": "1"}, True)                                            # once; then it may rest
assert stop("b1", "b2") is None and of()[0] == {"b1": "1", "b2": "2"} and stop() and of()[0] == {}         # one of them is for the current goal; nothing runs: no rest
n.close()
with d.Chat("c") as c: c.v["rest"] = True
d.on({"hook_event_name": "PreToolUse", "session_id": "c", "tool_name": "Read", "tool_input": {}})
with d.Chat("c") as c: assert c.v["rest"] is False
import skill_list; old, skill_list.save = skill_list.save, lambda *a: 1 / 0; assert say("") ; skill_list.save = old      # the list cannot be written: the door still speaks
print("ok: the list holds what this person installed, the proposal is asked once, the skills of a step until they are loaded")
