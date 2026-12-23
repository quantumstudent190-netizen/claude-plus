"""python -u test_pace.py : the pace maths on made-up chats and readings where the true answer is known."""
import datetime as D, json, os, shutil, sys, tempfile, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import pace, spend
pace.HOME = Path(tempfile.mkdtemp()); pace.BOX = pace.HOME / 'claude-switch'
T0 = 1_800_000_000; END = T0 + 5 * 3600; bad = 0; serial = 0
MODEL = {'haiku': 'claude-haiku-5-5', 'sonnet': 'claude-sonnet-5-6', 'opus': 'claude-opus-5-6', 'fable': 'claude-fable-5-2'}
stamp = lambda t: D.datetime.fromtimestamp(t, D.timezone.utc).isoformat().replace('+00:00', 'Z')
near = lambda a, b, part: abs(a - b) <= abs(b) * part


def ok(yes, what):
    global bad; bad += not yes; print('ok  ' if yes else 'FAIL', what)


def answer(t, usd, kind='opus', chat='me', helper='', **more):
    """one answer that cost so many dollars, on two lines, as Claude Code writes it"""
    global serial; serial += 1
    f = pace.HOME / 'projects/p' / (f'{chat}/subagents/agent-{helper}.jsonl' if helper else f'{chat}.jsonl'); f.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps({'type': 'assistant', 'timestamp': stamp(t), 'message': {'id': f'm{serial}', 'model': MODEL[kind], 'usage': {'output_tokens': usd * 1e6 / spend.PRICE[kind][2], **more}}}) + '\n'
    with open(f, 'a') as g: g.write(line * 2)
    os.utime(f, (t, t))


def meter(t, used, who='A', end=END, weekly=10):
    pace.record(who, [{'kind': 'five_hour', 'percentUsed': int(used), 'resetsAt': stamp(end)}, {'kind': 'seven_day', 'percentUsed': weekly}], now=t)


def world(minutes, chats, t=T0, used=0.0, scale=1.5, every=120, elsewhere=0.0, **how):
    """chats = {chat: ($ an hour, {helper: (kind, $ an hour)})}; `scale` % of the limit is $1"""
    for _ in range(int(minutes * 60 / every)):
        t += every
        for c, (usd, helpers) in chats.items():
            if usd: answer(t, usd * every / 3600, chat=c)
            for h, (k, v) in helpers.items(): answer(t, v * every / 3600, k, c, h)
            used += scale * (usd + sum(v for _, v in helpers.values())) * every / 3600
        used += elsewhere * every / 3600; meter(t, used, **how)
    return t, used


def fresh(**s):
    shutil.rmtree(pace.BOX, ignore_errors=True); shutil.rmtree(pace.HOME / 'projects', ignore_errors=True)
    for k, v in {'on': True, 'target': 2.5, **s}.items(): pace.change(k, v)


ACCOUNT = pace.HOME.with_name('.claude.json')
assert not ACCOUNT.exists()
CALM = pace.CALM

# --- the cost of an answer
u = {'input_tokens': 1e6, 'output_tokens': 1e6, 'cache_read_input_tokens': 1e6, 'cache_creation_input_tokens': 2e6, 'cache_creation': {'ephemeral_1h_input_tokens': 1e6}}
ok(near(spend.dollars('claude-opus-5-6', u), 4 + 20 + .2 + 5 + 8, 1e-6), 'published prices: input, output, cache read, both cache writes')
ok(near(spend.dollars('claude-haiku-5-5', {'input_tokens': 50_000}), .005, 1e-6) and near(spend.dollars('claude-haiku-5-5', {'input_tokens': 200_000}), .1, 1e-6), 'Haiku costs more on long input')
part = {'type': 'message', 'output_tokens': 1e6}
ok(near(spend.cost({'model': MODEL['sonnet'], 'usage': {'output_tokens': 1e6, 'iterations': [part, {**part, 'type': 'advisor_message', 'model': MODEL['opus']}]}}), 30, 1e-6), 'an advisor call inside an answer is counted, at its own price')
fresh(); answer(T0 - 60, 2); answer(T0 - 50, 3, 'sonnet', helper='h'); f = pace.HOME / 'projects/p/me.jsonl'; shutil.copy(f, f.with_name('copy.jsonl')); open(f, 'a').write('{"type":"assistant","usage":\n{"message": {"id"'); [os.utime(g, (T0 - 50, T0 - 50)) for g in (f, f.with_name('copy.jsonl'))]
read = lambda: (c := spend.update(pace.HOME, pace.BOX / pace.DB, T0), sorted(c.execute('select round(usd,3), helper from ev').fetchall()), c.close())[1]
ok(read() == [(2.0, ''), (3.0, 'agent-h')], 'repeated lines and a copied chat count once; broken and half lines are skipped')
f.write_text(''); answer(T0 - 40, 1); ok(sum(v for v, _ in read()) == 6 and read() == read(), 'a file that shrank is read again; nothing is counted twice')

