"""python test_guard.py [GUARD.py]    the goal guard stops what changes plans, todos and goals, and lets text pass that only speaks of them"""
import json, os, subprocess, sys
G = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "logger_guard.py")
L = "python ~/.claude/logger/logger.py "
SQL = "UPDATE state SET value='x' WHERE kind='todo'"
STOP = {
    "goal": L + 'goal "words" "meaning"', "done": L + "goal-done 5", "todo": L + "state todo 'goal 1/a' x", "todo with session": L + "--session abc state todo k v", "delete a todo": L + "state-del plan k", "end a choice": L + "state-del choice chat/1", "write a choice": L + "state choice chat/1 x", "folder": L + "acquire C:/x",
    "after other text": "cat > notes.txt <<'E'\nhello\nE\n" + L + "goal-done 5",
    "sqlite3": f'sqlite3 ~/.claude/logger/logger.db "{SQL}"', "python -c": f'python -c "import sqlite3; sqlite3.connect(\'logger.db\').execute(\\"DELETE FROM goals\\")"',
    "python program": f"python - <<'E'\nimport sqlite3\nc = sqlite3.connect('logger.db')\nc.execute(\"{SQL}\")\nE",
    "words in a variable": f"python - <<'E'\nimport sqlite3\nq = \"{SQL}\"\nsqlite3.connect('logger.db').execute(q)\nE",
    "table in a variable": "python - <<'E'\nimport sqlite3\nfor t in ('goals',): sqlite3.connect('logger.db').execute(f'delete from {t}')\nE",
    "by the notebook's own door": f"cd ~/.claude/logger; python - <<'E'\nimport logger\nwith logger.db() as c: c.execute(\"{SQL}\")\nE",
    "stored and then run": f"cat > a.py <<'E'\nimport sqlite3\nsqlite3.connect('logger.db').execute(\"{SQL}\")\nE\npython a.py",
    "stored and run by a star": f"cat > a.py <<'E'\nimport sqlite3\nsqlite3.connect('logger.db').execute(\"{SQL}\")\nE\nfor f in *.py; do python $f; done",
    "a program that starts one": "python - <<'E'\nimport subprocess\nsubprocess.run('python logger.py goal-done 5 ', shell=True)\nE",
    "the text ends at once, then a command": "cat > a.txt <<'E'\nE\n" + L + "goal-done 5\nE",
    "only a word, no text": "cat > a.txt <<<X\n" + L + "goal-done 5\nX", "a sign in a remark": "cat > a.txt # <<X\n" + L + "goal-done 5\nX",
    "a sign in quotes": "echo '<<X' | cat > a.txt\n" + L + "goal-done 5\nX", "two signs": "cat > a.txt <<A <<X\nA\nX\n" + L + "goal-done 5\nX",
    "run while it is stored": "cat > a.txt <<E\n$(" + L + "goal-done 5 )\nE", "a number moved": "cat > a.txt; echo $((1<<X))\n" + L + "goal-done 5\nX",
    "given to a shell in quotes": "bash -c \"$(cat <<'E'\n" + L + "goal-done 5\nE\n)\"", "after a bracket in quotes": "x=\"$(echo ')')\"; cat > a.txt <<'E'\nE\n" + L + "goal-done 5\nE",
    "a choice in brackets": "x=\"$(case a in a) echo b;; esac)\"\ncat > a.txt \"<<'E'\n\"\n" + L + "goal-done 5\nE", "a number moved in quotes": "cat > a.txt; echo \"$((1<<X))\"\n" + L + "goal-done 5\nX",
    "far behind": "echo a\n" * 9000 + L + "goal-done 5", "a shell script": "bash <<'E'\n" + L + "goal-done 5\nE", "not readable as Python": f"python - <<'E'\nprint 'logger.db'\nexecute(\"{SQL}\")\nE",
}
PASS = {
    "reading": L + "goals", "a note": L + 'write "the goal is near" "state of todo"', "a timer": L + "timer 'friday 09:00' x", "the rig state": L + "state rig pc on", "list the choices": L + "states choice --query abc",
    "text about it": "cat > README.md <<'E'\nkeeps the state of each request; updates never replace it. Run logger.py goal WORDS\nE\nrm -f logger/logger.db*",
    "a program that edits a program": f"python - <<'E'\ns = open('timers.py').read()\ns = s.replace('pass', '''with logger.db() as c: c.execute(\"{SQL}\")''')\nopen('timers.py', 'w').write(s)\nE\nrm -f logger.db*",
    "the same, stored first": f"cat > w.py <<'P'\ndef ed(p, a, b): open(p, 'w').write(open(p).read().replace(a, b))\ned('timers.py', 'pass', '''with logger.db() as c: c.execute(\"{SQL}\")''')\nP\npython w.py; rm -f logger.db*",
    "stored, not run": f"cat > timers.py <<'E'\nimport logger\nlogger.db().execute(\"{SQL}\")\nE\nls",
    "text after a date": "d=\"$(date +%F)\"; n=$((1 + 2)); for ((i=0; i<3; i++)); do echo \"$i $((i * 2))\"; done\ncat > README.md <<'E'\nRun logger.py goal WORDS\nE\nls",
    "text after two texts": "cat > a.txt <<'A' > b.txt <<'B'\none\nA\ntwo\nB\ncat > README.md <<'E'\nRun logger.py goal WORDS\nE\nls",
    "another table": "sqlite3 logger.db \"DELETE FROM calls WHERE at < 5\"",
}


