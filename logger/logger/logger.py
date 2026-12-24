"""Logger: a shared notebook for every Claude session on this PC.

One SQLite file (~/.claude-plus/logger/logger.db) holds three things:
  logs      - notes anyone writes (title + body), found by date span -> day -> titles -> read
  sessions  - who is alive and where they work (heartbeats), so sessions never clash
  tasks     - started/ended tasks, for time context (what ran, when, for how long)
  state     - the supreme memory: containers of live things (kind -> key -> value), e.g. schedules, accounts,
              jobs, repos, facts; shared by every session and both Claude accounts on this PC, so they stay in sync
  calls     - every tool call any session makes (tool, short summary), written by the PostToolUse hook

Same code, two doors:
  MCP server:   python logger.py serve          (registered as the "logger" MCP server)
  Command line: python logger.py <command> ...  (python logger.py -h lists them)
"""
import glob
import argparse
import json, re
import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import sqlite3
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

DB = Path(os.environ.get("LOGGER_DB") or Path(__file__).resolve().parent.parent / "logger" / "logger.db")
ALIVE_MIN = 15  # a session that has not checked in for this many minutes is "recent", not "alive"


def db():
    DB.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DB, timeout=30)
    c.row_factory = sqlite3.Row
    c.executescript("""
        PRAGMA journal_mode=WAL;
        CREATE TABLE IF NOT EXISTS logs (id INTEGER PRIMARY KEY, at REAL, session TEXT, project TEXT, title TEXT, body TEXT, tags TEXT);
        CREATE TABLE IF NOT EXISTS sessions (session TEXT PRIMARY KEY, first REAL, last REAL, project TEXT, cwd TEXT, doing TEXT, files TEXT);
        CREATE TABLE IF NOT EXISTS tasks (id INTEGER PRIMARY KEY, session TEXT, project TEXT, title TEXT, started REAL, ended REAL, outcome TEXT);
        CREATE TABLE IF NOT EXISTS goals (id INTEGER PRIMARY KEY, at REAL, session TEXT, project TEXT, words TEXT, meaning TEXT, done REAL);
        CREATE TABLE IF NOT EXISTS state (kind TEXT, key TEXT, value TEXT, at REAL, session TEXT, account TEXT, PRIMARY KEY (kind, key));
        CREATE TABLE IF NOT EXISTS calls (id INTEGER PRIMARY KEY, at REAL, session TEXT, account TEXT, project TEXT, tool TEXT, summary TEXT, ok INTEGER);
        CREATE INDEX IF NOT EXISTS calls_at ON calls(at);
        CREATE INDEX IF NOT EXISTS logs_at ON logs(at);
        CREATE INDEX IF NOT EXISTS tasks_started ON tasks(started);""")
    if "by" not in [x[1] for x in c.execute("PRAGMA table_info(goals)")]:
        c.execute("ALTER TABLE goals ADD COLUMN by TEXT")   # the session that wrote it, when it set it for another one
    if "folded" not in [x[1] for x in c.execute("PRAGMA table_info(logs)")]:
        c.execute("ALTER TABLE logs ADD COLUMN folded INTEGER")   # the fold that summarises this note (originals are kept)
    c.execute("CREATE TABLE IF NOT EXISTS folds (id INTEGER PRIMARY KEY, at REAL, session TEXT, project TEXT, title TEXT, summary TEXT,"
              " first REAL, last REAL, n INTEGER, active INTEGER DEFAULT 1)")
    c.execute("CREATE TABLE IF NOT EXISTS folders (path TEXT PRIMARY KEY, owner TEXT, goal INTEGER, at REAL, safe TEXT, safe_at REAL)")
    return c


def iso(t):
    return datetime.fromtimestamp(t).strftime("%Y-%m-%d %H:%M:%S") if t else None


def dur(s):
    s = int(s)
    return f"{s // 3600}h{s % 3600 // 60:02d}m" if s >= 3600 else f"{s // 60}m{s % 60:02d}s"


def day_range(start, end=None):
    """'2026-12-09' or '2026-12-01..2026-12-09' or (start, end) -> unix span covering whole days"""
    if end is None and start and ".." in start:
        start, end = start.split("..", 1)
    a = datetime.strptime(start, "%Y-%m-%d") if start else datetime(2000, 1, 1)
    b = datetime.strptime(end or start, "%Y-%m-%d") if (end or start) else datetime(2100, 1, 1)
    return a.timestamp(), (b + timedelta(days=1)).timestamp()


def who(session):
    return session or os.environ.get("CLAUDE_SESSION_ID") or os.environ.get("CLAUDE_CODE_SESSION_ID") or os.environ.get("LOGGER_SESSION") or f"pid-{os.getppid()}"


# ---------------------------------------------------------------- operations (shared by MCP and CLI)

def log_write(title, body="", session=None, project=None, tags=""):
    with db() as c:
        i = c.execute("INSERT INTO logs (at, session, project, title, body, tags) VALUES (?,?,?,?,?,?)",
                      (time.time(), who(session), project or os.getcwd(), title, body, tags)).lastrowid
    return {"id": i, "at": iso(time.time())}


def log_span(query="", project=""):
    """first and last log dates, and how many logs each day has"""
    with db() as c:
        rows = c.execute("SELECT date(at,'unixepoch','localtime') d, COUNT(*) n FROM logs WHERE (title LIKE ? OR body LIKE ? OR tags LIKE ?)"
                         " AND project LIKE ? GROUP BY d ORDER BY d", (f"%{query}%",) * 3 + (f"%{project}%",)).fetchall()
    return {"first": rows[0]["d"] if rows else None, "last": rows[-1]["d"] if rows else None,
            "days": {r["d"]: r["n"] for r in rows}}


def log_list(days, query="", project="", limit=200):
    """titles in a day ('2026-12-09') or day zone ('2026-12-01..2026-12-09'), newest first"""
    a, b = day_range(days)
    with db() as c:
        rows = c.execute("SELECT id, at, session, project, title, tags FROM logs WHERE at>=? AND at<? AND (title LIKE ? OR body LIKE ? OR tags LIKE ?)"
                         " AND project LIKE ? AND folded IS NULL ORDER BY at DESC LIMIT ?", (a, b, *(f"%{query}%",) * 3, f"%{project}%", limit)).fetchall()
        fs = c.execute("SELECT * FROM folds WHERE active=1 AND last>=? AND first<? AND (title LIKE ? OR summary LIKE ?) AND project LIKE ?",
                       (a, b, f"%{query}%", f"%{query}%", f"%{project}%")).fetchall()
    out = [{"id": r["id"], "at": iso(r["at"]), "title": r["title"], "session": r["session"], "project": r["project"], "tags": r["tags"]} for r in rows]
    out += [{"fold": f["id"], "at": iso(f["last"]), "title": f"[fold of {f['n']} notes] {f['title']}", "session": f["session"], "project": f["project"],
             "tags": "fold"} for f in fs]
    return sorted(out, key=lambda x: x["at"], reverse=True)


def log_read(ids):
    ids = [int(i) for i in (ids if isinstance(ids, list) else str(ids).replace(",", " ").split())]
    with db() as c:
        rows = c.execute(f"SELECT * FROM logs WHERE id IN ({','.join('?' * len(ids))}) ORDER BY at", ids).fetchall()
    return [dict(r) | {"at": iso(r["at"])} for r in rows]


def heartbeat(doing, project=None, files="", session=None):
    """say you are alive, where, and on what (call at each task switch; other sessions read it to avoid clashes)"""
    s, now = who(session), time.time()
    with db() as c:
        c.execute("INSERT INTO sessions (session, first, last, project, cwd, doing, files) VALUES (?,?,?,?,?,?,?) "
                  "ON CONFLICT(session) DO UPDATE SET last=excluded.last, project=excluded.project, cwd=excluded.cwd, "
                  "doing=excluded.doing, files=excluded.files", (s, now, now, project or os.getcwd(), os.getcwd(), doing, files))
    return {"session": s, "at": iso(now)}


def sessions(hours=24):
    """sessions seen in the last `hours`: alive (checked in within 15 min) or recent, with where they work"""
    now = time.time()
    with db() as c:
        rows = c.execute("SELECT * FROM sessions WHERE last>=? ORDER BY last DESC", (now - hours * 3600,)).fetchall()
    return [{"session": r["session"], "state": "alive" if now - r["last"] < ALIVE_MIN * 60 else "recent",
             "last_seen": iso(r["last"]), "since": iso(r["first"]), "project": r["project"], "doing": r["doing"], "files": r["files"]}
            for r in rows]


