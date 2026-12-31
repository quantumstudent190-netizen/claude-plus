"""Usage containers: every program has a place in line, so what you see and play stays quick while heavy work uses the rest at full speed.

  No game runs: everybody may use the whole PC except one processor thread. Only the rank decides: windows on screen first,
  then Claude's helpers, last the heavy jobs and programs in the background. A lower one steps back the moment a higher one
  needs the processor. (Measured with measure_feel.py: as smooth as a ceiling of 60%, and half as much work again done.)
  A game runs: rank alone does not do for a game, so the others also get ceilings.

  game     first in line, never limited: its reserve follows its own busy level of the last 3 minutes plus 30% headroom, at
           least half the PC, and is made by keeping jobs and background programs off those processor threads
  open     programs with a window on screen (your browser, the Claude app): in a game at least half the PC, and always a
           full turn on the graphics card; the one you are using has normal priority, the others give way to a game.
           A program that had a window before counts from the moment it starts, before its window is there, and for half an
           hour after it was minimized. Its own ranking is kept: a browser puts its hidden tabs last by itself
  claude   Claude's helpers and jobs: medium priority, heavy ones last, also for the disk. In a game they may only fill the
           PC up to 60%, counting what everyone uses. Heavy jobs of all chats wait for each other (jobs/jobs.py)
  apps     every program without a window on screen: low priority; in a game up to 90% of the PC, counting what everyone uses
  windows  Windows itself, game launchers, sound, input and graphics drivers: never limited, with a thread kept free

A ceiling is a set of processor threads, which Windows enforces and children inherit, so a program cannot pass it, and
it moves live without closing anything. RAM is softer: when the PC is nearly full (in a game: over its ceiling), memory of
Claude's work and of background programs is handed back to Windows.
Graphics cards have no hard limit in Windows, so jobs and background programs only get a lower turn on the card.
The watchdog runs tick() every 2 s.

Linux and macOS: only Claude's helpers and jobs (and programs you gave a limit) are held back, everything else is left alone:
there is no way to see every window there, and a priority once lowered cannot be raised again without the administrator.
Linux: the same processor threads. macOS has no such ceiling: Claude's heavy work goes to the system's own
background level while a game runs or the Mac is busy, and comes back after.

  python containers.py                       show the containers
  python containers.py claude 40 | apps 80   move a ceiling for the time a game runs (percent of the PC)
  python containers.py reserve auto | 66     processor share only the game may use (auto measures the game)
  python containers.py limit NAME 25 | off   give one program its own ceiling, always; claude and apps can be named too
  python containers.py game NAME             also treat NAME as a game
  python containers.py nogame NAME           never treat NAME as a game (a tool that lies in a folder of games)
  python containers.py on | off              off gives every program the whole PC back"""
import ctypes, json, math, os, re, struct, subprocess, sys, time
from collections import deque
from pathlib import Path
import psutil
sys.path.append(str(Path(__file__).resolve().parent.parent / "hooks"))
try: from say import T      # the person's language (hooks/say.py)
except ImportError: T = lambda text, *x: re.sub(r"\{(\d)\}", lambda m: str(x[int(m[1])]), text)      # this file alone: English

HOME = Path(__file__).resolve().parent
CONF, STATE, KNOWN = HOME / "containers.json", HOME / "containers-now.json", HOME / "containers-known.json"
REG = HOME.parent / "jobs" / "registry.json"
DEFAULT = {"on": True, "claude": 60, "apps": 90, "reserve": "auto", "limits": {},
           "games": ["forza", "robloxplayerbeta", "minecraft.windows", "fortniteclient", "valorant-win64"], "nogames": []}
GAME_DIRS = ("\\steamapps\\common\\", "\\xboxgames\\", "\\epic games\\", "\\riot games\\", "\\gog galaxy\\games\\")
NOT_GAMES = ("wallpaper_engine", "wallpaper32", "wallpaper64", "crash", "launcher", "helper", "redist", "steamvr", "riotclient",
             "epicwebhelper", "service", "anticheat")
