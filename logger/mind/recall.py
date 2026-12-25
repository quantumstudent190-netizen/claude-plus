"""Brings the old notes that fit a new message, picked by a small language model on this PC (bekko-embedding-v1-a25m, MIT). Nothing leaves the PC.
recall.py install | serve | ask "a message" | stop        Without `install` it is off. One quiet program keeps the model open and ends after an hour without messages."""
import hashlib, json, os, re, subprocess, sys, tempfile, time
from multiprocessing import AuthenticationError
from multiprocessing.connection import Client, Listener
from pathlib import Path

HOME = Path(os.environ.get("MIND_HOME") or Path.home() / ".claude-plus" / "mind")
CLAUDE = Path(os.environ.get("MIND_CLAUDE") or Path.home() / ".claude")
PLUS = Path(os.environ.get("MIND_CLAUDE") or Path.home() / ".claude-plus")
MODEL = Path(os.environ.get("MIND_MODEL") or HOME / "model")
LIB = MODEL.parent / "lib"           # our own copies of the helper libraries: tokenizers 1.0 dropped what we use, and a new PC gets the newest (2026-12-24)
SURE, TOP, IDLE, LONG = .45, 2, 3600, 1500        # 0.45: 52 of 61 picks were useful in our test (random notes: 16 of 60)
FROM = "https://huggingface.co/hotchpotch/bekko-embedding-v1-a25m/resolve/44f0b8af0f487acd0ccf1a7cb7ae7a29a6dfc09c/"
FILES = {"model.onnx": ("onnx/model.onnx", "d676a3d4f769e63de4bf6778068761eced1721f29b1b6909e94b3f9544e2edd3"), "tokenizer.json": ("tokenizer.json", "8bd47075711f75a143d1b78e01a41cc65c1c591b00d3cfeffc23db07adce1392")}
PIPE = (r"\\.\pipe" + "\\" if os.name == "nt" else tempfile.gettempdir() + "/") + "claude-recall-" + hashlib.sha256(str(HOME).lower().encode()).hexdigest()[:12]      # Linux, macOS: a socket file; the key keeps others out


def usable(t): return 25 <= len(t) and not t.startswith(("<", "[SYSTEM", "/", "This session is"))


def key():
    """a random word that only programs of this user can read"""
    f = HOME / "recall.key"
    if not f.exists():
        try: f.touch(exist_ok=False); f.write_bytes(os.urandom(32))
        except FileExistsError: pass
    return f.read_bytes()


def send(what, wait=2.0):
    """the answer, or None when the program is not running, busy or too slow: a message never waits long for it, also not while the program starts"""
    import threading
    got = []
    def talk():
        try:
            with Client(PIPE, authkey=key()) as c:
                c.send(what)
                if c.poll(wait): got.append(c.recv())
        except (OSError, EOFError, ValueError, AuthenticationError): pass
    t = threading.Thread(target=talk, daemon=True); t.start(); t.join(wait)
    return got[0] if got else None


def start():
    """at most once a minute: a program that cannot start must not be started again and again (2026-12-24: it choked the PC)"""
    f = HOME / "recall.started"
    try:
        if not (MODEL / "model.onnx").is_file() or f.exists() and time.time() - f.stat().st_mtime < 60: return
        f.touch()
    except OSError: return
    subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "serve"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True, **({"creationflags": 0x08000200} if os.name == "nt" else {"start_new_session": True}))


def ask(text, session):
    """the text to add to a message, '' when nothing fits"""
    if not (MODEL / "model.onnx").is_file() or len(text) < 25 or text.startswith(("<task-", "<side-", "<ci-", "[SYSTEM", "/")): return ""
    got = send({"ask": text[:LONG], "session": session})
    if got is None:
        start()
        return ""
    if not got: return ""
    return ("OLD NOTES THAT MAY FIT THIS MESSAGE (picked by a small model on this PC; it can be wrong, and they are from the past: check before you rely on them):"
            + "".join(f"\n- {title}: {' '.join(body.split())[:600]}" for title, body in got))


