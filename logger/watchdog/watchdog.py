"""PC safety watchdog: runs hidden from logon, keeps the PC usable whatever background work does.

1. Storm guard (always on): when one program is started over and over (e.g. hundreds of console windows), the
   newest copies are stopped and a notice is shown. Programs that normally run many copies (browsers, Windows itself)
   are left alone.
2. Usage containers (containers.py): every program has a place in line; while a game runs the others get ceilings too, and the game keeps a reserve.
   Switch: python watchdog.py on | off     python watchdog.py status shows the containers and the last actions.
Log: ~/.claude-plus/watchdog/watchdog.log"""
import json, os, sys, time
from collections import defaultdict, deque
from pathlib import Path
import psutil
import containers
from containers import T

HOME = Path(__file__).resolve().parent.parent / "watchdog"
LOG = HOME / "watchdog.log"
REG = Path(__file__).resolve().parent.parent / "jobs" / "registry.json"
stopped_some = True                # jobs may be paused from before a restart: look once
STORM_NEW, STORM_SECONDS, STORM_KEEP = 40, 20, 10   # 40 new copies of one program in 20 s, all still running = a storm; keep the 10 oldest


def log(msg):
    try:
        HOME.mkdir(parents=True, exist_ok=True)
        with open(LOG, "a", encoding="utf-8") as f: f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + msg + "\n")
        lines = LOG.read_text(encoding="utf-8").splitlines()
        if len(lines) > 20000: LOG.write_text("\n".join(lines[-10000:]) + "\n", encoding="utf-8")
    except (OSError, ValueError): pass                           # a full disk or a held file never ends the watchdog


def notify(msg):
    try:   # a notice of the system, no window left open
        import subprocess
        if containers.POSIX:
            t = T("PC watchdog") + ": " + msg[:180]
            subprocess.Popen(["osascript", "-e", "on run a", "-e", "display notification (item 1 of a)", "-e", "end run", t] if containers.MAC else ["notify-send", t], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); return
        quoted = f"{T('PC watchdog')}: {msg[:180]}".replace("'", "''")      # an apostrophe (l'app) would end the text
        ps = ("[Windows.UI.Notifications.ToastNotificationManager,Windows.UI.Notifications,ContentType=WindowsRuntime]>$null;"
              "$x=[Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent(1);"
              f"$x.GetElementsByTagName('text')[0].AppendChild($x.CreateTextNode('{quoted}'))>$null;"
              "[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('PC watchdog').Show([Windows.UI.Notifications.ToastNotification]::new($x))")
        subprocess.Popen(["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-c", ps], creationflags=0x08000000)
    except Exception:
        pass


def snapshot(why=""):
    """one log line: CPU, RAM, and the 5 processes using the most CPU and RAM now (what was going on, for later)"""
    ps = list(psutil.process_iter(["name", "memory_info"]))
    for q in ps:
        try: q.cpu_percent(None)
        except psutil.Error: pass
    time.sleep(1)
    rows = []
    for q in ps:
        try:
            if q.pid: rows.append((q.cpu_percent(None), q.info["memory_info"].rss / 1e9, q.info["name"]))   # (pid 0 = idle time, not a program)
        except (psutil.Error, AttributeError): pass
    cpu = ", ".join(f"{n} {c:.0f}%" for c, _, n in sorted(rows, reverse=True)[:5])
    ram = ", ".join(f"{n} {g:.1f}GB" for _, g, n in sorted(rows, key=lambda r: -r[1])[:5])
    log(f"{why}CPU {psutil.cpu_percent():.0f}% RAM {psutil.virtual_memory().percent:.0f}% | top CPU: {cpu} | top RAM: {ram}")


def job_procs(snap):
    """every process of a running background job (the job and all it started), with its job's entry"""
    try: reg = json.loads(REG.read_text(encoding="utf-8"))
    except FileNotFoundError: return []
    except (OSError, ValueError): return None                    # cannot be read this moment: that is not "no jobs"
    kids, out = defaultdict(list), []
    for pid, v in snap.items(): kids[v[0]].append(pid)
    for n, j in reg.items():
        if j.get("queued"): continue                             # it waits for its turn: nothing of it runs yet
        todo, seen = [p for p in (j.get("child"), j.get("pid")) if p in snap], set()
        while todo:
            pid = todo.pop()
            if pid in seen: continue
            seen.add(pid); todo += [k for k in kids[pid] if snap[k][2] >= snap[pid][2]]
            try: out.append((n, j, psutil.Process(pid)))
            except psutil.Error: pass
    return out


