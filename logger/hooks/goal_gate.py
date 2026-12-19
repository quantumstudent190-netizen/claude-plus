"""PreToolUse hook (owner's order 2026-12-15): everything Claude does serves a goal.
- Goals are per session (the session that set them); a session without a goal and tasks may only look (owner 2026-12-19).
- Anything that keeps running after the call (a background Bash, a Monitor, a subagent, a new session) must name the goal
  it serves in its description: "goal N" (N = an open goal of this session). Detached jobs: jobs.py run --goal N.
Free: look-only tools, the logger-keeper, the logger itself, questions to the owner, loading tools."""
import json, os, re, sqlite3, sys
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




def deny(why):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": why}}))


def main():
    try:
        ev = json.load(sys.stdin)
    except Exception:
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
    if tool in LOOK or LOOK_RE.match(tool):
        return
    if tool.startswith(FREE):
        return
    if tool == "Bash" and re.search(r"logger(\.py)?\"?\s+(goal|user-goal)\b|goal_set", text):
        return
    if re.search(r"USER_GIVEN_GOAL", text):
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
            cats = [v for (k, v, s) in c.execute("SELECT key, value, session FROM state WHERE kind='plan'").fetchall()
                    if k.endswith("/category") and s in PAST]
    except Exception:
        tasks, ug, cats = [], [], []
    if tool == "Agent" and inp.get("subagent_type") != "logger-keeper":
        # project size (owner 2026-12-19): small 0, medium 1, large 2, enormous 3 helper subagents; the keeper sets it
        allow = {"small": 0, "medium": 1, "large": 2, "enormous": 3}
        n = next((allow[w] for v in cats[-1:] for w in allow if w in v.lower()), None)
        if n is None:
            return deny("No project size yet: the logger-keeper sets it (state plan PROJECT/category = small|medium|large|enormous, "
                        "= 0|1|2|3 helper subagents). Ask the keeper first.")
        if n == 0:
            return deny("This project is 'small': no helper subagents (owner 2026-12-19). Do it yourself.")
    if ug and not (ids and tasks):
        return
    if not ids or not tasks:
        # owner's order 2026-12-19: any tool that acts needs a goal AND its tasks, always (no more one-time pass).
        # Open: look-only tools (above), the logger, and the logger-keeper, which is how goals and todos get made.
        if tool == "Agent" and inp.get("subagent_type") == "logger-keeper":
            return
        return deny(PLAN.format(what="no goal" if not ids else f"goal(s) {ids} but no tasks").replace(
            " (it is allowed now; this reminder shows once)", ""))
    if not ids:
        return
    spawn = tool in SPAWN or (tool == "Bash" and inp.get("run_in_background"))
    if spawn:
        said = " ".join(str(inp.get(k, "")) for k in ("description", "prompt", "title"))
        m = re.search(r"goal\s*#?(\d+)", said, re.I)
        if not m or int(m.group(1)) not in ids:
            return deny(f"This keeps running after the call: put the goal it serves in its description, e.g. 'goal {ids[-1]}: ...' "
                        f"(open goals here: {ids}).")


main()
