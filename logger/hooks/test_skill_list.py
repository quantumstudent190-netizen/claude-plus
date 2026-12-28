"""python test_skill_list.py    the list of this person's skills, whatever is installed"""
import json, os, sys, tempfile, time
from pathlib import Path
T = Path(tempfile.mkdtemp()); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import skill_list as S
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
print("ok: the list of skills is right, whatever is installed")