row = lambda **d: json.dumps({'timestamp': stamp(T0 - 30), **d}) + '\n'
fresh(); answer(T0 - 60, 2); boundary = row(type='system', subtype='compact_boundary', uuid='u1', compactMetadata={'preTokens': 400_000})
open(f, 'a').write(boundary); os.utime(f, (T0, T0)); ok(read() == [(.26, ''), (2.0, '')], 'a chat summarised with no record of it: estimated')
fresh(); calls = pace.HOME / 'projects/p/me/subagents/model-calls/calls.jsonl.record'; calls.parent.mkdir(parents=True); answer(T0 - 60, 2); open(f, 'a').write(boundary)
calls.write_text(row(type='attachment', attachment={'type': 'model_call', 'source': 'compact', 'sent': {'model': MODEL['sonnet']}}) + row(type='attachment', attachment={'type': 'model_call', 'came': {'requestId': 'r1', 'usage': {'output_tokens': 1e5}}}))
[os.utime(g, (T0, T0)) for g in (f, calls)]; ok(read() == [(1.0, ''), (2.0, '')], "with a record: the record's own numbers, once")

# --- what is learned
fresh(); ok(not pace.look(T0)['ready'] and pace.look(T0)['fit']['sonnet'] > 5, 'no readings: not ready, nothing is held back')
now, used = world(60, {'me': (8, {'a': ('sonnet', 5), 'b': ('sonnet', 5)}), 'other': (4, {})}); p = pace.look(now); chat = {c['id']: c for c in p['chats']}
ok(near(p['dollar'], 1.5, .05), f"learns what a dollar is of the limit ({p['dollar']}; true 1.5)")
ok(near(chat['me']['rate'], 12 * CALM, .1) and near(chat['other']['rate'], 6 * CALM, .1) and near(chat['me']['helping'], 15 * CALM, .1), f"each chat's own speed ({chat['me']['rate']}, {chat['other']['rate']}) and its helpers' ({chat['me']['helping']})")
ok(near(p['one']['sonnet'], 1.5 * 5, .15) and near(p['rate'], 33 * CALM, .1), f"one more Sonnet costs {p['one']['sonnet']}% an hour (true 7.5), all together {p['rate']}")
ok(near(sum(c['spent'] for c in p['chats']), used, .08), f"the parts add up to the meter ({sum(c['spent'] for c in p['chats']):.1f} of {used:.1f})")
plan = 60 / 150 * 100; ok(abs(p['gain'] - (plan - used)) < 1.5, f"gain or loss against an even pace: {p['gain']} (true {plan - used:.1f})")
text = pace.line(pace.look(now, 'me')); ok('GAIN' in text and 'me (you)' in text and '2 Sonnet at work' in text and 'other' in text, 'the line names every chat')
t, u = now, used
answer(now + 60, 4); ok(near(pace.look(now + 60)['used'], int(used) + 6, .05), 'what was spent since the last reading is added at once')
fresh(); now, used = world(40, {'me': (8, {})}); p = pace.look(now); ok(near(p['rate'], 12 * CALM, .15) and p['other'] == 0, f"a chat alone ({p['rate']}; true {12 * CALM:.1f})")
fresh(); now, used = world(60, {'me': (4, {})}, elsewhere=20); p = pace.look(now); ok(p['other'] > 5 and 'outside Claude Code' in pace.line(p), f"usage no chat here explains is shown apart ({p['other']}% an hour)")
fresh(); now, _ = world(40, {'me': (8, {})}); quick = pace.look(now)['rate']; answer(now, .01, 'opus', helper='new'); ok(near(pace.look(now)['rate'] - quick, pace.look(now)['one']['opus'] * CALM, .05), 'a helper in its first minutes counts with the usual cost of its kind')
ok(pace.look(now + 7200)['rate'] < quick / 3, 'a chat gone quiet fades out')

