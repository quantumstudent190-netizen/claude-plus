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


class Page(unittest.TestCase):
    def test_add_button_has_no_square_hover(self):
        css = (HERE / 'ui.html').read_text('utf-8')
        self.assertNotRegex(css, r'(?<![\w.-])\.add:hover\{')               # the old square hover rule is gone
        self.assertIn('.addin{', css); self.assertIn('border-radius:inherit', css.split('.addin{')[1].split('}')[0])
        self.assertIn('box-shadow:none', css.split('.addin{')[1].split('}')[0])
        self.assertNotIn("'button.add'", css); self.assertNotIn('button.add)', css)


if __name__ == '__main__':
    unittest.main(verbosity=1)
