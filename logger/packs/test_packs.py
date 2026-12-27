"""python test_packs.py [real]    skill packs in a temporary folder; with "real" one small pack is fetched from its maker too"""
import io, json, pathlib, re, sys, tarfile, tempfile
import packs as P
T = pathlib.Path(tempfile.mkdtemp()); LIST = P.HERE / "packs.json"; P.HERE = T; P.KEPT = T / "kept"; P.ON = T / "on.txt"; REAL = P.fetch


def tar(**files):
    b = io.BytesIO()
    with tarfile.open(fileobj=b, mode="w:gz") as t:
        for f, x in files.items(): i = tarfile.TarInfo("repo-1/" + f.replace("__", "/")); i.size = len(x); t.addfile(i, io.BytesIO(x))
        i = tarfile.TarInfo("repo-1/skills/a/../../../evil.txt"); i.size = 1; t.addfile(i, io.BytesIO(b"x")); i = tarfile.TarInfo("repo-1/skills/a/link"); i.type = tarfile.SYMTYPE; i.linkname = "/etc/passwd"; t.addfile(i)
    b.seek(0); return b
def stops(word):
    try: P.on("x")
    except SystemExit as e: assert word in str(e.code), e.code; return
    raise AssertionError("not refused: " + word)


files = {"LICENSE": b"MIT", "skills__a__SKILL.md": b"A", "skills__a__sub__t.py": b"1", "skills__ab__SKILL.md": b"AB", "other__big.bin": b"0" * 9999}; asked = []
P.urllib.request.urlopen = lambda u, timeout: (asked.append(u), tar(**files))[1]
got = P.fetch("m/r", "c0", ["skills/a/"]); assert sorted(got) == ["LICENSE", "skills/a/SKILL.md", "skills/a/sub/t.py"], sorted(got)              # only that folder; nothing that leads out, no links
one = P.pick(got, "skills/a"); assert sorted(one) == ["LICENSE", "SKILL.md", "sub/t.py"]
def listed(h): (T / "packs.json").write_text(json.dumps({"x": {"what": "w", "from": {"m/r": {"commit": "c0", "licence": "MIT", "skills": {"a": ["skills/a", h]}}}}}))
listed("0" * 64); stops("not the version"); assert not P.KEPT.exists() and not P.ON.exists()                                                       # changed on the way: nothing is kept
listed(P.mark(one)); P.LIMIT = 1; stops("larger than"); P.LIMIT = 1 << 20
def broken(u, timeout): raise OSError("no internet")
ok, P.urllib.request.urlopen = P.urllib.request.urlopen, broken; stops("could not be fetched"); assert not P.ON.exists(); P.urllib.request.urlopen = ok
P.ON.write_text("x"); assert P.lacking() == ["x"]; P.on("x"); assert P.switched() == {"x"} and not P.lacking() and (P.KEPT / "x/a/LICENSE").read_bytes() == b"MIT"; n = len(asked); P.on("x"); assert len(asked) == n        # there already: not fetched again
assert P.place(T / "plugin", T / "claude") == [] and (T / "plugin/skills/a/sub/t.py").exists()
assert P.place(T / "plugin", T / "claude") == [] and (T / "plugin/skills/a/SKILL.md").exists()                                                        # a second time in the same folder
(T / "plugin/skills/ours").mkdir(); KEEP = P.ON.read_text(); P.ON.write_text(""); assert P.place(T / "plugin", T / "claude") == [] and [p.name for p in (T / "plugin/skills").iterdir()] == ["ours"]; P.ON.write_text(KEEP)
(T / "claude/skills/a").mkdir(parents=True); assert P.place(T / "plugin2", T / "claude") == ["a"] and not (T / "plugin2/skills/a").exists()         # the person's own skill wins
(P.KEPT / "x/a/SKILL.md").write_text("an older version"); P.on("x"); assert len(asked) == n + 1 and (P.KEPT / "x/a/SKILL.md").read_text() != "an older version"      # another version than the checked one is fetched anew
(T / "packs.json").write_text(json.dumps({"x": {"own": ["o"], "from": {}}, "y": {"own": ["o"], "from": {}}})); (T / "own/o").mkdir(parents=True); (T / "own/o/SKILL.md").write_text("o"); KEEP = P.ON.read_text(); P.ON.write_text("x y"); assert P.place(T / "plugin4", T / "none") == [], "a skill of two packs"; P.ON.write_text(KEEP)
P.off("x"); assert not P.switched() and not (P.KEPT / "x").exists() and P.place(T / "plugin3", T / "none") == []
d = json.loads(LIST.read_text()); own = [s for p in d.values() for s in p["own"]]; assert sorted(set(own)) == sorted(p.name for p in (LIST.parent / "own").iterdir()), own      # each of ours is in a pack
assert all(re.search(r"^name: " + s + "$", (LIST.parent / "own" / s / "SKILL.md").read_text(encoding="utf-8"), re.M) for s in own)
names = own + [s for p in d.values() for r in p["from"].values() for s in r["skills"]]
assert len(names) == len(set(names)) + 3, "only film-music, make-music and visual-critic stand in two packs"; assert all(r["licence"] and len(r["commit"]) == 40 for p in d.values() for r in p["from"].values())
import ast                                                               # a shipped script that cannot even start (2026-12-24: one had two functions without a body)
for f in LIST.parent.parent.rglob("*.py"):
    if "node_modules" not in f.parts:
        try: ast.parse(f.read_text(encoding="utf-8-sig"))
        except (SyntaxError, ValueError) as e: raise SystemExit(f"{f} cannot start: {e}")
import importlib.util as iu, urllib.request                              # songs of an earlier run go aside, the list of the new ones stays where it lies
spec = iu.spec_from_file_location("music", LIST.parent / "own/make-music/music.py"); music = iu.module_from_spec(spec); spec.loader.exec_module(music); music.OUT = T / "songs"
o = T / "songs/x"; o.mkdir(parents=True); (o / "songs.json").write_text('[{"name": "a", "description": "d"}]'); (o / "old.mp3").write_text("old"); calm, urllib.request.urlopen = urllib.request.urlopen, lambda *a, **k: 1 / 0
try: music.online("x", str(o / "songs.json"))
except (SystemExit, ZeroDivisionError): pass
finally: urllib.request.urlopen = calm
assert (o / "songs.json").exists() and not (o / "old.mp3").exists() and [f.read_text() for f in o.glob("before-*/*")] == ["old"], sorted(map(str, o.rglob("*")))
if "real" in sys.argv:
    import urllib.request, importlib; importlib.reload(urllib.request); P.urllib.request = urllib.request; (T / "packs.json").write_text(LIST.read_text()); P.on("music"); print("fetched for real:", sorted(p.name for p in (P.KEPT / "music").iterdir()))
print(f"ok: {len(names)} skills in {len(d)} packs")
