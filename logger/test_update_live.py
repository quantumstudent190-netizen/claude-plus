"""python test_update_live.py    an update while chats are at work: every file they read is whole, every program they start runs, nothing is gone for a moment"""
import hashlib, os, shutil, subprocess, sys, tempfile, threading, time
from pathlib import Path
T = Path(tempfile.mkdtemp()); os.environ["CLAUDEPLUS_HOME"] = str(T); sys.path.insert(0, str(Path(__file__).parent)); import setup as s
HERE, bad, read, ran = Path(__file__).resolve().parent, [], 0, 0
a, b = T / "a", T / "b"
for d in (a, b): shutil.copytree(HERE, d, ignore=shutil.ignore_patterns("__pycache__", "*.db*", "test_*"))
for f in [*b.rglob("*.py"), *b.rglob("*.md")]: f.write_bytes(f.read_bytes() + (b"\n# newer " + b"n" * 40000 + b"\n"))      # another version, every file of another length
(b / "plugin/skills/planmode/NEW.md").write_text("new"); s.claude = lambda *a, need=True: ""
def go(src):
    s.SRC = src.resolve(); s.PLUS.mkdir(parents=True, exist_ok=True)
    with s.whole(): n = s.copy_code(); s.plugin(); s.put({s.PLUS / "installed.json": s.json.dumps({"version": "1.0.0", "files": n, "settings": {}}).encode()})
def state(): return {f.relative_to(s.PLUS).as_posix(): hashlib.md5(f.read_bytes()).hexdigest() for f in s.PLUS.rglob("*") if f.is_file() and "__pycache__" not in f.parts and f.suffix in (".py", ".md", ".json", ".ts") and "installed" not in f.name}
go(a); A = state(); go(b); B = state(); go(a)
assert state() == A and set(B) - set(A) == {"plugin/skills/planmode/NEW.md"} and sum(A[k] != B[k] for k in A) > 60, "the two versions are not what this test needs"
both, end = [k for k in A if k in B], threading.Event()
def reader(k0):
    global read
    while not end.is_set():
        for k in both[k0::4]:
            try: h = hashlib.md5((s.PLUS / k).read_bytes()).hexdigest()
            except OSError as e:
                if not isinstance(e, PermissionError): bad.append(f"{k}: {type(e).__name__}")      # Windows says "in use" for the blink in which it changes places: the reader below asks again, as Python itself does not
                else:
                    for again in range(100):
                        time.sleep(0.02)
                        try: h = hashlib.md5((s.PLUS / k).read_bytes()).hexdigest(); break
                        except OSError as e2: h = f"2 seconds long {type(e2).__name__}"
                    if h not in (A[k], B[k]): bad.append(f"{k}: a half file, or {h}")
                continue
            read += 1
            if h not in (A[k], B[k]): bad.append(f"{k}: a half file")
def starter():
    global ran
    while not end.is_set():
        for again in range(3):
            r = subprocess.run([sys.executable, str(s.PLUS / "logger/logger.py"), "time"], capture_output=True, text=True, env={**os.environ, "LOGGER_DB": str(T / "x.db")}); ran += 1
            if "Permission denied" not in r.stderr: break      # the same blink of Windows
            time.sleep(0.05)
        if r.returncode: bad.append("logger.py: " + r.stderr[-300:])
L = [threading.Thread(target=reader, args=(i,)) for i in range(4)] + [threading.Thread(target=starter) for _ in range(2)]
for t in L: t.start()
for i in range(12): go((b, a)[i % 2])
end.set(); [t.join() for t in L]
# one file is held open the whole time: everything stays as it was, and it is said in plain words
if s.WINDOWS:
    go(a); before = state()
    for name in ("mind/mind.py", "plugin/skills/planmode/SKILL.md", ".claude-plugin/marketplace.json"):          # early, in the middle, at the end
        if name.startswith("."): (s.PLUS / name).write_text("{}"); before = state()
        held = open(s.PLUS / name, "rb"); s.time.sleep, nap = (lambda x: None), s.time.sleep
        try: go(b); bad.append(name + ": a held file was not said")
        except SystemExit as e: bad += [] if "Nothing was changed" in str(e) and Path(name).name in str(e) else [str(e)]
        finally: s.time.sleep = nap; held.close()
        if state() != before: bad.append(name + ": a held file left half an update")
# the disk is full after 30 files
go(a); before, real, n = state(), Path.write_bytes, 0
def full(p, data):
    global n
    n += str(p).endswith(".tmp-claudeplus") and s.PLUS in p.parents
    if n == 30: n += 1; raise OSError(28, "No space left on device")
    return real(p, data)
Path.write_bytes = full
try: go(b); bad.append("a full disk was not said")
except SystemExit as e: bad += [] if "Nothing was changed" in str(e) and "No space" in str(e) else [str(e)]
finally: Path.write_bytes = real
if state() != before: bad.append("a full disk left half an update")
left = [f.name for f in s.PLUS.rglob("*tmp-claudeplus*")] + [f.name for f in s.PLUS.glob("*.new")]
shutil.rmtree(T, ignore_errors=True)
if bad or left or state and read < 1000 or ran < 5: print(len(bad), "faults:", sorted(set(bad))[:12], "left over:", left[:5], read, ran); sys.exit(1)
print(f"ok: 12 updates while {read} files were read and {ran} programs started, none half, none gone")
