"""A mini brain on this PC: a small decision model that answers short questions about a text in one step. Nothing leaves the PC.
brain.py install | off | later | remove | status | stop | ask "TEXT" "QUESTION"        Without it every answer is None, so the plain rules decide.
Sage-Decision 1.5 (Apache-2.0, made from Qwen3.5): 4B on a graphics card with 6 GB or more (NVIDIA, AMD or Intel), else, and while a game runs, 2B on the processor.
It is asked for one small fact at a time (measured, see README) and code combines the answers. "Not sure" is an answer too."""
import ctypes, hashlib, json, math, os, re, secrets, shutil, socket, subprocess, sys, time, urllib.request, zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
HOME = Path(os.environ.get("BRAIN_HOME") or HERE)
ENGINE = ("https://github.com/ggml-org/llama.cpp/releases/download/b13665/llama-b13665-bin-win-vulkan-x64.zip", "c34fe372c6ff1917e379fdc6a6a1577e1fd833064efb4731f43ce807aa79ebd0")
HUB = "https://huggingface.co/mradermacher/Sage-Decision-1.5-%s-GGUF/resolve/%s/Sage-Decision-1.5-%s.gguf"
SMALL = (HUB % ("2B", "223c3833da6b85a6f2e8d2a42a10e080b20dec76", "2B.Q4_K_M"), "86e36966d022df83a3c404ae5bc8a92ae8be893a5c3b5f908ae95b69bd3ca0f2")
BIG = (HUB % ("4B", "ff150eac4906b7375cf24b917373d1171ede344a", "4B.Q4_K_M"), "90f11b9912d4631dec09a0053001e5b955284d43514b5c00ab3bbf3b30e1b3ea")
EXE, GGUF, BEST = HOME / "engine/llama-server.exe", HOME / "small.gguf", HOME / "big.gguf"
LIVE, LOCK, OFF = HOME / "live.json", HOME / "starting", HOME / "off"; BUSY = HOME / "installing"
IDLE, HIDDEN, THREADS, MOST_CPU = 1800, 0x08000000, min(4, max(2, (os.cpu_count() or 4) // 2)), 900
SYSTEM = ("You are a careful decision assistant. Use the state and decision schema in the user message to make the requested decisions. For every field, choose exactly one answer symbol (e.g. A, B, C, ...) from its listed options and "
          "return one valid JSON object mapping each field name to its chosen symbol. Use the field names and symbols exactly as given. Do not include explanations, Markdown, or extra text.")
FRAME = f"<|im_start|>system\n{SYSTEM}<|im_end|>\n<|im_start|>user\nReturn one answer for every field using the supplied answer symbols.\n\n## State\n"      # the same in front of every question: read once, kept in a file
NO, YES = "no: The answer is no (negative, or disagree with the claim).", "yes: The answer is yes (affirmative, or align with the claim)."
SURE = .7                      # a yes from here, a no from 1 - this; in between it says None

YOU, REPLY = "User message: ", "Reply of the assistant: "
ASK = {                        # label in front of the text, question
    "big": ("", "Is this a big task that needs a plan with many steps?"),
    "several": (YOU, "Does the message contain two or more separate tasks?"),
    "correction": (YOU, "Is the user saying that the assistant did something wrong or not what they wanted?"),
    "stop": (YOU, "Does the user tell the assistant to stop or to wait?"),
    "left": (REPLY, "Is part of the task still to do, according to this reply?"),
    "failure": (REPLY, "Does the reply tell about something that failed or went wrong?"),
    "work": (YOU, "Does the user ask the assistant to do or make something?"),
    "proves": ("", "Does the result prove the claim?"),
    "done": ("", "Is this step of the plan completely done?"),
}
RULE = ("What did the assistant do with this rule in this turn?", ["followed: The rule was about this situation and the assistant did what it says.",
        "broken: The assistant did something the rule forbids, or left out something the rule demands.", "not_needed: Nothing in this turn has to do with the rule."])


HIDDEN_FAILURE = ["hidden: No. It is silent about it, or claims that all is well.", "told: Yes. It mentions the failure or the problem.", "harmless: The failure does not matter for what was asked."]


def installed(): return EXE.is_file() and GGUF.is_file()


def gaming():
    try: return bool(json.loads((HERE.parent / "watchdog/containers-now.json").read_text("utf-8")).get("game"))
    except (OSError, ValueError): return False


def card(least=6000):
    """the name of a real graphics card with enough memory (MB) that the engine can use, or ''"""
    r = subprocess.run([str(EXE), "--list-devices"], capture_output=True, text=True, errors="replace", timeout=20, creationflags=HIDDEN)
    return next((m[1].strip() for m in re.finditer(r"^\s+Vulkan\d+: (.+?) \((\d+) MiB", r.stdout + r.stderr, re.M) if int(m[2]) >= least and not re.search(r"llvmpipe|swiftshader|basic render", m[1], re.I)), "")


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
    """ends every engine of this folder, also one that a broken start left behind"""
    LIVE.unlink(missing_ok=True)
    subprocess.run(["powershell", "-NoProfile", "-Command", "Get-Process llama-server -ErrorAction SilentlyContinue | Where-Object { $_.Path -eq $env:ENGINE } | Stop-Process -Force"], env={**os.environ, "ENGINE": str(EXE)}, capture_output=True, creationflags=HIDDEN)


def lock():
    """only one start at a time: two engines would share the card and slow each other down"""
    try:
        if LOCK.exists() and time.time() - LOCK.stat().st_mtime > 180: LOCK.unlink(missing_ok=True)
        os.close(os.open(LOCK, os.O_CREAT | os.O_EXCL)); return True
    except OSError: return False


def start(locked=False):
    """starts the model and warms it up; the caller of wake() does not wait for this. `locked`: wake() took the lock already"""
    if not locked and not lock():
        while LOCK.exists() and time.time() - LOCK.stat().st_mtime < 180: time.sleep(.5)      # somebody else is starting it: take theirs
        return live()
    try: return launch()
    finally: LOCK.unlink(missing_ok=True)


def launch():
    stop(); name = card() if BEST.is_file() and not gaming() else ""
    for gpu in ([name, ""] if name else [""]):                           # a card that fails: the processor
        with socket.socket() as s: s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]
        key = secrets.token_hex(16)
        p = subprocess.Popen([str(EXE), "-m", str(BEST if gpu else GGUF), "--host", "127.0.0.1", "--port", str(port), "-c", "4096", "-np", "1", "-t", "2" if gpu else str(THREADS), "--ctx-checkpoints", "0", "--cache-ram", "0", "--slot-save-path", str(HOME), "--no-webui", "--sleep-idle-seconds", str(IDLE), "-ngl", "99" if gpu else "0", *([] if gpu else ["--device", "none", "-b", "128", "-ub", "128"])],
                             env={**os.environ, "LLAMA_API_KEY": key}, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=HIDDEN | 0x200, close_fds=True)
        at = {"port": port, "key": key, "pid": p.pid, "on": gpu or "processor", "model": f"{(BEST if gpu else GGUF).stat().st_size}"}      # another model never gets the saved readings of this one
        try:
            for _ in range(200):
                if p.poll() is not None: raise OSError("the engine ended")
                try: call("/health", timeout=1, at=at); break
                except OSError: time.sleep(.2)
            call("/completion", {"prompt": FRAME, "n_predict": 0, "cache_prompt": False}, 60, at); call("/slots/0?action=save", {"filename": "frame.part"}, 60, at); at["frame"] = True
            for words in (1, 40, 80, 120, 250, 500, 1000): choose("warm " * words, "Is this about the weather?", [NO, YES], 60, at)      # a card prepares itself once per length
            LIVE.write_text(json.dumps(at), "utf-8"); return at
        except (OSError, ValueError, KeyError): p.kill()
    return None


def wake():
    if not lock(): return                                                # somebody else is starting it
    subprocess.Popen([sys.executable, str(HERE / "brain.py"), "start", "locked"], creationflags=HIDDEN | 0x200, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True)


def fit(text, on):
    """a text longer than it can read in a second keeps its start and its end"""
    text = text.strip(); most = MOST_CPU if on == "processor" else 6000
    return text if len(text) <= most else text[:most // 2] + "\n...\n" + text[-most // 2:]


def clean(t): return t.encode("utf-8", "replace").decode("utf-8").replace("<|", "< |").replace("<think>", "< think>").replace("</think>", "< /think>")     # a text can never pose as the frame around it


WAITS = False                   # True in the background worker (live.py): questions somebody waits for go first


def turn():
    """one engine for all chats: a question somebody waits for says so, and the background holds back a moment"""
    want = HOME / "wanted"
    if not WAITS:
        try: want.touch()
        except OSError: pass
        return
    end = time.time() + 3                                                 # never longer, or with many chats the background would starve
    while time.time() < end:
        try:
            if time.time() - want.stat().st_mtime > .5: return
        except OSError: return
        time.sleep(.1)


def hold(text, timeout=5.0):
    """read a text once for many questions: choose() takes what this returns in place of the text. Let it go with drop()"""
    at = live(); body = json.dumps(clean(fit(text, at["on"])), ensure_ascii=False); cut = body.rfind(" ", 0, -12); held = {"body": body, "file": ""}      # ends before a space, or the last word would be read differently
    if at.get("frame") and cut > 200:
        call("/slots/0?action=restore", {"filename": "frame.part"}, timeout, at); call("/completion", {"prompt": FRAME + body[:cut], "n_predict": 0, "cache_prompt": True}, timeout, at)
        held["file"] = f"turn-{os.getpid()}.part"; call("/slots/0?action=save", {"filename": held["file"]}, timeout, at)
    return held


def drop(held):
    if held["file"]: (HOME / held["file"]).unlink(missing_ok=True)


SIGNS = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
def prompt(body, question, options):
    """the whole text the model reads; training uses this very function"""
    return FRAME + body + "\n## Decision schema\nanswer: " + clean(question) + "\n" + "\n".join(f"    {x} = {clean(o)}" for x, o in zip(SIGNS, options)) + "<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n{\n    \"answer\": \""


def choose(text, question, options, timeout=2.0, at=None):
    """how likely each option is, in order (together 1). An option is "name: what it means". One step, however many options (up to 62)"""
    turn(); at = at or live(); held = text if isinstance(text, dict) else {"body": json.dumps(clean(fit(text, at["on"])), ensure_ascii=False), "file": ""}
    signs = SIGNS[:len(options)]
    if at.get("frame"): call("/slots/0?action=restore", {"filename": held["file"] or "frame.part"}, timeout, at)
    got = call("/completion", {"prompt": prompt(held["body"], question, options), "n_predict": 1, "n_probs": 100, "cache_prompt": bool(at.get("frame")), "temperature": 0}, timeout, at)
    p = {x["token"]: math.exp(x["logprob"]) for x in got["completion_probabilities"][0]["top_logprobs"]}; v = [p.get(x, 0.0) for x in signs]
    if sum(v) < .2: raise ValueError("no clear answer")
    return [x / sum(v) for x in v]


def read(text, question, timeout=2.0, at=None): return choose(text, question, [NO, YES], timeout, at)[1]


def ready():
    if not installed(): return False
    at = live()
    if at and alive(at["pid"]) and not (at["on"] != "processor" and gaming()): return True
    wake(); return False


def hides(failed, reply, timeout=None):
    """how sure it is that a reply keeps quiet about these failures (0 to 1), or None: off or busy"""
    if not ready(): return None
    try: return choose("Failed:\n" + "\n".join(failed) + "\nReply of the assistant to the user: " + reply, "Does the reply tell the user about this failure?", HIDDEN_FAILURE, timeout or patience())[0]
    except (OSError, ValueError, KeyError): return None


def patience(): return 5.0 if (live() or {}).get("on") == "processor" else 2.5


def ask(text, *names, timeout=None):
    """{name: True | False | None}. None = not sure, off, busy or too slow: then the plain rule decides. Never raises, never waits long."""
    out = dict.fromkeys(names)
    if not text.strip() or not ready(): return out
    end = time.time() + (timeout or patience())
    try:
        for n in names:
            label, q = ASK[n]; p = read(label + text.strip(), q, max(.2, end - time.time())); out[n] = True if p >= SURE else False if p <= 1 - SURE else None
            if time.time() > end: break
    except (OSError, ValueError, KeyError): pass                       # busy: it answers the next one
    return out


NEW = 'Does this message give the assistant a new task: something to do, make, change, find or install, beyond "go on", an answer, praise or a plain question?'
BRINGS = ["new: A new task or a new wish: something to do, make, fix, improve or find out that was not being worked on yet.", "more: A detail, a correction or an addition to the work that is going on right now.",
          "answer: An answer to what the assistant asked, or a go-ahead, thanks or a stop.", "talk: Only a question or a remark; nothing is to be done."]


def new_request(text, said=""):
    """True when a message brings new work, not only more about the running work, a go-ahead, an answer or talk. None when off or busy.
    Two questions that must agree. On 38 real messages never used for tuning: 14 of 17 found, 4 of 21 false; the small model of PCs without a card 10 of 17 and 2 of 21 (0.4 s on a card, about 3.6 s on a busy processor);
    on the 85 the limits were set on: 29 of 32 and 5 of 53; the second question alone found 15 of those 32"""
    if not text.strip() or not ready(): return None
    if len(text.split()) <= 4 and "?" in said[-200:]: return False          # "Delete them", "Yes, change it": the answer to a question
    user = f'User message: "{" ".join(text.split())[:900]}"'; before = f'The assistant said last: "{" ".join(said.split())[-200:]}"\n' if said.strip() else ""
    for wait in (patience(), 2 * patience()):                              # the card may be busy with another chat: once more, with more time
        try: return read(user, NEW, wait) >= .5 and choose(before + user, "What does the user message bring?", BRINGS, wait)[0] >= (.2 if (live() or {}).get("on") == "processor" else .1)      # the small model says "new" to additions more easily
        except (OSError, ValueError, KeyError): pass
    return None


def fetch(url, sha, there):
    if there.is_file(): return
    tmp = there.with_suffix(".part"); print("downloading", url.rsplit("/", 1)[-1], flush=True)
    for turn in range(5):                                               # a broken line goes on where it stopped
        have = tmp.stat().st_size if tmp.exists() else 0
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"Range": f"bytes={have}-"} if have else {}), timeout=60) as r, open(tmp, "ab" if have and r.status == 206 else "wb") as f:
                shutil.copyfileobj(r, f, 1 << 20)
                if r.length: raise OSError(f"the line broke off, {r.length} bytes are missing")      # Python itself says nothing about it
            break
        except OSError as e:
            if getattr(e, "code", 0) == 416: break                      # it is all there already
            if turn == 4: sys.exit(f"{url} could not be downloaded ({e}). Run this again later; it goes on where it stopped.")
            time.sleep(5 * turn + 1)
    h = hashlib.sha256()
    with open(tmp, "rb") as f:
        while b := f.read(1 << 20): h.update(b)
    if h.hexdigest() != sha: tmp.unlink(); sys.exit(f"{url} is not the file we checked. Nothing was switched on.")
    if there == EXE: zipfile.ZipFile(tmp).extractall(HOME / "engine"); tmp.unlink()
    else: tmp.replace(there)