def notes():
    """[(title, text, session)] of every memory file, note and saved fact"""
    out = []
    for f in (CLAUDE / "projects").glob("*/memory/*.md"):
        if f.name != "MEMORY.md": out.append((f"memory file {f.as_posix()}", re.sub(r"(?s)\A---.*?\n---\n", lambda m: " ".join(re.findall(r"(?m)^description: *(.+)$", m[0])) + "\n", f.read_text(encoding="utf-8", errors="replace"))[:LONG], ""))
    if (HOME / "mind.db").is_file():                         # the work packs of every chat: files and notes of one issue, written by the Claude that knew it best
        import sqlite3
        with sqlite3.connect((HOME / "mind.db").as_uri() + "?mode=ro", uri=True) as c: packs = c.execute("SELECT name, items, at, notes FROM packs WHERE notes IS NOT NULL").fetchall()
        c.close()
        for n, items, at, text in packs:
            paths = [re.sub(r":\d+-\d+$", "", i) for i in json.loads(items)]
            if any(os.path.isfile(p) for p in paths): out.append((f"work pack of {time.strftime('%F', time.localtime(at))}, open its files and notes with: python \"{Path(__file__).with_name('mind.py').as_posix()}\" load @{n}", f"{n.replace('-', ' ')}. {text}"[:LONG], ""))
    try:
        sys.path.insert(0, str(PLUS / "logger")); import logger
        got = logger.log_list("2000-01-01..2099-12-31", limit=5000); got = got if isinstance(got, list) else next((v for v in got.values() if isinstance(v, list)), [])
        ids = [r["id"] for r in got if isinstance(r.get("id"), int)]
        for k in range(0, len(ids), 400): out += [(f"note {r['id']} of {str(r['at'])[:10]}", f"{r['title']} {r['body'] or ''}"[:LONG], r["session"] or "") for r in logger.log_read(ids[k:k + 400])]
        out += [(f"saved fact {r['key']}", f"{r['key']} {r['value']}"[:LONG], "") for r in logger.state_get("fact")]
    except ImportError: pass                                 # no logger: the memory files alone
    return out


