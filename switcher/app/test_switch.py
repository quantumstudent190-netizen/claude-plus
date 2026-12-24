import json, os, sys, tempfile, unittest
from pathlib import Path
tmp = Path(tempfile.mkdtemp()); os.environ['CLAUDE_SWITCH_DATA'] = str(tmp / 'data'); os.environ['CLAUDE_SWITCH_HOME'] = str(tmp / 'home')
sys.path.insert(0, str(Path(__file__).parent)); import switch as S

def signin(acct, extra='keep', uuid=None):
    d = S.DATA; (d / 'Network').mkdir(parents=True, exist_ok=True)
    (d / 'Network/Cookies').write_bytes(b'COOKIE-' + acct.encode()); (d / 'Network/Cookies-journal').write_bytes(b'J-' + acct.encode())
    cfg = json.loads((d / 'config.json').read_text()) if (d / 'config.json').exists() else {}
    cfg.update({'oauth:tokenCache': 'T1-' + acct, 'oauth:tokenCacheV2': 'T2-' + acct, 'lastKnownAccountUuid': 'U-' + (uuid or acct), 'lastActiveOrgUuid': 'O-' + acct, 'other': extra})
    (d / 'config.json').write_text(json.dumps(cfg))
def who():
    cfg = json.loads((S.DATA / 'config.json').read_text())
    return (S.DATA / 'Network/Cookies').read_bytes().decode() if (S.DATA / 'Network/Cookies').exists() else None, cfg.get('oauth:tokenCacheV2'), cfg.get('lastKnownAccountUuid'), cfg.get('other')
REAL_INFO = S.session_info
import psutil
STRAY = []
def only_own(real):
    def end(p, *a):
        if os.getpid() not in [q.pid for q in p.parents()]: STRAY.append(f'{p.pid} {p.name()}'); raise AssertionError(f'a test wanted to end a program that is not its own: {STRAY[-1]}')
        return real(p, *a)
    return end
psutil.Process.kill, psutil.Process.terminate = only_own(psutil.Process.kill), only_own(psutil.Process.terminate)
REAL_TASKS, S.tasks_of_chats = S.tasks_of_chats, lambda: []      # 2026-12-24: a test of the restart ended the programs of the real open chats
R = lambda *a: S.main(list(a) + ['--no-restart'])

