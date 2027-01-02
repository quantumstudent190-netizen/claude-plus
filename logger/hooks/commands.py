"""The commands of Claude+: what is done the same way each time. The person types them with a slash, Claude calls them as one tool (command, args). One table, nothing else to keep in step.
  python commands.py list                  the table as JSON, for quiet/hooks/register.ts
  python commands.py run NAME              arguments as one line on stdin; prints what came out
run  = a program does all of it.   say = Claude has a part in it: these words go to Claude.   Both = first the program, then the words."""
import json, os, re, shlex, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
from say import T
LOG, JOBS = ["logger/logger.py"], ["jobs/jobs.py"]
SHOW = 'Show the page: show_widget with {"title": "%s", "widget_code": "page: {page}"}. Then one line on what they see.'
# name: (hint for the arguments, one line for the menu, fewest arguments, most arguments, program or None, words for Claude or None)
C = {
    "keeper":   ("WHAT YOU WANT", "The keeper writes your wish down as a goal", 1, None, None, "The person calls the keeper. Start the agent logger-keeper with these words of theirs, copied, and tell it this chat and project: {args}"),
    "goals":    ("", "The open goals, in your words", 0, 0, LOG + ["goals"], None),
    "planpage": ("NAME-plan.json", "Makes the plan page from the plan file", 1, 1, ["plan"], SHOW % "plan"),
    "pstatus":  ("[NAME]", "The status page of this chat", 0, 1, ["status"], SHOW % "status"),
    "map":      ("FOLDER", "A map of everything a project can do", 1, 1, None, "Make the map of this project with the skill owner-audit and show it: {args}"),
    "diagram":  ("", "All of Claude+ as a diagram; click a part to open what is under it", 0, 0, ["diagram"], SHOW % "diagram"),
    "check":    ("[WHAT]", "A fresh helper checks the work against your words", 0, None, None, "Do the second check now (skill second-check) with a fresh helper: {args}"),
    "handover": ("GOAL REPO", "Gives a goal to one helper, with its own folder and branch", 2, 2, LOG + ["hand-over"], "Start one helper for this goal, with the brief above as its first lines."),
    "guide":    ("SKILL [FILE]", "The text of a skill, or of a file that belongs to it", 1, 2, ["hooks/guide.py"], None),
    "place":    ('"SKILL, SKILL" "BRANCH, BRANCH"', "Gives skills of yours a place in the questions of the card", 2, 2, ["hooks/plus.py", "place"], None),
    "note":     ('"TITLE" "TEXT"', "Writes into the notebook", 2, 2, LOG + ["write"], None),
    "find":     ("WORDS", "Searches notes, goals and all old chats", 1, None, LOG + ["search"], None),
    "timer":    ("WHEN TEXT", 'Wakes this chat: 09:00, 35m, "friday 19:30"', 2, None, LOG + ["timer"], None),
    "timers":   ("", "Every timer and when it rings next", 0, 0, LOG + ["timers"], None),
    "who":      ("", "Which chats are at work, and where", 0, 0, LOG + ["sessions"], None),
    "accounts": ("", "How much of each account is used", 0, 0, ["usage"], None),
    "account":  ("[NAME]", "Changes to another account: Claude closes and opens again. No name: the list", 0, 1, ["account"], None),
    "jobs":     ("[NAME]", "Long jobs: what runs, what ended", 0, 1, ["jobs"], None),
    "backup":   ("", "A checked copy of the notebook, now", 0, 0, ["backup"], None),
    "problems": ("", "What went wrong inside Claude+", 0, 0, ["logger/full_log.py", "problems"], None),
    "song":     ("NAME SONGS.json", "Makes the songs that stand in the file", 2, 2, ["packs/own/make-music/music.py", "make"], None),
    "video":    ("FOLDER LINK ...", "Reads videos: spoken words, shown words, caption", 2, None, ["packs/own/video-sort/scripts/get.py"], None),
}
INSIDE = {"send": ("MESSAGE", "Sends your message directly: no question card opens, your answers on it stay as they are"), "finish": ("", "The end of a job: checks that all is done, makes the status page, opens the talk door"), "talk": ("report|question|blocked", "Opens the talk door: Claude's words are shown only while it is open"), "rounds": ("more", "A search for perfect may go on after round 5, up to 10"), "project": ("", "What this chat is about: see or change your answers"), "afk": ("on|off", "You are away: Claude works alone, asks only what is crucial")}      # the add-on does these itself


