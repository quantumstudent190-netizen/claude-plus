"""Quiet watcher (no window): reads Claude's bar buttons through UI Automation to track usage
and auto-switch accounts. The accounts pop-up opens from the right-click menu (Accounts...) or the tray icon."""
import ctypes, json, os, subprocess, sys, threading, time
from ctypes import wintypes
from pathlib import Path
HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from claude_look import claude_window
from usage_store import reset_at, USAGE
STATE = Path.home() / '.claude' / 'claude-switch' / 'state.json'

def top_gap(buttons, win):
    """buttons: [(name, l, t, r, b)], win: Claude's (l, t, r, b). The free run in the middle of Claude's top bar,
    between the last button left of the centre and the first right of it, or None when the bar has no room."""
    wl, wt, wr, wb = win; cx = (wl + wr) / 2
    bar = [x for x in buttons if x[2] - wt < 40 and x[4] - wt < 60 and x[4] > x[2]]   # the title bar row only
    if not bar: return None
    from collections import Counter
    t, bot = Counter((x[2], x[4]) for x in bar).most_common(1)[0][0]   # the height most of its buttons share
    left = max([x[3] for x in bar if (x[1] + x[3]) / 2 < cx] or [wl])
    right = min([x[1] for x in bar if (x[1] + x[3]) / 2 >= cx] or [wr])
    return (left + 12, t, right - 12, bot) if right - left > 60 else None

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
    """Claude's own usage label ("Usage: 66% of 5-hour limit, Resets at 4:40 PM") per account; auto switch at 100%."""
    import re
    if not account: return
    lab = next((b[0] for b in buttons if b[0].startswith('Usage:')), None)
    if not lab: return
    m = re.search(r'(\d+)% of ([^,]+?) limit(?:, Resets (?:at )?(.+))?', lab)
    if not m: return
    import usage_store
    all_ = usage_store.save(account, lab, int(m.group(1)), m.group(2), m.group(3))
    if not free(all_.get(account)): auto_switch(account, all_)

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

def free(entry):
    """True if an account's last known usage leaves room now on EVERY meter (under 100%, or its reset has passed)."""
    return blocked_until(entry) is None

FULL = 95
def fresh(account, usage):
    """the saved account to go to: known to be under 95% on every meter, sign-in still good, the emptiest one first; None when there is none"""
    import switch as S
    ended = S.state().get('ended', [])                                   # never to a login page by itself
    def level(e): return max((m.get('percent', 0) for m in [e[k] for k in ('hourly', 'weekly') if isinstance(e.get(k), dict)] or [e] if blocked_until({'hourly': m}, 0)), default=0)
    can = [a for a in S.accounts() if a != account and a not in ended and usage.get(a) and blocked_until(usage[a], FULL) is None]
    return min(can, key=lambda a: level(usage[a]), default=None)

_last_auto = [0.0]
PROJECTS = Path.home() / '.claude' / 'projects'

def busy(quiet=90, stuck=600):
    """True while a chat is really answering; automatic switches wait for that (owner 2026-12-19). A chat that the usage limit stopped
    does not count, whatever notices or background commands still write to it (owner 2026-12-23: "move if the limit runs out and
    everything is stopped"), nor one that calls itself busy without a sign of life for `stuck` seconds."""
    import switch as S
    now = time.time()
    try:
        live = {sid: status for sid, status, _ in S.live_sessions()}
        for f in PROJECTS.glob('*/*.jsonl'):
            age = now - f.stat().st_mtime
            if age > stuck or live.get(f.stem) in ('idle', 'waiting') or age > quiet and live.get(f.stem) != 'busy': continue
            if (S._answer(f) or {}).get('error') != 'rate_limit': return True
        return any(S.helpers_work(sid) for sid in live)      # its chat may be quiet while a helper works
    except Exception: return True                      # cannot tell: do not switch
WAIT = STATE.with_name('waiting.json')

def auto_switch(account, usage):
    """At 100%: switch to an account with room; if none, wait for the first reset (this account or another)."""
    import switch as S, datetime as D
    s = S.state()
    if not s.get('autoSwitch', True) or time.time() - _last_auto[0] < 600 or WAIT.exists(): return
    target = fresh(account, usage)
    if target:
        if busy(): return                               # never switch under a working session: try again next scan
        _last_auto[0] = time.time()
        try: S.run_checks('switch', target); S.detach(['switch', target])
        except Exception as e: sys.stderr.write(f'auto switch: {e!r}\n')
        return
    times = {a: blocked_until(usage.get(a, {})) for a in S.accounts()}
    known = {a: t for a, t in times.items() if t and t.year < 9999}
    first = min(known, key=known.get) if known else None
    at = known[first] if first else D.datetime.now() + D.timedelta(minutes=30)   # unknown: look again in 30 min
    sess = S.latest_session()
    WAIT.write_text(json.dumps({'account': first, 'at': at.isoformat(timespec='seconds'), 'from': account,
                                'session': sess[0] if sess else None}))

