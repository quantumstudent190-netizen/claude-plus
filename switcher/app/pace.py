"""Pace: live usage readings -> when the 5-hour limit runs out -> how many helpers (subagents) fit right now.

Each reading Claude Code gives (usage_feed.py) is kept with the number of helpers at work at that moment, so the cost of
one helper is learned from your own numbers. From that: the count that uses the limit up exactly at the time you chose.
No fixed count: it goes up when you are slow and down when you are fast.
  pace.py         one line for you or a hook          pace.py json    all numbers
  pace.py set target 2.5 | most 8 | week 95 | on true"""
import datetime as D, json, os, sys, time
from pathlib import Path

HOME = Path.home() / '.claude'
BOX = HOME / 'claude-switch'
LOG, SET = 'pace.jsonl', 'pace.json'
DEFAULT = {'on': False, 'target': 5.0, 'most': 6, 'week': 95}      # hours into the window, helpers at once, % of the week
LIMITS = {'on': (False, True), 'target': (0.5, 5.0), 'most': (0, 20), 'week': (10, 100)}
AT_WORK = 240                                                       # seconds: a helper that wrote within them is at work
KEEP = 4000                                                         # readings kept


def settings():
    try: said = json.loads((BOX / SET).read_text('utf-8'))
    except Exception: said = {}
    return {**DEFAULT, **{k: v for k, v in said.items() if k in DEFAULT}}


def change(key, value):
    """One setting, checked; returns all of them."""
    if key not in DEFAULT: raise ValueError(f'no such setting: {key}')
    low, high = LIMITS[key]
    if key == 'on': value = str(value).lower() in ('true', '1', 'on', 'yes')
    else:
        value = type(DEFAULT[key])(float(value))
        if not low <= value <= high: raise ValueError(f'{key} must be between {low} and {high}')
    new = {**settings(), key: value}
    BOX.mkdir(parents=True, exist_ok=True)
    tmp = BOX / (SET + '.tmp'); tmp.write_text(json.dumps(new), 'utf-8'); os.replace(tmp, BOX / SET)
    return new


def helpers(now=None):
    """Helpers at work now, in every session: their transcripts are being written."""
    now, n = now or time.time(), 0
    for f in (HOME / 'projects').glob('*/*/subagents/**/agent-*.jsonl'):
        try: n += now - f.stat().st_mtime < AT_WORK
        except OSError: pass
    return n