def skill(name, file):
    """a program that lies inside a skill: the person's own copy first, then ours"""
    for d in (os.path.join(os.path.dirname(ROOT), ".claude"), ROOT, os.path.join(ROOT, "plugin")):
        f = os.path.join(d, "skills", name, file)
        if os.path.isfile(f): return f
    sys.exit(T("The skill {0} is not on this PC.", name))


def program(name, args, env):
    """the whole command line, and the page it makes if it makes one"""
    here = os.environ.get("CLAUDEPLUS_CWD") or os.getcwd(); p, page = C[name][4], ""; sys.path.insert(0, HERE)
    if p == ["status"]: page = os.path.join(here, (args[0] if args else "chat") + "-status.html"); data = page[:-5] + "-data.json"; argv = [skill("pstatus", "status.py"), page, data if os.path.isfile(data) else "-"]; page = page[:-5] + "-chat.html"
    elif p == ["plan"]:
        f = os.path.join(here, args[0]); page = f[:-5] + ".html" if f.endswith(".json") else sys.exit(T("The plan file ends in .json. Example: /planpage shop-plan.json"))
        if not os.path.isfile(f): sys.exit(T("There is no file {0}", f))      # before the collecting, which takes a minute
        argv = [skill("owner-audit", "build.py"), "plan", f, page, f[:-5] + "-facts.json"]; page = page[:-5] + "-chat.html"
        if not os.path.isfile(argv[-1]): subprocess.run([sys.executable, skill("owner-audit", "collect.py"), here, argv[-1]], check=True, capture_output=True)
    elif p == ["diagram"]: page = os.path.join(here, "claude-plus-diagram-chat.html"); argv = [os.path.join(HERE, "diagram.py"), page]
    elif p == ["usage"]: argv = ["-c", f"import sys; sys.path[:0] = [{HERE!r}, {os.path.join(ROOT, 'logger')!r}]; import prompt_memory as m; import say; print(m.usage('', say.T) or {T('No account was measured yet. The account switcher measures them; it may not be on this PC.')!r})"]
    elif p == ["account"]: import places; argv = [os.path.join(places.SWITCHER, "switch.py"), *(["switch", args[0]] if args else ["list"])]; os.path.isfile(argv[0]) or sys.exit(T("The account switcher is not on this PC."))
    elif p == ["backup"]: argv = ["-c", f"import sys; sys.path[:0] = [{HERE!r}, {os.path.join(ROOT, 'logger')!r}]; import prompt_memory as m; m.backup({os.path.join(ROOT, 'logger', 'logger.db')!r}); print({T('The notebook is saved.')!r})"]
    elif p == ["jobs"]: argv = [os.path.join(ROOT, "jobs", "jobs.py"), *(["status", args[0]] if args else ["ls", "--all"])]
    else:
        argv = [os.path.join(ROOT, p[0]), *p[1:], *args]
    return [sys.executable, *argv], page


def split(name, line):
    """free words stay as they were typed. Elsewhere a blank parts two arguments, unless they stand in double quotes; an apostrophe is a letter"""
    if C[name][3] is None and name != "video":
        m = re.fullmatch(r'\s*(?:"([^"]*)"|(\S+))\s+(.*\S)\s*', line, re.S) if name == "timer" else None
        return [m[1] or m[2], m[3]] if m else [line.strip()] if line.strip() else []
    x = shlex.shlex(re.sub(r'\\(?!")', r"\\\\", line), posix=True); x.whitespace_split = True; x.quotes = '"'; x.commenters = ""; return list(x)


