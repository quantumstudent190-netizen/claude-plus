"""One short reminder again and again, and a door for what can be checked exactly: was a skill loaded?
It asks at fixed moments, never because of a word somewhere: a message that asks for work (one question: a new goal?), a new goal (START), every 12th action (two of ROUND, in turn), a tidy-up (TURN).
    python door.py planmode=yes laziness=no ... on-goal=yes
A question leaves the list only by an answer, a yes only by the printed skill (or the Skill tool); no message, tidy-up or gate drops one.
no = go on. yes = this command prints the skill, so it is read at once; one that is loaded already is not printed again. on-goal=no = back to the goal, or the new wish goes to the keeper. Nothing here reads or judges words.
The gate: a chat you wrote in is quiet. The add-on (quiet/hooks/register.ts) holds back what Claude writes there until Claude opens the gate:
    python door.py report=done       everything is finished: the final report, with its visual. Commands and jobs of this chat that still run are named once; the same command again ends them all, then the gate opens
    python door.py report=blocked    only you can solve it, and nothing can go on before
    python door.py rounds=yes        a search for perfect may have more than 5 rounds, 10 at most (asked for when round 6 is refused)
    python door.py userafk=yes       you said that you are away: Claude works alone. No question card opens and report=blocked waits until nothing else is left to do; your next message ends it (userafk=no does too)
    python door.py report=answer     you asked or told it something: it answers at once, also in the middle of the work and while things run
The log: every question, answer, printed skill, refusal, gate and end is written down with its time, never the words of a person:
    python door.py log [SESSION or all] [HOURS]
One call opens a gate, never two (owner 2026-12-26). When the small model says that a message needs only words, the gate is open for the answer by itself.
What each gate is for comes with every message, and the last list (LAST) with every 12th action, after a tidy-up and when the final gate opens.
While something runs a round ends without a word. Nothing runs and the gate is shut = back to work. Helpers, planned runs and notices never meet any of it."""
import glob, json, os, re, shutil, sqlite3, subprocess, sys, time
H = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(H); ME = os.path.abspath(__file__).replace("\\", "/")
STORE = os.path.join(H, "door.db"); QUIET = os.path.join(ROOT, "quiet"); NOTEBOOK = os.path.join(ROOT, "logger", "logger.db")
TURN = ("laziness", "tools", "ponytail", "generalize", "robustness", "one-piece"); START = ("planmode",) + TURN; END = ("second-check", "good-habits"); HABITS = ROUND = TURN + END; CHECKS = {        # what must be true all the time: asked again and again; no = the command says what to do now
    "tasks-true": ("every task they gave you stands on your task list, those of the newest message too, and the list shows the truth right now", "Do it now, before anything else: every task they gave you onto the task list, what is done ticked, one step in work. Goals stay with the keeper."),
    "notes-true": ("every new fact and decision is saved, and nothing saved is wrong now", "Write it into the notebook or your memory now, and correct what is no longer true."),
    "skills-fit": ("every skill that fits the work in hand is loaded", "Load what fits with the Skill tool now, before you go on."),
    "texts-true": ("every guide, text, help and rule your changes touch says the new way", "Search for the old words now and correct every place.")}
WORDS = ("on-goal", "new-goal", *CHECKS); ORDER = START + END + WORDS
CAP = (5, 10)      # rounds of a search for perfect: then Claude decides; and the end
EVERY, GRACE = 12, 4      # actions from one question to the next; actions that a question in the middle of the work lets pass, so that the answer goes along with the next action: a step of its own makes Claude read the whole chat again, and that is what usage is made of
OWN = os.path.join(os.path.dirname(ROOT), ".claude", "claude-plus"); THEIRS = {"good-habits": "habits.md", "tools": "tools.md"}      # the person's own files; what they wrote to a skill is printed with it
ROOM = 28000      # letters one command may print before Claude Code cuts it
NONE = "No goal yet: for more than a small job the keeper sets small goals after the plan, before you build."
BACK = "Not on the current goal: go back to it, or give the new wish to the keeper first. The next goal starts when the keeper has checked and closed this one: done already? Then send it to the keeper now."
SHOWN = ("SendUserFile", "AskUserQuestion", "PushNotification", "mcp__visualize__show_widget", "mcp__ccd_turn__wrap_up")      # what a person sees, besides words
STARTS = ("Agent", "Task", "SendMessage", "Monitor", "Workflow", "mcp__ccd_session__start_session")          # goes on after the action
TRIES = 3
REPORTS = SHOWN + ("Skill", "ToolSearch", "TodoWrite", "mcp__ccd_turn__update_plan", "mcp__visualize__read_me")      # what a report is made of; anything else is work, and work shuts the gate
CHANGES = ("Edit", "Write", "NotebookEdit")
LISTS = ("mcp__ccd_turn__update_plan", "TodoWrite", "TaskCreate", "TaskUpdate")      # the task list, by the names it has in the app and in the terminal
LOOK = {"Read", "Grep", "Glob", "Skill", "ToolSearch", "AskUserQuestion", "TodoWrite", "mcp__ccd_turn__update_plan"}
AUTO = ("<task-notification", "<scheduled-task", "<cross-session-message", "<side-sessions-event", "<ci-monitor-event", "<local-command", "<command-", "[SYSTEM NOTIFICATION", "Another Claude session sent", "<agent-message", "<teammate-message", "I hit my usage limit while you were working, but it has reset now.")
PERSON = ("composer", "bridge", "sdk"); UNSURE = ("", "unclassified", "plugin")      # who sent a message, in Claude Code's own words (quiet/hooks/register.ts writes it down); every other word is a program, a helper or another chat
LAST = ("Every wish in the newest messages is done, or you name it as not done. They asked for perfect: never come back with a list of what is weak; cure it first, and again, until a fresh helper finds nothing, or only small, not very significant points (name those in one line). Only what is proved impossible, or what only they can do, is told.",
        "Everything that tells how it works says the new way: guides, texts, help, change list, skills, memory, rules, notebook, site. Search for the old words, in this project and in every place your change reaches.",
        "A fresh helper checked the result and said complete (skill second-check).",
        "Tests are green for exactly this state. What was not checked, you will say.",
        "Tidy: your own chats archived, helpers and jobs stopped, your own trial files deleted; saved and pushed where that is allowed.",
        "Task list, goals and notebook are true. The one lesson of this job is noted (skill good-habits).",
        "The status page is made new, with real numbers.")