class T(unittest.TestCase):
    def test_flow(self):
        signin('A')
        self.assertEqual(R('save', 'Quantum'), 0)
        self.assertEqual(R('add', 'Ablit'), 0)
        self.assertEqual(who(), (None, None, None, 'keep'))          # empty sign-in, other settings kept
        signin('B', extra='changed-while-B')
        self.assertEqual(R('switch', 'Quantum'), 0)                  # B auto-saved on leaving
        self.assertEqual(who(), ('COOKIE-A', 'T2-A', 'U-A', 'changed-while-B'))
        signin('A2', extra='x', uuid='A')                            # token refresh while on Quantum: same account, new token
        self.assertEqual(R('switch', 'Ablit'), 0)
        self.assertEqual(who(), ('COOKIE-B', 'T2-B', 'U-B', 'x'))
        self.assertEqual(R('switch', 'Quantum'), 0)
        self.assertEqual(who()[:3], ('COOKIE-A2', 'T2-A2', 'U-A'))   # newest copy came back
        self.assertEqual(S.accounts(), ['Ablit', 'Quantum']); self.assertEqual(S.state()['current'], 'Quantum')
        self.assertTrue((S.HOME / 'last-before-switch/config.json').exists())
    def test_refusals(self):
        signin('A'); R('save', 'Q')
        before = who()
        for args in [('switch', 'nope'), ('add', 'Q'), ('save', 'a/b'), ('save', ''), ('remove', 'nope'), ('bogus', 'x'), ('save', '..')]:
            self.assertEqual(R(*args), 1, args)
        self.assertEqual(who(), before)                              # refusals change nothing
    def test_save_needs_signin_and_remove(self):
        R('save', 'Q'); signin('A'); R('save', 'Q'); R('add', 'Empty')
        self.assertEqual(R('save', 'Again'), 1)                      # not signed in -> refused
        R('switch', 'Q'); self.assertNotIn('Empty', S.accounts())     # never signed in -> nothing to keep
        self.assertEqual(R('remove', 'Q'), 0); self.assertEqual(S.state()['current'], None)
    def saved(self, n): return json.loads((S.HOME / 'accounts' / n / 'auth.json').read_text())['lastKnownAccountUuid']
    def two(self): signin('A'); R('save', 'Ablit'); R('add', 'Quantum'); signin('B'); R('save', 'Quantum')
    def test_signed_in_by_hand(self):                                # 2026-12-23: the note said Ablit, Claude was on Quantum
        self.two(); s = S.state(); s['current'] = 'Ablit'; S.put_state(s)
        self.assertEqual(S.state()['current'], 'Quantum')
        S.heal(); self.assertEqual(json.loads((S.HOME / 'state.json').read_text())['current'], 'Quantum')
        s['current'] = 'Ablit'; S.put_state(s)
        self.assertEqual(R('switch', 'Quantum'), 1); self.assertEqual(R('switch', 'Ablit'), 0)
        self.assertEqual((self.saved('Ablit'), self.saved('Quantum'), who()[2]), ('U-A', 'U-B', 'U-A'))
    def test_logged_out_by_hand(self):                               # 2026-12-23: Log out ended the sign-in, the saved copy led to the login page
        self.two(); R('switch', 'Ablit'); signin('B'); S.heal(); ended = lambda: S.json.loads(S.run('json', '', False))['ended']
        self.assertEqual(ended(), ['Ablit'])
        import badge as b; went = []; keep = (S.detach, b.busy, b.WAIT, b._last_auto[0]); S.detach = lambda a: went.append(a); b.busy = lambda quiet=90: False; b.WAIT = S.HOME / 'w.json'; b._last_auto[0] = 0
        try: b.auto_switch('Quantum', {'Quantum': {'percent': 100}, 'Ablit': {'percent': 0}})
        finally: S.detach, b.busy, b.WAIT, b._last_auto[0] = keep
        self.assertEqual(went, [])                                    # not by itself; by hand it still works
        self.assertEqual(R('switch', 'Ablit'), 0); signin('A'); S.heal(); self.assertEqual(R('switch', 'Quantum'), 0); self.assertEqual(ended(), [])
        (S.HOME / 'switching').touch(); signin('A'); S.heal(); self.assertEqual(ended(), []); (S.HOME / 'switching').unlink()      # a switch at work is no log-out
    def test_a_stranger_signed_in(self):
        self.two(); signin('C'); self.assertIsNone(S.state()['current'])
        self.assertEqual(R('switch', 'Ablit'), 1); self.assertEqual(who()[2], 'U-C')      # C would be lost
        self.assertEqual(R('save', 'Ablit'), 1); self.assertEqual(self.saved('Ablit'), 'U-A')
        R('save', 'Third'); self.assertEqual(R('switch', 'Ablit'), 0); self.assertEqual(self.saved('Third'), 'U-C')
    def test_added_but_an_old_account_signed_in(self):
        self.two(); R('add', 'New'); signin('A'); self.assertEqual(S.state()['current'], 'Ablit')
        self.assertEqual(R('switch', 'Quantum'), 0); self.assertNotIn('New', S.accounts())
    def test_a_broken_swap_goes_back(self):
        self.two(); real = S.write_config
        def boom(c): raise PermissionError(32, 'in use')
        S.write_config = boom
        try: self.assertEqual(R('switch', 'Ablit'), 1)
        finally: S.write_config = real
        self.assertEqual((who()[0], who()[2], S.state()['current']), ('COOKIE-B', 'U-B', 'Quantum'))
    def test_restart_always_brings_claude_back(self):
        self.two(); keep = {n: getattr(S, n) for n in ('app_pids', 'close_app', 'open_app', 'stopped_sessions', 'resume', 'sync_chats')}; seen = []
        pids = [[1, 2]]
        def half(): pids[0] = [2]; raise S.Fail('Claude would not close')
        S.app_pids = lambda: pids[0]; S.open_app = lambda: seen.append('open'); S.stopped_sessions = lambda: [('sid', '', '')]; S.resume = lambda s, t: seen.append('woke'); S.sync_chats = lambda: ''
        try:
            S.close_app = half; self.assertEqual(S.main(['switch', 'Ablit', '--here']), 1); self.assertEqual(seen, ['open', 'woke']); self.assertEqual(who()[2], 'U-B')
            seen.clear(); pids[0] = [1, 2]
            def no(): raise S.Fail('Claude would not close')
            S.close_app = no; self.assertEqual(S.main(['switch', 'Ablit', '--here']), 1); self.assertEqual(seen, [])
            S.close_app = lambda: None; self.assertEqual(S.main(['switch', 'Ablit', '--here']), 0); self.assertEqual(seen, ['open', 'woke']); self.assertEqual(who()[2], 'U-A')
            (S.HOME / 'switching').touch(); seen.clear(); self.assertEqual(S.main(['switch', 'Quantum', '--here']), 1); self.assertEqual(seen, [])
            os.utime(S.HOME / 'switching', (1, 1)); self.assertEqual(S.main(['switch', 'Quantum', '--here']), 0); self.assertFalse((S.HOME / 'switching').exists())
        finally: [setattr(S, n, f) for n, f in keep.items()]
    def test_close_keeps_trying(self):
        import subprocess, psutil
        p = [subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)']) for _ in range(2)]; keep = S.app_pids; late = []
        def pids():
            live = [x.pid for x in p + late if x.poll() is None]
            if not live and not late: late.append(subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])); return [late[0].pid]
            return live
        S.app_pids = pids
        try: S.close_app(); self.assertTrue(late and all(x.poll() is not None for x in p + late))
        finally: S.app_pids = keep; [x.kill() for x in p + late if x.poll() is None]
    def test_unnamed_signin_is_protected(self):
        signin('A')
        self.assertEqual(R('add', 'New'), 1)                         # would lose A's sign-in
        self.assertEqual(who()[0], 'COOKIE-A')
        R('save', 'A'); self.assertEqual(R('switch', 'A'), 1)        # already on it
    def test_detached_refuses_before_spawning(self):
        self.assertEqual(S.main(['switch', 'nope']), 1)              # checks run before Claude would close
        self.assertFalse((S.HOME / 'switch.log').exists())
    def test_locked_file_leaves_nothing(self):
        signin('A'); import shutil as sh; real = sh.copy2
        def boom(*a, **k): raise PermissionError(32, 'in use')
        S.shutil.copy2 = boom
        try: self.assertEqual(R('save', 'Q'), 1)
        finally: S.shutil.copy2 = real
        self.assertEqual(S.accounts(), []); self.assertFalse((S.HOME / 'accounts/Q.tmp').exists())
    def test_json_and_window_api(self):
        signin('A'); st = json.loads(S.run('json', '', False))
        self.assertEqual((st['accounts'], st['current'], st['signedIn']), ([], None, True))
        import ui; api = ui.Api(); spawned = []
        S.detach = lambda a: spawned.append(a)
        self.assertEqual(api.act('bogus', 'x')['ok'], False)
        self.assertEqual(api.act('switch', 'nope')['ok'], False)          # refused, nothing spawned
        self.assertEqual(api.act('add', 'B')['ok'], False)                # unnamed sign-in protected
        self.assertEqual(api.act('save', 'A')['ok'], True); self.assertEqual(spawned, [['save', 'A']])
        S.save('A'); self.assertEqual(api.act('add', 'B')['ok'], True)
        self.assertEqual(api.act('remove', 'A')['ok'], True); self.assertEqual(S.accounts(), [])
    def test_auto_saves_new_account_when_leaving(self):
        signin('A'); R('save', 'Q'); R('add', 'New'); signin('N')
        self.assertEqual(S.state()['current'], 'New')
        R('switch', 'Q'); self.assertIn('New', S.accounts())               # no manual save needed
        R('switch', 'New'); self.assertEqual(who()[0], 'COOKIE-N')
    def test_unicode_and_spaces(self):
        signin('A'); self.assertEqual(R('save', 'Conta José'), 0); self.assertIn('Conta José', S.accounts())
    def test_missing_data(self):
        os.environ['X'] = ''; old = S.DATA; S.DATA = tmp / 'nowhere'
        try: self.assertEqual(R('save', 'Z'), 1)
        finally: S.DATA = old
    def setUp(self):
        import shutil; shutil.rmtree(tmp / 'data', ignore_errors=True); shutil.rmtree(tmp / 'home', ignore_errors=True); (tmp / 'data').mkdir()
        (tmp / 'data/config.json').write_text('{"locale":"en"}')
