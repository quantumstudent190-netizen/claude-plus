"""Detached job runner + registry: jobs keep running if Claude Code is closed; Claude only watches.
  jobs.py run NAME --goal N [--cwd DIR] [--low] -- COMMAND...   start detached (own process group, no Claude parent), log + exit
                                                        file; N = the open logger goal it serves (required: no job without a goal)
      --low = a heavy job: it runs at low priority. How much of the PC all jobs may use is the PC watchdog's work.
  jobs.py ls [--all]                                    every job and its state (running / done / failed / lost)
  jobs.py status NAME                                   details and the log's last lines
  jobs.py tail NAME [N]                                 last N log lines
  jobs.py done NAME                                     exit 0 when finished (for a watcher loop), 1 while running
  jobs.py rearm                                         prints, for each running job, the Monitor command that watches it
  jobs.py stop NAME                                     end a running job and everything it started
  jobs.py forget NAME                                   drop a finished job from the registry
State lives in ~/.claude-plus/jobs/: registry.json, NAME.log, NAME.exit (written by the wrapper when the command ends)."""
import json, locale, os, re, shlex, shutil, sqlite3, subprocess, sys, time
from pathlib import Path

HOME = Path(__file__).resolve().parent.parent / "jobs"
REG = HOME / "registry.json"


DB = Path(__file__).resolve().parent.parent / "logger" / "logger.db"


def open_goals():
    """{id: words} of every goal not yet done (logger)"""
    try:
        with sqlite3.connect(DB) as c:
            return {r[0]: r[1] for r in c.execute("SELECT id, words FROM goals WHERE done IS NULL")}
    except sqlite3.Error as e:
        raise SystemExit(f"the notebook {DB} cannot be read now ({e}); no job was started")


def load():
    for _ in range(50):   # (a writer may be replacing the file this instant: read again, never mistake it for empty)
        try:
            r = json.loads(REG.read_text(encoding="utf-8")) if REG.exists() else {}
            if not isinstance(r, dict) or not all(isinstance(j, dict) and {"cmd", "started", "log"} <= set(j) for j in r.values()): raise SystemExit(f"{REG} is no list of jobs. Move it away; the logs beside it stay.")
            return r
        except (OSError, ValueError):
            time.sleep(0.1)
    raise SystemExit(f"{REG} can not be read")


class _Lock:
    """one writer of the registry at a time (many jobs write their state)"""
    def __enter__(s):
        HOME.mkdir(parents=True, exist_ok=True)
        s.f = open(HOME / "registry.lock", "a+")
        if os.name == "nt":
            import msvcrt
            while True:
                try: s.f.seek(0); msvcrt.locking(s.f.fileno(), msvcrt.LK_LOCK, 1); break
                except OSError: pass
        else:
            import fcntl; fcntl.flock(s.f, fcntl.LOCK_EX)
    def __exit__(s, *e):
        if os.name == "nt":
            import msvcrt; s.f.seek(0); msvcrt.locking(s.f.fileno(), msvcrt.LK_UNLCK, 1)
        s.f.close()


def save(r):
    HOME.mkdir(parents=True, exist_ok=True)
    tmp = REG.with_suffix(f".{os.getpid()}.tmp"); tmp.write_text(json.dumps(r, indent=1), encoding="utf-8")
    for _ in range(50):
        try: os.replace(tmp, REG); return
        except PermissionError: time.sleep(0.1)   # (Windows: a reader holds it open this instant)
    raise SystemExit(f"{REG} can not be written")


def update(name, **kw):
    """change one job's entry, read and written under the lock"""
    with _Lock():
        r = load()
        if name in r: r[name].update(kw); save(r)


def alive(pid, started=None):
    if not pid:
        return False
    import psutil   # (asks Windows directly: no helper program, so no window ever opens)
    try:
        p = psutil.Process(pid)   # (Windows gives a dead one's number to a new program: that one began long after the job)
        return p.status() != psutil.STATUS_ZOMBIE and not (started and p.create_time() > time.mktime(time.strptime(started, "%Y-%m-%d %H:%M:%S")) + 60)
    except psutil.Error:
        return False


def state(name, j):
    ex = HOME / f"{name}.exit"
    if ex.exists():
        code = ex.read_text().strip()
        return "done" if code == "0" else "stopped" if code == "stopped" else f"failed (exit {code})"
    if not j.get("pid") and time.time() - time.mktime(time.strptime(j["started"], "%Y-%m-%d %H:%M:%S")) < 60: return "running"   # its runner is starting this instant
    return "running" if alive(j.get("pid"), j.get("started")) or alive(j.get("child"), j.get("started")) else "lost (the runner died without an exit code)"