def task_start(title, project=None, session=None):
    with db() as c:
        i = c.execute("INSERT INTO tasks (session, project, title, started) VALUES (?,?,?,?)",
                      (who(session), project or os.getcwd(), title, time.time())).lastrowid
    heartbeat(title, project, session=session)
    return {"task": i, "started": iso(time.time())}


def task_end(task=None, outcome="done", session=None):
    """end a task (default: this session's newest open one)"""
    with db() as c:
        if task is None:
            r = c.execute("SELECT id FROM tasks WHERE session=? AND ended IS NULL ORDER BY started DESC LIMIT 1", (who(session),)).fetchone()
            if not r:
                return {"error": "no open task for this session"}
            task = r["id"]
        c.execute("UPDATE tasks SET ended=?, outcome=? WHERE id=?", (time.time(), outcome, int(task)))
    return {"task": int(task), "ended": iso(time.time())}


def time_context(n=10, session=None, everyone=False):
    """now, plus your n most recent tasks: started, ended, how long (open ones: running for how long)"""
    now = time.time()
    with db() as c:
        q = "SELECT * FROM tasks " + ("" if everyone else "WHERE session=? ") + "ORDER BY started DESC LIMIT ?"
        rows = c.execute(q, ((int(n),) if everyone else (who(session), int(n)))).fetchall()
    return {"now": iso(now), "tasks": [{"task": r["id"], "title": r["title"], "session": r["session"], "started": iso(r["started"]),
                                         "ended": iso(r["ended"]), "took": dur((r["ended"] or now) - r["started"]) + ("" if r["ended"] else " (running)"),
                                         "outcome": r["outcome"]} for r in rows]}


def goal_set(words, meaning, project=None, session=None, for_session=None):
    """save the user's goal in their OWN words, plus your meaning of it (what done looks like), so vague words keep the sense first given.
    for_session: give the goal to ANOTHER session (its id, or 'main' = the session holding the final goal), e.g. a
    scheduled run that found a bug; it is stored as that session's goal, marked with who added it"""
    me = who(session)
    with db() as c:
        to = for_session
        if to == "main":
            row = c.execute("SELECT key FROM state WHERE kind='final' ORDER BY at DESC LIMIT 1").fetchone()
            if not row: raise ValueError("no main session: no logger state kind 'final'")
            to = row[0]
        i = c.execute("INSERT INTO goals (at, session, project, words, meaning, by) VALUES (?,?,?,?,?,?)",
                      (time.time(), to or me, project or os.getcwd(), words, meaning, me if to and to != me else None)).lastrowid
        n = session_number(c, i)
    return {"goal": i, "session_goal": n, "at": iso(time.time()), **({"for": to} if to else {})}


def session_number(c, goal_id):
    """a goal's number inside its own session (1, 2, ...): what people read; the global id stays the key jobs and todos use"""
    r = c.execute("SELECT COUNT(*) FROM goals g, goals me WHERE me.id=? AND g.session=me.session AND g.id<=me.id", (int(goal_id),)).fetchone()
    return r[0] or None


def goal_get(project="", session=None, everyone=False, n=5):
    """the user's open goals (their words + the saved meaning), newest first: read when you cannot recall the goal word for word"""
    with db() as c:
        q = "SELECT * FROM goals WHERE done IS NULL AND project LIKE ?" + ("" if everyone else " AND session=?") + " ORDER BY at DESC LIMIT ?"
        rows = c.execute(q, (f"%{project}%", *(() if everyone else (who(session),)), int(n))).fetchall()
        nums = {r["id"]: session_number(c, r["id"]) for r in rows}
    return [{"goal": r["id"], "session_goal": nums[r["id"]], "at": iso(r["at"]), "session": r["session"], "project": r["project"], "words": r["words"], "meaning": r["meaning"],
             **({"added_by_other_session": r["by"]} if r["by"] else {})} for r in rows]


def goal_adopt(goal, old, session=None):
    """a conversation that went on under a new session id (account switch, restart) takes back its own goal;
    refused unless the goal's session is `old` exactly and that earlier id's transcript names this session's file"""
    new = who(session)
    tr = glob.glob(os.path.join(os.path.expanduser("~/.claude/projects"), "*", new + ".jsonl"))
    if not tr or old not in open(tr[0], encoding="utf-8", errors="ignore").read():
        return {"refused": f"{old} is not an earlier id of this conversation (its transcript does not name it)"}
    with db() as c:
        n = c.execute("UPDATE goals SET session=? WHERE id=? AND session=?", (new, goal, old)).rowcount
    return {"goal": goal, "moved": n, "to": new} if n else {"refused": f"goal {goal} is not owned by {old}"}


def goal_done(goal):
    """mark a goal finished (only when the user's goal is completely done)"""
    with db() as c:
        c.execute("UPDATE goals SET done=? WHERE id=?", (time.time(), int(goal)))
        paths = [r["path"] for r in c.execute("SELECT path FROM folders WHERE goal=?", (int(goal),))]
    safe = [snapshot(x, f"goal {goal} done")["safe"] for x in paths]      # a finished goal = the latest SAFE state
    return {"goal": int(goal), "done": iso(time.time()), "safe_states": safe}


def account():
    """which Claude account this session runs on (its e-mail): the app sets CLAUDE_CODE_USER_EMAIL for each session;
    ~/.claude.json (the terminal's last sign-in) only when that is missing, since it goes stale when the app switches"""
    if os.environ.get("CLAUDE_CODE_USER_EMAIL"): return os.environ["CLAUDE_CODE_USER_EMAIL"]
    try: return (json.loads((Path.home() / ".claude.json").read_text(encoding="utf-8")).get("oauthAccount") or {}).get("emailAddress", "")
    except Exception: return ""


def account_name(email=None):
    """the owner's name for an account (logger state kind=accountname, key=e-mail), else the e-mail itself"""
    email = email if email is not None else account()
    try: return (state_get("accountname", email) or [{}])[0].get("value") or email or "?"
    except Exception: return email or "?"


def state_set(kind, key, value, session=None):
    """save one live thing in the supreme memory: kind is the container (schedule, account, job, repo, fact, ...),
    key its name, value any text or JSON (e.g. a schedule's id, cron, where it runs, enabled, last run). Replaces the old value"""
    c = db()
    c.execute("INSERT OR REPLACE INTO state VALUES (?,?,?,?,?,?)", (kind, key, value, time.time(), who(session), account()))
    c.commit()
    return {"saved": f"{kind}/{key}"}


def state_get(kind="", key="", query=""):
    """read the supreme memory: everything, one container (kind), one thing (kind + key), or what contains query"""
    q, a = "SELECT * FROM state WHERE 1=1", []
    if kind: q += " AND kind=?"; a.append(kind)
    if key: q += " AND key=?"; a.append(key)
    if query: q += " AND (key LIKE ? OR value LIKE ?)"; a += [f"%{query}%"] * 2
    return [dict(r, at=iso(r["at"])) for r in db().execute(q + " ORDER BY kind, key", a)]


USER_GOAL_LOG = Path(__file__).with_name("user_given_goal.log")


def user_goal(words, clear=False, session=None):
    """USER GIVEN GOAL (owner 2026-12-19): the owner's own words for a trivial ask, or for fixing a logger bug, let this
    session act without a planned goal. Lasts 6 hours (hooks/goal_gate.py reads it), or until --clear. Every use is
    also appended to user_given_goal.log, a plain file, so it is recorded even when the database is broken."""
    sid = who(session)
    with open(USER_GOAL_LOG, "a", encoding="utf-8") as f:
        f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')}\t{sid}\t{'CLEAR' if clear else 'SET'}\t{words}\n")
    if not clear and not words.strip():
        return {"error": "give the owner's words: logger.py user-goal \"WORDS\""}
    try:
        if clear:
            return state_del("usergoal", sid)
        state_set("usergoal", sid, words, session)
    except Exception as e:   # broken database: the plain log line above already records it; the gate reads that log
        return {"user_given_goal": words, "session": sid, "database": f"broken ({type(e).__name__}); recorded in {USER_GOAL_LOG.name} only"}
    return {"user_given_goal": words, "session": sid, "lasts_hours": 6}


STOP_BLOCKS = Path(__file__).resolve().parent.parent / "hooks" / ".stop_blocks.json"


