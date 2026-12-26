"""SessionStart and Stop with asyncRewake: listens while a chat is idle, so that a note for it starts it by itself, where you can see it.
The account switcher writes the note (switch.py wake_all) and opens the chat with claude://resume if it is closed. Exit code 2 wakes Claude with the note.
While Claude rests because something runs, it also looks for signs of life of each running thing: new output, a new line in a helper's chat, processor time. None for 5 minutes = Claude is woken and told; still none: again after 10, 20, 40 minutes."""
import ctypes, glob, json, os, re, sqlite3, sys, tempfile, time
STILL, LOOK, WORK = float(os.environ.get("CLAUDEPLUS_STILL") or 300), float(os.environ.get("CLAUDEPLUS_LOOK") or 10), .01      # seconds without a sign; seconds between two looks; processor share that counts as work
DIR = os.path.join(os.environ.get("CLAUDE_SWITCH_HOME") or os.path.join(os.path.expanduser("~"), ".claude", "claude-switch"), "wake")


def runs(pid):
    if os.name != "nt":
        try: os.kill(pid, 0); return True
        except OSError as e: return isinstance(e, PermissionError)
    k = ctypes.windll.kernel32; h = k.OpenProcess(0x100000, False, pid)
    if not h: return False
    on = k.WaitForSingleObject(h, 0) == 258; k.CloseHandle(h); return on


def claude(sid):
    """the process in which the chat is open, 0 if it is closed (the notes Claude Code keeps of its running chats)"""
    for f in glob.glob(os.path.join(os.path.expanduser("~"), ".claude", "sessions", "*.json")):
        try:
            with open(f, encoding="utf-8") as h: d = json.load(h)
            if d.get("sessionId") == sid and runs(int(d["pid"])): return int(d["pid"])
        except (OSError, ValueError, KeyError): continue
    return 0


def heard(sid):
    """all that waits for this chat: messages and timers (SID.*.own, each a file, never too old), then the switcher's "go on" (SID.txt, for a day)"""
    d = os.path.join(glob.escape(DIR), sid)
    return "\n\n".join(x for x in [*(take(f, False) for f in sorted(glob.glob(d + ".*.own"))), take(os.path.join(DIR, sid + ".txt"))] if x)


def take(note, ends=True):
    """the text of the note, once; None if there is none"""
    mine = f"{note}.{os.getpid()}"
    try: os.replace(note, mine)                                           # of two that listen at once, one gets it
    except OSError: return None
    old = ends and time.time() - os.path.getmtime(mine) > 86400
    with open(mine, encoding="utf-8") as f: text = f.read().strip()
    os.remove(mine); return "" if old else text


def outputs(sid, i):
    """the file into which Claude Code lets a task write: tasks/ID.output in its own temporary folder"""
    return [f for d in {tempfile.gettempdir(), os.environ.get("CLAUDE_CODE_TMPDIR") or "/tmp", "/tmp"} for f in glob.glob(os.path.join(glob.escape(d), "claude*", "*", sid, "tasks", glob.escape(i) + ".output"))]


def task(p, files):
    """which of these tasks {its output file: id} a program works for: the first program of a task holds that file open from its start to its end. (Its command line tells nothing: since 2.1.358 the command comes in by another way)"""
    if os.name == "nt":                                                   # there each such question costs a third of a second, so only those are asked that began together with a file
        at = p.create_time(); files = {f: i for f, i in files.items() if abs(os.path.getctime(f) - at) < 30}
    names = {(os.path.basename(os.path.dirname(os.path.dirname(f))), os.path.basename(f)): i for f, i in files.items()}
    for f in p.open_files() if names else []:
        d, n = os.path.split(f.path)
        if os.path.basename(d) == "tasks" and (i := names.get((os.path.basename(os.path.dirname(d)), n))): return i
    return ""


def far(p): return "\\\\?\\" + os.path.abspath(p) if p and os.name == "nt" and not str(p).startswith("\\\\") else p      # Windows hides every file whose path is longer than 259 letters, as those of helpers often are, unless it is asked this way


