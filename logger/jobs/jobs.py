"""Detached job runner + registry: jobs keep running if Claude Code is closed or starts anew (not when the PC itself was off); Claude only watches.
  jobs.py run NAME --goal N [--cwd DIR] [--gpu | --now] [--after JOB] [--low] -- COMMAND...
                                                        start detached (own process group, no Claude parent), log + exit file;
                                                        N = the open logger goal it serves (required: no job without a goal)
      The queue: jobs of all chats run one after another, so each has the whole speed and the PC stays quick. There are two
      lines, one for the processor and one (--gpu) for the graphics card.
      --now   takes no place and starts at once: for a server that never ends, and for a job that only waits for something
      --after JOB   starts when JOB is done; when JOB fails or is stopped, this one is not started
      --low   low priority. How much of the PC all jobs may use is the PC watchdog's work.
      A job started by another job belongs to it: it starts at once, keeps the place in the line until it ends too, and is
      stopped with it.
      The PC was off: jobs that ran or waited are "lost". Start them again, in their order (ls shows them).
  jobs.py ls [--all]                                    every job and its state (queued / running / done / failed / stopped / lost)
  jobs.py status NAME                                   details and the log's last lines
  jobs.py tail NAME [N]                                 last N log lines
  jobs.py done NAME                                     exit 0 when finished (for a watcher loop), 1 while it runs or waits in the queue
  jobs.py rearm                                         prints, for each running or queued job, the Monitor command that watches it
  jobs.py stop NAME                                     end a job and everything it started, or take it out of the queue
  jobs.py forget NAME                                   drop a finished job from the registry
State lives in ~/.claude-plus/jobs/: registry.json, NAME.log, NAME.exit (written by the wrapper when the command ends)."""
import json, locale, os, re, shlex, shutil, sqlite3, subprocess, sys, time
from pathlib import Path
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "hooks"))
try: from say import T      # the person's language (hooks/say.py)
except ImportError: T = lambda text, *x: re.sub(r"\{(\d)\}", lambda m: str(x[int(m[1])]), text)      # this file alone: English

HOME = Path(__file__).resolve().parent.parent / "jobs"
REG = HOME / "registry.json"
ACTIVE = ("running", "queued")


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
                try: s.f.seek(0); msvcrt.locking(s.f.fileno(), msvcrt.LK_NBLCK, 1); break
                except OSError: time.sleep(0.03)          # LK_LOCK would sleep a whole second each time
        else:
            import fcntl; fcntl.flock(s.f, fcntl.LOCK_EX)
    def __exit__(s, *e):
        if os.name == "nt":
            import msvcrt; s.f.seek(0); msvcrt.locking(s.f.fileno(), msvcrt.LK_UNLCK, 1)
        s.f.close()


def put(f, text):
    """the whole file at once: a reader never sees half of it"""
    HOME.mkdir(parents=True, exist_ok=True)
    tmp = f.with_name(f"{f.name}.{os.getpid()}.tmp"); tmp.write_text(text, encoding="utf-8")
    for _ in range(50):
        try: os.replace(tmp, f); return
        except PermissionError: time.sleep(0.1)   # (Windows: a reader holds it open this instant)
    raise SystemExit(f"{f} can not be written")


def save(r): put(REG, json.dumps(r, indent=1))
def ends(name, code): put(HOME / f"{name}.exit", str(code))


def update(name, **kw):
    """change one job's entry, read and written under the lock"""
    with _Lock():
        r = load()
        if name in r: r[name].update(kw); save(r)


def began(j): return j.get("at") or time.mktime(time.strptime(j["started"], "%Y-%m-%d %H:%M:%S"))      # "at" counts seconds: right also in the hour that comes twice when summer time ends


def alive(pid, since=None):
    if not pid:
        return False
    import psutil   # (asks Windows directly: no helper program, so no window ever opens)
    try:
        p = psutil.Process(pid)   # (Windows gives a dead one's number to a new program: that one began long after the job)
        return (os.name == "nt" or p.status() != psutil.STATUS_ZOMBIE) and not (since and p.create_time() > since + 60)      # Windows has no zombies, and its status() is slow
    except psutil.Error:
        return False


def age(j): return time.time() - began(j)


