"""python -u test_pace.py : the pace maths on made-up readings where the true answer is known."""
import datetime as D, json, os, sys, tempfile, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import pace
pace.HOME = Path(tempfile.mkdtemp()); pace.BOX = pace.HOME / 'claude-switch'
T0 = 1_800_000_000; END = T0 + 5 * 3600; bad = 0


def ok(yes, what):
    global bad; bad += not yes; print('ok  ' if yes else 'FAIL', what)


def world(plan, main, one, who='A', start=0.0, every=120, weekly=10, end=END, t=T0):
    """readings of a chat that costs `main` and helpers that cost `one` (% an hour); plan = [(minutes, helpers)]"""
    used = start
    for minutes, n in plan:
        for _ in range(int(minutes * 60 / every)):
            t += every; used += (main + one * n) * every / 3600
            pace.record(who, [{'kind': 'five_hour', 'percentUsed': int(used), 'resetsAt': D.datetime.fromtimestamp(end, D.timezone.utc).isoformat().replace('+00:00', 'Z')},
                              {'kind': 'seven_day', 'percentUsed': weekly}], n=n, now=t)
    return t, used


def fresh(**s):
    (pace.BOX / pace.LOG).unlink(missing_ok=True); (pace.BOX / pace.SET).unlink(missing_ok=True)
    for k, v in {'on': True, 'target': 2.5, **s}.items(): pace.change(k, v)


ACCOUNT = pace.HOME.with_name('.claude.json')
assert not ACCOUNT.exists()

fresh(); ok(not pace.look(n=0)['ready'] and pace.room(n=0)[0], 'no readings: not ready, nothing is held back')
world([(20, 0), (20, 2), (20, 4)], 10, 8, t=T0 - 86400, end=END - 86400)         # yesterday is remembered
now, used = world([(20, 0), (20, 2), (20, 4)], 10, 8); p = pace.look(now, 4)
ok(abs(p['main'] - 10) < 3 and abs(p['one']['sonnet'] - 8) < 1.5, f"learns the cost of the chat and of one helper ({p['main']}, {p['one']['sonnet']}; true 10, 8)")
true = ((100 - used) / 1.5 - 10) / 8 - 4
ok(abs(p['fit']['sonnet'] - max(0, true)) <= 1, f"4 at work, how many more end at the goal: {p['fit']['sonnet']} (true {true:.1f})")
plan = 60 / 150 * 100; ok(abs(p['gain'] - (plan - used)) < 1.5, f"gain or loss against an even pace: {p['gain']} (true {plan - used:.1f})")
t, u = now, used                                                     # follow its advice to the end, asked again every 10 minutes
while u < 100 and t < END:
    n = pace.look(t, 0)['fit']['sonnet']; t, u = world([(10, n)], 10, 8, start=u, t=t)
ok(abs((t - T0) / 3600 - 2.5) < 0.35, f'following it, the limit ends {(t - T0) / 3600:.2f} h in (goal 2.5)')
fresh(); now, _ = world([(40, 3)], 10, 8); p = pace.look(now, 3)
ok(p['ready'] and abs(p['rate'] - 34) < 4, 'a count that never changed still gives the right total speed')
import random; random.seed(7)
for one in (8, 20):                                                  # real life: bursts, whole percents, some in the same second
    fresh(); t, u = T0, 0.0
    for i in range(60):
        h = random.choice((0, 0, 1, 5, 20, 90, 240)); n = 2 + i // 20; t += h; u += (10 + one * n) * h / 3600
        pace.record('A', [{'kind': 'five_hour', 'percentUsed': int(u), 'resetsAt': D.datetime.fromtimestamp(END, D.timezone.utc).isoformat().replace('+00:00', 'Z')}], n=n, now=t)
    p = pace.look(t, 4); ok(p['ready'] and abs(p['rate'] / (10 + one * 4) - 1) < .25, f"bursts of readings: {p.get('rate')}% an hour (true {10 + one * 4})")
fresh(); now, _ = world([(20, 1), (40, 8)], 10, 12); p = pace.look(now, 8)
ok(p['gain'] < 0 and not any(p['fit'].values()) and not any(pace.room(now, 8, k)[0] for k in pace.KINDS), f"too fast ({p['gain']}%): no kind fits")
ok('LOSS' in pace.line(p) and 'add NONE' in pace.line(p), 'says so in words')
fresh(); now, _ = world([(60, 1)], 5, 3); p = pace.look(now, 1); f = p['fit']
ok(p['gain'] > 0 and f['haiku'] > 20 and f['sonnet'] > f['opus'] > f['fable'] > 0 and 'GAIN' in pace.line(p) and '20+ Haiku or' in pace.line(p), f'slow: {f} more fit, no fixed cap')
fresh(week=50); now, _ = world([(30, 1), (10, 2)], 5, 3, weekly=50); p = pace.look(now, 0); ok(not any(p['fit'].values()) and 'your stop is 50%' in pace.line(p), 'stops at the weekly stop, and says why')
fresh(); now, _ = world([(30, 1), (10, 2)], 5, 3); p = pace.look(END + 5, 0); ok(not p['ready'] and p['fit']['sonnet'] > 5 and 'gain' not in p and 'SAFE' in pace.line(p), f"a new window: old usage is not used, known costs are ({p['fit']['sonnet']} Sonnet fit)")
fresh(); now, _ = world([(2, 0)], 20, 6); p = pace.look(now, 0)
ok(p['ready'] and abs(p['main'] - 20) < 4 and abs(p['one']['sonnet'] - 6) < .5 and p['one']['opus'] == 12, f"a new user: right from the first reading, by START ({p['main']}, {p['one']})")
fresh(); world([(40, 4), (40, 2), (40, 3)], 18, 8, t=T0 - 86400, end=END - 86400); now, _ = world([(24, 0)], 40, 8); p = pace.look(now, 1)
ok(abs(p['one']['sonnet'] - 8) < 2 and p['main'] > 30, f"a busy main chat today is not taken for dear helpers ({p['main']}, {p['one']['sonnet']}; true 40, 8)")
fresh(); now, _ = world([(60, 0)], 20, 6); clean = pace.look(now, 0)['main']
rows = (pace.BOX / pace.LOG).read_text().splitlines()
for l in rows[2::3]: b = json.loads(l); b['t'] += 1; b['used'] = max(0, b['used'] - 3); rows.append(json.dumps(b))
(pace.BOX / pace.LOG).write_text('\n'.join(rows)); p = pace.look(now + 2, 0)
ok(abs(p['main'] - clean) < 1 and p['used'] >= 19, 'readings from a chat that is behind change nothing')
for tier, want in (('default_claude_ai', 1), ('default_claude_max_5x', 5), ('default_claude_max_20x', 20), (None, 1)):
    ACCOUNT.write_text(json.dumps({'oauthAccount': {'organizationRateLimitTier': tier}})); fresh(); now, _ = world([(2, 0)], 20 / want, 6 / want); p = pace.look(now, 0)
    ok(pace.size() == want and abs(p['one']['sonnet'] - 6 / want) < .15, f"plan {tier}: starts from {p['one']['sonnet']}% an hour a Sonnet")