WINDOWS = ("explorer", "dwm", "csrss", "winlogon", "fontdrvhost", "sihost", "ctfmon", "taskhostw", "svchost", "runtimebroker", "shellhost",
           "shellexperiencehost", "startmenuexperiencehost", "searchhost", "textinputhost", "tabtip", "smartscreen", "audiodg",
           "taskmgr", "consent", "lockapp", "logonui", "userinit", "dllhost", "applicationframehost", "systemsettings",
           "gameinput", "gamebar", "xbox", "xgamehelper", "gamingservices", "steam", "epicgameslauncher", "epicwebhelper",
           "riotclient", "galaxyclient", "battle.net", "robloxplayerlauncher", "amdow", "amdrs", "atiecl", "radeonsoftware", "cncmd", "nvcontainer",
           "nvdisplay", "windhawk", "wpcmon", "useroobebroker")
TOOLS = ("git", "bash", "sh", "grep", "rg", "sed", "awk", "find", "sleep", "python", "node", "cl", "link", "clang", "cargo", "rustc",
         "compile", "cmake", "ninja", "make", "uv", "uvx", "pwsh", "mspdbsrv", "lean", "conhost", "cmd")   # orphans of a dead Claude shell
SOUND = ("discord", "spotify", "teams", "ms-teams", "obs64", "vlc")   # low priority would make sound crackle
BROWSERS = {"comet", "chrome", "msedge", "firefox", "brave", "opera", "vivaldi", "arc", "zen", "librewolf", "chromium", "thorium", "waterfox"}
START, REST = 120, 1800   # seconds: how long a starting program is helped, and how long one keeps its place without a window
NO_PLAY = ("studio", "editor", "sdk", "blender", "obs32", "obs64", "aseprite", "krita")      # tools for making games: Windows takes them for games (RobloxStudio), but somebody works there
N = os.cpu_count() or 1
OURS = str(HOME.parent).lower() + os.sep
POSIX, MAC = os.name != "nt", sys.platform == "darwin"
if POSIX: NORMAL, BELOW, IDLE = 0, 5, 10; GAME_DIRS = ("/steamapps/common/",)      # Linux and macOS: Steam only
else: NORMAL, BELOW, IDLE = psutil.NORMAL_PRIORITY_CLASS, psutil.BELOW_NORMAL_PRIORITY_CLASS, psutil.IDLE_PRIORITY_CLASS; ntdll = ctypes.WinDLL("ntdll")
CLAUDE_APP = ("/claude-desktop/", "/claude.app/")      # the app itself on Linux and macOS, not the command line


def snapshot_posix():
    """the same list from psutil; `session` is 1 for your own programs, 0 for those of the system and of others"""
    out, me = {}, os.getuid()
    for p in psutil.process_iter(["ppid", "name", "create_time", "cpu_times", "memory_info", "uids"]):
        i = p.info; t, m, u = i["cpu_times"], i["memory_info"], i["uids"]; name = (i["name"] or "").lower()
        if p.pid: out[p.pid] = (i["ppid"] or 0, "claude" if name.startswith("claude-desktop") else name.removesuffix(".exe"), int(((i["create_time"] or 0) + 11644473600) * 1e7), t.user + t.system if t else 0.0, m.rss if m else 0, int(bool(u) and u.real == me))
    return out


def snapshot():
    """{pid: (ppid, name, created, cpu seconds, RAM bytes, session)} of every process, in one cheap Windows call"""
    if POSIX: return snapshot_posix()
    size = ctypes.c_ulong(1 << 20)
    while True:
        buf = ctypes.create_string_buffer(size.value)
        r = ntdll.NtQuerySystemInformation(5, buf, size, ctypes.byref(size)) & 0xFFFFFFFF
        if r == 0: break
        if r != 0xC0000004: raise OSError(f"process list refused: {r:#x}")
        size.value += 1 << 16
    out, off, raw, base = {}, 0, buf.raw, ctypes.addressof(buf)
    while True:
        step, = struct.unpack_from("<I", raw, off)
        created, user, kernel, length, ptr = struct.unpack_from("<qqqH6xQ", raw, off + 32)
        pid, ppid, _, session = struct.unpack_from("<QQII", raw, off + 80)
        ram, = struct.unpack_from("<Q", raw, off + 144)
        name = raw[ptr - base:ptr - base + length].decode("utf-16-le", "replace").lower() if ptr else ""
        if pid: out[pid] = (ppid, name.removesuffix(".exe"), created, (user + kernel) / 1e7, ram, session)
        if not step: return out
        off += step