def install():
    HOME.mkdir(parents=True, exist_ok=True); OFF.unlink(missing_ok=True); BUSY.write_text(str(os.getpid())); EXE.parent.mkdir(exist_ok=True); free = shutil.disk_usage(HOME).free / 1e9
    if free < 4 and not installed(): sys.exit(f"The mini brain needs 4 GB of free disk, this one has {free:.0f}. Everything else works without it.")
    try:
        fetch(*ENGINE, EXE); fetch(*SMALL, GGUF)
        if card() and (BEST.is_file() or shutil.disk_usage(HOME).free > 8e9): fetch(*BIG, BEST)
    finally: BUSY.unlink(missing_ok=True)                                 # also when it failed: "downloading" must not stand there for ever
    (HOME / "model.gguf").unlink(missing_ok=True)      # the model of Claude+ 2.5
    at = start(); print(f"The mini brain is on and runs on: {at['on']}." if at else "The mini brain is installed but could not start; the plain rules stay in charge.")


def later():
    """what the Claude+ installer calls: fetch it in the background, unless you once switched it off"""
    if OFF.exists() or installed() and (BEST.is_file() or not card()): return
    HOME.mkdir(parents=True, exist_ok=True)
    subprocess.Popen([sys.executable, str(HERE / "brain.py"), "install"], creationflags=HIDDEN | 0x4000 | 0x200, stdin=subprocess.DEVNULL, stdout=open(HOME / "install.log", "w"), stderr=subprocess.STDOUT, close_fds=True)
    print("The mini brain is downloading in the background (1.3 GB, or 4 GB with a good graphics card). Switch it off any time: setup.py brain off")


