"""Timers: a message delivered to Claude at a time (PC clock, local time). Kept in the logger's state (kind "timer"),
so every session and both accounts see them.

  when    "09:00", "7PM", "7:30pm", "2026-12-24 08:00"  -> a clock time (today, or tomorrow if already past)
          "35m", "35 minutes", "2h", "1h30m", "90s"      -> a countdown from now
  repeat  ""            once, then gone
          "yes"         clock time: daily at that time; countdown: a new countdown of the same length each time
          "daily" "weekly" "monthly" "yearly" "weekdays" "weekends"
          "mon,wed,fri" (any day names), "every 2h", "every 3 days", "every 45m", "every 2 weeks"
Alarms (alarm_set) are set by day: a date and a time, or a formula with the five fields of cron, "minute hour day month weekday"
("0 9 * * 1-5" = 9:00 on weekdays, "30 18 1,15 * *" = 18:30 on the 1st and the 15th). An alarm never gets lost: if the PC was off or
Claude was closed, it comes as soon as they are back, once, however many times it was missed.
Delivery: `logger.py timer-watch` (a Claude Monitor) waits for the next due timer of this session (or of none),
prints its message and ends, which wakes Claude; the prompt hook also lists due and next timers. An alarm needs no Monitor: the
Claude+ tray program wakes its chat, and without the tray the chat gets it with the next message."""
import calendar, json, re, time, uuid
from datetime import datetime, timedelta

KIND = "timer"
UNITS = {"s": 1, "sec": 1, "second": 1, "m": 60, "min": 60, "minute": 60, "h": 3600, "hr": 3600, "hour": 3600,
         "d": 86400, "day": 86400, "w": 604800, "week": 604800}
DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


def _span(text):
    """'1h30m' / '35 minutes' / '90s' -> seconds, or None"""
    parts = re.findall(r"(\d+(?:\.\d+)?)\s*([a-z]+)", text.lower())
    if not parts or re.sub(r"[\d.\s]|[a-z]+", "", text.lower()):
        return None
    total = 0.0
    for n, u in parts:
        u = u.rstrip("s") if u not in ("s",) and u.rstrip("s") in UNITS else u
        if u not in UNITS:
            return None
        total += float(n) * UNITS[u]
    return total or None


def _clock(text, now):
    """'09:00' / '7PM' / '7:30 pm' / '2026-12-24 08:00' -> the next such moment (local PC time), or None"""
    t = text.strip().lower()
    try:
        return datetime.fromisoformat(t)
    except ValueError:
        pass
    m = re.fullmatch(r"(\d{1,2})(?::(\d{2}))?\s*(am|pm)?", t)
    if not m or (m.group(2) is None and m.group(3) is None):
        return None
    h, mi, ap = int(m.group(1)), int(m.group(2) or 0), m.group(3)
    if ap:
        if not 1 <= h <= 12: raise ValueError(f"bad hour in {text!r}")
        h = h % 12 + (12 if ap == "pm" else 0)
    if h > 23 or mi > 59: raise ValueError(f"bad time {text!r}")
    at = now.replace(hour=h, minute=mi, second=0, microsecond=0)
    return at if at > now else at + timedelta(days=1)


MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]


def _field(text, low, high, names=()):
    """one field of a formula -> the set of its numbers"""
    out = set()
    for part in text.split(","):
        m = re.fullmatch(r"(\*|[a-z0-9]+)(?:-([a-z0-9]+))?(?:/(\d+))?", part)
        num = lambda x: names.index(x) + 1 if x in names else int(x) if x.isdigit() else -1
        if not m or m[1] == "*" and m[2]: raise ValueError(f"cannot read {part!r} in the formula")
        a = low if m[1] == "*" else num(m[1]); b = high if m[1] == "*" or m[3] and not m[2] else num(m[2]) if m[2] else a; step = int(m[3] or 1)
        if not low <= a <= b <= high or not step: raise ValueError(f"{part!r} is outside {low}-{high} in the formula")
        out |= set(range(a, b + 1, step))
    return out