def plain(line):
    """a line of a log: the programs of a job write in UTF-8 or in the alphabet of this PC"""
    try: return line.decode("utf-8")
    except UnicodeDecodeError: return line.decode(locale.getpreferredencoding(False), "replace")


def wrap(name):
    j = load()[name]
    log = open(HOME / f"{name}.log", "ab")
    flags = 0x00004000 if j.get("low") and os.name == "nt" else 0   # BELOW_NORMAL_PRIORITY_CLASS
    env = {**os.environ, "PYTHONIOENCODING": os.environ.get("PYTHONIOENCODING") or ":backslashreplace"}      # a letter that Windows' old alphabet does not know ended a Python job; now it is written as \\u4e2d. The alphabet itself stays, for the job's own programs talk in it
    p = subprocess.Popen(j["cmd"], shell=True, cwd=j["cwd"], env=env, stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, creationflags=flags | (0x08000000 if os.name == "nt" else 0))
    update(name, child=p.pid)
    code = p.wait()
    (HOME / f"{name}.exit").write_text(str(code))
    update(name, ended=time.strftime("%Y-%m-%d %H:%M:%S"))


def line(words):
    """the command for the shell. One word: a whole command line, as it is. Several: each stays one word, only && || | > < stay signs of the shell"""
    if len(words) < 2: return "".join(words)
    signs = ("&&", "||", "|", "&", ">", ">>", "<", "2>&1", ";")
    if os.name == "nt":                                                                       # Windows reads the words for a .cmd file twice, and no way of writing survives both
        part = []
        for w in [*words, "&&"]:
            if w not in signs: part.append(w); continue
            if w in (">", ">>", "<", "2>&1"): continue
            if part and str(shutil.which(part[0]) or part[0]).lower().endswith((".cmd", ".bat")) and any('"' in x for x in part[1:]) and (sign := next((x for x in part[1:] if re.search(r"[&|<>^%]", x)), None)):
                raise SystemExit(f"{sign}: Windows cannot hand this to a .cmd file beside a word with a quote in it. Put the text into a file, or give the whole command as one word in quotes")
            part = []
    def quoted(w):
        if os.name != "nt": return shlex.quote(w)
        q = subprocess.list2cmdline([w])
        if not re.search(r'[()%!^"<>&|]', q): return q
        return re.sub(r'([()%!^"<>&| ])', r"^\1", q if q.startswith('"') else f'"{q}"')      # each sign loses its meaning for cmd, the quotes too: so none of them ends a word
    return " ".join(w if w in signs else quoted(w) for w in words)


