"""Tell a Claude session whenever ANY account's usage limit resets (owner 2026-12-18), whichever account is signed in.
Reads usage.json (kept fresh by the account switcher) every 2 min; a drop of 30+ points on an account = a reset.
The session to tell is read each round from main_session.txt, written by the prompt hook (hooks/prompt_memory.py),
which also restarts this watcher when it is not running, so it survives restarts and new sessions."""
import datetime, json, os, subprocess, sys, time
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
                subprocess.run([sys.executable, os.path.expanduser("~/.claude/logger/logger.py"), "write", msg], capture_output=True, timeout=30)
            last[k] = p
            # an account not signed in is never re-measured (switcher reads only the signed-in one): when its reset time
            # passes after it was last seen, it has reset; say so and mark it (owner 2026-12-18: Quantum looked stuck at 100%)
            try:
                seen = datetime.datetime.fromisoformat(v["seen"])
                at = datetime.datetime.combine(seen.date(), datetime.datetime.strptime(v["resets"], "%I:%M %p").time())
                if at <= seen: at += datetime.timedelta(days=1)
            except Exception:
                continue
            if p > 0 and datetime.datetime.now() >= at:
                msg = f"Usage reset: the {k} account's limit reset at {v['resets']} (time passed; not signed in, so not measured). Continue the work where you left off."
                print(time.strftime("%H:%M"), msg, flush=True)
                pass  # no headless resume: it spent usage (owner 2026-12-18) #, capture_output=True, timeout=60)
                subprocess.run([sys.executable, os.path.expanduser("~/.claude/logger/logger.py"), "write", msg], capture_output=True, timeout=30)
                u2 = json.load(open(U, encoding="utf-8")); u2[k].update(percent=0, assumed=f"reset at {v['resets']}, not measured")
                json.dump(u2, open(U, "w", encoding="utf-8")); last[k] = 0
    except Exception as e:
        print("read failed:", e, flush=True)
    time.sleep(120)