TIPS = ("Good manners: read before you change, leave other people's files alone, say plainly what failed.",
        "A second mind: ask Gemini or an advisor before a hard decision.",
        "Right by construction: if you are patching error after error, stop and build that piece again from its rules.")      # small ones only: what matters is a question of the door or stands in LAST
FOLDERS = (os.path.join(os.path.expanduser("~"), ".claude", "skills"), os.path.join(ROOT, "plugin", "skills"))


def said(prompt):
    """the person's own words. The app puts notes in front of them (a new chat always starts with some); a message that is only notes, or a notice, holds none"""
    p = str(prompt or "").lstrip()
    while p.startswith("<system-reminder>") and "</system-reminder>" in p: p = p.split("</system-reminder>", 1)[1].lstrip()
    return "" if p.startswith(AUTO + ("<system-reminder",)) else p


def new(): return {"n": 0, "tip": 0, "ask": [], "owed": [], "loaded": [], "shown": False, "from": 0, "since": 0, "gate": "", "runs": False, "shell": False, "what": {}, "read": -1, "afk": False, "again": 0, "at": -1, "told": False, "need": 0, "nudged": 0, "changed": False, "turn": 0, "chats": {}, "commands": [], "warned": [], "ended": [], "over": False, "started": -99, "calm": 0, "of": {}, "other": "", "rest": False, "listed": True, "grace": 0, "more": "", "fit": [], "pick": [], "sent": []}
def skill(inp): return str(inp.get("skill") or "").rsplit(":", 1)[-1]
def fresh(f, since): return str(f).endswith("status.html") and os.path.isfile(f) and os.path.getmtime(f) > since      # made in this round, not an old one
def where(n):
    """the file of a skill, or of a part that lies inside a bigger skill"""
    n = glob.escape(str(n)); return next((f for d in FOLDERS for w in ((n, "SKILL.md"), ("*", "parts", n, "GUIDE.md")) for f in sorted(glob.glob(os.path.join(glob.escape(d), *w)))), "")
def text(n):
    """a skill as it stands on this PC, without its head"""
    f = where(n)
    with open(f, encoding="utf-8") as x: return f"===== {n} ({f}) =====\n" + re.sub(r"\A---\n.*?\n---\n", "", x.read(), count=1, flags=re.S).strip() + "\n" + theirs(n)
def theirs(n):
    out = ""
    for f in [os.path.join(d, THEIRS[n]) for d in (OWN, ROOT)] if n in THEIRS else ():      # ROOT: where 3.0.0 had it
        try:
            with open(f, encoding="utf-8", errors="replace") as x: t = x.read().strip()
        except OSError: continue
        out += f"\n===== their own list ({f}) =====\n" + t[:12000] + ("\n(cut here: read the rest in the file)" if len(t) > 12000 else "") + "\n"
    return out
def there(names): return [n for n in names if where(n)]


def hush(sid, on):
    """the add-on looks for this file: there = Claude's words in this chat are held back"""
    f = os.path.join(QUIET, re.sub(r"[^\w-]", "", sid))
    if on == os.path.exists(f): return
    if not on: os.remove(f); return
    os.makedirs(QUIET, exist_ok=True); open(f, "w").close()
    for old in glob.glob(os.path.join(glob.escape(QUIET), "*")):
        if os.path.getmtime(old) < time.time() - 30 * 86400: os.remove(old)


class Chat:
    """what the door knows about one chat; read and written in one go, so calls at the same moment cannot mix"""
    def __init__(self, sid): self.sid, self.log = sid, []
    def note(self, what, said): self.log.append((time.time(), self.sid, what, " ".join(str(said).split())[:300]))
    def __enter__(self):
        self.c = sqlite3.connect(STORE, timeout=4, isolation_level=None)
        try:
            self.c.execute("CREATE TABLE IF NOT EXISTS chat (sid TEXT PRIMARY KEY, at REAL, v TEXT)"); self.c.execute("CREATE TABLE IF NOT EXISTS log (at REAL, sid TEXT, what TEXT, said TEXT)"); self.c.execute("BEGIN IMMEDIATE")
            row = self.c.execute("SELECT v FROM chat WHERE sid=?", (self.sid,)).fetchone(); self.v = {**new(), **json.loads(row[0])} if row else None
            if self.v: self.v["owed"] = [x for x in self.v["owed"] if x in ORDER or there([x])]      # a skill that an update took away or renamed is owed by nobody
        except BaseException: self.c.close(); raise                       # an open file could not be put aside on Windows
        return self
    def __exit__(self, kind, *_):
        try:
            if kind is None and self.v is not None:
                self.c.execute("INSERT OR REPLACE INTO chat VALUES (?,?,?)", (self.sid, time.time(), json.dumps(self.v)))
                self.c.execute("DELETE FROM chat WHERE at<?", (time.time() - 30 * 86400,)); self.c.executemany("INSERT INTO log VALUES (?,?,?,?)", self.log)
                if self.log: self.c.execute("DELETE FROM log WHERE at<?", (time.time() - 90 * 86400,))
                hush(self.sid, not self.v["gate"])
            self.c.execute("ROLLBACK" if kind else "COMMIT")
        finally: self.c.close()


