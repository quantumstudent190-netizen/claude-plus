"""Skill packs: skills by other people, fetched from their makers when you switch a pack on, at one exact version, with their licence. Your own skills are never touched.
packs.py list | on PACK | off PACK        all are on after an install; skills that belong together share one line in every chat (groups.json), a pack that is off costs nothing"""
import hashlib, http.client, importlib.metadata, io, json, os, re, shutil, subprocess, sys, tarfile, urllib.request, zlib
from pathlib import Path, PurePosixPath
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "hooks"))
try: from say import T      # the person's language (hooks/say.py)
except ImportError: T = lambda text, *x: re.sub(r"\{(\d)\}", lambda m: str(x[int(m[1])]), text)      # this file alone: English
HERE = Path(__file__).resolve().parent; GROUPS = HERE / "groups.json"; KEPT = HERE / "kept"; ON = HERE / "on.txt"; REALISM = HERE / "realism.json"; LIMIT = 300 << 20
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
        except (OSError, ValueError, EOFError, tarfile.TarError, zlib.error, http.client.HTTPException) as e: sys.exit(T("{0} could not be fetched ({1}). Nothing was changed; try again later.", repo, e))
        for s, (path, h) in want.items():
            new[s] = pick(files, path)
            if mark(new[s]) != h: sys.exit(T("{0} from {1} is not the version that was checked. Nothing was changed.", s, repo))
    for s, one in new.items():
        t = KEPT / name / (s + ".new"); shutil.rmtree(t, ignore_errors=True)
        for f, b in one.items(): (t / f).parent.mkdir(parents=True, exist_ok=True); (t / f).write_bytes(b)
        shutil.rmtree(KEPT / name / s, ignore_errors=True); os.replace(t, KEPT / name / s)
    for s, (what, _) in packs()[name].get("program", {}).items(): program(s, what)
    ON.write_text("\n".join(sorted(switched() | {name})), encoding="utf-8")


def lacking():
    """packs that are on, but not all here: there was no net when they were to be fetched"""
    all_ = packs(); return [n for n in sorted(switched() & set(all_)) if any(not (KEPT / n / s / "SKILL.md").is_file() for d in all_[n]["from"].values() for s in d["skills"])]


def program(skill, what):
    """a skill that needs a program: it is installed too, for this Python. When that fails the skill stays and the way to do it by hand is said"""
    name, _, version = re.sub(r"\[.*?\]", "", what).partition("==")
    try: there = importlib.metadata.version(name) == version
    except importlib.metadata.PackageNotFoundError: there = False
    if there and shutil.which("ffmpeg"): return
    try: bad = subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--disable-pip-version-check", *(["--user"] if os.name == "nt" and sys.prefix == sys.base_prefix else []), what], capture_output=True, text=True, errors="replace", stdin=subprocess.DEVNULL, timeout=1200)
    except (OSError, subprocess.TimeoutExpired) as e: print(T("The program for the skill {0} could not be installed ({1}). By hand: python -m pip install \"{2}\"", skill, e, what)); return
    if bad.returncode: print(T("The program for the skill {0} could not be installed ({1}). By hand: python -m pip install \"{2}\"", skill, (bad.stderr.strip().splitlines() or ['pip said nothing'])[-1][:200], what))
    if shutil.which("ffmpeg"): return
    if os.name == "nt" and shutil.which("winget"):
        try:
            if not subprocess.run(["winget", "install", "-e", "--id", "Gyan.FFmpeg", "--silent", "--accept-package-agreements", "--accept-source-agreements"], capture_output=True, stdin=subprocess.DEVNULL, timeout=900).returncode: return
        except (OSError, subprocess.TimeoutExpired): pass
    print((T("The skill {0} also needs ffmpeg:", skill) + " ") + {"nt": "winget install Gyan.FFmpeg"}.get(os.name, "brew install ffmpeg" if sys.platform == "darwin" else "sudo apt install ffmpeg"))


def short(text, most=90):
    """the skill with a short description: a big collection would else fill every chat with its list. The skill itself stays whole"""
    head = re.match(r"---\r?\n(.*?\n)---\r?\n", text, re.S)
    if not head: return text
    old = re.search(r"^description:[ \t]*(.*(?:\n[ \t]+.*)*)", head[1], re.M)
    if not old: return text
    said = " ".join(re.sub(r"^[>|][+-]?\s", "", old[1].strip() + " ").split()).strip("\"' "); cut = said if len(said) <= most else said[:most].rsplit(" ", 1)[0] + " ..."
    new = re.sub(r"^when_to_use:.*(?:\n[ \t]+.*)*\n?", "", head[1].replace(old[0], "description: " + json.dumps(cut, ensure_ascii=False)), flags=re.M)
    return text[:head.start(1)] + new + text[head.end(1):]


def off(name):
    ON.write_text("\n".join(sorted(switched() - {name})), encoding="utf-8"); shutil.rmtree(KEPT / name, ignore_errors=True)


