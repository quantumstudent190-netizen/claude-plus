"""UserPromptSubmit hook: with every prompt of the owner, a short reminder to keep the supreme memory (logger state)
current, and what it holds now (live schedules, jobs, accounts), so both Claude accounts work from the same list."""
import json, os, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _backup_notebook(db, keep=7):
    """Once a day (2026-12-21): a safe copy of the notebook in backups/ beside it, checked before older copies go; newest `keep` stay."""
    import glob, sqlite3
    d = os.path.join(os.path.dirname(str(db)), "backups"); os.makedirs(d, exist_ok=True)
    a, b = sqlite3.connect(str(db)), sqlite3.connect(os.path.join(d, f"notebook-{time.strftime('%Y%m%d')}.db"))
    try:
        a.backup(b)
        if b.execute("PRAGMA integrity_check").fetchone()[0] != "ok": raise RuntimeError("the copy is damaged")
    finally:
        a.close(); b.close()
    for old in sorted(glob.glob(os.path.join(d, "notebook-*.db")))[:-keep]: os.remove(old)


sys.path.insert(0, os.path.join(ROOT, "logger"))
try:   # owner's order 2026-12-16: every request goes on the to-do list; keep_going checks that one was written since
    _ev = json.load(sys.stdin)
    _sid = str(_ev.get("session_id", ""))[:12]
    _p = str(_ev.get("prompt", ""))
    _auto = "<task-notification>" in _p or "SYSTEM NOTIFICATION - NOT USER INPUT" in _p   # (a job/monitor event, not the owner)
    if _sid and not _auto:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), f"prompt-{_sid}"), "w") as _f: _f.write(str(time.time()))
    if not _auto: print("CHECK: new goals/tasks -> logger todo; facts -> memory/state.")
except Exception:
    pass
try:
    import logger
    now = logger.account()   # owner's order 2026-12-16: the account in use, by his name for it, with every prompt
    _ms = globals().get("_sid") or ""      # one mark per session, or two sessions on different accounts keep saying the account changed
    mark = os.path.join(os.path.dirname(os.path.abspath(__file__)), f"last-account-{_ms}" if _ms else "last-account")
    before = open(mark, encoding="utf-8").read().strip() if os.path.exists(mark) else now
    if now and before != now:
        print(f"ACCOUNT CHANGED: {logger.account_name(before)} -> {logger.account_name(now)}. Run the /switch skill now "
              "(Skill tool, skill 'switch'), before anything else; messages from before the switch may be hidden.")
        logger.log_write(f"account changed: {logger.account_name(before)} -> {logger.account_name(now)}", tags="account")
    if now:
        with open(mark, "w", encoding="utf-8") as f: f.write(now)
except Exception as e:
    print(f"MEMORY CHECK: update memory, schedules and logger state (logger unreadable: {type(e).__name__})")


try:   # an owner prompt on this account: it works again, so its usage-limit mark is cleared (logger/accounts.py)
    import os as _o, sys as _s
    _s.path.insert(0, os.path.join(ROOT, "logger")); import accounts as _a; _a.working()
except Exception:
    pass

try:   # timers (logger timers.py): due ones and the next few, so Claude sees them with every owner prompt
    import timers as _tm
    for _x in _tm.due(str(_ev.get("session_id")), alarms=True) if _sid else []: print(f"ALARM {_x['id']} (due {_x['due']}): {_x['message']}")      # without the tray program an alarm comes here
    from datetime import datetime as _dt
    _all = [t for t in _tm.all_timers() if not t.get("alarm")]
    if _all:
        _now = _dt.now()
        from datetime import timedelta as _td
        def _last(t):   # latest firing at or before now (a repeating timer's stored time can be days old)
            at = _dt.fromisoformat(t['at'])
            while t['repeat'] and at <= _now:
                n = _tm._next(t, at)
                if n is None or n > _now: break
                at = n
            return at
        _due = [t for t in _all if _td(0) <= _now - _last(t) < _td(hours=6)]   # due now, not a stale one
        if _due: print("DUE TIMERS: " + "; ".join(f"{t['id']}: {t['message'][:120]}" for t in _due))
except Exception as e:
    print(f"TIMERS unreadable: {type(e).__name__}")

try:   # enforced context (logger kind=context, defaults ship ready-made): printed with every owner prompt
    import logger as _lg
    _hd = os.path.dirname(os.path.abspath(__file__)); _ct, _cm = os.path.join(_hd, "card.txt"), os.path.join(_hd, f"card-{_sid}")   # card.txt: your own short rules, optional
    if not _auto and os.path.exists(_ct) and not (_sid and os.path.exists(_cm) and time.time() - os.path.getmtime(_cm) < 600):   # the same card twice within 10 minutes says nothing new
        print(open(_ct, encoding="utf-8").read().strip())
        if _sid: open(_cm, "w").close()
except Exception as e:
    print(f"ENFORCED CONTEXT unreadable: {type(e).__name__}")