class UsageTests(unittest.TestCase):
    def setUp(self):
        import shutil, badge
        shutil.rmtree(S.HOME, ignore_errors=True); S.HOME.mkdir(parents=True)
        import usage_store; self.b = badge; badge.USAGE = usage_store.USAGE = S.HOME / 'usage.json'; self.switched = []; badge.busy = lambda quiet=90: False   # sessions are quiet in these tests
        self.orig = badge.auto_switch; badge.auto_switch = lambda acct, u: self.switched.append(acct)
    def tearDown(self): self.b.auto_switch = self.orig
    def test_reads_claudes_own_label(self):
        self.b.track_usage([('Usage: 66% of 5-hour limit, Resets at 4:40 PM', 0, 0, 1, 1)], 'Q')
        u = json.loads(self.b.USAGE.read_text())['Q']
        self.assertEqual((u['percent'], u['window'], u['resets']), (66, '5-hour', '4:40 PM'))
        self.assertEqual(self.switched, [])
        self.b.track_usage([('Usage: 100% of 5-hour limit, Resets at 4:40 PM', 0, 0, 1, 1)], 'Q')
        self.assertEqual(self.switched, ['Q'])
        self.b.track_usage([('Model: x', 0, 0, 1, 1)], 'Q')                      # no label: nothing changes
        self.assertEqual(json.loads(self.b.USAGE.read_text())['Q']['percent'], 100)
    def test_room_left(self):
        import datetime as D
        now = D.datetime.now()
        self.assertTrue(self.b.free(None)); self.assertTrue(self.b.free({'percent': 99}))
        past = (now - D.timedelta(minutes=5)); fut = (now + D.timedelta(hours=2))
        seen = (now - D.timedelta(hours=1)).isoformat()
        if past.date() == now.date() and (now - D.timedelta(hours=1)).date() == now.date():
            self.assertTrue(self.b.free({'percent': 100, 'resets': past.strftime('%I:%M %p'), 'seen': seen}))
        self.assertFalse(self.b.free({'percent': 100, 'resets': fut.strftime('%I:%M %p'), 'seen': now.isoformat()}))
        self.assertFalse(self.b.free({'percent': 100, 'resets': 'soon', 'seen': now.isoformat()}))  # unknown: never guess free

