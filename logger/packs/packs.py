"""Skill packs: skills by other people, fetched from their makers when you switch a pack on, at one exact version, with their licence. Your own skills are never touched.
packs.py list | on PACK | off PACK        a pack that is off costs nothing; each skill that is on adds one line to every chat"""
import hashlib, http.client, io, json, os, re, shutil, sys, tarfile, urllib.request, zlib
from pathlib import Path, PurePosixPath
HERE = Path(__file__).resolve().parent; KEPT = HERE / "kept"; ON = HERE / "on.txt"; LIMIT = 300 << 20
LICENCE = re.compile(r"^(licen[cs]e|copying)(\.\w+)?$", re.I)


def fetch(repo, commit, only=("",)):
    """{path: bytes} of that version: what lies in these folders, and the licence"""
    got = {}; total = 0
    with urllib.request.urlopen(f"https://codeload.github.com/{repo}/tar.gz/{commit}", timeout=60) as r, tarfile.open(fileobj=r, mode="r|gz") as t:
        for m in t:
            p = PurePosixPath(m.name)
            if not m.isfile() or ".." in p.parts or p.is_absolute() or len(p.parts) < 2: continue      # links and paths that lead out are left out
            f = "/".join(p.parts[1:])
            if not f.startswith(tuple(only)) and not LICENCE.match(f): continue
            total += m.size
            if total > LIMIT: raise ValueError(f"{repo} is larger than {LIMIT >> 20} MB")
            got[f] = t.extractfile(m).read()
    return got


def pick(files, path):
    """the files of one skill, with the licence of its maker"""
    one = {f[len(path) + 1:]: b for f, b in files.items() if f.startswith(path + "/")}
    if not any(LICENCE.match(f) for f in one):
        one.update({f: b for f, b in files.items() if LICENCE.match(f)})
    return one


def mark(one):
    h = hashlib.sha256()
    for f in sorted(one): h.update(f.encode() + b"\0" + hashlib.sha256(one[f]).digest())
    return h.hexdigest()


def packs(): return json.loads((HERE / "packs.json").read_text(encoding="utf-8"))
def switched(): return set(ON.read_text(encoding="utf-8").split()) if ON.exists() else set()


def kept(d): return {f.relative_to(d).as_posix(): f.read_bytes() for f in d.rglob("*") if f.is_file()} if (d / "SKILL.md").is_file() else {}


def on(name):
    """fetches what is missing or of another version than the one that was checked; all of the pack or nothing"""
    new = {}
    for repo, d in packs()[name]["from"].items():
        want = {s: v for s, v in d["skills"].items() if mark(kept(KEPT / name / s)) != v[1]}
        if not want: continue
        try: files = fetch(repo, d["commit"], [path + "/" for path, _ in want.values()])
        except (OSError, ValueError, EOFError, tarfile.TarError, zlib.error, http.client.HTTPException) as e: sys.exit(f"{repo} could not be fetched ({e}). Nothing was changed; try again later.")
        for s, (path, h) in want.items():
            new[s] = pick(files, path)
            if mark(new[s]) != h: sys.exit(f"{s} from {repo} is not the version that was checked. Nothing was changed.")
    for s, one in new.items():
        t = KEPT / name / (s + ".new"); shutil.rmtree(t, ignore_errors=True)
        for f, b in one.items(): (t / f).parent.mkdir(parents=True, exist_ok=True); (t / f).write_bytes(b)
        shutil.rmtree(KEPT / name / s, ignore_errors=True); os.replace(t, KEPT / name / s)
    ON.write_text("\n".join(sorted(switched() | {name})), encoding="utf-8")


def off(name):
    ON.write_text("\n".join(sorted(switched() - {name})), encoding="utf-8"); shutil.rmtree(KEPT / name, ignore_errors=True)


def place(plugin, claude):
    """puts the skills that are on into the plugin; one you have yourself stays the only one. Returns the names left out"""
    left = []; all_ = packs(); note = Path(plugin) / "packs.txt"; there = Path(plugin) / "skills"
    for n in note.read_text(encoding="utf-8").split() if note.exists() else []: shutil.rmtree(there / n, ignore_errors=True)      # what an earlier call put there
    put = []
    for name in sorted(switched() & set(all_)):
        for d in [HERE / "own" / s for s in all_[name].get("own", [])] + sorted(p for p in (KEPT / name).glob("*") if (p / "SKILL.md").is_file() and p.suffix != ".new"):
            if d.name in put: continue                                  # two packs that both need it
            if (Path(claude) / "skills" / d.name).exists() or (Path(plugin) / "skills" / d.name).exists(): left.append(d.name)
            else: shutil.copytree(d, there / d.name); put.append(d.name)
    if put or note.exists(): note.write_text("\n".join(put), encoding="utf-8")
    return left


def show():
    act = switched()
    for n, p in packs().items():
        k = len(p.get("own", [])) + sum(len(d["skills"]) for d in p["from"].values()); print(f"{'on ' if n in act else 'off'}  {n:8} {k:3} skills  {p['what']}")
        if p.get("own"): print("       by Claude+: " + ", ".join(p["own"]))
        for r, d in p["from"].items(): print(f"       from github.com/{r} ({d['licence']})")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace"); show() if sys.argv[1:] == ["list"] else print(__doc__ + "\nSwitch a pack with setup.py: python \"$HOME/.claude-plus/setup.py\" pack on NAME")