# --- what may start
def follow(chats, minutes=10):
    """take its advice (Sonnets, all chats alike) to the end of the limit; how long it lasted"""
    t, u = world(20, {c: (6, {}) for c in chats}); old = {}
    while u < 99.5 and t < END:
        fit = {c: pace.look(t, c)['fit']['sonnet'] for c in chats}
        for c in chats: old[c] = {**old.get(c, {}), **{f'{c}{t}{i}': ('sonnet', 4) for i in range(min(fit[c], 3))}}
        t, u = world(minutes, {c: (6, old[c]) for c in chats}, t=t, used=u)
    return (t - T0) / 3600
fresh(); h = follow(['me']); ok(abs(h - 2.5) < .45, f'following it, the limit ends {h:.2f} h in (goal 2.5)')
fresh(); h = follow(['me', 'two']); ok(abs(h - 2.5) < .45, f'two chats following it together: {h:.2f} h')
fresh(); now, _ = world(30, {'me': (4, {}), 'two': (4, {})}); alone = pace.look(now, 'me')['fit']
ok(alone == pace.look(now)['fit'], 'a chat that wants no helpers leaves the room to the others')
ok(pace.start(now, 'haiku', 'two')[0], 'the other chat asks for one'); mine = pace.look(now + 30, 'me'); its = pace.look(now + 30, 'two')
ok(near(mine['fit']['sonnet'], alone['sonnet'] / 2, .25) and mine['sharing'] == 2 and 'shared by 2 chats' in pace.line(mine), f"now each may take half ({mine['fit']['sonnet']} and {its['fit']['sonnet']} of {alone['sonnet']})")
ok(pace.look(now + pace.WANT + 60, 'me')['sharing'] == 1, 'one that asked long ago holds nothing back')
fresh(); now, _ = world(60, {'me': (4, {}), 'two': (4, {str(i): ('sonnet', 5) for i in range(3)})}); pace.start(now, 'haiku', 'me'); a, b = pace.look(now + 30, 'me'), pace.look(now + 30, 'two')
ok(a['fit']['sonnet'] > b['fit']['sonnet'], f"the chat with fewer helpers goes first ({a['fit']['sonnet']} against {b['fit']['sonnet']} more)")
ok(pace.look(now, 'tw')['you'] == 'two', 'knows a chat by the start of its id')
fresh(); now, _ = world(60, {'me': (8, {str(i): ('sonnet', 8) for i in range(6)})}); p = pace.look(now, 'me')
ok(p['gain'] < 0 and not any(p['fit'].values()) and 'LOSS' in pace.line(p) and 'add NONE' in pace.line(p) and not any(pace.start(now, k, 'me')[0] for k in pace.KINDS), f"too fast ({p['gain']}%): no kind fits, and it says so")
fresh(); now, _ = world(60, {'me': (3, {'a': ('sonnet', 2)})}); p = pace.look(now, 'me'); f = p['fit']
ok(p['gain'] > 0 and f['haiku'] > 20 and f['sonnet'] > f['opus'] > f['fable'] > 0 and '20+ Haiku or' in pace.line(p), f'slow: {f} more fit, no fixed cap')
fresh(); n = pace.look(T0, 'me')['fit']['sonnet']; got = [pace.start(T0 + i / 10, 'sonnet', 'me')[0] for i in range(n + 3)]
ok(all(got[:n - 1]) and not got[-1] and n - 1 <= sum(got) <= n + 1, f'started in one go: only as many as fit ({sum(got)} of {n + 3})')
ok(pace.start(T0 + 60, 'sonnet', 'me')[0], 'a start that is over is not counted for ever')
fresh(week=50); now, _ = world(40, {'me': (3, {})}, weekly=50); p = pace.look(now); ok(not any(p['fit'].values()) and 'your stop is 50%' in pace.line(p), 'stops at the weekly stop, and says why')
fresh(on=False); world(60, {'me': (60, {})}); ok(pace.start(T0 + 3600, 'fable', 'me')[0] and pace.line() == 'PACE: off', 'off: holds nothing back')

