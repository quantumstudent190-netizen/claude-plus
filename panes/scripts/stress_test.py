"""Stress test for Claude+ logger + pane snapshot, on a throwaway notebook (never the real one, except one read-only check).
Run: python -u stress_test.py   -> prints PASS n FAIL m and each failure."""
import json, os, pathlib, sqlite3, subprocess, sys, tempfile, time, multiprocessing as mp

L = os.path.expanduser("~/.claude/logger/logger.py")
SNAP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "snapshot.py")
TMP = os.environ.get("STRESS_TMP") or tempfile.mkdtemp()
os.environ["STRESS_TMP"] = TMP
DB = os.path.join(TMP, "t.db")
os.environ["LOGGER_DB"] = DB
sys.path.insert(0, os.path.dirname(L))
import logger as lg
lg.DB = pathlib.Path(DB)
fails, ok = [], [0]


def check(name, cond, info=""):
    if cond: ok[0] += 1
    else: fails.append(f"{name}: {info}")


def cli(*a, sid="S1"):
    e = dict(os.environ, LOGGER_DB=DB, CLAUDE_SESSION_ID=sid)
    return subprocess.run([sys.executable, "-u", L, *a], capture_output=True, text=True, env=e, encoding="utf-8")


def snap(sid, **env):
    e = dict(os.environ, LOGGER_DB=DB, **env)
    r = subprocess.run([sys.executable, SNAP, sid], capture_output=True, text=True, env=e, encoding="utf-8")
    return json.loads(r.stdout)


def worker(k):
    import logger as w
    w.DB = pathlib.Path(os.environ["LOGGER_DB"])
    for i in range(40):
        w.log_write(f"w{k}-{i}", session=f"P{k}")
        w.state_set("todo", f"c{k}-{i}", "v", session=f"P{k}")
        w.goal_set(f"g{k}-{i}", "m", session=f"P{k}")


