"""The whole Claude setup of this PC, for a cloud session.
cloud.py push [REPO]     on the PC: copies the setup into your own PRIVATE repo on GitHub (claude-setup), made if it is not there
cloud.py out FOLDER      on the PC: only the copy, into FOLDER (a git folder keeps its .git)
cloud.py seen            on the PC, every 5 minutes by the watchdog: notes the time at the repo, so that the cloud knows the PC is on;
                         and every 30 minutes a push by itself. Only after your own first push. How it went: ~/.claude/cloud/last.txt
cloud.py pc              in the cloud: is the PC on?
cloud.py check           in the cloud: runs every command, hook and tool server of the setup once and says what works there
cloud.py in FOLDER       in the cloud: puts it into the home folder there, with the paths of that machine
Only what stands in TAKE goes along, and only text files: sign-ins, cookies, keys, data bases and chats cannot slip in."""
import hashlib, io, json, os, re, shutil, sqlite3, subprocess, sys, tarfile, time, urllib.request
from pathlib import Path
HOME = Path(os.environ.get("CLAUDEPLUS_HOME") or Path.home())
# folder under the home folder, and how deep: "**" = everything in it, "*" = only the files right there
TAKE = [(".claude", n) for n in ("CLAUDE.md", "GUIDE.md", "MEMORY-MAP.md")] + [(f".claude/{d}", "**") for d in ("rules-on-demand", "claude-plus", "agents", "commands", "output-styles", "skills", "hooks", "packs", "plus", "launch-watch", "tools")] \
     + [(f".claude/{d}", "*") for d in ("logger", "mind", "improve", "jobs", "kaggle", "watchdog")] + [(".claude-plus", "**")]
TEXT = {".md", ".py", ".json", ".ts", ".tsx", ".js", ".mjs", ".cjs", ".sh", ".txt", ".html", ".css", ".toml", ".yml", ".yaml", ".csv", ".svg", ".glsl", ".lua", ".luau"}
SKIP = {"node_modules", "__pycache__", ".git", "synced", "out", "backups", "python", "node", "browser", "model", "live", "quiet-live", "venv", ".venv", "site-packages", "realbrowser", "gunwale-profiles", "net-history", "brain-lab"}
STATE = re.compile(r"(^|/)(door|live|registry|issues|seen|state|containers-\w+|installed|heavy|cookies?|credentials?|secrets?|tokens?)\.json$|\.(key|pem|log|db)$|(^|/)\.env|private-words|(^|/)token\.\w+$|PERMANENT\.md$|(keys|recovery)[\w-]*\.md$", re.I)
SECRET = re.compile(r"-----BEGIN (?:[A-Z]+ )*PRIVATE KEY-----\s*[A-Za-z0-9+/]{20}|\b(?:sk-(?:ant-|proj-)?[A-Za-z0-9_-]{20,}|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_\w{30,}|glpat-[\w-]{18,}|xox[abprs]-[\w-]{12,}|AKIA[0-9A-Z]{16}|AIza[\w-]{35}|ya29\.[\w-]{20,}|KGAT_\w{16,}|hf_[A-Za-z0-9]{30,}|npm_[A-Za-z0-9]{36}|[sr]k_live_\w{16,})"
                    r"""|(?i:\b(?:password|passwd|secret|api_?key|access_?token|auth_?token|cookie)\b["']?\s*[:=]\s*["'][^"'\s{}<>$%]{8,}["'])""")
LIMIT = 12_000_000
# the reading browser for this machine: the same file as in setup.py (test_cloud.py compares)
OBSCURA = ("https://github.com/h4ckf0r0day/obscura/releases/download/v0.2.9/obscura-x86_64-linux.tar.gz", "c96b3997f6a9993b113d3f680d4c0799583dace51bc6329803b34d9ec9c71b25")
OB = "/root/.claude/tools/obscura/obscura"


def files():
    """every file that goes along: (path, its place under the home folder)"""
    for folder, how in TAKE:
        top = HOME / folder
        found = [top / how] if "*" not in how else top.rglob("*") if how == "**" else top.glob("*")
        for f in found:
            rel = f.relative_to(HOME).as_posix()
            if f.is_file() and not f.is_symlink() and f.suffix.lower() in TEXT and not SKIP & set(rel.split("/")[1:-1]) and not STATE.search(rel): yield f, rel
    for f in (HOME / ".claude/projects").glob("*/memory/*.md"):
        if not STATE.search(f.name): yield f, f.relative_to(HOME).as_posix()