def wrong():
    """what is wrong with the settings file, in plain words; "" when it is right or not there yet"""
    percent = lambda x: type(x) is int and 1 <= x <= 100; name = lambda x: isinstance(x, str)
    good = {"on": lambda x: type(x) is bool, "claude": percent, "apps": percent, "reserve": lambda x: x == "auto" or type(x) is int and 0 <= x <= 90,
            "limits": lambda x: isinstance(x, dict) and all(percent(v) for v in x.values()), "games": lambda x: isinstance(x, list) and all(map(name, x)), "nogames": lambda x: isinstance(x, list) and all(map(name, x))}
    try: c = json.loads(CONF.read_text(encoding="utf-8-sig"))
    except FileNotFoundError: return ""
    except (OSError, ValueError) as e: return f"it cannot be read: {e}"
    if not isinstance(c, dict): return "it is no list of settings in { }"
    return next((f"{k!r} has a value that does not fit" for k, ok in good.items() if k in c and not ok(c[k])), "")


RIGHT = {}                                                                # the last settings that were right: a slip of the hand in the file changes nothing


def config():
    if not wrong():
        try: RIGHT.clear(); RIGHT.update(json.loads(CONF.read_text(encoding="utf-8-sig")))
        except (OSError, ValueError): pass
        return {**DEFAULT, **RIGHT}
    return {**DEFAULT, **(RIGHT or {"on": False})}                        # it began with a file nobody can trust: no limits at all until it is repaired


def save(c):
    t = CONF.with_suffix(".tmp"); t.write_text(json.dumps(c, indent=1), encoding="utf-8"); os.replace(t, CONF)


def job_pids():
    try: return {p for j in json.loads(REG.read_text(encoding="utf-8")).values() for p in (j.get("pid"), j.get("child")) if p}
    except (OSError, ValueError, AttributeError): return set()


def threads(percent):
    return max(1, min(N, int(N * percent / 100 + 1e-6)))


def in_front():
    """pid of the window you are using"""
    if POSIX: return None
    u = ctypes.WinDLL("user32"); u.GetForegroundWindow.restype = ctypes.c_void_p
    q = ctypes.c_ulong(); w = u.GetForegroundWindow()
    if w: u.GetWindowThreadProcessId(ctypes.c_void_p(w), ctypes.byref(q))
    return q.value


def windows_open(snap):
    """(pid of the window you are using, pids of every program with a window on screen)"""
    if POSIX: return None, set()
    u, dwm = ctypes.WinDLL("user32"), ctypes.WinDLL("dwmapi"); u.GetForegroundWindow.restype = ctypes.c_void_p
    each = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def owner(w):
        q = ctypes.c_ulong(); u.GetWindowThreadProcessId(ctypes.c_void_p(w), ctypes.byref(q)); return q.value
    def program(w):                                                  # a Store app hides behind a frame window: look inside it
        pid, inside = owner(w), []
        if snap.get(pid, (0, ""))[1] != "applicationframehost": return pid
        def look(x, _): inside.append(owner(x)); return True
        u.EnumChildWindows(ctypes.c_void_p(w), each(look), None)
        return next((p for p in inside if p != pid), pid)
    pids = set()
    def top(w, _):
        h, hidden = ctypes.c_void_p(w), ctypes.c_int()
        if u.IsWindowVisible(h) and not u.IsIconic(h) and u.GetWindowTextLengthW(h):
            dwm.DwmGetWindowAttribute(h, 14, ctypes.byref(hidden), 4)    # 14 = cloaked: Windows keeps it off the screen
            if not hidden.value: pids.add(program(w))
        return True
    u.EnumWindows(each(top), None)
    front = u.GetForegroundWindow()
    return program(front) if front else None, pids & set(snap)


