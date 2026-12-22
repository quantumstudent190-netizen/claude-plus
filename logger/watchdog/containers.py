"""Usage containers: every program lives in a container that sizes itself to what the program needs and what the PC has.

  game     first in line, never limited: its reserve follows its own peak of the last 3 minutes plus 30% headroom, at
           least half the PC, and is made by keeping everything else off those processor threads
  front    the program in the window you are using: normal priority, may fill the PC up to 90%
  claude   Claude, its helpers and jobs: medium priority, may only fill the PC up to 60%, counting what everyone uses
  apps     every other program: low priority, gets what it has been using plus room to grow, up to 90% of the PC
  windows  Windows itself, game launchers, sound, input and graphics drivers: never limited, with a thread kept free

The ceiling is a set of processor threads, which Windows enforces and children inherit, so a program cannot pass it, and
it moves live without closing anything. RAM is softer: over its ceiling, a container's memory is handed back to Windows.
Graphics cards have no hard limit in Windows, so while a game runs the others only get a lower turn on the card.
The watchdog runs tick() every 2 s.

  python containers.py                       show the containers
  python containers.py claude 40 | apps 80   move a ceiling (percent of the PC)
  python containers.py reserve auto | 66     processor share only the game may use (auto measures the game)
  python containers.py limit NAME 25 | off   give one program its own ceiling
  python containers.py game NAME             also treat NAME as a game
  python containers.py on | off              off gives every program the whole PC back"""
import ctypes, json, math, os, struct, sys, time
from collections import deque
from pathlib import Path
import psutil

HOME = Path(__file__).resolve().parent
CONF, STATE = HOME / "containers.json", HOME / "containers-now.json"
REG = Path.home() / ".claude" / "jobs" / "registry.json"
DEFAULT = {"on": True, "claude": 60, "apps": 90, "reserve": "auto", "limits": {},
           "games": ["forza", "robloxplayerbeta", "minecraft.windows", "fortniteclient", "valorant-win64"]}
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
N = os.cpu_count() or 1
ntdll = ctypes.WinDLL("ntdll")


def snapshot():
    """{pid: (ppid, name, created, cpu seconds, RAM bytes, session)} of every process, in one cheap Windows call"""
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


def config():
    try: c = json.loads(CONF.read_text(encoding="utf-8"))
    except (OSError, ValueError): c = {}
    return {**DEFAULT, **c}


def save(c):
    t = CONF.with_suffix(".tmp"); t.write_text(json.dumps(c, indent=1), encoding="utf-8"); os.replace(t, CONF)


def job_pids():
    try: return {p for j in json.loads(REG.read_text(encoding="utf-8")).values() for p in (j.get("pid"), j.get("child")) if p}
    except (OSError, ValueError, AttributeError): return set()


def threads(percent):
    return max(1, min(N, int(N * percent / 100 + 1e-6)))


def front_name(snap):
    """the program whose window you are using (a Store app hides behind a frame window, so look inside it)"""
    u = ctypes.WinDLL("user32"); u.GetForegroundWindow.restype = ctypes.c_void_p
    top, pid, found = u.GetForegroundWindow(), ctypes.c_ulong(), []
    if not top: return None
    u.GetWindowThreadProcessId(ctypes.c_void_p(top), ctypes.byref(pid)); found.append(pid.value)
    if snap.get(pid.value, (0, ""))[1] == "applicationframehost":
        @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
        def look(w, _):
            q = ctypes.c_ulong(); u.GetWindowThreadProcessId(ctypes.c_void_p(w), ctypes.byref(q)); found.append(q.value); return True
        u.EnumChildWindows(ctypes.c_void_p(top), look, None)
        found = [p for p in found if p != pid.value]
    return snap[found[0]][1] if found and found[0] in snap else None


