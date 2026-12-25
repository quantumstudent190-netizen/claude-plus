"""Quiet watcher (no window): reads Claude's bar buttons through UI Automation to track usage
and auto-switch accounts. The accounts pop-up opens from the right-click menu (Accounts...) or the tray icon."""
import ctypes, json, os, subprocess, sys, threading, time
from ctypes import wintypes
from pathlib import Path
HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
POSIX = os.name != 'nt'
if not POSIX: from claude_look import claude_window
from usage_store import reset_at, USAGE
STATE = Path.home() / '.claude' / 'claude-switch' / 'state.json'

_UIA = None
def uia():
    global _UIA
    if _UIA is None:
        import uiautomation.uiautomation as m
        ui = m._AutomationClient.instance().IUIAutomation
        cr = ui.CreateCacheRequest()
        for pid in (30005, 30001, 30022): cr.AddProperty(pid)        # Name, BoundingRectangle, IsOffscreen
        _UIA = (ui, cr, ui.CreatePropertyCondition(30003, 50000))   # ControlType == Button
    return _UIA

def find_buttons(hwnd):
    """All visible named buttons of the window, in one batched call (~0.1 s)."""
    ui, cr, cond = uia()
    arr = ui.ElementFromHandle(hwnd).FindAllBuildCache(4, cond, cr)   # TreeScope_Descendants
    out = []
    for i in range(arr.Length):
        e = arr.GetElement(i); n = e.CachedName
        if n and not e.CachedIsOffscreen:
            r = e.CachedBoundingRectangle
            if r.right > r.left: out.append((n, r.left, r.top, r.right, r.bottom))
    return out

def track_usage(buttons, account):
    """Claude's own usage label ("Usage: 66% of 5-hour limit, Resets at 4:40 PM") per account."""
    import re
    if not account: return
    lab = next((b[0] for b in buttons if b[0].startswith('Usage:')), None)
    if not lab: return
    m = re.search(r'(\d+)% of ([^,]+?) limit(?:, Resets (?:at )?(.+))?', lab)
    if not m: return
    import usage_store
    usage_store.save(account, lab, int(m.group(1)), m.group(2), m.group(3))

def blocked_until(entry, full=100):
    """None if the account has room now; else when its last full meter frees up (datetime, or datetime.max if unknown).
    Each meter (5-hour, weekly) counts on its own: a passed 5-hour reset never frees an account whose weekly meter is
    full (owner 2026-12-20: never switch to an account whose weekly limit is used up)."""
    import datetime as D
    if not entry: return None
    meters = [entry[k] for k in ('hourly', 'weekly') if isinstance(entry.get(k), dict)] or [entry]
    now, until = D.datetime.now(), None
    for m in meters:
        if m.get('percent', 0) < full: continue
        try: r = D.datetime.fromisoformat(m['resets_at']) if m.get('resets_at') else reset_at(m)
        except Exception: r = None
        if r and now >= r: continue                      # that meter's reset has passed
        until = max(until or D.datetime.min, r or D.datetime.max)
    return until

FULL = 95                                                    # so near the limit a chat stops by itself, or is stopped soon
WAIT = STATE.with_name('waiting.json')

def check_wait(current):
    """Called every scan. The account in use was full and its limit has reset: 2 minutes later (owner 2026-12-19) every chat that is marked to be woken goes on,
    in the app. At a true 100% change() looks for a free account first."""
    import switch as S
    try: mine = json.loads(USAGE.read_text('utf-8')).get(current)
    except (OSError, ValueError): return
    if not current or not mine: return                       # cannot be read right now: decide nothing
    try: w = json.loads(WAIT.read_text('utf-8'))
    except (OSError, ValueError): w = {}
    def put(d): t = WAIT.with_suffix('.tmp'); t.write_text(json.dumps(d)); os.replace(t, WAIT)
    if blocked_until(mine, FULL):
        if w != {'account': current}: put({'account': current})
        if blocked_until(mine): change(current)
    elif not w: return
    elif w.get('account') != current: WAIT.unlink()          # changed by hand meanwhile
    elif blocked_until(mine, 60): return                     # still nearly full: two readings that differ a little (92, 96) are no reset
    elif not w.get('free_at'): put({'account': current, 'free_at': time.time()})
    elif time.time() - w['free_at'] >= 120:
        WAIT.unlink()
        for info in S.marked(): S.resume(info, 'The usage limit of the account has reset. Continue the work where you left off.')
        S.flush_outbox()

