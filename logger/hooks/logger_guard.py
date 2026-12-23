"""Only the logger-keeper subagent may create, change, delete or set what depends on: PLANS, TODOS (and their waits),
GOALS and the FINAL GOAL, plus folder acquire/release (owner 2026-12-19). Every other agent may only save and read
notes, facts, memories, heartbeats, tasks, timers, folds."""
import json, re, sys
K = r"(todo|plan|final|goalmeaning)"   # the keeper-only containers
i = json.load(sys.stdin)
if "logger-keeper" in str(i.get("agent_type")): sys.exit(0)
t, ti = i.get("tool_name", ""), i.get("tool_input") or {}
cmd = ti.get("command", "") if t in ("Bash", "PowerShell") else ""
bad = t in ("mcp__logger__goal_set", "mcp__logger__goal_done") or \
      (t in ("mcp__logger__state_set", "mcp__logger__state_del") and re.fullmatch(K, str(ti.get("kind", "")).lower())) or \
      re.search(r"logger\.py[\"']?\s+(--session\s+\S+\s+)?(goal|goal-done|goal-adopt)\s+(?!--?h)", cmd) or \
      re.search(r"logger\.py[\"']?\s+(--session\s+\S+\s+)?state(-del)?\s+[\"']?" + K + r"\b", cmd) or \
      re.search(r"logger\.py[\"']?\s+(--session\s+\S+\s+)?(acquire|release)\s", cmd) or \
      (re.search(r"logger\.db", cmd) and re.search(r"\b(insert\s+(or\s+\w+\s+)?into|replace\s+into|update(\s+or\s+\w+)?|delete\s+from|(drop|alter)\s+table(\s+if\s+exists)?)\s+[\"'`\[\\]*(goals|state)\b", cmd, re.I)) or \
      (t in ("Edit", "Write", "NotebookEdit") and str(ti.get("file_path", "")).replace("\\", "/").lower().endswith("logger/logger.db"))
if bad:
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
        "permissionDecisionReason": "Plans, todos (and their waits), goals, the final goal and folder acquire/release go through the logger-keeper subagent only (owner 2026-12-19): Agent(subagent_type='claude-plus:logger-keeper', run_in_background=true) with the plan or the result + proof. Notes, facts and all other logger use stay yours."}}))
