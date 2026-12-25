"""Linux and macOS: Claude's work is held back and let go again, every other program is never touched. On Windows this test has nothing to do."""
import os, subprocess, sys, tempfile, time
from pathlib import Path
if os.name == "nt": print("ok: nothing to test on Windows"); sys.exit()
import psutil
import containers as C
import watchdog as W
T = Path(tempfile.mkdtemp()); C.CONF, C.STATE, C.KNOWN, C.REG = T / "c.json", T / "n.json", T / "k.json", T / "r.json"
burn = [sys.executable, "-c", "while 1: pass"]; job, free = subprocess.Popen(burn), subprocess.Popen(burn)
try:
    C.REG.write_text('{"x": {"pid": %d}}' % job.pid); k = C.Containers(print); real = C.ceilings
    s = C.snapshot(); assert s[job.pid][1].startswith("python") and s[os.getpid()][5] == 1 and s[job.pid][0] == os.getpid(), s[job.pid]
    before = psutil.Process(free.pid).cpu_affinity() if not C.MAC else None
    C.OURS = "/nothing/"; k.tick(); time.sleep(1.2); k.tick()
    assert (job.pid, s[job.pid][2]) in k.done and (free.pid, s[free.pid][2]) not in k.done, (k.done, k.refused)      # only Claude's own
    assert not k.refused, k.refused
    if C.MAC:
        k.busy = False; k.apply(job.pid, s[job.pid][2], {0}, C.IDLE, 1); k.done = {}; k.busy = True; k.apply(job.pid, s[job.pid][2], {0}, C.IDLE, 1); assert job.pid in k.low, "held back"
    else:
        assert len(psutil.Process(job.pid).cpu_affinity()) < C.N or C.N <= 2; assert psutil.Process(free.pid).cpu_affinity() == before
    C.save({**C.config(), "on": False}); k.done = {}; k.tick()
    assert job.pid not in k.low and (C.MAC or len(psutil.Process(job.pid).cpu_affinity()) == C.N), "let go again"
    # a storm counts only when Claude's work started it
    from collections import defaultdict, deque
    now = int((time.time() + 11644473600) * 1e7); many = {10 ** 7 + i: (77, "x", now, 0, 0, 1) for i in range(3 * C.N + 50)}; said = []; W.log, W.notify = said.append, said.append
    b = defaultdict(deque); W.storm_guard(many, set(), b, {}); assert not b
    W.storm_guard(many, set(), b, {77: (0, "claude", 0)}); assert ("x.exe", 77) in b and not said      # none of them exists, so none is stopped
finally:
    for p in (job, free): p.kill(); p.wait()
print("ok: Claude's work is held back and let go again, nothing else is touched")
