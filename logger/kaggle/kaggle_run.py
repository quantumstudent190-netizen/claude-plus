"""Runs a long command on a free Kaggle notebook of your own account instead of on your PC. Needs once: pip install kaggle, and your sign-in (kaggle auth login, or kaggle.json).
kaggle_run.py push NAME FOLDER "COMMAND" [--gpu | --gpu-or-cpu] [--limit MINUTES]     packs the files git tracks (without git: all) as a private dataset and starts a private notebook; --gpu counts against your weekly GPU hours; --gpu-or-cpu: no card after 5 minutes in the queue, and wait NAME starts the same command without one
kaggle_run.py status NAME | get NAME | wait NAME      get: log and exit code to out/NAME; wait: the same, once it has ended
Files that look like keys or sign-ins are never sent. The command runs in /kaggle/working/src with internet; --limit MINUTES ends it after that time with exit code 124 (without it Kaggle's own limit counts).
settings.json beside this file, if you want: {"prefix": "plus", "places": 5}    places: how many notebooks may run at once"""
import json, os, re, time, subprocess, sys, tarfile, pathlib, shutil
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HOME = pathlib.Path(__file__).resolve().parent
try: SET = {"prefix": "plus", "places": 5, **(json.loads((HOME / "settings.json").read_text("utf-8")) if (HOME / "settings.json").exists() else {})}
except (ValueError, TypeError) as e: sys.exit(f"{HOME / 'settings.json'} is no list of settings ({e}). It should look like this: {{\"prefix\": \"plus\", \"places\": 5}}")
P = SET["prefix"]
SECRET = re.compile(r"(^|/)(\.env(\.(?!example|sample|template)[^/]*)?|\.npmrc|\.pypirc|\.netrc|\.git-credentials|id_(rsa|dsa|ecdsa|ed25519)|kaggle\.json|credentials(\.json)?|secrets?\.(json|ya?ml|toml|txt)|[^/]*\.(pem|key|p12|pfx|jks|keystore|kdbx))$", re.I)
def sh(*a): print(">", *a, flush=True); return subprocess.run(a, text=True, capture_output=True, encoding="utf-8", errors="replace")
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
    with ThreadPoolExecutor(7) as ex: return [k for k, w in zip(mine, ex.map(word, mine)) if w in ("running", "queued")]
