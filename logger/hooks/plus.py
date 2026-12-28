"""The small part of the add-on (quiet/hooks/register.ts) that reads the disk. One word says what is wanted, JSON comes in, JSON goes out:
  answers {cwd, answers?}         what the person chose for this project; with answers: keep them
  skills  {sid, cwd, answers, loaded}  the goal in work; the skills of these answers and of its step that are not in memory: their texts, one line for each other skill, what is held back
  tree    {}                      the questions, in their order
  served  {sid, since}            has the keeper written a goal, or a step of one, for this chat after that moment?
  open    {sid}                   what is not done yet in this chat: goals and jobs. Only when both are empty Claude may talk
Nothing is guessed: the lists stand in packs/tree.json."""
import hashlib, json, os, re, sqlite3, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import skill_list
NOTEBOOK = os.environ.get("LOGGER_DB") or os.path.join(ROOT, "logger", "logger.db")
PROJECTS = os.environ.get("CLAUDEPLUS_PROJECTS") or os.path.join(ROOT, "projects")


def tree():
    with open(os.path.join(ROOT, "packs", "tree.json"), encoding="utf-8") as f: return json.load(f)


def picked(answers):
    """the options behind the answers, in the order of the tree; None when they are no whole way through it"""
    t = tree(); q, out = t["start"], []
    for label in answers:
        o = t["questions"].get(q or "", {}).get("options", {}).get(label)
        if o is None: return None
        out.append(o); q = o.get("next")
    return None if q else out


def answers(e):
    """every project has a file of its own, so two chats never write into the same one unless they mean the same project"""
    f = os.path.join(PROJECTS, hashlib.sha256(os.path.normcase(os.path.abspath(e["cwd"])).encode()).hexdigest()[:24] + ".json")
    if "answers" in e:
        if picked(e["answers"]) is None: return {"error": "these answers are no way through the questions"}
        os.makedirs(PROJECTS, exist_ok=True); t = f"{f}.{os.getpid()}"
        with open(t, "w", encoding="utf-8") as h: json.dump({"cwd": e["cwd"], "answers": e["answers"], "at": time.strftime("%Y-%m-%d %H:%M:%S")}, h, ensure_ascii=False)
        os.replace(t, f); return {"answers": e["answers"]}
    if not os.path.isfile(f): return {"answers": None}
    try:
        with open(f, encoding="utf-8") as h: a = json.load(h)["answers"]
        if picked(a) is not None: return {"answers": a}
    except (ValueError, KeyError, TypeError): pass
    os.replace(f, f + ".bad"); return {"answers": None, "error": f"the saved answers of this project could not be read; kept as {f}.bad"}


def skills(e):
    way = picked(e["answers"])
    if way is None: return {"error": "these answers are no way through the questions"}
    F, when, put, gone = skill_list.files(e.get("cwd", "")), skill_list.when(e.get("cwd", "")), [], []
    goal, keepers = current(e.get("sid")); names = list(dict.fromkeys([*(s for o in way for s in o["skills"]), *keepers]))
    for n in names:
        if n in e.get("loaded", []): continue
        try:
            with open(F[n], encoding="utf-8", errors="replace") as h: t = h.read()
            put.append({"name": n, "text": f"SKILL {n} ({F[n]}), put in by Claude+ for this job: follow it.\n" + (t.split("---", 2)[-1].strip() if t.startswith("---") else t)})
        except (KeyError, OSError): gone.append(n)
    more = [f"- {n}: {when[n]['when']}" for n in dict.fromkeys(s for o in way for s in o.get("more", [])) if n in when and n not in names]
    return {"goal": goal, "put": put, "gone": gone, "more": more, "block": sorted({b for o in way for b in o.get("block", [])})}


def notebook(): return sqlite3.connect("file:" + NOTEBOOK.replace("\\", "/").replace("?", "%3f").replace("#", "%23") + "?mode=ro", uri=True, timeout=2)


