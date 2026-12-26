import json, os, tempfile, unittest
from pathlib import Path
d = Path(tempfile.mkdtemp()); os.environ['OBSCURA_COOKIES'] = str(d / 'cookies.json')
T0 = Path(__file__).with_name('token.txt'); made = not T0.exists()
if made: T0.write_text('test')
import server as S
if made: T0.unlink()
S.SNAP = d / 'last.json'
c = lambda n, v, dom='a.com': {'name': n, 'value': v, 'domain': dom, 'path': '/', 'expires': None}
class T(unittest.TestCase):
    def setUp(self):
        for p in (S.FILE, S.SNAP):
            if p.exists(): p.unlink()
    def obs(self): return {x['name']: x['value'] for x in json.loads(S.FILE.read_text())}
    def test_browser_to_obscura(self):
        self.assertEqual(S.merge([c('sid', '1')]), ([], [])); self.assertEqual(self.obs(), {'sid': '1'})
        S.merge([c('sid', '2')]); self.assertEqual(self.obs(), {'sid': '2'})          # browser change wins
        S.merge([]); self.assertEqual(self.obs(), {})                                  # browser logout
    def test_obscura_to_browser(self):
        S.merge([c('sid', '1')])
        S.FILE.write_text(json.dumps([c('sid', '1'), c('new', 'x', 'b.com')]))         # Obscura logged in somewhere
        s, r = S.merge([c('sid', '1')]); self.assertEqual([x['name'] for x in s], ['new']); self.assertEqual(r, [])
        S.FILE.write_text(json.dumps([c('new', 'x', 'b.com')]))                        # Obscura logged out of a.com
        s, r = S.merge([c('sid', '1'), c('new', 'x', 'b.com')]); self.assertEqual((s, r), ([], [])); self.assertIn('sid', self.obs())      # only the hidden browser lost it: yours keeps it, and it comes back there
        self.assertEqual(self.obs(), {'new': 'x', 'sid': '1'})
    def test_both_changed_browser_wins(self):
        S.merge([c('sid', '1')]); S.FILE.write_text(json.dumps([c('sid', 'obs')]))
        s, r = S.merge([c('sid', 'br')]); self.assertEqual(s, []); self.assertEqual(self.obs(), {'sid': 'br'})
    def test_clicking_browser_changes_only_its_own(self):
        S.merge([c('sid', '1'), c('b', '1')]); S.change([c('sid', '2')])
        s, r = S.merge([c('sid', '1'), c('b', '1')]); self.assertEqual([x['value'] for x in s], ['2']); self.assertEqual(r, [])
        self.assertEqual(self.obs(), {'sid': '2', 'b': '1'})
    def test_unreadable_file_never_signs_out(self):
        S.merge([c('sid', '1')]); S.FILE.write_text('[{')
        with self.assertRaises(ValueError): S.merge([c('sid', '1')])
        S.FILE.unlink(); self.assertEqual(S.merge([c('sid', '1')]), ([], [])); self.assertEqual(self.obs(), {'sid': '1'})
    def test_only_one_bridge(self):
        a = S.Server(('127.0.0.1', 0), S.H)
        with self.assertRaises(OSError): S.Server(('127.0.0.1', a.server_address[1]), S.H)
        a.server_close()
unittest.main()