ACCOUNT.write_text('{broken'); ok(pace.size() == 1, 'an unreadable account file: counted as Pro'); ACCOUNT.unlink()
fresh(); now, _ = world([(30, 1), (10, 2)], 5, 3); world([(4, 0)], 5, 3, who='B', start=90, end=END + 900, t=now)
ok(pace.look(now + 240, 0)['account'] == 'B' and pace.look(now + 240, 0)['used'] >= 90, 'after a switch the new account counts, the cost stays known')
(pace.BOX / 'state.json').write_text('{"current": "A"}'); p = pace.look(now + 240, 0); ok(p['account'] == 'A' and p['used'] < 50, 'a chat still open on the other account does not hide the signed-in one')
(pace.BOX / 'state.json').write_text('{"current": "C"}'); p = pace.look(now + 240, 0); ok(p['account'] == 'C' and not p['ready'] and p['fit']['haiku'], 'signed in to an account never read: a limit that begins now')
(pace.BOX / 'state.json').unlink()
fresh(); now, _ = world([(60, 0), (90, 6)], 10, 8); ok(pace.look(now + 1800, 0)['ready'], 'past the goal: still an answer')
fresh(on=False); world([(20, 1), (40, 8)], 10, 12); ok(pace.room(n=99)[0], 'off: holds nothing back')
for k, v in (('target', 9), ('target', 0), ('most', 3), ('week', 101), ('what', 1), ('target', 'x')):
    try: pace.change(k, v); ok(False, f'refuses {k}={v}')
    except ValueError: ok(True, f'refuses {k}={v}')
(pace.BOX / pace.SET).write_text('{broken'); ok(pace.settings() == pace.DEFAULT, 'a broken settings file: the defaults')
fresh(); world([(20, 1)], 5, 3); open(pace.BOX / pace.LOG, 'a').write('{"t": 1, "wh'); ok(len(pace.readings()) == 10, 'a half-written line is skipped')
d = pace.HOME / 'projects/p/s/subagents'; d.mkdir(parents=True); [(d / f'agent-{i}.jsonl').write_text('x') for i in 'ab']
os.utime(d / 'agent-b.jsonl', (1, 1)); ok(pace.helpers() == {'sonnet': 1}, 'counts only helpers at work')
for k in ('haiku', 'opus', 'fable'): (d / f'agent-{k}.jsonl').write_text('{"message":{"model": "claude-sonnet-5-6"}}\n{"message":{"model":"claude-%s-5-5"}}\n{"model":"<synthetic>"}' % k)
ok(pace.helpers() == {'sonnet': 1, 'haiku': 1, 'opus': 1, 'fable': 1}, 'knows each helper by the model it runs on now')
[f.unlink() for f in d.glob('*')]
fresh(); n = pace.look(T0, 0)['fit']; ok([pace.start(T0 + i)[0] for i in range(n['sonnet'] + 1)] == [True] * n['sonnet'] + [False], f"started in one go: only the {n['sonnet']} that fit")
ok(pace.start(T0 + 60)[0], 'a start that is over is not counted for ever')
ok(pace.start(T0 + 120, 'opus')[0] and pace.look(T0 + 120, {'opus': 1})['fit']['sonnet'] == n['sonnet'] - 2, 'one Opus takes the room of two Sonnets')
fresh(); t, u = T0 - 86400, 0.0; true = {'haiku': 1.5, 'sonnet': 9, 'opus': 14}                    # all kinds mixed, for a week: each cost found by itself
for day in range(7):
    t, u = T0 - (8 - day) * 86400, 0.0; e = t + 5 * 3600
    for i in range(140):
        n = {k: (i // 10 + j * (day + 1)) % 3 for j, k in enumerate(true)}; t += 120; u += (12 + sum(true[k] * v for k, v in n.items())) / 30
        pace.record('A', [{'kind': 'five_hour', 'percentUsed': round(u % 100, 1), 'resetsAt': D.datetime.fromtimestamp(e, D.timezone.utc).isoformat().replace('+00:00', 'Z')}], n=n, now=t)
one = pace.look(t, {})['one']; ok(all(abs(one[k] / v - 1) < .25 for k, v in true.items()), f"learns each kind's own cost ({one}; true {true})")
print('\nall pace checks pass' if not bad else f'\n{bad} FAILED'); sys.exit(bool(bad))