def record(account, limits, n=None, now=None):
    """Keep one live reading."""
    got = {l.get('kind'): l for l in limits if l.get('percentUsed') is not None}
    five = got.get('five_hour')
    if not five or not five.get('resetsAt'): return
    end = D.datetime.fromisoformat(five['resetsAt'].replace('Z', '+00:00')).timestamp()
    row = {'t': round(now or time.time()), 'who': account, 'used': float(five['percentUsed']), 'end': round(end), 'n': helpers() if n is None else n}
    if 'seven_day' in got: row['week'] = float(got['seven_day']['percentUsed'])
    BOX.mkdir(parents=True, exist_ok=True); log = BOX / LOG
    with open(log, 'a', encoding='utf-8') as f: f.write(json.dumps(row) + '\n')
    if log.stat().st_size > KEEP * 200:
        tmp = log.with_suffix('.tmp'); tmp.write_text('\n'.join(log.read_text('utf-8').splitlines()[-KEEP // 2:]) + '\n', 'utf-8'); os.replace(tmp, log)


def readings():
    out = []
    try: lines = (BOX / LOG).read_text('utf-8').splitlines()
    except OSError: return out
    for l in lines:
        try: r = json.loads(l); r['t'], r['who'], r['used'], r['end'], r['n']; out.append(r)
        except (ValueError, KeyError, TypeError): pass                # a half-written line
    return sorted(out, key=lambda r: r['t'])


def cost(rows, now):
    """(% an hour of the main chat, % an hour of one helper), learned from every stretch between two readings of one
    window: used = main * hours + helper * hours * helpers. Newer stretches count more (half weight every 90 minutes).
    Each stretch counts by its length (least squares over 1 / hours): readings come in bursts, whole percents at a time,
    and the total then stays right however they are spaced."""
    a = b = c = d = e = seen = 0.0
    for p, q in zip(rows, rows[1:]):
        h = (q['t'] - p['t']) / 3600; up = q['used'] - p['used']
        if p['who'] != q['who'] or abs(p['end'] - q['end']) > 120 or up < 0 or not 0 <= h < 1: continue
        w = 0.5 ** ((now - q['t']) / 5400); n = (p['n'] + q['n']) / 2
        a += w * h; b += w * h * n; c += w * h * n * n; d += w * up; e += w * n * up; seen += h
    if seen < 0.2 or not d: return None                               # under 12 minutes of readings: nothing to learn from
    det = a * c - b * b
    if det > 0.02 * a * c:
        main, one = (d * c - e * b) / det, (a * e - b * d) / det
        if main > 0 and one > 0: return main, one
    each = d / (a + b)                                                # the count hardly changed: main chat and helper alike
    return each, each


def look(now=None, n=None):
    """Everything known now, as a dict; {'ready': False, 'why': ...} without readings."""
    now, s, rows = now or time.time(), settings(), readings()
    n = helpers(now) if n is None else n
    out = {'ready': False, 'settings': s, 'helpers': n}
    if not rows: return {**out, 'why': 'no live reading yet'}
    last = rows[-1]; out['account'] = last['who']
    if last['end'] <= now: return {**out, 'why': 'a new 5-hour limit has begun, no reading yet'}
    start = last['end'] - 5 * 3600
    here = [r for r in rows if r['who'] == last['who'] and abs(r['end'] - last['end']) <= 120]
    learned = cost(rows, now)
    if not learned: return {**out, 'why': 'learning: about 12 minutes of readings are needed'}
    main, one = learned; rate = main + one * n
    used = min(100.0, last['used'] + rate * min(now - last['t'], 900) / 3600)      # the reading is a little old: carried on to now
    left, ends = 100 - used, start + s['target'] * 3600
    room = max(ends - now, 900) / 3600                                # past the target: use what is left within 15 minutes
    fit = (left / room - main) / one
    want = max(0, min(s['most'], round(fit)))
    why = f'{want} fit'
    if left < 1: want, why = 0, 'the 5-hour limit is used up'
    elif last.get('week', 0) >= s['week']: want, why = 0, f"the week is at {last['week']:.0f}%, your stop is {s['week']}%"
    out.update(ready=True, used=round(used, 1), rate=round(rate, 1), main=round(main, 1), one=round(one, 1), start=start, resets=last['end'],
               ends=now + left / rate * 3600, target=ends, want=want, why=why, points=[(r['t'], r['used']) for r in here][-120:])
    if 'week' in last: out['week'] = last['week']
    return out


def room(now=None, n=None):
    """May one more helper start? (yes, the reason). Off: always. Not enough readings: up to the most you allow."""
    p = look(now, n)
    if not p['settings']['on']: return True, line(p)
    return p['helpers'] < (p['want'] if p['ready'] else p['settings']['most']), line(p)


def start(now=None):
    """room(), and when the answer is yes the new helper is counted at once: several started in one go all have to fit
    (a helper's transcript shows up only seconds later)."""
    now, f = now or time.time(), BOX / 'pace-starts.json'
    try: new = [t for t in json.loads(f.read_text('utf-8')) if 0 <= now - t < 20]
    except Exception: new = []
    ok, why = room(now, helpers(now) + len(new))
    if ok:
        BOX.mkdir(parents=True, exist_ok=True); f.write_text(json.dumps([*new, now]), 'utf-8')
    return ok, why


def line(p=None):
    p = p or look()
    if not p['settings']['on']: return 'PACE: off'
    if not p['ready']: return f"PACE: {p['why']}; {p['helpers']} helpers at work"
    at = lambda t: time.strftime('%H:%M', time.localtime(t))
    end = f"runs out about {at(p['ends'])}" if p['ends'] < p['resets'] else f"lasts past the reset at {at(p['resets'])}"
    gap = p['want'] - p['helpers']
    do = f'start {gap} more' if gap > 0 else f'let {-gap} finish, start none' if gap < 0 else 'keep it so'
    return (f"PACE {p['account']}: {p['used']:.0f}% used, {p['rate']:.0f}% an hour (main {p['main']:.0f}, each helper {p['one']:.0f}), {end}, "
            f"goal {at(p['target'])}. Helpers: {p['helpers']} at work, {p['why']}: {do}")


if __name__ == '__main__':
    a = sys.argv[1:]
    try: print(json.dumps(look()) if a[:1] == ['json'] else json.dumps(change(a[1], a[2])) if a[:1] == ['set'] and len(a) == 3 else line())
    except ValueError as e: sys.exit(str(e))