def goal(sid, every=False):
    """the current goal: the oldest open one of this chat, and its first open step"""
    try:
        c = sqlite3.connect("file:" + NOTEBOOK.replace("\\", "/").replace("?", "%3f").replace("#", "%23") + "?mode=ro", uri=True, timeout=2)
        try:
            g = c.execute("SELECT id, meaning, words FROM goals WHERE done IS NULL AND session=? ORDER BY id", (sid,)).fetchall(); mine = left(sid); g = next((x for x in g if every or str(x[0]) in mine), None)      # one that only waits for the person is not the current one
            if not g: return ""
            k = f"goal {g[0]}/"; s = c.execute("SELECT key, value FROM state WHERE kind='todo' AND substr(key,1,?)=? ORDER BY at, key LIMIT 1", (len(k), k)).fetchone()
        finally: c.close()
    except sqlite3.Error: return ""
    return f"Current goal {g[0]}: {' '.join((g[1] or g[2]).split())[:160]}" + (f" Step: {s[0].split('/', 1)[1]}." + f" Skills for it: {', '.join(chosen(s[1]))}." * bool(chosen(s[1])) if s else "")


def chosen(value):
    """the skills the keeper wrote into a step: "skills: a, b", up to the next semicolon; "none" is none"""
    m = re.search(r"(?:^|;)\s*skills:([^;]*)", str(value or "").replace("anti-overengineering", "one-piece"))      # its name until 3.1, in steps written before
    names = [x.strip() for x in m[1].split(",")] if m else []
    return [x for x in names if re.fullmatch(r"[\w:.-]*\w", x) and x.lower() != "none"]


def pick(v, now):
    """those of the current step that are not loaded yet"""
    m = re.search(r" Skills for it: ([\w:., -]+)\.$", now); v["pick"] = [x for x in m[1].split(", ") if x.rsplit(":", 1)[-1] not in v["loaded"]] if m else []
    return v["pick"]


def needs(sid):
    """what the small model said about the message that just came: "yes" = it asks for work, "no", or "" (it did not answer)"""
    f = os.path.join(QUIET, re.sub(r"[^\w-]", "", sid) + ".goal")
    try:
        with open(f, encoding="utf-8") as x: word = x.read()
        now = os.path.getmtime(f) > time.time() - 60; os.remove(f)
        return word if now and word in ("yes", "no") else ""
    except OSError: return ""


def mark(words):
    """the number of a message, made the same way in quiet/hooks/register.ts: so a word about one message is never taken for another that came at the same time"""
    h, b = 0, re.sub(r"[ \t\r\n]+", "", words)[:400].encode("utf-16-le", "surrogatepass")[:800]
    for i in range(0, len(b), 2): h = (h * 31 + b[i] + 256 * b[i + 1]) % 2 ** 32
    return h


def sender(sid, words):
    """who sent this message, as Claude Code itself knows it; "" when the add-on said nothing about exactly this one"""
    f = os.path.join(QUIET, re.sub(r"[^\w-]", "", sid) + f".{mark(words)}.who")
    try:
        with open(f, encoding="utf-8") as x: word = x.read().strip()
        now = os.path.getmtime(f) > time.time() - 600; os.remove(f)      # a message may wait in the queue
        return word if now else ""
    except OSError: return ""


def served(sid, since):
    """has the keeper written a goal, or a step of a goal, for this chat after that moment?"""
    try:
        c = sqlite3.connect("file:" + NOTEBOOK.replace("\\", "/").replace("?", "%3f").replace("#", "%23") + "?mode=ro", uri=True, timeout=2)
        try:
            ids = c.execute("SELECT id, at FROM goals WHERE session=?", (sid,)).fetchall()
            if any(at and at > since for _, at in ids): return True
            steps = {k.split("/")[0] for k, in c.execute("SELECT key FROM state WHERE kind='todo' AND at>?", (since,)).fetchall()}
            return any(f"goal {g}" in steps for g, _ in ids)
        finally: c.close()
    except sqlite3.Error: return True


def waits(value, ids, me):
    """a step that cannot go on: it waits for the person, or for a LATER goal that is still open, so no circle can hide work. The keeper writes it; logger.py reads it the same way"""
    m = re.search(r"waits: (?:(owner)|goal (\d+))", str(value)); return bool(m and (m[1] or int(m[2]) in ids and int(m[2]) > int(me)))


def left(sid):
    """the open goals of this chat, without those a helper has and those whose open steps all wait for the person or for a later open goal"""
    try:
        c = sqlite3.connect("file:" + NOTEBOOK.replace("\\", "/").replace("?", "%3f").replace("#", "%23") + "?mode=ro", uri=True, timeout=2)
        try:
            out = []
            ids = [g for (g,) in c.execute("SELECT id FROM goals WHERE done IS NULL AND session=? ORDER BY id", (sid,)).fetchall()]
            away = {k for k, in c.execute("SELECT key FROM state WHERE kind='handed'").fetchall()}      # a helper has it: not ours until it is delivered or taken back
            for g in ids:
                if str(g) in away: continue
                k = f"goal {g}/"; steps = [x[0] for x in c.execute("SELECT value FROM state WHERE kind='todo' AND substr(key,1,?)=?", (len(k), k)).fetchall()]
                if not steps or any(not waits(x, ids, g) for x in steps): out.append(str(g))
            return out
        finally: c.close()
    except sqlite3.Error: return []


