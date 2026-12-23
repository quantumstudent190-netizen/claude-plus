"""Pace: live usage readings + what every chat and helper really spent -> gain or loss against your plan -> how many more
helpers (subagents) fit now, of which kind, and how many of them this chat may take.

spend.py reads the real cost of each answer, of every open chat and each of its helpers. The live readings (usage_feed.py)
say how many % of your limit a dollar of that is, so each chat and helper has its own % an hour. No fixed counts: the
forecast alone decides, and chats that want helpers share the room evenly; what one does not use, the others may.
GAIN 10% = you have used 10% less than an even pace to your goal would have by now; LOSS 10% = 10% more.
  pace.py         one line for you or a hook          pace.py json    all numbers
  pace.py who     every chat and helper: what it cost in this 5-hour limit
  pace.py set target 2.5 | week 95 | on true"""
import datetime as D, json, os, re, sys, time
from pathlib import Path
import spend
from spend import kind

HOME = Path.home() / '.claude'
BOX = HOME / 'claude-switch'
LOG, SET, DB, ASKED = 'pace.jsonl', 'pace.json', 'spend.db', 'pace-starts.json'
DEFAULT = {'on': False, 'target': 5.0, 'week': 95}      # hours into the window, % of the week
LIMITS = {'on': (False, True), 'target': (0.5, 5.0), 'week': (10, 100)}
AT_WORK = 240                                                       # seconds: a helper that wrote within them is at work
KEEP = 20000                                                        # readings kept: they are the memory
RATE = 1.6                                                          # % of a Pro 5-hour limit that $1 at published prices takes: measured 2026-12 over 30 h of real use
START = {'haiku': 0.4, 'sonnet': 3.8, 'opus': 7.5, 'fable': 15.0}      # $ an hour before your own work says it
KINDS = tuple(spend.PRICE)
WANT = 1800                                                         # seconds: a chat that asked for a helper within them shares the room
CALM = 0.8                                                          # how much of the present speed goes on: chats pause, helpers finish (replayed on 145 past moments: 21% off on average, half of the time under 13%; the meter's own slope: 33% and 25%)
YOUNG = 900                                                         # seconds: a helper counts with at least the usual cost of its kind until its own work shows it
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


def helpers(now=None):
    """[(chat, helper, kind)] at work now, in every chat."""
    return spend.at_work(HOME, now or time.time(), AT_WORK)


def count(work):
    n = {}
    for _, _, k in work: n[k] = n.get(k, 0) + 1
    return n


def record(account, limits, now=None):
    """Keep one live reading."""
    got = {l.get('kind'): l for l in limits if l.get('percentUsed') is not None}
    five = got.get('five_hour')
    if not five or not five.get('resetsAt'): return
    end = D.datetime.fromisoformat(five['resetsAt'].replace('Z', '+00:00')).timestamp()
    row = {'t': round(now or time.time()), 'who': account, 'used': float(five['percentUsed']), 'end': round(end), 'x': size()}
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
        try: r = json.loads(l); r['t'], r['who'], r['used'], r['end']; out.append(r)
        except (ValueError, KeyError, TypeError): pass                # a half-written line
    kept, top = [], {}
    for r in sorted(out, key=lambda r: r['t']):
        k = r['who'], round(r['end'] / 600); high = top.get(k)
        if high and r['used'] < high['used'] and r['t'] - high['t'] < STALE: continue
        top[k] = r; kept.append(r)
    return kept


def signed_in():
    """The account really signed in now (the switcher's note can be old after a sign-in by hand); '' = unknown."""
    try:
        import switch as S
        return (S.state() if S.HOME == BOX else json.loads((BOX / 'state.json').read_text('utf-8'))).get('current') or ''
    except Exception: return ''


