"""python test_containers.py          rules only, touches nothing
python test_containers.py live     also starts a short full-speed load and checks that the running watchdog keeps a thread free"""
import os, sys
if os.name != "nt": print("ok: Windows only; Linux and macOS: test_posix.py"); sys.exit()
import subprocess, sys, time
import psutil
import containers as k

k.N = 12
C = {**k.DEFAULT, "limits": {"comet": 25}}
S = {1: (0, "explorer", 1, 0, 0, 1), 2: (1, "claude", 2, 0, 0, 1), 3: (2, "bash", 3, 0, 0, 1), 4: (3, "link", 4, 0, 0, 1),
     5: (1, "forza_gaming.desktop.x64_release_final", 5, 0, 0, 1), 6: (1, "whatsapp.root", 6, 0, 0, 1), 7: (1, "comet", 7, 0, 0, 1),
     8: (999, "git", 8, 0, 0, 1), 9: (0, "services", 1, 0, 0, 0), 10: (2, "newgame", 9, 0, 0, 1), 11: (1, "wallpaper64", 9, 0, 0, 1),
     12: (4, "cl", 1, 0, 0, 1), 13: (2, "forza_test", 9, 0, 0, 1), 99: (1, "pythonw", 1, 0, 0, 1)}
import json, tempfile, pathlib                                       # a settings file with a slip in it: named, never overwritten, and what was right before still counts
real, k.CONF = k.CONF, pathlib.Path(tempfile.mkdtemp()) / "containers.json"; assert k.wrong() == "" and k.config() == k.DEFAULT
k.CONF.write_text("\ufeff" + json.dumps({"claude": 70, "limits": {"chrome": 30}}), encoding="utf-8"); assert k.wrong() == "" and k.config()["claude"] == 70
for slip in ('{"claude": 50,}', "[]", "5", "", '{"claude": "50"}', '{"limits": {"a": 0}}', '{"limits": []}', '{"on": 1}', '{"games": [1]}', '{"claude": true}'):
    k.CONF.write_text(slip); assert k.wrong() and k.config()["claude"] == 70, slip
    try: k.main(["apps", "50"]); assert False, slip
    except SystemExit as e: assert "Nothing was saved" in str(e) and k.CONF.read_text() == slip
k.RIGHT.clear(); assert k.config() == {**k.DEFAULT, "on": False}, "nothing right is known: no limits"
k.CONF.unlink(); k.main(["apps", "50"]); assert json.loads(k.CONF.read_text())["apps"] == 50; k.CONF = real; k.RIGHT.clear()
b = k.Containers(); b.me = 99; b.path = lambda pid, born: {10: "d:\\xboxgames\\new\\newgame.exe", 11: "c:\\steamapps\\common\\wallpaper_engine\\wallpaper64.exe"}.get(pid, "")
k.job_pids = lambda: {3}
box, work = b.sort(S, C)
want = {1: "windows", 2: "claude", 3: "claude", 4: "claude", 5: "game", 6: "apps", 7: "comet", 8: "claude", 9: "windows", 11: "apps", 12: "apps", 13: "game", 99: "windows"}
for pid, w in want.items(): assert box[pid] == w, (pid, S[pid][1], box[pid], w)
assert work == {3, 4}, work                                   # 12 is older than its "parent": a reused number, not family
del S[3]; S[14] = (3, "ld", 20, 0, 0, 1); assert b.sort(S, C)[0][14] == "claude"   # its shell has ended, still Claude's

S[15] = (2, "claude", 21, 0, 0, 1); S[16] = (15, "node", 22, 0, 0, 1); S[17] = (6, "webview", 23, 0, 0, 1)   # app -> command line -> tool
old = b.path; b.path = lambda pid, born: {2: "app.exe", 15: "cli.exe"}.get(pid) or old(pid, born); b.paths = {}
box = b.sort(S, C, {2, 6, 7, 5})[0]                           # windows on screen: Claude app, WhatsApp, Comet, the game
assert box[6] == box[17] == "open" and box[2] == "open" and box[7] == "comet" and box[5] == "game"
assert box[15] == box[16] == box[4] == "claude", box          # the app is smooth; its command line, tools and jobs stay Claude's work
assert b.sort(S, C, {5})[0][2] == "claude"                    # minimized: back with the rest

e = k.Containers(); e.me = 99; e.path = old; e.sort({1: S[1], 99: S[99], 20: (1, "svc", 5, 0, 0, 0)}, C)
box, _ = e.sort({1: S[1], 99: S[99], 21: (20, "child", 6, 0, 0, 1)}, C); assert box[21] in ("apps", "open")      # its Windows parent has just ended: this stopped the whole round (41 times on one PC)