def waits(value, ids, me):
    """a step that cannot go on: it waits for the person, or for a LATER goal that is still open, so no circle can hide work. The keeper writes it; logger.py reads it the same way"""
    m = re.search(r"waits: (?:(owner)|goal (\d+))", str(value)); return bool(m and (m[1] or int(m[2]) in ids and int(m[2]) > int(me)))


def chosen(value):
    """the skills the keeper wrote into a step: "skills: a, b", up to the next semicolon; "none" is none"""
    m = re.search(r"(?:^|;)\s*skills:([^;]*)", str(value or "").replace("anti-overengineering", "one-piece"))      # its name until 3.1, in steps written before
    names = [x.strip() for x in m[1].split(",")] if m else []
    return [x for x in names if re.fullmatch(r"[\w:.-]*\w", x) and x.lower() != "none"]


def current(sid):
    """(one line about the goal in work, the skills the keeper chose for its step); ("", []) without one"""
    if not sid or not os.path.isfile(NOTEBOOK): return "", []
    mine = open_({"sid": sid}, False)["goals"]
    if not mine: return "", []
    c = notebook()
    try:
        g, meaning, words = c.execute("SELECT id, meaning, words FROM goals WHERE id=?", (mine[0],)).fetchone(); k = f"goal {g}/"; ids = mine
        s = next((x for x in c.execute("SELECT key, value FROM state WHERE kind='todo' AND substr(key,1,?)=? ORDER BY at, key", (len(k), k)) if not waits(x[1], ids, g)), None)
    finally: c.close()
    return f"Goal in work {g}: {' '.join((meaning or words).split())[:200]}" + (f" Step: {s[0].split('/', 1)[1]}." if s else ""), chosen(s[1]) if s else []


def open_(e, jobs_too=True):
    """the open goals of this chat, without those a helper has and those whose open steps all wait; and the running jobs of its goals"""
    c = notebook()
    try:
        mine = c.execute("SELECT id, done FROM goals WHERE session=? ORDER BY id", (e["sid"],)).fetchall(); ids = [g for g, done in mine if done is None]; goals = []
        away = {k for k, in c.execute("SELECT key FROM state WHERE kind='handed'")}
        for g in ids:
            k = f"goal {g}/"; steps = [x for x, in c.execute("SELECT value FROM state WHERE kind='todo' AND substr(key,1,?)=?", (len(k), k))]
            if str(g) not in away and (not steps or any(not waits(x, ids, g) for x in steps)): goals.append(g)
    finally: c.close()
    jobs = []
    if jobs_too and os.path.isfile(os.path.join(ROOT, "jobs", "registry.json")):
        sys.path.append(os.path.join(ROOT, "jobs")); import jobs as J
        jobs = [n for n, j in J.load().items() if j.get("goal") in {g for g, _ in mine} and J.state(n, j).startswith(("running", "queued"))]
    return {"goals": goals, "jobs": jobs}


def served(e):
    c = notebook()
    try:
        ids = c.execute("SELECT id, at FROM goals WHERE session=?", (e["sid"],)).fetchall()
        steps = {k.split("/")[0] for k, in c.execute("SELECT key FROM state WHERE kind='todo' AND at>=?", (e["since"],))}
        return {"served": any(at and at >= e["since"] or f"goal {g}" in steps for g, at in ids)}
    finally: c.close()


if __name__ == "__main__":
    sys.stdin.reconfigure(encoding="utf-8"); sys.stdout.reconfigure(encoding="utf-8")
    try: r = {"answers": answers, "skills": skills, "served": served, "open": open_, "tree": lambda e: tree()}[sys.argv[1]](json.load(sys.stdin)); r["now"] = time.strftime("%Y-%m-%d %H:%M:%S")
    except Exception as x: r = {"error": f"{type(x).__name__}: {x}"}
    print(json.dumps(r, ensure_ascii=False))
