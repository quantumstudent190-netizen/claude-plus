import json, os, sys, tempfile, unittest
from pathlib import Path
tmp = Path(tempfile.mkdtemp()); os.environ['CLAUDE_SWITCH_DATA'] = str(tmp / 'data'); os.environ['CLAUDE_SWITCH_HOME'] = str(tmp / 'home')
sys.path.insert(0, str(Path(__file__).parent)); import switch as S

def signin(acct, extra='keep'):
    d = S.DATA; (d / 'Network').mkdir(parents=True, exist_ok=True)
    (d / 'Network/Cookies').write_bytes(b'COOKIE-' + acct.encode()); (d / 'Network/Cookies-journal').write_bytes(b'J-' + acct.encode())
    cfg = json.loads((d / 'config.json').read_text()) if (d / 'config.json').exists() else {}
    cfg.update({'oauth:tokenCache': 'T1-' + acct, 'oauth:tokenCacheV2': 'T2-' + acct, 'lastKnownAccountUuid': 'U-' + acct, 'lastActiveOrgUuid': 'O-' + acct, 'other': extra})
    (d / 'config.json').write_text(json.dumps(cfg))
def who():
    cfg = json.loads((S.DATA / 'config.json').read_text())
    return (S.DATA / 'Network/Cookies').read_bytes().decode() if (S.DATA / 'Network/Cookies').exists() else None, cfg.get('oauth:tokenCacheV2'), cfg.get('lastKnownAccountUuid'), cfg.get('other')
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
        signin('A2', extra='x')                                      # token refresh while on Quantum
        self.assertEqual(R('switch', 'Ablit'), 0)
        self.assertEqual(who(), ('COOKIE-B', 'T2-B', 'U-B', 'x'))
        self.assertEqual(R('switch', 'Quantum'), 0)
        self.assertEqual(who()[:3], ('COOKIE-A2', 'T2-A2', 'U-A2'))   # newest copy came back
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
class BrowserExtTests(unittest.TestCase):
    """The Claude extension's sign-in follows the account. Browsers are never really closed here."""
    def setUp(self):
        import shutil, browser_ext as B
        for d in (S.HOME, S.DATA): shutil.rmtree(d, ignore_errors=True)
        self.B = B; self.root = tmp / 'browsers'; shutil.rmtree(self.root, ignore_errors=True)
        os.environ['CLAUDE_SWITCH_BROWSERS'] = str(self.root)
        self.closed = []; B.close_browsers = lambda exes: self.closed.append(sorted(exes)) or {}; B.reopen = lambda paths: None
        def profile(sub, name, ext=True):
            p = self.root / sub / name; p.mkdir(parents=True)
            if ext: (p / 'Extensions' / B.EXT_ID / '1.0').mkdir(parents=True)
            return p
        self.comet = profile(r'Perplexity\Comet\User Data', 'Default')
        self.chrome2 = profile(r'Google\Chrome\User Data', 'Profile 2')
        profile(r'Google\Chrome\User Data', 'Default', ext=False)               # no extension: never touched
    def login(self, prof, who):
        d = prof / self.B.STORE; d.mkdir(parents=True, exist_ok=True); (d / '000003.log').write_bytes(b'TOKEN-' + who.encode())
    def ext(self, prof):
        f = prof / self.B.STORE / '000003.log'
        return f.read_bytes().decode() if f.exists() else None

    def test_finds_only_profiles_with_the_extension(self):
        self.assertEqual(sorted((l, p.name) for l, _, p in self.B.profiles()), [('Chrome', 'Profile 2'), ('Comet', 'Default')])
        self.assertEqual(self.B.names(), ['Chrome', 'Comet'])

    def test_extension_follows_the_account(self):
        signin('A'); self.login(self.comet, 'A'); self.login(self.chrome2, 'A')
        self.assertEqual(R('save', 'One'), 0)
        self.assertEqual(R('sync', 'on'), 0)
        self.assertTrue(json.loads(S.run('json', '', False))['syncBrowser'])
        self.assertEqual(R('add', 'Two'), 0)                                  # new account: extension starts signed out
        self.assertEqual((self.ext(self.comet), self.ext(self.chrome2)), (None, None))
        signin('B'); self.login(self.comet, 'B'); self.login(self.chrome2, 'B')
        self.assertEqual(R('switch', 'One'), 0)
        self.assertEqual((self.ext(self.comet), self.ext(self.chrome2)), ('TOKEN-A', 'TOKEN-A'))
        self.assertEqual(R('switch', 'Two'), 0)
        self.assertEqual((self.ext(self.comet), self.ext(self.chrome2)), ('TOKEN-B', 'TOKEN-B'))
        self.assertIn(['chrome.exe', 'comet.exe'], self.closed)

    def test_sync_off_leaves_the_extension_alone(self):
        signin('A'); self.login(self.comet, 'A')
        R('save', 'One'); R('add', 'Two'); signin('B')
        self.assertEqual(R('switch', 'One'), 0)
        self.assertEqual(self.ext(self.comet), 'TOKEN-A'); self.assertEqual(self.closed, [])
        self.assertEqual(R('sync', 'maybe'), 1)                               # refused by name

    def test_save_keeps_the_extension_too(self):
        signin('A'); R('save', 'One'); R('sync', 'on'); self.login(self.comet, 'A2')
        self.assertEqual(R('switch', 'One'), 1)                               # already on One: refused, nothing moved
        self.assertEqual(self.ext(self.comet), 'TOKEN-A2')

class LookTests(unittest.TestCase):
    def test_gap_between_chips_and_model(self):
        import badge
        b = [('Folder: x', 570, 1046, 659, 1070), ('Branch: master', 730, 1046, 804, 1070),
             ('Model: Opus', 1046, 1046, 1144, 1070), ('Choose folder', 1609, 116, 1912, 148)]
        self.assertEqual(badge.gap_in(b), (804, 1046, 1046, 1070))
        self.assertIsNone(badge.gap_in(b[:2]))
        self.assertIsNone(badge.gap_in(b[2:]))
        hidden = ('Model: Opus', 1046, 500, 1144, 524)                       # a hidden screen's bar kept in memory
        self.assertEqual(badge.gap_in([hidden] + b, shown=lambda x: x is not hidden), (804, 1046, 1046, 1070))
        self.assertEqual(badge.gap_in(b, shown=lambda x: x[0] != 'Branch: master'), (659, 1046, 1046, 1070))
        self.assertIsNone(badge.gap_in(b, shown=lambda x: False))
    def test_claude_path_only(self):
        from claude_look import is_claude_path as c
        self.assertTrue(c(r'C:\Program Files\WindowsApps\Claude_1.0_x64__abc\app\claude.exe'))
        self.assertTrue(c(r'C:\Users\u\AppData\Local\AnthropicClaude\claude.exe'))
        self.assertFalse(c(r'C:\Users\u\.local\bin\claude.exe'))
        self.assertFalse(c(''))

unittest.main(verbosity=1)
