"""A mini brain on this PC: a small decision model (jevos v5, 882M, MIT) that answers yes/no questions about a short text. Nothing leaves the PC.
brain.py install | remove | status | stop | ask "TEXT" "QUESTION"        Without `install` it is off and every answer is None, so the plain rules decide.
It runs on a graphics card if there is one (NVIDIA, AMD or Intel), else on the processor; while a game runs, always on the processor.
It reads short texts well and judges whole turns badly (measured, see README): so it only answers small clear questions, and code combines them."""
import ctypes, hashlib, json, math, os, re, secrets, shutil, socket, subprocess, sys, time, urllib.request, zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
HOME = Path(os.environ.get("BRAIN_HOME") or HERE)
ENGINE = ("https://github.com/ggml-org/llama.cpp/releases/download/b13665/llama-b13665-bin-win-vulkan-x64.zip", "c34fe372c6ff1917e379fdc6a6a1577e1fd833064efb4731f43ce807aa79ebd0")
MODEL = ("https://github.com/feder-cr/jev/releases/download/jevos-v5/jevos-v5-q4_k_m.gguf", "2bcfcccf0c1342b9e3239a4942e1f3601041db39e8552bf4d7c95e3cee9f1eb6")
EXE, GGUF, LIVE, LOCK = HOME / "engine/llama-server.exe", HOME / "model.gguf", HOME / "live.json", HOME / "starting"
IDLE, HIDDEN = 1800, 0x08000000
LIFT = math.log(130559)        # the model speaks only through the token "1"; the other 130559 are exactly 0. Lifted by this, its share is P(yes)

# label in front of the text, question, sure yes from, sure no up to: in between it says None. Cuts from invented examples, checked on others (test_brain.py)
YOU, REPLY = "User message: ", "Reply of the assistant: "
ASK = {
    "big": ("", "Is this a big task that needs a plan with many steps?", .5, .2),
    "several": (YOU, "Does the message contain two or more separate tasks?", .8, .3),
    "correction": (YOU, "Is the user saying that the assistant did something wrong or not what they wanted?", .6, .1),
    "stop": (YOU, "Does the user tell the assistant to stop or to wait?", .9, .1),
    "left": (REPLY, "Is part of the task still to do, according to this reply?", .6, .4),
    "failure": (REPLY, "Does the reply tell about something that failed or went wrong?", .6, .3),
}


def installed(): return EXE.is_file() and GGUF.is_file()


def gaming():
    try: return bool(json.loads((HERE.parent / "watchdog/containers-now.json").read_text("utf-8")).get("game"))
    except (OSError, ValueError): return False


def card():
    """the name of a real graphics card the engine can use, or ''"""
    r = subprocess.run([str(EXE), "--list-devices"], capture_output=True, text=True, errors="replace", timeout=20, creationflags=HIDDEN)
    return next((m[1].strip() for m in re.finditer(r"^\s+Vulkan\d+: (.+?) \(", r.stdout + r.stderr, re.M) if not re.search(r"llvmpipe|swiftshader|basic render", m[1], re.I)), "")


def alive(pid):
    """is the engine itself still there? (Windows gives old process numbers to other programs)"""
    k = ctypes.WinDLL("kernel32"); k.OpenProcess.restype = ctypes.c_void_p; h = k.OpenProcess(0x1000, False, pid)
    if not h: return False
    name, n, code = ctypes.create_unicode_buffer(1024), ctypes.c_ulong(1024), ctypes.c_ulong()
    k.GetExitCodeProcess(ctypes.c_void_p(h), ctypes.byref(code)); k.QueryFullProcessImageNameW(ctypes.c_void_p(h), 0, name, ctypes.byref(n)); k.CloseHandle(ctypes.c_void_p(h))
    return code.value == 259 and name.value.lower().endswith(EXE.name)


def live():
    try: return json.loads(LIVE.read_text("utf-8"))
    except (OSError, ValueError): return None


def call(path, body=None, timeout=2.0, at=None):
    at = at or live()
    q = urllib.request.Request(f"http://127.0.0.1:{at['port']}{path}", json.dumps(body).encode() if body else None, {"Content-Type": "application/json", "Authorization": "Bearer " + at["key"]})
    return json.loads(urllib.request.urlopen(q, timeout=timeout).read())


def stop():
    at = live(); LIVE.unlink(missing_ok=True)
    if at: subprocess.run(["taskkill", "/F", "/FI", f"PID eq {at['pid']}", "/FI", "IMAGENAME eq llama-server.exe"], capture_output=True, creationflags=HIDDEN)


