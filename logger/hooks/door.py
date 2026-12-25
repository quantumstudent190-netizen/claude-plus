"""One short reminder again and again, and a door for what can be checked exactly: was a skill loaded?
With each message of yours, every 12th action and after a tidy-up Claude gets one tip and answers yes or no for each habit:
    python door.py planmode=yes laziness=no ... on-goal=yes
no = go on. yes = that skill must be loaded before the next action. on-goal=no = back to the goal, or the new wish goes to the keeper. Nothing here reads or judges words.
At the end of a round it asks once for the status report. Helpers, planned runs and notices never meet it."""
import json, os, re, sqlite3, sys, time
H = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(H); ME = os.path.abspath(__file__).replace("\\", "/")
STORE = os.path.join(H, "door.db"); NOTEBOOK = os.path.join(ROOT, "logger", "logger.db")
HABITS = ("laziness", "ponytail", "generalize", "robustness", "anti-overengineering", "second-check")
EVERY = 12
NONE = "No goal yet: for more than a small job the keeper sets small goals after the plan, before you build."
BACK = "Not on the current goal: go back to it, or give the new wish to the keeper first."
LOOK = {"Read", "Grep", "Glob", "Skill", "ToolSearch", "AskUserQuestion", "TodoWrite", "mcp__ccd_turn__update_plan"}
AUTO = ("<task-notification", "<scheduled-task", "<cross-session-message", "<side-sessions-event", "<ci-monitor-event", "<system-reminder", "<local-command", "<command-", "[SYSTEM NOTIFICATION", "Another Claude session sent")
TIPS = ("Good manners: read before you change, leave other people's files alone, say plainly what failed.",
        "A second mind: ask Gemini or an advisor before a hard decision.",
        "Clean up: delete your own finished files, dead code and old versions.",
        "Right by construction: if you are patching error after error, stop and build that piece again from its rules.",
        "Task finished? A fresh helper checks the request, the goal and the result.",
        "Task list: is it true right now?",
        "New facts and decisions: save them in the notebook or your memory now. Is what stands there still true?")
FOLDERS = (os.path.join(os.path.expanduser("~"), ".claude", "skills"), os.path.join(ROOT, "plugin", "skills"))


def new(): return {"n": 0, "tip": 0, "ask": [], "owed": [], "loaded": [], "shown": False, "from": 0, "since": 0}
def skill(inp): return str(inp.get("skill") or "").rsplit(":", 1)[-1]
def fresh(f, since): return str(f).endswith("status.html") and os.path.isfile(f) and os.path.getmtime(f) > since      # made in this round, not an old one
def there(names): return [n for n in names if any(os.path.isfile(os.path.join(d, n, "SKILL.md")) for d in FOLDERS)]


class Chat:
    """what the door knows about one chat; read and written in one go, so calls at the same moment cannot mix"""
    def __init__(self, sid): self.sid = sid
    def __enter__(self):
        self.c = sqlite3.connect(STORE, timeout=4, isolation_level=None)
        self.c.execute("CREATE TABLE IF NOT EXISTS chat (sid TEXT PRIMARY KEY, at REAL, v TEXT)"); self.c.execute("BEGIN IMMEDIATE")
        row = self.c.execute("SELECT v FROM chat WHERE sid=?", (self.sid,)).fetchone(); self.v = json.loads(row[0]) if row else None
        return self
    def __exit__(self, kind, *_):
        try:
            if kind is None and self.v is not None:
                self.c.execute("INSERT OR REPLACE INTO chat VALUES (?,?,?)", (self.sid, time.time(), json.dumps(self.v)))
                self.c.execute("DELETE FROM chat WHERE at<?", (time.time() - 30 * 86400,))
            self.c.execute("ROLLBACK" if kind else "COMMIT")
        finally: self.c.close()


def goal(sid):
    """the current goal: the oldest open one of this chat, and its first open step"""
    try:
        c = sqlite3.connect("file:" + NOTEBOOK.replace("\\", "/").replace("?", "%3f").replace("#", "%23") + "?mode=ro", uri=True, timeout=2)
        try:
            g = c.execute("SELECT id, meaning, words FROM goals WHERE done IS NULL AND session=? ORDER BY id LIMIT 1", (sid,)).fetchone()
            if not g: return ""
            k = f"goal {g[0]}/"; s = c.execute("SELECT key FROM state WHERE kind='todo' AND substr(key,1,?)=? ORDER BY at, key LIMIT 1", (len(k), k)).fetchone()
        finally: c.close()
    except sqlite3.Error: return ""
    return f"Current goal {g[0]}: {' '.join((g[1] or g[2]).split())[:160]}" + (f" Step: {s[0].split('/', 1)[1]}." if s else "")


def command(names): return ("python" if os.name == "nt" else "python3") + f' "{ME}" ' + " ".join(f"{n}=yes|no" for n in names)


def ask(v, names, first, now):
    """open the door for the skills that are installed, and for the goal when there is one; the tip comes first"""
    v["ask"] = there(names) + ["on-goal"] * bool(now); v["tip"] += 1; first = f"{first} {now or NONE}"
    if not v["ask"]: return first
    return f"{first} First answer the door, yes or no for each: {command(v['ask'])} (yes = load that skill now, a loaded one counts; no = it does not fit here)."


