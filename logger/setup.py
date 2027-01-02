"""Claude+ in its own folder (~/.claude-plus), switched on as one Claude Code plugin. Your own ~/.claude files are not replaced.
setup.py install | uninstall [--all] | on NAME | off NAME | parts | browser on|off | watchdog on|off | update | autoupdate on|off | pack list | pack on|off NAME        CLAUDEPLUS_HOME (tests): use that home folder instead"""
import contextlib, hashlib, http.client, io, json, os, platform, re, secrets, shutil, sqlite3, subprocess, sys, tarfile, tempfile, time, urllib.request, zipfile
from pathlib import Path

ROOT = Path(os.environ.get("CLAUDEPLUS_HOME") or Path.home())
PLUS, CLAUDE = ROOT / ".claude-plus", ROOT / ".claude"
SRC = Path(__file__).resolve().parent
sys.path.append(str(SRC / "hooks")); from say import T      # the person's language
CODE = ("logger", "hooks", "jobs", "watchdog", "mind", "browser", "improve", "kaggle", "packs")
YOURS = {"hooks/directives.md"}                       # files you write in: never replaced
VERSION = "3.6.0.1"
OURS = ("claude-plus@claude-plus", "plus-quiet@claude-plus")      # the add-on has its own name: Claude Code keeps names like ours for itself when a plugin brings a module
WINDOWS = os.name == "nt"; EXE = ".exe" if WINDOWS else ""
HERE_ = ("windows" if WINDOWS else "macos" if sys.platform == "darwin" else "linux") + ("-arm64" if platform.machine().lower() in ("arm64", "aarch64") and not WINDOWS else "-x64")
OBSCURA, CLICKS = {      # the same version for each system, from their makers
    "windows-x64": (("https://github.com/h4ckf0r0day/obscura/releases/download/v0.2.9/obscura-x86_64-windows.zip", "3f0b770e5eee4aa2f3de8c0fff871cab47f5ec3c315312f7659b420acc9554e9"), ("https://github.com/Hansolox80/gunwale/releases/download/v1.0.0-beta.7.1/gunwale-v1.0.0-beta.7.1-windows-x64.exe", "fecfe8241fbe69c8b94e9fcbae7ae7455a2d437f404d4d03a31eca7940aca82e")),
    "linux-x64": (("https://github.com/h4ckf0r0day/obscura/releases/download/v0.2.9/obscura-x86_64-linux.tar.gz", "c96b3997f6a9993b113d3f680d4c0799583dace51bc6329803b34d9ec9c71b25"), ("https://github.com/lexmount/moli/releases/download/v1.1.35/moli-x86_64-unknown-linux-gnu.tar.gz", "e159031746519639418e8f608d7fd5eb87000832e8298bdd3ba1896f106b7df0")),
    "linux-arm64": (("https://github.com/h4ckf0r0day/obscura/releases/download/v0.2.9/obscura-aarch64-linux.tar.gz", "ef709abd0ebe8f1c777c8bf6b143420a9469a4982e3426f3eb626adcf029a527"), ("https://github.com/lexmount/moli/releases/download/v1.1.35/moli-aarch64-unknown-linux-gnu.tar.gz", "9145a555f9cc2134d50cd3df8fe05a2cef3d83306a61341eb1a328ee185e3453")),
    "macos-x64": (("https://github.com/h4ckf0r0day/obscura/releases/download/v0.2.9/obscura-x86_64-macos.tar.gz", "0d5a69b6a6cdecb3632df354962fe539f51640b8e0b8f79476a9134ceab817ef"), ("https://github.com/lexmount/moli/releases/download/v1.1.35/moli-x86_64-apple-darwin.tar.gz", "94a5b2e43ace566524c18c8d41ed793d9178d324d6c860644164112c436775e3")),
    "macos-arm64": (("https://github.com/h4ckf0r0day/obscura/releases/download/v0.2.9/obscura-aarch64-macos.tar.gz", "4b3dbc9326c935954c6e7f7f119d5e0919b7e9c8647e713f415b87bd036813ca"), ("https://github.com/lexmount/moli/releases/download/v1.1.35/moli-aarch64-apple-darwin.tar.gz", "ecf4d74bfef27025376b2682b0a84b92ca82251b9c43a44f519b42620fe60dae"))}[HERE_]
DATA = re.compile(r"\.(db|db-wal|db-shm|key|log|err|part|exit|bak[\w-]*)$|^(live|registry|containers-now|containers-known|issues)\.json$|^token\.", re.I)      # what a used copy wrote itself: never put over the person's own
OWN = re.compile(r"packs/(kept/|on\.txt)|kaggle/(ds|k|out)/|kaggle/settings\.json")
hash_ = lambda b: hashlib.sha256(b).hexdigest()


def read(p):
    if not p.exists(): return {}
    try: d = json.loads(p.read_text(encoding="utf-8-sig") or "{}")
    except ValueError as e: sys.exit(T("{0} is not valid JSON ({1}). Nothing was changed; repair it and run this again.", p, e))
    if not isinstance(d, dict): sys.exit(T("{0} does not hold a JSON object. Nothing was changed.", p))
    return d


def keep(p):
    """a copy of what is there now; a copy is never written over"""
    b, n = Path(f"{p}.bak-claudeplus"), 1
    while b.exists() and b.read_bytes() != p.read_bytes(): n += 1; b = Path(f"{p}.bak-claudeplus-{n}")
    if not b.exists(): shutil.copy2(p, b)


def writable():
    """a settings file that is protected is found out before anything is changed, never in the middle"""
    for f in (CLAUDE / "settings.json", ROOT / ".claude.json"):
        if f.exists() and not os.access(f, os.W_OK): sys.exit(T("{0} is read-only. Nothing was changed; make it writable and run this again.", f))


def save(p, d):
    if p.is_symlink(): p = p.resolve()      # a settings file that lives elsewhere (dotfiles) stays a link
    p.parent.mkdir(parents=True, exist_ok=True)
    if p.exists(): keep(p)
    t = Path(f"{p}.tmp-claudeplus"); t.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8"); os.replace(t, p)


CHANGED = None      # while a big change is at work: {path: what stood there before}, and what is to be cleared away at its end