def _cron(formula, after):
    """the first moment after `after` that fits the formula"""
    f = formula.lower().split()
    if len(f) != 5: raise ValueError(f"a formula has five fields: minute hour day month weekday, like '0 9 * * 1-5' (got {formula!r})")
    mins, hours, dom, mon, dow = _field(f[0], 0, 59), _field(f[1], 0, 23), _field(f[2], 1, 31), _field(f[3], 1, 12, MONTHS), {d % 7 for d in _field(f[4], 0, 7, DAYS)}      # 0 and 7 = Sunday
    day = after.replace(hour=0, minute=0, second=0, microsecond=0)
    for _ in range(366 * 9):                                             # 29 February can be eight years away
        a, b = day.day in dom, day.isoweekday() % 7 in dow
        if day.month in mon and (a and b if f[2].startswith("*") or f[4].startswith("*") else a or b):      # both given: either one fits, as in every cron
            for h in sorted(hours):
                for m in sorted(mins):
                    if (t := day.replace(hour=h, minute=m)) > after: return t
        day += timedelta(days=1)
    raise ValueError(f"the formula {formula!r} never fits a real day")


def _day(text, now):
    """'2026-12-24' / 'today' / 'tomorrow' / 'friday' -> that date"""
    t = text.strip().lower()
    if t in ("today", "tomorrow"): return (now + timedelta(days=t == "tomorrow")).date()
    if t in DAYS or t in [d.lower() for d in calendar.day_name]: return (now + timedelta(days=(DAYS.index(t[:3]) - now.weekday()) % 7 or 7)).date()
    try: return datetime.strptime(t, "%Y-%m-%d").date()
    except ValueError: raise ValueError(f"cannot read the day {text!r}: use 2026-12-24, today, tomorrow or a weekday") from None


def _add_months(at, n):
    y, m = divmod(at.month - 1 + n, 12)
    y, m = at.year + y, m + 1
    return at.replace(year=y, month=m, day=min(at.day, calendar.monthrange(y, m)[1]))


def _next(t, after):
    """the next firing after `after` for a repeating timer t, or None (once)"""
    r, at = t["repeat"], datetime.fromisoformat(t["at"])
    if not r:
        return None
    if r.startswith("cron "): return _cron(r[5:], after)
    if r == "yes":
        r = f"every {t['span']}s" if t.get("span") else "daily"
    while at <= after:
        if r == "daily": at += timedelta(days=1)
        elif r == "weekly": at += timedelta(weeks=1)
        elif r == "monthly": at = _add_months(datetime.fromisoformat(t["first"]), t.setdefault("n", 0) + 1); t["n"] += 1
        elif r == "yearly": at = _add_months(datetime.fromisoformat(t["first"]), 12 * (t.setdefault("n", 0) + 1)); t["n"] += 1
        elif r in ("weekdays", "weekends") or re.fullmatch(r"[a-z]{3}(,[a-z]{3})*", r):
            want = {0, 1, 2, 3, 4} if r == "weekdays" else {5, 6} if r == "weekends" else {DAYS.index(d) for d in r.split(",")}
            at += timedelta(days=1)
            while at.weekday() not in want: at += timedelta(days=1)
        elif r.startswith("every "):
            at += timedelta(seconds=_span(r[6:]))
        else:
            raise ValueError(f"unknown repeat {r!r}")
    return at


def _check_repeat(r):
    if r in ("", "yes", "daily", "weekly", "monthly", "yearly", "weekdays", "weekends"): return
    if re.fullmatch(r"[a-z]{3}(,[a-z]{3})*", r) and all(d in DAYS for d in r.split(",")): return
    if r.startswith("every ") and _span(r[6:]): return
    raise ValueError(f"repeat must be one of: '' yes daily weekly monthly yearly weekdays weekends, day names like "
                     f"'mon,fri', or 'every 2h' / 'every 3 days' (got {r!r})")


def set_timer(when, message, repeat="", session=None):
    """set a timer: `when` is a PC-clock time ("09:00", "7PM") or a countdown ("35m", "1h30m"); `message` is what
    Claude receives then; `repeat` "" = once, "yes" = daily (clock) or same countdown again, or daily/weekly/monthly/
    yearly/weekdays/weekends/"mon,fri"/"every 2h"/"every 3 days". Returns its id and first firing (local time)"""
    import logger
    now = datetime.now()
    repeat = (repeat or "").strip().lower()
    _check_repeat(repeat)
    span = _span(when)
    at = now + timedelta(seconds=span) if span else _clock(when, now)
    if at is None:
        raise ValueError(f"cannot read the time {when!r}: use 09:00, 7PM, 7:30pm, 2026-12-24 08:00, 35m, 1h30m")
    if repeat and at <= now:
        raise ValueError("a repeating timer needs a first time in the future")
    tid = uuid.uuid4().hex[:6]
    t = {"id": tid, "when": when, "at": at.isoformat(timespec="seconds"), "first": at.isoformat(timespec="seconds"),
         "repeat": repeat, "span": span, "message": message, "session": logger.who(session), "made": now.isoformat(timespec="seconds")}
    logger.state_set(KIND, tid, json.dumps(t), session)
    return {"timer": tid, "fires": t["at"], "repeat": repeat or "once", "message": message}


