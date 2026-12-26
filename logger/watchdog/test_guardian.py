"""python test_guardian.py: a PC watchdog that has ended is started again with the next message; one that is off, runs, or was never on is left alone. A made-up watchdog, everything in a temporary folder."""
import os, shutil, subprocess, sys, tempfile, time
from pathlib import Path
import psutil
T = Path(tempfile.mkdtemp()); H = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(H / "hooks")); import prompt_memory as M
M.ROOT = str(T); d = T / "watchdog"; d.mkdir(); pid = d / "watchdog.pid"; went = d / "went"
(d / "watchdog.py").write_text("import os, time\nopen('went', 'a').write(f'{os.getpid()}\\n'); open('watchdog.pid', 'w').write(str(os.getpid())); time.sleep(60)")


def starts():
    """how many were started so far; a new one gets time to show itself"""
    time.sleep(2.5); return went.read_text().split() if went.exists() else []


try:
    M.watchdog("s"); assert starts() == [], "never on: nothing starts"
    p = subprocess.Popen([sys.executable, "-c", "pass"]); p.wait(); pid.write_text(str(p.pid)); (d / "no").write_text(""); M.watchdog("s"); assert starts() == [], "switched off stays off"
    (d / "no").unlink(); M.watchdog("s"); end = time.time() + 30
    while len(starts()) < 1: assert time.time() < end, "it did not start"
    M.watchdog("s"); assert len(starts()) == 1, "one that runs is left alone"
    psutil.Process(int(went.read_text())).kill(); time.sleep(1); pid.write_text(str(os.getpid())); M.watchdog("s"); end = time.time() + 30      # its number belongs to another program now
    while len(starts()) < 2: assert time.time() < end, "it did not start again"
    print("ok: a watchdog that has ended starts again, one that is off or runs is left alone")
finally:
    for x in went.read_text().split() if went.exists() else []:
        try: q = psutil.Process(int(x)); q.kill() if "watchdog.py" in " ".join(q.cmdline()) else None
        except psutil.Error: pass
    time.sleep(.5); shutil.rmtree(T, ignore_errors=True)