def storm_guard(snap, seen, births, kin=None):
    """only copies that Claude's work started count (`kin`): your own programs are never closed"""
    now = time.time()
    for pid, (ppid, name, born, *_) in snap.items():
        if (pid, born) in seen: continue                       # number AND start time: Windows gives the number of an ended program to a new one
        seen.add((pid, born)); mark = born
        if (kin or {}).get(pid, (0, ""))[1] != "claude" and (kin or {}).get(ppid, (0, ""))[1] != "claude": continue
        name, born = name + ".exe", born / 1e7 - 11644473600   # Windows time to seconds since 1970
        if now - born > STORM_SECONDS: continue
        births[(name, ppid)].append((born, pid, mark))   # a storm: one parent starting the same program again and again
    seen &= {(pid, s[2]) for pid, s in snap.items()}
    for (name, parent), q in list(births.items()):
        if not q: births.pop((name, parent)); continue
        while q and now - q[0][0] > STORM_SECONDS: q.popleft()
        alive = [(pid, born) for born, pid, mark in q if pid in snap and snap[pid][2] == mark]   # a build starts hundreds of tiny programs that end by themselves: only copies that pile up are a storm
        if len(alive) >= (max(STORM_NEW, 3 * containers.N) if containers.POSIX else STORM_NEW):
            stopped = 0
            for pid, born in alive[STORM_KEEP:]:
                try:
                    p = psutil.Process(pid)
                    if abs(p.create_time() - born) > 1: continue               # ended since, another program has its number now
                    if any(x.startswith("--type=") for x in p.cmdline()): continue   # a tab or helper of a browser or browser-like app (40 tabs opened at once are no storm)
                    for c in [*p.children(recursive=True), p]: c.kill()
                    stopped += 1
                except psutil.Error:
                    pass
            if stopped: log(f"storm: {len(alive)} new {name} in {STORM_SECONDS}s; stopped {stopped} newest (kept {STORM_KEEP})")
            if stopped: notify(T("{0} was started {1} times in {2} s: stopped the extra copies.", name, len(alive), STORM_SECONDS))
            q.clear()


def pause_jobs(on, snap):
    """the newest heavy jobs pause while RAM is over 90% and go on again after"""
    ram = psutil.virtual_memory().percent
    global stopped_some
    if not stopped_some and not (on and ram > 90): return   # nothing to pause or resume: skip the expensive look
    procs = job_procs(snap)
    if procs is None: return                                 # what is paused is looked at again next time
    stopped_some = on and ram > 90
    acted = set()   # one line per job and action, not one per process
    heavy = sorted({(j["started"], n) for n, j, _ in procs if j.get("low")})
    for k, (_, n) in enumerate(heavy):   # the oldest heavy job always runs
        pause = on and k > 0 and ram > 90
        for m, j, p in procs:
            if m != n: continue
            try:
                if pause and p.status() != psutil.STATUS_STOPPED: p.suspend(); acted.add(f"RAM {ram:.0f}%: paused job {n}")
                elif not pause and p.status() == psutil.STATUS_STOPPED: p.resume(); acted.add(f"resumed job {n}")
            except psutil.Error:
                pass
    for a in sorted(acted): log(a)
    if acted: snapshot("  ")


def signal():
    """cloud sessions learn that this PC is on; only for somebody who uses the cloud sync"""
    import subprocess
    c = Path(__file__).resolve().parent.parent / "cloud" / "cloud.py"
    if not c.exists() or not any((Path.home() / ".claude/cloud").glob("*/setup.json")): return
    try: subprocess.Popen([sys.executable, str(c), "seen"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=0 if containers.POSIX else 0x08000000)
    except OSError: pass


def run():
    me = HOME / "watchdog.pid"
    try:
        if psutil.pid_exists(int(me.read_text())) and "watchdog" in " ".join(psutil.Process(int(me.read_text())).cmdline()): return
    except (OSError, ValueError, psutil.Error):
        pass
    me.write_text(str(os.getpid()))
    if not containers.MAC: psutil.Process().cpu_affinity([] if not containers.POSIX else list(range(containers.N)))                   # started from inside a container: out of it
    if not containers.POSIX: psutil.Process().nice(psutil.HIGH_PRIORITY_CLASS)   # it must still run when everything else is stuck
    seen, births, load, last, boxes = {(pid, s[2]) for pid, s in containers.snapshot().items()}, defaultdict(deque), deque(maxlen=15), 0, containers.Containers(log)
    told, beat = "", 0; log("watchdog started")
    while True:
        try:
            snap = containers.snapshot()
            storm_guard(snap, seen, births, boxes.kin)
            boxes.tick(snap)
            if (bad := containers.wrong()) != told: told = bad; log(f"the settings file {containers.CONF} does not count: {bad}" if bad else "the settings file is right again")
            pause_jobs(containers.config()["on"], snap)
            load.append(max(psutil.cpu_percent(), psutil.virtual_memory().percent)); avg = sum(load) / len(load)
            if time.time() - last >= (60 if avg >= 70 else 600): snapshot(); last = time.time()   # every minute while busy, else every 10
        except Exception as e:
            at = e.__traceback__
            while at.tb_next: at = at.tb_next
            log(f"error: {type(e).__name__}: {e} ({Path(at.tb_frame.f_code.co_filename).name}:{at.tb_lineno})")
        try:
            if me.read_text() not in ("", str(os.getpid())): log("another watchdog has taken over"); return      # two started in the same moment: the last one stays
        except OSError: pass
        if time.time() - beat >= 300: beat = time.time(); signal()
        front, end = containers.in_front(), time.time() + (5 if containers.POSIX else 2)
        while time.time() < end and containers.in_front() == front: time.sleep(.2)   # you clicked another window: give it its place at once


def main(a):
    if a[:1] in (["on"], ["off"]): return containers.main(a[:1])
    if a[:1] == ["status"]:
        containers.show(); print("\n".join(LOG.read_text(encoding="utf-8").splitlines()[-6:]) if LOG.exists() else T("(no log yet)")); return
    run()


if __name__ == "__main__":
    main(sys.argv[1:])