def loop_break(reason, session=None):
    """LOOP BREAK (owner 2026-12-19): lets THIS session stop when the stop hook keeps pushing it round in circles.
    Guards so it is never a bypass: 1) only works when the stop hook really blocked this session 3+ times in the last
    15 minutes (hooks/.stop_blocks.json, written by keep_going.py, not by Claude); 2) a real reason (20+ characters);
    3) at most 3 per session a day; 4) lasts 30 minutes; 5) it ONLY lets Stop through: goals, todos, the keeper and
    goal_gate are untouched; 6) every use goes to loop_break.log and a logger note the owner sees."""
    sid = who(session)
    reason = (reason or "").strip()
    if len(reason) < 20:
        return {"error": "say why it is a loop (20+ characters): what repeats and why going on cannot help"}
    now = time.time()
    try:
        hits = [t for t in json.load(open(STOP_BLOCKS)).get(sid, []) if now - t < 900]
    except Exception:
        hits = []
    if len(hits) < 3:
        return {"error": f"no loop seen: the stop hook blocked this session {len(hits)} time(s) in 15 min (needs 3+). Keep working, or ask the owner."}
    used = [r for r in db().execute("SELECT key, at FROM state WHERE kind='loopbreak'") if r["key"].startswith(sid + "/") and now - float(r["at"]) < 86400]
    if len(used) >= 3:
        return {"error": "3 loop breaks already today for this session: ask the owner instead (AskUserQuestion)."}
    with open(Path(__file__).with_name("loop_break.log"), "a", encoding="utf-8") as f:
        f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')}\t{sid}\t{len(hits)} blocks\t{reason}\n")
    state_set("loopbreak", f"{sid}/{time.time_ns()}", reason, session)
    try:
        log_write("LOOP BREAK", f"{reason} ({len(hits)} stop blocks in 15 min)", session=session)
    except Exception:
        pass
    return {"loop_break": reason, "session": sid, "stops_allowed_minutes": 30, "left_today": 2 - len(used)}


STALE_WORDS = r"\b(currently|right now|at the moment|as of (today|now)|so far|still running|for now|latest version|is now at)\b"
PATH_RE = r"(?<![\w/])([A-Za-z]:[\\/][^\s`'\"<>|*?,;)\]]+)"


def memory_update(older=2, min_notes=15, do_fold=True, home=None):
    """MEMORY UPDATER (owner 2026-12-19). 1) Billion-Context folds: every day older than `older` days with at least
    `min_notes` loose notes becomes one fold whose summary lists every note title (reversible: unfold N). 2) Stale-fact
    scan of agent prompts, CLAUDE.md files, skills and memory files: removes memory-index lines whose memory file is gone; flags lines naming a local path that no longer
    exists, and lines with time-bound words ('currently', 'right now', ...). Flags are only reported (state
    memory/last-update): a person or main Claude removes the stale fact, so nothing true is ever deleted by a guess."""
    folded = []
    if do_fold:
        for cand in memory_status(older, min_notes)["fold_candidates"]:
            ids = _ids(cand["ids"])
            with db() as c:
                rows = c.execute(f"SELECT id, title FROM logs WHERE id IN ({','.join('?' * len(ids))}) AND folded IS NULL ORDER BY id",
                                 ids).fetchall()
            if len(rows) < min_notes:
                continue
            summary = f"{cand['day']}: {len(rows)} notes, by title (unfold for the full notes):\n" + "\n".join(f"#{r['id']} {r['title']}" for r in rows)
            folded.append(fold(" ".join(str(r["id"]) for r in rows), f"Day {cand['day']} ({len(rows)} notes)", summary) | {"day": cand["day"]})
    user = Path(home) if home else Path.home(); home = user / ".claude"
    files = [*home.glob("agents/*.md"), home / "CLAUDE.md", *home.glob("skills/*/SKILL.md"), *home.glob("projects/*/memory/*.md"),
             *user.glob("Downloads/*/CLAUDE.md")]
    # Sure-stale removal: a memory index line linking to a memory file that no longer exists is removed (the file
    # itself is gone, so the line can only mislead). Everything else is only flagged.
    removed = []
    for idx in home.glob("projects/*/memory/MEMORY.md"):
        try:
            lines = idx.read_text(encoding="utf-8").splitlines()
        except UnicodeDecodeError:   # not clean UTF-8: never rewrite it (that would mangle characters); flag only
            continue
        keep = []
        for line in lines:
            m = re.search(r"\]\(([^)\s]+\.md)\)", line)
            if m and "://" not in m.group(1) and not (idx.parent / m.group(1)).exists():
                removed.append({"file": str(idx), "text": line.strip()[:160]})
            else:
                keep.append(line)
        if len(keep) != len(lines):
            idx.write_text("\n".join(keep) + "\n", encoding="utf-8", newline="\n")
    flags = []
    for f in files:
        try: lines = f.read_text(encoding="utf-8", errors="ignore").splitlines()
        except OSError: continue
        for n, line in enumerate(lines, 1):
            why = []
            for mt in ([] if "skills" in f.parts else re.finditer(PATH_RE, line)):   # skills hold example paths
                p, rest = mt.group(1).rstrip(".:"), line[mt.end():].split(" ")
                if "<" in p or "*" in p or "%" in p or "{" in p or len(p) < 6: continue
                tries = [p] + [" ".join([mt.group(1)] + rest[1:k + 1]).rstrip(".:,;)`'\"") for k in range(1, 4)]   # paths with spaces
                try:
                    if not any(Path(t).exists() for t in tries): why.append(f"missing path {p}")
                except OSError: pass
            m = re.search(STALE_WORDS, line, re.I)
            if m: why.append(f"time-bound word '{m.group(0)}'")
            if why: flags.append({"file": str(f), "line": n, "why": "; ".join(why), "text": line.strip()[:160]})
    report = {"at": time.strftime("%Y-%m-%d %H:%M"), "folded": folded, "files_scanned": len(files), "removed": removed, "flags": len(flags)}
    state_set("memory", "last-update", json.dumps(report | {"flags_list": flags[:200]}, ensure_ascii=False))
    return report | {"flags_list": flags}


def limit_stopped(hours=24.0, quiet=120, root=None):
    """Claude Code sessions stopped by a usage limit (owner 2026-12-19): the last message in the chat file is Claude's
    own 'rate_limit' error, written in the last `hours`, and quiet for `quiet` seconds. Each: id, folder, permission mode.
    The account switcher (Claude+) resumes them all 2 minutes after the signed-in account's limit resets."""
    out, now = [], time.time()
    for f in Path(root or Path.home() / ".claude" / "projects").glob("*/*.jsonl"):
        try:
            age = now - f.stat().st_mtime
            if age > hours * 3600 or age < quiet:
                continue
            with open(f, "rb") as h:
                h.seek(max(0, h.seek(0, 2) - 400000)); tail = h.read().decode("utf-8", "ignore").splitlines()[1:]
        except OSError:
            continue
        last = None
        for line in reversed(tail):
            try: d = json.loads(line)
            except ValueError: continue
            if d.get("type") in ("assistant", "user") and not d.get("isSidechain"):
                last = d; break
        if not (last and last.get("type") == "assistant" and last.get("error") == "rate_limit"):
            continue
        txt = "\n".join(tail)
        cwd = re.findall(r'"cwd":\s*"((?:[^"\\]|\\.)*)"', txt); mode = re.findall(r'"permissionMode":\s*"(\w+)"', txt)
        out.append({"session": f.stem, "cwd": json.loads('"' + cwd[-1] + '"') if cwd else None,
                    "mode": mode[-1] if mode else None, "quiet_min": round(age / 60)})
    return {"stopped_by_limit": out}


def state_del(kind, key):
    """remove one thing that is no longer live (a deleted schedule, a finished job)"""
    c = db(); n = c.execute("DELETE FROM state WHERE kind=? AND key=?", (kind, key)).rowcount; c.commit()
    return {"removed": n}


# Enforced context: kind=context entries are printed with EVERY owner prompt (hooks/prompt_memory.py) so each
# session always holds them. Defaults ship ready-made; a value "file:PATH#SECTION" is read live from that file.
DEFAULT_CONTEXT = {
    "mid-task": "file:~/.claude-plus/hooks/directives.md#MID",
    "startup-skills": "New codebase project or big task, BEFORE any plan or code: 1 /laziness (reuse what exists), "
        "2 /ponytail (smallest code), 3 /generalize (reach every case), 4 /robustness (never a quiet wrong answer), "
        "5 Spec Kit if the goal is vague: `specify init . --ai claude` then /speckit.specify -> /speckit.clarify -> "
        "/speckit.plan -> /speckit.tasks -> /speckit.implement. Finishing code: /untangle-codebase, /ponytail, "
        "/ponytail-review, /ponytail-audit, /generalize, /ship-everywhere.",
}


