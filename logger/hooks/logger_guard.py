"""Only the logger-keeper subagent may create, change, delete or set what depends on: PLANS, TODOS (and their waits),
GOALS and the FINAL GOAL, plus folder acquire/release (owner 2026-12-19). Every other agent may only save and read
notes, facts, heartbeats and timers. A helper reports only to main Claude."""
import ast, json, re, sys
DOES = {"execute", "executescript", "executemany", "run", "Popen", "call", "check_call", "check_output", "system", "popen", "exec", "eval"}


def acts(code):
    """the parts of a Python program that do something to a database or start a program. Text that is only written into a file, or
    replaced in one, does nothing. What cannot be read for certain counts whole"""
    try: tree = ast.parse(code)
    except (SyntaxError, ValueError): return code
    calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and getattr(n.func, "attr", getattr(n.func, "id", "")) in DOES]
    if any(isinstance(x, (ast.Name, ast.JoinedStr, ast.BinOp, ast.Call, ast.Starred)) for n in calls for x in n.args[:1]): return code      # the words come from elsewhere in the program
    return "\n".join(ast.get_source_segment(code, n) or "" for n in calls) + ("\nlogger.db" if calls and "logger.db" in code else "")


def really(cmd):
    """a shell command without the text it only stores: `cat > FILE <<E ... E` that nothing here runs, and the strings of a Python program"""
    out, at = "", 0
    for m in re.finditer(r"([^\n]*)<<-?[ \t]*(['\"]?)(\w+)\2([^\n]*)\n(.*?)\n[ \t]*\3(?=\s|$)", cmd, re.S):
        line, body = m[1] + m[4], m[5]; to = re.search(r"\b(?:cat|tee)\b[^|;&\n]*?(?:>>?|\btee\b)\s*[\"']?([^\s\"'<>|;&]+)", line)
        name = re.split(r"[/\\]", to[1])[-1] if to else ""; others = cmd[:m.start()] + line.replace(to[1], "", 1) + cmd[m.end():] if to else ""
        if to and not re.search(r"\$|`", name) and name not in others and not re.search(r"\b(?:python[\w.]*|bash|sh|source|xargs|find)\b[^\n]*[*$]|\bpytest\b|\bunittest\b", others): body = ""      # stored, and nothing in this command runs it
        elif to and name.endswith(".py") or not to and re.search(r"\bpython[\w.]*\b[^|;&]*$", m[1]): body = acts(body)
        out += cmd[at:m.start()] + m[1] + m[4] + "\n" + body + "\n"; at = m.end()
    return out + cmd[at:]


K = r"(todo|plan|final|goalmeaning)"   # the keeper-only containers
i = json.load(sys.stdin)
if "logger-keeper" in str(i.get("agent_type")): sys.exit(0)
t, ti = i.get("tool_name", ""), i.get("tool_input") or {}
if i.get("agent_id") and t in ("Agent", "Task", "SendMessage", "mcp__ccd_session__start_session", "mcp__logger__log_write", "mcp__logger__state_set"):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": "A helper starts no helpers, sends no messages and writes no notes: put the result in your answer to main Claude."}})); sys.exit(0)
cmd = really(ti.get("command", "")) if t in ("Bash", "PowerShell") else ""
bad = t in ("mcp__logger__goal_set", "mcp__logger__goal_done") or \
      (t in ("mcp__logger__state_set", "mcp__logger__state_del") and re.fullmatch(K, str(ti.get("kind", "")).lower())) or \
      re.search(r"logger\.py[\"']?\s+(--session\s+\S+\s+)?(goal|goal-done|goal-adopt)\s+(?!--?h)", cmd) or \
      re.search(r"logger\.py[\"']?\s+(--session\s+\S+\s+)?state(-del)?\s+[\"']?" + K + r"\b", cmd) or \
      re.search(r"logger\.py[\"']?\s+(--session\s+\S+\s+)?(acquire|release)\s", cmd) or \
      (re.search(r"logger\.db", cmd) and re.search(r"\b(insert\s+(or\s+\w+\s+)?into|replace\s+into|update(\s+or\s+\w+)?|delete\s+from|(drop|alter)\s+table(\s+if\s+exists)?)\s+[\"'`\[\\{]*(goals|state|\w+\})", cmd, re.I)) or \
      (t in ("Edit", "Write", "NotebookEdit") and str(ti.get("file_path", "")).replace("\\", "/").lower().endswith("logger/logger.db"))
if bad:
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
        "permissionDecisionReason": "Plans, todos (and their waits), goals, the final goal and folder acquire/release go through the logger-keeper subagent only (owner 2026-12-19): Agent(subagent_type='claude-plus:logger-keeper', run_in_background=true) with the plan or the result + proof. Notes, facts and all other logger use stay yours."}}))
