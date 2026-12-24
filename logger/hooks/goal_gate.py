"""PreToolUse hook (owner's order 2026-12-15): everything Claude does serves a goal.
- Goals are per session (the session that set them); a session without a goal and tasks may only look (owner 2026-12-19).
- Anything that keeps running after the call (a background Bash, a Monitor, a subagent, a new session) must name the goal
  it serves in its description: "goal N" (N = an open goal of this session). Detached jobs: jobs.py run --goal N.
Free: look-only tools, the logger-keeper, the logger itself, questions to the owner, loading tools."""
import json, os, re, sqlite3, sys, time
from keep_going import owner_text, brain
H =os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(os.path.dirname(H), "logger", "logger.db")
FREE = ("mcp__logger__", "AskUserQuestion", "ToolSearch", "TaskStop", "mcp__ccd_turn__", "SendUserFile")
PLAN = ("Plan first ({what} for this session). Every command must serve a goal AND a task. Before going on: "
        "1) set the goal with the owner's exact words + what done looks like (logger goal \"WORDS\" \"MEANING\"); "
        "2) write the COMPLETE task list from start to end (the end = the goal done), each step as a logger todo "
        "(the logger-keeper for: todo 'goal N/step-name' 'what; waits: JOB'), and the same list in the session's own plan "
        "(update_plan), so it survives compaction and account switches; 3) name 'goal N' in every background command. "
        "Then retry this call (it is allowed now; this reminder shows once).")
# Look-only tools (owner 2026-12-19): reading never needs a goal; any tool that acts still does.
LOOK = {"Read", "Grep", "Glob", "LSP", "ListMcpResourcesTool", "ReadMcpResourceTool", "ReadMcpResourceDirTool",
        "mcp__codegraph__codegraph_explore", "ListAgents", "ReadNotifications", "advisor"}
LOOK_RE = re.compile(r"^mcp__.*__(?:browser_)?(snapshot|markdown|extract|links|count|get_|interactive_elements|console_messages|"
                     r"network_requests|screenshot|page_text|tab_list|detect_forms|read|get|list|search|find|query|inspect|describe|status|recall|fold_read|"
                     r"capture|look|tabs_context|cursor_position|user_idle|display_status|session_connectors)", re.I)
SPAWN = {"Monitor", "Agent", "mcp__ccd_session__start_session"}
PLAN_EVERY = 25   # acting calls allowed between two task-list updates (owner 2026-12-19)




SIMPLE = {"small": 120, "?": 25, "big": 8}   # acting calls a chat with no goal gets per request, by what the mini brain read in it ("?" = unsure or off)
UG_CALLS = 40   # a trivial ask fits in this many tool calls


def scheduled_run(path):
    """True when this session is a scheduled task's run: its first message is the app's <scheduled-task ...> prompt.
    Its SKILL.md is the owner's standing order, so it needs no goal of its own (owner 2026-12-20)."""
    try:
        with open(path, encoding="utf-8", errors="ignore") as f:
            for i, line in enumerate(f):
                if i > 80: break
                if '"type":"user"' not in line.replace(" ", ""): continue
                e = json.loads(line)
                if e.get("isMeta"): continue
                c = (e.get("message") or {}).get("content")
                return owner_text(c).startswith("<scheduled-task")
    except Exception:
        pass
    return False


def owner_said(path, words):
    """True when `words` (12+ characters) appear, same words, in one of the owner's own messages in this transcript"""
    norm = lambda t: " ".join(re.sub(r"[^\w\s]", " ", t.lower()).split())
    w = norm(words)
    if len(w) < 12:
        return False
    try:
        for line in open(path, encoding="utf-8", errors="ignore"):
            if '"type":"user"' not in line.replace(" ", ""): continue
            try: e = json.loads(line)
            except Exception: continue
            if e.get("isMeta"): continue
            c = (e.get("message") or {}).get("content")
            t = owner_text(c)
            if t and not t.startswith("<") and w in norm(t):
                return True
    except Exception:
        return True   # no transcript to check against: never block the owner's own use
    return False