def alarm_set(message, day="", time="", formula="", session=None):
    """set an ALARM by date: `day` ("2026-12-24", "tomorrow", "friday") and `time` ("09:00", "7PM"), once; and/or a repeating
    `formula` with the five fields of cron, "minute hour day month weekday" ("0 9 * * 1-5" = 9:00 on weekdays). With day, time and
    formula it first rings on that day and then by the formula. If the PC is off then, `message` comes as soon as it is on again
    (once, not once per missed time). It wakes this chat. Returns its id and first time (local PC time)"""
    import logger
    now = datetime.now()
    if not str(message).strip(): raise ValueError("an alarm needs a message")
    if not (formula or day or time): raise ValueError("give a day and a time, or a formula")
    if formula: at = _cron(formula, now)
    if day or time:
        if not (day and time): raise ValueError("a day needs a time, and a time a day (or use only a formula)")
        clock = _clock(time, now) if re.fullmatch(r"[\d: apm]+", time.strip().lower()) else None
        if clock is None: raise ValueError(f"cannot read the time {time!r}: use 09:00 or 7PM")
        at = datetime.combine(_day(day, now), clock.time())
        if at <= now: raise ValueError(f"{at:%Y-%m-%d %H:%M} is already past")
    tid = uuid.uuid4().hex[:6]; iso = at.isoformat(timespec="seconds")
    t = {"id": tid, "alarm": True, "when": f"{day} {time}".strip() or formula, "at": iso, "first": iso, "repeat": "cron " + " ".join(formula.lower().split()) if formula else "", "span": None,
         "message": message, "session": logger.who(session), "made": now.isoformat(timespec="seconds")}
    logger.state_set(KIND, tid, json.dumps(t), session)
    return {"alarm": tid, "fires": iso, "weekday": calendar.day_name[at.weekday()], "repeat": formula or "once", "message": message}


def all_timers():
    import logger
    rows = logger.db().execute("SELECT key, value FROM state WHERE kind=?", (KIND,)).fetchall()
    return sorted((json.loads(v) for _, v in rows), key=lambda t: t["at"])


def list_timers():
    """every timer: id, next firing (local PC time), repeat, message, the session it belongs to"""
    return [{"kind": "alarm" if t.get("alarm") else "timer", **{k: t[k] for k in ("id", "at", "repeat", "message", "session")}} for t in all_timers()]


def del_timer(timer):
    """remove a timer by id"""
    import logger
    return logger.state_del(KIND, timer)


def due(session=None, take=True, alarms=False):
    """timers whose time has come (this session's and unowned ones when session is given). With take, each fired
    one is moved to its next time, or removed if it fires once. `alarms`: only those. Of two programs that look at the same
    moment, one gets it"""
    import logger
    now, out = datetime.now(), []
    for t in all_timers():
        if datetime.fromisoformat(t["at"]) > now or (session and t["session"] not in (session, None, "", "?")):
            continue
        if alarms and not t.get("alarm"): continue
        was, late = t["at"], now - datetime.fromisoformat(t["at"])
        if take:
            old, nxt = json.dumps(t), _next(t, now)
            if nxt: t["at"] = nxt.isoformat(timespec="seconds")
            with logger.db() as c:
                got = c.execute("UPDATE state SET value=? WHERE kind=? AND key=? AND value=?", (json.dumps(t), KIND, t["id"], old)) if nxt else c.execute("DELETE FROM state WHERE kind=? AND key=? AND value=?", (KIND, t["id"], old))
            if not got.rowcount: continue
        note = f" (it was due {was.replace('T', ' ')[:16]}; the PC was off or Claude was closed)" if t.get("alarm") and late > timedelta(minutes=10) else ""
        out.append({"id": t["id"], "due": was, "message": t["message"] + note, "repeat": t["repeat"] or "once", "session": t["session"]})
    return out


def watch(session=None, poll=10.0):
    """wait until a timer of this session (or of none) is due, print it and return (a Monitor wakes Claude then)"""
    while True:
        d = due(session)
        if d:
            for x in d:
                print(f"TIMER {x['id']} ({x['repeat']}, due {x['due']}): {x['message']}", flush=True)
            return d
        time.sleep(poll)