def percent(rows, ev, now):
    """% of a Pro limit that $1 takes: what the readings rose by, over what was spent between them. Newer days count more
    (half weight every 3 hours); RATE stands in for $5, and the answer stays within 4 times of it."""
    up, usd, i, late = RATE * 5, 5.0, 0, {}
    for q in rows:                                                  # each reading with the one before it of the same limit
        k = q['who'], round(q['end'] / 600); p = late.get(k); late = {k: q}      # (another account in between: that stretch is not known to be its own)
        if not p or not p['used'] <= q['used'] < 99: continue
        while i < len(ev) and ev[i][0] <= p['t']: i += 1
        j, sum_ = i, 0.0
        while j < len(ev) and ev[j][0] <= q['t']: sum_ += ev[j][2]; j += 1
        w = 0.5 ** ((now - q['t']) / 10800); up += w * (q['used'] - p['used']) * q.get('x', 1); usd += w * sum_
    return min(RATE * 4, max(RATE / 4, up / usd))


def hours(times, gap):
    """How long something was at it: the time between its answers, a longer silence counted as `gap` seconds."""
    return (60 + sum(min(gap, b - a) for a, b in zip(times, times[1:]))) / 3600 if times else 0.0


def usual(ev):
    """{kind: $ an hour of one helper of it}, from your own last days; START stands in for the first 2 hours of each."""
    runs = {}
    for t, k, usd, _, h in ev:
        if h: s = runs.setdefault(h, [k, [], 0.0]); s[0] = k; s[1].append(t); s[2] += usd
    got = {k: [v * 2, 2.0] for k, v in START.items()}
    for k, times, usd in runs.values(): got[k][0] += usd; got[k][1] += hours(times, AT_WORK)
    return {k: u / h for k, (u, h) in got.items()}


def speed(ev, now, first):
    """$ an hour now of these [(when, $)], newer spending counting more (half weight every 10 minutes). The same time span
    for every chat and helper, so the parts add up to the whole."""
    w = lambda t: 0.5 ** ((now - t) / 600)
    return CALM * sum(w(t) * usd for t, usd in ev) / max(0.1, 600 / 0.6931 * (1 - w(first)) / 3600)


def asks(now):
    """[(when, kind, chat, started)] of the last half hour: every helper asked for, in any chat."""
    try: return [a for a in json.loads((BOX / ASKED).read_text('utf-8')) if len(a) == 4 and 0 <= now - a[0] < WANT]
    except Exception: return []