def main():
    t = time.time()
    d = snap("S1"); check("snap-missing-db", "no logger notebook" in d["error"] and d["goals"] == [], d["error"])
    a1 = lg.goal_set("A first", "m", session="S1"); b1 = lg.goal_set("B first", "m", session="S2")
    a2 = lg.goal_set("A second", "m", session="S1"); b2 = lg.goal_set("B second", "m", session="S2")
    for nm, g, want in (("a1", a1, 1), ("a2", a2, 2), ("b1", b1, 1), ("b2", b2, 2)):
        check(f"num-{nm}", g["session_goal"] == want, g)
    check("ids-unique", len({a1["goal"], a2["goal"], b1["goal"], b2["goal"]}) == 4)
    g = lg.goal_get(session="S1"); check("get-own-only", {x["words"] for x in g} == {"A first", "A second"}, g)
    check("get-has-num", sorted(x["session_goal"] for x in g) == [1, 2], g)
    lg.goal_done(a1["goal"]); g = lg.goal_get(session="S1")
    check("done-hidden", [x["words"] for x in g] == ["A second"], g)
    check("num-stable-after-done", g[0]["session_goal"] == 2, g)
    check("get-everyone", len(lg.goal_get(everyone=True, n=50)) == 3)
    try:
        lg.goal_set("x", "y", session="S1", for_session="main"); check("main-missing", False, "no error")
    except ValueError as e:
        check("main-missing", "no main session" in str(e))
    nasty = "'; DROP TABLE goals; -- \u00e9\u4e2d\U0001F600 \x00end" + "z" * 200000
    lg.goal_set(nasty, nasty, session="S3"); back = lg.goal_get(session="S3")[0]
    check("nasty-roundtrip", back["words"] == nasty, len(back["words"]))
    check("tables-alive", len(lg.goal_get(everyone=True, n=99)) == 4)
    lg.state_set("todo", f"goal {a2['goal']}/step-1", "do it; waits: owner", session="S1")
    lg.state_set("todo", f"goal #{a2['goal']} / step 2", "", session="S1")
    lg.state_set("todo", f"goal {b1['goal']}/other", "not mine", session="S2")
    lg.state_set("todo", f"goal {a1['goal']}/old", "done goal", session="S1")
    lg.state_set("todo", "loose-key", "no goal", session="S1")
    lg.state_set("todo", f"goal {a2['goal']}/step-1", "overwritten", session="S1")
    got = lg.state_get("todo", f"goal {a2['goal']}/step-1")
    check("state-overwrite", [r["value"] for r in got] == ["overwritten"], got)
    lg.log_write("hello \U0001F600", session="S1")
    d = snap("S1", LOCALAPPDATA=TMP)
    check("snap-goals", [(x["n"], x["words"]) for x in d["goals"]] == [(2, "A second")], d["goals"])
    check("snap-todos", sorted(x["key"] for x in d["todos"]) == ["goal 2 / step 2", "goal 2 / step-1"], d["todos"])
    check("snap-notes", d["notes"] and d["notes"][0]["title"] == "hello \U0001F600" and len(d["notes"][0]["at"]) == 5, d["notes"][:1])
    check("snap-switch-missing-named", d["error"].startswith("accounts:") and d["accounts"] == [], d["error"])
    check("snap-huge-text", snap("S3", LOCALAPPDATA=TMP)["goals"][0]["words"] == nasty)
    d0 = snap("nobody", LOCALAPPDATA=TMP); check("snap-unknown-session", d0["goals"] == [] and d0["todos"] == [])
    check("snap-no-session-all-open", len(snap("", LOCALAPPDATA=TMP)["goals"]) == 4)
    r = cli("goals"); check("cli-goals", r.returncode == 0 and '"session_goal": 2' in r.stdout, r.stdout[:200] + r.stderr[-300:])
    r = cli("goal", "cli goal", "meaning", sid="S9"); check("cli-new-num", r.returncode == 0 and '"session_goal": 1' in r.stdout, r.stdout + r.stderr[-300:])
    check("cli-bad-id-refused", cli("goal-done", "abc").returncode != 0)
    r = cli("goal-done", "999999"); check("cli-done-unknown-ok", r.returncode == 0, r.stderr[-200:])
    ps = [mp.Process(target=worker, args=(k,)) for k in range(8)]
    [p.start() for p in ps]; [p.join() for p in ps]
    check("concurrent-exit", all(p.exitcode == 0 for p in ps), [p.exitcode for p in ps])
    c = sqlite3.connect(DB)
    check("concurrent-logs", c.execute("select count(*) from logs where title like 'w%-%'").fetchone()[0] == 320)
    check("concurrent-state", c.execute("select count(*) from state where key like 'c%-%'").fetchone()[0] == 320)
    for k in range(8):
        nums = [lg.session_number(c, r[0]) for r in c.execute("select id from goals where session=? order by id", (f"P{k}",))]
        check(f"concurrent-numbering-P{k}", nums == list(range(1, 41)), nums[:5])
    d = snap("P3", LOCALAPPDATA=TMP)
    check("snap-under-load", len(d["goals"]) == 12 and d["goals"][0]["n"] == 40, [x["n"] for x in d["goals"]][:3])
    t0 = time.time(); [snap("P1", LOCALAPPDATA=TMP) for _ in range(5)]; dt = (time.time() - t0) / 5
    check("snap-fast", dt < 2, dt)
    real = os.path.expanduser("~/.claude/logger/logger.db")
    e = dict(os.environ); e.pop("LOGGER_DB")
    rr = json.loads(subprocess.run([sys.executable, SNAP, "x"], capture_output=True, text=True, env=e, encoding="utf-8").stdout)
    check("real-notebook-and-accounts", os.path.exists(real) and len(rr["accounts"]) >= 1 and rr["error"] == "", rr["error"])
    print(f"PASS {ok[0]}  FAIL {len(fails)}  ({time.time() - t:.1f}s)")
    for f in fails: print(" -", f[:300])
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