def settings():
    """the person's settings without what belongs to this PC: allowed tools and the permission mode are chosen anew in the cloud"""
    s = json.loads((HOME / ".claude/settings.json").read_text(encoding="utf-8-sig")) if (HOME / ".claude/settings.json").exists() else {}
    p = s.get("permissions", {}); s["permissions"] = {k: p[k] for k in ("deny", "ask") if k in p}
    return s


def servers():
    """own tool servers: those with a Python or node program can run anywhere, a Windows program needs the PC"""
    p = HOME / ".claude.json"; all_ = json.loads(p.read_text(encoding="utf-8-sig")).get("mcpServers", {}) if p.exists() else {}
    for c in all_.values():
        if re.search(r"(^|[\\/])obscura(\.exe)?$", str(c.get("command", "")), re.I): c["command"] = OB
    there = {n: {k: v for k, v in c.items() if k not in ("headers",)} for n, c in all_.items() if c.get("type", "stdio") != "stdio" or re.search(r"(^|[\\/])(python3?|node|npx|uvx|obscura)(\.exe)?$", str(c.get("command", "")), re.I)}
    return there, sorted(set(all_) - set(there))


def identities():
    """the browser names that the tool servers ask for: their files hold sign-ins and stay on the PC, so the cloud makes empty ones"""
    return sorted({a[i + 1] for c in servers()[0].values() if c.get("command") == OB for a in [c.get("args", [])] for i in range(len(a) - 1) if a[i] == "--identity"})


def notebook(to):
    """goals and standing facts of the notebook as text. A row that speaks of a password or holds a key stays here"""
    rows = {}
    for d in (".claude", ".claude-plus"):
        p = HOME / d / "logger/logger.db"
        if not p.exists(): continue
        c = sqlite3.connect(f"file:{p.as_posix()}?mode=ro", uri=True)
        for t in ("goals", "state"):
            try: q = c.execute(f"SELECT * FROM {t}")
            except sqlite3.OperationalError: continue
            names = [x[0] for x in q.description]
            rows[t] = [names] + [list(r) for r in q if not SECRET.search(x := " ".join(map(str, r))) and not re.search(r"(?i)passw|senha|passwort|recovery code", x) and not (t == "state" and r[0] in ("account", "timer"))]
        c.close(); (to / "notebook.json").write_bytes((json.dumps({"place": f"{d}/logger/logger.db", "rows": rows}, ensure_ascii=False)).encode("utf-8")); return


def open_notebook(frm, was):
    """into the notebook of this machine, as long as that has no goals of its own"""
    f = frm / "notebook.json"
    if not f.exists(): return
    d = json.loads(f.read_text(encoding="utf-8")); p = HOME / d["place"]; prog = p.parent / "logger.py"
    if prog.exists(): subprocess.run([sys.executable, str(prog), "goals"], capture_output=True, timeout=60, stdin=subprocess.DEVNULL)      # it makes its own tables
    if not p.exists(): return
    c = sqlite3.connect(p, timeout=20)
    with c:
        if not c.execute("SELECT count(*) FROM goals").fetchone()[0]:
            for t, (names, *rows) in d["rows"].items(): c.executemany(f"INSERT OR IGNORE INTO {t} ({','.join(names)}) VALUES ({','.join('?' * len(names))})", [[here(x, was) if isinstance(x, str) else x for x in r] for r in rows])
    c.close()