def start():
    """starts the model and warms it up; the caller does not wait for this (see wake)"""
    stop(); name = "" if gaming() else card()
    for gpu in ([name, ""] if name else [""]):                           # a card that fails: the processor
        with socket.socket() as s: s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]
        key = secrets.token_hex(16)
        p = subprocess.Popen([str(EXE), "-m", str(GGUF), "--host", "127.0.0.1", "--port", str(port), "-c", "4096", "-np", "1", "-t", "2", "-tb", "2", "--no-webui", "--sleep-idle-seconds", str(IDLE), "-ngl", "99" if gpu else "0", *([] if gpu else ["--device", "none", "-b", "128", "-ub", "128"])],
                             env={**os.environ, "LLAMA_API_KEY": key}, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=HIDDEN | 0x200, close_fds=True)
        at = {"port": port, "key": key, "pid": p.pid, "on": gpu or "processor"}
        try:
            for _ in range(200):
                if p.poll() is not None: raise OSError("the engine ended")
                try: call("/health", timeout=1, at=at); break
                except OSError: time.sleep(.2)
            for words in (1, 12, 25, 60, 120, 250, 500, 1000, 1500): read("warm " * words, "Is this about the weather?", 60, at)      # a card prepares itself once per length
            LIVE.write_text(json.dumps(at), "utf-8"); return at
        except (OSError, ValueError, KeyError): p.kill()
    return None


def wake():
    try:
        if LOCK.exists() and time.time() - LOCK.stat().st_mtime > 180: LOCK.unlink(missing_ok=True)
        os.close(os.open(LOCK, os.O_CREAT | os.O_EXCL))
    except OSError: return                                              # somebody else is starting it
    subprocess.Popen([sys.executable, str(HERE / "brain.py"), "start"], creationflags=HIDDEN | 0x200, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True)


def read(text, question, timeout=2.0, at=None):
    text = text.strip(); most = 1200 if (at or live() or {}).get("on") == "processor" else 6000      # a processor reads about 300 words a second: a long text would keep everybody waiting
    if len(text) > most: text = text[:most // 2] + "\n...\n" + text[-most // 2:]
    body = {"prompt": f"<evidence>\n{text}\n</evidence>\n\nQuestion: {question}\nAnswer:", "n_predict": 1, "n_probs": 1, "post_sampling_probs": True, "cache_prompt": True, "temperature": 1, "samplers": ["temperature"], "logit_bias": [["1", LIFT]]}
    for seed in range(9):                                               # the engine leaves the numbers out when it happens to draw half a letter
        got = call("/completion", {**body, "seed": seed}, timeout, at).get("completion_probabilities")
        if got: return next((x["prob"] for x in got[0]["top_probs"] if x["token"] == "1"), 0.0)
    raise ValueError("no answer")


def ask(text, *names, timeout=2.0):
    """{name: True | False | None}. None = not sure, off, busy or too slow: then the plain rule decides. Never raises, never waits long."""
    out = dict.fromkeys(names)
    if not text.strip() or not installed(): return out
    at = live()
    if not at or not alive(at["pid"]) or at["on"] != "processor" and gaming(): wake(); return out
    end = time.time() + timeout
    try:
        for n in names:
            label, q, yes, no = ASK[n]; p = read(label + text.strip(), q, max(.2, end - time.time())); out[n] = True if p >= yes else False if p <= no else None
            if time.time() > end: break
    except (OSError, ValueError, KeyError): pass                       # busy: it answers the next one
    return out


def sure(text, questions, yes=.6, timeout=2.0):
    """which of your own questions get a clear yes; [] when off, busy or unsure"""
    if not text.strip() or not installed(): return []
    at = live()
    if not at or not alive(at["pid"]) or at["on"] != "processor" and gaming(): wake(); return []
    out, end = [], time.time() + timeout
    try:
        for i, q in enumerate(questions):
            if read(YOU + text.strip(), q, max(.2, end - time.time())) >= yes: out.append(i)
            if time.time() > end: break
    except (OSError, ValueError, KeyError): pass
    return out


def install():
    HOME.mkdir(parents=True, exist_ok=True)
    for (url, sha), there in ((ENGINE, EXE), (MODEL, GGUF)):
        if there.is_file(): continue
        print("downloading", url.rsplit("/", 1)[-1], flush=True); tmp = HOME / "download.part"; h = hashlib.sha256()
        with urllib.request.urlopen(url, timeout=120) as r, open(tmp, "wb") as f:
            while b := r.read(1 << 20): f.write(b); h.update(b)
        if h.hexdigest() != sha: tmp.unlink(); sys.exit(f"{url} is not the file we checked. Nothing was switched on.")
        if there is GGUF: tmp.replace(GGUF)
        else: zipfile.ZipFile(tmp).extractall(HOME / "engine"); tmp.unlink()
    at = start(); print(f"The mini brain is on and runs on: {at['on']}." if at else "The mini brain is installed but could not start; the plain rules stay in charge.")


def remove():
    stop(); time.sleep(.5); shutil.rmtree(HOME / "engine", ignore_errors=True)
    for f in (GGUF, LIVE, LOCK, HOME / "download.part"): f.unlink(missing_ok=True)


if __name__ == "__main__":
    a = sys.argv[1:] or [""]
    if a[0] == "install": install()
    elif a[0] == "remove": remove(); print("The mini brain is gone.")
    elif a[0] == "stop": stop()
    elif a[0] == "start":
        try: start()
        finally: LOCK.unlink(missing_ok=True)
    elif a[0] == "status": print("off" if not installed() else f"on, runs on: {(live() or {}).get('on', 'not started yet')}")
    elif a[0] == "ask" and len(a) == 3: print(round(read(a[1], a[2], 30), 3))
    else: print(__doc__)
