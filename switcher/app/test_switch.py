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
REAL_INFO = S.session_info; REAL_DETACH = S.detach; REAL_WINDOW = S.window_open; S.window_open = lambda: bool(S.app_pids())      # the pretend Claude has no window
import psutil
STRAY = []
def only_own(real):
    def end(p, *a):
        if os.getpid() not in [q.pid for q in p.parents()]: STRAY.append(f'{p.pid} {p.name()}'); raise AssertionError(f'a test wanted to end a program that is not its own: {STRAY[-1]}')
        return real(p, *a)
    return end
psutil.Process.kill, psutil.Process.terminate = only_own(psutil.Process.kill), only_own(psutil.Process.terminate)
R = lambda *a: S.main(list(a) + ['--no-restart'])

class T(unittest.TestCase):
    def test_flow(self):
        signin('A')
        self.assertEqual(R('save', 'Zeta'), 0)
        self.assertEqual(R('add', 'Alfa'), 0)
        self.assertEqual(who(), (None, None, None, 'keep'))          # empty sign-in, other settings kept
        signin('B', extra='changed-while-B')
        self.assertEqual(R('switch', 'Zeta'), 0)                  # B auto-saved on leaving
        self.assertEqual(who(), ('COOKIE-A', 'T2-A', 'U-A', 'changed-while-B'))
        signin('A2', extra='x', uuid='A')                            # token refresh while on Zeta: same account, new token
        self.assertEqual(R('switch', 'Alfa'), 0)
        self.assertEqual(who(), ('COOKIE-B', 'T2-B', 'U-B', 'x'))
        self.assertEqual(R('switch', 'Zeta'), 0)
        self.assertEqual(who()[:3], ('COOKIE-A2', 'T2-A2', 'U-A'))   # newest copy came back
        self.assertEqual(S.accounts(), ['Alfa', 'Zeta']); self.assertEqual(S.state()['current'], 'Zeta')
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
    def two(self): signin('A'); R('save', 'Alfa'); R('add', 'Zeta'); signin('B'); R('save', 'Zeta')
    def test_signed_in_by_hand(self):                                # 2026-12-23: the note said Alfa, Claude was on Zeta
        self.two(); s = S.state(); s['current'] = 'Alfa'; S.put_state(s)
        self.assertEqual(S.state()['current'], 'Zeta')
        S.heal(); self.assertEqual(json.loads((S.HOME / 'state.json').read_text())['current'], 'Zeta')
        s['current'] = 'Alfa'; S.put_state(s)
        self.assertEqual(R('switch', 'Zeta'), 1); self.assertEqual(R('switch', 'Alfa'), 0)
        self.assertEqual((self.saved('Alfa'), self.saved('Zeta'), who()[2]), ('U-A', 'U-B', 'U-A'))
    def test_logged_out_by_hand(self):                               # 2026-12-23: Log out ended the sign-in, the saved copy led to the login page
        self.two(); R('switch', 'Alfa'); signin('B'); S.heal(); ended = lambda: S.json.loads(S.run('json', '', False))['ended']
        self.assertEqual(ended(), ['Alfa'])
        self.assertEqual(R('switch', 'Alfa'), 0); signin('A'); S.heal(); self.assertEqual(R('switch', 'Zeta'), 0); self.assertEqual(ended(), [])
        (S.HOME / 'switching').touch(); signin('A'); S.heal(); self.assertEqual(ended(), []); (S.HOME / 'switching').unlink()      # a switch at work is no log-out
    def test_a_stranger_signed_in(self):
        self.two(); signin('C'); self.assertIsNone(S.state()['current'])
        self.assertEqual(R('switch', 'Alfa'), 1); self.assertEqual(who()[2], 'U-C')      # C would be lost
        self.assertEqual(R('save', 'Alfa'), 1); self.assertEqual(self.saved('Alfa'), 'U-A')
        R('save', 'Third'); self.assertEqual(R('switch', 'Alfa'), 0); self.assertEqual(self.saved('Third'), 'U-C')
    def test_added_but_an_old_account_signed_in(self):
        self.two(); R('add', 'New'); signin('A'); self.assertEqual(S.state()['current'], 'Alfa')
        self.assertEqual(R('switch', 'Zeta'), 0); self.assertNotIn('New', S.accounts())
    def test_a_broken_swap_goes_back(self):
        self.two(); real = S.write_config
        def boom(c): raise PermissionError(32, 'in use')
        S.write_config = boom
        try: self.assertEqual(R('switch', 'Alfa'), 1)
        finally: S.write_config = real
        self.assertEqual((who()[0], who()[2], S.state()['current']), ('COOKIE-B', 'U-B', 'Zeta'))
    def test_restart_always_brings_claude_back(self):
        self.two(); keep = {n: getattr(S, n) for n in ('app_pids', 'close_app', 'open_app', 'stopped_sessions', 'resume', 'sync_chats')}; seen = []
        pids = [[1, 2]]
        def half(): pids[0] = [2]; raise S.Fail('Claude would not close')
        S.app_pids = lambda: pids[0]; S.open_app = lambda: seen.append('open'); S.stopped_sessions = lambda: [('sid', '', '')]; S.resume = lambda s, t, own=False: seen.append('woke'); S.sync_chats = lambda: ''
        try:
            S.close_app = half; self.assertEqual(S.main(['switch', 'Alfa', '--here']), 1); self.assertEqual(seen, ['open', 'woke']); self.assertEqual(who()[2], 'U-B')
            seen.clear(); pids[0] = [1, 2]
            def no(): raise S.Fail('Claude would not close')
            S.close_app = no; self.assertEqual(S.main(['switch', 'Alfa', '--here']), 1); self.assertEqual(seen, [])
            S.close_app = lambda: None; self.assertEqual(S.main(['switch', 'Alfa', '--here']), 0); self.assertEqual(seen, ['open', 'woke']); self.assertEqual(who()[2], 'U-A')
            (S.HOME / 'switching').touch(); seen.clear(); self.assertEqual(S.main(['switch', 'Zeta', '--here']), 1); self.assertEqual(seen, [])
            os.utime(S.HOME / 'switching', (1, 1)); self.assertEqual(S.main(['switch', 'Zeta', '--here']), 0); self.assertFalse((S.HOME / 'switching').exists())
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
        ui = __import__('api' if S.POSIX else 'ui'); api = ui.Api(); spawned = []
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
        import usage_store; self.b = badge; badge.USAGE = usage_store.USAGE = S.HOME / 'usage.json'
    def test_only_a_real_reading_counts(self):
        import datetime as D, usage_store as u
        at = D.datetime.now() + D.timedelta(hours=2)
        for p, r, want in ((66, at, 66), (100, at, 100), (2, at, 2), (100, None, 2), (100, at, 100)):      # a full reading without its reset time is an old one (2026-12-24)
            u.save('Q', '', p, '5-hour', 'x' if r else None, r); self.assertEqual(json.loads(self.b.USAGE.read_text())['Q']['percent'], want)
    def test_room_left(self):
        import datetime as D
        at = lambda **k: (D.datetime.now() + D.timedelta(**k)).isoformat(); free = lambda e: self.b.blocked_until(e) is None
        self.assertTrue(free(None)); self.assertTrue(free({'percent': 99})); self.assertTrue(free({'percent': 100, 'resets_at': at(minutes=-5)}))
        self.assertFalse(free({'percent': 100, 'resets_at': at(hours=2)})); self.assertFalse(free({'percent': 100}))      # unknown: never guess free