def tools():
    """in the cloud, beside the first round: what the tools need on this machine. Each piece alone: one that fails is written down and stops no other"""
    log = open(HOME / ".claude/cloud-tools.log", "w", encoding="utf-8")
    def one(name, f):
        try: f(); print(name, "ok", file=log, flush=True)
        except Exception as e: print(name, "FAILED", str(e)[:300], file=log, flush=True)
    def run(*a, **k):
        r = subprocess.run(a, capture_output=True, text=True, timeout=240, stdin=subprocess.DEVNULL, **k)
        if r.returncode: raise OSError(r.stderr[-300:])
    def obscura():
        data = urllib.request.urlopen(OBSCURA[0], timeout=120).read()
        if hashlib.sha256(data).hexdigest() != OBSCURA[1]: raise OSError("not the file we checked")
        with tarfile.open(fileobj=io.BytesIO(data)) as t: t.extractall(Path(OB).parent, filter="data")
        if not Path(OB).exists(): raise OSError("the download holds no obscura")
    for p in sorted((HOME / ".claude/tools").glob("*/package-lock.json")): one(p.parent.name, lambda: run("npm", "ci", "--no-fund", "--no-audit", cwd=p.parent))
    one("obscura", obscura)
    for n in identities():
        if not (HOME / ".config/obscura/identities" / n / "identity.json").exists(): one(f"browser name {n}", lambda: run(OB, "identity", "add", n))
    if (HOME / ".claude-plus/setup.py").exists(): one("browsers of Claude+", lambda: run(sys.executable, str(HOME / ".claude-plus/setup.py"), "browser", "on"))
    (HOME / ".claude/cloud-tools").write_text("1")      # the servers wait for it
    for m in ("psutil", "kaggle", "claude-real-video"): one(m, lambda: run(sys.executable, "-m", "pip", "install", "-q", "--break-system-packages", m))
    log.close()


def out(to):
    to = Path(to); body = to / "home"
    if to.exists() and any(to.iterdir()) and not (to / "setup.json").exists() and {p.name for p in to.iterdir()} - {".git", "README.md"}: sys.exit(f"{to} holds other things. Nothing was written.")
    new = to / "home.new"; shutil.rmtree(new, ignore_errors=True); n = size = 0; left = []
    def put(rel, text):
        nonlocal n, size
        if SECRET.search(text): left.append(f"{rel}: looks like a key or password"); return
        f = new / rel; f.parent.mkdir(parents=True, exist_ok=True); f.write_bytes(text.encode("utf-8")); n += 1; size += len(text)
    for f, rel in files():
        if f.stat().st_size > LIMIT: left.append(f"{rel}: over 12 MB"); continue
        try: put(rel, f.read_bytes().decode("utf-8-sig").replace("\r\n", "\n"))
        except UnicodeDecodeError: left.append(f"{rel}: no plain text")
    there, pc = servers(); put(".claude/settings.json", json.dumps(settings(), indent=1, ensure_ascii=False)); put(".claude.json", json.dumps({"mcpServers": there}, indent=1, ensure_ascii=False))
    shutil.rmtree(body, ignore_errors=True); new.rename(body)
    was = {"home": HOME.as_posix(), "python": Path(sys.executable).as_posix()}; start(to, body, was, there); notebook(to)
    (to / "setup.json").write_bytes((json.dumps({"home": HOME.as_posix(), "python": Path(sys.executable).as_posix(), "files": n, "left out": left, "servers that need the PC": pc}, indent=1, ensure_ascii=False)).encode("utf-8"))
    shutil.copy2(__file__, to / "cloud.py"); print(f"{n} files, {size / 1e6:.1f} MB. Left out: {len(left)}. Need the PC: {', '.join(pc) or 'none'}"); return left


def start(to, body, was, there):
    """the repo itself: whoever picks it for a cloud session gets the whole setup without typing anything. The home folder there is always /root"""
    shutil.rmtree(to / "addons", ignore_errors=True); mods = []
    for p in sorted(body.rglob(".claude-plugin/plugin.json")):
        h = p.parent.parent / "hooks/hooks.json"
        if not h.exists() or "modules" not in json.loads(h.read_text(encoding="utf-8")): continue
        d = to / "addons" / p.parent.parent.name; mods.append(d.name)
        for f in p.parent.parent.rglob("*"):
            if f.is_file(): t = d / f.relative_to(p.parent.parent); t.parent.mkdir(parents=True, exist_ok=True); t.write_bytes((here(f.read_text(encoding="utf-8"), was, "/root", f"/home/user/{to.name}/wait")).encode("utf-8"))
    (to / "wait").write_bytes(("#!/bin/sh\n# an add-on can be quicker than the files it needs\ni=0; while [ ! -e /root/.claude/cloud-ready ] && [ $i -lt 150 ]; do sleep 0.1; i=$((i+1)); done; exec python3 \"$@\"\n").encode("utf-8"))
    def put(name, d): f = to / name; f.parent.mkdir(exist_ok=True); f.write_bytes((json.dumps(d, indent=1, ensure_ascii=False)).encode("utf-8"))
    put(".claude/settings.json", {**({"env": {"CLAUDE_CODE_PLUGIN_DIRS": ":".join(f"/home/user/{to.name}/addons/{m}" for m in mods)}} if mods else {}),
        "hooks": {"SessionStart": [{"hooks": [{"type": "command", "timeout": 120, "command": '[ "$CLAUDE_CODE_REMOTE" != true ] || python3 "$CLAUDE_PROJECT_DIR/cloud.py" in "$CLAUDE_PROJECT_DIR"'}]}],
                  "UserPromptSubmit": [{"hooks": [{"type": "command", "timeout": 20, "command": '[ "$CLAUDE_CODE_REMOTE" != true ] || python3 "$CLAUDE_PROJECT_DIR/cloud.py" pc'}]}]}})
    wait = "i=0; while [ ! -e /root/.claude/cloud-tools ] && [ $i -lt 90 ]; do sleep 1; i=$((i+1)); done; exec \"$@\""      # a server starts before its files are there
    put(".mcp.json", {"mcpServers": {n: {**c, "command": "sh", "args": ["-c", wait, "sh", *[here(str(x), was, "/root", "python3") for x in [c["command"], *c.get("args", [])]]]} if "command" in c else c for n, c in there.items()}})


