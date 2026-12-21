"""Tests for the Claude+ additions: the live usage feed and the add-account button CSS. Throwaway notebook and usage file: the real ones are never touched.
Run: python -u test_plus.py"""
import time, datetime as D, json, os, re, sqlite3, sys, tempfile, time, unittest
from pathlib import Path
HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
TMP = Path(tempfile.mkdtemp())
os.environ['LOGGER_DB'] = str(TMP / 'logger.db')
import usage_store, usage_feed
usage_store.USAGE = TMP / 'usage.json'

SCHEMA = """CREATE TABLE logs (id INTEGER PRIMARY KEY, at REAL, session TEXT, project TEXT, title TEXT, body TEXT, tags TEXT);
CREATE TABLE sessions (session TEXT PRIMARY KEY, first REAL, last REAL, project TEXT, cwd TEXT, doing TEXT, files TEXT);
CREATE TABLE goals (id INTEGER PRIMARY KEY, at REAL, session TEXT, project TEXT, words TEXT, meaning TEXT, done REAL, by TEXT);
CREATE TABLE calls (id INTEGER PRIMARY KEY, at REAL, session TEXT, account TEXT, project TEXT, tool TEXT, summary TEXT, ok INTEGER);
CREATE TABLE state (kind TEXT, key TEXT, value TEXT, at REAL, session TEXT, account TEXT, PRIMARY KEY (kind, key));"""


def notebook(rows=()):
    p = Path(os.environ['LOGGER_DB'])
    if p.exists(): p.unlink()
    c = sqlite3.connect(p); c.executescript(SCHEMA)
    for sql, args in rows: c.execute(sql, args)
    c.commit(); c.close()


G = 'INSERT INTO goals (id, at, session, project, words, meaning, done, by) VALUES (?,?,?,?,?,?,?,?)'
T = "INSERT INTO state (kind, key, value, at) VALUES ('todo',?,?,0)"


class LoggerData(unittest.TestCase):
    def test_top_bar_gap(self):
        import badge
        W = (-8, -8, 1928, 1088); btn = lambda n, l, r, t=8, b=36: (n, l, t, r, b)
        live = [btn('Menu', 12, 40), btn('Back', 74, 102), btn('Title', 325, 563), btn('More', 560, 589),
                btn('Activity', 1675, 1703), btn('Show side panel', 1739, 1767), btn('Close', 1874, 1920, 0, 44), btn('Env', 1840, 1920, 56, 80)]
        self.assertEqual(badge.top_gap(live, W), (601, 8, 1663, 36))                    # measured on the owner's screen
        self.assertEqual(badge.top_gap(live[:4], W), (601, 8, 1916, 36))            # nothing right of centre: up to the edge
        self.assertIsNone(badge.top_gap([], W))                                          # no bar found
        self.assertIsNone(badge.top_gap([btn('Wide', 0, 950), btn('Right', 960, 1000)], W))   # no room left
        self.assertEqual(badge.top_gap([btn('Env', 10, 50, 56, 80)], W), None)          # rows below the bar never count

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
        self.assertFalse(badge.free(q))                 # owner 2026-12-20: no switch onto a used-up weekly limit
        q['weekly']['resets_at'] = past
        self.assertTrue(badge.free(q))

    def test_misfiled_weekly_goes_to_hourly(self):
        soon = (D.datetime.now() + D.timedelta(hours=2)).replace(second=0, microsecond=0)
        usage_store.save('M', 'Claude Code: 40% of 5-hour limit', 40, '5-hour', None, soon)
        q = usage_store.save('M', 'Claude Code: 97% of weekly limit', 97, 'weekly', None, soon)['M']
        self.assertEqual(q['hourly']['percent'], 97); self.assertNotIn('weekly', q)
        far = soon + D.timedelta(days=4)
        q = usage_store.save('M', 'Claude Code: 66% of weekly limit', 66, 'weekly', None, far)['M']
        self.assertEqual(q['weekly']['percent'], 66)      # a real weekly reading still lands on the weekly meter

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

class Busy(unittest.TestCase):
    def test_busy_by_transcript_age(self):
        import badge, tempfile, os, time
        d = Path(tempfile.mkdtemp()); (d / 'p').mkdir(); f = d / 'p' / 's.jsonl'; f.write_text('x')
        old = badge.PROJECTS; badge.PROJECTS = d
        try:
            self.assertTrue(badge.busy())
            os.utime(f, (time.time() - 300,) * 2); self.assertFalse(badge.busy())
            f.unlink(); self.assertFalse(badge.busy())
        finally: badge.PROJECTS = old


class WindowName(unittest.TestCase):
    def test_five_hour_reset_after_midnight_stays_five_hour(self):
        usage_store.USAGE.write_text('{}')
        q = usage_store.save('N', 'Usage: 3% of 5-hour limit, Resets Tue 1:30 AM', 3, '5-hour', 'Tue 1:30 AM')['N']
        self.assertEqual((q['hourly']['percent'], 'weekly' in q), (3, False))
        q = usage_store.save('N', 'Claude Code: 12% of weekly limit', 12, 'weekly', 'Dec 25, 11:00 AM')['N']
        self.assertEqual((q['hourly']['percent'], q['weekly']['percent']), (3, 12))


if __name__ == '__main__':
    unittest.main(verbosity=1)
