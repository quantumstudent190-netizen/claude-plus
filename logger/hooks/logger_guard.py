"""Only the logger-keeper subagent may create, change, delete or set what depends on: PLANS, TODOS (and their waits),
GOALS and the FINAL GOAL, plus folder acquire/release (owner 2026-12-19), and ending a CHOICE of the question card. Every other agent may only save and read
notes, facts, heartbeats and timers. A helper reports only to main Claude."""
import ast, bisect, json, os, re, subprocess, sys
DOES = {"execute", "executescript", "executemany", "run", "Popen", "call", "check_call", "check_output", "system", "popen", "exec", "eval"}


def acts(code):
    """the parts of a Python program that do something to a database or start a program. Text that is only written into a file, or
    replaced in one, does nothing. What cannot be read for certain counts whole"""
    try: tree = ast.parse(code)
    except (SyntaxError, ValueError): return code
    calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and getattr(n.func, "attr", getattr(n.func, "id", "")) in DOES]
    if any(isinstance(x, (ast.Name, ast.JoinedStr, ast.BinOp, ast.Call, ast.Starred)) for n in calls for x in n.args[:1]): return code      # the words come from elsewhere in the program
    return "\n".join(ast.get_source_segment(code, n) or "" for n in calls) + ("\nlogger.db" if calls and "logger.db" in code else "")


def counted(l, k):
    """the end of a calculation `(( ... ))` that begins at k, or None when it is something else"""
    deep = 0
    for n in range(k, len(l)):
        deep += (l[n] == "(") - (l[n] == ")")
        if not deep: return n + 1 if l[n - 1] == ")" and "<<" not in l[k:n] else None


def heredocs(lines):
    """[(line, column of <<, column behind the word, word in quotes?, line of the end)]: only what the shell surely reads as text. In doubt it is no text, and the guard looks at it.
    One walk through the letters, so a long command costs no time"""
    ends, found, quote, i, inside = {}, [], "", 0, []                             # inside: open brackets in each "$( ... )" we stand in
    for n, l in enumerate(lines): ends.setdefault((re.match(r"[ \t]*(\w+)(?=\s|$)", l) or [0, None])[1], []).append(n)
    while i < len(lines):
        l, k, here = lines[i], 0, []
        while k < len(l):
            ch = l[k]
            if ch == "\\" and quote != "'": k += 2; continue
            if quote:
                if ch == quote: quote = ""
                elif quote == '"' and l.startswith("$((", k):
                    e = counted(l, k + 1)
                    if not e: return found
                    k = e; continue
                elif quote == '"' and l.startswith("$(", k):
                    if any(re.search(r"\bcase\b", x) for x in lines): return found        # its lonely brackets cannot be counted
                    inside.append(0); quote = ""; k += 2; continue
            elif ch in "'\"`": quote = ch
            elif ch == "#" and (not k or l[k - 1].isspace()): break
            elif l.startswith("((", k):
                e = counted(l, k)
                if not e: return found
                k = e; continue
            elif inside and ch == "(": inside[-1] += 1
            elif inside and ch == ")":
                if inside[-1]: inside[-1] -= 1
                else: inside.pop(); quote = '"'
            elif l.startswith("<<<", k): k += 3; continue
            elif m := re.compile(r"<<-?[ \t]*(['\"]?)(\w+)\1(?=[\s;&|<>)]|$)").match(l, k): here.append((k, m.end(), bool(m[1]), m[2])); k = m.end(); continue
            k += 1
        if here:
            if quote: return found
            start = i
            for a, b, exact, word in here:
                at = ends.get(word, []); end = at[bisect.bisect_right(at, i)] if at and at[-1] > i else None
                if end is None: return found
                if len(here) == 1: found.append((start, a, b, exact, end))                 # two on one line: looked at as they are
                i = end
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


K = r"(todo|plan|final|goalmeaning|choice)"   # the keeper-only containers
said = sys.stdin.read()
if len(said) > 6000 and sys.argv[1:] != ["--judge"]:                      # a long call is judged by a program of its own, which can be stopped: no call is ever so long that nobody judged it
    try: r = subprocess.run([sys.executable, "-X", "utf8", __file__, "--judge"], input=said, capture_output=True, text=True, encoding="utf-8", timeout=8, creationflags=0x08000000 if os.name == "nt" else 0); r.check_returncode(); print(r.stdout, end="")
    except (subprocess.SubprocessError, OSError):
        why = "This call is too long or too tangled to see in time whether it changes a goal. Say yes only if you asked for it."
        try: sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import say; why = say.T(why)
        except Exception: pass      # then in English: the question comes in any case
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask", "permissionDecisionReason": why}}))
    sys.exit(0)
i = json.loads(said)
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
        "permissionDecisionReason": "Plans, todos (and their waits), goals, the final goal, choices of the question card and folder acquire/release go through the logger-keeper subagent only (owner 2026-12-19): Agent(subagent_type='claude-plus:logger-keeper', run_in_background=true) with the plan or the result + proof. Notes, facts and all other logger use stay yours."}}))