PY = "python" if os.name == "nt" else "python3"
def command(names): return f'{PY} "{ME}" ' + " ".join(f"{n}=yes|no" for n in names)
AFK = "userafk is on: they are away, work alone. Never ask: take the safest best way yourself, note it as chosen for you, and name it in the final report. Paying, publishing or deleting without their yes, passwords and codes still wait for them: have the keeper mark that step \"waits: owner\" and take the next one."
AWAY = "They are away (userafk). Where this skill asks them something, waits for them or wants their approval: take the best option yourself, always the bigger one; never guess that something can be left out. Write it down as chosen for you. Paying, publishing or deleting without their yes, passwords, codes and robot checks still wait for them."
NEED = "This message needs a goal, or a step in an open one: the logger-keeper writes it small, with a proof that can be measured and the skills for it. While the rounds of a search for perfect run: a goal of its own, at the end of the queue."
GATE = f'{PY} "{ME}" report=done|blocked|answer'
RULE = f"This chat is quiet: they see nothing you write until you open the gate with {GATE} (one call, alone in its command. answer = they asked or told you something: answer at once in a few lines, also in the middle of the work and while things run; how the work goes only when they asked; then go on. done = everything is finished; what this chat still has running is named once, then ended. blocked = nothing at all can go on before they decide). To wait for something that runs, end your turn with the one word \"waiting\"; an empty end makes the program ask again."
LIST = "Before the final report all of this is true: " + " ".join(f"({i}) {x}" for i, x in enumerate(LAST, 1))


WAIT = "The door is waiting. Answer yes or no for each, then go on: "
def owes(v): return "You said yes to: " + ", ".join(v["owed"]) + ". It was not printed: load it with the Skill tool, then go on."


def jobs(sid):
    """{name: when it began} of the running jobs that serve a goal of this chat"""
    if not os.path.isfile(os.path.join(ROOT, "jobs", "registry.json")): return {}
    try:
        c = sqlite3.connect("file:" + NOTEBOOK.replace("\\", "/").replace("?", "%3f").replace("#", "%23") + "?mode=ro", uri=True, timeout=2)
        try: mine = {g for (g,) in c.execute("SELECT id FROM goals WHERE session=?", (sid,))}
        finally: c.close()
        sys.path.append(os.path.join(ROOT, "jobs")); import jobs as J
        return {n: j["started"] for n, j in J.load().items() if j.get("goal") in mine and J.state(n, j).startswith(("running", "queued"))}
    except (sqlite3.Error, ImportError, SystemExit): return {}


def size(e):
    try: return os.path.getsize(str(e.get("transcript_path") or ""))
    except OSError: return 0


def news(v, e):
    """from the chat file, since its last round ended: what was started in the background goes to v["commands"], what is back goes out of v. False: the file cannot be read, or nobody noted where the round ended"""
    if v["read"] < 0: return False
    try:
        with open(str(e.get("transcript_path") or ""), "rb") as f: f.seek(v["read"] if v["read"] <= size(e) else 0); text = f.read().decode("utf-8", "replace")
    except OSError: return False
    back = {x for l in text.splitlines() if '"operation":"enqueue"' in l for x in re.findall(r"<task-notification>\\n<task-id>([\w-]+)</task-id>", l)}
    v["commands"] = sorted({*v["commands"], *re.findall(r'"backgroundTaskId":"([\w-]+)"', text)} - back)
    for x in back: v["what"].pop(x, None)
    return True


def running(sid, e):
    """{key: (words, how to end it)} of all that the program can end itself for a final report; None without psutil"""
    known = None
    with Chat(sid) as c:
        if c.v and news(c.v, e): known = set(c.v["commands"])
    import family; tasks = family.alive(sid)
    if tasks is None: return None
    if known is not None: tasks = {i: p for i, p in tasks.items() if i in known}      # Claude Code keeps a shell ready for the next command, and helpers have theirs: these look the same, but nobody started them in the background
    stop = lambda n: subprocess.run([sys.executable, os.path.join(ROOT, "jobs", "jobs.py"), "stop", n], capture_output=True, timeout=30).returncode
    return {**{i: (f"command {i}", lambda p=p: family.end(p)) for i, p in tasks.items()}, **{f"{n} {at}": (f"job {n}", lambda n=n: stop(n)) for n, at in jobs(sid).items()}}


def report(v, sid, kind, live):
    """open the gate, or say why not. live: what the program can end itself"""
    others = v["what"] if live is None or kind != "done" else {k: x for k, x in v["what"].items() if k not in v["commands"]}      # helpers and chats: only Claude can end them
    if kind == "answer": pass
    elif v["runs"] or v["shell"] and live is None or others or kind != "done" and any(w.startswith("command") for w, _ in (live or {}).values()): return "deny", "Something you started may still run" + (f" (at the last look: {'; '.join(f'{k} {x}' for k, x in others.items())})" if others else "") + ". Wait for it: end your turn with the one word \"waiting\" (nobody sees it), you are called when it is back; if nothing runs, you are asked right away. Not needed any more, or hanging: stop it (TaskStop; a chat you started: archive it), then end your turn. They asked you something: report=answer opens now."
    elif kind == "blocked" and v["afk"] and (g := left(sid)): return "deny", f"{AFK} Goals that can still go on: {', '.join(g)}."
    elif kind == "done" and v["ask"]: return "deny", WAIT + command(v["ask"])
    elif kind == "done" and v["owed"]: return "deny", owes(v)
    elif kind == "done" and (g := left(sid)): return "deny", f"Goals still open: {', '.join(g)}. Do them, or have the keeper close what is proved. A step that only the person can do gets \"waits: owner\" from the keeper."
    elif kind == "done" and live and not set(live) <= set(v["warned"]):
        v["warned"] = list(live); return "deny", "Still running: " + "; ".join(w + (f" {x}" if (x := v["what"].get(k)) else "") for k, (w, _) in live.items()) + ". There is no final report before everything is over. You need a result: end your turn with the one word \"waiting\", you are called when it is back. You need none of it: send the same command again, then the program ends all of it, with everything it started, and the gate opens. They asked for something that stays, a server for example: report=answer tells them, and it runs on."
    v["ended"] = list(live or ()) if kind == "done" else v["ended"]
    v["gate"], v["shown"], v["told"] = kind, False, False                     # each gate has its own visual
    return "allow", {"done": f"The gate is open until the next piece of work. {LIST} One of them is not true: do it first, then open the gate again. All true: now the visual status, show_widget with the page note (skill pstatus). The call then holds the whole page: that is the add-on's work, nothing to explain. Then the final report, once and short.", "blocked": "The gate is open. Ask the one question, with what you recommend.", "answer": "The gate is open. Answer in a few lines, no report. Then go on."}[kind]