def deny(why):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": why}}))


NUDGE = 8   # acting calls in one request before the early reminder (owner 2026-12-21: steer early, block only as fallback)
ASK_EARLY = ("PLANMODE, EVERY REQUEST: picture the best result it can reach; list the ways; an unsafe way is no answer: make it safe or find a safe one, and prove it before saying it cannot be done; "
             "take the safest best way that does ALL of it and do it yourself. Only money, publishing, deleting, sign-ins and security prompts wait for the owner. "
             "Then judge honestly: BIG (many files or steps, risk to money, data, security or meaning)? Run the planmode skill (or carry on its frozen plan). Big: ask claude-plus:opus-advisor, give the plan to the logger-keeper, and hand hands-on work to helpers (mechanical: Haiku, some thinking: Sonnet, hard: Opus; the PACE line says which fit). Small: just do it.")


def stamp(sid):
    return os.path.join(H, "req-" + re.sub(r"\W", "", sid)[:12])


def asked_at(sid):
    """when the owner's current request came in: every call limit counts from here (owner 2026-12-21: per request)"""
    try:
        with open(stamp(sid)) as f: return float(f.read().split()[0])
    except (OSError, ValueError, IndexError):
        return 0.0


def said_last(path):
    """Claude's last words before this message"""
    try:
        with open(path, "rb") as f: f.seek(max(0, os.path.getsize(path) - 400_000)); lines = f.read().decode("utf-8", "replace").splitlines()
    except OSError: return ""
    for l in reversed(lines):
        if '"assistant"' not in l or '"text"' not in l: continue
        try: c = json.loads(l)["message"]["content"]
        except (ValueError, KeyError, TypeError): continue
        if t := " ".join(x.get("text", "") for x in c if isinstance(x, dict) and x.get("type") == "text").strip() if isinstance(c, list) else "": return t
    return ""


def owes_planmode(sid):
    """an earlier message was a new request, and planmode was not loaded since: a second message does not wipe that out"""
    try:
        with open(stamp(sid)) as f: w = f.read().split()
        if "new" not in w[2:]: return False
        with sqlite3.connect(DB) as c: return not c.execute("SELECT 1 FROM calls WHERE tool='Skill' AND session=? AND at>=? AND summary LIKE '%planmode%'", (sid, float(w[0]))).fetchone()
    except sqlite3.OperationalError as e: return "no such table" in str(e)          # a new install: nothing was logged yet, so it was not loaded either
    except (OSError, ValueError, IndexError, sqlite3.Error): return False


def planmode_missing(sid):
    """a new request, and the planmode skill was not loaded since (owner 2026-12-23: "it should be used on EVERY SINGLE REQUEST"). Refuses three times at most, so a broken skill never locks a chat"""
    try:
        with open(stamp(sid)) as f: w = f.read().split()
        if w.count("told") >= 3 or not owes_planmode(sid): return False
        with open(stamp(sid), "a") as f: f.write(" told")
        return True
    except (OSError, ValueError, IndexError, sqlite3.Error): return False


def has_planmode():
    off = os.path.join(os.path.dirname(H), "off.txt")
    if os.path.isfile(off) and "planmode" in open(off, encoding="utf-8").read().split(): return False
    return any(os.path.isfile(os.path.join(d, "planmode", "SKILL.md")) for d in (os.path.expanduser("~/.claude/skills"), os.path.join(os.path.dirname(H), "plugin", "skills")))


def sweep():
    """once a day: the little marker files of chats that were quiet for two weeks go away"""
    import time
    day = os.path.join(H, ".swept")
    try:
        if os.path.exists(day) and time.time() - os.path.getmtime(day) < 86400: return
        open(day, "w").close()
        for f in os.listdir(H):
            if re.match(r"(req|fit|card|prompt|toolcount|last-account|memupdate|usage90|waited|advisor)-[\w-]+$", f) and time.time() - os.path.getmtime(os.path.join(H, f)) > 14 * 86400: os.remove(os.path.join(H, f))
    except OSError: pass