# what the notebook hands over, as a person reads it. A field without a line here keeps its own name
FIELD = {"goal": "Goal", "id": "Number", "at": "Time", "session": "Chat", "project": "Folder", "words": "Your words", "meaning": "What it means", "steps": "Steps", "message": "Message", "repeat": "Repeat", "state": "State", "last_seen": "Last seen", "since": "Since", "doing": "Doing now", "files": "Files", "keyword": "Looked for", "found": "Found", "hits": "Places", "in": "Place", "title": "Title", "text": "Text", "error": "Not done"}


def listed(out):
    """the JSON of the notebook as lines in the person's language; anything else stays as it is"""
    try: v = json.loads(out)
    except ValueError: return out
    def lines(x, pad=""):
        for k, y in (x.items() if isinstance(x, dict) else [("", y) for y in x]):
            head = f"{pad}{T(FIELD[k]) if k in FIELD else k}:" if k else f"{pad}-"
            if isinstance(y, (dict, list)): yield from ([head, *lines(y, pad + "  ")] if y else [])
            elif y not in (None, ""): yield f"{head} {y}"
    return "\n".join(lines(v)) or T("nothing yet") if isinstance(v, (dict, list)) else out


def run(name, line, sid=""):
    if name not in C: sys.exit(T("There is no command {0}. There are: {1}", name, ", ".join([*C, *INSIDE])))
    hint, about, least, most, p, say = C[name]
    try: args = split(name, line)
    except ValueError: sys.exit(T("A quote is open. Right: {0}", f"/{name} {T(hint)}"))
    if len(args) < least or most is not None and len(args) > most: sys.exit(T("Right: {0}", f"/{name} {T(hint) if hint else ''}".strip()))
    out = page = ""
    if p:
        argv, page = program(name, args, None)
        try: r = subprocess.run(argv, capture_output=True, text=True, encoding="utf-8", errors="replace", input="{}", timeout=540, cwd=os.environ.get("CLAUDEPLUS_CWD") or None, env={**os.environ, "PYTHONIOENCODING": "utf-8", **({"CLAUDE_CODE_SESSION_ID": sid} if sid else {})})
        except (OSError, ValueError) as x: sys.exit(T("{0} cannot take that: {1}", f"/{name}", x))      # too long for the system, or a letter it does not know
        out = (r.stdout + (r.stderr if r.returncode else "")).strip()
        if p[0] == LOG[0]: out = listed(out)
        if r.returncode and "Traceback (most recent call last)" in out: out = T("{0} could not do it: {1}", name, out.splitlines()[-1])      # the reason, without the insides of the program
        if r.returncode: sys.exit(out or T("{0} ended with the number {1}", name, r.returncode))
    print(json.dumps({"text": out, "say": say.replace("{args}", line.strip()).replace("{page}", page.replace("\\", "/")) if say else ""}, ensure_ascii=False))


if __name__ == "__main__":
    for s in (sys.stdout, sys.stderr): s.reconfigure(encoding="utf-8")
    sys.stdin.reconfigure(encoding="utf-8-sig")      # Windows PowerShell puts an invisible mark before what it hands over
    if sys.argv[1:] == ["list"]:      # about: for the person, in their language; en: for Claude
        print(json.dumps({**{n: {"hint": c[0] and T(c[0]), "about": T(c[1]), "en": c[1]} for n, c in C.items()}, **{n: {"hint": h and T(h), "about": T(a), "en": a, "inside": True} for n, (h, a) in INSIDE.items()}}))
    elif len(sys.argv) in (3, 4) and sys.argv[1] == "run":
        try: run(sys.argv[2], sys.stdin.read(), *sys.argv[3:])
        except subprocess.TimeoutExpired: sys.exit(T("{0} did not end within 9 minutes and was stopped.", sys.argv[2]))
    else: sys.exit(__doc__)