def main(a):
    HOME.mkdir(parents=True, exist_ok=True)
    if not a or a[0] in ("-h", "--help", "help"):
        print(__doc__); return 0
    c = a[0]
    if c == "_wrap":
        wrap(a[1]); return 0
    if c == "run":
        name, rest = (a[1:] or [""])[0], a[2:]
        if not re.fullmatch(r"\w[\w.-]*", name): raise SystemExit("give the job a name: letters, digits, . _ - (jobs.py --help)")
        cwd, low, goal = os.getcwd(), False, None
        while rest and rest[0] != "--":
            if rest[0] in ("--cwd", "--goal") and (len(rest) < 2 or rest[0] == "--goal" and not rest[1].isdigit()): raise SystemExit(f"{rest[0]} needs {'a folder' if rest[0] == '--cwd' else 'the number of an open goal'} behind it")
            if rest[0] == "--cwd": cwd = rest[1]; rest = rest[2:]
            elif rest[0] == "--goal": goal = int(rest[1]); rest = rest[2:]
            elif rest[0] == "--low": low = True; rest = rest[1:]
            else: raise SystemExit(f"unknown option {rest[0]}")
        cmd = line(rest[1:])   # keeps quotes: " ".join turned bash -c "a; b" into a hung python prompt (2026-12-18)
        if not cmd: raise SystemExit("give the command after --")
        if os.name == "nt" and re.search(r"[\r\n]", cmd := cmd.strip()): raise SystemExit("Windows would run only the first line of this command: put the lines into a file and run that file")
        if not os.path.isdir(cwd): raise SystemExit(f"there is no folder {cwd}")
        if goal is None or goal not in open_goals():
            raise SystemExit(f"every job serves an open goal: --goal N (open goals: {sorted(open_goals())}; the logger-keeper agent sets one)")
        with _Lock():
          r = load()
          if name in r and state(name, r[name]) == "running": raise SystemExit(f"job {name} is still running")
          if twin := next((x for x in r if x != name and x.lower() == name.lower()), None): raise SystemExit(f"there is a job {twin} already: Windows takes both names for one file")
          for f in (HOME / f"{name}.log", HOME / f"{name}.exit"):
            try: f.unlink(missing_ok=True)
            except OSError: raise SystemExit(f"a program of the last run of {name} still writes its log: end it with jobs.py stop {name}, or take another name")
          r[name] = {"cmd": cmd, "cwd": cwd, "low": low, "goal": goal, "started": time.strftime("%Y-%m-%d %H:%M:%S"), "log": str(HOME / f"{name}.log")}
          save(r)
        flags = 0
        if os.name == "nt":
            flags = 0x00000008 | 0x00000200 | 0x01000000   # DETACHED_PROCESS | NEW_PROCESS_GROUP | BREAKAWAY_FROM_JOB
        try:
            p = subprocess.Popen([sys.executable, __file__, "_wrap", name], creationflags=flags, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=open(HOME / f"{name}.runner.log", "ab"), close_fds=True)
        except OSError:   # the parent's job object forbids breakaway: still detached and in its own group
            p = subprocess.Popen([sys.executable, __file__, "_wrap", name], creationflags=(flags & ~0x01000000) if os.name == "nt" else 0, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=open(HOME / f"{name}.runner.log", "ab"), close_fds=True)
        update(name, pid=p.pid)
        print(f"started {name} (runner pid {p.pid}); log {HOME / (name + '.log')}")
        return 0
    r = load()
    if c == "ls":
        for n, j in r.items():
            s = state(n, j)
            if "--all" in a or s.startswith(("running", "lost")):
                print(f"{n:24} {s:34} goal {j.get('goal', '-')!s:4} started {j['started']}  {' '.join(j['cmd'].split())[:70]}")
        return 0
    if c == "rearm":
        for n, j in r.items():
            if state(n, j) == "running":
                me = Path(__file__).as_posix(); print(f'{n}: Monitor command -> until python "{me}" done {n}; do sleep 15; done; python "{me}" status {n}')
            elif state(n, j) != "done" and not state(n, j).startswith(("failed", "stopped")):
                print(f"{n}: {state(n, j)}")
        return 0
    if c not in ("status", "tail", "done", "stop", "forget"): raise SystemExit(f"unknown command {c}\n\n{__doc__}")
    if len(a) < 2: raise SystemExit(f"which job? jobs.py {c} NAME (all names: jobs.py ls --all)")
    n = a[1]
    if n not in r and c == "done": print(f"no job named {n}: nothing to wait for"); return 0      # a watcher must end
    if n not in r: raise SystemExit(f"no job named {n}")
    j = r[n]
    if c == "done":
        return 1 if state(n, j) == "running" else 0
    if c == "tail":
        if len(a) > 2 and not a[2].isdigit(): raise SystemExit("how many lines? a number, please")
        k = int(a[2]) if len(a) > 2 else 20
        print("\n".join(plain(x) for x in Path(j["log"]).read_bytes().splitlines()[-k:]) if Path(j["log"]).exists() else "(no log yet)"); return 0
    if c == "status":
        print(json.dumps(j | {"state": state(n, j)}, indent=1)); print("--- log tail ---")
        main(["tail", n, "15"]); return 0
    if c == "stop":
        if state(n, j) != "running": print(f"{n} is not running: {state(n, j)}"); return 0
        import psutil; sys.path.append(str(HOME.parent / "hooks")); import family
        if not alive(j.get("pid"), j.get("started")) and not alive(j.get("child"), j.get("started")): raise SystemExit(f"{n} is starting this moment: try again in a second")
        tree = []
        for pid in (j.get("pid"), j.get("child")):                                                # the runner may be gone while its command goes on
            try: p = psutil.Process(pid) if alive(pid, j.get("started")) else None; tree += family.family(p) if p else []      # also what a shell let go
            except psutil.Error: pass
        tree = list(dict.fromkeys(tree))                                                      # its runner first told it to end would write an exit code: end all at once
        for x in tree:
            try: x.kill()
            except psutil.Error: pass
        psutil.wait_procs(tree, 5); (HOME / f"{n}.exit").write_text("stopped"); print(f"stopped {n} ({len(tree)} programs)"); return 0
    if c == "forget":
        if state(n, j) == "running": raise SystemExit("still running")
        with _Lock():
            r = load(); r.pop(n, None); save(r)
        return 0


if __name__ == "__main__":
    for s in (sys.stdout, sys.stderr): s.reconfigure(encoding="utf-8", errors="replace")   # progress bars in logs crashed tail on cp1252 (2026-12-18)
    sys.exit(main(sys.argv[1:]))
