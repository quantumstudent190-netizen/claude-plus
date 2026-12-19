"""Only the logger-keeper subagent may create, sort or remove GOALS and TODOS (owner 2026-12-19). Everything else
(notes, facts, heartbeats, tasks, timers, reads) stays free for main Claude, so its work is never capped."""
import json, re, sys
i = json.load(sys.stdin)
if "logger-keeper" in str(i.get("agent_type")): sys.exit(0)
t, ti = i.get("tool_name", ""), i.get("tool_input") or {}
cmd = ti.get("command", "") if t in ("Bash", "PowerShell") else ""
bad = t in ("mcp__logger__goal_set", "mcp__logger__goal_done") or \
      (t in ("mcp__logger__state_set", "mcp__logger__state_del") and str(ti.get("kind", "")).lower() == "todo") or \
      re.search(r"logger\.py[\"']?\s+(--session\s+\S+\s+)?(goal|goal-done)\s", cmd) or \
      re.search(r"logger\.py[\"']?\s+(--session\s+\S+\s+)?state(-del)?\s+[\"']?todo\b", cmd) or \
      re.search(r"logger\.py[\"']?\s+(--session\s+\S+\s+)?(acquire|release)\s", cmd) or \
      (re.search(r"logger\.db", cmd) and re.search(r"\b(goals|kind\s*=\s*'todo')", cmd) and re.search(r"\b(insert|update|delete)\b", cmd, re.I))
if bad:
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
        "permissionDecisionReason": "Goals, todos and folder acquire/release go through the logger-keeper subagent only (owner 2026-12-19): Agent(subagent_type='logger-keeper', run_in_background=true) with the plan or the result + proof. Notes, facts and all other logger use stay yours."}}))
