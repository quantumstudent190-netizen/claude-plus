"""Only the logger-keeper subagent may create, change, delete or set what depends on: PLANS, TODOS (and their waits),
GOALS and the FINAL GOAL, plus folder acquire/release (owner 2026-12-19). Every other agent may only save and read
notes, facts, heartbeats and timers. A helper reports only to main Claude."""
import ast, bisect, json, re, sys
DOES = {"execute", "executescript", "executemany", "run", "Popen", "call", "check_call", "check_output", "system", "popen", "exec", "eval"}


def acts(code):
    """the parts of a Python program that do something to a database or start a program. Text that is only written into a file, or
    replaced in one, does nothing. What cannot be read for certain counts whole"""
    try: tree = ast.parse(code)
    except (SyntaxError, ValueError): return code
    calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and getattr(n.func, "attr", getattr(n.func, "id", "")) in DOES]
    if any(isinstance(x, (ast.Name, ast.JoinedStr, ast.BinOp, ast.Call, ast.Starred)) for n in calls for x in n.args[:1]): return code      # the words come from elsewhere in the program
    return "\n".join(ast.get_source_segment(code, n) or "" for n in calls) + ("\nlogger.db" if calls and "logger.db" in code else "")


def heredocs(lines):
    """[(line, column of <<, column behind the word, word in quotes?, line of the end)]: only what the shell surely reads as text. In doubt it is no text, and the guard looks at it.
    One walk through the letters, so a long command costs no time"""
    ends, found, quote, i = {}, [], "", 0
    for n, l in enumerate(lines): ends.setdefault((re.match(r"[ \t]*(\w+)(?=\s|$)", l) or [0, None])[1], []).append(n)
    while i < len(lines):
        l, k, here = lines[i], 0, []
        while k < len(l):
            ch = l[k]
            if ch == "\\" and quote != "'": k += 2; continue
            if quote:
                if ch == quote: quote = ""
                elif quote == '"' and l.startswith("$(", k): return found      # a command inside a text: nobody can tell from here on
            elif ch in "'\"`": quote = ch
            elif ch == "#" and (not k or l[k - 1].isspace()): break
            elif l.startswith("((", k): return found
            elif l.startswith("<<<", k): k += 3; continue
            elif m := re.compile(r"<<-?[ \t]*(['\"]?)(\w+)\1(?=[\s;&|<>)]|$)").match(l, k): here.append((k, m.end(), bool(m[1]), m[2])); k = m.end(); continue
            k += 1
        if here:
            if quote or len(here) > 1: return found
            a, b, exact, word = here[0]; at = ends.get(word, []); end = at[bisect.bisect_right(at, i)] if at and at[-1] > i else None
            if end is None: return found
            found.append((i, a, b, exact, end)); i = end
        i += 1
    return found


def really(cmd):
    """a shell command without the text it only stores: `cat > FILE <<'E' ... E` that nothing here runs, and the strings of a Python program"""
    lines, out, at = cmd.split("\n"), [], 0; found = heredocs(lines)
    if len(found) > 50: return cmd
    for i, a, b, exact, end in found:
        first, body = lines[i][:a], "\n".join(lines[i + 1:end]); line = first + lines[i][b:]; to = re.search(r"\b(?:cat|tee)\b[^|;&\n]*?(?:>>?|\btee\b)\s*[\"']?([^\s\"'<>|;&]+)", line)
        name = re.split(r"[/\\]", to[1])[-1] if to else ""; others = "\n".join([*lines[:i], line.replace(to[1], "", 1), lines[end], *lines[end + 1:]]) if to else ""
        if not exact and re.search(r"\$\(|`", body): pass                      # the shell runs what stands in there
        elif to and not re.search(r"\$|`", name) and name not in others and not re.search(r"\b(?:python[\w.]*|bash|sh|source|xargs|find)\b[^\n]*[*$]|\bpytest\b|\bunittest\b", others): body = ""      # stored, and nothing in this command runs it
        elif to and name.endswith(".py") or not to and re.search(r"\bpython[\w.]*\b[^|;&]*$", first): body = acts(body)
        out += [*lines[at:i], line, body, lines[end]]; at = end + 1
    return "\n".join(out + lines[at:])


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
