"""Stop hook (owner's orders 2026-12-15). On every attempt to end a turn:
- an open goal of this folder with no running job behind it -> refused: continue that goal (named, with its words);
- every open goal has a job running -> allowed (waiting is not stopping), after one reminder of the mid-task rules;
- a goal of this folder finished in the last day and nothing running -> allowed after one reminder of the end-of-task rules.
Ways out: ~/.claude/hooks/ASKED (written just before a real question) or ~/.claude/hooks/ALLOW_STOP (the owner)."""
import time, re
OUTSIDE = ('release-ready', 'gpu-rig', 'owner', 'kaggle-slots')   # waits no job here can end: a release, hardware this PC lacks, the owner, Kaggle's 5 busy slots
import json, os, sqlite3, subprocess, sys, time
H = os.path.dirname(os.path.abspath(__file__))
C = os.path.dirname(H)
DB = os.path.join(C, "logger", "logger.db")


def section(name):
    try:
        t = open(os.path.join(H, "directives.md"), encoding="utf-8").read()
        return t.split(f"## {name}\n", 1)[1].split("\n## ", 1)[0].strip()
    except Exception:
        return ""


def mine(session, sid):
    """a goal belongs to the session that set it (owner's order 2026-12-17: session side, never folder side, so
    scheduled runs and other sessions in the same folder are never trapped by this session's goals)"""
    return bool(sid) and (session == sid or session in PAST)


PAST = set()   # earlier ids of this same conversation (a compaction or account port gives it a new id; its transcript names the old one)
def learn_past(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as f: head = f.read(400_000)
        # only the id a continuation names as its own earlier transcript ("read the full transcript at: ...\\ID.jsonl");
        # any id seen in the text (hook notes print other sessions' ids) made scheduled runs inherit this conversation's
        # goals and kept them from stopping (owner 2026-12-17)
        PAST.update(re.findall(r"full transcript at: [^\n\"]*?([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})\.jsonl", head))
    except OSError:
        pass


def out_of_usage(path):
    """the account's usage limit was reached: stopping is forced, so never push (owner's order 2026-12-17)"""
    try:
        with open(path, encoding="utf-8") as f:
            tail = f.readlines()[-12:]
    except Exception:
        return False
    import re   # only the app's own error message counts (isApiErrorMessage, model <synthetic>): words in a reply never do
    return any('"isApiErrorMessage":true' in l and re.search(r"usage limit|limit reached|out of (extra )?usage|hit your limit", l, re.I) for l in tail)


def log(sid, cwd, title, body):
    try:
        with sqlite3.connect(DB) as c:
            c.execute("INSERT INTO logs (at, session, project, title, body, tags) VALUES (?,?,?,?,?,?)", (time.time(), sid, cwd, title, body, "keep_going"))
    except Exception:
        pass

READ_ONLY = re.compile(r"^(Read|Grep|Glob|WebSearch|ToolSearch|AskUserQuestion|mcp__ccd_turn__.*|mcp__logger__(log_list|log_read|log_span|goal_get|state_get|sessions|time_context|calls_recent|accounts|timer_list)|mcp__obscura__.*|mcp__codegraph__.*)$")
def quiet_turn(path):
    """owner 2026-12-18: a simple question gets an answer, not a forced log or a push to keep going.
    True when, since the owner's last message, nothing was changed: no tool calls, or only reading/looking ones."""
    try:
        with open(path, encoding="utf-8", errors="replace") as f: lines = f.readlines()[-400:]
    except Exception:
        return False
    tools = None
    for l in lines:
        try: e = json.loads(l)
        except Exception: continue
        m = e.get("message") or {}; c = m.get("content")
        if e.get("type") == "user" and not e.get("isMeta") and (isinstance(c, str) or (isinstance(c, list) and any(x.get("type") == "text" for x in c if isinstance(x, dict)))):
            tools = []                     # a new owner message: count from here
        elif e.get("type") == "assistant" and tools is not None and isinstance(c, list):
            tools += [x.get("name", "") for x in c if isinstance(x, dict) and x.get("type") == "tool_use"]
    return tools is not None and all(READ_ONLY.match(t) for t in tools)


def running_tasks(path):
    """Background tasks and subagents this session started that have not finished yet (from its transcript):
    {tool_use_id: text of its call (description + prompt/command)}. Owner 2026-12-19: a running task or keeper
    subagent called with the active goal(s) lets the session wait."""
    started, done = {}, set()
    try:
        for line in open(path, encoding="utf-8", errors="ignore"):
            try: m = json.loads(line).get("message") or {}
            except Exception: continue
            for b in (m.get("content") if isinstance(m.get("content"), list) else []):
                if b.get("type") == "tool_use":
                    i = b.get("input") or {}
                    if b.get("name") == "Agent" or i.get("run_in_background"):
                        started[b.get("id")] = " ".join(str(i.get(k, "")) for k in ("description", "prompt", "command"))
                elif b.get("type") == "tool_result" and b.get("tool_use_id") in started:
                    t = json.dumps(b.get("content"))
                    if not re.search(r"launched|running in background|Async agent", t, re.I): done.add(b["tool_use_id"])
            txt = json.dumps(m.get("content"))
            for tid in re.findall(r"tool-use-id>(toolu_[A-Za-z0-9]+)</tool-use-id>.{0,400}?<status>(?:completed|failed|stopped|killed)", txt):
                done.add(tid)
            for tid in re.findall(r"<status>(?:completed|failed|stopped|killed)</status>.{0,400}?tool-use-id>(toolu_[A-Za-z0-9]+)<", txt):
                done.add(tid)
    except Exception:
        return {}
    return {k: v for k, v in started.items() if k not in done}


def block(reason):
    # owner 2026-12-18: always push on (never let an idle stop through), but cut rapid loops: the same block
    # kind is sent at most 3 times in 5 minutes; past that Claude is plainly busy and background notices wake it.
    import hashlib, time
    f = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".block_seen.json")
    try: seen = json.load(open(f))
    except Exception: seen = {}
    k = hashlib.md5(reason[:60].encode()).hexdigest(); now = time.time()
    hits = [t for t in (seen.get(k) if isinstance(seen.get(k), list) else []) if now - t < 300]
    if len(hits) >= 3:
        return   # this kind is quieted; let the later checks still speak
    seen = {a: v for a, v in seen.items() if isinstance(v, list) and v and now - v[-1] < 86400}; seen[k] = hits + [now]
    json.dump(seen, open(f, "w"))
    print(json.dumps({"decision": "block", "reason": reason}))
    sys.exit(0)   # one decision per stop: a second JSON line would break the hook output