def place(plugin, claude):
    """puts the skills that are on into the plugin; one you have yourself stays the only one. Returns the names left out"""
    left = []; all_ = packs(); note = Path(plugin) / "packs.txt"; there = Path(plugin) / "skills"
    for n in note.read_text(encoding="utf-8").split() if note.exists() else []: shutil.rmtree(there / n, ignore_errors=True)      # what an earlier call put there
    put = {}
    for name in sorted(switched() & set(all_)):
        for d in [HERE / "own" / s for s in all_[name].get("own", [])] + sorted(p for p in (KEPT / name).glob("*") if (p / "SKILL.md").is_file() and p.suffix != ".new"):
            if d.name in put: continue                                  # two packs that both need it
            if (Path(claude) / "skills" / d.name).exists() or (Path(plugin) / "skills" / d.name).exists(): left.append(d.name)
            else:
                shutil.copytree(d, there / d.name, ignore=shutil.ignore_patterns("node_modules")); put[d.name] = d; f = there / d.name / "SKILL.md"; text = f.read_text(encoding="utf-8", errors="replace")
                if all_[name].get("short"): text = short(text)
                if d.name in all_[name].get("program", {}): text += f"\n\nOn this PC the command is `\"{Path(sys.executable).as_posix()}\" -m {all_[name]['program'][d.name][1]}`.\n"
                f.write_text(text, encoding="utf-8")
    real = json.loads(REALISM.read_text(encoding="utf-8"))      # every skill that models, paints or lights something points at the one about realism
    if real["skill"] in put or (Path(claude) / "skills" / real["skill"]).exists():
        for n in put:
            f = there / n / "SKILL.md"; text = f.read_text(encoding="utf-8", errors="replace")
            if n != real["skill"] and real["line"] not in text and belongs(n, real["in"]): f.write_text(f"{text.rstrip()}\n\n{real['line']}\n", encoding="utf-8")
    if put: put = group(there, put, Path(claude) / "skills")
    if put or note.exists(): note.write_text("\n".join(put), encoding="utf-8")
    return left


def about(text):
    m = re.match(r"\ufeff?---\r?\n(.*?\n)---", text, re.S); d = m and re.search(r"^description:[ \t]*(.*(?:\n[ \t]+.*)*)", m[1], re.M)
    if not d: return ""
    if d[1].startswith('"'):
        try: return json.loads(d[1])
        except ValueError: pass
    return " ".join(re.sub(r"^[>|][+-]?\s", "", d[1] + "\n").split()).strip("\"' ")


def belongs(n, names): return any(n == p or p[0] == "@" and (n.startswith(p[1:]) or n.endswith(p[1:])) for p in names)      # "@x" = begins or ends with x


def group(there, put, theirs):
    """skills that belong together stand as ONE in the list of every chat: LEAD/parts/NAME/GUIDE.md holds each one whole. Returns the names that stand in the list"""
    names = set(put)
    for lead, g in json.loads(GROUPS.read_text(encoding="utf-8")).items():
        new, home = g.get("new"), there / lead
        parts = [n for n in sorted(put) if n in names and n != lead and n not in g.get("not", []) and belongs(n, g["parts"])]
        if not parts or (lead not in names if not new else len(parts) < 2 or (theirs / lead).exists() or (home.exists() and lead not in names)): continue      # no home for them: they stay as they are
        if new and lead in names: parts.insert(0, lead)
        box = there / (lead + ".parts"); lines = []
        for n in parts:
            shutil.move(there / n, box / n); names.discard(n); f = box / n / "SKILL.md"; text = f.read_text(encoding="utf-8", errors="replace"); lines.append((n, about(text).replace("|", "/"))); f.rename(box / n / "GUIDE.md")
        for f in box.rglob("*.md"):
            t = f.read_text(encoding="utf-8", errors="surrogateescape"); n = f.relative_to(box).parts[0]
            u = re.sub(r"((?:\.\./)+(?:(?:" + "|".join(map(re.escape, parts)) + r")/)?)SKILL\.md", r"\1GUIDE.md", t).replace("${CLAUDE_SKILL_DIR}", put[n].as_posix())      # only a skill of its own gets that word filled in
            if u != t: f.write_text(u, encoding="utf-8", errors="surrogateescape")
        home.mkdir(exist_ok=True); shutil.move(box, home / "parts"); f = home / "SKILL.md"
        if new: text = f"---\nname: {lead}\ndescription: {json.dumps(new['description'], ensure_ascii=False)}\n---\n\n# {new['title']}\n\n{new['first']}\n"
        else:
            text = f.read_text(encoding="utf-8"); m = re.search(r"^description:[ \t]*.*(?:\n[ \t]+.*)*", text, re.M); text = text[:m.start()] + "description: " + json.dumps(f"{about(text)} {g['also']}", ensure_ascii=False) + text[m.end():]
        f.write_text(text.rstrip() + "\n\n## The parts\nEach is a whole guide with its files beside it: the command of Claude+ `guide NAME` gives it, `guide NAME FILE` a file of it (in this folder: `parts/NAME/GUIDE.md`). Read only the one or two you need. Where a text says \"skill NAME\" or \"/NAME\" and NAME is not in your list, that file is meant.\n\n| Part | For |\n|---|---|\n" + "".join(f"| `{n}` | {a if len(a) <= 170 else a[:170].rsplit(' ', 1)[0] + ' ...'} |\n" for n, a in lines), encoding="utf-8"); names.add(lead)
    return sorted(names)


def show():
    act = switched()
    for n, p in packs().items():
        k = len(p.get("own", [])) + sum(len(d["skills"]) for d in p["from"].values()); print(f"{'on ' if n in act else 'off'}  {n:8} {k:3} skills  {p['what']}")
        if p.get("own"): print(("       " + T("by Claude+:") + " ") + ", ".join(p["own"]))
        for r, d in p["from"].items(): print(("       " + T("from github.com/{0} ({1})", r, d['licence'])))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace"); show() if sys.argv[1:] == ["list"] else print(__doc__ + ("\n" + T("Switch a pack with setup.py: python \"$HOME/.claude-plus/setup.py\" pack on NAME")))