try:   # live usage per account (claude-account-switcher reads Claude's own Usage label), one line
    _u = json.load(open(os.path.expanduser("~/.claude/claude-switch/usage.json"), encoding="utf-8"))
    _w = os.path.expanduser("~/.claude/claude-switch/waiting.json")
    import usage_view as _uv   # owner 2026-12-20: per account, per meter (5-hour / weekly), full dates, signed-in account named
    try:
        sys.path.insert(0, os.path.expandvars(r"%LOCALAPPDATA%\claude-account-switcher\app")); import switch as _sw; _cur = _sw.state().get("current")
    except Exception: _cur = None
    _lines, _warn = _uv.report(_u, _cur)
    try:   # gain or loss against the plan, and which helpers fit now (Claude+ helper pace, when it is on)
        sys.path.insert(0, os.path.expandvars(r"%LOCALAPPDATA%\claude-account-switcher\app")); import pace as _pc
        if _pc.settings()["on"]: _lines.append(_pc.line(chat=_sid))
    except Exception: pass
    print("\n".join(_lines) + ("\n  WAITING: " + open(_w).read() if os.path.exists(_w) else ""))
    # owner 2026-12-18: >=90% on an account = warning (logged once a day per account); all >=90% = finish schedules due
    # before the resets; near 22:00 with every account used up = prepare and shut the PC down like the daily 22:00 timer
    import datetime as _dt, subprocess as _sp
    # owner 2026-12-18: the reset watcher follows the session the owner is typing in, and is restarted if it died
    _sid = (_ev or {}).get("session_id") if "_ev" in globals() else None
    if _sid and not str(_sid).startswith("t"):
        open(os.path.expanduser("~/.claude/claude-switch/main_session.txt"), "w").write(_sid)
    _jp = os.path.join(ROOT, "jobs/jobs.py")
    if _sp.run(["python", _jp, "done", "reset-watch"], capture_output=True, timeout=20).returncode == 0 or \
       "reset-watch" not in open(os.path.join(ROOT, "jobs/registry.json"), encoding="utf-8").read():
        _sp.run(["python", _jp, "forget", "reset-watch"], capture_output=True, timeout=20)
        import sqlite3 as _sq   # jobs need an open goal: use the newest open one (never a fixed number that later closes)
        _og = [r[0] for r in _sq.connect(os.path.join(ROOT, "logger/logger.db")).execute("SELECT id FROM goals WHERE done IS NULL")]
        if _og:
            _sp.run(["python", _jp, "run", "reset-watch", "--goal", str(max(_og)), "--", "python", "-u",
                     os.path.expanduser("~/.claude/claude-switch/reset_watch.py")], capture_output=True, timeout=30)
    # owner 2026-12-19: MEMORY UPDATER once a day (folds old days, flags stale facts in prompts/memory), detached
    _mu = os.path.join(ROOT, f"hooks/memupdate-{time.strftime('%Y%m%d')}")
    if not os.path.exists(_mu):
        open(_mu, "w").close()
        try: _backup_notebook(logger.DB)
        except Exception as e: print(f"NOTEBOOK BACKUP FAILED: {type(e).__name__}: {e}")
        _sp.Popen(["python", "-u", os.path.join(ROOT, "logger/logger.py"), "memory-update"],   # no goal tie: runs every day forever
                  stdout=open(os.path.join(ROOT, "logger/memory_update.log"), "a"), stderr=_sp.STDOUT,
                  stdin=_sp.DEVNULL, creationflags=0x08000000 | 0x00000200)
    # owner 2026-12-19/20: each meter on its own; a meter whose reset passed counts as 0; warnings name account + meter + date
    _now = _dt.datetime.now(); _hi = sorted({a for a, *_ in _warn})
    _top = lambda v: max([_uv.state(e, _now)[0] for k, _n in _uv.METERS if (e := _uv.meter(v, k))] or [0])   # worst meter now
    for k in _hi:
        _m = os.path.join(ROOT, f"hooks/usage90-{k}-{_now:%Y%m%d}")
        if not os.path.exists(_m):
            open(_m, "w").close()
            _sp.run(["python", os.path.join(ROOT, "logger/logger.py"), "write",
                     "USAGE WARNING: " + "; ".join(f"{a} {m}: {w}" for a, m, _, w in _warn if a == k)], capture_output=True, timeout=20)
    if _warn:
        print("USAGE WARNING (90%+): " + "; ".join(f"{a} ({'signed in' if a == _cur else 'not signed in'}) {m} meter: {w}" for a, m, _, w in _warn)
              + (". ALL accounts 90%+: before the limit, run every schedule due before the resets (logger.py states schedule), save todos/state."
                 if len(_hi) == len(_u) else ""))
    # owner 2026-12-19: at 90%+ on the signed-in account, switch to a fresh one and resume by yourself, never ask
    try:
        _me = [r["value"].split()[0] for r in logger.state_get("accountname") if r["key"].lower() == os.environ.get("CLAUDE_CODE_USER_EMAIL", "").lower()]   # names from the logger, no emails in code
        _free = [k for k, v in _u.items() if _top(v) < 90 and k not in _me]
        if _me and _u.get(_me[0]) and _top(_u[_me[0]]) >= 90 and _free:
            print(f"AUTO-SWITCH NOW: {_me[0]} is at 90%+. Save todos/state in the logger, then run detached: python "
                  + os.path.expandvars("%LOCALAPPDATA%/claude-account-switcher/app/switch.py") + f" switch {_free[0]} --resume-latest")
    except Exception:
        pass
    _sd = [r["value"] for r in logger.state_get("fact", "shutdown-at")]   # opt-in: logger.py state fact shutdown-at HH:MM
    _sdt = _dt.datetime.combine(_now.date(), _dt.time(*map(int, _sd[0].split(":")))) if _sd else None
    if _sdt and _u and all(_top(v) >= 99 for v in _u.values()) and _now >= _sdt - _dt.timedelta(minutes=30):
        print("SHUTDOWN TIME: near the shutdown time and no usage left on any account: save logger todos/state and memory, note running jobs "
              "(background jobs elsewhere keep running), then run: shutdown /s /t 60.")
except Exception:
    pass