t = lambda **u: {n: len(x) for n, x in k.ceilings(C, u.pop("gaming", False), u, u.get("game", 0)).items()}
for u in range(0, 101, 5): assert t(windows=u, claude=u, apps=u) == {"claude": 11, "apps": 11, "open": 12, "comet": 3}      # no game: rank decides, one thread stays free for what you see
C["limits"]["claude"] = 40; assert t()["claude"] == 4 and t()["open"] == 12; del C["limits"]["claude"]
for u in range(0, 101, 5):                                    # in a game the 60 and 90 rules hold at every load (2 threads always stay)
    r = t(gaming=True, game=u, windows=5); assert r["claude"] == 2 or 5 + u + r["claude"] / 12 * 100 <= 60.01; assert r["apps"] == 2 or 5 + u + r["apps"] / 12 * 100 <= 90.01
    assert r["open"] == 6 or 5 + u + r["open"] / 12 * 100 <= 90.01
last = 0
for g in range(0, 101):                                       # the hungrier the game, the bigger its reserve; two threads stay for the rest, half the PC for open windows
    r = k.ceilings(C, True, {"game": g}, g); assert len(r.pop("open")) == 6; free = 12 - len(set().union(*r.values()))
    assert free >= max(6, last) and free <= 10 or free >= 10, (g, free); assert free / 12 * 100 >= min(g * 1.2, 83); last = min(free, 10)
for res in range(1, 91):
    g = k.ceilings({**C, "reserve": res}, True, {"game": 20}); free = set(range(12)) - set().union(*g.values())
    assert len(free) >= round(12 * res / 100) and all(g.values()), (res, g)     # nobody else touches the reserve
for k.N in (1, 2, 3, 4, 6, 16, 64):                          # small and big PCs: every container always keeps a thread
    for on in (True, False): assert all(k.ceilings(C, on, {"game": 100}, 100).values()), k.N
k.N = psutil.cpu_count()

snap = k.snapshot(); me = psutil.Process()                    # the cheap process list agrees with psutil
assert len(set(psutil.pids()) ^ set(snap)) < 25 and snap[me.pid][0] == me.ppid() and snap[me.pid][1].startswith("python")
assert abs(snap[me.pid][4] - me.memory_info().rss) < 20e6
q = time.perf_counter(); [k.snapshot() for _ in range(20)]; print(f"process list: {(time.perf_counter() - q) * 50:.1f} ms")

# the storm guard: tiny programs that end by themselves are a build, only copies that pile up are a storm
import watchdog as w
from collections import defaultdict, deque
class Fake:
    line, off = ["zig"], 0
    def create_time(self): return self.now + self.off
    def __init__(self, pid): self.pid = pid
    def cmdline(self): return self.line
    def children(self, recursive): return []
    def kill(self): killed.append(self.pid)
real, w.psutil.Process, w.log, w.notify = w.psutil.Process, Fake, lambda m: None, lambda m: None
KIN = {1: (0, "claude", 0)}                                      # only what Claude started counts
def storm(alive, new, ticks):
    global killed; Fake.now = time.time(); killed, seen, births, live, pid = [], set(), defaultdict(deque), [], 100
    for _ in range(ticks):
        live = [*live, *range(pid, pid + new)][-alive:]; pid += new
        w.storm_guard({p: (1, "zig", (Fake.now + 11644473600) * 1e7) for p in live}, seen, births, KIN)
    return len(killed)
assert storm(16, 25, 20) == 0 and storm(39, 39, 1) == 0 and storm(40, 40, 1) == 30 and storm(10 ** 6, 25, 4) == 80
Fake.line = ["comet.exe", "--type=renderer"]; assert storm(10 ** 6, 25, 4) == 0       # a browser that opens many tabs keeps them all
KIN.clear(); Fake.line = ["other"]; assert storm(10 ** 6, 25, 4) == 0; KIN[1] = (0, "claude", 0)      # your own program may start as many as it likes
Fake.line, Fake.off = ["other"], 5; assert storm(40, 40, 1) == 0                              # its number belongs to another program by now
Fake.off, killed, seen, births = 0, [], set(), defaultdict(deque); Fake.now = time.time(); at = lambda s: (Fake.now + s + 11644473600) * 1e7
w.storm_guard({p: (1, "zig", at(0)) for p in range(39)}, seen, births, KIN); w.storm_guard({p: (1, "zig" if p == 99 else "word", at(1)) for p in [*range(39), 99]}, seen, births, KIN); assert not killed   # reused numbers are not counted
w.psutil.Process = real
# the place in line, every case there is: game first, what you see smooth, sound untouched, heavy work last
import itertools
for box, chat, front, gaming, heavy, plays in itertools.product(("open", "claude", "apps", "comet"), *[(True, False)] * 5):
    r = k.rank(box, chat, front, gaming, heavy, lambda: plays); case = (box, chat, front, gaming, heavy, plays, r)
    if chat: want = k.NORMAL
    elif box == "open": want = k.NORMAL if front or not gaming else None if plays else k.BELOW      # only a game makes the windows behind step back
    elif box == "claude": want = k.IDLE if heavy else k.BELOW
    else: want = None if plays else k.IDLE
    assert r == want, case
