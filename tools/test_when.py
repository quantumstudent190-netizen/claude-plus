"""Every skill that Claude+ brings has a line that says WHEN it is needed (packs/when.json), and every line a skill. Then the reader: empty, broken, double and strange lines, and the person's own list.
python tools/test_when.py            python tools/test_when.py here = this PC too: every skill on it has a line, every line of the person's own list a skill"""
import json, os, sys, tempfile
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
L = Path(__file__).resolve().parent.parent / "logger"; sys.path.insert(0, str(L / "hooks")); import skill_list as S

packs, groups = (json.loads((L / "packs" / f).read_text(encoding="utf-8")) for f in ("packs.json", "groups.json"))
ours = {p.parent.name for d in ("packs/own", "plugin/skills") for p in (L / d).glob("*/SKILL.md")} | {n for p in packs.values() for n in p.get("own", [])} | {n for p in packs.values() for r in p.get("from", {}).values() for n in r["skills"]} | {n for n, g in groups.items() if "new" in g}
bad = []


def place(root, name, value):
    f = Path(root) / name; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(value if isinstance(value, str) else json.dumps(value), encoding="utf-8")


raw = (L / "packs/when.json").read_text(encoding="utf-8"); mine = json.loads(raw)
bad += [f"no line: {n}" for n in sorted(ours - set(mine))] + [f"a line without a skill: {n}" for n in sorted(set(mine) - ours)] + [f"{n}: {w}" for n, x in mine.items() if (w := S.fault(x))]
same = {}
for n, x in mine.items(): same.setdefault(" ".join(str(x.get("when")).lower().split()), []).append(n)
bad += ["the same condition: " + ", ".join(v) for v in same.values() if len(v) > 1] + ([] if list(mine) == sorted(mine) else ["the names are not in order"])

with tempfile.TemporaryDirectory() as t:      # a home of its own, laid out as on a PC
    here = S.__file__; S.__file__ = str(Path(t) / ".claude-plus/hooks/skill_list.py"); home = S.CLAUDE; S.CLAUDE = str(Path(t) / ".claude"); A, B = ".claude-plus/packs/when.json", ".claude/claude-plus/when.json"
    good = {"at": ["goal"], "when": "the work makes a picture"}
    assert S.lines() == ({}, [])                                               # no list at all
    place(t, A, {"one": good, "two": good}); place(t, B, {"two": {**good, "when": "their own words win"}})
    d, w = S.lines(); assert d["two"]["when"] == "their own words win" and d["one"]["sure"] == "" and not w
    for broken in ("", "[]", "{", "null", "[" * 100000, '"x"'):
        place(t, B, broken); d, w = S.lines(); assert set(d) == {"one", "two"} and len(w) == 1 and B.rsplit("/", 1)[-1] in w[0], broken[:9]
    place(t, B, '{"two": ' + json.dumps(good) + ', "two": ' + json.dumps(good) + "}"); assert "two stands there twice" in S.lines()[1][0]
    for x in (None, "text", [], {}, {"at": [], "when": good["when"]}, {"at": "goal", "when": good["when"]}, {"at": ["never"], "when": good["when"]}, {"at": [["goal"]], "when": good["when"]}, {"at": ["goal"], "when": ""}, {"at": ["goal"], "when": " " * 50}, {"at": ["goal"], "when": "x" * 171}, {"at": ["goal"], "when": 7}, {**good, "sure": "("}, {**good, "sure": 7}, {**good, "more": 1}):
        place(t, B, {"two": x}); d, w = S.lines(); assert d["two"]["when"] == good["when"] and len(w) == 1 and ": two: " in w[0], x      # the broken line is named, ours counts
    place(t, B, {"two": {**good, "sure": r"\byes\b", "when": "日本 é a condition"}}); assert not S.lines()[1]
    for n, head in (("one", "description: One. Use when never."), ("bare", "description: Makes things. Use when the moon is full tonight."), ("plain", "description: Only says what it is"), ("theirs", "description: x y z\ndisable-model-invocation: true"), ("none", "name: none")): place(t, f".claude/skills/{n}/SKILL.md", f"---\n{head}\n---\ntext")
    place(t, ".claude/skills/one/parts/inside/GUIDE.md", "---\ndescription: A part. Use for the small inside things.\n---\ntext")
    d = S.when(); assert set(d) == {"one", "bare", "plain", "inside"} and d["one"]["when"] == good["when"] and d["bare"]["when"] == "the moon is full tonight." and d["bare"]["head"] and d["plain"]["when"] == "Only says what it is" and d["inside"]["when"] == "the small inside things.", d
    S.__file__, S.CLAUDE = here, home

if sys.argv[1:] == ["here"]:
    S.__file__ = os.path.join(S.CLAUDE, "hooks", "skill_list.py"); d = {n: x for n, x in S.when().items() if ":" not in n}; known, w = S.lines(); on = set(S.files())
    bad += w + [f"this PC, no line: {n}" for n, x in sorted(d.items()) if x.get("head")] + [f"this PC, a line without a skill: {n}" for n in sorted(set(known) - on - ours)]
print("\n".join(bad) or f"ALL OK: {len(ours)} skills, {len(mine)} lines"); sys.exit(bool(bad))