def context(seed=True):
    """the enforced context every session must hold: kind=context entries (defaults seeded if missing), file: values read live"""
    if seed:
        have = {r["key"] for r in state_get("context")}
        for k, v in DEFAULT_CONTEXT.items():
            if k not in have: state_set("context", k, v, "logger-default")
    out = {}
    for r in state_get("context"):
        v = r["value"]
        if v.startswith("file:"):
            path, _, sec = v[5:].partition("#")
            try:
                t = Path(path).expanduser().read_text(encoding="utf-8")
                if sec:
                    t = t.split(f"## {sec}", 1)[1].split("\n## ", 1)[0]
                v = t.strip()
            except Exception as e:
                v = f"(unreadable {v}: {type(e).__name__})"
        out[r["key"]] = v
    return out


def call_log(tool, summary="", ok=1, project=None, session=None):
    """one tool call, as the PostToolUse hook writes it (any session, any account)"""
    c = db()
    c.execute("INSERT INTO calls (at, session, account, project, tool, summary, ok) VALUES (?,?,?,?,?,?,?)",
              (time.time(), who(session), account(), project or os.getcwd(), tool, summary[:300], int(ok)))
    c.commit()
    return {"ok": True}


def calls_recent(n=50, tool="", query="", session=""):
    """the latest tool calls of every session (or one tool / text / session): what was done, by whom, when"""
    q, a = "SELECT * FROM calls WHERE 1=1", []
    if tool: q += " AND tool LIKE ?"; a.append(f"%{tool}%")
    if query: q += " AND summary LIKE ?"; a.append(f"%{query}%")
    if session: q += " AND session=?"; a.append(session)
    rows = db().execute(q + " ORDER BY at DESC LIMIT ?", a + [n]).fetchall()
    return [dict(r, at=iso(r["at"])) for r in rows]


def _ids(ids):
    """'12 13 20..25' or [12, 13] -> sorted unique ints (a..b is a range)"""
    out = set()
    for t in (ids if isinstance(ids, list) else str(ids).replace(",", " ").split()):
        t = str(t)
        if ".." in t: x, y = t.split(".."); out.update(range(int(x), int(y) + 1))
        else: out.add(int(t))
    return sorted(out)


def fold(ids, title, summary, session=None, project=None):
    """Billion-Context-style memory: fold many notes (ids '1..40 52') into one detailed summary. Reversible: the notes
    are kept and hidden from log_list (which shows the fold instead); unfold brings them back, recall searches both."""
    ids = _ids(ids)
    if not ids: raise ValueError("no note ids to fold")
    if not str(summary).strip(): raise ValueError("a fold needs a real summary (it replaces the notes in lists)")
    with db() as c:
        rows = c.execute(f"SELECT id, at, folded FROM logs WHERE id IN ({','.join('?' * len(ids))})", ids).fetchall()
        missing = sorted(set(ids) - {r["id"] for r in rows})
        if missing: raise ValueError(f"no such notes: {missing}")
        again = [r["id"] for r in rows if r["folded"]]
        if again: raise ValueError(f"already folded (unfold their fold first): {again}")
        f = c.execute("INSERT INTO folds (at, session, project, title, summary, first, last, n) VALUES (?,?,?,?,?,?,?,?)",
                      (time.time(), who(session), project or os.getcwd(), title, summary,
                       min(r["at"] for r in rows), max(r["at"] for r in rows), len(rows))).lastrowid
        c.execute(f"UPDATE logs SET folded=? WHERE id IN ({','.join('?' * len(ids))})", [f, *ids])
    return {"fold": f, "notes": len(ids)}


def unfold(fold_id):
    """Undo a fold: its notes show again in lists; the fold summary is kept but marked inactive."""
    with db() as c:
        if not c.execute("SELECT 1 FROM folds WHERE id=?", (int(fold_id),)).fetchone(): raise ValueError(f"no fold {fold_id}")
        n = c.execute("UPDATE logs SET folded=NULL WHERE folded=?", (int(fold_id),)).rowcount
        c.execute("UPDATE folds SET active=0 WHERE id=?", (int(fold_id),))
    return {"fold": int(fold_id), "notes_back": n}


def fold_read(fold_id, notes=False):
    """A fold's full summary; notes=True also returns the original notes it covers (decompress)."""
    with db() as c:
        f = c.execute("SELECT * FROM folds WHERE id=?", (int(fold_id),)).fetchone()
        if not f: raise ValueError(f"no fold {fold_id}")
        ids = [r["id"] for r in c.execute("SELECT id FROM logs WHERE folded=? ORDER BY at", (int(fold_id),))]
    out = {"fold": f["id"], "title": f["title"], "summary": f["summary"], "from": iso(f["first"]), "to": iso(f["last"]),
           "n": f["n"], "active": bool(f["active"]), "ids": ids}
    if notes: out["notes"] = log_read(ids) if ids else []
    return out


def recall(query, limit=20):
    """Search all memory, folded or not: fold summaries and every note (folded ones too), best word matches first."""
    words = [w.lower() for w in str(query).split() if w.strip()]
    if not words: return []
    like = " OR ".join(["lower(title||' '||coalesce(body,'')||' '||coalesce(tags,'')) LIKE ?"] * len(words))
    likef = " OR ".join(["lower(title||' '||summary) LIKE ?"] * len(words))
    with db() as c:
        notes = c.execute(f"SELECT id, at, title, body, folded FROM logs WHERE {like} ORDER BY at DESC LIMIT 500", [f"%{w}%" for w in words]).fetchall()
        fs = c.execute(f"SELECT id, last, title, summary, active FROM folds WHERE {likef}", [f"%{w}%" for w in words]).fetchall()
    def score(text): t = text.lower(); return sum(t.count(w) for w in words) + 3 * sum(w in t for w in words)
    hits = [{"fold": f["id"], "at": iso(f["last"]), "title": f["title"], "active": bool(f["active"]),
             "score": score(f["title"] + " " + f["summary"]) + 2} for f in fs]
    hits += [{"id": r["id"], "at": iso(r["at"]), "title": r["title"], "in_fold": r["folded"],
              "score": score(r["title"] + " " + (r["body"] or ""))} for r in notes]
    return sorted(hits, key=lambda h: (-h["score"], h["at"]), reverse=False)[:int(limit)]


TX_DB = Path(__file__).with_name("transcripts.db")   # the chat-transcript index (kept apart: big, rebuildable)
TX_ROOT = Path.home() / ".claude" / "projects"


def _tx_text(m):
    """the searchable words of one transcript line: what the user and Claude said, the tools' inputs and short results"""
    t, msg = m.get("type"), m.get("message") or {}
    if t not in ("user", "assistant") or not isinstance(msg, dict):
        return t == "queue-operation" and m.get("content") and ("user", str(m["content"])) or None
    c, out = msg.get("content"), []
    for b in ([{"type": "text", "text": c}] if isinstance(c, str) else c if isinstance(c, list) else []):
        if not isinstance(b, dict): continue
        if b.get("type") == "text": out.append(b.get("text") or "")
        elif b.get("type") == "tool_use": out.append(f"[{b.get('name')}] " + json.dumps(b.get("input"), ensure_ascii=False)[:2000])
        elif b.get("type") == "tool_result":
            r = b.get("content")
            r = r if isinstance(r, str) else " ".join(x.get("text", "") for x in r if isinstance(x, dict)) if isinstance(r, list) else ""
            out.append("[result] " + r[:1500])
    text = "\n".join(x for x in out if x)
    return (msg.get("role") or t, text) if text.strip() else None


def tx_index(budget=None):
    """bring the transcript index up to date: only the bytes added since the last run are read.
    `budget`: stop after this many seconds (the rest is read next time). Returns what was read."""
    import sqlite3
    t0, files, lines = time.time(), 0, 0
    c = sqlite3.connect(TX_DB, timeout=30)
    c.execute("CREATE TABLE IF NOT EXISTS files (path TEXT PRIMARY KEY, off INTEGER)")
    c.execute("CREATE VIRTUAL TABLE IF NOT EXISTS tx USING fts5(text, role UNINDEXED, session UNINDEXED, project UNINDEXED, at UNINDEXED, file UNINDEXED, tokenize='trigram')")
    done = dict(c.execute("SELECT path, off FROM files"))
    for f in sorted(TX_ROOT.glob("**/*.jsonl"), key=lambda f: f.stat().st_mtime):
        size, off = f.stat().st_size, done.get(str(f), 0)
        if size < off: off = 0; c.execute("DELETE FROM tx WHERE file=?", (str(f),))   # rewritten file: read again
        if size == off: continue
        rows = []
        with open(f, "rb") as h:
            h.seek(off)
            for raw in h:
                if not raw.endswith(b"\n"): break   # a line still being written: next time
                off += len(raw)
                try: m = json.loads(raw)
                except ValueError: continue
                got = _tx_text(m)
                if got: rows.append((got[1], got[0], m.get("sessionId", ""), f.parent.name, m.get("timestamp", ""), str(f)))
        c.executemany("INSERT INTO tx (text, role, session, project, at, file) VALUES (?,?,?,?,?,?)", rows)
        c.execute("INSERT OR REPLACE INTO files VALUES (?,?)", (str(f), off))
        c.commit(); files += 1; lines += len(rows)
        if budget and time.time() - t0 > budget: break
    c.close()
    return {"files_read": files, "lines_added": lines, "seconds": round(time.time() - t0, 1)}


