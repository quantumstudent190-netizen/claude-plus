"""Quiet watcher (no window): changes the account at 100%, wakes chats after a reset and delivers timers.
The usage itself comes from Claude Code (usage_feed.py). The accounts pop-up opens from the right-click menu (Accounts...) or the tray icon."""
import json, os, subprocess, sys, time
from pathlib import Path
HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
POSIX = os.name != 'nt'
from usage_store import USAGE
from words import T
STATE = Path.home() / '.claude' / 'claude-switch' / 'state.json'

def blocked_until(entry, full=100, rest=0):
    """None if the account has room now; else when its last full meter frees up (datetime, or datetime.max if unknown).
    Each meter (5-hour, weekly) counts on its own: a passed 5-hour reset never frees an account whose weekly meter is
    full (owner 2026-12-20: never switch to an account whose weekly limit is used up). rest: minutes that must have gone by since its reset."""
    import datetime as D
    if not entry: return None
    meters = [entry[k] for k in ('hourly', 'weekly') if isinstance(entry.get(k), dict)] or [entry]
    now, until = D.datetime.now(), None
    for m in meters:
        if m.get('percent', 0) < full: continue
        try: r = D.datetime.fromisoformat(m['resets_at']) if m.get('resets_at') else None
        except Exception: r = None
        if r: r += D.timedelta(minutes=rest)
        if r and now >= r: continue                      # that meter's reset has passed
        until = max(until or D.datetime.min, r or D.datetime.max)
    return until

REST = 5                                                     # minutes after its reset until the program changes to an account that was full (owner 2026-12-26)
FULL = 95                                                    # so near the limit a chat stops by itself, or is stopped soon
WAIT = STATE.with_name('waiting.json')

def check_wait(current):
    """Called every scan. The account in use was full and its limit has reset: 2 minutes later (owner 2026-12-19) every chat that is marked to be woken goes on,
    in the app. At a true 100% change() looks for a free account first."""
    import switch as S
    try: mine = json.loads(USAGE.read_text('utf-8')).get(current)
    except (OSError, ValueError): mine = None
    if not current or not mine: S.post(); return             # cannot be read right now: decide nothing
    try: w = json.loads(WAIT.read_text('utf-8'))
    except (OSError, ValueError): w = {}
    if not w: S.post()                                       # messages that came while nobody knew how full the account is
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
            f = next(S.projects().glob(f'*/{sid}.jsonl'), None)
            if status == 'busy' and f and time.time() - f.stat().st_mtime < 600 and (S._answer(f) or {}).get('error') != 'rate_limit': return True
        return False
    except Exception: return True

def change(current):
    """At 100% the program alone goes to a saved account that has room, the emptiest one; one that was full only 5 minutes after its reset; no model is asked or told (owner 2026-12-24). No free account: it looks again at
    every scan, however long that takes. The switch closes and opens the app and wakes the marked chats. Off: "autoSwitch": false in state.json, a tick box in the window."""
    import switch as S
    s = S.state()
    if s.get('autoSwitch') is False or time.time() - TRIED[0] < 600: return
    u = json.loads(USAGE.read_text('utf-8')); level = lambda e: max((e[k].get('percent', 0) for k in ('hourly', 'weekly') if isinstance(e.get(k), dict) and blocked_until({'hourly': e[k]}, 0)), default=0)
    can = [a for a in S.accounts() if a != current and a not in s.get('ended', []) and u.get(a) and blocked_until(u[a], FULL, REST) is None]
    if not can or answering(): return
    to = min(can, key=lambda a: level(u[a])); TRIED[0] = time.time()
    try: S.run_checks('switch', to); S.detach(['switch', to])
    except (S.Fail, OSError) as e: sys.stderr.write(f'switch at 100%: {e!r}\n')

def account():
    import switch as S
    try: S.heal(); return S.state()['current']                # the real sign-in, not only what the last switch wrote down
    except (OSError, ValueError, S.Fail): return None

def ring():
    """timers whose time has come wake their chat; a chat that is busy gets its message when it is done"""
    root = next((r for r in (Path.home() / '.claude-plus/logger', Path.home() / '.claude/logger') if (r / 'timers.py').is_file()), None)
    if not root: return
    if str(root) not in sys.path: sys.path.append(str(root))
    import timers, switch as S
    now = time.strftime('%Y-%m-%dT%H:%M:%S'); waiting = {'' if timers.unowned(x['session']) else x['session'] for x in timers.list_timers() if x['at'] <= now}
    if not waiting: return
    busy, shut = {sid for sid, status, _ in S.live_sessions() if status == 'busy'}, S.chats()
    if '' in waiting:                                                         # set by hand in a terminal: the chat used last gets it
        at = lambda sid: max((f.stat().st_mtime for f in S.projects().glob(f'*/{sid}.jsonl')), default=0)
        waiting = waiting - {''} | set(sorted((sid for sid, away in shut.items() if not away and at(sid)), key=at)[-1:])
    for sid in waiting - busy:
        info = S.session_info(sid)
        if not info or shut.get(sid): continue                            # that chat is gone or archived: the timer stays in the list, and rings when it is back
        for x in timers.due(sid): S.resume(info, f"TIMER {x['id']} ({x['repeat']}, due {x['due']}): {x['message']}", own=True)

def watch_posix():
    """Linux and macOS: the live figures come from the usage feed, so there is no window to read; messages are shown by the system"""
    import fcntl, switch as S
    S.HOME.mkdir(parents=True, exist_ok=True); one = open(S.HOME / 'watcher.lock', 'w')
    try: fcntl.flock(one, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError: return                                               # one is at work already
    note = S.HOME / 'notice.txt'
    while True:
        for what, f in (('wait', lambda: check_wait(account())), ('timer', ring)):
            try: f()
            except Exception as e: sys.stderr.write(f'{what}: {e!r}\n')
        for _ in range(5):
            try:
                if note.exists():
                    fresh = time.time() - note.stat().st_mtime < 120; t = note.read_text('utf-8'); note.unlink()
                    if fresh: subprocess.Popen(['osascript', '-e', 'on run a', '-e', 'display notification (item 1 of a) with title (item 2 of a)', '-e', 'end run', t, T('Claude accounts')] if S.MAC else ['notify-send', T('Claude accounts'), t], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except OSError: pass
            time.sleep(1)

def watch():
    if POSIX: return watch_posix()
    last = None
    while True:
        for what, f in (('wait', lambda: check_wait(account())), ('timer', ring)):      # also while Claude is minimised or closed
            try: f()
            except Exception as e:
                if repr(e) != last: last = repr(e); sys.stderr.write(f'{time.strftime("%Y-%m-%d %H:%M:%S")} {what}: {last}\n')
        time.sleep(5)

if __name__ == '__main__': watch()