def size(sid):
    try:
        with open(stamp(sid)) as f: return (f.read().split() + ["?"])[1]
    except (OSError, IndexError):
        return "?"


def order(sid): return stamp(sid) + ".order"


def mark(sid):
    """what the step for the newest order carries, so that no other step can stand for it"""
    with open(order(sid)) as f: return time.strftime("order %H:%M", time.localtime(float(f.read())))


def unplanned(sid, ids):
    """how many steps were done for the newest order while it is no step of any goal. A chat with an open goal let every later order through unseen (2026-12-24)"""
    try:
        with open(order(sid)) as f: at, free = float(f.read()), SIMPLE.get(size(sid), 25)
        with sqlite3.connect(DB) as c:
            if any(k.split("/", 1)[0].replace("goal ", "").strip() in {str(i) for i in ids} and mark(sid) in (v or "") for k, v in c.execute("SELECT key, value FROM state WHERE kind='todo' AND at>?", (at,))): os.remove(order(sid)); return 0
            rows = c.execute("SELECT tool, summary FROM calls WHERE at>? AND session=?", (at, sid)).fetchall()
    except (OSError, ValueError, sqlite3.Error): return 0
    n = sum(not (t in LOOK or LOOK_RE.match(t or "") or (t or "").startswith(FREE) or t == "Skill") for t, _ in rows)
    asked = any(t in ("Agent", "SendMessage") and "keeper" in (w or "").lower() for t, w in rows)      # the keeper needs a few minutes: some room, once. Only a step it wrote clears the order
    return n if n >= max(free, 25) + 25 * asked else 0


