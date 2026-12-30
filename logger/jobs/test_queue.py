"""python test_queue.py: the queue of jobs, in a home of its own. Real programs, real kills. No notebook is opened: the check "is this goal open" is answered here."""
import json, os, shutil, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import psutil
T = Path(tempfile.mkdtemp()); H = T / "plus"; bad = []; T0 = time.time()
(H / "jobs").mkdir(parents=True); shutil.copy(Path(__file__).with_name("jobs.py"), H / "jobs"); (H / "hooks").mkdir(); shutil.copy(Path(__file__).parent.parent / "hooks/family.py", H / "hooks"); REG = H / "jobs/registry.json"
J = str(T / "j.py"); Path(J).write_text(f"import sys; sys.path.insert(0, {str(H / 'jobs')!r}); import jobs; jobs.open_goals = lambda: {{1: 'x'}}; sys.exit(jobs.main(sys.argv[1:]))")
ENV = {k: v for k, v in os.environ.items() if k != "CLAUDE_PLUS_JOB"}
(T / "work.py").write_text("import sys, time\nn, s = sys.argv[1], float(sys.argv[2])\nf = open(sys.argv[3], 'a'); f.write(f'{time.time()} + {n}\\n'); f.flush(); time.sleep(s); f.write(f'{time.time()} - {n}\\n')")


def job(*a): return subprocess.run([sys.executable, J, *map(str, a)], capture_output=True, text=True, env=ENV, cwd=T)
def work(name, s=.2, *opt, to="log"): return job("run", name, "--goal", 1, *opt, "--", sys.executable, T / "work.py", name, s, T / to)
def ls(): return {x.split()[0]: " ".join(x.split(" goal ")[0].split()[1:]) for x in job("ls", "--all").stdout.splitlines()}
def reg(): return json.loads(REG.read_text())
def rows(to="log"): return [x.split()[1:] for x in sorted((T / to).read_text().splitlines())] if (T / to).exists() else []


def until(what, most=60):
    end = time.time() + most
    while time.time() < end:
        try:
            if what(): return True
        except (OSError, ValueError, KeyError): pass          # the list is being written this moment
        time.sleep(.2)
    return False


def ok(name, good, more=""):
    print(f"{time.time() - T0:5.1f} s", "ok  " if good else "FAIL", name, flush=True)
    if not good: bad.append(f"{name}: {str(more)[-500:]}")