@contextlib.contextmanager
def whole():
    """everything written with put() in here comes, or nothing: when one step fails, all files go back to how they were"""
    global CHANGED
    if CHANGED is not None: yield; return                         # part of a bigger change
    CHANGED = was, after = {}, []
    try:
        yield
        for f in after:
            with contextlib.suppress(OSError): f()                # an old file somebody holds may stay
    except BaseException:
        for p, old in was.items():
            try:
                if old is None: p.unlink(missing_ok=True)
                elif p.read_bytes() != old: t = Path(f"{p}.tmp-claudeplus"); t.write_bytes(old); swap(t, p)
            except OSError: print(T("{0} could not be put back. Run the install line again.", p))
        raise
    finally: CHANGED = None


def put(files):
    """{path: bytes}, while chats are at work: every reader finds a file whole, the old or the new one, never a half. First all are written beside their places, then they change places in one go"""
    ready, p = [], None
    with whole():
        try:
            for p, new in files.items():
                if p.is_file() and p.read_bytes() == new: continue
                p.parent.mkdir(parents=True, exist_ok=True); t = Path(f"{p}.tmp-claudeplus{os.getpid()}"); ready.append((t, p)); t.write_bytes(new)
                if p.exists() and not WINDOWS: shutil.copymode(p, t)
            for t, p in ready: CHANGED[0].setdefault(p, p.read_bytes() if p.is_file() else None); swap(t, p)
        except OSError as e:                                       # one file is held or the disk is full: never half of one version and half of another
            for t, _ in ready: t.unlink(missing_ok=True)
            sys.exit(T("{0} cannot be written ({1}). Another program holds it, or the disk is full. Nothing was changed; close that program and run this again.", p, e.strerror or e))


def swap(t, p):
    """Windows lets nobody take the place of a file that is being read: try again, up to 10 seconds"""
    for left in range(199, -1, -1):
        try: return os.replace(t, p)
        except PermissionError:
            if not left: raise
            time.sleep(0.05)


def gone(f):
    """an old file that somebody still reads may stay: it does no harm, and the next update takes it"""
    for left in range(40):
        try: return f.unlink(missing_ok=True)
        except PermissionError: time.sleep(0.05)


def mirror(new, old):
    """the folder old becomes like the folder new, file by file, never empty in between"""
    want = {f.relative_to(new) for f in new.rglob("*") if f.is_file()}; dirs = {f.parent for f in want} | {d for f in want for d in f.parents}
    def clear():
        for f in [f for f in old.rglob("*") if f.is_file() and f.relative_to(old) not in want and "__pycache__" not in f.parts]: gone(f)
        for d in sorted((d for d in old.rglob("*") if d.is_dir()), reverse=True):
            if d.name == "__pycache__" and d.relative_to(old).parent not in dirs: shutil.rmtree(d, ignore_errors=True)
            elif d.is_dir() and not any(d.iterdir()): d.rmdir()
    with whole(): put({old / f: (new / f).read_bytes() for f in sorted(want)}); CHANGED[1].append(clear)


def app_claude():
    """the Claude Code inside the desktop app, for somebody who never installed the command itself; the newest one"""
    if not WINDOWS:
        home = Path.home(); found = [f for f in [home / ".local/bin/claude", *(home / ("Library/Application Support/Claude" if sys.platform == "darwin" else ".config/Claude")).glob("claude-code/*/**/claude")] if f.is_file() and os.access(f, os.X_OK)]
        return str(max(found, key=lambda f: f.stat().st_mtime)) if found else None
    found = [f for b, w in (("LOCALAPPDATA", "Claude*/**/claude-code/*/**/claude.exe"), ("APPDATA", "Claude/claude-code/*/**/claude.exe"), ("USERPROFILE", ".local/bin/claude.exe")) if os.environ.get(b) for f in Path(os.environ[b]).glob(w)]
    return str(max(found, key=lambda f: f.stat().st_mtime)) if found else None


def claude(*a, need=True):
    exe = shutil.which("claude") or app_claude()
    if not exe:
        if need: sys.exit(T("Claude Code was not found. Install it, then run this again."))
        return ""
    env = {**os.environ, **({"CLAUDE_CONFIG_DIR": str(CLAUDE)} if os.environ.get("CLAUDEPLUS_HOME") else {})}
    r = subprocess.run([exe, "plugin", *a], capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, stdin=subprocess.DEVNULL)
    if need and r.returncode: sys.exit(T("Claude Code refused `plugin {0}`: {1}", ' '.join(a), (r.stderr or r.stdout).strip()[-400:]))
    return r.stdout


def copy_code():
    """the program files; a file you changed is kept beside the new one"""
    was = read(PLUS / "installed.json").get("files", {}); now, fresh = {}, {}
    for f in [SRC / "run.py", SRC / "setup.py", SRC / "settings.example.json"] + [f for d in CODE for f in sorted((SRC / d).rglob("*")) if f.is_file() and "__pycache__" not in f.parts and not DATA.search(f.name) and not OWN.match(f.relative_to(SRC).as_posix())]:
        name = f.relative_to(SRC).as_posix(); to = PLUS / name; new = f.read_bytes(); now[name] = hash_(new)
        if to.exists():
            old = to.read_bytes()
            if old == new or name in YOURS: continue
            if hash_(old) != was.get(name): keep(to)
        fresh[to] = new
    put(fresh)
    if SRC != PLUS.resolve():                                             # what an older version brought and this one does not
        for name in set(was) - set(now) - {"switcher-uninstall.ps1"}:
            f = PLUS / name
            if f.is_file():
                if hash_(f.read_bytes()) != was[name]: keep(f)
                with whole(): CHANGED[1].append(lambda f=f: gone(f))
    remover = SRC.parent / "switcher/uninstall.ps1"       # so that uninstalling needs no download
    if remover.is_file(): put({PLUS / "switcher-uninstall.ps1": remover.read_bytes()}); now["switcher-uninstall.ps1"] = hash_(remover.read_bytes())
    return now


OLD_HOOKS = {"goal_gate.py", "keep_going.py", "report_due.py", "advisor_gate.py", "checks.py", "live.py", "asks.py", "fit_rules.py", "stale.py", "pace_gate.py", "card_tool.py", "recall.py"}      # hooks of older versions that are gone now