def main():
    try:
        ev = json.load(sys.stdin)
    except Exception:
        return
    if ev.get("hook_event_name") == "UserPromptSubmit":
        if not str(ev.get("prompt", "")).lstrip().startswith(("<", "[SYSTEM")):   # not an automated notice
            b = brain(owner_text(str(ev.get("prompt", ""))), "big", "correction"); big = {True: "big", False: "small", None: "?"}[b.get("big")]
            sweep(); fresh = owes_planmode(str(ev.get("session_id", ""))); ask = owner_text(str(ev.get("prompt", "")))
            from asks import AUTO
            if "planmode" in ask: fresh = False
            elif not fresh and has_planmode() and not AUTO.match(ask):
                try: import brain as mini; fresh = mini.new_request(ask, said_last(ev.get("transcript_path") or ""))
                except Exception: pass                                   # no brain: the reminder below is all
                if fresh:
                    with open(order(str(ev.get("session_id", ""))), "w") as f: f.write(str(__import__("time").time()))
            if fresh:
                try: import live; live.later(ev, ask=ask)                 # which skills are made for it? told at the next step
                except Exception: pass
            with open(stamp(str(ev.get("session_id", ""))), "w") as f: f.write(f"{__import__('time').time()} {big}" + (" new" if fresh else ""))
            print((ASK_EARLY.split("Then judge honestly")[0] + "This one reads as SMALL: just do it; if it turns out bigger, plan it." if big == "small" else ASK_EARLY)
                  + (" This one reads as BIG: plan it before you act." if big == "big" else "")
                  + (" This is a NEW REQUEST: load the planmode skill (Skill tool) before the first step that changes something." if fresh else "")
                  + (" The owner is CORRECTING you: fix exactly that first, own it in one line, save the lesson." if b.get("correction") else ""))
        return
    tool, inp = ev.get("tool_name", ""), ev.get("tool_input") or {}
    agent = str(ev.get("agent_type") or "")
    if agent == "logger-keeper":
        return   # the keeper must always be able to work (owner 2026-12-19)
    text = json.dumps(inp)
    if agent:
        # helper subagents (owner 2026-12-19): they report only to main Claude, never to or through the keeper, and
        # they share main Claude's goals (same session), so they never start agents or send messages of their own.
        if tool in ("Agent", "SendMessage", "mcp__ccd_session__start_session") or \
           tool in ("mcp__logger__log_write", "mcp__logger__fold", "mcp__logger__state_set") or \
           (tool in ("Bash", "PowerShell") and re.search(r"logger\.py[\"']?\s+(--session\s+\S+\s+)?(write|state|fold)\s", text)):
            return deny("Helper subagents report only to main Claude in their final answer: no agents, no messages, "
                        "no logger notes (owner 2026-12-19). Put the result in your reply instead.")
    ugw = None   # words of a user-goal being set now (the owner's own words only, owner 2026-12-19)
    if tool == "mcp__logger__user_goal" and not inp.get("clear"):
        ugw = str(inp.get("words", ""))
    elif tool == "Bash":
        m = re.search(r"logger(?:\.py)?\"?\s+(?:--session\s+\S+\s+)?user-goal\s+(?:\"((?:[^\"\\\\]|\\\\.)*)\"|'([^']*)')", inp.get("command", ""))
        if m: ugw = m.group(1) if m.group(1) is not None else m.group(2)
    if ugw is not None and not owner_said(ev.get("transcript_path") or "", ugw):
        return deny("A user goal holds the OWNER'S OWN WORDS, copied from one of their messages in this chat (12+ "
                    "characters, same words). Your own summary is not a user goal: real work goes through the logger-keeper.")
    if scheduled_run(ev.get("transcript_path") or ""):
        return   # a scheduled run does what its task file says (owner 2026-12-20: "schedules are being forced to set goals")
    if tool in LOOK or LOOK_RE.match(tool):
        return
    if tool.startswith(FREE):
        return
    if tool == "Bash" and re.search(r"logger(\.py)?\"?\s+(goal|user-goal)\b|goal_set", text):
        return
    if not agent and tool != "Skill" and planmode_missing(str(ev.get("session_id", ""))):
        return deny("The owner's message is a new request, and every new request starts with the planmode skill: load it now with the Skill tool (planmode), follow its steps for this request (short for a small one), then retry.")
    # the marker is a pass ONLY for repairing the logger or its hooks (a command naming ~/.claude-plus/logger or
    # ~/.claude-plus/hooks); anywhere else it gives nothing and the usual goal checks apply (owner 2026-12-19)
    if re.search(r"USER_GIVEN_GOAL", text) and re.search(r"[\\/]\.claude(-plus)?[\\/](logger|hooks)\b", text, re.I):
        # USER GIVEN GOAL, marker form (owner 2026-12-19): works even when the logger itself is broken. Recorded in a
        # plain file next to the database, never in it, so a broken database cannot block the fix.
        try:
            with open(os.path.join(os.path.dirname(DB), "user_given_goal.log"), "a", encoding="utf-8") as f:
                f.write(f"{__import__('time').strftime('%Y-%m-%d %H:%M:%S')}\t{ev.get('session_id','')}\tMARKER\t{tool}\t{text[:300]}\n")
        except Exception:
            pass
        return
    sid = str(ev.get("session_id", ""))
    try:
        with sqlite3.connect(DB) as c:   # session side (owner's order 2026-12-17): only this session's own goals count
            from keep_going import learn_past, PAST   # same conversation under an earlier id (compaction, account port)
            learn_past(ev.get("transcript_path") or ""); PAST.add(sid)
            ids = [r[0] for r in c.execute("SELECT id, session FROM goals WHERE done IS NULL").fetchall() if r[1] in PAST]
    except Exception:
        return
    try:
        with sqlite3.connect(DB) as c:
            tasks = [k for (k,) in c.execute("SELECT key FROM state WHERE kind='todo'").fetchall()
                     if k.split("/", 1)[0].replace("goal ", "").strip() in {str(i) for i in ids}]
            # USER GIVEN GOAL, logger form (logger.py user-goal "WORDS"): lasts 6 hours for this conversation
            ug = [r for r in c.execute("SELECT key, at FROM state WHERE kind='usergoal'").fetchall()
                  if r[0] in PAST and __import__('time').time() - float(r[1]) < 6 * 3600]
    except Exception:
        tasks, ug = [], []
    if ug and not (ids and tasks):
        # a user goal is for TRIVIAL asks (owner 2026-12-19): at most UG_CALLS acting calls, then the keeper
        try:
            with sqlite3.connect(DB) as c:
                n = c.execute("SELECT COUNT(*) FROM calls WHERE session IN (%s) AND at>?" % ",".join("?" * len(PAST)),
                              list(PAST) + [max(asked_at(sid), *(float(r[1]) for r in ug))]).fetchone()[0]
        except Exception:
            n = 0
        if n > UG_CALLS:
            return deny(f"This user goal has used {n} calls: not a trivial ask any more. Give it to the logger-keeper as a "
                        "real goal with todos (owner 2026-12-19), or clear it: logger.py user-goal --clear.")
        return
    if not ids and not ug and tool not in SPAWN:
        try:
            with sqlite3.connect(DB) as c:
                rows = c.execute("SELECT tool FROM calls WHERE at>? AND session IN (%s)" % ",".join("?" * len(PAST)),
                                 [asked_at(sid)] + list(PAST)).fetchall()
        except Exception:
            rows = []
        used = sum(not (t in LOOK or LOOK_RE.match(t or "") or (t or "").startswith(FREE)) for (t,) in rows)
        if used == NUDGE < SIMPLE.get(size(sid), 25):      # one answer per call: never a reminder and a refusal together
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": ASK_EARLY}}))
        if used < SIMPLE.get(size(sid), 25):
            return   # past that it is real work: the rule below asks for a goal
    if not ids or not tasks:
        # owner's order 2026-12-19: any tool that acts needs a goal AND its tasks, always (no more one-time pass).
        # Open: look-only tools (above), the logger, and the logger-keeper, which is how goals and todos get made.
        if tool == "Agent" and inp.get("subagent_type") in ("logger-keeper", "opus-advisor"):
            return
        return deny(PLAN.format(what="no goal" if not ids else f"goal(s) {ids} but no tasks").replace(
            " (it is allowed now; this reminder shows once)", ""))
    if not ids:
        return
    # owner 2026-12-19: the full todo list (per goal) lives in the chat task list and is kept up to date: after
    # PLAN_EVERY acting calls with no update_plan, every acting tool is refused until the list is updated.
    try:
        with sqlite3.connect(DB) as c:
            rows = c.execute("SELECT tool FROM calls WHERE at>? AND session IN (%s) ORDER BY id DESC LIMIT 400" % ",".join("?" * len(PAST)),
                             [asked_at(sid)] + list(PAST)).fetchall()
        since = 0
        for (t,) in rows:
            if "update_plan" in (t or ""): break
            if not (t in LOOK or LOOK_RE.match(t or "") or (t or "").startswith(FREE)): since += 1
        if since >= PLAN_EVERY and not agent:   # helpers have no task list of their own: main Claude keeps it (2026-12-20)
            return deny(f"{since} actions since your task list was last updated. First call update_plan with the FULL todo "
                        "list, grouped by goal, marking what just finished (owner 2026-12-19), then retry this call.")
    except Exception:
        pass
    n = 0 if agent or tool == "Agent" and inp.get("subagent_type") == "logger-keeper" or tool == "SendMessage" else unplanned(sid, ids)
    if n: return deny(f"{n} steps for the owner's newest order, and it is no step of any goal yet: other open goals do not cover it. Give it to the logger-keeper now, "
                      "with the owner's words copied, as a step of the goal it belongs to (or a new goal). "
                      f"The step's text must hold the mark '{mark(sid)}'; no other step counts. Then go on. Several orders fit in one visit.")
    spawn = tool in SPAWN or (tool == "Bash" and inp.get("run_in_background"))
    if spawn:
        said = " ".join(str(inp.get(k, "")) for k in ("description", "prompt", "title"))
        m = re.search(r"goal\s*#?(\d+)", said, re.I)
        if not m or int(m.group(1)) not in ids:
            return deny(f"This keeps running after the call: put the goal it serves in its description, e.g. 'goal {ids[-1]}: ...' "
                        f"(open goals here: {ids}).")


if __name__ == "__main__": main()
