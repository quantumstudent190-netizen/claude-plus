"""The switch at 95%: the account switcher has a fresh account ready and waits until every chat is quiet. Each chat and helper hears it once, saves and stops;
the switcher then changes the account and wakes every chat noted here. The switcher touches about.json at every look: when it is not running, nothing here counts."""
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
    head = f"ACCOUNT SWITCH IS WAITING: {w['from']} is at {w['percent']}% of its limit, the switch to {w['to']} happens by itself once every chat is quiet. Start nothing new. "
    return head + ("You are a helper: finish only the step in your hand, then report what is done, what is not, and the files you touched." if agent else
                   "Save now: a logger note with what is done and the next step, and commit finished work. Tell your running helpers to report back what they have. "
                   f"Then stop with one line for the owner. All your work done? Then run first: python '{os.path.abspath(__file__)}' off, and you are left asleep. Otherwise you are woken after the switch and go on from your note. Jobs of jobs.py keep running. Never start the switch yourself.")


def stops(sid):
    """this chat stops for the switch: it is woken afterwards"""
    return bool(on() and sid) and (mark(sid, "stopped") or True)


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