class Watch:
    """the signs of life of what runs while Claude rests"""
    def __init__(self, sid, e):
        self.sid, self.chat, self.tasks = sid, str(e.get("transcript_path") or ""), [t for t in e.get("background_tasks") or [] if t.get("id")] if e.get("hook_event_name") == "Stop" else []
        self.said = os.path.join(DIR, sid + ".still"); self.told = {}                # {task: [its traces at the last alarm, seconds until the next]}
        try:
            with open(self.said, encoding="utf-8") as f: d = json.load(f)
            self.told = {k: v for k, v in d.items() if k in {t["id"] for t in self.tasks} and isinstance(v[1], (int, float))}
        except (OSError, ValueError, AttributeError, TypeError, IndexError, KeyError): pass
        now = time.time(); self.files, self.cpu, self.used, self.sign, self.whose = {}, {}, {}, {t["id"]: now for t in self.tasks}, {}
        for t in self.tasks: self.files[t["id"]] = self.trace(t)

    def trace(self, t):
        """size and time of what the task writes"""
        i = glob.escape(str(t["id"])); out = outputs(self.sid, str(t["id"]))
        out += glob.glob(os.path.join(glob.escape(far(self.chat).removesuffix(".jsonl")), "subagents", "**", f"agent-{i}.jsonl"), recursive=True); r = []
        for f in sorted(out):
            try: s = os.stat(f); r.append((s.st_size, s.st_mtime))
            except OSError: pass
        return r

    def work(self, pid):
        """the processor seconds each task used, with everything it started; without psutil only the traces count"""
        try: import psutil
        except ImportError: return
        try: kids = psutil.Process(pid).children()
        except psutil.Error: return
        files = {f: t["id"] for t in self.tasks for f in outputs(self.sid, str(t["id"]))}
        for k in kids:
            try:
                one = (k.pid, k.create_time())
                if one not in self.whose: self.whose[one] = task(k, files)           # asked once: it holds that file from its start
                i = self.whose[one]; tree = [k, *k.children(recursive=True)] if i in self.sign else []
            except (psutil.Error, OSError): continue
            for p in tree:
                try: c = p.cpu_times(); now = c.user + c.system; key = (p.pid, p.create_time())
                except (psutil.Error, OSError): continue
                self.used[i] = self.used.get(i, 0) + now - self.cpu.get(key, now)
                self.cpu[key] = now

    def rests(self):
        """the door let the round end because something runs"""
        f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "door.db")
        try:
            c = sqlite3.connect("file:" + f.replace("\\", "/").replace("?", "%3f").replace("#", "%23") + "?mode=ro", uri=True, timeout=4)
            try: v = json.loads(c.execute("SELECT v FROM chat WHERE sid=?", (self.sid,)).fetchone()[0])
            finally: c.close()
        except (sqlite3.Error, TypeError, ValueError): return None
        return v if v.get("rest") else None

    def pause(self, i):
        """5 minutes; the same thing, still without a sign since the last alarm: twice as long each time"""
        was = self.told.get(i); return was[1] if was and [list(x) for x in was[0]] == [list(x) for x in self.files[i]] else STILL

    def look(self, pid):
        """the words for Claude when something shows no sign of life, else nothing"""
        if not self.tasks: return ""
        if pid: self.work(pid)
        now = time.time(); still = []
        for t in self.tasks:
            i = t["id"]; new = self.trace(t)
            if new != self.files[i] or self.used.get(i, 0) >= STILL * WORK: self.files[i], self.used[i], self.sign[i] = new, 0, now; self.told.pop(i, None)
            elif now - self.sign[i] >= self.pause(i): still.append(t)
        if not still: return ""
        v = self.rests()
        if not v: self.tasks = []; return ""                                 # at work again, or not resting: nothing to say
        for t in still: self.told[t["id"]] = [self.files[t["id"]], 2 * self.pause(t["id"])]
        with open(self.said, "w", encoding="utf-8") as f: json.dump(self.told, f)
        return "Something you wait for shows no sign of life for %d minutes or more (no output, no new line, hardly any processor time): " % (STILL // 60) + "; ".join(f"{t['id']} {str(t.get('description') or '')[:80]}" + (f" (goal {g})" if (g := v.get("of", {}).get(t["id"])) else "") for t in still) + ". Look at it now. Hanging, or started only to wait: stop it (TaskStop) and go on with the goal. Really at work somewhere else: do the next piece of the current goal meanwhile; nothing left to do: end your turn with the one word \"waiting\"."


def main():
    e = json.load(sys.stdin); sid = re.sub(r"[^\w-]", "", str(e.get("session_id") or ""))
    if not sid or os.environ.get("CLAUDE_CODE_ENTRYPOINT") == "sdk-cli": return
    os.makedirs(DIR, exist_ok=True); ear = os.path.join(DIR, sid + ".ear"); me = str(os.getpid()); n = 0
    with open(ear, "w") as f: f.write(me)
    pid = 0; watch = Watch(sid, e); next_ = time.time() + LOOK
    while True:
        try:
            with open(ear) as f:
                if f.read() != me: return                                 # a newer listener of this chat has taken over
        except OSError: return
        pid = pid or claude(sid)
        if pid and not runs(pid) or not pid and n >= 15: return           # this Claude is closed: the note is for the next one, never for a listener left over
        text = heard(sid)
        if text: sys.stderr.buffer.write(text.encode("utf-8")); sys.stderr.flush(); sys.exit(2)
        if time.time() >= next_:
            next_ = time.time() + LOOK
            try: text = watch.look(pid)
            except Exception as x: text = ""; print(f"wake: {type(x).__name__}: {x}", file=sys.stderr)      # a fault here never ends the listening
            if text: sys.stderr.buffer.write(text.encode("utf-8")); sys.stderr.flush(); sys.exit(2)
        time.sleep(2); n += 1


if __name__ == "__main__": sys.stdin.reconfigure(encoding="utf-8", errors="replace"); main()      # the commands it looks for may hold any letter
