"""Usage report for the prompt hook (owner 2026-12-20): one block per ACCOUNT, one line per METER (5-hour, weekly),
full dates everywhere, the signed-in account named, so a reading of one account is never taken for that of another."""
import datetime as D

METERS = (("hourly", "5-hour"), ("weekly", "weekly"))


def meter(v, key):
    """the reading of one meter, or None (old files kept a 5-hour reading at the top level)"""
    e = v.get(key)
    if isinstance(e, dict): return e
    return v if key == "hourly" and "percent" in v and "hourly" not in v else None


def when(s):
    try: return D.datetime.fromisoformat(str(s))
    except Exception: return None


def state(e, now):
    """(percent now, words): a reset moment that has passed means 0%, even if never re-measured"""
    at, seen = when(e.get("resets_at")), when(e.get("seen"))
    pct = float(e.get("percent") or 0)
    if at and at <= now:
        return 0.0, f"0% (reset passed {at:%Y-%m-%d %H:%M}; not measured since)"
    words = f"{pct:g}% used, resets {at:%a %Y-%m-%d %H:%M}" if at else f"{pct:g}% used, reset time unknown"
    if e.get("assumed"): words += f" [{e['assumed']}]"
    if seen:
        age = (now - seen).total_seconds() / 3600
        words += f" (read {seen:%Y-%m-%d %H:%M}" + (f", {age:.0f} h old" if age >= 1 else "") + ")"
    return pct, words


def report(u, current, now=None):
    """(lines, warnings): warnings = [(account, meter name, percent, words)] for meters at 90%+"""
    now = now or D.datetime.now()
    lines, warn = [f"USAGE (signed in now: {current or 'unknown'})"], []
    for acct in sorted(u, key=lambda a: a != current):
        v = u[acct]
        lines.append(f"  {acct}" + (" = SIGNED IN" if acct == current else " = not signed in"))
        for key, name in METERS:
            e = meter(v, key)
            if not e: lines.append(f"    {name}: no reading"); continue
            pct, words = state(e, now)
            lines.append(f"    {name}: {words}")
            if pct >= 90: warn.append((acct, name, pct, words))
    return lines, warn
