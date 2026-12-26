"""With each message of yours Claude sees: a changed account, timers that are due, your own rules (card.txt, optional), the usage of each account, and the shutdown time you set.
Once a day it keeps a checked copy of the notebook in logger/backups. Once a day it also looks for a new version. Each part stands alone: one that fails says so and the others go on."""
import datetime as D, glob, json, os, sqlite3, subprocess, sys, time
H = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(H); sys.path[:0] = [os.path.join(ROOT, "logger"), H]
import places


def backup(db, keep=7):
    """today's copy, unless it is there already; only a copy that passed its check counts, and only then older ones go"""
    d = os.path.join(os.path.dirname(str(db)), "backups"); to = os.path.join(d, f"notebook-{D.date.today():%Y%m%d}.db")
    if os.path.exists(to) or not os.path.exists(db): return
    os.makedirs(d, exist_ok=True); part = f"{to}.{os.getpid()}.part"; a, b = sqlite3.connect(str(db)), sqlite3.connect(part)
    try: a.backup(b); good = b.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    finally: a.close(); b.close()
    if not good: os.remove(part); raise RuntimeError("the copy is damaged")
    os.replace(part, to)
    for old in sorted(glob.glob(os.path.join(d, "notebook-*.db")))[:-keep]: os.remove(old)


def account(sid):
    import logger
    now, mark = logger.account(), os.path.join(H, f"last-account-{sid[:12]}")
    try:
        with open(mark, encoding="utf-8") as f: was = f.read().strip()
    except OSError: was = now
    if not now: return
    with open(mark, "w", encoding="utf-8") as f: f.write(now)
    if was != now:
        logger.log_write(f"account changed: {logger.account_name(was)} -> {logger.account_name(now)}", tags="account")
        return f"ACCOUNT CHANGED: {logger.account_name(was)} -> {logger.account_name(now)}. Load the skill switch now, before anything else; messages from before the switch may be hidden."


def timers(sid):
    import timers as T; return "\n".join(f"TIMER {x['id']} (due {x['due']}): {x['message']}" for x in T.due(sid))      # without the tray program they come here


def card(sid):
    f = os.path.join(H, "card.txt")
    if os.path.exists(f):
        with open(f, encoding="utf-8") as h: return h.read().strip()


def usage(sid):
    f = os.path.expanduser("~/.claude/claude-switch/usage.json")
    if not os.path.exists(f): return
    with open(f, encoding="utf-8") as h: u = json.load(h)
    import usage_view as V
    try: sys.path.insert(0, places.SWITCHER); import switch; current = switch.state().get("current")
    except Exception: current = None
    out = V.report(u, current); import logger
    at = [r["value"] for r in logger.state_get("fact", "shutdown-at")]      # only when you set it: logger.py state fact shutdown-at HH:MM
    if at and u and V.full(u) and D.datetime.now() >= D.datetime.combine(D.date.today(), D.time(*map(int, at[0].split(":")))) - D.timedelta(minutes=30):
        out += "\nSHUTDOWN TIME: it is near and no account has usage left. Save the state in the logger and the running jobs, then run: " + ("shutdown /s /t 60" if os.name == "nt" else "osascript -e 'tell app \"System Events\" to shut down'" if sys.platform == "darwin" else "systemctl poweroff")
    return out


def update(sid):
    """once a day, on its own beside your work: is there a new version? (setup.py update; off: setup.py autoupdate off)"""
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); f, at = os.path.join(root, "setup.py"), os.path.join(root, "update.log")
    if not os.path.isfile(os.path.join(root, "installed.json")) or os.path.exists(os.path.join(root, "autoupdate-off")) or os.path.exists(at) and time.time() - os.path.getmtime(at) < 86400: return
    with open(at, "w") as log: subprocess.Popen([sys.executable, f, "update", "itself"], cwd=root, stdin=subprocess.DEVNULL, stdout=log, stderr=log, creationflags=0x08000208 if os.name == "nt" else 0, start_new_session=os.name != "nt")


def copy(sid): import logger; backup(logger.DB)


def main():
    e = json.load(sys.stdin); sid = str(e.get("session_id") or ""); import door
    if sid: import wakemark; wakemark.wake(sid, "on")                      # a new message: woken after a reset or a switch, until its goals are done
    if not sid or not door.said(e.get("prompt")): return      # a notice of the program, not you
    for part in (account, timers, card, usage, copy, update):
        try: text = part(sid)
        except Exception as x: text = f"({part.__name__}: {type(x).__name__}: {x})"
        if text: print(text)


if __name__ == "__main__": sys.stdin.reconfigure(encoding="utf-8", errors="replace"); sys.stdout.reconfigure(encoding="utf-8", errors="replace"); main()