def state(name, j):
    for i in range(50):
        try: code = (HOME / f"{name}.exit").read_text().strip(); break
        except FileNotFoundError: code = j.get("code"); break          # somebody tidied the files away: the list knows it too
        except PermissionError:                                          # Windows: it is written this very instant. A waiting job must not fall over that
            if i == 49: raise
            time.sleep(0.1)
    if code is not None:
        return "done" if code == "0" else "stopped" if code == "stopped" else f"failed (exit {code})"
    if j.get("queued"): return "queued" if alive(j.get("pid"), began(j)) or not j.get("pid") and age(j) < 60 else "lost (it waited; the PC was off, or its runner was ended)"
    if not j.get("pid") and age(j) < 60: return "running"   # its runner is starting this instant
    return "running" if alive(j.get("pid"), began(j)) or alive(j.get("child"), began(j)) else "lost (the PC was off, or its runner was ended)"


def blockers(name, r):
    """the jobs that this queued one waits for: the one it comes after, else whoever runs in its line, and those who came first and could start themselves"""
    me, busy = r[name], lambda x: x in r and state(x, r[x]) in ACTIVE
    if me.get("after") and busy(me["after"]): return [me["after"]]
    if not me.get("line"): return []
    out = []
    for x, j in r.items():
        if x == name or me["line"] not in (j.get("line"), j.get("holds")): continue
        s = state(x, j)
        if s == "running" or s == "queued" and j.get("line") and j.get("turn", 0) < me["turn"] and not (j.get("after") and busy(j["after"])): out.append(x)
    return out


def wait_turn(name):
    """True: this job may start, and the list says that it runs. Asked and written under one lock, so two can never start together"""
    while True:
        r = load()
        if name in r and blockers(name, r) and not (HOME / f"{name}.exit").exists(): time.sleep(1); continue        # a look without the lock: many who wait hold up nobody
        with _Lock():
            r = load(); j = r.get(name)
            if not j or not j.get("queued") or (HOME / f"{name}.exit").exists(): return False                # stopped or taken off the list
            if not blockers(name, r):
                first = j.get("after"); how = first and (state(first, r[first]) if first in r else "gone from the list")
                if first and how != "done":
                    Path(j["log"]).write_text(f"not started: it should come after {first}, and that is {how}\n", encoding="utf-8")
                    ends(name, 125); return False
                j.pop("queued"); j["started"], j["at"] = time.strftime("%Y-%m-%d %H:%M:%S"), time.time(); j["pid"] = os.getpid(); save(r); return True


def group(name, make=False):
    """Windows: the group that holds a job and everything it starts, also a program whose shell has ended. Linux and macOS: the session of the runner does that"""
    if os.name != "nt": return None
    import ctypes, hashlib
    k = ctypes.WinDLL("kernel32", use_last_error=True); k.CreateJobObjectW.restype = k.OpenJobObjectW.restype = k.GetCurrentProcess.restype = ctypes.c_void_p
    title = "claude-plus-" + hashlib.sha256(f"{HOME}|{name}".lower().encode()).hexdigest()[:32]
    if not make: return k, k.OpenJobObjectW(0x0008, False, title)                # the right to end it
    h = k.CreateJobObjectW(None, title)
    if h:
        limits = (ctypes.c_byte * 144)(); limits[16:20] = (0x0800).to_bytes(4, "little")          # a program that wants out of it (another job started here) may leave
        k.SetInformationJobObject(ctypes.c_void_p(h), 9, limits, 144); k.AssignProcessToJobObject(ctypes.c_void_p(h), ctypes.c_void_p(k.GetCurrentProcess()))
    return k, h                                                                   # stays open as long as the runner lives


def plain(line):
    """a line of a log: the programs of a job write in UTF-8 or in the alphabet of this PC"""
    try: return line.decode("utf-8")
    except UnicodeDecodeError: return line.decode(locale.getpreferredencoding(False), "replace")