def main():
    try:
        ev = json.load(sys.stdin)
    except Exception:
        ev = {}
    if os.path.exists(os.path.join(H, "ALLOW_STOP")):
        return
    asked = os.path.join(H, "ASKED")
    if os.path.exists(asked):
        os.remove(asked)
        return
    if out_of_usage(ev.get("transcript_path") or ""):
        log(str(ev.get("session_id", "")), os.getcwd(), "stop allowed", "usage limit reached")
        try:   # mark this account limited (logger/accounts.py)
            sys.path.insert(0, os.path.join(C, "logger")); import accounts; accounts.limit_hit()
        except Exception:
            pass
        return
    if quiet_turn(ev.get("transcript_path") or ""):
        pf = os.path.join(H, f"prompt-{str(ev.get('session_id', ''))[:12]}")
        if os.path.exists(pf): os.remove(pf)
        return
    again = bool(ev.get("stop_hook_active"))
    sid = str(ev.get("session_id", ""))
    learn_past(ev.get("transcript_path") or "")
    pf = os.path.join(H, f"prompt-{sid[:12]}")   # an owner message not yet put on the to-do list (prompt_memory.py)
    try:   # a session with no goal of its own (a scheduled run) is never held for its prompt (owner 2026-12-17)
        with sqlite3.connect(DB) as c:
            own = any(mine(r[0], sid) for r in c.execute("SELECT session FROM goals WHERE done IS NULL")) or \
                any(mine(r[0], sid) for r in c.execute("SELECT key FROM state WHERE kind='final'"))
    except Exception:
        own = False
    if os.path.exists(pf) and not own:
        os.remove(pf)
    if os.path.exists(pf):
        try:
            asked_at = float(open(pf).read() or 0)
            with sqlite3.connect(DB) as c:
                noted = c.execute("SELECT 1 FROM state WHERE kind='todo' AND at>=? UNION SELECT 1 FROM goals WHERE at>=? "
                                  "UNION SELECT 1 FROM logs WHERE at>=? AND tags NOT LIKE '%keep_going%' LIMIT 1", (asked_at,) * 3).fetchone()
        except Exception:
            noted = True
        if noted:
            os.remove(pf)
        else:
            log(sid, os.getcwd(), "stop refused", "owner message not on the to-do list")
            block("Do not stop: the owner's last message is not on the to-do list yet. Add each goal or task in it now "
                  "(logger.py goal \"words\" \"meaning\" / logger.py state todo 'goal N/what' 'step; waits: JOB'); if it asks nothing new, "
                  "say so with logger.py write. Then do every todo that waits on no running job.")
            return
    cwd = os.path.normcase(os.path.abspath(ev.get("cwd") or os.getcwd()))
    try:
        with sqlite3.connect(DB) as c:
            goals = c.execute("SELECT id, words, meaning, project, done, session, by FROM goals").fetchall()
    except Exception:
        return                                   # no logger: never trap a session
    try:
        running = json.loads(subprocess.run([sys.executable, os.path.join(C, "jobs", "jobs.py"), "running-goals"],
                                            capture_output=True, text=True, timeout=30).stdout or "{}")
    except Exception:
        running = {}
    busy = {}
    for job, g in running.items():
        busy.setdefault(g, []).append(job)
    open_ = [g for g in goals if g[4] is None and mine(g[5], sid)]
    try:   # a goal whose every todo waits on a release / gpu rig / the owner / a running job is waiting, not idle (2026-12-19)
        tds = json.loads(subprocess.run([sys.executable, os.path.join(C, "logger", "logger.py"), "states", "todo"],
                                        capture_output=True, text=True, timeout=30).stdout or "[]")
    except Exception:
        tds = []
    def parked(n):
        vs = [str(t.get("value", "")) for t in tds if str(t.get("key", "")).startswith(f"goal {n}/")]
        return bool(vs) and all(any(f"waits: {w}" in v for w in OUTSIDE + tuple(running)) for v in vs)
    tasks = running_tasks(ev.get("transcript_path") or "")
    active = [g for g in open_ if not parked(g[0])]
    named = lambda n: any(re.search(rf"\bgoals?\s*{n}\b|\bG-?{n}\b", t) for t in tasks.values())
    if active and all(named(g[0]) for g in active):      # every active goal has a running task/keeper on it: waiting is allowed
        log(sid, cwd, "stop allowed", "running task(s) named goal(s) " + ", ".join(str(g[0]) for g in active))
        return
    idle = [g for g in open_ if g[0] not in busy and not parked(g[0])]
    waiting = [g for g in open_ if g[0] in busy]
    if idle:
        g = idle[0]
        w = "; ".join(f"goal {x[0]} waits on {', '.join(busy[x[0]])}" for x in waiting)
        log(sid, cwd, "stop refused", f"goal {g[0]} open with nothing running")
        block(f"Do not stop: goal {g[0]}" + (f" (ADDED BY ANOTHER SESSION {g[6]}: check it before acting)" if g[6] else "") + f" is open and nothing runs for it. Owner's words: \"{g[1]}\". Done means: {g[2]}."
              + (f" (Meanwhile {w}.)" if w else "") + (f" Other open goals here: {', '.join(str(x[0]) for x in idle[1:])}." if idle[1:] else "")
              + " Continue it now; logger goal_done only when it is completely finished.\nMid-task rules:\n" + section("MID"))
        return
    # owner's order 2026-12-17: planning is not done until the plan is shown to most probably reach the target.
    # Each open goal needs logger state kind 'plan', key 'goal N', value holding "evidence:" (why it will reach the
    # target: measurements, proofs, papers, brainstorm) and no "open question:" left
    try:
        with sqlite3.connect(DB) as c:
            plans = dict(c.execute("SELECT key, value FROM state WHERE kind='plan'").fetchall())
    except Exception:
        plans = {}
    unproved = [g for g in open_ if ("evidence:" not in plans.get(f"goal {g[0]}", "") or "open question:" in plans.get(f"goal {g[0]}", ""))
                ]   # owner 2026-12-17: a running measurement is no excuse either; keep planning by other means meanwhile
    if unproved:
        g = unproved[0]
        log(sid, cwd, "stop refused", f"goal {g[0]} plan not proved")
        block(f"Do not stop: goal {g[0]}'s plan is not yet shown to reach its target (\"{g[1]}\"). Keep planning: list every "
              "step to the target, check each against measurements, papers or proofs, brainstorm with Gemini (memory gemini-advisor) "
              "where ideas are missing, then save it: logger.py state plan 'goal N' 'steps ...; evidence: why it will most probably "
              "reach the target' (no 'open question:' left). A running measurement does not excuse a stop: meanwhile brainstorm, read papers, write and queue the next proof (oracle code, models). Unproved goals: " + ", ".join(str(x[0]) for x in unproved)
              + ".\nMid-task rules:\n" + section("MID"))
        return
    # owner 2026-12-19: finished/failed jobs nobody read, and running jobs nobody watches, must stop a stop
    try:
        reg = json.load(open(os.path.join(C, "jobs", "registry.json"), encoding="utf-8"))
        reg = reg if isinstance(reg, dict) else {}
        mygoals = {str(g[0]) for g in goals if mine(g[5], sid)}   # session-side (owner 2026-12-19): only jobs of this session's goals
        ended = [n for n, e in reg.items() if isinstance(e, dict) and str(e.get("goal", "")) in mygoals and
                 any(w in str(e.get("state", e.get("status", ""))) for w in ("failed", "lost", "done"))]
    except Exception:
        ended = []
    if ended:
        block("Do not stop: these jobs ended and were not acted on: " + ", ".join(ended[:8]) +
              ". Read each (jobs.py status NAME), act (fix + rerun, or use the result), then jobs.py forget NAME.")
    hb = os.path.join(C, "jobs", ".watcher")
    if running and (not os.path.exists(hb) or time.time() - os.path.getmtime(hb) > 180):
        block("Do not stop: jobs run but nothing watches them. Arm ONE Monitor (timeout 30 min, re-arm on expiry) whose loop touches "
              "~/.claude/jobs/.watcher every 30 s and prints every job that turns done/failed/lost (jobs.py ls --all).")
    # owner's order 2026-12-16: a running job is no excuse when other work is listed. Todos live in logger state
    # (kind 'todo', key 'goal N/what', value = the step, optionally 'waits: JOB'); any todo whose job is not running blocks
    try:
        with sqlite3.connect(DB) as c:
            todos = c.execute("SELECT key, value FROM state WHERE kind='todo'").fetchall()
    except Exception:
        todos = []
    ids = {str(g[0]) for g in open_}
    free = [(k, v) for k, v in todos if k.split("/", 1)[0].replace("goal ", "").strip() in ids
            and not any(f"waits: {j}" in v for j in running) and not any(f"waits: {w}" in v for w in OUTSIDE)]
    if free:
        log(sid, cwd, "stop refused", f"todo {free[0][0]} can run now")
        block("Do not stop: there is work that does not wait on any running job. Next: " + "; ".join(f"[{k}] {v}" for k, v in free[:5])
              + ". Do it now; when a step is done: logger.py state-del todo KEY (add new ones with logger.py state todo 'goal N/what' 'step')."
              + "\nMid-task rules:\n" + section("MID"))
        return
    # owner's order 2026-12-16: a FINAL goal (logger state kind 'final', key = the session that set it: conversation side, never folder side, owner 2026-12-16) outlives the goals
    # under it: with no open goal of this session left, the next step toward it must be set as a new goal
    if not open_:
        try:
            with sqlite3.connect(DB) as c:
                fin = [r for r in c.execute("SELECT key, value FROM state WHERE kind='final'").fetchall() if mine(r[0], sid)]
        except Exception:
            fin = []
        if fin:
            log(sid, cwd, "stop refused", f"final goal open: {fin[0][0]}")
            block(f"Do not stop: the final goal of this conversation is still open: \"{fin[0][1]}\". Set the next goal toward it "
                  "(logger.py goal \"WORDS\" \"MEANING\") with its full todo list, then work on it. When the final goal is "
                  f"truly reached: logger.py state-del final \"{fin[0][0]}\".\nMid-task rules:\n" + section("MID"))
            return


if __name__ == "__main__":   # goal_gate imports this file; only a real Stop runs the checks
    main()
