"""At every helper start: which size the usage limits allow (none, Haiku, Sonnet, Opus), counted over all your accounts, so work lasts until the next 5-hour reset.
Only the limits are looked at, never the task. A helper bigger than that is held once; the same call again goes through. Called by web_route.py."""
import datetime as D, hashlib, json, os, sys, tempfile, time
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import usage_view as V

SIZES = ("no helper: do it yourself", "Haiku (agent helper, or model haiku)", "Sonnet (agent worker, or model sonnet)", "Opus (model opus)")
MANY = ("", "one", "one or two", "several side by side")
RANK = {"haiku": 1, "sonnet": 2, "opus": 3, "fable": 3}
NEVER_HELD = {"logger-keeper", "web-fetch", "fork"}      # the work cannot go on without the first two; a fork takes no model


def advise(usage, now):
    """(size 0..3, words), or None without any reading. Pool: 5-hour room of the accounts whose week is not full; it has to last to the next 5-hour reset (none open: 5 hours)"""
    read = {}
    for a, v in (usage or {}).items():
        try:
            m = {}
            for k, _ in V.METERS:
                if not (e := V.meter(v, k)): continue
                at, seen = V.when(e.get("resets_at")), V.when(e.get("seen"))
                if k == "hourly" and not at and seen and (now - seen).total_seconds() > 18000: continue      # older than its own window: says nothing
                if e.get("resets_at") and not at: raise ValueError      # old Python cannot read a time with a Z: unreadable there as here
                m[k] = (V.state(e, now)[0], at)
                if at: at > now      # a time with a zone cannot be compared: this account is unreadable
            if "hourly" in m: read[a] = m
        except (TypeError, ValueError, AttributeError): pass      # one broken entry never silences the others
    if not read: return None
    use = [a for a in read if read[a].get("weekly", (0,))[0] < 99]; out = [a for a in read if a not in use]
    room = sum(max(0.0, min(100 - read[a]["hourly"][0], 5 * (100 - read[a].get("weekly", (0,))[0]))) for a in use)      # estimate: 1% of a week is at least 5% of a 5-hour window
    ahead = [(read[a]["hourly"][1] - now).total_seconds() / 3600 for a in use if read[a]["hourly"][1] and read[a]["hourly"][1] > now]
    hours = max(0.25, min([5.0] + ahead))
    rate = room / hours      # percent of one 5-hour window that may be spent each hour; 20 = one full account over 5 hours
    size = min((rate >= 10) + (rate >= 18) + (rate >= 35), (room >= 5) + (room >= 10) + (room >= 25))      # a reset that is near never makes an almost empty pool big
    counted = ', '.join('%s %g%% used' % (a, read[a]['hourly'][0]) for a in use) or 'none'
    words = (f"Suggested by the usage limits: {SIZES[size]}" + (f", {MANY[size]}" if size else "") + ". This looks only at the usage limits, NOT at your task; if the task needs a stronger model, that is your call. "
             f"Accounts counted: {counted}" + (f"; left out, week full: {', '.join(out)}" if out else "")
             + f". {room:g}% of room must last {hours:.1f} h ({rate:.0f}% an hour).")
    return size, words


def model(kind, asked):
    """the model this helper would run on: as asked, else as its own file says, else the usual one"""
    if not asked:
        try: asked = next(l.split(":", 1)[1].strip() for l in (Path.home() / ".claude/agents" / f"{kind}.md").read_text(encoding="utf-8").splitlines() if l.startswith("model:"))
        except (OSError, StopIteration, UnicodeError): asked = {"helper": "haiku", "advisor": "opus"}.get(kind, "sonnet")
    return next((r for n, r in RANK.items() if n in str(asked)), 2)


def main(e):
    i = e.get("tool_input") or {}; kind = i.get("subagent_type") or "general-purpose"
    try: got = advise(json.loads((Path.home() / ".claude/claude-switch/usage.json").read_text(encoding="utf-8")), D.datetime.now())
    except (OSError, ValueError, AttributeError, TypeError): return      # no reading: say nothing, hold nothing
    if not got: return
    size, words = got
    asked = model(kind, i.get("model"))
    mark = Path(tempfile.gettempdir()) / ("claude-plus-helper-" + hashlib.sha256(json.dumps([e.get("session_id"), kind, i.get("prompt"), i.get("model")]).encode()).hexdigest()[:24])
    try: again = time.time() - mark.stat().st_mtime < 600
    except OSError: again = False
    out = {"hookEventName": "PreToolUse"}
    if asked > size and not again and kind not in NEVER_HELD:
        mark.write_text("")
        out.update(permissionDecision="deny", permissionDecisionReason=words + " This is advice, not a ban: change the call, or send the same call again and it goes through.")
    else: out["additionalContext"] = words
    print(json.dumps({"hookSpecificOutput": out}))
