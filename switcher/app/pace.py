"""Pace: live usage readings -> gain or loss against your plan -> how many more helpers (subagents) fit now, of which kind.

Each reading Claude Code gives (usage_feed.py) is kept with the helpers at work at that moment, counted by model. What one
helper of each kind costs is learned from all your days and remembered; how fast the main chat goes follows the last hours.
A new user starts from START, numbers measured on real use. There is no fixed count, for no kind: the forecast alone decides.
GAIN 10% = you have used 10% less than an even pace to your goal would have by now; LOSS 10% = 10% more.
  pace.py         one line for you or a hook          pace.py json    all numbers
  pace.py set target 2.5 | week 95 | on true"""
import datetime as D, json, os, re, sys, time
from pathlib import Path

HOME = Path.home() / '.claude'
BOX = HOME / 'claude-switch'
LOG, SET = 'pace.jsonl', 'pace.json'
DEFAULT = {'on': False, 'target': 5.0, 'week': 95}      # hours into the window, % of the week
LIMITS = {'on': (False, True), 'target': (0.5, 5.0), 'week': (10, 100)}
AT_WORK = 240                                                       # seconds: a helper that wrote within them is at work
KEEP = 20000                                                        # readings kept: they are the memory
START = 20.0, 6.0                                                   # Pro plan, % an hour of (main chat, one Sonnet helper): measured 2026-12-22 on 6.5 h of real use
KINDS = {'haiku': 0.1, 'sonnet': 1.0, 'opus': 2.0, 'fable': 4.0}    # a kind's cost next to Sonnet before your own readings say it: the published prices (2026-12; Haiku: between its two)
STALE = 600                                                         # seconds: a lower reading so soon after a higher one comes from a chat that is behind


def size():
    """The plan signed in to, as a multiple of Pro (Max 5x = 5, Max 20x = 20): the same work is a smaller % of a bigger plan."""
    try: me = json.loads(HOME.with_name('.claude.json').read_text('utf-8'))['oauthAccount']
    except Exception: return 1
    got = re.search(r'_(\d+)x', f"{me.get('userRateLimitTier')} {me.get('organizationRateLimitTier')}")
    return max(1, int(got[1])) if got else 1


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


def kind(text):
    """Which kind a model name (or a helper's type) means; unknown: Sonnet."""
    return next((k for k in KINDS if k in str(text).lower()), 'sonnet')


def helpers(now=None):
    """Helpers at work now, in every session, by kind: their transcripts are being written."""
    now, n = now or time.time(), {}
    for f in (HOME / 'projects').glob('*/*/subagents/**/agent-*.jsonl'):
        try:
            if now - f.stat().st_mtime >= AT_WORK: continue
            with open(f, 'rb') as g: g.seek(max(0, f.stat().st_size - 200000)); said = re.findall(rb'"model": ?"claude-([a-z]+)', g.read())
        except OSError: continue
        k = kind(said[-1].decode() if said else ''); n[k] = n.get(k, 0) + 1
    return n


def by_kind(n):
    """Helpers by kind; a plain number (older readings) means Sonnets."""
    return {k: v for k, v in n.items() if k in KINDS} if isinstance(n, dict) else {'sonnet': n}


def record(account, limits, n=None, now=None):
    """Keep one live reading."""
    got = {l.get('kind'): l for l in limits if l.get('percentUsed') is not None}
    five = got.get('five_hour')
    if not five or not five.get('resetsAt'): return
    end = D.datetime.fromisoformat(five['resetsAt'].replace('Z', '+00:00')).timestamp()
    n = by_kind(helpers() if n is None else n)
    row = {'t': round(now or time.time()), 'who': account, 'used': float(five['percentUsed']), 'end': round(end), 'n': sum(n.values()), 'k': n, 'x': size()}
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
    kept, top = [], {}
    for r in sorted(out, key=lambda r: r['t']):
        k = r['who'], round(r['end'] / 600); high = top.get(k)
        if high and r['used'] < high['used'] and r['t'] - high['t'] < STALE: continue
        top[k] = r; kept.append(r)
    return kept