def wrap(name):
    update(name, pid=os.getpid()); held = group(name, make=True)
    if load().get(name, {}).get("queued") and not wait_turn(name): return
    j = load()[name]; os.environ["CLAUDE_PLUS_JOB"] = name
    log = open(j["log"], "ab")
    flags = 0x00004000 if j.get("low") and os.name == "nt" else 0   # BELOW_NORMAL_PRIORITY_CLASS
    env = {**os.environ, "PYTHONIOENCODING": os.environ.get("PYTHONIOENCODING") or ":backslashreplace"}      # a letter that Windows' old alphabet does not know ended a Python job; now it is written as \\u4e2d. The alphabet itself stays, for the job's own programs talk in it
    p = subprocess.Popen(j["cmd"], shell=True, cwd=j["cwd"], env=env, stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, creationflags=flags | (0x08000000 if os.name == "nt" else 0))
    update(name, child=p.pid)
    code = p.wait()
    ends(name, code)
    update(name, ended=time.strftime("%Y-%m-%d %H:%M:%S"), code=str(code))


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
        cwd, low, goal, lane, after = os.getcwd(), False, None, "processor", None
        while rest and rest[0] != "--":
            if rest[0] in ("--cwd", "--goal") and (len(rest) < 2 or rest[0] == "--goal" and not rest[1].isdigit()): raise SystemExit(f"{rest[0]} needs {'a folder' if rest[0] == '--cwd' else 'the number of an open goal'} behind it")
            if rest[0] == "--cwd": cwd = rest[1]; rest = rest[2:]
            elif rest[0] == "--goal": goal = int(rest[1]); rest = rest[2:]
            elif rest[0] == "--gpu": lane = "graphics"; rest = rest[1:]
            elif rest[0] == "--now": lane = None; rest = rest[1:]
            elif rest[0] == "--after":
                if len(rest) < 2 or rest[1].startswith("--"): raise SystemExit("--after needs the name of a job behind it")
                after = rest[1]; rest = rest[2:]
            elif rest[0] == "--low": low = True; rest = rest[1:]
            else: raise SystemExit(f"unknown option {rest[0]}")
        cmd = line(rest[1:])   # keeps quotes: " ".join turned bash -c "a; b" into a hung python prompt (2026-12-18)
        if not cmd: raise SystemExit("give the command after --")
        if os.name == "nt" and re.search(r"[\r\n]", cmd := cmd.strip()): raise SystemExit("Windows would run only the first line of this command: put the lines into a file and run that file")
        father = os.environ.get("CLAUDE_PLUS_JOB"); waits = not lane or re.search(r"kaggle_run\.py\W+wait\b", cmd)
        if father or waits: lane = None                                                       # part of a job that has its place; or it only waits
        if not os.path.isdir(cwd): raise SystemExit(f"there is no folder {cwd}")
        if goal is None or goal not in open_goals():
            raise SystemExit(f"every job serves an open goal: --goal N (open goals: {sorted(open_goals())}; the logger-keeper agent sets one)")
        with _Lock():
          r = load()
          if name in r and state(name, r[name]) in ACTIVE: raise SystemExit(f"job {name} is still {state(name, r[name])}")
          if twin := next((x for x in r if x != name and x.lower() == name.lower()), None): raise SystemExit(f"there is a job {twin} already: Windows takes both names for one file")
          if after:
            if after not in r: raise SystemExit(f"--after {after}: there is no such job (all names: jobs.py ls --all)")
            x = after
            while x in r and x != name and state(x, r[x]) == "queued": x = r[x].get("after")
            if x == name: raise SystemExit(f"--after {after}: that one waits for {name} itself")      # a ring would wait for ever
          for k in range(1, 100):                                                               # a program that the last run left behind may still write its log: then the next one gets a log of its own
            log = HOME / (f"{name}.log" if k == 1 else f"{name}.{k}.log")
            try: log.unlink(missing_ok=True); break
            except OSError: pass
          else: raise SystemExit(f"a hundred programs of earlier runs still write the logs of {name}: take another name")
          for _ in range(50):
            try: (HOME / f"{name}.exit").unlink(missing_ok=True); break
            except PermissionError: time.sleep(0.1)                                             # somebody reads it this instant
          else: raise SystemExit(f"the end of the last run of {name} cannot be taken away: take another name")
          up = r.get(father, {})
          r[name] = {"cmd": cmd, "cwd": cwd, "low": low, "goal": goal, "started": time.strftime("%Y-%m-%d %H:%M:%S"), "at": time.time(), "log": str(log),
                     "line": lane, "holds": None if waits else up.get("line") or up.get("holds"), "father": father, "after": after, "queued": True, "turn": max((j.get("turn", 0) for j in r.values()), default=0) + 1}
          ahead = blockers(name, r)
          save(r)
        flags = 0
        if os.name == "nt":
            flags = 0x00000008 | 0x00000200 | 0x01000000   # DETACHED_PROCESS | NEW_PROCESS_GROUP | BREAKAWAY_FROM_JOB
        try:
            p = subprocess.Popen([sys.executable, __file__, "_wrap", name], creationflags=flags, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=open(HOME / f"{name}.runner.log", "ab"), close_fds=True, start_new_session=os.name != "nt")
        except OSError:   # the parent's job object forbids breakaway: still detached and in its own group
            p = subprocess.Popen([sys.executable, __file__, "_wrap", name], creationflags=(flags & ~0x01000000) if os.name == "nt" else 0, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=open(HOME / f"{name}.runner.log", "ab"), close_fds=True, start_new_session=os.name != "nt")
        update(name, pid=p.pid)
        print((T("queued {0}: it starts by itself after {1}. A server, or a job that only waits: use --now", name, ', '.join(ahead)) if ahead else f"started {name}") + (" " + T("(runner pid {0}); log {1}", p.pid, log)))
        return 0
    r = load()
    if c == "ls":
        for n, j in r.items():
            s = state(n, j)
            if s == "queued" and (ahead := blockers(n, r)): s = "queued behind " + ", ".join(ahead)
            if "--all" in a or s.startswith(("running", "queued", "lost")):
                print(f"{n:24} {s:34} goal {j.get('goal', '-')!s:4} started {j['started']}  {' '.join(j['cmd'].split())[:70]}")      # plain: programs read it
        return 0
    if c == "rearm":
        for n, j in r.items():
            if state(n, j) in ACTIVE:
                me = Path(__file__).as_posix(); print(f'{n}: Monitor command -> until python "{me}" done {n}; do sleep 15; done; python "{me}" status {n}')      # plain: programs read it
            elif state(n, j) != "done" and not state(n, j).startswith(("failed", "stopped")):
                print(f"{n}: {state(n, j)}")
        return 0
    if c not in ("status", "tail", "done", "stop", "forget"): raise SystemExit(f"unknown command {c}\n\n{__doc__}")
    if len(a) < 2: raise SystemExit(f"which job? jobs.py {c} NAME (all names: jobs.py ls --all)")
    n = a[1]
    if n not in r and c == "done": print(T("no job named {0}: nothing to wait for", n)); return 0      # a watcher must end
    if n not in r: raise SystemExit(f"no job named {n}")
    j = r[n]
    if c == "done":
        return 1 if state(n, j) in ACTIVE else 0
    if c == "tail":
        if len(a) > 2 and not a[2].isdigit(): raise SystemExit("how many lines? a number, please")
        k = int(a[2]) if len(a) > 2 else 20
        print("\n".join(plain(x) for x in Path(j["log"]).read_bytes().splitlines()[-k:]) if Path(j["log"]).exists() else T("(no log yet)")); return 0
    if c == "status":
        print(json.dumps(j | {"state": state(n, j)}, indent=1)); print(T("--- log tail ---"))
        main(["tail", n, "15"]); return 0
    if c == "stop":
        if state(n, j) not in ACTIVE: print(T("{0} is not running: {1}", n, state(n, j))); return 0
        import psutil; sys.path.append(str(HOME.parent / "hooks")); import family
        for x, q in r.items():                                                                    # the jobs it started are a part of it
            if q.get("father") == n and x != n and state(x, q) in ACTIVE: main(["stop", x])
        if not alive(j.get("pid"), began(j)) and not alive(j.get("child"), began(j)): raise SystemExit(f"{n} is starting this moment: try again in a second")
        tree = []
        for pid in (j.get("pid"), j.get("child")):                                                # the runner may be gone while its command goes on
            try: p = psutil.Process(pid) if alive(pid, began(j)) else None; tree += family.family(p) if p else []      # also what a shell let go
            except psutil.Error: pass
        if os.name != "nt" and j.get("pid"):                                                      # a program whose shell has ended: the session still names it
            for x in psutil.process_iter():
                try: tree += [x] if os.getsid(x.pid) == j["pid"] and x.pid != os.getpid() else []
                except OSError: pass
        tree = list(dict.fromkeys(tree)); ends(n, "stopped")          # said first: nobody takes it for lost in between
        if os.name == "nt":                                                                    # all at once, and before the runner ends: the group has its name only as long as that lives
            import ctypes
            k, h = group(n)
            if h: k.TerminateJobObject(ctypes.c_void_p(h), 1); k.CloseHandle(ctypes.c_void_p(h))
        for x in tree:
            try: x.kill()
            except psutil.Error: pass
        psutil.wait_procs(tree, 5); ends(n, "stopped"); update(n, code="stopped"); print(T("stopped {0} ({1} programs)", n, len(tree))); return 0
    if c == "forget":
        with _Lock():
            r = load()
            if n in r and state(n, r[n]) in ACTIVE: raise SystemExit(f"still {state(n, r[n])}")
            if waits := [x for x, q in r.items() if q.get("after") == n and state(x, q) == "queued"]: raise SystemExit(f"{', '.join(waits)} waits for the result of {n}")
            r.pop(n, None); save(r)
        return 0


if __name__ == "__main__":
    for s in (sys.stdout, sys.stderr): s.reconfigure(encoding="utf-8", errors="replace")   # progress bars in logs crashed tail on cp1252 (2026-12-18)
    sys.exit(main(sys.argv[1:]))