def tidy_old():
    """before the new files come: what parts that are gone now had fetched or started. Nothing of yours is among it"""
    run = lambda *a: subprocess.run([sys.executable, *map(str, a)], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
    if (f := PLUS / "brain/brain.py").is_file(): attempt(T("stopping the old mini brain"), lambda: run(f, "remove"))
    if (f := PLUS / "mind/recall.py").is_file(): attempt(T("stopping the old notes"), lambda: run(f, "stop"))
    if (f := PLUS / "browser/hands/door.py").is_file() and (Path(os.environ.get("APPDATA", "")) / "Mozilla/Firefox/made-by-claude-door").exists(): attempt(T("taking back the copy of the sign-ins"), lambda: run(f, "close"))
    if (PLUS / "browser/gunwale/node_modules/playwright").is_dir():                              # one update later, so that chats which still use the old tool can finish
        for d in ("hands", "moli") if WINDOWS else ("hands",): shutil.rmtree(PLUS / "browser" / d, ignore_errors=True)
    for d in ("brain", "mind/model", "mind/lib", "mind/lib.part"): shutil.rmtree(PLUS / d, ignore_errors=True)
    for f in [PLUS / "mind" / n for n in ("recall.npz", "recall.key", "recall.no", "install.lock")] + [f for f in (PLUS / "hooks").glob("*") if re.match(r"(req|card|prompt|toolcount|live|fit|asks|memupdate|usage90)-|\.stop_blocks", f.name)]:
        if f.is_file(): attempt(f.name, f.unlink)


def ours_before(command):
    """a hook that Claude+ 1 wrote into settings.json: our script at our old place, not someone's file with the same name"""
    m = re.search(r"\.claude[/\\](hooks|mind)[/\\]([\w-]+\.py)", command)
    return bool(m) and ((SRC / m[1] / m[2]).is_file() or m[2] in OLD_HOOKS) and f"{CLAUDE.as_posix()}/{m[1]}/{m[2]}" in command.replace("\\", "/")


def move_old():
    """Claude+ 1 lived inside ~/.claude: bring its notes and jobs over once, and take its entries out of the settings, or every hook runs twice"""
    f = CLAUDE / "logger/logger.py"; t = f.read_text(encoding="utf-8", errors="replace") if f.is_file() else ""
    if "def heartbeat(" not in t or "def time_context(" not in t: return      # every notebook we ever shipped has both; a file that only has its name is someone's own
    s, c = read(CLAUDE / "settings.json"), read(ROOT / ".claude.json"); gone = 0
    for ev, groups in list(s.get("hooks", {}).items()):
        for g in groups:
            left = [h for h in g.get("hooks", []) if not ours_before(str(h.get("command", "")))]; gone += len(g.get("hooks", [])) - len(left); g["hooks"] = left
        s["hooks"][ev] = [g for g in groups if g["hooks"]]
        if not s["hooks"][ev]: del s["hooks"][ev]
    if not gone: return
    for name in ("logger/logger.db", "logger/tx.db", "mind/mind.db"):
        a, b = CLAUDE / name, PLUS / name
        if a.is_file() and not b.exists():
            b.parent.mkdir(parents=True, exist_ok=True); x, y = sqlite3.connect(a), sqlite3.connect(b); x.backup(y); x.close(); y.close()
    for name in ("jobs/registry.json", "watchdog/containers.json", "hooks/directives.md"):
        a, b = CLAUDE / name, PLUS / name
        if a.is_file() and not b.exists(): b.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(a, b)
    save(CLAUDE / "settings.json", s)
    old = c.get("mcpServers", {}).get("logger")
    if old and f"{CLAUDE.as_posix()}/logger/logger.py" in " ".join(map(str, old.get("args", []))).replace("\\", "/"): del c["mcpServers"]["logger"]; save(ROOT / ".claude.json", c)
    print(T("Moved the old Claude+ to its own folder ({0} old settings entries taken out). Its old files stay in {1} and are no longer used.", gone, CLAUDE))


def packs():
    """the installed copy: what you switched on is kept there"""
    sys.path.insert(0, str(PLUS / "packs")); import packs as p; return p


def pack(name, on):
    p = packs()
    if name not in p.packs(): sys.exit(T("No pack named {0}. Packs: {1}", name, ', '.join(p.packs())))
    (p.on if on else p.off)(name); refresh()
    print(T("The pack {0} is {1}. Restart Claude Code once.", name, T("on") if on else T("off")))


def for_this_pc(t):
    """a guide with the paths of this PC. A user name may hold a space or an apostrophe: then each path stands in quotes"""
    here, q = PLUS.as_posix(), lambda p: f'"{p}"' if re.search(r"[^\w./:-]", p) else p
    t = re.sub(r'(?<!["\w])(?:~|\$HOME)/\.claude-plus((?:/[\w.-]*\w)*/?)', lambda m: q(here + m[1]), t).replace("~/.claude-plus", here).replace("$HOME/.claude-plus", here)
    return t if WINDOWS else re.sub(rf'\bpython (?="?{re.escape(here)})', lambda m: q(Path(sys.executable).as_posix()) + " ", t)


def plugin():
    try:
        with whole(): return plugin_()
    finally:
        for d in ("plugin.new", "quiet-addon.new"): shutil.rmtree(PLUS / f"{d}{os.getpid()}", ignore_errors=True)


def plugin_():
    """the plugin that switches everything on, written for this PC"""
    out, quiet = PLUS / f"plugin.new{os.getpid()}", PLUS / f"quiet-addon.new{os.getpid()}"      # a folder of each run's own: the daily update may run beside an install            # made ready here, then put in place file by file: running chats read the old ones until then
    shutil.rmtree(out, ignore_errors=True); shutil.rmtree(quiet, ignore_errors=True)
    shutil.copytree(SRC / "plugin", out); shutil.copytree(SRC / "quiet" if SRC != PLUS.resolve() else PLUS / "quiet-addon", quiet, ignore=shutil.ignore_patterns("*.test.ts"))      # run from the installed copy, the source is this folder
    f = quiet / "hooks/register.ts"; f.write_text(f.read_text(encoding="utf-8").replace("'~/.claude-plus/'", json.dumps(PLUS.as_posix() + "/")).replace("PYTHON = 'python'", "PYTHON = " + json.dumps(Path(sys.executable).as_posix())), encoding="utf-8")
    for f in out.rglob("*.md"): f.write_text(for_this_pc(f.read_text(encoding="utf-8")), encoding="utf-8")
    p = packs()
    for n in sorted(p.switched() & set(p.packs())): attempt(T("the newer skills of the pack {0} (the ones you have stay)", n), lambda n=n: p.on(n))      # fetches only what changed
    if left := p.place(out, CLAUDE): print((T("You have these skills yourself, so yours stay:") + " ") + ", ".join(left))
    want = json.loads((SRC / "settings.example.json").read_text(encoding="utf-8")); py = f'"{Path(sys.executable).as_posix()}"'
    for groups in want["hooks"].values():
        for g in groups:
            for h in g["hooks"]: h["command"] = re.sub(r"^python (?:-S )?~/\.claude-plus/(?:run\.py )?", lambda m: f'{py} "{PLUS.as_posix()}/run.py" ', h["command"])
    (out / "hooks").mkdir(exist_ok=True); (out / "hooks/hooks.json").write_text(json.dumps({"hooks": want["hooks"]}, indent=1), encoding="utf-8")
    server = {"logger": {"command": Path(sys.executable).as_posix(), "args": [(PLUS / "logger/logger.py").as_posix(), "serve"]}}
    b = PLUS / "browser"
    if (b / "on").exists():
        if (b / "gunwale/node_modules/playwright").is_dir(): server["gunwale"] = {"command": "node" if WINDOWS else shutil.which("node") or (PLUS / "node/bin/node").as_posix(), "args": [(b / "gunwale/gunwale.js").as_posix()]}
        server["obscura"] = {"command": next((f for f in sorted((b / "obscura").rglob("obscura" + EXE)) if f.is_file()), b / "obscura/obscura").as_posix(), "args": ["--storage-dir", (b / "cookies").as_posix(), "mcp"]}
    for d in (out / ".claude-plugin", PLUS / ".claude-plugin"): d.mkdir(exist_ok=True)
    (out / ".claude-plugin/plugin.json").write_text(json.dumps({"name": "claude-plus", "version": VERSION, "description": "Claude+: notebook, goals, work packs, jobs and PC watchdog for Claude Code", "author": {"name": "Lemwright"}, "license": "LicenseRef-Claude-Plus-1.0", "mcpServers": server}, indent=1), encoding="utf-8")
    mirror(out, PLUS / "plugin"); mirror(quiet, PLUS / "quiet-addon")
    put({PLUS / ".claude-plugin/marketplace.json": json.dumps({"name": "claude-plus", "owner": {"name": "Lemwright"}, "plugins": [{"name": "claude-plus", "source": "./plugin", "description": "Claude+"}, {"name": "plus-quiet", "source": "./quiet-addon", "description": "Claude+: asks what the job is, loads the skills, shows only answers"}]}, indent=1).encode()})
    return want


def remember():
    """the settings file as it was before us; uninstall gives exactly this back. install.ps1 asks for it before the switcher is added"""
    first, own = PLUS / "settings.before", CLAUDE / "settings.json"
    if (PLUS / "installed.json").exists() or first.exists(): return
    PLUS.mkdir(parents=True, exist_ok=True); first.write_bytes(own.read_bytes() if own.exists() else b"")


def install():
    if not isinstance(read(CLAUDE / "settings.json").get("env", {}), dict): sys.exit(T("In {0} \"env\" is no group like {}. Nothing was changed; repair it and run this again.", CLAUDE / 'settings.json'))
    read(ROOT / ".claude.json"); writable()          # a broken or protected file stops us before anything is written
    PLUS.mkdir(parents=True, exist_ok=True)
    had = read(PLUS / "installed.json").get("version")
    newly = had and tuple(map(int, had.split("."))) < (3, 3)
    if (PLUS / "hooks/door.db").exists(): shutil.rmtree(PLUS / "quiet", ignore_errors=True)      # until 3.5 a file in there kept a chat silent: chats that are open during this update talk again
    for f in ("strict", "friendly", *(f"hooks/door.db{x}" for x in ("", "-wal", "-shm"))): attempt(T("an old file"), lambda f=f: (PLUS / f).unlink(missing_ok=True))
    (PLUS / "quiet").mkdir(exist_ok=True)
    move_old(); remember(); tidy_old(); real = not os.environ.get("CLAUDEPLUS_HOME") or os.environ.get("CLAUDEPLUS_EXTRAS")
    with whole():                                                        # the new version comes whole, or the old one stays
        files = copy_code()
        if real and not (PLUS / "browser/no").exists(): print(T("Fetching the two hidden browsers...")); attempt(T("the hidden browsers"), fetch_browsers)
        p = packs()
        if real and (newly or not p.ON.exists()): print(T("Fetching the skills of {0} packs (a few minutes)...", len(p.packs()))); p.ON.write_text("\n".join(p.packs()), encoding="utf-8")      # all on, once: whoever switches one off keeps it so
        want = plugin()
        s, mine = read(CLAUDE / "settings.json"), read(PLUS / "installed.json").get("settings", {}); before = json.dumps(s)
        for k, v in want.items():                                            # a few numbers a plugin cannot set: only where you have none, or still ours
            if k == "env":
                for n, x in v.items():
                    if n not in s.get("env", {}) or s["env"][n] == mine.get(f"env.{n}"): s.setdefault("env", {})[n] = x; mine[f"env.{n}"] = x
            elif k != "hooks" and k not in s: s[k] = v; mine[k] = v
        state = {"version": VERSION, "files": files, "settings": mine, **{k: v for k, v in read(PLUS / "installed.json").items() if k == "theirs"}}
        put({PLUS / "installed.json": json.dumps({**state, "unfinished": True}, indent=1).encode()})      # until Claude Code has taken the plugin: the next update then does it again
        if json.dumps(s) != before: save(CLAUDE / "settings.json", s)
    claude("marketplace", "add", str(PLUS), need=False); claude("marketplace", "update", "claude-plus", need=False)
    renew(); put({PLUS / "installed.json": json.dumps(state, indent=1).encode()})
    if real: theirs()
    if real:
        if not WINDOWS: attempt(T("the account switcher"), lambda: switcher(True))
        if not (PLUS / "watchdog/no").exists(): attempt(T("the PC watchdog"), lambda: watchdog(True))
        attempt(T("the search through your old chats"), lambda: subprocess.Popen([sys.executable, str(PLUS / "logger/logger.py"), "tx-index"], creationflags=0x08004000 if os.name == "nt" else 0, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))      # in the background, low priority
    if switched_off(): print(T("Still off, as you left it: {0}. On again: setup.py on NAME", switched_off()))
    print(T("Claude+ is on. Restart Claude Code once. Your own hooks, agents, skills, commands and CLAUDE.md were not changed.\nIn your first new chat Claude copies your own rules into ~/.claude/claude-plus, so that Claude+ follows them too. Undo: delete the lines you do not want in its rules.md, habits.md and tools.md (keep the file rules.md, even empty); Claude also names the timers and never-rules it made, ask it to take them out. All of Claude+ away: setup.py uninstall --all"))


def browser_apps(): return ("obscura", "obscura", OBSCURA), (("gunwale-app", "gunwale", CLICKS) if WINDOWS else ("moli", "moli", CLICKS))
def fetched(name, app, sha):
    """is exactly the file this version of Claude+ names here?"""
    d = PLUS / "browser" / name; f = d / "from.txt"; return f.is_file() and f.read_text() == sha and any(x.is_file() for x in d.rglob(app + EXE))


def fetch_browsers():
    """two hidden browsers: Obscura reads pages, gunwale clicks and types (on Gunwale; on Linux and macOS on Moli, a light browser made for agents); both use one store of sign-ins on this PC, empty until you sign in"""
    b = PLUS / "browser"; npm = shutil.which("npm")
    if not npm: sys.exit(T("Node.js was not found. Install it from nodejs.org, then run: setup.py browser on"))
    # first the tool itself: without its own browser it still takes Edge or Chrome
    r = subprocess.run([npm, "ci", "--no-fund", "--no-audit"], cwd=b / "gunwale", capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode: sys.exit((T("npm could not install the clicking browser:") + " ") + r.stderr.strip()[-300:])
    for name, app, (url, sha) in browser_apps():
        if fetched(name, app, sha): continue
        try: data = urllib.request.urlopen(url, timeout=120).read()
        except (OSError, http.client.HTTPException) as e: sys.exit(T("The {0} download failed ({1}). Later: setup.py browser on", app, e))
        if hash_(data) != sha: sys.exit(T("The {0} download is not the file we checked. The browsers stay as they were.", app))
        new, old = b / (name + ".new"), b / (name + ".old"); shutil.rmtree(new, ignore_errors=True); shutil.rmtree(old, ignore_errors=True)      # beside it first: a half copy is never used
        if url.endswith(".exe"): put({new / (app + EXE): data})
        elif url.endswith(".zip"): zipfile.ZipFile(io.BytesIO(data)).extractall(new)
        else:
            with tarfile.open(fileobj=io.BytesIO(data)) as t: t.extractall(new, filter="data")
        if not any(f.is_file() for f in new.rglob(app + EXE)): shutil.rmtree(new, ignore_errors=True); sys.exit(T("The {0} download holds no {1}{2}. The browsers stay as they were.", app, app, EXE))
        (new / "from.txt").write_text(sha)
        try:
            if (b / name).exists(): (b / name).rename(old)
            new.rename(b / name)
        except OSError: sys.exit(T("{0} is in use, so its new version waits. The next update check tries again, or: setup.py browser on", app))
        shutil.rmtree(old, ignore_errors=True)
    t = b / "obscura-sync/token.txt"
    if not t.exists(): t.write_text(secrets.token_hex(24))
    (b / "obscura-sync/extension/token.js").write_text(f"export const TOKEN = '{t.read_text().strip()}';\n"); (b / "on").write_text("")


def lacking_browsers():
    """wanted, but a download failed before, or this version names a newer one"""
    b = PLUS / "browser"; return not (b / "no").exists() and not ((b / "on").exists() and (b / "gunwale/node_modules/playwright").is_dir() and all(fetched(n, a, sha) for n, a, (_, sha) in browser_apps()))


def browser(on):
    b = PLUS / "browser"
    if not (PLUS / "installed.json").exists(): sys.exit(T("Install Claude+ first."))
    if on: fetch_browsers(); (b / "no").unlink(missing_ok=True)
    else: forget_browser(); (b / "no").write_text("")                    # an update leaves them off
    refresh()
    print(T("The hidden browsers are on. Restart Claude Code once.\nSign in to a site for Claude:  node \"{0}\" login https://SITE\nOr share all sign-ins of your browser: extensions page, developer mode, Load unpacked, {1}\nThe sign-ins are kept as a plain file on this PC ({2}). `browser off` deletes them.", (b / 'gunwale/gunwale.js').as_posix(), b / 'obscura-sync' / 'extension', b / 'cookies') if on else T("The hidden browsers are off and their copy of your sign-ins is deleted."))


def refresh():
    """Claude Code reads the plugin again"""
    plugin(); claude("marketplace", "update", "claude-plus", need=False)
    renew()


THEIRS = [n + "@claude-plugins-official" for n in ("claude-md-management", "claude-code-setup", "feature-dev", "pr-review-toolkit", "code-simplifier", "session-report")]


def theirs():
    """Anthropic's own plugins that we work with: each is brought once, and only when you have none; what had no net is tried again by the daily look. What came through us is written down, for the way back"""
    state = read(PLUS / "installed.json"); old = state.get("theirs"); names = old["left"] if old else THEIRS
    if not names: return
    there = lambda: read(CLAUDE / "plugins/installed_plugins.json").get("plugins", {}); market = "claude-plugins-official" in read(CLAUDE / "plugins/known_marketplaces.json")
    missing = [n for n in names if n not in there()]
    if missing: claude("marketplace", "add", "anthropics/claude-plugins-official", need=False)
    for n in missing: claude("install", n, need=False)
    now = there(); left = [n for n in missing if n not in now]
    if left: print((T("These plugins of Anthropic could not be installed now, the daily look tries again:") + " ") + ", ".join(left))
    state["theirs"] = {"plugins": [*(old or {}).get("plugins", []), *(n for n in missing if n in now)], "left": left, "market": (old or {}).get("market") or not market}; put({PLUS / "installed.json": json.dumps(state, indent=1).encode()})


def renew():
    was = read(CLAUDE / "settings.json").get("enabledPlugins"); off = {i for i in OURS if isinstance(was, dict) and was.get(i) is False}      # switched off by the person: stays off
    for i in OURS:
        for wait in (2, 5, None):                                            # one failed moment (no memory, a held file) never leaves Claude+ taken out
            claude("uninstall", i, need=False)
            try: claude("install", i); break
            except SystemExit:
                if wait is None: raise
                time.sleep(wait)
        if i in off: claude("disable", i)


def shortcut(what="watchdog"):
    """what starts the PC watchdog (Linux, macOS: also the account switcher) when you sign in"""
    if WINDOWS: return (ROOT / "Startup" if os.environ.get("CLAUDEPLUS_HOME") else Path(os.environ.get("APPDATA", ROOT)) / "Microsoft/Windows/Start Menu/Programs/Startup") / "Claude+ PC watchdog.vbs"
    d, name = ("Library/LaunchAgents", f"com.lemwright.claude-plus.{what}.plist") if sys.platform == "darwin" else (".config/autostart", f"claude-plus-{what}.desktop")
    return (ROOT / "Startup" if os.environ.get("CLAUDEPLUS_HOME") else Path.home() / d) / name


def at_sign_in(what, f):
    """Linux, macOS: start the program f now and at every sign-in"""
    p = shortcut(what); p.parent.mkdir(parents=True, exist_ok=True)
    if sys.platform == "darwin":
        import plistlib; p.write_bytes(plistlib.dumps({"Label": p.stem, "ProgramArguments": [sys.executable, str(f)], "RunAtLoad": True, "ProcessType": "Interactive"}))
    else: p.write_text(f'[Desktop Entry]\nType=Application\nName=Claude+ {what}\nExec="{sys.executable}" "{f}"\nNoDisplay=true\nX-GNOME-Autostart-enabled=true\n', encoding="utf-8")
    subprocess.Popen([sys.executable, str(f)], cwd=f.parent, start_new_session=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def switcher(on):
    """Linux, macOS: the account switcher (Windows: switcher/install.ps1). Your saved accounts are never touched"""
    d, new = PLUS / "switcher", SRC.parent / "switcher"; ids = ("account-switcher@claude-account-switcher", "plus-usage-feed@plus-tools")
    if on and not (new / "app/switch.py").is_file(): return              # run from the installed copy: it is there already
    try:
        import psutil
        for p in psutil.process_iter(["cmdline"]):
            if any(str(d / "app") in a for a in p.info["cmdline"] or []): p.kill()
    except ImportError:
        if on: sys.exit(T("psutil is missing."))
    if not on:
        shortcut("switcher").unlink(missing_ok=True)
        if not d.exists(): return
        for i in ids: claude("uninstall", i, need=False); claude("marketplace", "remove", i.split("@")[1], need=False)
        shutil.rmtree(d, ignore_errors=True); return
    shutil.rmtree(d, ignore_errors=True); (d / "app").mkdir(parents=True)
    for f in (new / "app").iterdir():
        if f.suffix in (".py", ".html", ".svg") and not f.name.startswith("test_") and f.name not in ("ui.py", "tray.py", "claude_look.py"): shutil.copy2(f, d / "app")
    for x in (".claude-plugin", "plugin"): shutil.copytree(new / x, d / x)
    for x in (".claude-plugin", "usage-feed"): shutil.copytree(SRC.parent / x, d / "feed" / x)
    py = d / "app/python"; py.write_text(f'#!/bin/sh\nexec "{sys.executable}" "$@"\n'); py.chmod(0o755)
    for i, where in zip(ids, (d, d / "feed")): claude("marketplace", "add", str(where), need=False); claude("install", i)
    at_sign_in("switcher", d / "app/badge.py")


def watchdog(on):
    """the PC watchdog now and at every start of Windows"""
    d = PLUS / "watchdog"
    if not on: stop_watchdog(); shortcut().unlink(missing_ok=True); (d / "no").write_text(""); print(T("The PC watchdog is off, also after a restart.")); return
    try: import psutil
    except ImportError:
        if subprocess.run([sys.executable, "-m", "pip", "install", "-q", *(["--user"] if WINDOWS else []), "psutil<8"], capture_output=True).returncode: sys.exit(T("The PC watchdog needs psutil, and pip could not install it."))
        import site, importlib; sys.path.append(site.getusersitepackages()); importlib.invalidate_caches(); import psutil
    f = d / "watchdog.py"
    for p in psutil.process_iter(["cmdline"]):
        c = p.info["cmdline"] or []
        if len(c) > 1 and Path(c[1]).name == "watchdog.py" and Path(c[1]).parent.name == "watchdog" and Path(c[1]).resolve() != f.resolve(): sys.exit(T("Another PC watchdog runs already ({0}); two would fight over the same programs.", c[1]))
    exe = Path(sys.executable).with_name("pythonw.exe"); exe = exe if exe.exists() else Path(sys.executable)
    (d / "no").unlink(missing_ok=True)
    if not WINDOWS: at_sign_in("watchdog", f)
    else:
        shortcut().parent.mkdir(parents=True, exist_ok=True); shortcut().write_text(f'CreateObject("WScript.Shell").Run """{exe}"" ""{f}""", 0, False\n', encoding="utf-16")
        for flags in (0x09000208, 0x08000208):               # first out of the group of programs that Claude holds; where Windows refuses that, inside (hooks/prompt_memory.py starts it again when it ends)
            try: subprocess.Popen([str(exe), str(f)], cwd=d, creationflags=flags, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); break
            except PermissionError: pass
    print((T("The PC watchdog is on:") + " ") + (T("games and Windows come first, Claude's heavy work waits.") if WINDOWS else T("Claude's heavy work gives way to you.")) + ("  " + T("Off: setup.py watchdog off")))


REPO = "https://github.com/quantumstudent190-netizen/claude-plus"      # branch main holds tested commits only (tools/release.sh puts them there): the copy is kept equal to it
HEADS = REPO + ".git/info/refs?service=git-upload-pack"                  # what git itself asks: GitHub's question address allows only 60 an hour for one address
CODE_AT = "https://codeload.github.com/quantumstudent190-netizen/claude-plus/zip/{}"      # exactly one commit; zip: unpacked safely by every Python


def number(v):
    """1.2.3 as (1, 2, 3); anything else is no version of ours"""
    return tuple(map(int, v.split("."))) if re.fullmatch(r"\d+(\.\d+){1,3}", str(v)) else None


def autoupdate(on):
    f = PLUS / "autoupdate-off"; f.unlink(missing_ok=True) if on else f.write_text("", encoding="utf-8")
    print(T('Claude+ looks once a day for a new version and installs it.' if on else 'Claude+ stays as it is; by hand: setup.py update.'))


def update(itself=False):
    """the newest commit of main, by the same installer as the first time; older content too, so a change can be taken back. By itself: once a day, never where it was switched off"""
    if itself and (PLUS / "autoupdate-off").exists(): return
    state = read(PLUS / "installed.json"); have = state.get("version")
    if not number(have): sys.exit(T("Claude+ is not installed here."))
    try:
        with urllib.request.urlopen(urllib.request.Request(HEADS, headers={"User-Agent": "claude-plus"}), timeout=30) as r: m = re.search(rb"([0-9a-f]{40}) refs/heads/main\n", r.read())
    except (OSError, ValueError, http.client.HTTPException) as e: sys.exit(T("The newest version could not be read ({0}). Nothing was changed.", e))
    if not m: sys.exit(T("The newest version could not be read. Nothing was changed."))
    sha = m[1].decode(); failed = (PLUS / "update.failed"); was = failed.read_text(encoding="utf-8").split() if failed.is_file() else []
    times = int(was[1]) if was[:1] == [sha] and len(was) == 2 else 0
    if sha == state.get("commit") and not state.get("unfinished"):
        print(T("Claude+ {0} is the newest version.", have))
        if (not os.environ.get("CLAUDEPLUS_HOME") or os.environ.get("CLAUDEPLUS_EXTRAS")) and lacking_browsers(): print(T("Fetching the hidden browsers, which could not be fetched before...")); attempt(T("the hidden browsers"), fetch_browsers); refresh()
        if gone := packs().lacking(): print((T("Skills that could not be fetched before:") + " ") + ", ".join(gone)); refresh()
        if "theirs" in read(PLUS / "installed.json"): theirs()
        return
    if itself and times >= 3: print(T("This change did not go in three times, so it is not tried by itself again ({0}). By hand: setup.py update.", sha[:7])); return
    tmp = Path(tempfile.mkdtemp(prefix="claudeplus-")); began = False
    try:
        with urllib.request.urlopen(CODE_AT.format(sha), timeout=120) as r, zipfile.ZipFile(io.BytesIO(r.read())) as z: z.extractall(tmp)
        src = next((d for d in tmp.iterdir() if d.name.endswith(sha) and all((d / f).is_file() for f in ("logger/setup.py", "install.ps1", "install.sh"))), None)
        v = src and re.search(r'(?m)^VERSION = "([0-9.]+)"', (src / "logger/setup.py").read_text(encoding="utf-8"))
        if not v or not number(v[1]): sys.exit(T("The download is not Claude+ {0}. Nothing was changed.", sha[:7]))
        new = v[1]; began = True
        put({PLUS / "installed.json": json.dumps({**state, "unfinished": True}, indent=1).encode()})      # the installer writes it anew; left like this, it did not do its work
        r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(src / "install.ps1")] if WINDOWS else ["sh", str(src / "install.sh")], cwd=src, stdin=subprocess.DEVNULL)
        now = read(PLUS / "installed.json")
        if r.returncode or now.get("version") != new or now.get("unfinished"): raise OSError(f"code {r.returncode}")
        put({PLUS / "installed.json": json.dumps({**now, "commit": sha}, indent=1).encode()}); failed.unlink(missing_ok=True)
        if number(new)[:2] != number(have)[:2]:      # only a new first or second number is told: everything smaller comes in silently
            (PLUS / "updated.txt").write_text(f"Claude+ updated itself from {have} to {new}. What is new: {REPO}/releases/tag/v{new}", encoding="utf-8")
        print(T("Claude+ {0} is now {1}. Restart Claude Code once.", have, new))
    except (OSError, zipfile.BadZipFile, http.client.HTTPException, UnicodeError) as e:
        if not began: sys.exit(T("The update could not be fetched ({0}). Nothing was changed.", e))
        t = T("The update of Claude+ from {0} to {1} did not finish ({2}). Run the install line again.", have, new, e); failed.write_text(f"{sha} {times + 1}", encoding="utf-8")
        if not times: (PLUS / "updated.txt").write_text(t, encoding="utf-8")      # said once for one commit, not every day
        sys.exit(t)
    finally: shutil.rmtree(tmp, ignore_errors=True)


def attempt(what, f):
    """an extra never breaks the install"""
    try: f()
    except SystemExit as e: print(T("Left out, {0}: {1}", what, e.code))
    except Exception as e: print(T("Left out, {0}: {1}: {2}", what, type(e).__name__, e))


def forget_browser():
    """stop the bridge, then delete the sign-ins and the downloads"""
    b = PLUS / "browser"; t = b / "obscura-sync/token.txt"; (b / "on").unlink(missing_ok=True)
    if t.exists():
        try: c = http.client.HTTPConnection("127.0.0.1", int(os.environ.get("GUNWALE_PORT", 8765)), timeout=3); c.request("POST", "/stop", "[]", {"X-Token": t.read_text().strip()}); c.getresponse()
        except (OSError, http.client.HTTPException): pass          # not running, or it just stopped
    for d in ("cookies", "obscura", "moli", "gunwale-app", "gunwale/node_modules", "hands", Path(tempfile.gettempdir(), "claude-gunwale-profiles")): shutil.rmtree(b / d, ignore_errors=True)
    for f in ("token.txt", "last.json", "extension/token.js"): (b / "obscura-sync" / f).unlink(missing_ok=True)
    if (b / "cookies").exists(): sys.exit(T("The sign-ins in {0} could not be deleted. Close Claude Code and run this again.", b / 'cookies'))


def stop_watchdog():
    """a running watchdog first takes its ceilings off every program, then ends"""
    f = PLUS / "watchdog/watchdog.pid"
    try: import psutil
    except ImportError: return
    try:
        p = psutil.Process(int(f.read_text()))
        if not any(str(PLUS / "watchdog").lower() in str(Path(a)).lower() for a in p.cmdline()): return      # that number belongs to another program now
        subprocess.run([sys.executable, str(PLUS / "watchdog/watchdog.py"), "off"], stdout=subprocess.DEVNULL); f.unlink(missing_ok=True); time.sleep(5); p.kill(); p.wait(5)      # without its number nobody takes it for one that has died
    except (OSError, ValueError, psutil.Error): return
    print(T("The PC watchdog was stopped."))


def uninstall(everything):
    if (PLUS / "jobs/jobs.py").is_file():
        said = subprocess.run([sys.executable, str(PLUS / "jobs/jobs.py"), "ls"], capture_output=True, text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL).stdout
        if names := re.findall(r"(?m)^(\S+) +(?:running|queued) ", said): sys.exit(T("Nothing was changed: these jobs still run: {0}. Wait for them, or stop each one (python \"{1}\" stop NAME). Then uninstall again.", ', '.join(names), (PLUS / 'jobs/jobs.py').as_posix()))
    was = read(PLUS / "installed.json"); read(CLAUDE / "settings.json"); writable(); stop_watchdog(); shortcut().unlink(missing_ok=True)
    if not WINDOWS: switcher(False)
    for i in OURS: claude("uninstall", i, need=False)
    claude("marketplace", "remove", "claude-plus", need=False); came = was.get("theirs") or {}
    for i in came.get("plugins", []): claude("uninstall", i, need=False)
    if came.get("market") and not any(n.endswith("@claude-plugins-official") for n in read(CLAUDE / "plugins/installed_plugins.json").get("plugins", {})): claude("marketplace", "remove", "claude-plugins-official", need=False)
    remover = PLUS / "switcher-uninstall.ps1"
    if WINDOWS and remover.is_file() and not os.environ.get("CLAUDEPLUS_HOME"):
        if subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(remover), "-Said", T("Claude Account Switcher removed.")], stdin=subprocess.DEVNULL).returncode: print((T("The account switcher could not be removed; run") + " ") + str(remover)); everything = False; was.get("files", {}).pop("switcher-uninstall.ps1", None)
    s = read(CLAUDE / "settings.json"); before = json.dumps(s)
    for k, v in was.get("settings", {}).items():                         # only what we added and you did not change since
        if k.startswith("env."):
            if s.get("env", {}).get(k[4:]) == v: del s["env"][k[4:]]
            if s.get("env") == {}: del s["env"]
        elif s.get(k) == v: del s[k]
    for k in ("enabledPlugins", "extraKnownMarketplaces"):
        if s.get(k) == {}: del s[k]
    if json.dumps(s) != before: save(CLAUDE / "settings.json", s)
    first, own = PLUS / "settings.before", CLAUDE / "settings.json"
    if first.exists():                                                   # you changed nothing since: the very same file, or none if there was none
        raw = first.read_bytes()
        if not raw and s == {}: own.unlink(missing_ok=True)
        elif raw and {k: v for k, v in json.loads(raw.decode("utf-8-sig") or "{}").items() if v != {} or k not in ("enabledPlugins", "extraKnownMarketplaces")} == s: own.write_bytes(raw)
        first.unlink()
    if (PLUS / "browser").exists(): forget_browser()
    if everything: shutil.rmtree(PLUS, ignore_errors=True)
    else:
        for name, h in was.get("files", {}).items():
            f = PLUS / name
            if f.is_file() and hash_(f.read_bytes()) == h: f.unlink()
        for d in ("plugin", "quiet-addon", "quiet", ".claude-plugin", "packs/kept"): shutil.rmtree(PLUS / d, ignore_errors=True)
        if not WINDOWS: shutil.rmtree(PLUS / "node", ignore_errors=True); shutil.rmtree(PLUS / "python", ignore_errors=True)      # fetched by install.sh; the program that runs now goes on without its files
        (PLUS / "installed.json").unlink(missing_ok=True);
    print(T("Claude+ is off and out of your settings.") + ("" if everything else (" " + T("Your notes and jobs stay in {0}; delete that folder when you do not want them any more.", PLUS))))
    if everything and PLUS.exists(): print(T("Some files in {0} are still in use and stayed. Close Claude Code, then delete that folder.", PLUS))