def signed_in():
    """The account signed in now, as the switcher knows it; '' = unknown."""
    try: return json.loads((BOX / 'state.json').read_text('utf-8')).get('current') or ''
    except Exception: return ''


def cost(rows, now):
    """(% an hour of the main chat, {kind: % an hour of one helper of it}) on the plan of the newest reading.
    A helper's cost: from every window kept (half weight every 14 days), each with its own main chat speed, so a busy main
    chat is never taken for expensive helpers. The main chat's: what is left over, newer stretches counting more (half
    weight every 90 minutes). START stands in for 2 hours of one helper of each kind and 30 minutes of chat, so a few
    readings never decide alone. Everything is counted in % of a Pro plan."""
    x, windows, parts, K = rows[-1].get('x', 1) if rows else size(), {}, [], list(KINDS)
    for p, q in zip(rows, rows[1:]):
        h = (q['t'] - p['t']) / 3600; up = (q['used'] - p['used']) * q.get('x', x)
        if p['who'] != q['who'] or abs(p['end'] - q['end']) > 120 or up < 0 or not 0 <= h < 1: continue
        a, b = by_kind(p.get('k', p['n'])), by_kind(q.get('k', q['n'])); n = [(a.get(k, 0) + b.get(k, 0)) / 2 for k in K]
        parts.append((q['t'], h, n, up))
        w = 0.5 ** ((now - q['t']) / (14 * 86400)); s = windows.setdefault((q['who'], round(q['end'] / 600)), {'h': 0.0, 'u': 0.0, 'n': [0.0] * len(K), 'nu': [0.0] * len(K), 'nn': [[0.0] * len(K) for _ in K]})
        s['h'] += w * h; s['u'] += w * up
        for i, v in enumerate(n):
            s['n'][i] += w * h * v; s['nu'][i] += w * v * up
            for j, u in enumerate(n): s['nn'][i][j] += w * h * v * u
    full = [s for s in windows.values() if s['h']]; one = [START[1] * KINDS[k] for k in K]      # least squares, solved kind by kind until nothing moves
    left = [[sum(s['nn'][i][j] - s['n'][i] * s['n'][j] / s['h'] for s in full) + 2 * (i == j) for j in range(len(K))] for i in range(len(K))]
    right = [sum(s['nu'][i] - s['n'][i] * s['u'] / s['h'] for s in full) + 2 * one[i] for i in range(len(K))]; low = [o / 10 for o in one]
    for _ in range(200):
        for i in range(len(K)): one[i] = max(low[i], (right[i] - sum(left[i][j] * one[j] for j in range(len(K)) if j != i)) / left[i][i])
    rest = [(0.5 ** ((now - t) / 5400), h, up - h * sum(a * b for a, b in zip(one, n))) for t, h, n, up in parts]
    usual = (sum(u for _, _, u in rest) + START[0] / 2) / (sum(h for _, h, _ in rest) + 0.5)
    main = max(0.5, (sum(w * u for w, _, u in rest) + usual * 0.15) / (sum(w * h for w, h, _ in rest) + 0.15))
    return main / x, {k: o / x for k, o in zip(K, one)}