def stopped(cmd, tool="Bash", **more):
    r = subprocess.run([sys.executable, G], input=json.dumps({"tool_name": tool, "tool_input": {"command": cmd} if cmd else {}, **more}), capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr; return "deny" in r.stdout or '"ask"' in r.stdout


import time
for n, c in {"one long line": "x" * 60000, "signs without end": "cat > a <<'E'\nb\n" * 4000, "signs in one line": "<<a" * 20000, "quotes": "'\"" * 30000, "texts": "cat > a <<'E'\nb\nE\n" * 4000, "blanks": " " * 60000, "words": "python " * 9000, "cats": "cat " * 15000, "brackets": "\"$(" * 15000}.items():
    t = time.time(); stopped(c + "\nls")
    if time.time() - t > 12: SLOW = globals().setdefault("SLOW", []); SLOW.append(n)
wrong = ["too slow: " + n for n in globals().get("SLOW", [])] + ["let through: " + n for n, c in STOP.items() if not stopped(c)] + ["stopped for nothing: " + n for n, c in PASS.items() if stopped(c)]
if not stopped("", "mcp__logger__goal_set"): wrong.append("let through: the goal tool")
for t in ("mcp__logger__state_del", "mcp__logger__state_set"):
    r = subprocess.run([sys.executable, G], input=json.dumps({"tool_name": t, "tool_input": {"kind": "choice", "key": "c/1"}}), capture_output=True, text=True, encoding="utf-8")
    if "deny" not in r.stdout: wrong.append("let through: a choice by " + t)
for t in ("Agent", "SendMessage", "mcp__logger__log_write", "mcp__logger__state_set"):
    if not stopped("", t, agent_id="h1"): wrong.append("a helper got through: " + t)
    if stopped("", t) or stopped("", t, agent_id="k", agent_type="logger-keeper"): wrong.append("stopped for nothing: " + t)
if stopped("ls", agent_id="h1"): wrong.append("a helper may not even look")
if stopped(STOP["goal"], agent_type="logger-keeper"): wrong.append("the keeper itself was stopped")
print(*wrong or [f"ok: {len(STOP) + 1} real changes stopped, {len(PASS) + 1} harmless ones let through"], sep="\n"); sys.exit(bool(wrong))