gave = {}; g = k.Containers(); g.me = 99; g.path = lambda pid, born: ""; g.apply = lambda pid, born, cpus, nice, disk: gave.__setitem__(pid, nice); g.sound = lambda pid, born: pid == 32; g.remember = lambda x: None; g.heavy = {(33, 5): time.time()}
old_ = k.windows_open, k.config, k.job_pids, k.STATE; k.windows_open = lambda s: (30, {30, 31, 36}); k.config = lambda: dict(k.DEFAULT); k.job_pids = lambda: {34}; k.STATE = pathlib.Path(tempfile.mkdtemp()) / "now.json"
W = {1: (0, "explorer", 1, 0, 0, 1), 30: (1, "word", 5, 0, 0, 1), 31: (1, "photo", 5, 0, 0, 1), 32: (1, "radio", 5, 0, 0, 1), 36: (1, "spotify", 5, 0, 0, 1), 37: (1, "sync", 5, 0, 0, 1), 2: (1, "claude", 2, 0, 0, 1), 33: (2, "node", 5, 0, 0, 1), 34: (2, "python", 5, 0, 0, 1), 35: (2, "node", 5, 0, 0, 1), 99: (1, "pythonw", 1, 0, 0, 1)}
g.tick(W); assert gave == {30: k.NORMAL, 31: k.NORMAL, 36: k.NORMAL, 32: None, 37: k.IDLE, 2: k.NORMAL, 33: k.IDLE, 34: k.IDLE, 35: k.BELOW}, gave      # the whole round, no game
gave.clear(); g.tick({**W, 5: (1, "forza", 5, 0, 0, 1)}); assert gave == {30: k.NORMAL, 31: k.BELOW, 36: None, 32: None, 37: k.IDLE, 2: k.NORMAL, 33: k.IDLE, 34: k.IDLE, 35: k.BELOW}, gave      # beside a game; the game itself is not touched
k.windows_open, k.config, k.job_pids, k.STATE = old_
print("rules ok")

if sys.argv[1:] == ["live"]:
    kids = [subprocess.Popen([sys.executable, "-c", "while 1: pass"], creationflags=0x08000000 | 0x40) for _ in range(k.N)]
    try:
        time.sleep(9); a = [sum(psutil.Process(p.pid).cpu_times()[:2]) for p in kids]; time.sleep(5)
        use = sum(sum(psutil.Process(p.pid).cpu_times()[:2]) - x for p, x in zip(kids, a)) / 5 / k.N * 100
        allowed = {len(psutil.Process(p.pid).cpu_affinity()) for p in kids}
    finally:
        for p in kids: p.kill()
    print(f"full-speed load on {k.N} threads was held to {use:.0f}% of the PC (threads allowed: {allowed})")
    assert max(allowed) < k.N and use < 100 * max(allowed) / k.N + 2

# inside Claude's container a long-running heavy program is marked, a small or finished one is not
x = k.Containers(); cpu = {1: 0, 2: 0, 3: 90}; ticks = [(2, 0), (2, .4)] * 6 + [(0, 0)] * 14   # a build that never pauses, a helper in bursts, one that is done
for n, (a, b) in enumerate(ticks):
    cpu[1] += a; cpu[2] += b * 4; x.when = time.time() - 2
    x.usage({p: (0, "x", p, float(c), 0, 1) for p, c in cpu.items()}, dict.fromkeys(cpu, "claude"))
    if n == 11: assert set(x.heavy) == {(1, 1)}, (x.heavy, x.load)
x.heavy = {k_: t - 21 for k_, t in x.heavy.items()}; x.usage(x.prev, dict.fromkeys(cpu, "claude")); assert not x.heavy     # quiet: its rank comes back
print("heavy programs step back, small ones do not")