class WaitTests(unittest.TestCase):
    def test_reset_forms(self):
        import badge as b, datetime as D
        seen = D.datetime(2026, 12, 18, 14, 0)            # a Friday
        e = lambda r: {'percent': 100, 'resets': r, 'seen': seen.isoformat()}
        self.assertEqual(b.reset_at(e('4:40 PM')), D.datetime(2026, 12, 18, 16, 40))
        self.assertEqual(b.reset_at(e('1:00 PM')), D.datetime(2026, 12, 19, 13, 0))      # earlier hour: tomorrow
        self.assertEqual(b.reset_at(e('Mon 9:00 AM')), D.datetime(2026, 12, 21, 9, 0))   # weekly
        self.assertEqual(b.reset_at(e('Fri 1:00 PM')), D.datetime(2026, 12, 25, 13, 0))  # same day passed: next week
        self.assertEqual(b.reset_at(e('Jan 2, 9:00 AM')), D.datetime(2027, 1, 2, 9, 0))  # year rolls
        self.assertIsNone(b.reset_at(e('soon')))
    def test_all_full_waits_then_acts(self):
        import badge as b, shutil, datetime as D
        shutil.rmtree(S.HOME, ignore_errors=True); signin('A'); R('save', 'One'); R('add', 'Two'); signin('B'); R('save', 'Two')
        b.WAIT = S.HOME / 'waiting.json'; b._last_auto[0] = 0
        started = []; old = S.detach; S.detach = lambda a: started.append(a); keep = (S.resume, S.flush_outbox)
        try:
            now = D.datetime.now(); soon = (now + D.timedelta(hours=1)).strftime('%I:%M %p'); later = (now + D.timedelta(hours=3)).strftime('%I:%M %p')
            u = {'One': {'percent': 100, 'resets': later, 'seen': now.isoformat()}, 'Two': {'percent': 100, 'resets': soon, 'seen': now.isoformat()}}
            b.auto_switch('One', u)
            self.assertEqual(started, []); w = json.loads(b.WAIT.read_text())
            self.assertEqual(w['account'], 'Two')                                       # earliest reset wins
            b.check_wait('One'); self.assertEqual(started, [])                          # not yet
            w['at'] = (now - D.timedelta(minutes=1)).isoformat(); b.WAIT.write_text(json.dumps(w))
            b.check_wait('One'); self.assertEqual(started, [])                          # reset 1 min ago: wait 2 min
            w['at'] = (now - D.timedelta(minutes=3)).isoformat(); b.WAIT.write_text(json.dumps(w))
            b.busy = lambda quiet=90: True                                              # a session is working
            b.check_wait('One'); self.assertEqual(started, []); self.assertTrue(b.WAIT.exists())
            b.busy = lambda quiet=90: False
            b.check_wait('One'); self.assertEqual(started, [['switch', 'Two']])         # switch first, resume later
            self.assertTrue(b.WAIT.exists())
            resumed = []; S.resume = lambda i, t: resumed.append(i[0]); S.flush_outbox = lambda *a: None
            b.stopped_sessions = lambda extra=None: [('s1', None, None), ('s2', None, None)]
            b.check_wait('Two'); self.assertEqual(resumed, []); self.assertFalse(b.WAIT.exists())   # the switch woke them: never twice
            b.WAIT.write_text(json.dumps({'account': 'Two', 'at': (now - D.timedelta(minutes=3)).isoformat()}))
            b.check_wait('Two'); self.assertEqual(resumed, ['s1', 's2']); self.assertFalse(b.WAIT.exists())   # own reset: every stopped one
        finally: S.detach = old; S.resume, S.flush_outbox = keep
    def test_wait_edges(self):
        """3 failed switches resume where we are; room seen early waits 2 min; an unknown account means the current one."""
        import badge as b, shutil, datetime as D, time as T
        shutil.rmtree(S.HOME, ignore_errors=True); signin('A'); R('save', 'One'); R('add', 'Two'); signin('B'); R('save', 'Two')
        b.WAIT = S.HOME / 'waiting.json'; b.USAGE = S.HOME / 'usage.json'; b.busy = lambda quiet=90: False
        log = []; olds = (S.detach, S.resume, S.flush_outbox)
        S.detach = lambda a: log.append(('switch', a[1])); S.resume = lambda i, t: log.append(('resume', i[0])); S.flush_outbox = lambda *a: None
        b.stopped_sessions = lambda extra=None: [('s1', None, None)]
        put = lambda acct, off, use: (log.clear(), b.WAIT.write_text(json.dumps({'account': acct, 'session': None,
              'at': (D.datetime.now() + D.timedelta(seconds=off)).isoformat(timespec='seconds')})), b.USAGE.write_text(json.dumps(use)))
        try:
            put('Two', -130, {'One': {'percent': 100}})
            for _ in range(4):
                if b.WAIT.exists():
                    w = json.loads(b.WAIT.read_text())
                    if 'free_at' in w: w['free_at'] = T.time() - 125; b.WAIT.write_text(json.dumps(w))
                b.check_wait('One')
            self.assertEqual(log.count(('switch', 'Two')), 3); self.assertIn(('resume', 's1'), log)
            put('One', 3600, {'One': {'percent': 40}}); b.check_wait('One'); self.assertEqual(log, [])
            w = json.loads(b.WAIT.read_text()); w['free_at'] -= 125; b.WAIT.write_text(json.dumps(w)); b.check_wait('One')
            self.assertEqual(log, [('resume', 's1')])
            put('Ghost', -130, {'One': {'percent': 100}}); b.check_wait('One'); self.assertEqual(log, [('resume', 's1')])
        finally: S.detach, S.resume, S.flush_outbox = olds
    def test_outbox_queues(self):
        import shutil; shutil.rmtree(S.HOME, ignore_errors=True); S.HOME.mkdir(parents=True)
        S.OUTBOX = S.HOME / 'outbox.json'
        S.tell('abc', 'hi'); S.tell('def', 'yo')
        self.assertEqual([m['session'] for m in json.loads(S.OUTBOX.read_text())], ['abc', 'def'])
        sent = []; old = S.resume; S.resume = lambda i, t: sent.append(t)
        try: S.session_info = lambda sid: (sid, None, None); S.flush_outbox()
        finally: S.resume = old
        self.assertEqual(sent, ['hi', 'yo']); self.assertFalse(S.OUTBOX.exists())
    def test_after_switch_skips_stale_reset_notes(self):
        import shutil; shutil.rmtree(S.HOME, ignore_errors=True); S.HOME.mkdir(parents=True)
        S.OUTBOX = S.HOME / 'outbox.json'
        S.tell('abc', 'Usage reset: the Ablit account reset at 8:50 PM.'); S.tell('abc', 'keep me')
        sent = []; old = S.resume; S.resume = lambda i, t: sent.append(t)
        try: S.session_info = lambda sid: (sid, None, None); S.flush_outbox(after_switch=True)
        finally: S.resume = old
        self.assertEqual(sent, ['keep me']); self.assertFalse(S.OUTBOX.exists())

