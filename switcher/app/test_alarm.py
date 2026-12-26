"""python test_alarm.py    a due alarm wakes exactly its own chat; a busy chat waits, and a chat that is gone keeps its alarm in the list"""
import json, shutil, tempfile
from datetime import datetime, timedelta
from pathlib import Path
import badge as B, switch as S
h = Path(tempfile.mkdtemp()); shutil.copytree(Path(__file__).resolve().parents[2] / 'logger/logger', h / '.claude-plus/logger', ignore=shutil.ignore_patterns('*.db*', '__pycache__'))
Path.home = staticmethod(lambda: h); sent = []; busy = ['busy']
S.resume = lambda i, t, own=False: sent.append((i[0], t)); S.live_sessions = lambda: [('chat1', busy[0], 1), ('chat2', 'idle', 2)]; S.session_info = lambda s: None if s == 'gone' else (s, '.', 'default')
B.ring(); import timers as T, logger
for s in ('chat1', 'chat2', 'closed', 'gone'):
    a = T.set_timer('tomorrow 09:00', 'hello ' + s, session=s)['timer']; t = next(x for x in T.all_timers() if x['id'] == a); t['at'] = (datetime.now() - timedelta(days=2)).isoformat(timespec='seconds'); logger.state_set('timer', a, json.dumps(t))
B.ring(); B.ring(); assert sorted(x[0] for x in sent) == ['chat2', 'closed'], sent
assert all('hello ' + s in t and 'the PC was off' in t for s, t in sent)
busy[0] = 'idle'; B.ring(); assert [x[0] for x in sent[2:]] == ['chat1'] and [t['session'] for t in T.all_timers()] == ['gone']
import os, time; p = h / '.claude/projects/q'; p.mkdir(parents=True); S.chats = lambda: {'older': False, 'newest': False, 'away': True}; S.live_sessions = lambda: []      # set in a terminal, for no chat: the chat used last
for i, s in enumerate(('older', 'newest', 'away')): (p / f'{s}.jsonl').write_text('{}'); os.utime(p / f'{s}.jsonl', (1000 + i,) * 2)
a = T.set_timer('tomorrow 09:00', 'by hand', session='pid-77')['timer']; t = next(x for x in T.all_timers() if x['id'] == a); t['at'] = '2020-01-01T00:00:00'; logger.state_set('timer', a, json.dumps(t)); sent.clear(); B.ring(); B.ring(); assert [x[0] for x in sent] == ['newest'] and 'by hand' in sent[0][1], sent
import importlib; S = importlib.reload(S); d = h / '.claude/projects/p'; d.mkdir(parents=True); (h / '.claude/sessions').mkdir(parents=True)      # "busy" only because a background task runs
(h / '.claude/sessions/1.json').write_text(json.dumps({'sessionId': 'c', 'status': 'busy', 'pid': os.getpid()})); U = {'type': 'user', 'message': {'content': 'x'}}; A = lambda r: {'type': 'assistant', 'message': {'stop_reason': r}}; E = {'type': 'system'}
for what, lines, age, want in (('answer finished', [U, A('tool_use'), U, A('end_turn'), E], 60, 'idle'), ('stopped by a limit', [U, A('stop_sequence')], 60, 'idle'), ('just finished', [U, A('end_turn')], 5, 'busy'), ('a long command runs', [U, A('tool_use')], 9999, 'busy'), ('new message', [A('end_turn'), U], 60, 'busy'), ('half a line', [U, A('tool_use')], 60, 'busy')):
    f = d / 'c.jsonl'; f.write_text('\n'.join(map(json.dumps, lines)) + ('\n{"type": "assi' if what == 'half a line' else '\n')); os.utime(f, (time.time() - age,) * 2); assert S.live_sessions()[0][1] == want, (what, S.live_sessions())
print('ok')