def look(now=None, chat=None):
    """Everything known now, as a dict. 'chats': each open chat with its own and its helpers' % an hour. 'fit': how many
    MORE helpers of each kind fit, taken alone; with `chat`: that this chat may take, its even share when other chats
    want helpers too. 'ready': False, 'why': ... = no reading of this 5-hour limit yet: then 'fit' is for one that begins now."""
    now, s, rows, who = now or time.time(), settings(), readings(), signed_in()
    db = spend.update(HOME, BOX / DB, now); ev = db.execute('select t, kind, usd, chat, helper from ev where t <= ? order by t', (now,)).fetchall(); db.close()
    last = next((r for r in reversed(rows) if not who or r['who'] == who), {})      # after a switch a chat still open on the old account goes on reporting it
    ready = bool(last) and last['end'] > now; x = last.get('x') or size(); pct = percent(rows, ev, now) / x; each = usual(ev)
    same = [r for r in rows if last and r['who'] == last['who'] and abs(r['end'] - last['end']) <= 120]
    begin = last['end'] - 5 * 3600 if ready else now
    since = max(begin, same[0]['t'] - 300) if ready else now - 3600                  # (before its first reading the limit may have been another account's)
    work, asked = helpers(now), asks(now); first = max(now - 10800, ev[0][0]) if ev else now
    work += [(c, 'new', k) for t, k, c, yes in asked if yes and now - t < 20]        # just started: its transcript is not there yet
    names, chats = spend.names(HOME), {}
    for t, k, usd, c, h in ev:
        if t < min(since, first): continue
        e = chats.setdefault(c, {'spent': 0.0, 'own': [], 'by': {}})
        if t >= since: e['spent'] += usd
        (e['by'].setdefault(h, []) if h else e['own']).append((t, usd))
    for c, _, _ in work: chats.setdefault(c, {'spent': 0.0, 'own': [], 'by': {}})
    out_chats = []
    for c, e in chats.items():
        jobs, all_ = [], speed([x for b in e['by'].values() for x in b], now, first)        # helpers that ended count too: others follow them
        for _, h, k in (w for w in work if w[0] == c):
            b = e['by'].get(h, []); v = speed(b, now, first)
            if not b or now - b[0][0] < YOUNG: all_ += max(0.0, each[k] * CALM - v); v = max(v, each[k] * CALM)      # young: at least the usual cost of its kind
            jobs.append({'id': h, 'kind': k, 'spent': round(sum(u for t, u in b if t >= since) * pct, 2), 'rate': round(v * pct, 2)})
        out_chats.append({'id': c, 'name': names.get(c) or c[:8], 'open': c in names, 'rate': round(speed(e['own'], now, first) * pct, 1), 'helping': round(all_ * pct, 1), 'helpers': jobs, 'spent': round(e['spent'] * pct, 1)})
    out_chats.sort(key=lambda c: -(c['rate'] + c['helping']))
    main = sum(c['rate'] for c in out_chats); one = {k: each[k] * pct for k in KINDS}; helping = sum(c['helping'] for c in out_chats)
    hour = [r for r in same if now - r['t'] < 3600] if ready else []; other = 0.0
    if len(hour) > 1 and hour[-1]['t'] - hour[0]['t'] > 900:                          # usage no transcript here explains: the Claude app, another PC
        up = hour[-1]['used'] - hour[0]['used']; known = pct * sum(u for t, _, u, _, _ in ev if hour[0]['t'] < t <= hour[-1]['t'])
        if up - known > max(3, up * .3): other = (up - known) / ((hour[-1]['t'] - hour[0]['t']) / 3600)
    rate = main + helping + other
    out = {'ready': ready, 'settings': s, 'helpers': len(work), 'kinds': count(work), 'account': who or last.get('who', ''), 'chats': out_chats, 'you': '',
           'rate': round(rate, 1), 'main': round(main, 1), 'other': round(other, 1), 'one': {k: round(v, 2) for k, v in one.items()}, 'dollar': round(pct, 3)}
    if ready: start, used = begin, min(100.0, last['used'] + pct * sum(u for t, _, u, _, _ in ev if t > last['t']))      # what was spent since the reading is known
    else: start, used = now, 0.0; out['why'] = 'a new 5-hour limit has begun, no reading yet' if last else 'no live reading yet'
    over = sum(c['spent'] for c in out_chats)
    if over > used: [d.update(spent=round(d['spent'] * used / over, 2)) for c in out_chats for d in (c, *c['helpers'])]      # the meter is right: the parts never add up to more
    left, ends = 100 - used, start + s['target'] * 3600; h = max(ends - now, 900) / 3600      # past the goal: what is left within 15 minutes
    spare = left / h - rate                                         # % an hour nobody uses yet
    if chat:
        full = next((c for c in chats if c.startswith(chat)), chat); out['you'] = full
        cost = {c['id']: c['helping'] for c in out_chats}
        want = {c for c, _, _ in work} | {a[2] for a in asked} | {full}; share = max(0.0, spare + helping) / len(want)
        out['share'] = round(share, 1); out['sharing'] = len(want)
        spare -= sum(max(0.0, share - cost.get(c, 0.0)) for c in want if c != full)          # kept free for the chats that want helpers too
    out['fit'] = {k: max(0, round(spare / c)) for k, c in one.items()}
    if left < 1: out['stop'] = 'the 5-hour limit is used up'
    elif last.get('week', 0) >= s['week']: out['stop'] = f"the week is at {last['week']:.0f}%, your stop is {s['week']}%"
    if 'stop' in out: out['fit'] = dict.fromkeys(KINDS, 0)
    if not ready: return out
    plan = min(100.0, max(0.0, (now - start) / (s['target'] * 36)))
    out.update(used=round(used, 1), plan=round(plan, 1), gain=round(plan - used, 1), start=start, resets=last['end'], ends=now + left / max(rate, .1) * 3600,
               target=ends, points=[(r['t'], r['used']) for r in same][-120:])
    if 'week' in last: out['week'] = last['week']
    return out