# a browser that starts, is minimized, or has many tabs
now = lambda ago: (time.time() - ago + 11644473600) * 1e7
y = k.Containers(); y.me, y.path, y.known, y.shown_at = 99, lambda pid, born: "", {}, {}
P = lambda ago: {1: (0, "explorer", 1, 0, 0, 1), 7: (1, "browser", now(ago), 0, 0, 1), 8: (7, "browser", now(ago) + 1, 0, 0, 1), 9: (1, "updater", now(1), 0, 0, 1), 99: (1, "pythonw", 1, 0, 0, 1)}
place = lambda ago, seen=(): (lambda b: (b[7], b[8], b[9]))(y.sort(P(ago), k.DEFAULT, seen)[0])
assert place(1) == ("open", "open", "open") and place(200)[0] == "apps"   # just clicked: helped for two minutes
click = P; P = lambda ago: {**click(ago), 1: (0, "services", 1, 0, 0, 1)}      # from here on started by itself, not by a click
assert place(1) == ("apps", "apps", "apps")                    # never seen with a window: background
import tempfile, pathlib
k.KNOWN = pathlib.Path(tempfile.mkdtemp()) / "known.json"; y.remember({"browser", "python", "cmd"}); assert set(y.known) == {"browser"} == set(k.json.loads(k.KNOWN.read_text()))
y.shown_at = {}; assert place(1) == ("open", "open", "apps") and place(200)[0] == "apps"   # helped while it starts, not for ever
y.shown_at = {"browser": time.time() - 60}; assert place(9999)[0] == "open"                 # minimized a minute ago
y.shown_at = {"browser": time.time() - 1801}; assert place(9999)[0] == "apps" and place(9999, {7})[0] == "open"
assert k.Containers().known == y.known                         # kept over a restart
kid = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"], creationflags=0x08000000)
try:
    q, z, all_ = psutil.Process(kid.pid), k.Containers(), set(range(k.N)); idle, normal, below = psutil.IDLE_PRIORITY_CLASS, psutil.NORMAL_PRIORITY_CLASS, psutil.BELOW_NORMAL_PRIORITY_CLASS
    z.apply(kid.pid, 1, {0}, idle, 1); assert (q.nice(), int(q.ionice()), q.cpu_affinity()) == (idle, 1, [0])
    z.apply(kid.pid, 1, all_, normal, 2); assert (q.nice(), int(q.ionice()), len(q.cpu_affinity())) == (normal, 2, k.N)      # opened: everything back
    q.nice(idle); z.done = {}; z.apply(kid.pid, 1, all_, normal, 2); assert q.nice() == idle                                # the browser put a hidden tab last: left alone
    z.apply(kid.pid, 1, all_, below, 1); z.apply(kid.pid, 1, all_, normal, 2); assert q.nice() == normal
finally: kid.kill()
print("a starting, minimized and many-tab browser keeps its place")
L = {1: (0, "explorer", 1, 0, 0, 1), 2: (1, "claude", 2, 0, 0, 1), 3: (2, "comet", 3, 0, 0, 1), 4: (3, "comet", 4, 0, 0, 1), 5: (2, "claude", 5, 0, 0, 1), 6: (5, "node", 6, 0, 0, 1),
     7: (6, "chrome", 7, 0, 0, 1), 8: (6, "blender", 8, 0, 0, 1), 99: (1, "pythonw", 1, 0, 0, 1)}
y.path, y.paths, y.shown_at = lambda pid, born: {2: "app.exe", 5: "cli.exe"}.get(pid, ""), {}, {}
box = y.sort(L, k.DEFAULT, {2, 8})[0]; assert box[3] == box[4] == "open" and box[7] == box[8] == "claude", box   # a link opened from the Claude app is yours; Claude's hidden browser is not
assert y.sort(L, k.DEFAULT, {2, 7})[0][7] == "open"
print("a browser opened from a link is the owner's")
own = {1: (0, "explorer", 1, 0, 0, 1), 3: (555, "moli", 3, 0, 0, 1), 4: (556, "moli", 4, 0, 0, 1), 99: (1, "pythonw", 1, 0, 0, 1)}
y.path, y.paths, y.kin = lambda pid, born: {3: k.OURS + "browser\\moli\\moli.exe", 4: "d:\\other\\moli.exe"}.get(pid, ""), {}, {}
box = y.sort(own, k.DEFAULT, set())[0]; assert (box[3], box[4]) == ("claude", "apps"), box      # Claude's own helper is medium, a stranger with the same name is background
print("the hidden browser sits with Claude's helpers")