ABOUT = "My Claude setup, for cloud sessions."


def sh(*a, **k): return subprocess.run(a, capture_output=True, text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, timeout=300, creationflags=0x08000000 if os.name == "nt" else 0, **k)


def seen():
    """the time goes into the description of the private repo: nothing is committed, and the cloud may read it"""
    for f in (HOME / ".claude/cloud").glob("*/setup.json"):
        repo = json.loads(f.read_text(encoding="utf-8")).get("repo")
        if repo: r = sh("gh", "api", "-X", "PATCH", f"repos/{repo}", "-f", f"description={ABOUT} PC seen {time.strftime('%Y-%m-%dT%H:%M', time.gmtime())}Z", "--silent"); r.returncode and print(r.stderr.strip()[:200], file=sys.stderr)


def auto():
    """by itself, never in the way: nothing happens before the person's own first push, and a failure is only written down"""
    d = HOME / ".claude/cloud"; last = d / "last.txt"
    if not any(d.glob("*/setup.json")): return
    def note(t): last.write_text(time.strftime("%Y-%m-%d %H:%M ") + t.strip()[:400] + "\n", encoding="utf-8")
    try:
        seen()
        if last.exists() and 0 <= time.time() - last.stat().st_mtime < 1800: return
        for f in d.glob("*/setup.json"):
            if repo := json.loads(f.read_text(encoding="utf-8")).get("repo"): push(repo); note("up to date: " + repo)
    except SystemExit as e: note(f"NOT sent: {e}")
    except (OSError, ValueError, subprocess.SubprocessError) as e: note(f"NOT sent: {type(e).__name__}: {e}")


