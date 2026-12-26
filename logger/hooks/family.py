"""Which programs belong to a background task of Claude Code. One rule, read from the system, nothing guessed:
the task's first program is the child of Claude Code that holds the task's output file open; its family is all that has its parent or its group in the family.
Its command line tells nothing: since Claude Code 2.1.358 the command comes in by another way. Git Bash has parents and groups of its own, which Windows does not know; its own `ps` tells them."""
import ctypes, glob, os, re, subprocess, tempfile


def outputs(sid, i=""):
    """the file (all of them without a task) into which Claude Code lets a task write: tasks/ID.output in its own temporary folder"""
    return [f for d in {tempfile.gettempdir(), os.environ.get("CLAUDE_CODE_TMPDIR") or "/tmp", "/tmp"} for f in glob.glob(os.path.join(glob.escape(d), "claude*", "*", sid, "tasks", (glob.escape(i) or "*") + ".output"))]


def holders(f, kids):
    """those of these programs that hold a file open. Windows is asked at the file, which takes no time and cannot hang"""
    import psutil
    if os.name != "nt":
        def has(p):
            try: return any(os.path.realpath(x.path) == os.path.realpath(f) for x in p.open_files())
            except (psutil.Error, OSError): return False
        return [p for p in kids if has(p)]
    k, n = ctypes.WinDLL("kernel32"), ctypes.WinDLL("ntdll"); k.CreateFileW.restype = ctypes.c_void_p
    h = ctypes.c_void_p(k.CreateFileW(ctypes.c_wchar_p("\\\\?\\" + os.path.abspath(f)), 0x80, 7, None, 3, 0x02000000, None))      # asks only for its facts, stands in nobody's way
    if h.value == ctypes.c_void_p(-1).value: return []
    ids, io = (ctypes.c_size_t * 4097)(), (ctypes.c_size_t * 2)()
    try: bad = n.NtQueryInformationFile(h, io, ids, ctypes.sizeof(ids), 47)      # FileProcessIdsUsingFileInformation: how many, then their numbers
    finally: k.CloseHandle(h)
    have = set() if bad else set(ids[1:1 + (ids[0] & 0xFFFFFFFF)]); return [p for p in kids if p.pid in have]


def alive(sid):
    """{task: its first program} of all commands that run in the background of this chat, asked from a hook of the same Claude Code; None without psutil"""
    try: import psutil
    except ImportError: return None
    out, up = {}, psutil.Process().parents(); files = [(os.path.getctime(f), f) for f in outputs(sid)]
    for home in up:
        try: kids = [(p.create_time(), p) for p in home.children() if p not in up and p.pid != os.getpid()]
        except psutil.Error: continue
        for at, f in files:
            near = [p for t, p in kids if os.name != "nt" or abs(t - at) < 60]      # program and file begin together: spares Windows hundreds of slow questions about old files
            if near and (had := holders(f, near)): out[os.path.basename(f)[:-7]] = min(had, key=lambda p: p.create_time())
    return out


def first(sid, i, home):
    """the first program of a task, None when it has ended; home = Claude Code. A child that only reads the file came later"""
    import psutil
    try:
        kids = home.children(); return min((p for f in outputs(sid, i) for p in holders(f, kids)), key=lambda p: p.create_time(), default=None)
    except psutil.Error: return None


def table(fam):
    """(number, parent, group, number in the system) of each program, from the side that knows groups"""
    import psutil
    if os.name != "nt":
        for p in psutil.process_iter(["ppid"]):
            try: yield p.pid, p.info["ppid"], os.getpgid(p.pid), p.pid
            except OSError: pass
        return
    for p in fam:
        try: d = os.path.dirname(p.exe()) if p.name().lower() in ("bash.exe", "sh.exe") else ""
        except (psutil.Error, OSError): continue
        ps = next((x for x in (os.path.join(d, "ps.exe"), os.path.join(d, "..", "usr", "bin", "ps.exe")) if d and os.path.exists(x)), None)
        if not ps: continue
        try: text = subprocess.run([ps, "-l"], capture_output=True, stdin=subprocess.DEVNULL, timeout=15, creationflags=0x08000000).stdout.decode("utf-8", "replace")
        except (OSError, subprocess.TimeoutExpired): return
        yield from (tuple(map(int, m)) for m in re.findall(r"(?m)^\s*[A-Z]?\s*(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s", text)); return


def family(p):
    """this program with everything it started, also what a shell let go or put into a group of its own"""
    import psutil
    fam, new, rows = {}, [p], None
    while new:
        for x in new:
            fam[x.pid] = x
            try: fam.update({y.pid: y for y in x.children(recursive=True) if y.pid not in fam})
            except psutil.Error: pass
        if rows is None: rows = list(table(list(fam.values())))
        ours, new = {r[0] for r in rows if r[3] in fam}, []
        for _, up, group, pid in rows:
            if pid not in fam and (up in ours or group in ours):
                try: new.append(psutil.Process(pid))
                except psutil.Error: pass
    return list(fam.values())


def end(p, spare=()):
    """ends this program and its whole family, never the one that asks nor those above it; the programs that are still there afterwards"""
    import psutil
    me = psutil.Process(); keep = {me.pid, *(x.pid for x in me.parents()), *spare}; all_ = [x for x in family(p) if x.pid not in keep]
    for x in all_:
        try: x.kill()
        except psutil.Error: pass
    return psutil.wait_procs(all_, timeout=5)[1]
