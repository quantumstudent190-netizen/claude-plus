"""With each message of yours Claude sees: a changed account, timers that are due, your own rules (card.txt, optional), the usage of each account, and the shutdown time you set.
Once a day it keeps a checked copy of the notebook in logger/backups. Once a day it also keeps Claude+ equal to the branch main of its repository. A PC watchdog that has ended is started again. Each part stands alone: one that fails says so and the others go on."""
import datetime as D, glob, json, os, re, sqlite3, subprocess, sys, time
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


def shutting(now, hour, minute):
    """from half an hour before that time until three hours after it, also over midnight"""
    return (now.hour * 60 + now.minute - (hour * 60 + minute) + 30) % 1440 < 210


def usage(sid, T=None):
    f = os.path.expanduser("~/.claude/claude-switch/usage.json")
    if not os.path.exists(f): return
    with open(f, encoding="utf-8") as h: u = json.load(h)
    import usage_view as V
    try: sys.path.insert(0, places.SWITCHER); import switch; current = switch.state().get("current")
    except Exception: current = None
    out = V.report(u, current, **({"T": T} if T else {})); import logger
    at = [r["value"] for r in logger.state_get("fact", "shutdown-at")]      # only when you set it: logger.py state fact shutdown-at HH:MM
    m = re.fullmatch(r"\s*([01]?\d|2[0-3]):([0-5]\d)\s*", at[0]) if at else None
    if at and not m: out += f"\nThe shutdown time {at[0]!r} is no time of day. Tell the person, and write it anew: logger.py state fact shutdown-at 22:00"
    if m and u and V.full(u) and shutting(D.datetime.now(), int(m[1]), int(m[2])):
        out += "\nSHUTDOWN TIME: it is near and no account has usage left. Save the state in the logger and the running jobs, then run: " + ("shutdown /s /t 60" if os.name == "nt" else "osascript -e 'tell app \"System Events\" to shut down'" if sys.platform == "darwin" else "systemctl poweroff")
    return out


def update(sid):
    """once a day, on its own beside your work: the copy here is made equal to main (setup.py update; off: setup.py autoupdate off)"""
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); f, at = os.path.join(root, "setup.py"), os.path.join(root, "update.log")
    if not os.path.isfile(os.path.join(root, "installed.json")) or os.path.exists(os.path.join(root, "autoupdate-off")) or os.path.exists(at) and time.time() - os.path.getmtime(at) < 86400: return
    with open(at, "w") as log: subprocess.Popen([sys.executable, f, "update", "itself"], cwd=root, stdin=subprocess.DEVNULL, stdout=log, stderr=log, creationflags=0x08000200 if os.name == "nt" else 0, start_new_session=os.name != "nt")      # a console of its own that nobody sees: without any, its PowerShell would open a window


def watchdog(sid):
    """the PC watchdog was on and has ended (whatever ended it): it is started again. Switched off, or never on: nothing"""
    d = os.path.join(ROOT, "watchdog"); f = os.path.join(d, "watchdog.py")
    if os.path.exists(os.path.join(d, "no")): return
    try:
        with open(os.path.join(d, "watchdog.pid")) as h: pid = int(h.read())
    except (OSError, ValueError): return
    import psutil
    try:
        if any("watchdog.py" in a for a in psutil.Process(pid).cmdline()): return
    except psutil.NoSuchProcess: pass
    except psutil.Error: return                                               # it runs, but may not be asked
    w = os.path.join(os.path.dirname(sys.executable), "pythonw.exe"); quiet = dict(cwd=d, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if os.name != "nt": subprocess.Popen([sys.executable, f], start_new_session=True, **quiet); return
    for flags in (0x09000208, 0x08000208):                                     # first out of the group of programs that Claude holds, so it outlives Claude; where Windows refuses that, inside
        try: subprocess.Popen([w if os.path.exists(w) else sys.executable, f], creationflags=flags, **quiet); return
        except PermissionError: pass


def copy(sid): import logger; backup(logger.DB)


def main():
    e = json.load(sys.stdin); sid = str(e.get("session_id") or "")
    if sid: import wakemark; wakemark.wake(sid, "on")                      # a new message: woken after a reset or a switch, until its goals are done
    if not sid or not places.said(e.get("prompt")): return      # a notice of the program, not you
    for part in (account, timers, card, usage, copy, watchdog, update):
        try: text = part(sid)
        except Exception as x: text = f"({part.__name__}: {type(x).__name__}: {x})"
        if text: print(text)


if __name__ == "__main__": sys.stdin.reconfigure(encoding="utf-8", errors="replace"); sys.stdout.reconfigure(encoding="utf-8", errors="replace"); main()