def state(text, now):
    """on, off or not known, from the time in the description"""
    m = re.search(r"PC seen (\d{4}-\d\d-\d\dT\d\d:\d\d)Z", text or "")
    if not m: return "The person's PC: not known. Try the tool that reaches their computer; no such tool or no answer = it cannot be used now."
    import calendar
    mins = int((now - calendar.timegm(time.strptime(m[1], "%Y-%m-%dT%H:%M"))) // 60)
    if mins <= 12: return f"The person's PC: ON (signal {max(mins, 0)} min ago). For work on it use the tool that reaches their computer; that tool not there or refused = the Claude app is closed or the bridge is switched off."
    return f"The person's PC: OFF or without internet (last signal {mins} min ago, {m[1].replace('T', ' ')} UTC). Do not plan on it: do what goes here, and say what waits for the PC."


def pc():
    try: r = sh("gh", "api", "repos/" + json.loads(Path(__file__).with_name("setup.json").read_text(encoding="utf-8"))["repo"], "-q", ".description"); text = r.stdout if r.returncode == 0 else ""
    except (OSError, ValueError, KeyError, subprocess.SubprocessError): text = ""
    print(state(text, time.time()))


def check():
    """each piece is taken from the setup itself, so none can be forgotten. Commands that need words or change something are only looked up"""
    if os.environ.get("CLAUDE_CODE_REMOTE") != "true": sys.exit("This check is for a cloud session: it starts every hook, and on a PC they would act on real chats.")
    bad = []; say = lambda ok, name, why="": (print(("ok      " if ok else "FAILED  ") + name + (": " + why.strip().replace("\n", " ")[-200:] if why and not ok else ""), flush=True), ok or bad.append(name))
    def run(cmd, text="{}", shell=False):
        try: r = subprocess.run(cmd, input=text, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90, shell=shell); return r.returncode, r.stdout, r.stderr
        except (OSError, subprocess.SubprocessError) as e: return 99, "", str(e)
    for d in (".claude", ".claude-plus"):
        c = HOME / d / "hooks/commands.py"
        if not c.exists(): continue
        code, text, err = run([sys.executable, str(c), "list"]); say(code == 0, "the list of commands", err)
        sys.path.insert(0, str(c.parent)); import commands
        for n, (_, _, least, _, prog, _) in commands.C.items():
            if least or not prog or n in ("account", "backup"): print(f"only looked up  /{n}"); continue
            code, _, err = run([sys.executable, str(c), "run", n, "cloud-check"], ""); say(code == 0, f"/{n}", err)
    f = HOME / ".claude/settings.json"; s = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    for cmd in sorted({h["command"] for g in s.get("hooks", {}).values() for x in g for h in x["hooks"] if h.get("command")}): code, _, err = run(cmd, shell=True); say(code in (0, 2) and "Traceback" not in err, "hook " + " ".join(re.findall(r"[\w.-]+\.(?:py|sh|js)(?: \w+)?", cmd))[-80:], err)
    f = HOME / ".claude.json"; hello = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "check", "version": "1"}}}) + "\n"
    for n, c in (json.loads(f.read_text(encoding="utf-8")).get("mcpServers", {}) if f.exists() else {}).items():
        if "command" not in c: continue
        try:
            p = subprocess.Popen([c["command"], *c.get("args", [])], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env={**os.environ, **c.get("env", {})}, text=True, encoding="utf-8")
            import threading; t = threading.Timer(60, p.kill); t.start(); p.stdin.write(hello); p.stdin.flush(); line = p.stdout.readline(); t.cancel(); p.kill(); say('"result"' in line, "server " + n, line or "no answer")
        except OSError as e: say(False, "server " + n, str(e))
    print("needs the PC: " + ", ".join(json.loads(Path(__file__).with_name("setup.json").read_text(encoding="utf-8")).get("servers that need the PC", [])) if Path(__file__).with_name("setup.json").exists() else ""); print("ALL OK" if not bad else f"{len(bad)} FAILED"); return bad


