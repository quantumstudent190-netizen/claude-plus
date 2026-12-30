"""is the person away? places.away and the game search of the watchdog, every case, with made-up input: never the real keyboard"""
import os, shutil, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path[:0] = [HERE, os.path.join(ROOT, "watchdog")]
import places as p, containers as c
idle, real_pads, real_front, with_claude = p.idle_minutes, p.pads, p.front, p.with_claude
assert isinstance(real_front(), int) and isinstance(with_claude(), bool) and idle() >= 0 and isinstance(real_pads(), list) and isinstance(c.playing(), str)      # the real ones answer on this system
with tempfile.TemporaryDirectory() as d:
    p.__file__ = os.path.join(d, "hooks", "places.py"); os.makedirs(os.path.join(d, "quiet")); said = os.path.join(d, "quiet", "said"); game = p.game
    def case(minutes=0, game="", pads=([],), message=None, front=False, told=False):
        n = iter(pads); last = [pads[-1]]; p.idle_minutes, p.with_claude, p.game, p.pads = lambda unknown=0: unknown if minutes is None else minutes, lambda: front, lambda: game, lambda: next(n, last[0])
        if os.path.exists(said): os.unlink(said)
        if message is not None: open(said, "w").close(); os.utime(said, (time.time() - message * 60,) * 2)
        return p.away(said_so=told)
    A, B = [(0, b"a")], [(0, b"b")]
    assert case(0) == case(9.9) == ""                                               # they are there
    assert "10 minutes" in case(10) and "300 minutes" in case(300)                  # nothing at all: away
    assert case(300, message=1) == "" and "11 minutes" in case(300, message=11)     # a message, from the phone too
    assert case(300, pads=(A, B)) == "" and "300" in case(300, pads=(A, A))         # somebody holds a controller; one that only lies there
    assert "hades" in case(0, game="hades") and "hades" in case(0, game="hades", message=0)
    for why in ({"game": "hades"}, {"told": True}): assert case(9.9, front=True, **why) == "" and case(9.9, **why) and case(10, front=True, **why), why      # Claude in front and moving: there, whatever else; another window or no movement: away
    assert "10 minutes" in case(10, front=True) and "said so" in case(0, told=True)
    assert case(None, front=True, told=True) and case(None, front=True, game="hades") and case(None, front=True) == ""      # nobody knows about the movement: what they said and the game count
    import psutil; me = psutil.Process(); up = me.parents()
    for pid, want in ((me.ppid(), up[0].name().lower() != "explorer.exe"), (0, False), (me.pid, False), (2 ** 31 - 1, False)): p.front = lambda pid=pid: pid; assert with_claude() is want, pid      # the program that started us; nobody knows; a stranger
    sys.modules["containers"] = None; p.game = game; assert p.game() == ""                                            # no watchdog here: nobody is called away on a guess
# what is a game
ok = lambda name, path: c.is_game(name, lambda: path)
c.windows_games.__defaults__[0][:] = [time.time() + 1e6, frozenset({r"d:\odd\elite64.exe", r"c:\x\robloxstudiobeta.exe"})]
S = "/steamapps/common/" if c.POSIX else "\\steamapps\\common\\"
assert ok("hades", f"d:{S}hades") and ok("steamworlddig", f"d:{S}steamworlddig") and not any(ok(n, f"d:{S}{n}") for n in ("blender", "obs64", "aseprite", "krita")) and not ok("crashhandler", f"d:{S}crash") and not ok("steam", "c:/program files/steam/steam") and not ok("steamwebhelper", "c:/program files/steam/bin/steamwebhelper") and not ok("notepad", "c:\\notepad.exe") and not ok("x", "")
if not c.POSIX: assert ok("elite64", r"d:\odd\elite64.exe") and not ok("robloxstudiobeta", r"c:\x\robloxstudiobeta.exe")
conf = c.config; c.config = lambda: {**conf(), "nogames": ["hades"]}; assert not ok("hades", f"d:{S}hades"); c.config = conf
class P:      # one open program whose name begins like a game of the list
    info = {"name": "forzatool.exe"}
    def exe(self): return "/opt/x/forzatool"
real = c.psutil.process_iter; c.psutil.process_iter = lambda *a, **k: [P()]
for no, want in (([], "forzatool"), (["forzatool"], "")): c.config = lambda: {**conf(), "games": ["forza"], "nogames": no}; assert c.playing() == want, (no, c.playing())      # your own "no" wins
c.config = conf; c.psutil.process_iter = real
asked = []; c.is_game("explorer", lambda: asked.append(1) or ""); assert not asked      # the slow question is only asked when it matters
print("ALL OK")
