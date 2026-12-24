"""PostToolUse hook: every tool call of every session goes to the logger (calls table): tool + a one-line summary.
Never blocks or fails a tool: any error here is swallowed."""
import json, os, re, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "logger"), os.path.join(ROOT, "hooks")]
try:
    import logger, primed
    d = json.loads(sys.stdin.read() or "{}")
    notes = [x for x in [primed.tell(str(d.get("session_id") or ""), str(d.get("agent_id") or ""))] if x]
    t, i = d.get("tool_name", "?"), d.get("tool_input") or {}
    pick = i.get("description") or i.get("command") or i.get("file_path") or i.get("pattern") or i.get("query") or i.get("url") \
        or i.get("action") or i.get("prompt") or json.dumps(i, ensure_ascii=False)
    r = d.get("tool_response")
    bad = d.get("hook_event_name") == "PostToolUseFailure" or isinstance(r, dict) and (r.get("is_error") or r.get("isError") or r.get("interrupted"))
    said = (r.get("stdout") if isinstance(r, dict) and "stdout" in r else json.dumps(r, ensure_ascii=False)) or ""
    made = re.search(r'"goal": (\d+),\s*"session_goal": [^}]*', said.replace('\\"', '"').replace("\\n", "\n")) if t in ("mcp__logger__goal_set", "Bash", "PowerShell") else None
    if made and '"for":' not in made[0] and (t == "mcp__logger__goal_set" or re.search(r"logger\.py[\"']?\s+(--session\s+\S+\s+)?goal\s", str(i.get("command", "")))):
        with logger.db() as c:   # a goal belongs to the chat that made it (the hooks read this): exactly the one the notebook just reported, never "the newest"
            c.execute("UPDATE goals SET session=? WHERE id=? AND at>?", (d.get("session_id"), int(made[1]), time.time() - 60))
        notes.append(open(os.path.join(ROOT, "hooks/goal_plan.md"), encoding="utf-8").read())   # owner 2026-12-18
    if notes: print(json.dumps({"hookSpecificOutput": {"hookEventName": d.get("hook_event_name") or "PostToolUse", "additionalContext": "\n\n".join(notes)}}))
    logger.call_log(t, " ".join(str(pick).split())[:300], not bad, d.get("cwd"), d.get("session_id"))
except Exception:
    pass