def windows_games(at=[0, frozenset()]):
    """the programs Windows itself has seen as games (its Game Bar keeps them), looked up again every 5 minutes"""
    if os.name != "nt" or time.time() - at[0] < 300: return at[1]
    import winreg; found = set()
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"System\GameConfigStore\Children") as all_:
            for i in range(winreg.QueryInfoKey(all_)[0]):
                try:
                    with winreg.OpenKey(all_, winreg.EnumKey(all_, i)) as one: found.add(str(winreg.QueryValueEx(one, "MatchedExeFullPath")[0]).lower())
                except OSError: pass      # an entry without a path
    except OSError: pass
    at[:] = [time.time(), frozenset(found)]; return at[1]


def is_game(name, path):
    """by where it lies, or because Windows knows it; path is asked only when the name does not rule it out"""
    if any(w in name for w in NOT_GAMES + NO_PLAY) or name in config()["nogames"]: return False
    if name.startswith(WINDOWS) and not name.startswith("steam"): return False      # steam.exe itself lies in no folder of games; SteamWorld Dig does
    p = path(); return any(d in p for d in GAME_DIRS) or p in windows_games()


def playing():
    """the name of a game that is open now, or "" """
    named = tuple(config()["games"])
    for p in psutil.process_iter(["name"]):
        name = (p.info["name"] or "").lower().removesuffix(".exe")
        def path(p=p):
            try: return p.exe().lower()
            except (psutil.Error, OSError): return ""
        if named and name.startswith(named) and name not in config()["nogames"] or is_game(name, path): return name
    return ""


