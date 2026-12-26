"""python test_timers.py    timers by clock, day, countdown and formula, in a notebook of its own"""
import json, os, shutil, subprocess, sys, tempfile, unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime as D, timedelta
from pathlib import Path
home = Path(tempfile.mkdtemp()); shutil.copytree(Path(__file__).parent, home / "logger", ignore=shutil.ignore_patterns("*.db*", "__pycache__")); sys.path.insert(0, str(home / "logger")); os.chdir(home)
import logger, timers as T


def back(tid, **k):
    """as if time went by: the alarm was due so long ago"""
    t = next(x for x in T.all_timers() if x["id"] == tid); t["at"] = (D.now() - timedelta(**k)).isoformat(timespec="seconds"); logger.state_set("timer", tid, json.dumps(t))


class A(unittest.TestCase):
    def tearDown(s): [T.del_timer(t["id"]) for t in T.all_timers()]
    def test_formula(s):
        for f, a, want in (("0 9 * * 1-5", "2026-12-25 09:00", "2026-12-28 09:00"), ("30 18 1,15 * *", "2026-12-23 12:00", "2027-01-01 18:30"), ("*/15 * * * *", "2026-12-23 12:01", "2026-12-23 12:15"), ("0 0 29 2 *", "2026-12-23 00:00", "2028-02-29 00:00"),
                           ("0 9 * * sun", "2026-12-23 00:00", "2026-12-27 09:00"), ("0 9 * * 7", "2026-12-23 00:00", "2026-12-27 09:00"), ("0 9 * * 0", "2026-12-23 00:00", "2026-12-27 09:00"), ("5 4 13 * fri", "2026-12-23 00:00", "2026-12-25 04:05"),
                           ("0 12 * jan-mar mon", "2026-12-23 00:00", "2027-01-04 12:00"), ("0 10-16/3 * * *", "2026-12-23 13:30", "2026-12-23 16:00"), ("59 23 31 12 *", "2026-12-31 23:59", "2027-12-31 23:59")):
            s.assertEqual(T._cron(f, D.fromisoformat(a)).isoformat(" ", "minutes"), want, f)
        for f in ("0 9 * *", "61 9 * * *", "0 9 31 2 *", "0 9 * * abc", "", "0 9 * * 5-1", "*/0 * * * *", "-1 9 * * *"): s.assertRaises(ValueError, T._cron, f, D.now())
    def test_by_day_once(s):
        for r, want in (("weekdays", range(5)), ("weekends", (5, 6)), *((d, (i,)) for i, d in enumerate(T.DAYS)), ("mon,fri", (0, 4))):
            for w in ("09:00", "9pm", "11:59 PM"): x = T.set_timer(w, "x", repeat=r); s.assertIn(D.fromisoformat(x["fires"]).weekday(), want, (w, r)); s.assertLess(D.fromisoformat(x["fires"]) - D.now(), timedelta(days=8)); T.del_timer(x["timer"])
        fri = D(2026, 12, 25, 7); s.assertEqual([T._clock(w, fri) for w in ("friday 19:30", "fri 06:00", "sat 9am")], [D(2026, 12, 25, 19, 30), D(2027, 1, 1, 6), D(2026, 12, 26, 9)])      # on the day itself: today, unless the time is past
        z = D(2027, 3, 1, 9).astimezone(); s.assertEqual(T._clock(z.isoformat(), fri), D(2027, 3, 1, 9)); s.assertEqual(T._clock("2027-03-01T09:00+00:00", fri), D.fromisoformat("2027-03-01T09:00+00:00").astimezone().replace(tzinfo=None))
        day = (D.now() + timedelta(days=3)).date(); a = T.set_timer(f"{day} 7:30pm", "pay the rent", session="me"); s.assertEqual(a["fires"], f"{day}T19:30:00"); s.assertEqual(T.due("me"), [])
        s.assertEqual(D.fromisoformat(T.set_timer("tomorrow 09:00", "x")["fires"]).date(), (D.now() + timedelta(days=1)).date()); s.assertEqual(T.set_timer("friday 9 AM", "x")["weekday"], "Friday"); s.assertEqual(T.set_timer("35m", "x")["repeat"], "once")
        for bad in ("2020-01-01 09:00", "tomorrow", "someday 09:00", "tomorrow 25:00", "2026-02-30 09:00", "", "soon", "9", "13pm", "0 9 31 2 *", "61 9 * * *"): s.assertRaises(ValueError, T.set_timer, bad, "x")
        for bad in (("09:00", " "), ("09:00", "x", "sometimes"), ("0 9 * * *", "x", "daily"), ("09:00", "x", "0 9 31 2 *"), ("35m", "x", "mon,xyz")): s.assertRaises(ValueError, T.set_timer, *bad)
        s.assertEqual(len(T.all_timers()), 4)                              # what was refused was not saved
    def test_pc_was_off(s):
        for old in ({}, {"alarm": True}):                                  # {"alarm"}: saved by an older version, it still rings
            a = T.set_timer("tomorrow 09:00", "report", session="me")["timer"]; back(a, days=5); t = T.all_timers()[0]; logger.state_set("timer", a, json.dumps({**t, **old}))
            s.assertEqual(T.due("other"), []); got = T.due("me"); s.assertEqual(len(got), 1); s.assertIn("the PC was off", got[0]["message"]); s.assertEqual(T.due("me"), []); s.assertEqual(T.all_timers(), [])
        a = T.set_timer("0 9 * * mon", "weekly", session="me")["timer"]; back(a, days=40); s.assertEqual(len(T.due("me")), 1); s.assertEqual(T.due("me"), [])      # missed many times, comes once
        n = D.fromisoformat(T.all_timers()[0]["at"]); s.assertTrue(n > D.now() and n.weekday() == 0 and n.hour == 9)
    def test_day_then_formula(s):
        day = (D.now() + timedelta(days=2)).date(); a = T.set_timer(f"{day} 08:15", "x", "0 9 * * *", "me"); s.assertEqual((a["fires"][:16], a["repeat"]), (f"{day}T08:15", "0 9 * * *")); back(a["timer"], minutes=1)
        s.assertEqual(T.due("me")[0]["message"], "x"); s.assertEqual(T.all_timers()[0]["at"][11:16], "09:00")
    def test_repeats(s):
        for when, rep in (("09:00", "daily"), ("09:00", "yes"), ("35m", "yes"), ("09:00", "weekdays"), ("09:00", "mon,fri"), ("7PM", "monthly"), ("35m", "every 2h"), ("09:00", "yearly"), ("09:00", "weekly"), ("09:00", "weekends")):
            a = T.set_timer(when, "x", rep, "me")["timer"]; back(a, minutes=1); s.assertEqual(len(T.due("me")), 1, rep); t = T.all_timers()[0]; s.assertGreater(D.fromisoformat(t["at"]), D.now(), rep); T.del_timer(a)
    def test_only_one_gets_it(s):
        for _ in range(2):
            a = T.set_timer("tomorrow 09:00", "x", session="me")["timer"]; back(a, minutes=1)
            with ThreadPoolExecutor(4) as p: s.assertEqual(sum(len(x) for x in p.map(lambda _: T.due("me"), range(4))), 1)
    def test_command_line(s):
        r = subprocess.run([sys.executable, str(home / "logger/logger.py"), "timer", "0 9 * * 1-5", "日本 stand up"], capture_output=True, text=True, encoding="utf-8"); s.assertEqual(r.returncode, 0, r.stderr); s.assertIn("日本", r.stdout)


if __name__ == "__main__": unittest.main()
