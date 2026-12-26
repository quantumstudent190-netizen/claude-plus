"""python measure_feel.py: does a program on screen stay quick while a heavy job fills the PC? Measured, not believed.
A made-up window draws 60 pictures a second (each about 4 ms of work). Beside it runs one busy program for each processor thread, held in different ways. Printed for each way:
pictures that came more than 8 ms late (a stutter you can see), the slowest of 99 of 100, and how much work the job got done. Run it where no watchdog runs, else that one changes the ranks."""
import json, os, subprocess, sys, time
import psutil
N = os.cpu_count(); WIN = os.name == "nt"
NORMAL, MIDDLE, LAST = (psutil.NORMAL_PRIORITY_CLASS, psutil.BELOW_NORMAL_PRIORITY_CLASS, psutil.IDLE_PRIORITY_CLASS) if WIN else (0, 5, 19)
LOAD = "import time, sys\nb = bytearray(6_000_000); n = 0; end = time.time() + float(sys.argv[1])\nwhile time.time() < end:\n    c = bytes(b); s = sum(range(20000)); n += 1\nprint(n)"


def window(seconds):
    def work():
        t = time.perf_counter()
        for _ in range(size): sum(range(1000))
        return time.perf_counter() - t
    size = 50; size = max(1, int(size * .004 / min(work() for _ in range(20)))); late = []; start = time.perf_counter(); k = 0
    while (now := time.perf_counter()) - start < seconds:
        k += 1; due = start + k / 60
        if due > now: time.sleep(due - now)
        work(); late.append(max(0, time.perf_counter() - due - .0045) * 1000)
    late.sort(); return {"stutters": round(100 * sum(x > 8 for x in late) / len(late), 1), "slowest99": round(late[int(len(late) * .99)], 1)}


def way(threads, rank, seconds=6):
    kids = []
    for _ in range(N if threads else 0):
        p = subprocess.Popen([sys.executable, "-c", LOAD, str(seconds + 2)], stdout=subprocess.PIPE, text=True); q = psutil.Process(p.pid); q.nice(rank)
        if hasattr(q, "cpu_affinity"): q.cpu_affinity(list(range(N - threads, N)))
        kids.append(p)
    time.sleep(1.5); out = window(seconds); return {**out, "work": sum(int(p.communicate()[0]) for p in kids)}


if __name__ == "__main__":
    print(f"{sys.platform}, {N} threads")
    for name, a in {"nothing else runs": (0, LAST), "60% of the threads, last in line (3.1)": (max(1, int(N * .6)), LAST), "all but one thread, last in line": (max(1, N - 1), LAST), "all but one thread, middle rank (a helper)": (max(1, N - 1), MIDDLE), "all threads, last in line": (N, LAST), "all threads, same rank as the window": (N, NORMAL)}.items():
        print(f"{name:<43}", json.dumps(way(*a)), flush=True)