def answer(cmd, names):
    """{name: True or False} when the command is exactly one full answer, else None"""
    m = re.fullmatch(r"(?:python3?|py) (\"[^\"]+\"|'[^']+'|\S+)((?: [a-z-]+=(?:yes|no))+)", cmd.strip())
    same = lambda p: os.path.normcase(os.path.abspath(os.path.expanduser(p)))
    if not m or same(m[1].strip("\"'")) != same(__file__): return None
    said = [x.split("=") for x in m[2].split()]
    return {k: v == "yes" for k, v in said} if sorted(k for k, _ in said) == sorted(names) else None


def before(v, sid, tool, inp):
    """what happens before an action: (allow, deny or None; words)"""
    if tool == "Skill": v["owed"] = [x for x in v["owed"] if x != skill(inp)]      # it was opened; one that cannot load never locks the chat
    if v["ask"]:
        said = answer(str(inp.get("command", "")), v["ask"]) if tool in ("Bash", "PowerShell") else None
        if said is not None:
            v["owed"] = [k for k in v["ask"] if said[k] and k != "on-goal" and k not in v["loaded"]]; v["ask"] = []
            return "allow", " ".join(["Load now with the Skill tool: " + ", ".join(v["owed"]) + "."] * bool(v["owed"]) + [BACK] * (said.get("on-goal") is False))
        return (None, "") if tool in LOOK else ("deny", "The door is waiting. Answer yes or no for each, then go on: " + command(v["ask"]))
    if tool in LOOK: return None, ""
    if v["owed"]: return "deny", "You said yes to: " + ", ".join(v["owed"]) + ". Load it with the Skill tool, then go on."
    v["n"] += 1
    if v["n"] % EVERY: return None, ""
    return None, ask(v, HABITS, TIPS[v["tip"] % len(TIPS)], goal(sid))


def on(e):
    """one event in; the words or the decision out"""
    what, sid = e.get("hook_event_name"), str(e.get("session_id") or "")
    if e.get("agent_id") or not sid: return None
    with Chat(sid) as c:
        if what == "UserPromptSubmit":
            p = str(e.get("prompt") or "").lstrip()
            if p.startswith(AUTO): return None
            c.v = v = c.v or new(); v["loaded"] = [x for x in v["loaded"] if x != "planmode"]; v["owed"] = []; v["shown"] = False
            m = re.match(r"/(?:[\w-]+:)?([\w-]+)(?=\s|$)", p)
            if m and m[1] in ("planmode",) + HABITS: v["loaded"] = sorted({*v["loaded"], m[1]})
            first = "Is this a new request, small, medium or big? Anything but a plain question or a remark on running work starts with planmode."
            return {"text": ask(v, ("planmode",) + HABITS, first, goal(sid))}
        v = c.v
        if v is None: return None                                        # no message of yours yet: a planned run
        if what == "SessionStart":
            if e.get("source") != "compact": return None
            v["loaded"], v["owed"] = [], []
            return {"text": ask(v, HABITS, "The chat was tidied up.", goal(sid))}
        tool, inp = str(e.get("tool_name") or ""), e.get("tool_input") if isinstance(e.get("tool_input"), dict) else {}
        if what == "PreToolUse":
            do, say = before(v, sid, tool, inp); return {"do": do, "say": say} if do or say else None
        if what == "PostToolUse":
            if tool == "Skill":
                n = skill(inp)
                if n in ("planmode",) + HABITS: v["loaded"] = sorted({*v["loaded"], n}); v["owed"] = [x for x in v["owed"] if x != n]
            elif tool == "SendUserFile": v["shown"] = v["shown"] or any(fresh(f, v.get("since", 0)) for f in inp.get("files") or [])
            elif tool.endswith("__show_widget"): v["shown"] = v["shown"] or str(inp.get("title") or "").endswith("status")
            return None
        if what == "Stop":
            now = goal(sid); shown, v["shown"] = v["shown"], False; worked, v["from"] = v["n"] > v["from"], v["n"]; v["since"] = time.time()
            if not now and e.get("background_tasks") == [] and e.get("session_crons") == []: import wakemark; wakemark.wake(sid, "off")      # nothing open, nothing running: no need to wake this chat later
            if shown or not worked or e.get("stop_hook_active"): return None      # a plain answer needs no report
            return {"stop": f"The round ends without its status. {now} Is there a step you can do now? Do it. If not, show the status report (skill pstatus) and say what you wait for."}


def main():
    if sys.argv[1:]: print("Heard."); return
    r = on(json.load(sys.stdin))
    if not r: return
    if "text" in r: print(r["text"]); return
    if "stop" in r: print(json.dumps({"decision": "block", "reason": r["stop"]})); return
    o = {"hookEventName": "PreToolUse"}
    if r["do"]: o.update(permissionDecision=r["do"], permissionDecisionReason=r["say"] or "The door heard you.")
    if r["say"] and r["do"] != "deny": o["additionalContext"] = r["say"]
    print(json.dumps({"hookSpecificOutput": o}))


if __name__ == "__main__":
    sys.stdin.reconfigure(encoding="utf-8", errors="replace"); sys.stdout.reconfigure(encoding="utf-8")
    try: main()
    except Exception:                                                     # a fault of the door never locks a chat; it is written down
        import traceback
        with open(os.path.join(H, "door.err"), "a", encoding="utf-8") as f: f.write(time.strftime("%Y-%m-%d %H:%M:%S\n") + traceback.format_exc())
