"""Runs a long command on a free Kaggle notebook of your own account instead of on your PC. Needs once: pip install kaggle, and your sign-in (kaggle auth login, or kaggle.json).
kaggle_run.py push NAME FOLDER "COMMAND" [--gpu]     packs the files git tracks (without git: all) as a private dataset and starts a private notebook; --gpu counts against your weekly GPU hours
kaggle_run.py status NAME | get NAME | wait NAME      get: log and exit code to out/NAME; wait: the same, once it has ended
Files that look like keys or sign-ins are never sent. The command runs in /kaggle/working/src with internet; exit code 124 = 5 minutes without output or work, stopped.
settings.json beside this file, if you want: {"prefix": "plus", "places": 5}    places: how many notebooks may run at once"""
import json, os, re, time, subprocess, sys, tarfile, pathlib, shutil
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HOME = pathlib.Path(__file__).resolve().parent
SET = {"prefix": "plus", "places": 5, **(json.loads((HOME / "settings.json").read_text("utf-8")) if (HOME / "settings.json").exists() else {})}
P = SET["prefix"]
SECRET = re.compile(r"(^|/)(\.env(\.(?!example|sample|template)[^/]*)?|\.npmrc|\.pypirc|\.netrc|\.git-credentials|id_(rsa|dsa|ecdsa|ed25519)|kaggle\.json|credentials(\.json)?|secrets?\.(json|ya?ml|toml|txt)|[^/]*\.(pem|key|p12|pfx|jks|keystore|kdbx))$", re.I)
def sh(*a): print(">", *a, flush=True); return subprocess.run(a, text=True, capture_output=True)
def user():
    """the Kaggle name of the person who is signed in"""
    if os.environ.get("KAGGLE_USERNAME"): return os.environ["KAGGLE_USERNAME"]
    if not shutil.which("kaggle"): sys.exit("The kaggle program is missing: pip install kaggle")
    m = re.search(r"username: *(\S+)", sh("kaggle", "config", "view").stdout)
    if not m or m[1] == "None": sys.exit("Not signed in to Kaggle yet: run  kaggle auth login  once (a free account is enough).")
    return m[1]
def busy(but=""):   # our CPU notebooks at work right now
    from concurrent.futures import ThreadPoolExecutor
    mine = [w for l in sh("kaggle", "kernels", "list", "--mine", "--sort-by", "dateRun", "--page-size", "14").stdout.splitlines() for w in l.split()[:1] if w.startswith(f"{U}/{P}-cpu-") and w != f"{U}/{P}-cpu-{but}"]
    with ThreadPoolExecutor(7) as ex: return [k for k, r in zip(mine, ex.map(lambda k: sh("kaggle", "kernels", "status", k).stdout.lower(), mine)) if "running" in r or "queued" in r]