def look(now=None, n=None):
    """Everything known now, as a dict. 'fit': how many MORE helpers of each kind fit, taken alone. 'ready': False, 'why':
    ... = no reading of this 5-hour limit yet: then 'fit' is for a limit that begins now."""
    now, s, rows = now or time.time(), settings(), readings()
    n = by_kind(helpers(now) if n is None else n); who = signed_in()
    last = next((r for r in reversed(rows) if not who or r['who'] == who), {})      # after a switch a chat still open on the old account goes on reporting it
    main, one = cost(rows, now); rate = main + sum(one[k] * v for k, v in n.items())
    out = {'ready': bool(last) and last['end'] > now, 'settings': s, 'helpers': sum(n.values()), 'kinds': n, 'account': who or last.get('who', ''),
           'rate': round(rate, 1), 'main': round(main, 1), 'one': {k: round(v, 2) for k, v in one.items()}}
    if out['ready']:
        start = last['end'] - 5 * 3600; used = min(100.0, last['used'] + rate * min(now - last['t'], 900) / 3600)      # the reading is a little old: carried on to now
    else: start, used = now, 0.0; out['why'] = 'a new 5-hour limit has begun, no reading yet' if last else 'no live reading yet'
    left, ends = 100 - used, start + s['target'] * 3600
    spare = left / (max(ends - now, 900) / 3600) - rate                # % an hour nobody uses yet; past the goal: what is left within 15 minutes
    out['fit'] = {k: max(0, round(spare / c)) for k, c in one.items()}
    if left < 1: out['stop'] = 'the 5-hour limit is used up'
    elif last.get('week', 0) >= s['week']: out['stop'] = f"the week is at {last['week']:.0f}%, your stop is {s['week']}%"
    if 'stop' in out: out['fit'] = dict.fromkeys(KINDS, 0)
    if not out['ready']: return out
    plan = min(100.0, max(0.0, (now - start) / (s['target'] * 36)))
    out.update(used=round(used, 1), plan=round(plan, 1), gain=round(plan - used, 1), start=start, resets=last['end'], ends=now + left / rate * 3600,
               target=ends, points=[(r['t'], r['used']) for r in rows if r['who'] == last['who'] and abs(r['end'] - last['end']) <= 120][-120:])
    if 'week' in last: out['week'] = last['week']
    return out


def room(now=None, n=None, what='sonnet'):
    """May one more helper of this kind start? (yes, the reason). Off: always."""
    p = look(now, n)
    return not p['settings']['on'] or p['fit'][what] > 0, line(p)


def start(now=None, what='sonnet'):
    """room(), and when the answer is yes the new helper is counted at once: several started in one go all have to fit
    (a helper's transcript shows up only seconds later)."""
    now, f = now or time.time(), BOX / 'pace-starts.json'
    try: new = [(t, k) for t, k in json.loads(f.read_text('utf-8')) if 0 <= now - t < 20]
    except Exception: new = []
    n = helpers(now)
    for _, k in new: n[k] = n.get(k, 0) + 1
    ok, why = room(now, n, what)
    if ok:
        BOX.mkdir(parents=True, exist_ok=True); f.write_text(json.dumps([*new, (now, what)]), 'utf-8')
    return ok, why


def can(p):
    """What may start now, in words: any one of these."""
    fit = [f"{v if v <= 20 else '20+'} {k.capitalize()}" for k, v in p['fit'].items() if v]
    return 'SAFE to add ' + ' or '.join(fit) if fit else 'add NONE' + (f" ({p['stop']})" if 'stop' in p else '')


def line(p=None):
    p = p or look()
    if not p['settings']['on']: return 'PACE: off'
    work = ', '.join(f'{v} {k.capitalize()}' for k, v in p['kinds'].items() if v) or 'none'
    if not p['ready']: return f"PACE: {p['why']}. Helpers at work: {work}; {can(p)}"
    at = lambda t: time.strftime('%H:%M', time.localtime(t))
    end = f"runs out {at(p['ends'])}" if p['ends'] < p['resets'] else f"lasts past the reset {at(p['resets'])}"
    each = ', '.join(f'{k.capitalize()} {v:.1f}' for k, v in p['one'].items())
    return (f"PACE {p['account']}: {'GAIN' if p['gain'] >= 0 else 'LOSS'} {abs(p['gain']):.0f}% ({p['used']:.0f}% used, plan {p['plan']:.0f}%), {end}, goal {at(p['target'])}. "
            f"Helpers at work: {work}; {can(p)}. % an hour: main {p['main']:.0f}, each {each}")


if __name__ == '__main__':
    a = sys.argv[1:]
    try: print(json.dumps(look()) if a[:1] == ['json'] else json.dumps(change(a[1], a[2])) if a[:1] == ['set'] and len(a) == 3 else line())
    except ValueError as e: sys.exit(str(e))