def ask(v, names, first, now, more=("on-goal",)):
    """open the door for the skills that are installed, and for the goal when there is one; the tip comes first"""
    all_ = {*v["ask"], *there(names), *(x for x in more if now or x != "on-goal"), *["skills-fit"] * bool(pick(v, now) and more)}; v["ask"] = [x for x in ORDER if x in all_]; first = " ".join(f"{first} {TIPS[v['tip'] % len(TIPS)]} {now or NONE}".split()); v["tip"] += 1
    if not v["ask"]: return first
    return f"{first} First answer the door, yes or no for each, in one message together with your next actions: {command(v['ask'])} (yes = the command prints that skill: read it, then follow it; no = it does not fit here)." + "".join(f" {k}=yes: {CHECKS[k][0]}{proposed(v) * (k == 'skills-fit')}." for k in v["ask"] if k in CHECKS)


def proposed(v):
    """what the keeper chose for the current step, and what the small model picked for the newest message; only what is not loaded yet"""
    return ("; the keeper chose for this step: " + ", ".join(v["pick"]) if v["pick"] else "") + ("; proposed for the newest message: " + ", ".join(v["fit"]) + " (a judge from outside: they are printed with your answer)" if v["fit"] else "")


def fits(sid):
    """the small model's proposal for this message, taken once; and the list for the next message made new"""
    f = os.path.join(QUIET, re.sub(r"[^\w-]", "", sid)); got = []
    try:
        if time.time() - os.path.getmtime(f + ".fit") < 60:
            with open(f + ".fit", encoding="utf-8") as x: got = x.read().split()[:3]
        os.remove(f + ".fit")
    except OSError: pass
    return got


def listed(sid, e):
    """the list of skills for the next message; without it the small model proposes nothing, and nothing else changes"""
    try: import skill_list; skill_list.save(os.path.join(QUIET, re.sub(r"[^\w-]", "", sid) + ".skills"), str(e.get("cwd") or ""))
    except Exception: pass


def answer(cmd, names):
    """{name: True or False} when the command is exactly one full answer in the words the door printed, else None: no other spelling of the path, so nothing can ride along in it"""
    m = re.fullmatch(r"(?:python3?|py) " + re.escape(f'"{ME}"') + r"((?: [a-z-]+=(?:yes|no))+)", cmd.strip())
    if not m: return None
    said = [x.split("=") for x in m[1].split()]
    return {k: v == "yes" for k, v in said} if sorted(k for k, _ in said) == sorted(names) else None


