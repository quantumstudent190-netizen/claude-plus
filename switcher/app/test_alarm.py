"""python test_alarm.py    a due alarm wakes exactly its own chat; a busy chat waits, and a chat that is gone keeps its alarm in the list"""
import json, shutil, tempfile
from datetime import datetime, timedelta
from pathlib import Path
import badge as B, switch as S
h = Path(tempfile.mkdtemp()); shutil.copytree(Path(__file__).resolve().parents[2] / 'logger/logger', h / '.claude-plus/logger', ignore=shutil.ignore_patterns('*.db*', '__pycache__'))
Path.home = staticmethod(lambda: h); sent = []; busy = ['busy']
S.resume = lambda i, t: sent.append((i[0], t)); S.live_sessions = lambda: [('chat1', busy[0], 1), ('chat2', 'idle', 2)]; S.session_info = lambda s: None if s == 'gone' else (s, '.', 'default')
B.ring(); import timers as T, logger
for s in ('chat1', 'chat2', 'closed', 'gone'):
    a = T.alarm_set('hello ' + s, 'tomorrow', '09:00', session=s)['alarm']; t = next(x for x in T.all_timers() if x['id'] == a); t['at'] = (datetime.now() - timedelta(days=2)).isoformat(timespec='seconds'); logger.state_set('timer', a, json.dumps(t))
B.ring(); B.ring(); assert sorted(x[0] for x in sent) == ['chat2', 'closed'], sent
assert all('hello ' + s in t and 'the PC was off' in t for s, t in sent)
busy[0] = 'idle'; B.ring(); assert [x[0] for x in sent[2:]] == ['chat1'] and [t['session'] for t in T.all_timers()] == ['gone']
print('ok')