def prime(account):
    """The switch at 95% (owner 2026-12-24), called every scan: with a fresh account at hand, say so in the folder "primed". Every chat and helper hears it,
    saves and stops (logger/hooks/primed.py). Once all are quiet, or at 99% whatever still runs: switch, which wakes them. Room again before that: wake them here."""
    import switch as S, shutil
    d = S.HOME / 'primed'; f = d / 'about.json'
    try: u = json.loads(USAGE.read_text('utf-8'))
    except (OSError, ValueError): return
    if not account: return                                               # who is signed in cannot be read right now: decide nothing
    s = S.state(); near = lambda a, full=FULL: blocked_until(u.get(a), full) is not None
    ok = s.get('autoSwitch', True) and near(account, FULL - 5 if f.exists() else FULL)      # once it waits, a reading that wobbles does not cancel it. All accounts full: asked again every scan, so the first one with room is taken
    to = fresh(account, u) if ok else None
    if to:
        if not f.exists():
            if time.time() - _last_auto[0] < 600: return             # a switch has just run or failed
            try: S.run_checks('switch', to)
            except S.Fail: return
        d.mkdir(parents=True, exist_ok=True); tmp = d / 'about.tmp'
        top = max(m.get('percent', 0) for k in ('hourly', 'weekly') if isinstance(m := u[account].get(k), dict)) if any(isinstance(u[account].get(k), dict) for k in ('hourly', 'weekly')) else u[account].get('percent', 0)
        new = not f.exists(); tmp.write_text(json.dumps({'from': account, 'to': to, 'percent': top})); os.replace(tmp, f)      # touched every scan: the sign that somebody will do the switch
        force = near(account, 99)                                        # owner 2026-12-24: at 99% nobody is waited for any more
        if not force and (new or busy()) or time.time() - _last_auto[0] < 600: return
        _last_auto[0] = time.time(); S.detach(['switch', to])
    elif f.exists() and not (S.HOME / 'switching').exists():             # moved by hand, or room again: nobody may wait for a switch that does not come
        seen = {a: [(v.get(k) or {}).get('percent') for k in ('hourly', 'weekly')] for a, v in u.items()}
        print(time.strftime('%Y-%m-%d %H:%M:%S'), 'switch at 95% cancelled: signed in', account, 'usage', seen, 'auto', s.get('autoSwitch', True), 'waiting for a reset', WAIT.exists(), file=sys.stderr)
        for info in S.primed_stopped(): S.resume(info, 'The account switch is not needed any more. Continue the work where you left off.')
        shutil.rmtree(d, ignore_errors=True)

def stopped_sessions(extra=None):
    """Every session to go on after a reset, plus the one the wait was made for."""
    import switch as S
    got = S.stopped_sessions()
    if extra and extra not in {g[0] for g in got} and (i := S.session_info(extra)): got.append(i)
    return got

def check_wait(current):
    """Called every scan. 2 minutes after the awaited reset (owner 2026-12-19), on the signed-in account: resume EVERY
    session a usage limit stopped, and send queued messages. If the reset belongs to another saved account, switch to it
    first (never under a working session): the switch wakes them all once Claude is back."""
    import switch as S, datetime as D
    if not WAIT.exists(): return
    w = json.loads(WAIT.read_text('utf-8'))
    try: mine = json.loads(USAGE.read_text('utf-8')).get(current, {})
    except Exception: mine = {}
    if w.get('account') not in S.accounts(): w['account'] = current              # unknown account: wait on the one in use
    if current and (w.get('switched_to') == current or w.get('from', current) != current): WAIT.unlink(); _last_auto[0] = time.time(); return   # the switch woke them all itself
    if current and mine and free(mine) and not w.get('free_at'):   # the account in use has room again (every meter)
        w['account'], w['free_at'] = current, time.time(); WAIT.write_text(json.dumps(w))
    # 2 min after the reset; or, once room was seen early or a switch was made, 2 min after that moment
    due = (w['free_at'] if w.get('free_at') else D.datetime.fromisoformat(w['at']).timestamp()) + 120
    if time.time() < due: return
    if w.get('account') and w['account'] != current and w.get('tries', 0) < 3:   # 3 failed switches: resume where we are
        if busy(): return                                                # never switch under a working session
        S.detach(['switch', w['account']])                               # the switch itself wakes every session
        w['switched_to'] = w['account']
        w['free_at'], w['tries'] = time.time(), w.get('tries', 0) + 1; WAIT.write_text(json.dumps(w)); return
    WAIT.unlink(); _last_auto[0] = time.time()
    text = 'Claude usage is free again. Continue the work where you left off.'
    for info in stopped_sessions(w.get('session')): S.resume(info, text)
    S.flush_outbox()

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

def watch():
    global _UIA; last = None
    import uiautomation as a
    u = ctypes.windll.user32
    with a.UIAutomationInitializerInThread():
        while True:
            try:
                name = account()
                try: check_wait(name)                 # also while Claude is minimised or closed
                except Exception as e: sys.stderr.write(f'wait: {e!r}\n')
                try: prime(name)
                except Exception as e: sys.stderr.write(f'switch at 95%: {e!r}\n')
                try: ring()
                except Exception as e: sys.stderr.write(f'alarm: {e!r}\n')
                h = claude_window()                       # the bar scan is the costly part: only when Claude is in front
                if h and not u.IsIconic(h) and u.GetForegroundWindow() == h: track_usage(find_buttons(h), name)
            except Exception as e:
                _UIA = None                                   # Windows' screen reader service lost us: connect again next time
                if repr(e) != last: last = repr(e); sys.stderr.write(f'{time.strftime("%Y-%m-%d %H:%M:%S")} watch: {last}\n')
            time.sleep(5)                                 # usage labels change in minutes; the usage-feed plugin covers the rest

if __name__ == '__main__': watch()