def ceilings(c, gaming, used, game_peak=0):
    """{container: set of threads}. used = percent of the PC each container uses now (its recent peak)"""
    if gaming and c["reserve"] == "auto":
        kept = max(N // 2, math.ceil((game_peak * 1.3 + used.get("windows", 0)) / 100 * N) + 1)
        kept = max(0, min(N - 2, kept))
    elif gaming: kept = min(N - 1, round(N * c["reserve"] / 100))
    else: kept = 1 if N > 2 else 0                                   # a thread stays free for Windows
    free, total = N - kept, sum(used.values())
    claude = min(free, threads(c["claude"] - (total - used.get("claude", 0))))
    others = total - used.get("apps", 0) - used.get("claude", 0)
    most = min(free, max(min(2, free), threads(c["apps"] - others)))
    apps = min(most, max(min(2, free), threads(used.get("apps", 0) * 1.5) + 1))   # what they needed lately, plus room to grow
    front = min(free, max(min(2, free), threads(c["apps"] - others + used.get("front", 0))))
    out = {"claude": set(range(N - claude, N)), "apps": set(range(N - apps, N)),
           "front": set(range(N - front, N)) if gaming else set(range(front))}
    for name, pct in c["limits"].items(): out[name] = set(range(N - min(free, threads(pct)), N))
    return out


class Containers:
    def __init__(self, log=print):
        self.log, self.kin, self.paths, self.plays, self.done, self.refused = log, {}, {}, {}, {}, set()
        self.prev, self.when, self.peaks, self.trimmed, self.game = None, 0, deque(maxlen=5), {}, deque(maxlen=90)
        self.checked, self.gaming, self.shown = 0, None, None
        self.me = os.getpid()

    def path(self, pid, created):
        if (pid, created) not in self.paths:
            try: self.paths[pid, created] = psutil.Process(pid).exe().lower()
            except (psutil.Error, OSError): self.paths[pid, created] = ""
        return self.paths[pid, created]

    def sort(self, snap, c, front=None):
        """{pid: container}, and the pids that belong to a background job"""
        jobs, box, work = job_pids(), {}, set()
        mine = snap[self.me][5]

        def place(pid, deep=0):
            if pid in box: return box[pid]
            if pid not in snap or deep > 60: return None
            ppid, name, born, _, _, session = snap[pid]
            parent = snap.get(ppid)
            family = place(ppid, deep + 1) if parent and parent[2] <= born else None
            if family is None and ppid in self.kin and self.kin[ppid][0] <= born: family = self.kin[ppid][1]   # its parent has ended
            if pid in jobs or (ppid in work and parent and parent[2] <= born): work.add(pid)
            if session != mine or pid == self.me: b = "windows"
            elif any(name.startswith(g) for g in c["games"]): b = "game"
            elif name in c["limits"]: b = name
            elif name.startswith(WINDOWS): b = "windows"
            elif name == "claude" or pid in jobs or family == "claude": b = "claude"
            elif not any(w in name for w in NOT_GAMES) and any(d in self.path(pid, born) for d in GAME_DIRS): b = "game"
            elif parent is None and name in TOOLS: b = "claude"
            else: b = "front" if name == front or family == "front" and parent and parent[1] == front else "apps"
            box[pid] = b
            return b
        for pid in snap: place(pid)
        self.kin = {**{p: v for p, v in self.kin.items() if p not in snap and time.time() - v[2] < 600},
                    **{p: (snap[p][2], b, time.time()) for p, b in box.items()}}
        return box, work

    def apply(self, pid, born, cpus, nice, gpu):
        want = (tuple(sorted(cpus)), nice, gpu)
        if self.done.get((pid, born)) == want or (pid, born) in self.refused: return
        try:
            p = psutil.Process(pid)
            if p.cpu_affinity() != list(want[0]): p.cpu_affinity(list(want[0]))
            if nice is not None and p.nice() != nice: p.nice(nice)
            k = ctypes.WinDLL("kernel32"); k.OpenProcess.restype = ctypes.c_void_p
            h = k.OpenProcess(0x0200, False, pid)
            if h:
                ctypes.WinDLL("gdi32").D3DKMTSetProcessSchedulingPriorityClass(ctypes.c_void_p(h), gpu); k.CloseHandle(ctypes.c_void_p(h))
            self.done[pid, born] = want
        except psutil.NoSuchProcess: pass
        except (psutil.Error, OSError, ValueError): self.refused.add((pid, born))

    def sound(self, pid, born):
        """a browser's own sound process: left alone, or music would crackle"""
        if (pid, born) not in self.plays:
            try: self.plays[pid, born] = any("audio.mojom" in x for x in psutil.Process(pid).cmdline())
            except (psutil.Error, OSError): self.plays[pid, born] = True
        return self.plays[pid, born]

    def trim(self, snap, box, name, over):
        """hand memory of the container's biggest programs back to Windows until it is under its ceiling"""
        for pid in sorted((p for p, b in box.items() if b == name), key=lambda p: -snap[p][4]):
            if over <= 0 or snap[pid][4] < 200e6: break
            if time.time() - self.trimmed.get(pid, 0) < 120: continue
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
                out[b] = out.get(b, 0) + max(0, spent) / (now - self.when) / N * 100
        self.prev, self.when = snap, now
        return out

    def tick(self, snap=None):
        c, snap = config(), snap or snapshot()
        box, work = self.sort(snap, c, front_name(snap))
        self.peaks.append(self.usage(snap, box))
        if not c["on"]: return self.release(snap, box, work)
        gaming = "game" in box.values()
        used = {b: max(u.get(b, 0) for u in self.peaks) for b in {b for u in self.peaks for b in u}}
        self.game.append(self.peaks[-1].get("game", 0)) if gaming else self.game.clear()
        room = ceilings(c, gaming, used, max(self.game, default=0))
        if time.time() - self.checked > 30: self.done, self.checked = {}, time.time()   # something else may have moved them
        for pid, b in box.items():
            if b in room:
                name = snap[pid][1]
                nice = (psutil.NORMAL_PRIORITY_CLASS if b == "front" or name == "claude" else
                        psutil.BELOW_NORMAL_PRIORITY_CLASS if b == "claude" else None if name in SOUND or self.sound(pid, snap[pid][2]) else psutil.IDLE_PRIORITY_CLASS)
                self.apply(pid, snap[pid][2], room[b], nice, 1 if gaming else 2)
            elif b == "game" and box.get(snap[pid][0]) in room and (pid, snap[pid][2]) not in self.done:
                self.apply(pid, snap[pid][2], set(range(N)), psutil.NORMAL_PRIORITY_CLASS, 2)   # started from inside a container: let it out
        mem = psutil.virtual_memory()
        for b in ("claude", "apps"):
            over = (mem.percent - c[b]) / 100 * mem.total
            if over > 0: self.trim(snap, box, b, over)
        live = {(p, v[2]) for p, v in snap.items()}
        self.refused &= live; self.paths = {k: v for k, v in self.paths.items() if k in live}; self.plays = {k: v for k, v in self.plays.items() if k in live}
        if gaming != self.gaming:
            self.gaming = gaming
            self.log("containers: " + ("game running, everything else moves out of its way" if gaming else "no game running"))
        now = {"on": True, "game": gaming, "kept": N - max(len(t) for t in room.values()), "threads": {b: len(t) for b, t in room.items()}, "refused": len(self.refused)}
        if now != self.shown: self.shown = now; STATE.write_text(json.dumps(now), encoding="utf-8")

    def release(self, snap, box, work):
        if self.shown == {"on": False}: return
        for pid, b in box.items():
            if b not in ("windows", "game"):
                self.apply(pid, snap[pid][2], set(range(N)), psutil.BELOW_NORMAL_PRIORITY_CLASS if pid in work else psutil.NORMAL_PRIORITY_CLASS, 2)
        self.done, self.shown = {}, {"on": False}
        STATE.write_text(json.dumps(self.shown), encoding="utf-8"); self.log("containers: off, every program has the whole PC again")


def show():
    k, c = Containers(), config()
    a = snapshot(); k.usage(a, k.sort(a, c, front_name(a))[0]); time.sleep(2)
    b = snapshot(); box, _ = k.sort(b, c, front_name(b)); used = k.usage(b, box)
    try: now = json.loads(STATE.read_text(encoding="utf-8"))
    except (OSError, ValueError): now = {}
    print(f"containers {'on' if c['on'] else 'OFF'}   PC now {psutil.cpu_percent(1):.0f}% processor, {psutil.virtual_memory().percent:.0f}% RAM")
    print(f"{'container':<12}{'programs':>9}{'uses now':>10}{'can use':>9}{'RAM GB':>8}")
    for n in ["game", "front", "claude", "apps", *c["limits"], "windows"]:
        pids = [p for p, x in box.items() if x == n]
        t = now.get("threads", {}).get(n)
        print(f"{n:<12}{len(pids):>9}{used.get(n, 0):>9.0f}%{(f'{t / N * 100:.0f}%' if t and c['on'] else 'no limit'):>9}{sum(b[p][4] for p in pids) / 1e9:>8.1f}")
    if c["on"] and now.get("game"): print(f"kept for the game and Windows only: {now['kept']} of {N} threads")
    if now.get("refused"): print(f"{now['refused']} programs refused a limit (they run as administrator)")


def main(a):
    c = config()
    pct = lambda s: int(s) if s.isdigit() and 1 <= int(s) <= 100 else sys.exit("give a percent from 1 to 100")
    if not a or a == ["status"]: return show()
    if a in (["on"], ["off"]): c["on"] = a[0] == "on"
    elif len(a) == 2 and a[0] in ("claude", "apps"): c[a[0]] = pct(a[1])
    elif len(a) == 2 and a[0] == "reserve": c["reserve"] = "auto" if a[1] == "auto" else min(90, pct(a[1]))
    elif len(a) == 2 and a[0] == "game": c["games"] = sorted({*c["games"], a[1].lower().removesuffix(".exe")})
    elif len(a) == 3 and a[0] == "limit":
        n = a[1].lower().removesuffix(".exe")
        if n in ("game", "front", "claude", "apps", "windows") or n.startswith(WINDOWS): sys.exit(f"{n} cannot have its own limit")
        c["limits"] = {k: v for k, v in c["limits"].items() if k != n}
        if a[2] != "off": c["limits"][n] = pct(a[2])
    else: sys.exit(__doc__)
    save(c); print("saved; the watchdog applies it within 2 seconds")


if __name__ == "__main__":
    main(sys.argv[1:])