def full():
    (S.HOME / 'state.json').write_text(json.dumps({'current': 'Zeta'})); (S.HOME / 'usage.json').write_text(json.dumps({'Zeta': {'percent': 100, 'hourly': {'percent': 100, 'resets_at': '2099-01-01T00:00'}}}))

class WaitTests(unittest.TestCase):
    def test_outbox_queues(self):
        import shutil; shutil.rmtree(S.HOME, ignore_errors=True); S.HOME.mkdir(parents=True)
        S.OUTBOX = S.HOME / 'outbox.json'; S.session_info = lambda sid: (sid, None, None) if sid != 'nobody' else None
        full(); S.tell('abc', 'hi'); S.tell('def', 'yo')
        self.assertEqual([m['session'] for m in json.loads(S.OUTBOX.read_text())], ['abc', 'def'])
        sent = []; old = S.resume; S.resume = lambda i, t, own=False: sent.append(t)
        try: S.session_info = lambda sid: (sid, None, None); S.flush_outbox()
        finally: S.resume = old
        self.assertEqual(sent, ['hi', 'yo']); self.assertFalse(S.OUTBOX.exists())
    def test_tell(self):
        """a chat nobody knows is refused; with usage free the words go at once"""
        import shutil; shutil.rmtree(S.HOME, ignore_errors=True); S.HOME.mkdir(parents=True); signin('A'); self.assertEqual(R('save', 'Zeta'), 0)
        S.OUTBOX = S.HOME / 'outbox.json'; S.session_info = lambda sid: (sid, None, None) if sid != 'nobody' else None
        for sid in ('nobody', '', '../x'): self.assertRaises(S.Fail, S.tell, sid, 'hi')
        self.assertFalse(S.OUTBOX.exists()); sent = []; old = S.resume; S.resume = lambda i, t, own=False: sent.append(t)
        try:
            for pct, want in ((100, 'queued for abc'), (10, 'sent to abc')):
                (S.HOME / 'usage.json').write_text(json.dumps({'Zeta': {'percent': pct, 'hourly': {'percent': pct, 'resets_at': '2099-01-01T00:00'}}})); self.assertEqual(S.tell('abc', str(pct)), want)
        finally: S.resume = old
        self.assertEqual(sent, ['100', '10'])
        import badge as b; keep = b.USAGE, b.WAIT; b.USAGE, b.WAIT = S.HOME / 'usage.json', S.HOME / 'waiting.json'; S.resume = lambda i, t, own=False: sent.append(t)
        try:
            b.USAGE.unlink(); self.assertEqual(S.tell('abc', 'no reading yet'), 'sent to abc')                 # not known to be full: sent
            full(); self.assertEqual(S.tell('abc', 'later'), 'queued for abc'); b.USAGE.write_text(json.dumps({'Zeta': {'percent': 20, 'hourly': {'percent': 20, 'resets_at': '2099-01-01T00:00'}}})); b.check_wait('Zeta')      # room again: the next look sends it
            self.assertEqual(sent[2:], ['no reading yet', 'later']); self.assertFalse(S.OUTBOX.exists())
        finally: S.resume = old; b.USAGE, b.WAIT = keep
    def test_power_cut(self):
        """the PC goes off between the two halves of a change: the sign-in from before comes back, and no saved account takes the other's cookie"""
        import shutil, subprocess; shutil.rmtree(S.HOME, ignore_errors=True); signin('A'); self.assertEqual(R('save', 'Zeta'), 0); self.assertEqual(R('add', 'Alfa'), 0); signin('B'); self.assertEqual(R('switch', 'Zeta'), 0)
        code = "import sys, os; sys.path.insert(0, sys.argv[1]); import switch as S; S.write_config = lambda c: os._exit(7); S.main(['switch', 'Alfa', '--no-restart'])"
        self.assertEqual(subprocess.run([sys.executable, '-c', code, str(Path(S.__file__).parent)], env=dict(os.environ)).returncode, 7); self.assertEqual(who()[:3], ('COOKIE-B', 'T2-A', 'U-A'))
        self.assertEqual(R('switch', 'Alfa'), 0); self.assertEqual(who()[:3], ('COOKIE-B', 'T2-B', 'U-B')); self.assertEqual(R('switch', 'Zeta'), 0); self.assertEqual(who()[:3], ('COOKIE-A', 'T2-A', 'U-A')); self.assertFalse((S.HOME / 'half-changed').exists())
        self.assertEqual(subprocess.run([sys.executable, '-c', code, str(Path(S.__file__).parent)], env=dict(os.environ)).returncode, 7); real = S.app_pids; cut = S.HOME / 'half-changed'
        try:
            S.app_pids = lambda: [1]; os.utime(cut, (1, 1)); S.heal(); self.assertTrue(cut.exists())            # Claude is open: nothing under its feet
            S.app_pids = lambda: []; S.heal(); self.assertFalse(cut.exists()); self.assertEqual(who()[:3], ('COOKIE-A', 'T2-A', 'U-A'))
        finally: S.app_pids = real
        self.assertEqual(subprocess.run([sys.executable, '-c', code, str(Path(S.__file__).parent)], env=dict(os.environ)).returncode, 7); signin('C')      # after the power cut somebody signs in by hand: that one stays
        self.assertEqual(R('save', 'Gamma'), 0); self.assertEqual(who()[:3], ('COOKIE-C', 'T2-C', 'U-C')); self.assertFalse(cut.exists()); self.assertEqual(R('switch', 'Zeta'), 0); self.assertEqual(who()[:3], ('COOKIE-A', 'T2-A', 'U-A'))
        self.assertEqual(subprocess.run([sys.executable, '-c', code, str(Path(S.__file__).parent)], env=dict(os.environ)).returncode, 7); signin('B')      # ... or by hand as the one it was going to
        self.assertEqual(R('save', 'Alfa'), 0); self.assertEqual(who()[:3], ('COOKIE-B', 'T2-B', 'U-B')); self.assertEqual(R('switch', 'Zeta'), 0); self.assertEqual(who()[:3], ('COOKIE-A', 'T2-A', 'U-A'))
        real = S.shutil.copy2; signin('A')                                  # and stopped while the old one is put back
        with S.all_or_nothing(): signin('B'); (S.HOME / 'half-changed').rename(S.HOME / 'sign')
        (S.HOME / 'sign').rename(cut); n = []
        def stop(a, b): n.append(a); return real(a, b) if len(n) < 2 else 1 / 0
        S.shutil.copy2 = stop
        try: self.assertRaises(ZeroDivisionError, S.put_back)
        finally: S.shutil.copy2 = real
        self.assertTrue(S.mend()); self.assertEqual(who()[:3], ('COOKIE-A', 'T2-A', 'U-A'))
        c = S.DATA / 'config.json'; good = c.read_text(); c.write_text('{half'); self.assertEqual((R('json'), R('switch', 'Alfa')), (0, 1)); c.write_text(good)
    def test_own_words_stay(self):
        """what somebody wrote to a chat waits until the chat hears it; only a mere "go on" may be dropped"""
        import shutil; shutil.rmtree(S.HOME, ignore_errors=True); d = S.HOME / 'wake'; olds = {n: getattr(S, n) for n in ('waker', 'chats', 'live_sessions', 'helpers_work', 'open_link', 'entry')}
        S.waker = lambda: False; S.chats = lambda: {'arch': True}; S.helpers_work = lambda s: False; S.open_link = lambda s: None
        try:
            from concurrent.futures import ThreadPoolExecutor; read = lambda sid: [f.read_text(encoding='utf-8') for f in sorted(d.glob(sid + '.*.own'))]
            for sid in ('busy', 'mere', 'term', 'arch'): S.resume((sid, None, None), 'Claude was reopened. Continue the work where you left off.')
            for sid in ('busy', 'term', 'arch', 'old'): S.resume((sid, None, None), 'one', own=True); S.resume((sid, None, None), 'two', own=True)
            for f in d.glob('old.*'): os.utime(f, (1, 1))
            went = []; S.open_link = went.append; S.live_sessions = lambda: [('busy', 'busy', 1), ('mere', 'busy', 2), ('term', 'idle', 3)]; S.entry = lambda pid: 'cli' if pid == 3 else 'claude-desktop'; S.wake_all(tries=1, wait=0)
            self.assertEqual([read(x) for x in ('busy', 'term', 'arch', 'old')], [['one', 'two']] * 4); self.assertEqual(list(d.glob('*.txt')), []); self.assertEqual(went, [])
            with ThreadPoolExecutor(8) as ex: list(ex.map(lambda i: S.resume(('many', None, None), str(i), own=True), range(200)))      # many at the same moment: none is lost
            self.assertEqual(sorted(map(int, read('many'))), list(range(200))); self.assertEqual(list(d.glob('*.tmp')), [])
            old, S.session_info = S.session_info, lambda s: (s, None, None)
            try: self.assertRaisesRegex(S.Fail, 'archived', S.tell, 'arch', 'x')
            finally: S.session_info = old
        finally: [setattr(S, n, f) for n, f in olds.items()]
    def test_many_letters(self):
        import shutil; from concurrent.futures import ThreadPoolExecutor
        shutil.rmtree(S.HOME, ignore_errors=True); S.HOME.mkdir(parents=True); S.OUTBOX = S.HOME / 'outbox.json'; S.session_info = lambda sid: (sid, None, None); full()
        with ThreadPoolExecutor(12) as ex: list(ex.map(lambda i: S.tell(f's{i}', 'x'), range(24)))
        self.assertEqual(len(json.loads(S.OUTBOX.read_text())), 24); S.OUTBOX.write_text('[{'); S.tell('b', 'y'); self.assertEqual([m['session'] for m in json.loads(S.OUTBOX.read_text())], ['b']); self.assertEqual((S.HOME / 'outbox.damaged').read_text(), '[{')
    def test_stopped_half_way(self):
        """an add that fails changes nothing; a save stopped between its last two steps loses nothing; damaged notes and wrong words are said plainly"""
        import shutil, io, contextlib; shutil.rmtree(S.HOME, ignore_errors=True); signin('A'); self.assertEqual(R('save', 'Zeta'), 0); before = who(); real = S.write_config
        def full(cfg): raise OSError('disk full')
        S.write_config = full
        try: self.assertEqual(R('add', 'Alfa'), 1)
        finally: S.write_config = real
        self.assertEqual((who(), S.state()['current']), (before, 'Zeta'))
        a = S.HOME / 'accounts'; os.replace(a / 'Zeta', a / 'Zeta.old'); shutil.copytree(a / 'Zeta.old', a / 'Zeta.tmp')
        self.assertEqual((S.accounts(), S.state()['current']), (['Zeta'], 'Zeta')); self.assertEqual(R('add', 'Alfa'), 0); signin('B'); self.assertEqual(R('switch', 'Zeta'), 0); self.assertEqual(who(), before)
        for bad in ('R&D', 'a%b', 'x.old', 'x.tmp', 'a^b', 'zeta', 'ZETA', 'Home.'): self.assertEqual(R('add', bad), 1)
        err = io.StringIO()
        with contextlib.redirect_stderr(err): self.assertEqual(R('switch', 'My', 'Work'), 1)
        self.assertIn('switch "My Work"', err.getvalue())
        (S.HOME / 'state.json').write_text('{broken'); s = S.state(); self.assertEqual((s['current'], s['autoSwitch']), ('Zeta', False)); S.heal(); self.assertEqual(R('json'), 0)
        self.assertEqual(R('remove', 'Alfa'), 0); self.assertEqual(S.accounts(), ['Zeta'])
    def test_after_switch_skips_stale_reset_notes(self):
        import shutil; shutil.rmtree(S.HOME, ignore_errors=True); S.HOME.mkdir(parents=True)
        S.OUTBOX = S.HOME / 'outbox.json'; S.session_info = lambda sid: (sid, None, None) if sid != 'nobody' else None
        full(); S.tell('abc', 'Usage reset: the Alfa account reset at 8:50 PM.'); S.tell('abc', 'keep me')
        sent = []; old = S.resume; S.resume = lambda i, t, own=False: sent.append(t)
        try: S.session_info = lambda sid: (sid, None, None); S.flush_outbox(after_switch=True)
        finally: S.resume = old
        self.assertEqual(sent, ['keep me']); self.assertFalse(S.OUTBOX.exists())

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
        self.assertTrue(S.waker()); self.assertFalse(S.waker()); os.utime(S.HOME / 'waking', (1, 1)); self.assertTrue(S.waker())      # one waker at a time; a crashed one is replaced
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
    def test_every_account_gets_the_newest_chat_list(self):
        keep = S.DATA; self.addCleanup(setattr, S, 'DATA', keep); S.DATA = self.home / 'data'; a, b, c = (S.DATA / 'claude-code-sessions' / x for x in ('a/1', 'b/1', 'c/1'))
        def put(d, n, at, text=None, **kw): d.mkdir(parents=True, exist_ok=True); f = d / f'local_{n}.json'; f.write_text(text if text is not None else json.dumps({'sessionId': n, 'title': 'é', **kw}), 'utf-8'); os.utime(f, (at, at))
        get = lambda d, n: json.loads((d / f'local_{n}.json').read_text('utf-8'))
        put(a, 'only', 100, bridgeSessionIds=['A']); self.assertEqual(S.sync_chats(), ''); self.assertEqual(len(list(a.iterdir())), 1)        # one account: nothing to do
        put(b, 'both', 200, v=2, bridgeSessionIds=['B']); put(a, 'both', 100, v=1, bridgeSessionIds=['A']); put(a, 'bad', 300, text='{half'); put(b, 'bad', 100, v=1); put(a, 'lost', 100, text='{'); c.mkdir(parents=True); put(a, 'same', 50, v=1); put(b, 'same', 50, v=2); put(c, 'same', 50, v=3)
        self.assertEqual(S.sync_chats(), '')
        self.assertEqual([get(d, 'both')['v'] for d in (a, b, c)], [2, 2, 2]); self.assertEqual([get(d, 'both')['bridgeSessionIds'] for d in (a, b, c)], [['A'], ['B'], []])      # the link to a phone stays each account's own
        self.assertEqual(get(b, 'only')['title'], 'é'); self.assertEqual(get(b, 'only')['bridgeSessionIds'], []); self.assertEqual(get(a, 'bad')['v'], 1); self.assertEqual((a / 'local_lost.json').read_text(), '{')      # unreadable everywhere: left alone
        self.assertEqual([get(d, 'same')['v'] for d in (a, b, c)], [1, 2, 3]); self.assertEqual({d.joinpath('local_both.json').stat().st_mtime for d in (a, b, c)}, {200}); self.assertEqual(list(S.DATA.rglob('*.synctmp')), [])
        (b / 'local_both.json').unlink(); put(a, 'both', 400, v=3); put(a, 'fresh', 400, v=1)
        for _ in range(3): self.assertEqual(S.sync_chats(), '')
        self.assertFalse((b / 'local_both.json').exists()); self.assertEqual(get(c, 'both')['v'], 3); self.assertEqual(get(b, 'fresh')['v'], 1)      # deleted in one account: it stays away there, also the third time
        (S.HOME / 'chat-lists.json').write_text('{half'); self.assertEqual(S.sync_chats(), ''); self.assertTrue((b / 'local_both.json').exists())      # the note is broken: rather one chat too many than one lost
    def test_reset_wakes_the_marked_chats(self):
        """2026-12-24: no switch by itself any more; when the limit of the account in use resets, the marked chats go on"""
        import badge as b, importlib, shutil, datetime as D
        b = importlib.reload(b); self.addCleanup(importlib.reload, b); shutil.rmtree(S.HOME, ignore_errors=True); S.HOME.mkdir(parents=True); b.WAIT = S.HOME / 'waiting.json'; b.USAGE = S.HOME / 'usage.json'; did = []
        for n, f in (('detach', lambda a: did.append(('PROGRAM', a[0]))), ('resume', lambda i, t, own=False: did.append(i[0]))): self.addCleanup(setattr, S, n, getattr(S, n)); setattr(S, n, f)
        now = D.datetime.now(); at = lambda h: (now + D.timedelta(hours=h)).isoformat(); m = lambda h, w, t=1, tw=50: {'hourly': {'percent': h, 'resets_at': at(t)}, 'weekly': {'percent': w, 'resets_at': at(tw)}}
        marks = S.HOME / 'marks'; marks.mkdir(); [(marks / f'{n}.txt').write_text(v) for n, v in (('open', 'on'), ('done', 'off'))]
        self.chat('open', 'idle'); self.chat('done', 'idle'); self.chat('limit', error='rate_limit')
        def look(use, who='One', later=0):
            did.clear(); b.USAGE.write_text(json.dumps(use))
            if later and b.WAIT.exists(): w = json.loads(b.WAIT.read_text()); w['free_at'] = w.get('free_at', S.time.time()) - later; b.WAIT.write_text(json.dumps(w))
            b.check_wait(who); return sorted(map(str, did))
        self.assertEqual(look({'One': m(50, 50)}), []); self.assertFalse(b.WAIT.exists())                             # never full: nothing to wait for
        self.assertEqual(look({'One': m(100, 50), 'Two': m(0, 0)}), []); self.assertTrue(b.WAIT.exists())             # full, another account free: no switch
        self.assertEqual(look({'One': m(100, 50, -.01)}), []); self.assertEqual(look({'One': m(100, 50, -.01)}), [])  # just reset: two minutes more
        self.assertEqual(look({'One': m(2, 50)}, later=121), ['limit', 'open']); self.assertFalse(b.WAIT.exists()); self.assertEqual(look({'One': m(2, 50)}), [])      # once
        look({'One': m(100, 100, -1)}); self.assertEqual(look({'One': m(100, 100, -1)}, later=999), [])                # the week is still full
        self.assertEqual(look({'One': m(3, 1)}), []); self.assertEqual(look({'One': m(97, 1)}, later=999), []); self.assertNotIn('free_at', json.loads(b.WAIT.read_text()))      # full again before the two minutes were over
        self.assertEqual(look({'One': m(97, 1), 'Two': m(1, 1)}, 'Two'), []); self.assertFalse(b.WAIT.exists())       # changed by hand: that switch woke them
        look({'One': m(100, 1)}); b.USAGE.write_text('broken'); b.check_wait('One'); look({'One': m(1, 1)}, None); self.assertTrue(b.WAIT.exists())      # cannot be read: decide nothing
        b.WAIT.write_text('broken'); self.assertEqual(look({'One': m(1, 1)}), [])
    def test_a_slow_pc_cannot_hold_the_switch(self):                # 2026-12-24: listing the chats took 90 s, the second click was refused without a word
        import time as t
        q = t.time(); self.assertEqual(S.soon(lambda: t.sleep(9), .3, lambda: ['marked']), ['marked']); self.assertLess(t.time() - q, 2)
        self.assertEqual(S.soon(lambda: ['all'], 5, lambda: 0), ['all'])
        for f in ('started', 'switching'):
            S.HOME.mkdir(parents=True, exist_ok=True); (S.HOME / f).touch()
            with self.assertRaisesRegex(S.Fail, 'already'): REAL_DETACH(['switch', 'Two'])
            os.utime(S.HOME / f, (S.time.time() - 200,) * 2)
            if f == 'switching': self.assertRaisesRegex(S.Fail, 'already', REAL_DETACH, ['switch', 'Two'])      # as long as the lock itself holds
            (S.HOME / f).unlink()
        keep = S.app_pids, S.open_app; self.addCleanup(lambda: (setattr(S, 'app_pids', keep[0]), setattr(S, 'open_app', keep[1]))); on = []
        S.app_pids = lambda: on; S.open_app = lambda: on.append(1); self.assertTrue(S.opened(.2)); self.assertEqual(on, [1])      # it did not come up: opened again
        on.clear(); S.open_app = lambda: None; self.assertFalse(S.opened(.1))
        S.app_pids = lambda: [os.getpid()]; self.assertFalse(REAL_WINDOW())      # a program without a window is not an open Claude

    def test_at_100_the_program_changes_the_account(self):          # owner 2026-12-24: models work up to 100%, the code does the rest
        import badge as B, datetime as D
        did, now = [], D.datetime.now(); soon = (now + D.timedelta(hours=2)).isoformat(); past = (now - D.timedelta(hours=1)).isoformat()
        m = lambda h, w=10, r=soon: {'hourly': {'percent': h, 'resets_at': r}, 'weekly': {'percent': w, 'resets_at': soon}}
        d = Path(tempfile.mkdtemp()); st = {'current': 'A'}
        for o, n, v in ((B, 'USAGE', d / 'u.json'), (B, 'WAIT', d / 'w.json'), (B, 'answering', lambda: False), (S, 'state', lambda: dict(st)), (S, 'accounts', lambda: ['A', 'B', 'C']), (S, 'run_checks', lambda *a: None), (S, 'detach', lambda a: did.append(a))):
            self.addCleanup(setattr, o, n, getattr(o, n)); setattr(o, n, v)
        def look(**u): did.clear(); B.TRIED[0] = 0; (d / 'u.json').write_text(json.dumps(u)); B.check_wait('A'); return did[0][1] if did else None
        self.assertIsNone(look(A=m(99), B=m(0)))                                   # 99% is used up first
        self.assertEqual(look(A=m(100), B=m(50), C=m(20)), 'C')                    # the emptiest one
        self.assertEqual(look(A=m(10, 100), B=m(50)), 'B')                         # the week counts too
        self.assertIsNone(look(A=m(100), B=m(100)))                                # nobody free: waits
        self.assertEqual(look(A=m(100), B=m(100, r=past)), 'B')                    # and goes once its reset has passed
        ago = lambda **k: (D.datetime.now() - D.timedelta(**k)).isoformat()
        for r, to in ((ago(seconds=1), None), (ago(minutes=4, seconds=50), None), (ago(minutes=5, seconds=1), 'B')): self.assertEqual(look(A=m(100), B=m(100, r=r)), to, r)      # 5 minutes after it, not earlier
        self.assertEqual(look(A=m(100), B=m(100, r=ago(minutes=1)), C=m(80)), 'C')      # meanwhile another one with room is taken at once
        self.assertEqual(look(A=m(100), B=m(40, r=ago(minutes=1))), 'B')           # it was never full: nothing to wait for
        self.assertIsNone(look(A=m(100), B=m(0, 97)))                              # its week is nearly full
        self.assertIsNone(look(A=m(100)))                                          # never measured: not known to be free
        self.assertIsNone(look(A=m(100, r=past), B=m(0)))                          # its own reset has passed
        look(A=m(96), B=m(0)); look(A=m(92), B=m(0)); self.assertNotIn('free_at', json.loads((d / 'w.json').read_text()))      # a wobble is no reset (2026-12-24)
        look(A=m(3), B=m(0)); self.assertIn('free_at', json.loads((d / 'w.json').read_text()))
        st['ended'] = ['B']; self.assertIsNone(look(A=m(100), B=m(0))); st.pop('ended')      # never to a login page
        st['autoSwitch'] = False; self.assertIsNone(look(A=m(100), B=m(0))); st.pop('autoSwitch')
        B.answering = lambda: True; self.assertIsNone(look(A=m(100), B=m(0))); B.answering = lambda: False
        look(A=m(100), B=m(0)); did.clear(); B.check_wait('A'); self.assertEqual(did, [])      # once, not at every scan

    def test_restart_wakes_each_once(self):
        log = []; names = ('stopped_sessions', 'close_app', 'open_app', 'sync_chats', 'resume', 'session_info', 'OUTBOX')
        old = {n: getattr(S, n) for n in names}; self.addCleanup(lambda: [setattr(S, n, v) for n, v in old.items()])
        import shutil; shutil.rmtree(S.HOME, ignore_errors=True); signin('A'); R('save', 'One'); R('add', 'Two'); signin('B')
        S.OUTBOX = S.HOME / 'outbox.json'; S.session_info = lambda s: (s, None, None); S.OUTBOX.write_text(json.dumps([{'session': 'b', 'text': 'own words'}]))
        S.stopped_sessions = lambda: (log.append('list'), [('a', None, None), ('b', None, None), ('c', None, None)])[1]
        S.close_app = lambda: log.append('close'); S.open_app = lambda: log.append('open'); S.sync_chats = lambda: ''
        S.resume = lambda s, text, own=False: log.append((s[0], 'own' if text == 'own words' else 'std'))
        self.assertEqual(S.main(['--here', 'switch', 'One']), 0)          # no flag needed: tray and window clicks count too
        self.assertEqual(log, ['list', 'close', 'open', ('b', 'own'), ('a', 'std'), ('b', 'std'), ('c', 'std')])
        log.clear(); S.stopped_sessions = lambda: 1 / 0                   # a broken list never blocks the switch
        self.assertEqual(S.main(['--here', 'switch', 'Two']), 0); self.assertEqual(log, ['close', 'open'])

class HookTests(unittest.TestCase):
    def test_hook_reacts_only_to_connection_failures(self):
        import subprocess as sp
        h = str(Path.home() / '.claude' / 'hooks' / 'ensure_browser.py')
        ok = sp.run([sys.executable, h], input=json.dumps({'tool_response': 'Clicked on element'}), capture_output=True, text=True)
        self.assertEqual(ok.stdout, '')

@unittest.skipIf(S.POSIX, 'the look of a Windows window')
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