try:
    # twelve from many chats at the same moment: every one runs, never two, in the order of their numbers
    with ThreadPoolExecutor(6) as ex: list(ex.map(lambda i: work(f"n{i}", .1), range(12)))
    ok("all twelve end", until(lambda: len(rows()) == 24, 70), ls())
    r = reg(); order = sorted((f"n{i}" for i in range(12)), key=lambda n: r[n]["turn"])
    ok("one after another, in their order", rows() == [[s, n] for n in order for s in "+-"], (rows(), order))
    ok("all done", until(lambda: {ls().get(n) for n in order} == {"done"}, 10), ls())
    # two lines and no line at the same time; states and words of a queued one
    work("long", 60); until(lambda: ls()["long"] == "running"); a = work("second"); work("third"); work("card", .1, "--gpu"); work("server", .1, "--now")
    ok("graphics and --now do not wait", until(lambda: (ls()["card"], ls()["server"]) == ("done", "done"), 20), ls())
    ok("the queued one is said", "queued second: it starts by itself after long" in a.stdout, a.stdout + a.stderr)
    ok("ls names whom it waits for", ls()["second"] == "queued behind long" and ls()["third"].startswith("queued behind long"), ls())
    ok("a watcher waits", job("done", "second").returncode == 1); ok("rearm", "second: Monitor" in job("rearm").stdout)
    ok("no second copy", "still queued" in work("second").stderr); ok("no forget", "still queued" in job("forget", "second").stderr)
    # out of the queue, and a waiting runner that dies: the others go on
    ok("stop a queued one", "stopped second" in job("stop", "second").stdout and ls()["second"] == "stopped", ls())
    work("fourth"); until(lambda: reg()["third"]["pid"]); psutil.Process(reg()["third"]["pid"]).kill(); ok("a dead waiter is said", until(lambda: ls()["third"].startswith("lost"), 5), ls())
    # chains
    work("then", .1, "--now", "--after", "long"); work("never", .1, "--after", "then")
    ok("after itself", "waits for" in work("self", .1, "--after", "self").stderr or "no such job" in work("self", .1, "--after", "self").stderr)
    ok("forget of a needed one", "still" in job("forget", "long").stderr); ok("unknown one", "no such job" in work("x", .1, "--after", "nobody").stderr)
    ok("a waiting chain holds nobody up", "never" not in ls()["fourth"], ls())
    job("stop", "long"); ok("the next starts by itself", until(lambda: ls()["fourth"] == "done", 20), ls())
    ok("after a stopped one: not started, and said", until(lambda: ls()["then"] == ls()["never"] == "failed (exit 125)", 20) and "after long, and that is stopped" in job("tail", "then").stdout, (ls(), job("tail", "then").stdout))
    work("one", .5); work("two", .1, "--after", "one"); ok("after a good one", until(lambda: ls()["two"] == "done", 20), ls())
    # a ring: b waits for a (done before); a may not be started again behind b
    work("wall", 60); work("a1", .1, "--now"); until(lambda: ls()["a1"] == "done"); work("b1", .1, "--after", "a1"); ok("a ring is refused", "waits for a1 itself" in work("a1", .1, "--after", "b1").stderr); ok("its result is needed", "waits for the result" in job("forget", "a1").stderr)
    job("stop", "wall"); until(lambda: ls()["b1"] == "done", 20)
    # the runner of a running one is killed: the line stays taken until the program itself ends
    work("orphan", 6, to="o"); until(lambda: rows("o")); psutil.Process(reg()["orphan"]["pid"]).kill(); work("behind", .1, to="o")
    ok("a program without its runner keeps its place", until(lambda: len(rows("o")) == 4, 30) and rows("o")[:2] == [["+", "orphan"], ["-", "orphan"]], rows("o"))
    # a job inside a job does not wait for its own father
    (T / "father.py").write_text(f"import subprocess, sys, time\nr = [sys.executable, {J!r}]\nsubprocess.run([*r, 'run', 'child', '--goal', '1', '--', sys.executable, '-c', 'pass'])\nwhile subprocess.run([*r, 'done', 'child']).returncode: time.sleep(.2)")
    job("run", "father", "--goal", 1, "--", sys.executable, T / "father.py"); ok("a job inside a job", until(lambda: ls()["father"] == ls().get("child") == "done", 30), ls())
    # a child that outlives its father keeps the place; stopped with him; a rerun does not trip over a program left behind
    (T / "short.py").write_text(f"import subprocess, sys\nsubprocess.run([sys.executable, {J!r}, 'run', sys.argv[1], '--goal', '1', '--', sys.executable, {str(T / 'work.py')!r}, sys.argv[1], sys.argv[2], {str(T / 'k')!r}])\nif sys.argv[3:]: import time; time.sleep(60)")
    job("run", "dad", "--goal", 1, "--", sys.executable, T / "short.py", "kid", 4); until(lambda: rows("k")); work("next", .1, to="k")
    ok("a child that outlives its father keeps his place", until(lambda: len(rows("k")) == 4, 120) and rows("k")[:2] == [["+", "kid"], ["-", "kid"]], rows("k"))
    job("run", "pa", "--goal", 1, "--", sys.executable, T / "short.py", "son", 60, "stay"); until(lambda: ls()["son"] == "running"); job("stop", "pa"); ok("stopped with his children", (ls()["pa"], ls()["son"]) == ("stopped", "stopped"), ls())
    (T / "left.py").write_text("import subprocess, sys\nq = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(40)']); open(sys.argv[1], 'w').write(str(q.pid))")
    again = lambda: job("run", "leftover", "--goal", 1, "--", sys.executable, T / "left.py", T / "lp"); again(); until(lambda: ls()["leftover"] == "done"); one = int((T / "lp").read_text()); a = again(); ok("a rerun beside a program left behind", until(lambda: ls()["leftover"] == "done" and int((T / "lp").read_text()) != one, 20), a.stdout + a.stderr)
    for x in (one, int((T / "lp").read_text())): psutil.Process(x).kill()
    r = reg(); r["clock"] = {"cmd": "x", "started": "2000-01-01 00:00:00", "at": time.time(), "log": "x", "pid": os.getpid()}; REG.write_text(json.dumps(r)); ok("a clock set back does not lose a job", ls()["clock"] == "running", ls()); r = reg(); r.pop("clock"); REG.write_text(json.dumps(r))
    # a program whose shell has ended is stopped with its job
    (T / "far.py").write_text("import subprocess, sys\nq = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(90)']); open(sys.argv[1], 'w').write(str(q.pid))")
    (T / "leave.py").write_text("import subprocess, sys, time\nsubprocess.run([sys.executable, *sys.argv[1:]]); time.sleep(90)")
    job("run", "leaves", "--goal", 1, "--", sys.executable, T / "leave.py", T / "far.py", T / "pid"); until(lambda: int((T / "pid").read_text()), 240); time.sleep(.5)
    far = psutil.Process(int((T / "pid").read_text())); job("stop", "leaves"); psutil.wait_procs([far], 5)
    ok("stop reaches a program without a parent", not far.is_running() or far.status() == psutil.STATUS_ZOMBIE)
    for x in ("two", "leaves"): (H / f"jobs/{x}.exit").unlink()
    ok("the result stays when its files are deleted", (ls()["two"], ls()["leaves"]) == ("done", "stopped"), ls())
    # Windows: the result of another job is written this very instant. Whoever reads it tries again and does not fall over
    held = "import pathlib, sys; sys.path.insert(0, sys.argv[1]); import jobs as J; real, n = pathlib.Path.read_text, []\ndef odd(s, *a, **k):\n    if s.name != 'zz.exit': return real(s, *a, **k)\n    n.append(1)\n    if len(n) < 3: raise PermissionError(13, 'held')\n    return '0'\npathlib.Path.read_text = odd; print(J.state('zz', {'at': 0}), len(n))"
    r = subprocess.run([sys.executable, "-c", held, str(Path(J).parent)], capture_output=True, text=True, env=ENV); ok("a result that is held for a moment", r.stdout.split() == ["done", "3"], r.stdout + r.stderr)
    # a list written by an older version
    r = reg(); r["old"] = {"cmd": "x", "started": "2099-01-01 00:00:00", "log": "x", "pid": os.getpid()}; REG.write_text(json.dumps(r)); ok("an older list", ls()["old"] == "running", ls())
    work("new"); ok("and nobody waits for its jobs", until(lambda: ls()["new"] == "done", 20), ls())
finally:
    for j in reg().values():
        for pid in (j.get("child"), j.get("pid")):
            try:
                p = psutil.Process(pid)
                if pid != os.getpid() and p.name().lower().startswith("python") and any(str(T) in x for x in p.cmdline()): [x.kill() for x in [*p.children(recursive=True), p]]
            except (psutil.Error, TypeError, ValueError): pass
    time.sleep(.5); shutil.rmtree(T, ignore_errors=True)
print("\n".join(bad) if bad else "ok: jobs of many chats at once kept their order, never two in one line; two lines, --now, --after, stop, killed runners, a job in a job"); sys.exit(bool(bad))