def before(v, sid, tool, inp, live=None):
    """what happens before an action: (allow, deny or None; words)"""
    cmd = str(inp.get("command", "")).strip() if tool in ("Bash", "PowerShell") else ""
    if m := re.match(r"(?:python3?|py) " + re.escape(f'"{ME}"') + r" report=", cmd):
        kind = {"midway": "answer", "midway-asked": "answer", "done-checked": "done"}.get(cmd[m.end():], cmd[m.end():])      # the names of before: a running chat may still know them
        return report(v, sid, kind, live) if kind in ("done", "blocked", "answer") else ("deny", f"The gate opens only with this command alone, nothing before or behind it: {GATE} (one of the words). Send it again so.")
    if re.fullmatch(r"(?:python3?|py) " + re.escape(f'"{ME}"') + r" rounds=yes", cmd): v["more"] = goal(sid)[:20] or "-"; return "allow", f"Up to round {CAP[1]}, for this goal."
    if m := re.fullmatch(r"(?:python3?|py) " + re.escape(f'"{ME}"') + r" userafk=(yes|no)", cmd): v["afk"] = m[1] == "yes"; return "allow", AFK + " Tell them in one line that the flag is on and what you will do meanwhile." if v["afk"] else "userafk is off: they are here again."
    if v["afk"] and tool == "AskUserQuestion": return "deny", AFK
    if tool in ("Agent", "Task") and (m := re.match(r"(?i)round (\d+)\b", str(inp.get("description", "")))) and int(m[1]) > CAP[bool(v["more"]) and v["more"] == (goal(sid)[:20] or "-")]:
        return "deny", f"{CAP[int(m[1]) > CAP[1]]} rounds of searching are over. " + ("That is the end: cure what is important, name the rest in the report." if int(m[1]) > CAP[1] else f"Decide now, honestly. Only small, not very significant points were left in the last round: it is good enough, stop here. Something important still turned up: go on, at most to round {CAP[1]}: python \"{ME}\" rounds=yes, then start this helper again.")
    if tool in SHOWN and not v["gate"]: return "deny", RULE
    if tool in LISTS: v["listed"] = True
    if tool in SHOWN: return None, ""                                         # the gate is open for it
    if tool not in REPORTS: v["gate"] = ""                                    # work again: what was said was said, the next words wait for the gate
    if tool == "Skill": v["owed"] = [x for x in v["owed"] if x != skill(inp)]      # it was opened; one that cannot load never locks the chat
    if v["ask"]:
        said = answer(str(inp.get("command", "")), v["ask"]) if tool in ("Bash", "PowerShell") else None
        if said is not None:
            if inp.get("run_in_background"): return "deny", "Give the answer in front, not in the background: it prints what you have to read."
            facts, get = [], []                                           # what is not so is said, in the same step: nobody has to answer twice
            if said.get("tasks-true") and not v["listed"]: facts.append("You say the task list is true, but it was not touched since you were last asked: update it with your next action (new tasks on it, done ones ticked), unless there is really nothing new.")
            if said.get("skills-fit") and pick(v, goal(sid)) and v["pick"] != v["sent"]:
                v["sent"] = v["pick"]; get = there([x for x in v["pick"] if ":" not in x]); far = [x for x in v["pick"] if x not in get]
                facts += ["The keeper chose for this step and it was not loaded yet, so it is printed here: " + ", ".join(get) + "."] * bool(get) + ["The keeper chose for this step: " + ", ".join(far) + ". Load it with the Skill tool; it is not there or does not fit: tell the keeper."] * bool(far)
            if judged := there([x for x in v["fit"] if ":" not in x and x not in (*v["loaded"], *get)]):      # Claude said no to 94 of 100 of these questions (2026-12-27): what a judge from outside chose is not Claude's to refuse
                get += judged; facts.append("A judge from outside (a small model that read their message) chose this for the work, so it is printed here, whatever you answered: " + ", ".join(judged) + ".")
            v["fit"] = []
            v["listed"] = v["listed"] and "tasks-true" not in said
            v["owed"] = [k for k in ORDER if k in v["owed"] or said.get(k) and k not in (*WORDS, *v["loaded"])]; v["owed"] += [x for x in get if x not in v["owed"]]; v["ask"] = []; v["calm"] = v["grace"] = 0
            now = " ".join(facts + [BACK] * (said.get("on-goal") is False) + [CHECKS[k][1] for k in CHECKS if said.get(k) is False])
            if said.get("new-goal"):
                v["need"], v["nudged"] = time.time(), 0; v["ask"] = there([x for x in START if x not in said]) if v["n"] - v["started"] >= EVERY else []; v["started"], v["grace"] = v["n"], GRACE      # wishes in a row: asked once
                return "allow", f"{now} {NEED}".strip() + (f" Before it is planned, the door asks once more: {command(v['ask'])}" if v["ask"] else "")
            return "allow", now
        if tool in LOOK: return None, AWAY * (tool == "Skill" and v["afk"])
        if v["grace"] < 1: return "deny", WAIT + command(v["ask"])
        v["grace"] -= 1
    if tool in LOOK: return None, AWAY * (tool == "Skill" and v["afk"])
    if v["owed"]: return "deny", owes(v)
    if tool in ("mcp__ccd_session_mgmt__archive_session", "mcp__ccd_session_mgmt__stop_session"): v["chats"].pop(str(inp.get("session_id")), None); v["what"].pop(str(inp.get("session_id")), None)
    if tool in STARTS or inp.get("run_in_background"): v["shell" if tool in ("Bash", "PowerShell") else "runs"] = True
    if tool in CHANGES: v["changed"] = True
    if tool in CHANGES and v["need"] and not v["nudged"] and not served(sid, v["need"]): v["nudged"] = 1; return "deny", f"{NEED} First the goal (plan it, then the keeper), then this change. Too small for one: just go on."
    v["n"] += 1; v["calm"] += 1
    if v["calm"] < EVERY: return None, ""                                     # counted from the last answer, so nothing is asked twice in a row
    v["calm"], v["grace"] = 0, GRACE
    k = v["turn"] // 2; v["turn"] += 2; more = ("on-goal", "tasks-true", ("notes-true", "texts-true", "skills-fit")[k % 3])
    return None, ask(v, [ROUND[2 * k % len(ROUND)], ROUND[(2 * k + 1) % len(ROUND)]], "", goal(sid), more) + (" " + NEED if v["need"] and not served(sid, v["need"]) else "") + f" {AFK}" * v["afk"] + f" {RULE} {LIST}"


def on(e):
    """one event in; the words or the decision out"""
    what, sid = e.get("hook_event_name"), str(e.get("session_id") or "")
    if e.get("agent_id") or not sid: return None
    last = what == "PreToolUse" and re.search(r" report=(done|blocked)", str((e.get("tool_input") or {}).get("command", ""))) and ME in str(e["tool_input"]["command"])
    if last: e["live"] = running(sid, e)                                      # looked at and ended with the store closed: other chats wait for it
    r = heard(e, sid, what)
    if last and e["live"] and r and r["do"] == "allow":
        bad = [w for w, end in e["live"].values() if end()]
        if bad:
            with Chat(sid) as c: c.v["gate"] = ""; c.note("refused", "not ended: " + ", ".join(bad))
            return {"do": "deny", "say": f"This could not be ended: {', '.join(bad)}. Stop it yourself (TaskStop), then open the gate again."}
        r["say"] = f"Ended for the final report: {', '.join(w for w, _ in e['live'].values())}. " + r["say"]
    return r


