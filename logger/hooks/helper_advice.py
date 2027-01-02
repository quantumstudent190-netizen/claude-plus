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
    read = {a: {k: (V.state(e, now)[0], V.when(e.get("resets_at"))) for k, _ in V.METERS if (e := V.meter(v, k))} for a, v in (usage or {}).items()}
    read = {a: m for a, m in read.items() if "hourly" in m}
    if not read: return None
    use = [a for a in read if read[a].get("weekly", (0,))[0] < 99]; out = [a for a in read if a not in use]
    room = sum(max(0.0, 100 - read[a]["hourly"][0]) for a in use)
    ahead = [(read[a]["hourly"][1] - now).total_seconds() / 3600 for a in use if read[a]["hourly"][1] and read[a]["hourly"][1] > now]
    hours = max(0.25, min([5.0] + ahead))
    rate = room / hours      # percent of one 5-hour window that may be spent each hour; 20 = one full account over 5 hours
    size = (rate >= 10) + (rate >= 18) + (rate >= 35)
    words = (f"Suggested by the usage limits: {SIZES[size]}" + (f", {MANY[size]}" if size else "") + ". This looks only at the usage limits, NOT at your task; if the task needs a stronger model, that is your call. "
             f"Accounts counted: {', '.join(f'{a} {read[a][chr(104) + 'ourly'][0]:g}% used' for a in use) or 'none'}" + (f"; left out, week full: {', '.join(out)}" if out else "")
             + f". {room:g}% of room must last {hours:.1f} h ({rate:.0f}% an hour).")
    return size, words


def main(e):
    i = e.get("tool_input") or {}; kind = i.get("subagent_type") or "general-purpose"
    try: got = advise(json.loads((Path.home() / ".claude/claude-switch/usage.json").read_text(encoding="utf-8")), D.datetime.now())
    except (OSError, ValueError, AttributeError, TypeError): return      # no reading: say nothing, hold nothing
    if not got: return
    size, words = got
    asked = RANK.get(str(i.get("model") or "").split("-")[0]) or {"helper": 1, "advisor": 3}.get(kind, 2)
    mark = Path(tempfile.gettempdir()) / ("claude-plus-helper-" + hashlib.sha256(json.dumps([e.get("session_id"), kind, i.get("prompt")]).encode()).hexdigest()[:24])
    try: again = time.time() - mark.stat().st_mtime < 600
    except OSError: again = False
    out = {"hookEventName": "PreToolUse"}
    if asked > size and not again and kind not in NEVER_HELD:
        mark.write_text("")
        out.update(permissionDecision="deny", permissionDecisionReason=words + " This is advice, not a ban: change the call, or send the same call again and it goes through.")
    else: out["additionalContext"] = words
    print(json.dumps({"hookSpecificOutput": out}))