def ceilings(c, gaming, used, game_peak=0):
    """{container: set of threads}. used = percent of the PC each container uses now (its recent peak)"""
    if gaming and c["reserve"] == "auto":
        kept = max(N // 2, math.ceil((game_peak * 1.3 + used.get("windows", 0)) / 100 * N) + 1)
        kept = max(0, min(N - 2, kept))
    elif gaming: kept = min(N - 1, round(N * c["reserve"] / 100))
    else:                                                            # the rank does it; one thread stays free for Windows and the windows on screen
        free = set(range(1 if N > 2 else 0, N))
        return {"claude": free, "apps": free, "open": set(range(N)), **{n: set(range(N - min(len(free), threads(p)), N)) for n, p in c["limits"].items()}}
    free, total = N - kept, sum(used.values())
    claude = min(free, max(min(2, free), threads(c["claude"] - (total - used.get("claude", 0)))))
    others = total - used.get("apps", 0) - used.get("claude", 0)
    apps = min(free, max(min(2, free), threads(c["apps"] - others)))
    # half the PC is always there for the windows on screen: the game has the other half to itself, and wins ties by priority
    seen = N - (N // 2 if c["reserve"] == "auto" else kept)
    front = min(seen, max(min(N - N // 2, seen), threads(c["apps"] - others + used.get("open", 0))))
    out = {"claude": set(range(N - claude, N)), "apps": set(range(N - apps, N)),
           "open": set(range(N - front, N))}
    for name, pct in c["limits"].items(): out[name] = set(range(N - min(free, threads(pct)), N))
    return out


def rank(box, chat, front, gaming, heavy, plays):
    """the place in line of one program; None = its own stays. chat = Claude Code itself, front = the window in use, plays() = it makes sound"""
    if chat or box == "open" and (front or not gaming): return NORMAL
    if box == "claude": return IDLE if heavy else BELOW              # a big build and a small helper share Claude's threads: the build steps back, or the small one waits seconds just to start
    if plays(): return None
    return BELOW if box == "open" else IDLE


class Containers:
    def __init__(self, log=print):
        self.log, self.kin, self.paths, self.plays, self.done, self.refused = log, {}, {}, {}, {}, set()
        self.prev, self.when, self.peaks, self.trimmed, self.game = None, 0, deque(maxlen=5), {}, deque(maxlen=90)
        self.checked, self.gaming, self.shown = 0, None, None
        self.heavy, self.load, self.own, self.shown_at = {}, {}, set(), {}
        try: self.known = {n: float(t) for n, t in json.loads(KNOWN.read_text(encoding="utf-8")).items()}
        except (OSError, ValueError, AttributeError): self.known = {}
        self.me = os.getpid(); self.low, self.busy = {}, False

    def path(self, pid, created):
        if (pid, created) not in self.paths:
            try: self.paths[pid, created] = psutil.Process(pid).exe().lower()
            except (psutil.Error, OSError): self.paths[pid, created] = ""
        return self.paths[pid, created]

    def remember(self, names):
        """programs with a window now: next time they are helped while they start. Forgotten after a month without one"""
        now = time.time(); names = {n for n in names if n not in TOOLS and not n.startswith(("python", "powershell", "windowsterminal"))}
        self.shown_at.update(dict.fromkeys(names, now))
        if any(now - self.known.get(n, 0) > 86400 for n in names):
            self.known = {n: t for n, t in {**self.known, **dict.fromkeys(names, now)}.items() if now - t < 30 * 86400}
            t = KNOWN.with_suffix(".tmp"); t.write_text(json.dumps(self.known), encoding="utf-8"); os.replace(t, KNOWN)

    def expected(self, name, born, clicked):
        """no window now, but it had one a moment ago, or it just started and is known for its window or was started by a click"""
        now = time.time()
        return now - self.shown_at.get(name, 0) < REST or (clicked or name in self.known or name in BROWSERS) and now - (born / 1e7 - 11644473600) < START

    def sort(self, snap, c, seen=()):
        """{pid: container}, and the pids that belong to a background job"""
        jobs, box, work = job_pids(), {}, set()
        names = {snap[p][1] for p in seen if p in snap}
        apps = {self.path(p, snap[p][2]) for p in seen if p in snap and snap[p][1] == "claude"}   # the Claude app, not its command line
        if POSIX: apps = {x for x in (self.path(p, v[2]) for p, v in snap.items() if v[1] == "claude" and v[5]) if any(d in x for d in CLAUDE_APP)}
        mine = snap[self.me][5]

        def place(pid, deep=0):
            if pid in box: return box[pid]
            if pid not in snap or deep > 60: return None
            ppid, name, born, _, _, session = snap[pid]
            parent = snap.get(ppid)
            family = place(ppid, deep + 1) if parent and parent[2] <= born else None
            mine_too = name in BROWSERS and (pid in seen or family == "open")      # your browser, also when a link in the Claude app opened it
            if family == "open" and parent[1] == "claude": family = "claude"      # what the Claude app starts is Claude's work
            if family is None and ppid in self.kin and self.kin[ppid][0] <= born: family = self.kin[ppid][1]   # its parent has ended
            if POSIX and self.kin.get(pid, (0, ""))[:2] == (born, "claude"): family = "claude"      # its parent ended and the system took it over: still Claude's
            if pid in jobs or (ppid in work and parent and parent[2] <= born): work.add(pid)
            if session != mine or pid == self.me: b = "windows"
            elif any(name.startswith(g) for g in c["games"]) and name not in c["nogames"]: b = "game"
            elif name in c["limits"] and name not in ("claude", "apps"): b = name
            elif name.startswith("steam") and is_game(name, lambda: self.path(pid, born)): b = "game"
            elif name.startswith(WINDOWS): b = "windows"
            elif mine_too: b = "open"
            elif name == "claude" and self.path(pid, born) in apps: b = "open"
            elif name == "claude" or pid in jobs or family == "claude": b = "claude"
            elif is_game(name, lambda: self.path(pid, born)): b = "game"
            elif parent is None and name in TOOLS or (parent is None or POSIX) and self.path(pid, born).startswith(OURS): b = "claude"      # its shell has ended; or a helper that lives in our own folder
            else: b = "open" if name in names or family == "open" or self.expected(name, born, family == "windows" and bool(parent) and parent[1] == "explorer") else "apps"
            box[pid] = b
            return b
        for pid in snap: place(pid)
        self.kin = {**{p: v for p, v in self.kin.items() if p not in snap and time.time() - v[2] < 600},
                    **{p: (snap[p][2], "claude" if snap[p][1] == "claude" else b, time.time()) for p, b in box.items()}}
        return box, work

    def apply(self, pid, born, cpus, nice, gpu):
        want = (tuple(sorted(cpus)), nice, gpu)
        if self.done.get((pid, born)) == want or (pid, born) in self.refused: return
        if POSIX: return self.apply_posix(pid, born, want)
        try:
            p = psutil.Process(pid)
            if nice == NORMAL:                 # given back once, then the program ranks its own parts (a browser its tabs)
                if (pid, born) in self.own: nice = None
                self.own.add((pid, born))
            elif nice is not None: self.own.discard((pid, born))
            disk = None if nice is None else psutil.IOPRIO_LOW if nice == IDLE else psutil.IOPRIO_NORMAL
            if disk is not None and p.ionice() != disk: p.ionice(disk)
            if p.cpu_affinity() != list(want[0]): p.cpu_affinity(list(want[0]))
            if nice is not None and p.nice() != nice: p.nice(nice)
            k = ctypes.WinDLL("kernel32"); k.OpenProcess.restype = ctypes.c_void_p
            h = k.OpenProcess(0x0200, False, pid)
            if h:
                ctypes.WinDLL("gdi32").D3DKMTSetProcessSchedulingPriorityClass(ctypes.c_void_p(h), gpu); k.CloseHandle(ctypes.c_void_p(h))
            self.done[pid, born] = want
        except psutil.NoSuchProcess: pass
        except (psutil.Error, OSError, ValueError): self.refused.add((pid, born))

    def apply_posix(self, pid, born, want):
        try:
            p = psutil.Process(pid)
            if abs((p.create_time() + 11644473600) * 1e7 - born) > 1e7: return      # another program has its number now
            if MAC:
                low = want[1] == IDLE and self.busy
                if low != (self.low.get(pid) == born):
                    subprocess.run(["/usr/sbin/taskpolicy", "-b" if low else "-B", "-p", str(pid)], capture_output=True, timeout=5, check=True)
                    if low: self.low[pid] = born
                    else: self.low.pop(pid, None)
            else:
                disk = psutil.IOPRIO_CLASS_IDLE if want[1] == IDLE else psutil.IOPRIO_CLASS_BE
                if p.ionice().ioclass not in (disk, psutil.IOPRIO_CLASS_NONE if disk == psutil.IOPRIO_CLASS_BE else disk): p.ionice(disk)
                if p.cpu_affinity() != list(want[0]): p.cpu_affinity(list(want[0]))
            self.done[pid, born] = want
        except psutil.NoSuchProcess: pass
        except (psutil.Error, OSError, ValueError, subprocess.SubprocessError): self.refused.add((pid, born))

    def sound(self, pid, born):
        """a browser's own sound process: left alone, or music would crackle"""
        if (pid, born) not in self.plays:
            try: self.plays[pid, born] = any("audio.mojom" in x for x in psutil.Process(pid).cmdline())
            except (psutil.Error, OSError): self.plays[pid, born] = True
        return self.plays[pid, born]

    def trim(self, snap, box, name, over):
        """hand memory of the container's biggest programs back to Windows until it is under its ceiling"""
        if POSIX: return      # the system does this by itself, and offers no way to ask for it
        for pid in sorted((p for p, b in box.items() if b == name), key=lambda p: -snap[p][4]):
            if over <= 0 or snap[pid][4] < 200e6: break
            if snap[pid][1] == "claude" or time.time() - self.trimmed.get(pid, 0) < 120: continue   # emptying a live chat makes it stutter
            self.trimmed[pid] = time.time()
            k = ctypes.WinDLL("kernel32"); k.OpenProcess.restype = ctypes.c_void_p
            h = k.OpenProcess(0x0500, False, pid)
            if h:
                k.SetProcessWorkingSetSize(ctypes.c_void_p(h), ctypes.c_size_t(-1), ctypes.c_size_t(-1)); k.CloseHandle(ctypes.c_void_p(h)); over -= snap[pid][4]

    def usage(self, snap, box):
        now, out = time.time(), {}
        if self.prev:
            for pid, b in box.items():
                old = self.prev.get(pid)
                spent = snap[pid][3] - (old[3] if old and old[2] == snap[pid][2] else snap[pid][3])
                out[b] = out.get(b, 0) + max(0, spent) / max(now - self.when, .001) / N * 100
                k = pid, snap[pid][2]                                # heavy: busy half of the last ~20 s; a helper that answers in short bursts is not
                self.load[k] = self.load.get(k, 0) * .8 + .2 * max(0, spent) / max(now - self.when, .001)
                if self.load[k] > .5: self.heavy[k] = now
        self.heavy = {k: t for k, t in self.heavy.items() if now - t < 20}
        self.load = {k: v for k, v in self.load.items() if k[0] in snap and snap[k[0]][2] == k[1]}
        self.prev, self.when = snap, now
        return out

    def tick(self, snap=None):
        c, snap = config(), snap or snapshot()
        front, seen = windows_open(snap); front = snap[front][1] if front in snap else None
        self.remember({snap[p][1] for p in seen})
        box, work = self.sort(snap, c, seen)
        if time.time() - self.when >= 1: self.peaks.append(self.usage(snap, box))    # an extra look after a click is too short to measure
        if not c["on"]: return self.release(snap, box, work)
        gaming = "game" in box.values()
        used = {b: max(u.get(b, 0) for u in self.peaks) for b in {b for u in self.peaks for b in u}}
        self.game.append(self.peaks[-1].get("game", 0)) if gaming else self.game.clear()
        busy = sorted(self.game)[int(len(self.game) * 0.9)] if self.game else 0      # a short loading spike does not count
        room = ceilings(c, gaming, used, busy)
        if POSIX:
            room = {b: t for b, t in room.items() if b == "claude" or b in c["limits"]}
            was, self.busy = self.busy, gaming or sum(used.values()) > c["claude"]      # the peak of the last looks: no going back and forth
            if was != self.busy: self.done = {}
            self.low = {p: t for p, t in self.low.items() if p in snap and snap[p][2] == t}
        if time.time() - self.checked > 30: self.done, self.checked = {}, time.time()   # something else may have moved them
        for pid, b in box.items():
            if b in room:
                name, born = snap[pid][1:3]
                nice = rank(b, name == "claude", name == front, gaming, pid in work or (pid, born) in self.heavy, lambda: name in SOUND or self.sound(pid, born))
                self.apply(pid, born, room[b], nice, 2 if b == "open" else 1)
            elif b == "game" and box.get(snap[pid][0]) in room and (pid, snap[pid][2]) not in self.done:
                self.apply(pid, snap[pid][2], set(range(N)), NORMAL, 2)   # started from inside a container: let it out
        mem = psutil.virtual_memory()
        for b in ("claude", "apps"):
            over = (mem.percent - (c[b] if gaming else 85)) / 100 * mem.total
            if over > 0: self.trim(snap, box, b, over)
        live = {(p, v[2]) for p, v in snap.items()}
        self.refused &= live; self.own &= live; self.paths = {k: v for k, v in self.paths.items() if k in live}; self.plays = {k: v for k, v in self.plays.items() if k in live}
        if gaming != self.gaming:
            self.gaming = gaming
            self.log("containers: " + ("game running, everything else moves out of its way" if gaming else "no game running"))
        now = {"on": True, "game": gaming, "kept": N - max((len(t) for b, t in room.items() if b != "open"), default=N), "threads": {b: len(t) for b, t in room.items()}, "refused": len(self.refused)}
        if now != self.shown: self.shown = now; STATE.write_text(json.dumps(now), encoding="utf-8")

    def release(self, snap, box, work):
        if self.shown == {"on": False}: return
        self.busy = False
        for pid, b in box.items():
            if b not in ("windows", "game") and (not POSIX or b == "claude" or b in config()["limits"]):
                self.apply(pid, snap[pid][2], set(range(N)), BELOW if pid in work else NORMAL, 2)
        self.done, self.shown = {}, {"on": False}
        STATE.write_text(json.dumps(self.shown), encoding="utf-8"); self.log("containers: off, every program has the whole PC again")


def show():
    k, c = Containers(), config()
    a = snapshot(); k.usage(a, k.sort(a, c, windows_open(a)[1])[0]); time.sleep(2)
    b = snapshot(); box, _ = k.sort(b, c, windows_open(b)[1]); used = k.usage(b, box)
    try: now = json.loads(STATE.read_text(encoding="utf-8"))
    except (OSError, ValueError): now = {}
    print(T("containers {0}   PC now {1}% processor, {2}% RAM", T("on") if c['on'] else T("OFF"), format(psutil.cpu_percent(1), '.0f'), format(psutil.virtual_memory().percent, '.0f')))
    print(f"{'container':<12}{'programs':>9}{'uses now':>10}{'can use':>9}{'RAM GB':>8}")
    for n in ["game", "open", "claude", "apps", *(n for n in c["limits"] if n not in ("claude", "apps")), "windows"]:
        pids = [p for p, x in box.items() if x == n]
        t = now.get("threads", {}).get(n)
        print(f"{n:<12}{len(pids):>9}{used.get(n, 0):>9.0f}%{(f'{t / N * 100:.0f}%' if t and c['on'] else 'no limit'):>9}{sum(b[p][4] for p in pids) / 1e9:>8.1f}")
    if c["on"] and now.get("game"): print(T("kept away from jobs and background programs: {0} of {1} threads", now['kept'], N))
    if now.get("refused"): print(T("{0} programs refused a limit (they run as administrator)", now['refused']))


def main(a):
    c, bad = config(), wrong()
    if bad: print(T("The settings file {0} does not count: {1}. Repair it, or delete it to begin anew.", CONF, bad), file=sys.stderr)
    pct = lambda s: int(s) if s.isdigit() and 1 <= int(s) <= 100 else sys.exit(T("give a percent from 1 to 100"))
    if not a or a == ["status"]: return show()
    if a in (["on"], ["off"]): c["on"] = a[0] == "on"
    elif len(a) == 2 and a[0] in ("claude", "apps"): c[a[0]] = pct(a[1])
    elif len(a) == 2 and a[0] == "reserve": c["reserve"] = "auto" if a[1] == "auto" else min(90, pct(a[1]))
    elif len(a) == 2 and a[0] in ("game", "nogame"):
        n = a[1].lower().removesuffix(".exe"); into, out = ("games", "nogames") if a[0] == "game" else ("nogames", "games")
        c[into] = sorted({*c[into], n}); c[out] = [x for x in c[out] if x != n]
    elif len(a) == 3 and a[0] == "limit":
        n = a[1].lower().removesuffix(".exe")
        if n in ("game", "open", "windows") or n.startswith(WINDOWS): sys.exit(T("{0} cannot have its own limit", n))
        c["limits"] = {k: v for k, v in c["limits"].items() if k != n}
        if a[2] != "off": c["limits"][n] = pct(a[2])
    else: sys.exit(__doc__)
    if bad: sys.exit(T("Nothing was saved."))
    save(c); print(T("saved; the watchdog applies it within 2 seconds"))


if __name__ == "__main__":
    main(sys.argv[1:])