# --- limits and accounts
fresh(); now, _ = world(40, {'me': (4, {})}); p = pace.look(END + 5); ok(not p['ready'] and p['fit']['sonnet'] > 5 and 'gain' not in p and 'SAFE' in pace.line(p), 'a new limit: old usage is not used, known costs are')
ok(pace.look(T0 + 4 * 3600)['ready'], 'past the goal: still an answer')
fresh(); now, used = world(60, {'me': (8, {})}); rows = (pace.BOX / pace.LOG).read_text().splitlines(); clean = pace.look(now)
for l in rows[2::3]: b = json.loads(l); b['t'] += 1; b['used'] = max(0, b['used'] - 3); rows.append(json.dumps(b))
(pace.BOX / pace.LOG).write_text('\n'.join(rows)); p = pace.look(now + 2); ok(near(p['dollar'], clean['dollar'], .05) and p['used'] >= clean['used'], 'readings from a chat that is behind change nothing')
for tier, want in (('default_claude_ai', 1), ('default_claude_max_5x', 5), ('default_claude_max_20x', 20), (None, 1)):
    ACCOUNT.write_text(json.dumps({'oauthAccount': {'organizationRateLimitTier': tier}})); fresh(); now, _ = world(60, {'me': (8 * want, {})}, scale=1.5 / want); p = pace.look(now)
    ok(pace.size() == want and near(p['dollar'] * want, 1.5, .1), f"plan {tier}: a dollar is {p['dollar']}% of it")
ACCOUNT.write_text('{broken'); ok(pace.size() == 1, 'an unreadable account file: counted as Pro'); ACCOUNT.unlink()
fresh(); now, _ = world(40, {'me': (4, {})}); world(4, {'me': (4, {})}, t=now, used=90, who='B', end=END + 900); p = pace.look(now + 240)
ok(p['account'] == 'B' and p['used'] >= 90 and near(p['dollar'], 1.5, .1), 'after a switch the new account counts, the cost stays known')
(pace.BOX / 'state.json').write_text('{"current": "A"}'); p = pace.look(now + 240); ok(p['account'] == 'A' and p['used'] < 50, 'a chat still open on the other account does not hide the signed-in one')
(pace.BOX / 'state.json').write_text('{"current": "C"}'); p = pace.look(now + 240); ok(p['account'] == 'C' and not p['ready'] and p['fit']['haiku'], 'signed in to an account never read: a limit that begins now')

# --- settings and broken files
for k, v in (('target', 9), ('target', 0), ('most', 3), ('week', 101), ('what', 1), ('target', 'x')):
    try: pace.change(k, v); ok(False, f'refuses {k}={v}')
    except ValueError: ok(True, f'refuses {k}={v}')
(pace.BOX / pace.SET).write_text('{broken'); ok(pace.settings() == pace.DEFAULT, 'a broken settings file: the defaults')
fresh(); world(20, {'me': (3, {})}); open(pace.BOX / pace.LOG, 'a').write('{"t": 1, "wh'); ok(len(pace.readings()) == 10, 'a half-written line is skipped')
(pace.BOX / pace.ASKED).write_text('[[1, "x"]]'); ok(pace.asks(T0) == [] and pace.look(T0 + 1200, 'me')['ready'], 'an old or broken list of starts is ignored')
fresh(); d = pace.HOME / 'projects/p/s/subagents'; d.mkdir(parents=True); [(d / f'agent-{i}.jsonl').write_text('x') for i in 'ab']; os.utime(d / 'agent-b.jsonl', (1, 1))
for k in ('haiku', 'opus', 'fable'): (d / f'agent-{k}.jsonl').write_text('{"message":{"model": "claude-sonnet-5-6"}}\n{"message":{"model":"claude-%s-5-5"}}\n{"model":"<synthetic>"}' % k)
ok(pace.count(pace.helpers()) == {'sonnet': 1, 'haiku': 1, 'opus': 1, 'fable': 1}, 'counts only helpers at work, each by the model it runs on now')
shutil.rmtree(pace.HOME, ignore_errors=True)
print('\nall pace checks pass' if not bad else f'\n{bad} FAILED'); sys.exit(bool(bad))
