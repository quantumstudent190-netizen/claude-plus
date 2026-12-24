"""The switch at 95%: another account is free, the switcher closes and opens the app in about a minute and wakes the chats. Each chat and helper hears it once,
to save a note; nobody is stopped. The switcher touches about.json at every look: when it is not running, nothing here counts."""
import json, os, re, time
DIR = os.path.join(os.environ.get("CLAUDE_SWITCH_HOME") or os.path.join(os.path.expanduser("~"), ".claude", "claude-switch"), "primed")


def on():
    f = os.path.join(DIR, "about.json")
    try:
        if time.time() - os.path.getmtime(f) > 120: return None
        with open(f, encoding="utf-8") as h: return json.load(h)
    except (OSError, ValueError): return None


def mark(key, kind):
    """False if it was there already"""
    try: os.close(os.open(os.path.join(DIR, re.sub(r"[^\w-]", "", key) + "." + kind), os.O_CREAT | os.O_EXCL)); return True
    except OSError: return False


def tell(sid, agent=""):
    """what a chat or helper hears, once; '' when no switch is waiting"""
    w = on()
    if not w or not sid or not mark(agent or sid, "told"): return ""
    return (f"THE ACCOUNT CHANGES SOON: {w['from']} is at {w['percent']}% of its limit and {w['to']} is free. The app closes and opens by itself in about a minute. " +
            ("Write down in one line what is done and what comes next, then go on working." if agent else
             "Save now: a short logger note with what is done and the next step. Then go on working, stop nothing: you are woken in the app and go on from there. Jobs of jobs.py keep running. Never start the switch yourself."))


def wake(sid, word):
    """the wake mark of a chat: "on" from every message on, "off" once it is done. The switcher wakes the chats that are on (never archived ones)"""
    d = os.path.join(os.path.dirname(DIR), "marks"); f = os.path.join(d, re.sub(r"[^\w-]", "", sid) + ".txt")
    try:
        os.makedirs(d, exist_ok=True)
        with open(f, "w", encoding="utf-8") as h: h.write(word)
    except OSError: pass                                                  # no mark: the switcher still sees who works or was stopped by a limit


if __name__ == "__main__":                                                # python primed.py on|off: a chat sets its own mark
    import sys
    sid = os.environ.get("CLAUDE_CODE_SESSION_ID", "")
    if sys.argv[1:] not in (["on"], ["off"]) or not sid: sys.exit("usage, inside a chat: primed.py on|off")
    wake(sid, sys.argv[1]); print("this chat is " + ("woken after a reset or an account switch" if sys.argv[1] == "on" else "not woken any more, until its next message"))