def heard(e, sid, what):
    with Chat(sid) as c:
        was = list(c.v["ask"]) if c.v else []; r = event(c, sid, what, e); v = c.v
        if v is None: return r
        if v["ask"] and v["ask"] != was: c.note("asked", " ".join(v["ask"]))
        if what == "PreToolUse" and r and r["do"]:
            cmd = str((e.get("tool_input") or {}).get("command", ""))
            c.note("gate" if " report=" in cmd and ME in cmd else "answer" if r["do"] == "allow" else "refused", (cmd.split(f'"{ME}" ', 1)[-1] if r["do"] == "allow" or " report=" in cmd and ME in cmd else str(e.get("tool_name"))) + ("" if r["do"] == "allow" else ": no. " + r["say"]))
        if what in ("PreToolUse", "PostToolUse") and e.get("tool_name") == "Skill": c.note("opened" if what == "PreToolUse" else "skill", skill(e.get("tool_input") or {}))
        if what == "Stop": c.note("end", "sent back: " + r["stop"].replace(goal(sid) or "-", "") if r else "waits: " + "; ".join(v["what"].values()) if v["what"] else "the round is over")
        return r


def event(c, sid, what, e):
    """what the door says to one event; on() writes it into the log"""
    if c.v and what in ("UserPromptSubmit", "PreToolUse"): c.v["rest"] = False      # at work again: wake.py has nothing to say
    if what == "UserPromptSubmit":
        who = sender(sid, str(e.get("prompt") or ""))
        if not (p := said(e.get("prompt"))) or who not in PERSON + UNSURE:
            c.note("notice", f"from {who or '?'}")
            for x in re.findall(r"\((local_[\w-]+)\) (?:finished|was stopped|failed|ended)", str(e.get("prompt"))) if c.v else (): c.v["chats"].pop(x, None)      # a chat it started has ended its turn
            for x in re.findall(r"<task-id>([\w-]+)</task-id>", str(e.get("prompt"))) if c.v else (): c.v["what"].pop(x, None); c.v["over"] = x in c.v["ended"]      # that one is back
            return {"text": "This is only what the program ended for your final report. Nothing to do and nothing to say: end your turn."} if c.v and c.v["over"] else None
        c.v = v = c.v or {**new(), "read": size(e)}; v.update(grace=0, shown=False, **{"more": ""} if re.match(r"/(?:[\w-]+:)?perfect\b", p) else {}, gate="", again=0, told=False, warned=[]); v["fit"] = [x for x in fits(sid) if x.rsplit(":", 1)[-1] not in v["loaded"]]; listed(sid, e); need = needs(sid); now = goal(sid); c.note("message", f"from {who or '?'}; small model: " + (need or "no answer")); sure = who in PERSON
        rule = ("userafk is off now, for they wrote. They are still away: switch it on again. " if sure else f'userafk stays on: nobody can say whether they wrote this themselves. They did, and are here again: {PY} "{ME}" userafk=no (alone in its command). ') * v["afk"] + (f'They say they are away? Then first: {PY} "{ME}" userafk=yes (alone in its command). ' if re.search(r"(?i)\bafk\b", p) else "") + RULE; v["afk"] = v["afk"] and not sure
        if need == "no": v["gate"] = "answer"; rule = "Words are enough here, so it seems: the gate is open for your answer until the next piece of work. Afterwards: " + RULE
        m = re.match(r"/(?:[\w-]+:)?([\w-]+)(?=\s|$)", p)
        if m and m[1] in ("planmode",) + HABITS: v["loaded"] = sorted({*v["loaded"], m[1]})
        if need == "no" and not v["ask"]: return {"text": f"Plain words, so it seems: no goal, no habit questions. {now} {rule}".replace("  ", " ")}
        if need == "yes" and not now: v["need"], v["nudged"] = time.time(), 0; return {"text": ask(v, START, "Something new starts with planmode.", "", ("tasks-true", *["skills-fit"] * bool(v["fit"]))) + " " + NEED + " " + rule}
        say = ask(v, (), "", now, ("new-goal", "tasks-true", *["skills-fit"] * bool(v["fit"])) * (need != "no"))
        return {"text": say + " new-goal=yes: at least one wish in the message does not stand in an open goal or its steps yet; every new wish goes through the keeper, who also picks its skills." * ("new-goal" in v["ask"]) + " " + rule}
    v = c.v
    if v is None: return None                                        # no message of yours yet: a planned run
    if what == "SessionStart":
        if e.get("source") != "compact": return None
        v["loaded"], v["sent"], v["gate"] = [], [], ""; c.note("tidy-up", "the printed skills are gone from the chat")
        return {"text": ask(v, TURN, "The chat was tidied up.", goal(sid), ("on-goal", *CHECKS)) + f" {RULE} {LIST}"}
    if what == "PreCompact": v["gate"] = "tidy-up"; return None      # the summary is no message: it must never be held back
    tool, inp = str(e.get("tool_name") or ""), e.get("tool_input") if isinstance(e.get("tool_input"), dict) else {}
    if what == "PreToolUse":
        do, say = before(v, sid, tool, inp, e.get("live")); return {"do": do, "say": say} if do or say else None
    if what == "PostToolUse":
        if tool == "Skill":
            n = skill(inp); v["fit"] = [x for x in v["fit"] if x.rsplit(":", 1)[-1] != n]
            v["loaded"] = sorted({*v["loaded"], n}); v["owed"] = [x for x in v["owed"] if x != n]
        elif tool == "mcp__ccd_session__start_session": v["chats"].update({x: time.time() for x in re.findall(r"session_id: (local_[\w-]+)", json.dumps(e.get("tool_response")))})      # Claude Code does not count a started chat as running
        elif tool == "AskUserQuestion": v["gate"] = ""                # they answered on the card: on with it
        elif tool == "SendUserFile": v["shown"] = v["shown"] or any(fresh(f, v.get("since", 0)) for f in inp.get("files") or [])
        elif tool.endswith("__show_widget"): v["shown"] = v["shown"] or str(inp.get("title") or "").endswith("status")
        return None
    if what == "Stop": return stop(v, sid, e)


