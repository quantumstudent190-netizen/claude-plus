"""Tell a Claude session whenever ANY account's usage limit resets (owner 2026-12-18), whichever account is signed in.
Reads usage.json (kept fresh by the account switcher) every 2 min; a drop of 30+ points on an account = a reset.
The session to tell is read each round from main_session.txt, written by the prompt hook (hooks/prompt_memory.py),
which also restarts this watcher when it is not running, so it survives restarts and new sessions."""
import datetime, json, os, subprocess, sys, time
sys.path.insert(0, os.path.join(os.environ.get("LOCALAPPDATA", ""), "claude-account-switcher", "app")); import badge   # the installed app holds badge's own helpers
U = os.path.expanduser("~/.claude/claude-switch/usage.json")
SW = os.path.join(os.environ.get("LOCALAPPDATA", ""), "claude-account-switcher", "app", "switch.py")
last = {}
SF = os.path.expanduser("~/.claude/claude-switch/main_session.txt")
while True:
    try:
        sess = open(SF).read().strip()
        u = json.load(open(U, encoding="utf-8"))
        for k, v in u.items():
            p = float(v.get("percent") or 0)
            if k in last and last[k] - p >= 30:
                msg = f"Usage reset: the {k} account went from {last[k]:.0f}% to {p:.0f}% used. Continue the work where you left off."
                print(time.strftime("%H:%M"), msg, flush=True)
                pass  # no headless resume: it spent usage (owner 2026-12-18) #, capture_output=True, timeout=60)
                subprocess.run([sys.executable, os.path.expanduser("~/.claude-plus/logger/logger.py"), "write", msg], capture_output=True, timeout=30)
            last[k] = p
            # an account not signed in is never re-measured: when a meter's reset moment (full date + time, so a reset
            # passed while the PC was off still counts, owner 2026-12-19) is behind us, that meter has reset; mark it 0
            for m in ('hourly', 'weekly'):
                e = v.get(m)
                if not isinstance(e, dict) or not e.get('percent'): continue
                try: at = datetime.datetime.fromisoformat(e['resets_at']) if e.get('resets_at') else badge.reset_at(e)
                except Exception: at = None
                if at is None or datetime.datetime.now() < at: continue
                msg = f"Usage reset: the {k} account's {m} limit reset at {at:%Y-%m-%d %H:%M} (time passed; not measured). Continue the work where you left off."
                print(time.strftime("%H:%M"), msg, flush=True)
                subprocess.run([sys.executable, os.path.expanduser("~/.claude-plus/logger/logger.py"), "write", msg], capture_output=True, timeout=30)
                u2 = json.load(open(U, encoding="utf-8")); u2[k][m].update(percent=0, assumed=f"reset {at:%Y-%m-%d %H:%M}, not measured")
                full = next((u2[k][x] for x in ('weekly', 'hourly') if isinstance(u2[k].get(x), dict) and u2[k][x].get('percent', 0) >= 100), None)
                top = full or u2[k].get('hourly') or u2[k][m]      # the summary is the meter that blocks: a full weekly stays shown
                u2[k].update({x: top.get(x) for x in ('label', 'percent', 'window', 'resets', 'seen', 'resets_at', 'assumed')})
                json.dump(u2, open(U, "w", encoding="utf-8")); last[k] = u2[k]['percent']
    except Exception as e:
        print("read failed:", e, flush=True)
    time.sleep(120)
