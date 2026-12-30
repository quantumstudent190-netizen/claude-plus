"""Skills that belong together become one entry in the list; every one of them stays whole and is found by its old name."""
import json, os, re, shutil, sys, tempfile
from pathlib import Path
HERE = Path(__file__).resolve().parent; T = Path(tempfile.mkdtemp()); sys.path.insert(0, str(HERE)); import packs as P
real = json.loads((HERE / "packs.json").read_text(encoding="utf-8")); P.ON = T / "on.txt"; P.KEPT = T / "kept"
def make(d, n, more=""): d.mkdir(parents=True); (d / "SKILL.md").write_text(f'---\nname: {n}\ndescription: >\n  About {n} | with a bar\n  and "quotes".\n---\n# {n}\n[x](../unslop/SKILL.md) ${{CLAUDE_SKILL_DIR}}/run.py\n{more}', encoding="utf-8"); (d / "refs").mkdir(); (d / "refs/a.md").write_text("back: ../SKILL.md é", encoding="utf-8")
for p, v in real.items():
    for r in v["from"].values():
        for s in r["skills"]: make(P.KEPT / p / s, s)
every = {s for v in real.values() for s in v.get("own", []) + [x for r in v["from"].values() for x in r["skills"]]}
def go(name, on=real, theirs=()):
    P.ON.write_text(" ".join(on)); c = T / (name + "-c")
    for s in theirs: make(c / "skills" / s, s)
    out = T / name; left = P.place(out, c); at = {f.parent.name: f for f in out.glob("skills/*/SKILL.md")} | {f.parent.name + "*": f for f in out.glob("skills/*/parts/*/GUIDE.md")}
    assert not list(out.glob("skills/*.parts")) and not list(out.glob("skills/*/parts/*/SKILL.md")) and set((out / "packs.txt").read_text().split()) == {k for k in at if k[-1] != "*"}; return left, at
left, at = go("all"); top = {k for k in at if k[-1] != "*"}; assert not left
assert every <= {k.strip("*") for k in at}, every - {k.strip("*") for k in at}; assert len(top) < 45, len(top)      # all there, and a short list
g = json.loads((HERE / "groups.json").read_text(encoding="utf-8")); assert set(g) <= top, set(g) - top
for d in g.values(): assert all(p[0] == "@" or p in every for p in d["parts"] + d.get("not", [])), d                       # no name that does not exist
R = json.loads((HERE / "realism.json").read_text(encoding="utf-8")); has = {k.strip("*") for k, f in at.items() if R["skill"] in f.read_text(encoding="utf-8")}; want = {n for n in every if P.belongs(n, R["in"])}
assert want <= has and "animate" not in has and "ponytail" not in has and len(want) >= 44 and all(p[0] == "@" or p in every for p in R["in"]), (len(want), want - has, [n for n in ("animate", "ponytail") if n in has])      # every modeling skill names the one about realism
u = at["animate*"].read_text(encoding="utf-8"); assert "../unslop/GUIDE.md" in u and (P.KEPT / "design/animate").as_posix() + "/run.py" in u and "CLAUDE_SKILL_DIR" not in u
assert (at["animate*"].parent / "refs/a.md").read_text(encoding="utf-8") == "back: ../GUIDE.md é"
for lead in g:
    t = at[lead].read_text(encoding="utf-8"); d = json.loads(re.search(r"^description: (.*)$", t, re.M)[1]); assert 60 < len(d) <= 1024, (lead, len(d)); assert re.search(rf"^name: {lead}$", t, re.M)
    for f in at[lead].parent.glob("parts/*"): assert f"| `{f.name}` |" in t, (lead, f.name)
assert "| `animate` | About animate / with a bar and \"quotes\". |" in at["design-proof"].read_text(encoding="utf-8")
left, at = go("mine", theirs=("unslop", "roblox")); assert left == ["unslop"] and "unslop*" not in at and "unslop" not in at and "animate*" in at and "roblox" not in at and "roblox-ui" in at, left      # their own skill wins; their own `roblox` is never written over
left, at = go("one", ["code"]); assert "ponytail-audit*" in at and "design-proof" not in at
left, at = go("music", ["music"]); assert "film-music*" in at and "film-recipe" not in at
left, at = go("blender", ["blender"]); assert sum(k[-1] != "*" for k in at) < 5, [k for k in at if k[-1] != "*"]
sys.path.insert(0, str(HERE.parent / "hooks")); import skill_list; skill_list.CLAUDE = str(T / "all"); F = skill_list.files()
assert F["unslop"].endswith("GUIDE.md") and "fast-route" not in F
P.ON.write_text(""); P.place(T / "all", T / "none"); assert not [f for f in (T / "all/skills").iterdir()]                    # all off: all gone
shutil.rmtree(T, ignore_errors=True); print(f"ok: {len(every)} skills, {len(top)} lines in the list")
