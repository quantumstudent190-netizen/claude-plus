"""python test_pause.py    a job that was paused for memory goes on, also when the list of jobs could not be read for a moment; a log that cannot be written ends nothing"""
import json, os, subprocess, sys, tempfile, time
from pathlib import Path
import psutil
sys.path.insert(0, str(Path(__file__).resolve().parent)); import watchdog as W
T = Path(tempfile.mkdtemp()); W.LOG = T / "w.log"; W.REG = T / "registry.json"; W.HOME = T; W.snapshot = lambda *a: None
two = [subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"]) for _ in range(2)]
try:
    started = time.strftime("%Y-%m-%d %H:%M:%S"); good = json.dumps({n: {"pid": p.pid, "low": True, "started": started + n} for n, p in zip("ab", two)}); good = json.dumps({"waits": {"pid": os.getpid(), "low": True, "queued": True, "started": "2000-01-01 00:00:00"}, **json.loads(good)}); W.REG.write_text(good)      # one that waits in the queue is no running job: the older of the two still goes on
    snap = {**{p.pid: (0, "python", 0) for p in two}, os.getpid(): (0, "python", 0)}; ram = [95]; real = psutil.virtual_memory; psutil.virtual_memory = lambda: real()._replace(percent=ram[0])
    def halted(want):                                          # the system needs a moment until it shows the new state
        for _ in range(60):
            now = [psutil.Process(p.pid).status() == psutil.STATUS_STOPPED for p in two]
            if now == want: return True
            time.sleep(.05)
        return False
    time.sleep(1)                                              # both programs are up
    W.stopped_some = False; W.pause_jobs(True, snap); assert halted([False, True]), "the newer job pauses"
    ram[0] = 50; W.REG.write_text("{half"); W.pause_jobs(True, snap); assert halted([False, True])
    W.REG.write_text(good); W.pause_jobs(True, snap); assert halted([False, False]), "it goes on as soon as the list can be read"
    W.LOG = T; W.log("a folder stands where the log should be")
finally:
    for p in two: p.kill(); p.wait()
print("ok: paused jobs go on, whatever happens to the list; a log that cannot be written ends nothing")
