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


def plain(text, *x):
    for i, v in enumerate(x): text = text.replace("{%d}" % i, str(v))
    return text


def state(e, now, T=plain):
    """(percent now, words): a reset moment that has passed means 0%, even if never re-measured"""
    at, seen = when(e.get("resets_at")), when(e.get("seen"))
    pct = float(e.get("percent") or 0)
    if at and at <= now:
        return 0.0, T("0% (reset passed {0}; not measured since)", f"{at:%Y-%m-%d %H:%M}")
    words = T("{0}% used", f"{pct:g}") + ", " + (T("resets {0}", T(f"{at:%a}") + f" {at:%Y-%m-%d %H:%M}") if at else T("reset time unknown"))
    if e.get("assumed"): words += f" [{e['assumed']}]"
    if seen:
        age = (now - seen).total_seconds() / 3600
        words += " (" + T("read {0}", f"{seen:%Y-%m-%d %H:%M}") + (", " + T("{0} h old", f"{age:.0f}") if age >= 1 else "") + ")"
    return pct, words


def full(u, now=None):
    """no account has room left: on each one some meter stands at 99% or more"""
    now = now or D.datetime.now(); return bool(u) and all(any(state(e, now)[0] >= 99 for k, _ in METERS if (e := meter(v, k))) for v in u.values())


def report(u, current, now=None, T=plain):
    """T: the person asked (/accounts), so it comes in their language; what the prompt hook gives Claude stays English"""
    now = now or D.datetime.now(); lines = [T("USAGE (signed in now: {0})", current or T("unknown"))]
    for acct in sorted(u, key=lambda a: a != current):
        lines.append(f"  {acct}" + (" = " + T("SIGNED IN") if acct == current else ""))
        lines += [f"    {T(name)}: {state(e, now, T)[1] if (e := meter(u[acct], key)) else T('no reading')}" for key, name in METERS]
    return "\n".join(lines)
