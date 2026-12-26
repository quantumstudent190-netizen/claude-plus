"""Tests for the Claude+ additions: the live usage feed and the add-account button CSS. Throwaway usage file: the real ones are never touched.
Run: python -u test_plus.py"""
import datetime as D, json, os, sys, tempfile, unittest
from pathlib import Path
HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
TMP = Path(tempfile.mkdtemp())
os.environ['LOGGER_DB'] = str(TMP / 'logger.db')
import usage_store, usage_feed
usage_store.USAGE = TMP / 'usage.json'

class LoggerData(unittest.TestCase):
    def test_both_meters_and_top(self):
        n = usage_feed.feed([{'kind': 'five_hour', 'percentUsed': 63, 'resetsAt': '2026-12-19T19:50:00Z'},
                             {'kind': 'seven_day', 'percentUsed': 87.4, 'resetsAt': '2026-12-23T09:00:00.000Z'},
                             {'kind': 'spend_limit', 'percentUsed': 5}, {'kind': 'five_hour'}], 'Q')
        self.assertEqual(n, 2)
        q = json.loads(usage_store.USAGE.read_text())['Q']
        self.assertEqual((q['hourly']['percent'], q['weekly']['percent'], q['percent']), (63, 87, 63))
        local = D.datetime.fromisoformat('2026-12-19T19:50:00+00:00').astimezone().replace(tzinfo=None)
        self.assertEqual(q['hourly']['resets_at'], local.isoformat(timespec='minutes'))
        self.assertEqual(q['weekly']['window'], 'weekly')
        self.assertEqual(usage_store.load()['Q'], q)                                      # read back through the store's own reader

    def test_full_weekly_never_free_after_5h_reset(self):
        import badge
        past = (D.datetime.now() - D.timedelta(hours=1)).isoformat(timespec='minutes')
        fut = (D.datetime.now() + D.timedelta(days=2)).isoformat(timespec='minutes')
        q = {'percent': 0, 'hourly': {'percent': 0, 'resets_at': past}, 'weekly': {'percent': 100, 'resets_at': fut}}
        self.assertFalse(badge.blocked_until(q) is None)                 # owner 2026-12-20: no switch onto a used-up weekly limit
        q['weekly']['resets_at'] = past
        self.assertTrue(badge.blocked_until(q) is None)

    def test_full_weekly_blocks(self):
        usage_feed.feed([{'kind': 'five_hour', 'percentUsed': 10, 'resetsAt': '2026-12-19T19:50:00Z'},
                         {'kind': 'seven_day', 'percentUsed': 100, 'resetsAt': '2026-12-23T09:00:00Z'}], 'Q')
        self.assertEqual(json.loads(usage_store.USAGE.read_text())['Q']['percent'], 100)   # top = the meter that blocks

    def test_other_accounts_kept_and_no_reset(self):
        usage_store.USAGE.write_text(json.dumps({'A': {'percent': 97}}))
        usage_feed.feed([{'kind': 'five_hour', 'percentUsed': 1}], 'Q')
        d = json.loads(usage_store.USAGE.read_text())
        self.assertEqual(d['A'], {'percent': 97}); self.assertIsNone(d['Q']['resets'])

    def test_corrupt_file_recovers(self):
        usage_store.USAGE.write_text('{not json')
        usage_feed.feed([{'kind': 'five_hour', 'percentUsed': 5}], 'Q')
        self.assertEqual(json.loads(usage_store.USAGE.read_text())['Q']['percent'], 5)

    def test_many_writers_and_a_held_file(self):
        """ten programs write at the same time: every account is there afterwards. A file that cannot be read is no empty one"""
        import subprocess
        usage_store.USAGE.unlink(missing_ok=True); code = 'import sys; sys.path.insert(0, sys.argv[1]); import usage_store as u; from pathlib import Path; u.USAGE = Path(sys.argv[2])\nfor i in range(15): u.save(sys.argv[3], "x", i, "5-hour", "")'
        L = [subprocess.Popen([sys.executable, '-c', code, str(HERE), str(usage_store.USAGE), f'acc{i}'], stderr=subprocess.PIPE) for i in range(10)]
        for p in L: self.assertEqual((p.communicate()[1], p.returncode), (b'', 0))
        d = json.loads(usage_store.USAGE.read_text()); self.assertEqual({k: v['percent'] for k, v in d.items()}, {f'acc{i}': 14 for i in range(10)}); self.assertEqual(list(TMP.glob('usage.*')), [usage_store.USAGE])
        real = usage_store.Path.read_text
        def held(p, *a, **k): raise PermissionError(p)
        usage_store.Path.read_text = held
        try: self.assertRaises(PermissionError, usage_store.save, 'Q', 'x', 1, '5-hour', '')
        finally: usage_store.Path.read_text = real
        self.assertEqual(json.loads(usage_store.USAGE.read_text()), d)

    def test_a_new_account_is_known(self):
        """an account just added has no saved copy yet; its readings are its own all the same"""
        import switch as S
        old = S.state, S.read_config, S.owner_id; S.state, S.read_config, S.owner_id = (lambda: {'current': 'Home'}), (lambda: {'lastKnownAccountUuid': 'u2'}), (lambda n: {'Work': 'u1'}.get(n))
        try:
            for mine, want in (('u2', 'Home'), ('u1', 'Work'), ('u3', None)): os.environ['CLAUDE_CODE_ACCOUNT_UUID'] = mine; os.environ.pop('CLAUDE_CODE_USER_EMAIL', None); self.assertEqual(usage_feed.session_account(['Work']), want)
        finally: S.state, S.read_config, S.owner_id = old; os.environ.pop('CLAUDE_CODE_ACCOUNT_UUID')


class Page(unittest.TestCase):
    def test_add_button_has_no_square_hover(self):
        css = (HERE / 'ui.html').read_text('utf-8')
        self.assertNotRegex(css, r'(?<![\w.-])\.add:hover\{')               # the old square hover rule is gone
        self.assertIn('.addin{', css); self.assertIn('border-radius:inherit', css.split('.addin{')[1].split('}')[0])
        self.assertIn('box-shadow:none', css.split('.addin{')[1].split('}')[0])
        self.assertNotIn("'button.add'", css); self.assertNotIn('button.add)', css)


if __name__ == '__main__':
    unittest.main(verbosity=1)