def push(name, repo, cmd, gpu=False):
    if not re.fullmatch(r"[a-z0-9]([a-z0-9-]{0,28}[a-z0-9])?", name): sys.exit("NAME: small letters, digits and - only, 30 at most (Kaggle's rule).")
    if not gpu and len(b := busy(name)) >= SET["places"]: sys.exit(f"{len(b)} notebooks are at work ({', '.join(k.split('-cpu-')[-1] for k in b)}) and {SET['places']} may be. Push again when one has ended.")
    d = HOME / "ds" / name; shutil.rmtree(d, ignore_errors=True); d.mkdir(parents=True)
    g = subprocess.run(["git", "-C", repo, "ls-files", "-z"], capture_output=True, text=True)
    files = g.stdout.split("\0") if g.returncode == 0 and g.stdout else \
        [str(q.relative_to(repo)).replace("\\", "/") for q in pathlib.Path(repo).rglob("*") if q.is_file() and ".git" not in q.parts]
    held = [f for f in files if SECRET.search(f)]; files = [f for f in files if f and f not in held]
    if held: print("NOT SENT, they look like keys or sign-ins:", ", ".join(held[:20]), flush=True)
    if not files: sys.exit(f"nothing to send from {repo}")   # never push an empty folder quietly
    print("packing", len(files), "files", flush=True)
    with tarfile.open(d / "src.bin", "w:gz") as t:
        for f in files:
            p = pathlib.Path(repo, f)
            if p.is_file(): t.add(p, f)
    slug = f"{P}-src-{name}"
    (d / "dataset-metadata.json").write_text(json.dumps({"title": slug, "id": f"{U}/{slug}", "licenses": [{"name": "unknown"}]}))
    r = sh("kaggle", "datasets", "version", "-p", str(d), "-m", "update", "-r", "skip")
    if r.returncode: r = sh("kaggle", "datasets", "create", "-p", str(d), "-r", "skip")          # without --public it is private
    if r.returncode: sys.exit(f"Kaggle refused the files: {(r.stderr or r.stdout).strip()[-400:]}")
    print(r.stdout[-400:], r.stderr[-400:], flush=True)
    import time
    for _ in range(40):   # the dataset must be ready before a kernel can mount it
        if "ready" in sh("kaggle", "datasets", "status", f"{U}/{slug}").stdout: break
        time.sleep(15)
    k = HOME / "k" / name; shutil.rmtree(k, ignore_errors=True); k.mkdir(parents=True)
    (k / "run.py").write_text(f'''import subprocess, glob, tarfile, os, time
src = glob.glob("/kaggle/input/**/src.bin", recursive=True)
for _ in range(30):
    if src: break
    time.sleep(10); src = glob.glob("/kaggle/input/**/src.bin", recursive=True)
os.makedirs("/kaggle/working/src", exist_ok=True); tarfile.open(src[0]).extractall("/kaggle/working/src")
log = open("/kaggle/working/run.log", "w")
p = subprocess.Popen({cmd!r}, shell=True, cwd="/kaggle/working/src", stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, executable="/bin/bash", start_new_session=True)
import threading, signal
last = [time.time()]; hung = []
def cpu():   # CPU seconds used so far by the command and everything it started (real work, not heartbeat lines)
    import psutil
    try:
        q = psutil.Process(p.pid); t = 0.0
        for x in [q, *q.children(recursive=True)]:
            try: c = x.cpu_times(); t += c.user + c.system
            except psutil.Error: pass
        return t
    except psutil.Error: return 0.0
def watch():   # hang = for 5 min: no real output line AND under 1 s of CPU used; then kill the whole command and say so
    seen = cpu()
    while p.poll() is None:
        time.sleep(30)
        now = cpu()
        if now - seen >= 1.0: last[0] = time.time()
        seen = now
        if time.time() - last[0] > 300:
            hung.append(1); log.write("HANG: 5 min with no output and no CPU work, command killed\\n"); log.flush()
            os.killpg(p.pid, signal.SIGKILL); return
threading.Thread(target=watch, daemon=True).start()
for line in p.stdout:
    if not line.startswith("tick "): last[0] = time.time()   # heartbeat lines never count as alive
    print(line, end="", flush=True); log.write(line); log.flush()
code = p.wait()
open("/kaggle/working/exit.txt", "w").write("124" if hung else str(code))
# only run.log and exit.txt stay as output: thousands of left files (toolchains, node_modules) make Kaggle's output
# listing page through them and answer 429 'Too Many Requests' for hours (linux1/linuxpkg, 2026-12-17)
import shutil
for f in os.listdir("/kaggle/working"):
    if f not in ("run.log", "exit.txt"): shutil.rmtree(os.path.join("/kaggle/working", f), ignore_errors=True) if os.path.isdir(os.path.join("/kaggle/working", f)) else os.remove(os.path.join("/kaggle/working", f))
''')
    compile((k / "run.py").read_text(), "run.py", "exec")   # (a broken notebook script fails here, not on Kaggle)
    (k / "kernel-metadata.json").write_text(json.dumps({"id": f"{U}/{P}-cpu-{name}", "title": f"{P}-cpu-{name}", "code_file": "run.py",
        "language": "python", "kernel_type": "script", "is_private": True, "enable_gpu": gpu, "enable_internet": True,
        "dataset_sources": [f"{U}/{slug}"]}))
    r = sh("kaggle", "kernels", "push", "-p", str(k), *(["--accelerator", "NvidiaTeslaT4"] if gpu else [])); print(r.stdout, r.stderr, flush=True)
    if r.returncode or "error" in r.stdout.lower(): sys.exit("Kaggle did not start the notebook; its answer stands above.")
def status(name): r = sh("kaggle", "kernels", "status", f"{U}/{P}-cpu-{name}"); print(r.stdout.strip(), r.stderr.strip())
def get(name):
    o = HOME / "out" / name; o.mkdir(parents=True, exist_ok=True)
    # only the log and the exit code: a run's other outputs (a whole toolchain home) made the download hang and hit
    # Kaggle's rate limit (2026-12-17); fetch others by hand with --file-pattern when needed
    for k in range(3):
        r = sh("kaggle", "kernels", "output", f"{U}/{P}-cpu-{name}", "-p", str(o), "--file-pattern", r"^(run\.log|exit\.txt)$")
        print(r.stdout[-300:], r.stderr[-300:])
        if "429" not in r.stderr + r.stdout: break
        time.sleep(300)
    for f in ("exit.txt",):
        if (o / f).exists(): print("EXIT", (o / f).read_text())
    if (o / "run.log").exists(): print("".join((o / "run.log").read_text(errors="replace").splitlines(True)[-40:]))
def wait(name):   # a jobs.py job: stays running while the notebook runs, so the registry and stop gate see it
    import time
    lost = 0   # a notebook that was never made (push refused, all 5 slots busy) must not be waited for for ever
    while True:
        r = sh("kaggle", "kernels", "status", f"{U}/{P}-cpu-{name}").stdout.lower()
        print(r.strip(), flush=True)
        if any(w in r for w in ("complete", "error", "cancel")): break
        lost = 0 if "has status" in r else lost + 1
        if lost == 15: sys.exit(f"LOST: Kaggle has given no status for {name} for 15 minutes: push it again")
        time.sleep(60)
    o = HOME / "out" / name / "exit.txt"
    for again in range(5):   # (a broken connection loses the files, not the run: 2026-12-23)
        get(name)
        if o.exists(): break
        time.sleep(20 * again)
    code = int(o.read_text()) if o.exists() else 9
    if code == 124: print("HANG: the Kaggle command did nothing for 5 min (no output, no CPU) and was killed", flush=True)
    sys.exit(code)
if __name__ == "__main__":
    a = sys.argv[1:]; need = {"push": 4, "status": 2, "get": 2, "wait": 2}
    if not a or len(a) < need.get(a[0], 99): sys.exit(__doc__)
    U = user()
    {"push": lambda: push(a[1], a[2], a[3], "--gpu" in a[4:]), "status": lambda: status(a[1]), "get": lambda: get(a[1]), "wait": lambda: wait(a[1])}[a[0]]()