class ResumeTests(unittest.TestCase):
    def test_latest_session_read(self):
        d = tmp / 'proj'; d.mkdir(exist_ok=True)
        old = Path.home; Path.home = staticmethod(lambda: tmp / 'fakehome')
        try:
            p = tmp / 'fakehome' / '.claude' / 'projects' / 'x'; p.mkdir(parents=True, exist_ok=True)
            (p / 'abc-123.jsonl').write_text(json.dumps({'cwd': str(d), 'permissionMode': 'bypassPermissions'}) + '\n')
            self.assertEqual(S.latest_session(), ('abc-123', str(d), 'bypassPermissions'))
        finally: Path.home = old

class WakeTests(unittest.TestCase):
    """After a restart every session that was working or stopped by a limit goes on; the others stay quiet."""
    def setUp(self):
        import shutil
        self.home = tmp / 'wakehome'; shutil.rmtree(self.home, ignore_errors=True)
        self.p = self.home / '.claude' / 'projects' / 'x'; self.p.mkdir(parents=True); (self.home / '.claude/sessions').mkdir()
        old = Path.home; Path.home = staticmethod(lambda: self.home); self.addCleanup(lambda: setattr(Path, 'home', old)); S.session_info = REAL_INFO
    def chat(self, sid, status=None, error=None, first='hello', age=0, at='2026-12-22T10:00:00.000Z', pid=None):
        f = self.p / f'{sid}.jsonl'; f.write_text('\n'.join(json.dumps(x) for x in (
            {'type': 'user', 'message': {'content': first}, 'cwd': 'C:\\w', 'permissionMode': 'acceptEdits', 'timestamp': at},
            {'type': 'assistant', 'message': {'content': []}, 'error': error, 'timestamp': at}, {'type': 'cost-state'})) + '\n')
        t = S.time.time() - age; os.utime(f, (t, t))
        if status: (self.home / f'.claude/sessions/{sid}.json').write_text(json.dumps({'pid': pid or os.getpid(), 'sessionId': sid, 'status': status}))
    def test_who_is_woken(self):
        self.chat('busy', 'busy'); self.chat('busy2', 'busy'); self.chat('idle', 'idle'); self.chat('asks', 'waiting'); self.chat('closed')
        self.chat('dead', 'busy', pid=2 ** 30); self.chat('limit', error='rate_limit', age=7200); self.chat('limit-old', error='rate_limit', age=9 * 86400); self.chat('limit-week', error='rate_limit', age=5 * 86400)
        self.chat('helper', 'idle'); d = self.p / 'helper' / 'subagents'; d.mkdir(parents=True); (d / 'a.jsonl').write_text('{}')
        task = '<scheduled-task name="watch" file="x">'
        self.chat('task-new', first=task, age=60); self.chat('task-old', first=task, error='rate_limit', age=3600)
        self.chat('task-last', first=task.replace('watch', 'mail'), error='rate_limit', age=3600)
        got = S.stopped_sessions()
        self.assertEqual({g[0] for g in got}, {'busy', 'busy2', 'limit', 'limit-week', 'helper', 'task-last'})
        self.assertIn(('busy', 'C:\\w', 'acceptEdits'), got)
    def test_a_notice_after_the_limit(self):                         # 2026-12-23: this chat slept on
        self.chat('n', error='rate_limit')
        with open(self.p / 'n.jsonl', 'a') as f:
            for x in ({'type': 'user', 'message': {'content': '<task-notification>a helper failed</task-notification>'}}, {'type': 'assistant', 'message': {'model': '<synthetic>', 'content': []}, 'timestamp': '2099-01-01T00:00:00Z'}): f.write(json.dumps(x) + '\n')
        self.assertEqual({g[0] for g in S.stopped_sessions()}, {'n'})
    def test_limit_and_all_stopped_switches_at_once(self):
        """2026-12-23: notices and forgotten background commands of stopped chats held the switch back for ever"""
        import badge as b, importlib, shutil
        b = importlib.reload(b); self.addCleanup(importlib.reload, b); b.PROJECTS = self.home / '.claude/projects'; ids = lambda: b.busy()
        self.assertFalse(ids())                                                                                   # no chat at all
        self.chat('lim', 'busy', error='rate_limit')                                                              # stopped, still called busy, with a stale command
        with open(self.p / 'lim.jsonl', 'a') as f: f.write(json.dumps({'type': 'user', 'message': {'content': '<task-notification>still running</task-notification>'}}) + '\n')
        self.chat('idle', 'idle'); self.chat('asks', 'waiting'); self.chat('stuck', 'busy', age=700); self.chat('old', age=100)
        self.assertFalse(ids(), 'only stopped, idle, waiting and stuck chats: nothing holds the switch')
        for name, kw in (('works', {'status': 'busy'}), ('long-step', {'status': 'busy', 'age': 300}), ('no-note', {})):   # really answering, a long step, a chat of an older version
            self.chat(name, **kw); self.assertTrue(ids(), name); (self.p / f'{name}.jsonl').unlink()
        self.assertFalse(ids())
        shutil.rmtree(S.HOME, ignore_errors=True); signin('A'); R('save', 'One'); R('add', 'Two'); signin('B'); R('save', 'Two'); R('switch', 'One')
        b.WAIT = S.HOME / 'waiting.json'; started = []; old = S.detach; S.detach = lambda a: started.append(a); self.addCleanup(setattr, S, 'detach', old)
        full = {'One': {'percent': 100, 'resets': '', 'seen': 'x'}, 'Two': {'percent': 10}}
        self.chat('works', 'busy'); b._last_auto[0] = 0; b.auto_switch('One', full); self.assertEqual(started, [])     # one still answers: wait
        (self.p / 'works.jsonl').unlink(); b.auto_switch('One', full); self.assertEqual(started, [['switch', 'Two']])    # at the very next look
        started.clear(); b._last_auto[0] = 0; st = S.state; S.state = lambda: {**st(), 'ended': ['Two']}; self.addCleanup(setattr, S, 'state', st)
        b.auto_switch('One', full); self.assertEqual(started, []); self.assertTrue(b.WAIT.exists())                   # its sign-in has ended: never to a login page
    def test_switch_at_95(self):
        """2026-12-24: a fresh account at hand: all are told, all stop, then the switch, and it wakes those that stopped for it"""
        import badge as b, importlib, shutil, datetime as D
        b = importlib.reload(b); self.addCleanup(importlib.reload, b); b.PROJECTS = self.home / '.claude/projects'
        shutil.rmtree(S.HOME, ignore_errors=True); signin('A'); R('save', 'One'); R('add', 'Two'); signin('B'); R('save', 'Two'); R('switch', 'One')
        b.WAIT = S.HOME / 'waiting.json'; b.USAGE = S.HOME / 'usage.json'; did = []; d = S.HOME / 'primed'; about = d / 'about.json'
        for n, f in (('detach', did.append), ('resume', lambda i, t: did.append(i[0]))): self.addCleanup(setattr, S, n, getattr(S, n)); setattr(S, n, f)
        later = (D.datetime.now() + D.timedelta(hours=1)).isoformat(); past = (D.datetime.now() - D.timedelta(hours=1)).isoformat(); m = lambda h, w, at=later: {'hourly': {'percent': h, 'resets_at': at}, 'weekly': {'percent': w, 'resets_at': at}}
        def look(one, two): did.clear(); b._last_auto[0] = 0; b.USAGE.write_text(json.dumps({'One': one, 'Two': two})); b.prime('One'); return about.exists()
        self.assertFalse(look(m(94, 94), m(1, 1)))                                                                # below 95: nothing
        for two in (m(95, 1), m(1, 95)): self.assertFalse(look(m(96, 1), two))                                    # nowhere to go: nobody stops
        st = S.state; S.state = lambda: {**st(), 'ended': ['Two']}; self.assertFalse(look(m(96, 1), m(1, 1))); S.state = lambda: {**st(), 'autoSwitch': False}; self.assertFalse(look(m(96, 1), m(1, 1))); S.state = st
        for one in (m(95, 1), m(1, 95)): self.assertTrue(look(one, m(94, 94))); shutil.rmtree(d)                   # either meter counts
        self.assertTrue(look(m(96, 1), m(100, 1, past))); self.assertEqual(json.loads(about.read_text()), {'from': 'One', 'to': 'Two', 'percent': 96}); self.assertEqual(did, [])      # a reset that has passed is room; the first look only tells
        self.chat('works', 'busy'); look(m(96, 1), m(1, 1)); self.assertEqual(did, []); (self.p / 'works.jsonl').unlink()                          # one answers
        self.chat('saved', 'idle'); self.chat('done', 'idle'); h = self.p / 'saved/subagents'; h.mkdir(parents=True); (h / 'a.jsonl').write_text('{}')
        look(m(96, 1), m(1, 1)); self.assertEqual(did, [])                                                        # its chat is quiet, but a helper works
        t = S.time.time() - 200; os.utime(h / 'a.jsonl', (t, t)); (d / 'saved.stopped').touch()
        look(m(96, 1), m(1, 1)); self.assertEqual(did, [['switch', 'Two']]); b.prime('One'); self.assertEqual(len(did), 1)                         # all quiet: once
        self.assertEqual({g[0] for g in S.stopped_sessions()}, {'saved'})                                         # who had finished before sleeps on
        self.chat('works', 'busy'); look(m(98, 1), m(1, 1)); self.assertEqual(did, []); look(m(99, 1), m(1, 1)); self.assertEqual(did, [['switch', 'Two']]); look(m(1, 99), m(1, 1)); self.assertEqual(did, [['switch', 'Two']])      # at 99% nobody is waited for
        self.assertEqual({g[0] for g in S.stopped_sessions()}, {'saved', 'works'}); (self.p / 'works.jsonl').unlink(); (self.home / '.claude/sessions/works.json').unlink()
        self.assertTrue(look(m(94, 1), m(1, 1))); self.assertNotIn('saved', did)                                  # 2026-12-24: a reading that wobbles cancels nothing
        did.clear(); b.prime(None); self.assertTrue(about.exists()); self.assertEqual(did, [])                    # nor does an account name that cannot be read for a moment
        self.assertFalse(look(m(2, 1), m(1, 1))); self.assertEqual(did, ['saved']); self.assertFalse(d.exists())  # room again without a switch: woken here
    def test_wakes_only_in_the_app(self):
        """2026-12-24: woken with a hidden claude -p, chats ran unseen and twice"""
        import shutil, subprocess as P
        self.assertNotIn("'-p'", Path(S.__file__).read_text('utf-8')); shutil.rmtree(S.HOME, ignore_errors=True)
        keep = {n: getattr(S, n) for n in ('detach', 'open_link')}; self.addCleanup(lambda: [setattr(S, n, v) for n, v in keep.items()]); S.detach = lambda a: None; opened = []
        idle = P.Popen([sys.executable, '-c', 'import time; time.sleep(60)']); self.addCleanup(idle.kill); term = P.Popen([sys.executable, '-c', 'import time; time.sleep(60)']); self.addCleanup(term.kill)
        def note(sid, status, pid, entry='claude-desktop'): (self.home / f'.claude/sessions/{pid}.json').write_text(json.dumps({'pid': pid, 'sessionId': sid, 'status': status, 'entrypoint': entry}))
        def link(sid):
            opened.append(sid)
            if sid != 'broken' and opened.count(sid) == (2 if sid == 'slow' else 1): (S.HOME / f'wake/{sid}.txt').unlink()          # the hook of the opened chat takes the note
        S.open_link = link; note('idle', 'idle', idle.pid); note('busy', 'busy', os.getpid()); note('term', 'idle', term.pid, 'cli')
        for sid in ('idle', 'busy', 'term', 'slow', 'broken', 'closed'): S.resume((sid, None, None), 'Claude was reopened. Continue the work where you left off.')
        text = (S.HOME / 'wake/closed.txt').read_text('utf-8'); self.assertTrue(text.startswith('Claude was reopened.') and 'without asking first' in text, text)
        S.wake_all(tries=2, wait=1)
        self.assertEqual({s: opened.count(s) for s in set(opened)}, {'idle': 1, 'slow': 2, 'broken': 2, 'closed': 1}); self.assertIsNone(idle.poll()); self.assertIsNone(term.poll())      # 2026-12-24: ending an idle chat showed a crash in the app
        self.assertEqual([f.stem for f in (S.HOME / 'wake').iterdir()], ['broken']); self.assertFalse((S.HOME / 'waking').exists())                # its note stays: it wakes when it is clicked
        opened.clear(); (S.HOME / 'waking').touch(); S.wake_all(); self.assertEqual(opened, [])                                                # one waker at a time
    def test_marks_and_archived_chats(self):
        import shutil
        shutil.rmtree(S.HOME, ignore_errors=True); keep = S.DATA; self.addCleanup(setattr, S, 'DATA', keep); S.DATA = self.home / 'data'; d = S.DATA / 'claude-code-sessions/a/b'; d.mkdir(parents=True); m = S.HOME / 'marks'; m.mkdir(parents=True)
        for sid, archived, mark, kw in (('on', 0, 'on', {}), ('done', 0, 'off', {}), ('nomark', 0, '', {}), ('gone', 1, 'on', {}), ('gone-limit', 1, 'on', {'error': 'rate_limit'}), ('gone-busy', 1, 'on', {'status': 'busy'}), ('limit-off', 0, 'off', {'error': 'rate_limit'}),
                ('limit', 0, '', {'error': 'rate_limit'}), ('busy-off', 0, 'off', {'status': 'busy'}), ('asks', 0, 'on', {'status': 'waiting'}), ('stranger', None, 'on', {})):
            self.chat(sid, **kw); mark and (m / f'{sid}.txt').write_text(mark)
            if archived is not None: (d / f'local_{sid}.json').write_text(json.dumps({'cliSessionId': sid, 'isArchived': bool(archived)}))
        self.assertEqual({g[0] for g in S.stopped_sessions()}, {'on', 'limit', 'busy-off'})
        det, S.detach = S.detach, lambda a: None; self.addCleanup(setattr, S, 'detach', det); opened = []; ol, S.open_link = S.open_link, opened.append; self.addCleanup(setattr, S, 'open_link', ol)
        S.resume(('gone', None, None), 'x'); S.wake_all(tries=1, wait=0); self.assertEqual(opened, []); self.assertFalse((S.HOME / 'wake/gone.txt').exists())      # archived while it waited
    def test_only_to_a_free_account_of_many(self):
        import badge as b, importlib, shutil, datetime as D
        b = importlib.reload(b); self.addCleanup(importlib.reload, b); b.PROJECTS = self.home / '.claude/projects'; shutil.rmtree(S.HOME, ignore_errors=True)
        signin('A'); R('save', 'One')
        for n, a in (('Two', 'B'), ('Three', 'C'), ('Four', 'D')): R('add', n); signin(a); R('save', n)
        R('switch', 'One'); b.WAIT = S.HOME / 'waiting.json'; b.USAGE = S.HOME / 'usage.json'; did = []; det, S.detach = S.detach, did.append; self.addCleanup(setattr, S, 'detach', det)
        at = lambda h: (D.datetime.now() + D.timedelta(hours=h)).isoformat(); m = lambda h, w, t=1, tw=50: {'hourly': {'percent': h, 'resets_at': at(t)}, 'weekly': {'percent': w, 'resets_at': at(tw)}}
        self.assertEqual(b.fresh('One', {'Two': m(60, 1), 'Three': m(20, 30), 'Four': m(0, 94)}), 'Three')          # the emptiest, by its fullest meter
        self.assertEqual(b.fresh('One', {'Two': m(97, 1), 'Three': m(1, 100), 'Four': m(100, 50, -1)}), 'Four')     # its 5 hours are over
        self.assertIsNone(b.fresh('One', {'Two': m(97, 1), 'Three': m(1, 100, -1)}))                                # nearly full, full week, never read: not free
        full = {n: m(100, 50, h) for n, h in (('One', 3), ('Two', 4), ('Three', 2), ('Four', 5))}
        b._last_auto[0] = 0; b.auto_switch('One', full); self.assertEqual(did, []); self.assertTrue(b.WAIT.exists())  # all full: it waits
        b.USAGE.write_text(json.dumps(full)); b.prime('One'); b.check_wait('One'); self.assertEqual(did, [])
        full['Two'] = m(3, 50); b.USAGE.write_text(json.dumps(full)); b.prime('One'); self.assertEqual(did, [['switch', 'Two']])      # another one than the awaited has room first: at the next look
        b.check_wait('Two'); self.assertFalse(b.WAIT.exists()); self.assertEqual(len(did), 1)
    def test_tasks_end_and_jobs_go_on(self):
        import subprocess as P, psutil
        code = "import subprocess,sys,time; a=[subprocess.Popen([sys.executable,'-c','import time; time.sleep(60)']) for _ in range(2)]; print(a[0].pid,a[1].pid,flush=True); time.sleep(60)"
        chat = P.Popen([sys.executable, '-c', code], stdout=P.PIPE, text=True); self.addCleanup(lambda: [k.kill() for k in psutil.Process(chat.pid).children(recursive=True)] and chat.kill()); task, job = map(int, chat.stdout.readline().split())
        (self.home / f'.claude/sessions/{chat.pid}.json').write_text(json.dumps({'pid': chat.pid, 'sessionId': 'x', 'status': 'busy', 'entrypoint': 'claude-desktop'})); (self.home / '.claude/jobs').mkdir(); (self.home / '.claude/jobs/registry.json').write_text(json.dumps({'j': {'pid': job}}))
        got = {p.pid for p in REAL_TASKS()}; self.assertIn(task, got); self.assertNotIn(job, got); self.assertNotIn(chat.pid, got)
    def test_restart_wakes_each_once(self):
        log = []; names = ('stopped_sessions', 'close_app', 'open_app', 'sync_chats', 'resume', 'session_info', 'OUTBOX')
        old = {n: getattr(S, n) for n in names}; self.addCleanup(lambda: [setattr(S, n, v) for n, v in old.items()])
        import shutil; shutil.rmtree(S.HOME, ignore_errors=True); signin('A'); R('save', 'One'); R('add', 'Two'); signin('B')
        S.OUTBOX = S.HOME / 'outbox.json'; S.tell('b', 'own words'); S.session_info = lambda s: (s, None, None)
        S.stopped_sessions = lambda: (log.append('list'), [('a', None, None), ('b', None, None), ('c', None, None)])[1]
        S.close_app = lambda: log.append('close'); S.open_app = lambda: log.append('open'); S.sync_chats = lambda: ''
        S.resume = lambda s, text: log.append((s[0], 'own' if text == 'own words' else 'std'))
        self.assertEqual(S.main(['--here', 'switch', 'One']), 0)          # no flag needed: tray and window clicks count too
        self.assertEqual(log, ['list', 'close', 'open', ('b', 'own'), ('a', 'std'), ('c', 'std')])
        log.clear(); S.stopped_sessions = lambda: 1 / 0                   # a broken list never blocks the switch
        self.assertEqual(S.main(['--here', 'switch', 'Two']), 0); self.assertEqual(log, ['close', 'open'])

class HookTests(unittest.TestCase):
    def test_hook_reacts_only_to_connection_failures(self):
        import subprocess as sp
        h = str(Path.home() / '.claude' / 'hooks' / 'ensure_browser.py')
        ok = sp.run([sys.executable, h], input=json.dumps({'tool_response': 'Clicked on element'}), capture_output=True, text=True)
        self.assertEqual(ok.stdout, '')

class LookTests(unittest.TestCase):
    def test_claude_path_only(self):
        from claude_look import is_claude_path as c
        self.assertTrue(c(r'C:\Program Files\WindowsApps\Claude_1.0_x64__abc\app\claude.exe'))
        self.assertTrue(c(r'C:\Users\u\AppData\Local\AnthropicClaude\claude.exe'))
        self.assertFalse(c(r'C:\Users\u\.local\bin\claude.exe'))
        self.assertFalse(c(''))

class ZLast(unittest.TestCase):
    def test_nothing_strange_was_touched(self): self.assertEqual(STRAY, [])      # some callers swallow the refusal

unittest.main(verbosity=1)