def stop(v, sid, e):
    """the round wants to end: with an open gate it may, once the visual was shown; with something running it may, in silence; else it goes on"""
    v["read"] = size(e); v["what"] = {str(t.get("id")): str(t.get("description") or "")[:60] for t in e.get("background_tasks") or []}; v["chats"] = {k: t for k, t in v["chats"].items() if t > time.time() - 7200}; v["what"].update({k: "a chat you started" for k in v["chats"]}); v["commands"] = [str(t.get("id")) for t in e.get("background_tasks") or [] if t.get("command")]; v["warned"] = []; v["runs"], v["shell"], runs = False, False, bool(v["what"] or e.get("session_crons")); worked = v["n"] > v["from"]; v["rest"] = False
    g = m[1] if (m := re.match(r"Current goal (\d+)", goal(sid))) else ""; v["of"] = {k: v["of"].get(k) or g for k in v["what"]}      # what runs belongs to the goal that was current when its round ended
    if v["over"] and not v["gate"] and not worked and not runs: v["over"] = False; return None      # only the notice about what was ended for the final report
    v["over"] = False; answered = v["gate"] == "answer"
    if answered and (v["changed"] or runs or left(sid)) or v["gate"] == "tidy-up": v["gate"] = ""      # answered in the middle of the work, or a summary that never came: on with it
    if v["gate"]:
        if v["gate"] == "done" and worked and not v["shown"] and not v["told"]: v["told"] = True; return {"stop": "The final report has no visual yet. Show the status now (skill pstatus, show_widget), then one or two short sentences."}
        if v["gate"] == "done": v["loaded"] = [x for x in v["loaded"] if x != "planmode"]; v["need"] = 0
        v.update(gate="", shown=False, since=time.time(), again=0, changed=False); v["from"] = v["n"]
        if not goal(sid, True) and e.get("background_tasks") == [] and e.get("session_crons") == []: import wakemark; wakemark.wake(sid, "off")      # nothing open, nothing running: no need to wake this chat later
        return None
    if runs and g and v["what"] and v["other"] != g and all(x and x != g for x in v["of"].values()):      # once for each goal: work for another goal is no reason to rest
        v["other"] = g; return {"stop": "What runs belongs to another goal: " + "; ".join(f"{k} {x} (goal {v['of'][k]})" for k, x in v["what"].items()) + f". {goal(sid)} Go on with this one now. Only if nothing at all can be done on it before that is back: end your turn with the one word \"waiting\"."}
    if runs: v["rest"] = True; return None                                    # wake.py listens meanwhile, and wakes Claude when what runs shows no sign of life
    v["again"] = v["again"] + 1 if v["n"] == v["at"] else 1; v["at"] = v["n"]
    if v["again"] >= TRIES: v["gate"] = "stuck"; return {"stop": "You end again and again without doing anything. The gate is open: say in two short lines what stands and what is in the way, then stop."}
    now = goal(sid)
    return {"stop": f"{'Your answer was shown. Now the job goes on.' if answered else 'Nothing runs and the gate is shut: your last words were not shown.'} {now} Is the job done, or is there a problem that only the person can solve and that stops everything now? Yes: open the gate with {GATE}, then report. No: go on with the next step now."}


def show(sid="", hours="24"):
    """the log, oldest first: of one chat (the start of its number is enough), of this one, or of all"""
    sid = "" if sid == "all" else sid or os.environ.get("CLAUDE_CODE_SESSION_ID", ""); m = re.fullmatch(r"(\d+(?:\.\d+)?)\s*h?", str(hours))
    if not m: sys.exit(f"how many hours? A number, please, not {hours!r}: door.py log all 24")
    if not os.path.isfile(STORE): print("Nothing is written down yet: no chat has gone through the door."); return
    hours = float(m[1])
    c = sqlite3.connect("file:" + STORE.replace("\\", "/").replace("?", "%3f").replace("#", "%23") + "?mode=ro", uri=True, timeout=4)
    try: L = c.execute("SELECT at, sid, what, said FROM log WHERE substr(sid,1,?)=? AND at>? ORDER BY at, rowid", (len(sid), sid, time.time() - hours * 3600)).fetchall()
    finally: c.close()
    for at, s, what, said in L: print(time.strftime("%m-%d %H:%M:%S", time.localtime(at)), s[:8], f"{what:<8}", said)
    n = {}
    for *_, what, said in L: n[what] = n.get(what, 0) + 1
    print(f"{len(L)} lines: " + (", ".join(f"{k} {x}" for k, x in n.items()) or "nothing in this time"))


def main():
    if sys.argv[1:2] == ["log"]: return show(*sys.argv[2:4])
    if sys.argv[1:] and not all(re.fullmatch(r"[\w-]+=(yes|no)|report=\w+|rounds=yes", x) for x in sys.argv[1:]): print(__doc__); return
    if sys.argv[1:]:
        with Chat(os.environ.get("CLAUDE_CODE_SESSION_ID", "")) as c:
            v, room = c.v or new(), ROOM
            for n in list(v["owed"]):
                t = text(n)
                if len(t) > room: continue                                # stays owed: the Skill tool brings it
                print(t + f"\n{AWAY}\n" * v["afk"]); room -= len(t); v["owed"].remove(n); v["loaded"] = sorted({*v["loaded"], n}); c.note("printed", n)
        print("Heard."); return
    e = json.load(sys.stdin)
    try: r = on(e)
    except Exception as x:                                                # with a broken store nobody could open a gate: the chats talk again
        hush(str(e.get("session_id") or "-"), False)
        if isinstance(x, sqlite3.DatabaseError) and not isinstance(x, sqlite3.OperationalError): shutil.rmtree(QUIET, ignore_errors=True); os.replace(STORE, STORE + ".broken")
        raise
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