def push(name="claude-setup"):
    """one push at a time: a second one would take the files away from under the first"""
    lock = HOME / ".claude/cloud/push.lock"; lock.parent.mkdir(parents=True, exist_ok=True)
    if lock.exists() and time.time() - lock.stat().st_mtime > 1800: lock.unlink(missing_ok=True)      # left behind by a push that was cut off
    try: os.close(os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
    except FileExistsError: sys.exit("Another push is running. Nothing was sent; try again in a minute.")
    try: push_(name)
    finally: lock.unlink(missing_ok=True)


def push_(name):
    if not shutil.which("git"): sys.exit("Git is not on this computer. The cloud sync needs it: get it from git-scm.com. All else of Claude+ works without it.")
    if not shutil.which("gh") or sh("gh", "auth", "status").returncode: sys.exit("GitHub's program gh is not there or not signed in. Get it from cli.github.com, then type: gh auth login")
    repo = name if "/" in name else sh("gh", "api", "user", "-q", ".login").stdout.strip() + "/" + name; d = HOME / ".claude/cloud" / repo.split("/")[1]
    see = sh("gh", "repo", "view", repo, "--json", "isPrivate", "-q", ".isPrivate")
    if see.returncode: 
        if (r := sh("gh", "repo", "create", repo, "--private", "--description", ABOUT)).returncode: sys.exit(r.stderr)
        see = sh("gh", "repo", "view", repo, "--json", "isPrivate", "-q", ".isPrivate")
    if see.stdout.strip() != "true": sys.exit(f"{repo} is not private. Nothing was sent.")
    if not (d / ".git").exists(): d.parent.mkdir(parents=True, exist_ok=True); r = sh("gh", "repo", "clone", repo, str(d)); r.returncode and sys.exit(r.stderr)
    out(d); f = d / "setup.json"; f.write_bytes((json.dumps({**json.loads(f.read_text(encoding="utf-8")), "repo": repo}, indent=1, ensure_ascii=False)).encode("utf-8")); seen(); g = lambda *a: sh("git", "-C", str(d), "-c", "user.name=claude-plus", "-c", "user.email=claude-plus@users.noreply.github.com", "-c", "core.autocrlf=false", *a)
    g("add", "-A"); g("add", "--chmod=+x", "wait"); new = g("commit", "-qm", "The setup of my PC").returncode == 0
    if (r := g("push", "-q", "origin", "HEAD:main")).returncode: sys.exit("GitHub did not take it. Your last copy there stays as it was. " + r.stderr.strip()[-300:])
    print(f"{repo} (private) is up to date." + ("" if new else " Nothing had changed."))


def here(text, was, home=None, python=None):
    """the paths of the PC become the paths of this machine, in every way of writing them"""
    text = re.sub(r'(?i)' + re.escape(was["python"]).replace("/", r"(?:/|\\\\|\\)"), lambda m: python or Path(sys.executable).as_posix(), text)
    return re.sub(r"(?i)" + re.escape(was["home"]).replace("/", r"(?:/|\\\\|\\)") + r"((?:(?:/|\\\\|\\)[\w.+-]+)*)", lambda m: (home or HOME.as_posix()) + re.sub(r"\\+", "/", m[1]), text)


def in_(frm):
    frm = Path(frm); was = json.loads((frm / "setup.json").read_text(encoding="utf-8")); n = 0
    for f in sorted((frm / "home").rglob("*")):
        if not f.is_file(): continue
        rel = f.relative_to(frm / "home").as_posix(); text = here(f.read_text(encoding="utf-8"), was)
        rel = re.sub(r"^\.claude/projects/[^/]+/memory/", lambda m: m[0].replace(re.sub(r"\W", "-", was["home"]), re.sub(r"\W", "-", HOME.as_posix())), rel); t = HOME / rel
        if rel in (".claude/settings.json", ".claude.json"):      # what the cloud wrote there itself stays
            old = json.loads(t.read_text(encoding="utf-8")) if t.exists() else {}; new = json.loads(text)
            if rel == ".claude/settings.json" and os.environ.get("CLAUDE_CODE_REMOTE") == "true" and Path(os.environ.get("CLAUDE_PROJECT_DIR") or "/").resolve() != frm.resolve():      # an empty session: the repo's own hooks do not count there
                new = join(new, {"hooks": {"UserPromptSubmit": [{"hooks": [{"type": "command", "timeout": 20, "command": f'python3 "{frm.resolve().as_posix()}/cloud.py" pc'}]}]}})
            text = json.dumps(join(old, new), indent=1, ensure_ascii=False)
        t.parent.mkdir(parents=True, exist_ok=True); tmp = t.with_name(t.name + ".new"); tmp.write_bytes(text.encode("utf-8")); os.replace(tmp, t); n += 1
        if t.suffix == ".sh": t.chmod(0o755)
    open_notebook(frm, was); first = not (HOME / ".claude/cloud-ready").exists(); (HOME / ".claude/cloud-ready").write_text("1")
    if first and os.environ.get("CLAUDE_CODE_REMOTE") == "true": subprocess.Popen([sys.executable, str(frm / "cloud.py"), "tools"], start_new_session=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if not shutil.which("python") and os.name != "nt": (Path("/usr/local/bin/python")).symlink_to(sys.executable)
    print(f"{n} files are in place under {HOME}"); return n


def join(a, b):
    """b into a: groups are joined, lists get what is missing, a single value of a stays"""
    if isinstance(a, dict) and isinstance(b, dict): return {**a, **{k: join(a[k], v) if k in a else v for k, v in b.items()}}
    if isinstance(a, list) and isinstance(b, list): return a + [x for x in b if x not in a]
    return a


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] not in ("push", "out", "in", "tools", "seen", "pc", "check") or len(a) != (1 if a[0] in ("tools", "seen", "pc", "check") else 2) and not (a[0] == "push" and len(a) == 1): sys.exit(__doc__)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace"); {"push": push, "out": out, "in": in_, "tools": tools, "seen": auto, "pc": pc, "check": check}[a[0]](*a[1:])