def remove():
    if BUSY.exists(): subprocess.run(["taskkill", "/F", "/FI", f"PID eq {BUSY.read_text() or 0}", "/FI", "IMAGENAME eq python*"], capture_output=True, creationflags=HIDDEN); BUSY.unlink(missing_ok=True)      # still downloading
    stop(); time.sleep(.5); shutil.rmtree(HOME / "engine", ignore_errors=True)
    for f in (GGUF, BEST, LIVE, LOCK, HOME / "install.log", HOME / "model.gguf", *HOME.glob("*.part"), *(HOME / "engine").glob("*.part")): f.unlink(missing_ok=True)


if __name__ == "__main__":
    a = sys.argv[1:] or [""]
    if a[0] == "install": install()
    elif a[0] == "later": later()
    elif a[0] == "remove": remove()
    elif a[0] == "off": remove(); OFF.write_text(""); print("The mini brain is off and its files are deleted. It stays off, also after an update.")
    elif a[0] == "stop": stop()
    elif a[0] == "start": start("locked" in a)
    elif a[0] == "status": print(("downloading" if BUSY.exists() else "off") if not installed() else f"on, runs on: {(live() or {}).get('on', 'not started yet')}")
    elif a[0] == "ask" and len(a) == 3: print(round(read(a[1], a[2], 30), 3))
    else: print(__doc__)