def _snip(text, words, width=110):
    t = text or ""; low = t.lower()
    i = min([low.find(w) for w in words if low.find(w) >= 0] or [0])
    a = max(0, i - width // 3)
    return ("..." if a else "") + " ".join(t[a:a + width].split()) + ("..." if a + width < len(t) else "")


def search(keyword, where="all", limit=30, session="", budget=20):
    """Find every entry holding the keyword(s), anywhere: notes (folded too), folds, goals, state (facts, todos,
    schedules ...), the tool-call log and every chat transcript (user, Claude, tool inputs/results).
    Several words = all must appear; "quoted words" = that exact phrase. Newest first. `where`: all or a comma list of
    notes,folds,goals,state,calls,chats. The chat index is brought up to date first (at most `budget` seconds)."""
    import shlex
    try: terms = [w.lower() for w in shlex.split(str(keyword)) if w.strip()]
    except ValueError: terms = [w.lower() for w in str(keyword).split() if w.strip()]
    if not terms: return {"error": "give a keyword"}
    want = {x.strip() for x in where.split(",")} if where != "all" else {"notes", "folds", "goals", "state", "calls", "chats"}
    hits = []
    def like(cols):
        return " AND ".join([f"lower({cols}) LIKE ?"] * len(terms)), [f"%{w}%" for w in terms]
    with db() as c:
        if "notes" in want:
            q, a = like("title||' '||coalesce(body,'')||' '||coalesce(tags,'')")
            for r in c.execute(f"SELECT id, at, title, body, folded, session FROM logs WHERE {q}" + (" AND session=?" if session else "") + " ORDER BY at DESC LIMIT ?", a + ([session] if session else []) + [limit]):
                hits.append({"in": "note", "id": r["id"], "at": iso(r["at"]), "title": r["title"], "folded": r["folded"], "text": _snip(r["title"] + " | " + (r["body"] or ""), terms)})
        if "folds" in want:
            q, a = like("title||' '||summary")
            for r in c.execute(f"SELECT id, last, title, summary FROM folds WHERE {q} ORDER BY last DESC LIMIT ?", a + [limit]):
                hits.append({"in": "fold", "id": r["id"], "at": iso(r["last"]), "title": r["title"], "text": _snip(r["summary"], terms)})
        if "goals" in want:
            q, a = like("coalesce(words,'')||' '||coalesce(meaning,'')")
            for r in c.execute(f"SELECT id, at, words, meaning, done FROM goals WHERE {q} ORDER BY at DESC LIMIT ?", a + [limit]):
                hits.append({"in": "goal", "id": r["id"], "at": iso(r["at"]), "done": bool(r["done"]), "text": _snip((r["words"] or "") + " | " + (r["meaning"] or ""), terms)})
        if "state" in want:
            q, a = like("kind||' '||key||' '||coalesce(value,'')")
            for r in c.execute(f"SELECT kind, key, value, at FROM state WHERE {q} ORDER BY at DESC LIMIT ?", a + [limit]):
                hits.append({"in": "state", "id": f"{r['kind']}/{r['key']}", "at": iso(r["at"]), "text": _snip(r["key"] + " = " + (r["value"] or ""), terms)})
        if "calls" in want:
            q, a = like("tool||' '||coalesce(summary,'')")
            for r in c.execute(f"SELECT id, at, tool, summary, session FROM calls WHERE {q}" + (" AND session=?" if session else "") + " ORDER BY at DESC LIMIT ?", a + ([session] if session else []) + [limit]):
                hits.append({"in": "call", "id": r["id"], "at": iso(r["at"]), "title": r["tool"], "text": _snip(r["summary"] or "", terms)})
    if "chats" in want:
        import sqlite3
        idx = tx_index(budget)
        tc = sqlite3.connect(TX_DB, timeout=30); tc.row_factory = sqlite3.Row
        long_ = [w for w in terms if len(w) >= 3]   # the trigram index finds words of 3+ letters; shorter ones are checked by LIKE
        sql = "SELECT text, role, session, project, at FROM tx WHERE " + " AND ".join(["tx MATCH ?"] * len(long_) + ["lower(text) LIKE ?"] * (len(terms) - len(long_)))
        args = ['"' + w.replace('"', '""') + '"' for w in long_] + [f"%{w}%" for w in terms if len(w) < 3]
        if session: sql += " AND session=?"; args.append(session)
        for r in tc.execute(sql + " ORDER BY at DESC LIMIT ?", args + [limit]):
            hits.append({"in": "chat", "id": r["session"], "at": r["at"], "title": f"{r['role']} ({r['project']})", "text": _snip(r["text"], terms)})
        tc.close()
        if idx["files_read"] and idx["seconds"] >= budget: hits.append({"in": "note-to-you", "text": "chat index still catching up: run `logger.py tx-index` (no time limit) for full chat results"})
    hits.sort(key=lambda h: str(h.get("at") or ""), reverse=True)
    return {"keyword": keyword, "found": len(hits), "hits": hits[:int(limit)]}


def memory_status(older_days=3, min_notes=15):
    """How much memory is folded, and which older days still have many loose notes (good to fold)."""
    cut = time.time() - older_days * 86400
    with db() as c:
        tot = c.execute("SELECT COUNT(*) n, SUM(folded IS NOT NULL) f FROM logs").fetchone()
        folds = c.execute("SELECT COUNT(*) FROM folds WHERE active=1").fetchone()[0]
        days = c.execute("SELECT date(at,'unixepoch','localtime') d, COUNT(*) n, MIN(id) a, MAX(id) b FROM logs WHERE folded IS NULL AND at<?"
                         " GROUP BY d HAVING n>=? ORDER BY d", (cut, min_notes)).fetchall()
    return {"notes": tot["n"], "folded": tot["f"] or 0, "loose": tot["n"] - (tot["f"] or 0), "folds": folds,
            "fold_candidates": [{"day": d["d"], "loose": d["n"], "ids": f"{d['a']}..{d['b']}"} for d in days]}


SAFE = DB.parent / "safe"          # safe states: SAFE/<folder name>-<hash>/<stamp>
WORK = DB.parent / "work"          # duplicates other agents work in: WORK/<folder name>-<session>-<stamp>
SKIP = shutil_ignore = ("node_modules", ".codegraph", "__pycache__", ".venv", "venv")


def _norm(path):
    return str(Path(path).expanduser().resolve()).replace("\\", "/").rstrip("/").lower()


def _drop_quotes(t):
    """the owner's own lines only: a quoted Claude reply (a '<!-- reply N -->' marker, then '> ' lines) is Claude's text"""
    import re as _re
    t = _re.sub(r"<!-- reply[^>]*-->", "", t)
    return "\n".join(l for l in t.splitlines() if not l.lstrip().startswith(">"))


def _owner_text(m):
    """the owner's own typed text of one chat line, or None (tool results, hook text and Claude's lines are not)"""
    at = m.get("attachment") if m.get("type") == "attachment" else None
    if isinstance(at, dict):   # a message the owner typed while Claude was working (queued, then shown mid-turn)
        ok = at.get("type") == "queued_command" and (at.get("origin") or {}).get("kind") == "human" and not m.get("isSidechain")
        if not ok: return None
        pr = at.get("prompt") or ""
        if isinstance(pr, list): pr = "\n".join(b.get("text", "") for b in pr if isinstance(b, dict) and b.get("type") == "text")
        return _drop_quotes(pr).strip() or None if isinstance(pr, str) else None
    if m.get("type") != "user" or m.get("isMeta") or m.get("isSidechain") or m.get("isCompactSummary"): return None
    c = (m.get("message") or {}).get("content")
    if isinstance(c, str): t = c
    elif isinstance(c, list):
        if any(isinstance(b, dict) and b.get("type") == "tool_result" for b in c): return None
        t = "\n".join(b.get("text", "") for b in c if isinstance(b, dict) and b.get("type") == "text")
    else: return None
    import re as _re
    t = _re.sub(r"<system-reminder>.*?</system-reminder>", "", t, flags=_re.S)
    t = _drop_quotes(t).strip()
    if not t or t.startswith("This session is being continued from a previous conversation") or t.startswith("<command-") or t.startswith("<task-notification>") or t.startswith("<local-command"): return None
    return t

def helper_brief(key):
    """the head of a helper's brief (owner 2026-12-21: main Claude is the keeper of its helpers): the todo's done-when
    copied word for word from the logger, never retold, and the proof rule the helper must meet before it reports"""
    r = state_get("todo", key)
    rows = r if isinstance(r, list) else (r or {}).get("rows") or ([r] if isinstance(r, dict) and r.get("value") else [])
    row = next((x for x in rows if isinstance(x, dict) and x.get("key") == key), None)
    if not row: return {"error": f"no todo named {key!r} (logger.py states todo lists them)"}
    return {"key": key, "brief": (
        f"You work on \"{key}\". The step, word for word from the plan (main Claude checks you against exactly this):\n"
        f"  {row['value']}\n"
        "Your task below is one part of it. Before you reply: run the checks yourself and paste the exact proof lines "
        "(command + its output line, or job log path + line). If any part of your task is not done, start your reply with "
        "NOT DONE and say what is missing; never call a part done without its proof line. Report only to main Claude; "
        "never write to the logger; never commit or push.")}


def owner_said(words, session=None, log=True):
    """PROOF OF OWNER WORDS (owner 2026-12-20: 'add a logger function ... that makes prooving what i said easier').
    Finds the owner's own chat messages holding `words` (exact text, case and spaces ignored) in every chat file,
    newest first, and (log=True) saves the newest one WORD FOR WORD as a note 'OWNER WORDS' with its chat file, line
    and time, so the keeper can check it by reading that one line. Only lines the owner typed count: never Claude's
    lines, tool output or hook text. Nothing found = an error, never a guess."""
    import re as _re
    norm = lambda x: _re.sub(r"\s+", " ", x).strip().lower()
    want = norm(words or "")
    if len(want) < 8: return {"error": "give at least 8 characters of the owner's exact words"}
    hits = []
    for f in sorted((Path.home() / ".claude" / "projects").glob("*/*.jsonl"), key=lambda f: f.stat().st_mtime, reverse=True):
        try: lines = f.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError: continue
        key = max(_re.findall(r"[a-z0-9]+", want), key=len, default="")   # cheap text check before reading the line
        for i, ln in enumerate(lines, 1):
            if key not in ln.lower(): continue
            try: m = json.loads(ln)
            except ValueError: continue
            t = _owner_text(m)
            if t and want in norm(t): hits.append({"file": str(f), "line": i, "at": m.get("timestamp", ""), "session": m.get("sessionId", ""), "text": t})
        if len(hits) >= 5: break
    if not hits: return {"error": f"no owner message holds: {words!r} (only text the owner typed counts)"}
    hits.sort(key=lambda h: h["at"], reverse=True)
    h = hits[0]
    out = {"found": len(hits), "newest": h, "others": [{k: x[k] for k in ("file", "line", "at")} for x in hits[1:]]}
    if log:
        out["note"] = log_write("OWNER WORDS (copied from chat by owner-said): " + h["text"][:120],
                                f"VERBATIM: {h['text']}\nSOURCE: {h['file']} line {h['line']} at {h['at']} (session {h['session']})\n"
                                f"CHECK: logger.py owner-said \"{words}\" --no-log, or read that line of that file.", session, tags="owner-words")
    return out

def folder_owner(path):
    """Who owns the acquired folder that contains `path` (None: free)."""
    q = _norm(path)
    with db() as c:
        for r in c.execute("SELECT path, owner FROM folders"):
            if q == r["path"] or q.startswith(r["path"] + "/"): return {"folder": r["path"], "owner": r["owner"]}
    return None


def acquire(path, owner, goal=None):
    """KEEPER ONLY. Give a project folder to one session: no other session may write in it (hooks/folder_guard.py).
    Others work in a duplicate of its latest safe state."""
    p = Path(path).expanduser().resolve(); p.mkdir(parents=True, exist_ok=True)
    k = _norm(p)
    with db() as c:
        for r in c.execute("SELECT path, owner FROM folders"):
            if r["path"] != k and (k.startswith(r["path"] + "/") or r["path"].startswith(k + "/")) and r["owner"] != owner:
                raise ValueError(f"overlaps {r['path']}, owned by {r['owner']}")
        old = c.execute("SELECT owner FROM folders WHERE path=?", (k,)).fetchone()
        if old and old["owner"] != owner: raise ValueError(f"{k} is owned by {old['owner']}: release it first")
        c.execute("INSERT OR REPLACE INTO folders (path, owner, goal, at, safe, safe_at) VALUES (?,?,?,?,"
                  "(SELECT safe FROM folders WHERE path=?),(SELECT safe_at FROM folders WHERE path=?))",
                  (k, owner, int(goal) if goal else None, time.time(), k, k))
    return {"folder": k, "owner": owner, "goal": goal}


def release(path):
    """KEEPER ONLY. Free a folder (its safe states stay)."""
    k = _norm(path)
    with db() as c:
        if not c.execute("DELETE FROM folders WHERE path=?", (k,)).rowcount: raise ValueError(f"{k} is not acquired")
    return {"released": k}


def snapshot(path, why=""):
    """Save the folder's current files as its latest SAFE state (done by goal_done for the goal's folders)."""
    import hashlib, shutil
    k = _norm(path)
    if not Path(k).is_dir(): raise ValueError(f"no folder {k}")
    dest = SAFE / f"{Path(k).name}-{hashlib.md5(k.encode()).hexdigest()[:6]}" / time.strftime("%Y%m%d-%H%M%S")
    shutil.copytree(k, dest, ignore=shutil.ignore_patterns(*SKIP))
    (dest / ".safe-state.txt").write_text(f"{k}\n{iso(time.time())}\n{why}\n", encoding="utf-8")
    with db() as c: c.execute("UPDATE folders SET safe=?, safe_at=? WHERE path=?", (str(dest), time.time(), k))
    return {"folder": k, "safe": str(dest)}


def duplicate(path, session=None):
    """Your own copy of a folder's latest SAFE state, to work in (never in the owner's folder)."""
    import shutil
    k = _norm(path)
    with db() as c: r = c.execute("SELECT safe FROM folders WHERE path=?", (k,)).fetchone()
    if not r: raise ValueError(f"{k} is not acquired: work in it normally")
    if not r["safe"] or not Path(r["safe"]).is_dir(): raise ValueError(f"{k} has no safe state yet (none of its goals is done)")
    dest = WORK / f"{Path(k).name}-{who(session)[:8]}-{time.strftime('%Y%m%d-%H%M%S')}"
    shutil.copytree(r["safe"], dest)
    return {"from": r["safe"], "work_in": str(dest)}


def folders():
    """Every acquired folder: owner session, goal, latest safe state."""
    with db() as c:
        return [{"folder": r["path"], "owner": r["owner"], "goal": r["goal"], "since": iso(r["at"]),
                 "safe": r["safe"], "safe_at": iso(r["safe_at"]) if r["safe_at"] else None} for r in c.execute("SELECT * FROM folders ORDER BY at")]


OPS = {"helper_brief": helper_brief, "owner_said": owner_said, "folders": folders, "folder_owner": folder_owner, "snapshot": snapshot, "duplicate": duplicate, "fold": fold, "unfold": unfold, "fold_read": fold_read, "recall": recall, "search": search, "tx_index": tx_index, "memory_status": memory_status, "goal_set": goal_set, "goal_get": goal_get, "goal_done": goal_done, "log_write": log_write, "log_span": log_span, "log_list": log_list, "log_read": log_read, "heartbeat": heartbeat,
       "sessions": sessions, "task_start": task_start, "task_end": task_end, "time_context": time_context,
       "state_set": state_set, "state_get": state_get, "state_del": state_del, "calls_recent": calls_recent, "call_log": call_log,
       "user_goal": user_goal, "loop_break": loop_break, "limit_stopped": limit_stopped, "memory_update": memory_update}


def _accounts(name, mod="accounts"):
    """a function of a module next to this file (accounts.py, timers.py) as an MCP tool (same arguments and description)"""
    sys.path.insert(0, str(Path(__file__).parent))
    f = getattr(__import__(mod), name)
    def op(**k): return f(**k)
    op.__doc__, op.__signature__ = f.__doc__, __import__("inspect").signature(f)
    return op


for _n, _f in (("accounts", "listing"), ("account_add", "add"), ("account_del", "remove"), ("limit_hit", "limit_hit")):
    OPS[_n] = _accounts(_f)
for _n, _f in (("timer_set", "set_timer"), ("timer_list", "list_timers"), ("timer_del", "del_timer"), ("alarm_set", "alarm_set")):
    OPS[_n] = _accounts(_f, "timers")


# ---------------------------------------------------------------- MCP server


def progress_set(item, pct, why, session=None):
    """record a progress estimate (0-100) for one part of the final goal, with the reason; the old value is kept so a
    later report can say what changed and why (no more numbers that drift between reports)"""
    old = state_get("progress", item)
    prev = json.loads(old[0]["value"]) if old else {}
    v = {"pct": int(pct), "why": why, "prev": prev.get("pct"), "prev_why": prev.get("why"), "prev_at": old[0]["at"] if old else None}
    state_set("progress", item, json.dumps(v), session)
    log_write(f"progress {item}: {prev.get('pct')} -> {int(pct)}", why, session, tags="progress")
    return v


def progress():
    """every progress estimate, its change from the one before, and the overall (plain mean of the parts)"""
    rows = [dict(json.loads(r["value"]), item=r["key"], at=r["at"]) for r in state_get("progress")]
    return {"overall": round(sum(r["pct"] for r in rows) / len(rows)) if rows else None, "parts": rows}


def brief(session=None):
    """one call instead of five: open goals, each todo split into FREE (nothing to wait on) / waits a running job /
    waits outside / waits a DEAD job (named job not running: a lie to fix), plus finished jobs not yet read"""
    import subprocess
    jobs = subprocess.run([sys.executable, str(Path(__file__).resolve().parent.parent / "jobs/jobs.py"), "ls", "--all"], capture_output=True, text=True).stdout
    state = {l.split()[0]: l.split()[1] for l in jobs.splitlines() if l.strip()}
    running = {j for j, st in state.items() if st in ("running", "queued")}
    outside = ("release-ready", "gpu-rig", "owner", "kaggle-slots")
    out = {"free": [], "running": [], "outside": [], "dead": []}
    for t in state_get("todo"):
        w = t["value"].rsplit("waits:", 1)[-1].strip().split()[0].strip(";,.") if "waits:" in t["value"] else "none"
        k = "free" if w in ("none", "") else "running" if w in running else "outside" if w in outside else "dead"
        out[k].append(f"{t['key']} [{w}]")
    return {"goals": [f"{g['goal']}: {(g.get('words') or '')[:60]}" for g in goal_get(session=session, everyone=True, n=50)],
            "todos": out, "jobs_unread": [f"{j} {st}" for j, st in state.items() if st not in ("running", "queued")]}

# measured 2026-12-24: in a week of daily work nobody called these as tools. They stay as commands (logger.py --help), and Claude no longer reads about them in every chat
BY_COMMAND = {"snapshot", "tx_index", "call_log", "calls_recent", "fold", "unfold", "fold_read", "folders", "folder_owner", "task_start", "task_end", "log_span", "limit_stopped", "memory_update", "memory_status", "duplicate", "accounts", "account_add", "account_del", "limit_hit"}


def serve():
    """the MCP protocol (JSON-RPC 2.0 over stdin/stdout), by hand: no library, so no version can break it"""
    import inspect
    sys.stdin.reconfigure(encoding="utf-8", errors="replace")   # Windows reads it as another alphabet: a note in Japanese was refused
    instructions = ("CRITICAL shared memory (also holds the USER GOAL: goal_set on every new goal with their words + your meaning; goal_get whenever you cannot recall it word for word) for every Claude session on this PC. At session start: sessions() to see who else "
                    "works where, time_context() to know the time, log_list() and search() to recall. At every task switch, "
                    "notification or milestone: log_write() a short note and heartbeat() what you now do and which files you "
                    "touch. Never edit files another alive session lists. SUPREME MEMORY: "
                    "state_set/state_get keep live things (schedules local+cloud, accounts, jobs, repos, standing facts) for all accounts. "
                    "More as commands: logger.py --help.")

    def schema(f):
        props, req = {}, []
        for n, p in inspect.signature(f).parameters.items():
            d = p.default
            t = "integer" if isinstance(d, int) and not isinstance(d, bool) else "number" if isinstance(d, float) else \
                "boolean" if isinstance(d, bool) else "string"
            props[n] = {"type": t} if n != "ids" else {"type": "string", "description": "ids, comma or space separated"}
            if d is inspect.Parameter.empty:
                req.append(n)
        return {"type": "object", "properties": props, "required": req}

    tools = [{"name": n, "description": (f.__doc__ or n).strip(), "inputSchema": schema(f)} for n, f in OPS.items() if n not in BY_COMMAND]
    out = sys.stdout

    def send(msg):
        out.write(json.dumps(msg, ensure_ascii=False) + "\n")
        out.flush()

    for line in sys.stdin:
        if not line.strip():
            continue
        try:
            m = json.loads(line)
        except ValueError:
            continue
        i, meth = m.get("id"), m.get("method")
        if i is None:  # a notification: nothing to answer
            continue
        if meth == "initialize":
            r = {"protocolVersion": m.get("params", {}).get("protocolVersion", "2025-06-18"), "capabilities": {"tools": {}},
                 "serverInfo": {"name": "logger", "version": "1.0"}, "instructions": instructions}
        elif meth == "tools/list":
            r = {"tools": tools}
        elif meth == "tools/call":
            p = m.get("params", {})
            try:
                res = OPS[p["name"]](**(p.get("arguments") or {}))
                r = {"content": [{"type": "text", "text": json.dumps(res, indent=1, ensure_ascii=False)}]}
            except Exception as e:
                r = {"content": [{"type": "text", "text": f"{type(e).__name__}: {e}"}], "isError": True}
        elif meth == "ping":
            r = {}
        else:
            send({"jsonrpc": "2.0", "id": i, "error": {"code": -32601, "message": f"unknown method {meth}"}})
            continue
        send({"jsonrpc": "2.0", "id": i, "result": r})


# ---------------------------------------------------------------- command line

def cli(argv):
    a = argparse.ArgumentParser(prog="logger", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--session", help="your session id (default: $CLAUDE_SESSION_ID, $LOGGER_SESSION, or the parent process)")
    s = a.add_subparsers(dest="cmd", required=True)
    s.add_parser("serve", help="run as the MCP server")
    w = s.add_parser("write", help="write a log"); w.add_argument("title"); w.add_argument("body", nargs="?", default=""); w.add_argument("--project"); w.add_argument("--tags", default="")
    sp = s.add_parser("span", help="first/last log dates and logs per day"); sp.add_argument("--query", default=""); sp.add_argument("--project", default="")
    l = s.add_parser("list", help="titles in a day or day zone (YYYY-MM-DD or A..B)"); l.add_argument("days"); l.add_argument("--query", default=""); l.add_argument("--project", default="")
    r = s.add_parser("read", help="read logs by id"); r.add_argument("ids", nargs="+")
    h = s.add_parser("heartbeat", help="say where you work and on what"); h.add_argument("doing"); h.add_argument("--project"); h.add_argument("--files", default="")
    se = s.add_parser("sessions", help="alive and recent sessions"); se.add_argument("--hours", type=float, default=24)
    ts = s.add_parser("start", help="start a task"); ts.add_argument("title"); ts.add_argument("--project")
    te = s.add_parser("end", help="end a task (default: your newest open one)"); te.add_argument("task", nargs="?", type=int); te.add_argument("--outcome", default="done")
    tc = s.add_parser("time", help="time context: now and your n latest tasks"); tc.add_argument("n", nargs="?", type=int, default=10); tc.add_argument("--all", action="store_true")
    gs = s.add_parser("goal", help="save the user's goal: their words + your meaning"); gs.add_argument("words"); gs.add_argument("meaning"); gs.add_argument("--project"); gs.add_argument("--for", dest="for_session", help="another session's id, or 'main'")
    gg = s.add_parser("goals", help="open user goals (words + meaning)"); gg.add_argument("--project", default=""); gg.add_argument("--all", action="store_true")
    ga = s.add_parser("goal-adopt", help="take back a goal set under an earlier id of this conversation"); ga.add_argument("goal", type=int); ga.add_argument("old")
    gd = s.add_parser("goal-done", help="mark a goal finished"); gd.add_argument("goal", type=int)
    ss = s.add_parser("state", help="save a live thing: KIND KEY VALUE"); ss.add_argument("kind"); ss.add_argument("key"); ss.add_argument("value")
    sg = s.add_parser("states", help="read live things"); sg.add_argument("kind", nargs="?", default=""); sg.add_argument("key", nargs="?", default=""); sg.add_argument("--query", default="")
    sd = s.add_parser("state-del", help="remove a live thing"); sd.add_argument("kind"); sd.add_argument("key")
    cl = s.add_parser("call", help="log a tool call"); cl.add_argument("tool"); cl.add_argument("summary", nargs="?", default=""); cl.add_argument("--fail", action="store_true")
    cr = s.add_parser("calls", help="latest tool calls"); cr.add_argument("n", nargs="?", type=int, default=50); cr.add_argument("--tool", default=""); cr.add_argument("--query", default="")
    s.add_parser("context", help="the enforced context printed with every prompt (set: state context KEY VALUE)")
    s.add_parser("accounts", help="Claude accounts in the rotation: active, free, free again at")
    aa = s.add_parser("account-add", help="add an account (its e-mail) to the rotation"); aa.add_argument("email")
    ad = s.add_parser("account-del", help="remove an account from the rotation"); ad.add_argument("email")
    tm = s.add_parser("timer", help="message Claude at a PC-clock time or after a countdown: WHEN MESSAGE [--repeat R] (see timers.py)"); tm.add_argument("when"); tm.add_argument("message"); tm.add_argument("--repeat", default="")
    al = s.add_parser("alarm", help="ALARM by date, or by a cron formula; late rather than never: MESSAGE --day 2026-12-24 --time 09:00 | --formula '0 9 * * 1-5'"); al.add_argument("message"); al.add_argument("--day", default=""); al.add_argument("--time", default=""); al.add_argument("--formula", default="")
    s.add_parser("timers", help="every timer and its next firing (local PC time)")
    tdl = s.add_parser("timer-del", help="remove a timer"); tdl.add_argument("timer")
    td = s.add_parser("timers-due", help="timers due now (taken: moved on or removed)"); td.add_argument("--peek", action="store_true")
    s.add_parser("timer-watch", help="wait for this session's next due timer, print it, end (run it as a Monitor: it wakes Claude)")
    pg = s.add_parser("progress-set", help="record a progress %% for one part, with why (old value kept)"); pg.add_argument("item"); pg.add_argument("pct", type=int); pg.add_argument("why")
    s.add_parser("progress", help="every progress %%, what changed since last, overall")
    s.add_parser("brief", help="goals + todos split free/running/outside/dead + unread jobs, in one call")
    fo = s.add_parser("fold", help="fold notes ('1..40 52') into one summary; reversible"); fo.add_argument("ids"); fo.add_argument("title"); fo.add_argument("summary"); fo.add_argument("--project")
    uf = s.add_parser("unfold", help="undo a fold: its notes show again"); uf.add_argument("fold", type=int)
    fr = s.add_parser("fold-read", help="a fold's summary (--notes: with the original notes)"); fr.add_argument("fold", type=int); fr.add_argument("--notes", action="store_true")
    rc = s.add_parser("recall", help="search all memory, folded or not, best matches first"); rc.add_argument("query"); rc.add_argument("--limit", type=int, default=20)
    se = s.add_parser("search", help="every entry with the keyword(s): notes, folds, goals, state, tool calls, chat transcripts"); se.add_argument("keyword"); se.add_argument("--where", default="all"); se.add_argument("--limit", type=int, default=30); se.add_argument("--in-session", dest="insession", default=""); se.add_argument("--budget", type=float, default=20)
    s.add_parser("tx-index", help="bring the chat-transcript search index fully up to date")
    aq = s.add_parser("acquire", help="KEEPER ONLY: give a folder to one session"); aq.add_argument("path"); aq.add_argument("owner"); aq.add_argument("--goal", type=int)
    rl = s.add_parser("release", help="KEEPER ONLY: free a folder"); rl.add_argument("path")
    sn = s.add_parser("snapshot", help="save a folder as its latest safe state"); sn.add_argument("path"); sn.add_argument("--why", default="")
    du = s.add_parser("duplicate", help="your own copy of a folder's latest safe state"); du.add_argument("path")
    s.add_parser("folders", help="acquired folders, owners, safe states")
    fw = s.add_parser("owner", help="who owns the folder holding a path"); fw.add_argument("path")
    ms = s.add_parser("memory", help="how much is folded + older days worth folding"); ms.add_argument("--older", type=int, default=3); ms.add_argument("--min", type=int, default=15)
    s.add_parser("limit-hit", help="the signed-in account reached its usage limit: mark it, name the next free one")
    lb = s.add_parser("loop-break", help="LOOP BREAK: stop when the stop hook loops (needs 3+ stop blocks in 15 min; 3 a day; 30 min; only lets Stop through)")
    lb.add_argument("reason")
    ug = s.add_parser("user-goal", help="USER GIVEN GOAL: the owner's own words let this session act without a planned goal for 6 hours (trivial asks, or fixing a logger bug); --clear ends it")
    ug.add_argument("words", nargs="?", default=""); ug.add_argument("--clear", action="store_true")
    mu = s.add_parser("memory-update", help="MEMORY UPDATER: fold days older than --older into title summaries, flag stale facts in prompts/memory files"); mu.add_argument("--older", type=int, default=2); mu.add_argument("--min", type=int, default=15); mu.add_argument("--no-fold", action="store_true")
    ls_ = s.add_parser("limit-stopped", help="sessions stopped by a usage limit (resumed 2 min after the reset by Claude+)"); ls_.add_argument("--hours", type=float, default=24)
    hb = s.add_parser("helper-brief", help="HELPERS: head of a helper brief: the todo's done-when word for word + the proof rule"); hb.add_argument("key")
    osd = s.add_parser("owner-said", help="PROOF: copy the owner's own chat message holding WORDS into a note (OWNER WORDS) with file+line"); osd.add_argument("words"); osd.add_argument("--no-log", action="store_true")
    o = a.parse_args(argv)
    try: sys.stdout.reconfigure(encoding="utf-8", errors="replace")   # chat text holds arrows etc.; a Windows console code page must not crash a command
    except (AttributeError, ValueError): pass
    sys.path.insert(0, str(Path(__file__).parent))
    import accounts, timers
    if o.cmd == "serve":
        return serve()
    S = o.session
    out = {"helper-brief": lambda: helper_brief(o.key), "owner-said": lambda: owner_said(o.words, S, not o.no_log), "write": lambda: log_write(o.title, o.body, S, o.project, o.tags), "span": lambda: log_span(o.query, o.project),
           "progress-set": lambda: progress_set(o.item, o.pct, o.why, S), "progress": progress, "brief": lambda: brief(S),
           "fold": lambda: fold(o.ids, o.title, o.summary, S, o.project), "unfold": lambda: unfold(o.fold),
           "fold-read": lambda: fold_read(o.fold, o.notes), "recall": lambda: recall(o.query, o.limit), "search": lambda: search(o.keyword, o.where, o.limit, o.insession, o.budget), "tx-index": lambda: tx_index(),
           "memory": lambda: memory_status(o.older, o.min),
           "acquire": lambda: acquire(o.path, o.owner, o.goal), "release": lambda: release(o.path),
           "snapshot": lambda: snapshot(o.path, o.why), "duplicate": lambda: duplicate(o.path, S),
           "folders": folders, "owner": lambda: folder_owner(o.path),
           "list": lambda: log_list(o.days, o.query, o.project), "read": lambda: log_read(o.ids),
           "heartbeat": lambda: heartbeat(o.doing, o.project, o.files, S), "sessions": lambda: sessions(o.hours),
           "start": lambda: task_start(o.title, o.project, S), "end": lambda: task_end(o.task, o.outcome, S),
           "time": lambda: time_context(o.n, S, o.all),
           "goal": lambda: goal_set(o.words, o.meaning, o.project, S, o.for_session), "goals": lambda: goal_get(o.project, S, o.all),
           "goal-done": lambda: goal_done(o.goal), "goal-adopt": lambda: goal_adopt(o.goal, o.old, S),
           "state": lambda: state_set(o.kind, o.key, o.value, S), "states": lambda: state_get(o.kind, o.key, o.query),
           "state-del": lambda: state_del(o.kind, o.key), "call": lambda: call_log(o.tool, o.summary, not o.fail, None, S),
           "calls": lambda: calls_recent(o.n, o.tool, o.query), "context": lambda: context(),
           "accounts": lambda: accounts.listing(), "account-add": lambda: accounts.add(o.email),
           "account-del": lambda: accounts.remove(o.email), "limit-hit": lambda: accounts.limit_hit(),
           "timer": lambda: timers.set_timer(o.when, o.message, o.repeat, S), "timers": lambda: timers.list_timers(), "alarm": lambda: timers.alarm_set(o.message, o.day, o.time, o.formula, S),
           "timer-del": lambda: timers.del_timer(o.timer), "timers-due": lambda: timers.due(who(S), not o.peek),
           "timer-watch": lambda: timers.watch(who(S)),
           "user-goal": lambda: user_goal(o.words, o.clear, S),
           "loop-break": lambda: loop_break(o.reason, S),
           "limit-stopped": lambda: limit_stopped(o.hours),
           "memory-update": lambda: memory_update(o.older, o.min, not o.no_fold)}[o.cmd]()
    print(json.dumps(out, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    cli(sys.argv[1:])