def start(now=None, what='sonnet', chat=''):
    """May this chat start one more helper of this kind? (yes, the reason). Off: always. A yes is counted at once: several
    started in one go, in any chat, all have to fit (a helper's transcript shows up only seconds later)."""
    now = now or time.time(); p = look(now, chat or 'unknown'); ok = not p['settings']['on'] or p['fit'][what] > 0
    BOX.mkdir(parents=True, exist_ok=True); tmp = BOX / f'{ASKED}.{os.getpid()}'
    tmp.write_text(json.dumps([*asks(now), (now, what, p['you'], ok)]), 'utf-8'); os.replace(tmp, BOX / ASKED)
    return ok, line(p)


def can(p):
    """What may start now, in words: any one of these."""
    fit = [f"{v if v <= 20 else '20+'} {k.capitalize()}" for k, v in p['fit'].items() if v]
    return ('SAFE to add ' + ' or '.join(fit) if fit else 'add NONE' + (f" ({p['stop']})" if 'stop' in p else '')) + (f" here (the room is shared by {p['sharing']} chats)" if p.get('sharing', 1) > 1 else '')


def crowd(p):
    """Every chat at work, dearest first, with its helpers."""
    say = []
    for c in p['chats']:
        if c['rate'] + c['helping'] < .5 and not c['helpers']: continue
        n = ' and '.join(f'{v} {k.capitalize()}' for k, v in count([(0, 0, h['kind']) for h in c['helpers']]).items())
        say.append(f"{c['name']}{' (you)' if c['id'] == p['you'] else ''} {c['rate']:.0f}" + (f" + helpers {c['helping']:.0f}" if n or c['helping'] >= .5 else '') + (f' ({n} at work)' if n else ''))
    if p['other']: say.append(f"outside Claude Code {p['other']:.0f}")
    return '; '.join(say) or 'none at work'


def line(p=None, chat=None):
    p = p or look(chat=chat)
    if not p['settings']['on']: return 'PACE: off'
    more = f"{can(p)}. % an hour: {crowd(p)}. One more costs: " + ', '.join(f'{k.capitalize()} {v:.1f}' for k, v in p['one'].items())
    if not p['ready']: return f"PACE: {p['why']}. {more}"
    at = lambda t: time.strftime('%H:%M', time.localtime(t))
    end = f"runs out {at(p['ends'])}" if p['ends'] < p['resets'] else f"lasts past the reset {at(p['resets'])}"
    return f"PACE {p['account']}: {'GAIN' if p['gain'] >= 0 else 'LOSS'} {abs(p['gain']):.0f}% ({p['used']:.0f}% used, plan {p['plan']:.0f}%), {end}, goal {at(p['target'])}. {more}"


def who_spent(p):
    """A table: every chat of this 5-hour limit, and its helpers at work."""
    rows = [f"{'% used':>7} {'% an hour':>10}  chat or helper"]
    for c in sorted(p['chats'], key=lambda c: -c['spent']):
        if c['spent'] < .05 and c['rate'] < .05 and not c['helpers']: continue
        rows.append(f"{c['spent']:7.1f} {c['rate']:10.1f}  {c['name']}" + ('' if c['open'] else ' (closed)'))
        rows += [f"{h['spent']:7.1f} {h['rate']:10.1f}    {h['kind'].capitalize()} helper {h['id'].removeprefix('agent-')[:8]}" for h in c['helpers']]
    return '\n'.join(rows)


if __name__ == '__main__':
    a = sys.argv[1:]
    try: print(json.dumps(look()) if a[:1] == ['json'] else who_spent(look()) if a[:1] == ['who'] else json.dumps(change(a[1], a[2])) if a[:1] == ['set'] and len(a) == 3 else line())
    except ValueError as e: sys.exit(str(e))
