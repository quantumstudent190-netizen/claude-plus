"""SessionStart and Stop with asyncRewake: listens while a chat is idle, so that a note for it starts it by itself, where you can see it.
The account switcher writes the note (switch.py wake_all) and opens the chat with claude://resume if it is closed. Exit code 2 wakes Claude with the note."""
import ctypes, glob, json, os, re, sys, time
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


def take(note):
    """the text of the note, once; None if there is none"""
    mine = f"{note}.{os.getpid()}"
    try: os.replace(note, mine)                                           # of two that listen at once, one gets it
    except OSError: return None
    old = time.time() - os.path.getmtime(mine) > 86400
    with open(mine, encoding="utf-8") as f: text = f.read().strip()
    os.remove(mine); return "" if old else text


def main():
    sid = re.sub(r"[^\w-]", "", str(json.load(sys.stdin).get("session_id") or "")); note = os.path.join(DIR, sid + ".txt")
    if not sid or os.environ.get("CLAUDE_CODE_ENTRYPOINT") == "sdk-cli": return
    os.makedirs(DIR, exist_ok=True); ear = os.path.join(DIR, sid + ".ear"); me = str(os.getpid()); n = 0
    with open(ear, "w") as f: f.write(me)
    pid = 0
    while True:
        try:
            with open(ear) as f:
                if f.read() != me: return                                 # a newer listener of this chat has taken over
        except OSError: return
        pid = pid or claude(sid)
        if pid and not runs(pid) or not pid and n >= 15: return           # this Claude is closed: the note is for the next one, never for a listener left over
        text = take(note)
        if text: sys.stderr.buffer.write(text.encode("utf-8")); sys.stderr.flush(); sys.exit(2)
        time.sleep(2); n += 1


if __name__ == "__main__": main()