def push(name, repo, cmd, gpu=False, limit=0, or_cpu=False):
    if not re.fullmatch(r"[a-z0-9]([a-z0-9-]{0,28}[a-z0-9])?", name): sys.exit("NAME: small letters, digits and - only, 30 at most (Kaggle's rule).")
    if not gpu and len(b := busy(name)) >= SET["places"]: sys.exit(f"{len(b)} notebooks are at work ({', '.join(k.split('-cpu-')[-1] for k in b)}) and {SET['places']} may be. Push again when one has ended.")
    d = HOME / "ds" / name; shutil.rmtree(d, ignore_errors=True); d.mkdir(parents=True)
    if not os.path.isdir(repo): sys.exit(f"there is no folder {repo}")
    if not shutil.which("git"):
        if any((q / ".git").exists() for q in (pathlib.Path(repo).resolve(), *pathlib.Path(repo).resolve().parents)): sys.exit("git is missing, and only git knows which files of this folder belong to the project")
        g = None
    else: g = subprocess.run(["git", "-C", repo, "ls-files", "-z"], capture_output=True, encoding="utf-8", errors="surrogateescape")
    files = g.stdout.split("\0") if g and g.returncode == 0 and g.stdout else \
        [str(q.relative_to(repo)).replace("\\", "/") for q in pathlib.Path(repo).rglob("*") if q.is_file() and ".git" not in q.parts]
    held = [f for f in files if SECRET.search(f)]; files = [f for f in files if f and f not in held]
    if held: print("NOT SENT, they look like keys or sign-ins:", ", ".join(held[:20]), flush=True)
    lost = [f for f in files if not pathlib.Path(repo, f).exists()]; files = [f for f in files if f not in set(lost)]
    if lost: print("NOT SENT, git knows them but they are not there:", ", ".join(lost[:20]), flush=True)
    if not files: sys.exit(f"nothing to send from {repo}")   # never push an empty folder quietly
    print("packing", len(files), "files", flush=True)
    with tarfile.open(d / "src.bin", "w:gz") as t:
        for f in files:
            p = pathlib.Path(repo, f)
            if p.is_file(): t.add(p, f)
    slug = f"{P}-src-{name}"
    (d / "dataset-metadata.json").write_text(json.dumps({"title": slug, "id": f"{U}/{slug}", "licenses": [{"name": "unknown"}]}), encoding="utf-8")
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
log = open("/kaggle/working/run.log", "w", encoding="utf-8")
p = subprocess.Popen({cmd!r}, shell=True, cwd="/kaggle/working/src", stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8", errors="replace", executable="/bin/bash", start_new_session=True)
late = []
def end():
    import signal
    late.append(1); os.killpg(p.pid, signal.SIGKILL)
import threading
if {limit!r}: t = threading.Timer({limit!r} * 60, end); t.daemon = True; t.start()      # only a limit you named ends it
for line in p.stdout:
    print(line, end="", flush=True); log.write(line); log.flush()
code = p.wait()
open("/kaggle/working/exit.txt", "w").write("124" if late else str(code))
# only run.log and exit.txt stay as output: thousands of left files (toolchains, node_modules) make Kaggle's output
# listing page through them and answer 429 'Too Many Requests' for hours (linux1/linuxpkg, 2026-12-17)
import shutil
for f in os.listdir("/kaggle/working"):
    if f not in ("run.log", "exit.txt"): shutil.rmtree(os.path.join("/kaggle/working", f), ignore_errors=True) if os.path.isdir(os.path.join("/kaggle/working", f)) else os.remove(os.path.join("/kaggle/working", f))
''', encoding="utf-8")
    compile((k / "run.py").read_text(encoding="utf-8"), "run.py", "exec")   # (a broken notebook script fails here, not on Kaggle)
    (k / "or-cpu").write_text("") if or_cpu else (k / "or-cpu").unlink(missing_ok=True)
    shutil.rmtree(HOME / "out" / name, ignore_errors=True)      # the answer of an older run must never stand for this one
    start(name, gpu)
def start(name, gpu):
    k = HOME / "k" / name
    (k / "kernel-metadata.json").write_text(json.dumps({"id": f"{U}/{P}-cpu-{name}", "title": f"{P}-cpu-{name}", "code_file": "run.py",
        "language": "python", "kernel_type": "script", "is_private": True, "enable_gpu": gpu, "enable_internet": True,
        "dataset_sources": [f"{U}/{P}-src-{name}"]}))
    r = sh("kaggle", "kernels", "push", "-p", str(k), *(["--accelerator", "NvidiaTeslaT4"] if gpu else [])); print(r.stdout, r.stderr, flush=True)
    if r.returncode or "successfully pushed" not in r.stdout.lower(): sys.exit("Kaggle did not start the notebook; its answer stands above.")
def without_card(name, queued):
    """the notebook still stands in the queue for a card after 5 minutes: it goes away, and the same command starts without one. True when that was done"""
    f = HOME / "k" / name / "or-cpu"
    if not queued or not f.exists() or time.time() - f.stat().st_mtime < 300: return False
    if len(busy(name)) >= SET["places"]: print("no card yet, and no place free without one: it stays in the queue", flush=True); return False
    if word(f"{U}/{P}-cpu-{name}") != "queued": return False      # it got its card in this moment
    r = sh("kaggle", "kernels", "delete", "-y", f"{U}/{P}-cpu-{name}")
    if r.returncode: print("the queued notebook could not be taken back, it stays in the queue:", r.stdout.strip()[-200:], r.stderr.strip()[-200:], flush=True); return False
    f.unlink(); print("NO CARD after 5 minutes in the queue: it runs without one now", flush=True); start(name, False); return True
def word(k):
    """the status word of a notebook as Kaggle gives it ('... has status "KernelWorkerStatus.RUNNING"'), '' when it gives none; the notebook's own name never counts"""
    m = re.search(r'has status "(?:\w+\.)?(\w+)"', sh("kaggle", "kernels", "status", k).stdout); return m[1].lower() if m else ""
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
    if (o / "run.log").exists(): print("".join((o / "run.log").read_text(encoding="utf-8", errors="replace").splitlines(True)[-40:]))
ENDED = ("complete", "error", "cancel_requested", "cancel_acknowledged", "cancelled")
def wait(name):   # a jobs.py job: stays running while the notebook runs, so the job list shows it
    import time
    lost = 0   # a notebook that was never made (push refused, all 5 slots busy) must not be waited for for ever
    while True:
        w = word(f"{U}/{P}-cpu-{name}"); print(name, w or "no status", flush=True)
        if w in ENDED: break
        if without_card(name, w == "queued"): lost = 0; time.sleep(20); continue
        lost = 0 if w else lost + 1
        if lost == 15: sys.exit(f"LOST: Kaggle has given no status for {name} for 15 minutes: push it again")
        time.sleep(60)
    o = HOME / "out" / name / "exit.txt"
    for again in range(5):   # (a broken connection loses the files, not the run: 2026-12-23)
        get(name)
        if o.exists(): break
        time.sleep(20 * again)
    code = int(o.read_text()) if o.exists() else 9
    if code == 124: print("TIME LIMIT: the command ran longer than the minutes you gave it and was ended", flush=True)
    sys.exit(code)
if __name__ == "__main__":
    a = sys.argv[1:]; need = {"push": 4, "status": 2, "get": 2, "wait": 2}
    if not a or len(a) < need.get(a[0], 99): sys.exit(__doc__)
    limit = 0
    more = a[need[a[0]]:]
    if a[0] == "push" and "--limit" in more:
        k = more.index("--limit"); n = more[k + 1:k + 2]
        if not n or not n[0].isdigit() or not int(n[0]): sys.exit("--limit needs a number of minutes, for example --limit 90")
        limit = int(n[0]); del more[k:k + 2]
    if odd := [x for x in more if a[0] != "push" or x not in ("--gpu", "--gpu-or-cpu")]: sys.exit(f"not understood: {' '.join(odd)}. The command stands in quotes, as one word: push NAME FOLDER \"python test.py --all\" --limit 90")
    U = user()
    {"push": lambda: push(a[1], a[2], a[3], any(x in more for x in ("--gpu", "--gpu-or-cpu")), limit, "--gpu-or-cpu" in more), "status": lambda: status(a[1]), "get": lambda: get(a[1]), "wait": lambda: wait(a[1])}[a[0]]()