def serve():
    sys.path.insert(0, str(LIB))
    import numpy as np, onnxruntime as ort
    from tokenizers import Tokenizer
    if os.name != "nt":
        import fcntl; global _one; _one = open(HOME / "recall.lock", "w")      # held as long as this program lives
        try: fcntl.flock(_one, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError: return                                           # another one is at work
        Path(PIPE).unlink(missing_ok=True)                               # left by one that was ended hard
    try: door = Listener(PIPE, authkey=key())
    except OSError: return                                    # one is running already
    import threading
    last = [time.time()]
    mine = Path(__file__); age = mine.stat().st_mtime
    def same():
        try: return mine.stat().st_mtime == age
        except OSError: return False
    def watch():
        while time.time() - last[0] < IDLE and same(): time.sleep(20)          # after an update the next message starts the new version
        os._exit(0)
    threading.Thread(target=watch, daemon=True).start()
    o = ort.SessionOptions(); o.intra_op_num_threads = 2
    net = ort.InferenceSession(str(MODEL / "model.onnx"), o, providers=["CPUExecutionProvider"]); tok = Tokenizer.from_file(str(MODEL / "tokenizer.json")); tok.enable_truncation(384)
    def vec(t):
        ids = np.array([tok.encode(t).ids], np.int64); r = net.run(None, {"input_ids": ids, "attention_mask": np.ones_like(ids)})[0][0].mean(0); return (r / np.linalg.norm(r)).astype(np.float32)
    store = HOME / "recall.npz"; name = lambda t: hashlib.sha256(t.encode()).hexdigest()[:24]; have = {}
    try:
        with np.load(store) as z: have = dict(zip(z["k"].tolist(), z["v"]))
    except (OSError, ValueError, KeyError): pass
    ready = [[], None]; lock = threading.Lock()
    def learn():
        """reads new and changed notes in the background, again after every five minutes of use"""
        while True:
            if not ready[0] or time.time() - last[0] < 300:
                try:
                    N = notes(); new = 0
                    for _, t, _s in N:
                        if name(t) not in have:
                            with lock: have[name(t)] = vec(t)
                            new += 1
                    if N: ready[:] = [N, np.stack([have[name(t)] for _, t, _s in N])]
                    if new:
                        keep = {name(t) for _, t, _s in N}
                        for k in [k for k in have if k not in keep]: del have[k]
                        tmp = HOME / "recall.tmp.npz"; np.savez(tmp, k=np.array(list(have)), v=np.stack(list(have.values()))); os.replace(tmp, store)
                except Exception as x: open(HOME / "mind.log", "a", encoding="utf-8").write(f"{time.strftime('%F %T')} recall {type(x).__name__}: {x}\n")
            time.sleep(300)
    threading.Thread(target=learn, daemon=True).start()
    told, lines = {}, {}
    while True:
        try:
            with door.accept() as c:
                q = c.recv(); last[0] = time.time()
                if q == "stop": c.send(True); os._exit(0)
                if "of" in q:                                             # which of these lines are nearest in meaning? (live.py: rules for an action); every line is read once and kept
                    with lock:
                        for t in q["of"]:
                            if t not in lines: lines[t] = vec(t)
                        s = np.max(np.stack([lines[t] for t in q["of"]]) @ np.stack([vec(t) for t in q["near"]]).T, axis=1)
                    c.send([int(i) for i in np.argsort(-s)[:q["most"]]]); continue
                N, V = ready
                if V is None: c.send([]); continue           # still reading the notes for the first time
                with lock: s = V @ vec(q["ask"])
                seen, out = told.setdefault(q["session"], set()), []
                for i in np.argsort(-s)[:30]:
                    title, text, who = N[i]
                    if s[i] < SURE or len(out) == TOP: break
                    if title in seen or (who and str(q["session"]).startswith(who[:8])): continue      # shown before, or this chat wrote it
                    seen.add(title); out.append((title, text))
                c.send(out)
        except (BrokenPipeError, ConnectionResetError, EOFError): pass          # the message went on without us: it waits 2 seconds at most
        except Exception as x: open(HOME / "mind.log", "a", encoding="utf-8").write(f"{time.strftime('%F %T')} recall {type(x).__name__}: {x}\n")


def alone(name, most=1800):
    """only one install at a time: a second one waits here until the first is done, then finds everything there. The lock ends with its program, however that ends"""
    h = open(name, "a+b"); end = time.time() + most
    while True:
        try:
            if os.name == "nt": import msvcrt; h.seek(0); msvcrt.locking(h.fileno(), msvcrt.LK_NBLCK, 1)
            else: import fcntl; fcntl.flock(h, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return h
        except OSError:
            if time.time() > end: h.close(); sys.exit("Another install of this part has been running for half an hour. Try again later.")
            time.sleep(1)


def install():
    import urllib.request; lock = alone(HOME / "install.lock")
    if not LIB.is_dir():
        part = LIB.with_name("lib.part"); __import__("shutil").rmtree(part, ignore_errors=True)
        for want in (["numpy<3", "onnxruntime<2"], ["--no-deps", "tokenizers<1"]):
            r = subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--disable-pip-version-check", "--target", str(part), *want], capture_output=True, text=True, stdin=-3, creationflags=0x08000000 * (os.name == "nt") if os.name == "nt" else 0)
            if r.returncode: sys.exit(f"The helper libraries could not be fetched ({' '.join(want)}): {r.stderr.strip()[-300:]}")
        os.replace(part, LIB)
    MODEL.mkdir(parents=True, exist_ok=True)
    for n, (path, want) in FILES.items():
        f, t = MODEL / n, MODEL / (n + ".part"); good = lambda p: p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest() == want
        if good(f): continue
        print(f"Getting {n}")
        for turn in range(5):                                               # a broken line: once more
            try: urllib.request.urlretrieve(FROM + path, t); break
            except OSError as e:
                if turn == 4: t.unlink(missing_ok=True); sys.exit(f"{n} could not be downloaded ({e}). Run this again later.")
                time.sleep(5 * turn + 1)
        if not good(t): t.unlink(); sys.exit(f"{n} is not the file we tested. Nothing was turned on.")
        os.replace(t, f)
    (HOME / "recall.no").unlink(missing_ok=True); lock.close(); print("Ready. The first reading of your notes takes a minute or two in the background.")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["serve"]:
        try: serve()
        except Exception as x: open(HOME / "mind.log", "a", encoding="utf-8").write(f"{time.strftime('%F %T')} recall did not start, {type(x).__name__}: {x}\n"); raise      # nobody sees its window
    elif a == ["install"]:
        try: install()
        except (Exception, SystemExit) as x:                                 # often in the background, where nobody sees it
            if not isinstance(x, SystemExit) or x.code: open(HOME / "mind.log", "a", encoding="utf-8").write(f"{time.strftime('%F %T')} the old notes could not be set up: {x}\n")
            raise
    elif a == ["later"]:                                                  # the installer: in the background, unless you switched it off
        if not (HOME / "recall.no").exists(): __import__("subprocess").Popen([sys.executable, __file__, "install"], creationflags=0x08004000 if os.name == "nt" else 0, stdin=-3, stdout=-3, stderr=-3)
    elif a == ["off"]: send("stop"); __import__("shutil").rmtree(MODEL, ignore_errors=True); __import__("shutil").rmtree(LIB, ignore_errors=True); (HOME / "recall.no").write_text(""); print("Old notes no longer come by themselves, also after an update. On again: recall.py install")
    elif a == ["stop"]: print("stopped" if send("stop") else "it was not running")
    elif a[:1] == ["ask"] and len(a) == 2: print(ask(a[1], "by-hand") or "(nothing, or still starting)")
    else: print(__doc__)