def switched_off(): return ", ".join((PLUS / "off.txt").read_text(encoding="utf-8").split()) if (PLUS / "off.txt").exists() else ""


def switch(name, on):
    parts = sorted({"full_log"} | {f.stem for d in ("hooks", "mind") for f in (PLUS / d).glob("*.py") if not f.stem.startswith("test_")})
    if name not in parts: sys.exit(T("No part named {0}. Parts: {1}", name, ', '.join(parts)))
    f = PLUS / "off.txt"; off = set(f.read_text(encoding="utf-8").split()) if f.exists() else set()
    off = off - {name} if on else off | {name}; f.write_text("\n".join(sorted(off)), encoding="utf-8")
    print(T("{0} is on.", name) if on else T("{0} is off.", name))


if __name__ == "__main__":
    for out in (sys.stdout, sys.stderr): out.reconfigure(encoding="utf-8", errors="replace")      # your folder may have any letter in its name
    a = sys.argv[1:]
    if a == ["install"]: install()
    elif a == ["remember"]: remember()
    elif a[:1] == ["uninstall"] and set(a[1:]) <= {"--all"}: uninstall("--all" in a)
    elif a[:1] in (["on"], ["off"]) and len(a) == 2: switch(a[1], a[0] == "on")
    elif a in (["browser", "on"], ["browser", "off"]): browser(a[1] == "on")
    elif a in (["update"], ["update", "itself"]): update(len(a) == 2)
    elif a in (["autoupdate", "on"], ["autoupdate", "off"]): autoupdate(a[1] == "on")
    elif a == ["pack", "list"]: packs().show()
    elif a[:2] in (["pack", "on"], ["pack", "off"]) and len(a) == 3: pack(a[2], a[1] == "on")
    elif a in (["watchdog", "on"], ["watchdog", "off"]): watchdog(a[1] == "on")
    elif a == ["parts"]: print(T("off: {0}", switched_off() or T("nothing")))
    else: print(__doc__)
