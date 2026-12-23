"""python test_timers.py    alarms by day and formula, in a notebook of its own"""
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
        day = (D.now() + timedelta(days=3)).date(); a = T.alarm_set("pay the rent", str(day), "7:30pm", session="me"); s.assertEqual(a["fires"], f"{day}T19:30:00"); s.assertEqual(T.due("me"), [])
        s.assertEqual(D.fromisoformat(T.alarm_set("x", "tomorrow", "09:00")["fires"]).date(), (D.now() + timedelta(days=1)).date()); s.assertEqual(T.alarm_set("x", "friday", "09:00")["weekday"], "Friday")
        for bad in (("2020-01-01", "09:00"), ("tomorrow", ""), ("", "09:00"), ("someday", "09:00"), ("tomorrow", "25:00"), ("tomorrow", "2026-12-24 08:00"), ("2026-02-30", "09:00"), ("", "")): s.assertRaises(ValueError, T.alarm_set, "x", *bad)
        s.assertRaises(ValueError, T.alarm_set, " ", "tomorrow", "09:00")
    def test_pc_was_off(s):
        a = T.alarm_set("report", "tomorrow", "09:00", session="me")["alarm"]; back(a, days=5)
        s.assertEqual(T.due("other"), []); got = T.due("me", alarms=True); s.assertEqual(len(got), 1); s.assertIn("the PC was off", got[0]["message"]); s.assertEqual(T.due("me"), []); s.assertEqual(T.all_timers(), [])
        a = T.alarm_set("weekly", formula="0 9 * * mon", session="me")["alarm"]; back(a, days=40); s.assertEqual(len(T.due("me")), 1); s.assertEqual(T.due("me"), [])      # missed many times, comes once
        n = D.fromisoformat(T.all_timers()[0]["at"]); s.assertTrue(n > D.now() and n.weekday() == 0 and n.hour == 9)
    def test_day_then_formula(s):
        day = (D.now() + timedelta(days=2)).date(); a = T.alarm_set("x", str(day), "08:15", "0 9 * * *", session="me"); s.assertEqual(a["fires"][:16], f"{day}T08:15"); back(a["alarm"], minutes=1)
        s.assertEqual(T.due("me")[0]["message"], "x"); s.assertEqual(T.all_timers()[0]["at"][11:16], "09:00")
    def test_only_one_gets_it(s):
        for _ in range(2):
            a = T.alarm_set("x", "tomorrow", "09:00", session="me")["alarm"]; back(a, minutes=1)
            with ThreadPoolExecutor(4) as p: s.assertEqual(sum(len(x) for x in p.map(lambda _: T.due("me"), range(4))), 1)
    def test_old_timers_still_work(s):
        T.set_timer("35m", "build", session="me"); t = T.set_timer("09:00", "x", "daily", "me")["timer"]; s.assertEqual({x["kind"] for x in T.list_timers()}, {"timer"}); back(t, minutes=1)
        s.assertEqual(T.due("me", alarms=True), []); s.assertEqual(len(T.due("me")), 1)
    def test_command_line(s):
        r = subprocess.run([sys.executable, str(home / "logger/logger.py"), "alarm", "日本 stand up", "--formula", "0 9 * * 1-5"], capture_output=True, text=True, encoding="utf-8"); s.assertEqual(r.returncode, 0, r.stderr); s.assertIn("日本", r.stdout)


if __name__ == "__main__": unittest.main()