TRIED = [0.0]
def answering():
    """a chat or helper is really at work; one that the limit stopped is not. When in doubt: yes"""
    import switch as S
    try:
        for sid, status, _ in S.live_sessions():
            if S.helpers_work(sid): return True
            f = next((Path.home() / '.claude' / 'projects').glob(f'*/{sid}.jsonl'), None)
            if status == 'busy' and f and time.time() - f.stat().st_mtime < 600 and (S._answer(f) or {}).get('error') != 'rate_limit': return True
        return False
    except Exception: return True

def change(current):
    """At 100% the program alone goes to a saved account that has room, the emptiest one; no model is asked or told (owner 2026-12-24). No free account: it looks again at
    every scan, however long that takes. The switch closes and opens the app and wakes the marked chats. Off: "autoSwitch": false in state.json, a tick box in the window."""
    import switch as S
    s = S.state()
    if s.get('autoSwitch') is False or time.time() - TRIED[0] < 600: return
    u = json.loads(USAGE.read_text('utf-8')); level = lambda e: max((e[k].get('percent', 0) for k in ('hourly', 'weekly') if isinstance(e.get(k), dict) and blocked_until({'hourly': e[k]}, 0)), default=0)
    can = [a for a in S.accounts() if a != current and a not in s.get('ended', []) and u.get(a) and blocked_until(u[a], FULL) is None]
    if not can or answering(): return
    to = min(can, key=lambda a: level(u[a])); TRIED[0] = time.time()
    try: S.run_checks('switch', to); S.detach(['switch', to])
    except (S.Fail, OSError) as e: sys.stderr.write(f'switch at 100%: {e!r}\n')

def account():
    import switch as S
    try: S.heal(); return S.state()['current']                # the real sign-in, not only what the last switch wrote down
    except (OSError, ValueError, S.Fail): return None

def ring():
    """alarms whose time has come wake their chat; a chat that is busy gets its alarm when it is done"""
    root = next((r for r in (Path.home() / '.claude-plus/logger', Path.home() / '.claude/logger') if (r / 'timers.py').is_file()), None)
    if not root: return
    if str(root) not in sys.path: sys.path.append(str(root))
    import timers, switch as S
    if not hasattr(timers, 'alarm_set'): return                          # an older notebook
    waiting = {x['session'] for x in timers.due(take=False, alarms=True)}
    if not waiting: return
    busy = {sid for sid, status, _ in S.live_sessions() if status == 'busy'}
    for sid in waiting - busy:
        info = S.session_info(sid)
        if not info: continue                                             # that chat is gone: the alarm stays in the list
        for x in timers.due(sid, alarms=True): S.resume(info, f"ALARM {x['id']} ({x['repeat']}, due {x['due']}): {x['message']}")

def watch_posix():
    """Linux and macOS: the live figures come from the usage feed, so there is no window to read; messages are shown by the system"""
    import fcntl, switch as S
    S.HOME.mkdir(parents=True, exist_ok=True); one = open(S.HOME / 'watcher.lock', 'w')
    try: fcntl.flock(one, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError: return                                               # one is at work already
    note = S.HOME / 'notice.txt'
    while True:
        for what, f in (('wait', lambda: check_wait(account())), ('alarm', ring)):
            try: f()
            except Exception as e: sys.stderr.write(f'{what}: {e!r}\n')
        for _ in range(5):
            try:
                if note.exists():
                    fresh = time.time() - note.stat().st_mtime < 120; t = note.read_text('utf-8'); note.unlink()
                    if fresh: subprocess.Popen(['osascript', '-e', 'on run a', '-e', 'display notification (item 1 of a) with title "Claude accounts"', '-e', 'end run', t] if S.MAC else ['notify-send', 'Claude accounts', t], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except OSError: pass
            time.sleep(1)

def watch():
    if POSIX: return watch_posix()
    global _UIA; last = None
    import uiautomation as a
    u = ctypes.windll.user32
    with a.UIAutomationInitializerInThread():
        while True:
            try:
                name = account()
                try: check_wait(name)                 # also while Claude is minimised or closed
                except Exception as e: sys.stderr.write(f'wait: {e!r}\n')
                try: ring()
                except Exception as e: sys.stderr.write(f'alarm: {e!r}\n')
                h = claude_window()                       # the bar scan is the costly part: only when Claude is in front
                if h and not u.IsIconic(h) and u.GetForegroundWindow() == h: track_usage(find_buttons(h), name)
            except Exception as e:
                _UIA = None                                   # Windows' screen reader service lost us: connect again next time
                if repr(e) != last: last = repr(e); sys.stderr.write(f'{time.strftime("%Y-%m-%d %H:%M:%S")} watch: {last}\n')
            time.sleep(5)                                 # usage labels change in minutes; the usage-feed plugin covers the rest

if __name__ == '__main__': watch()
