"""The small part of the add-on (quiet/hooks/register.ts) that reads the disk. One word says what is wanted, JSON comes in, JSON goes out:
  answers {cwd, answers?}         what the person chose for this project; with answers: keep them
  skills  {sid, cwd, ways, loaded}  ways: the answers of each message whose job still runs. The goal in work; the skills of all these answers and of its step that are not in memory: their texts, one line for each other skill, what each way holds back
  tree    {}                      the questions, in their order
  step    {answers, said?, of?, same?, first?}  one click on the card: the answers so far, the next question in the person's language (of: the message it is about; same: is it still the same job? first: questions, or skip them?)
  say     {text, with?}           a text of the add-on in the person's language
  served  {sid, since}            has the keeper written a goal, or a step of one, for this chat after that moment?
  living  {sid, trees: [{text, since}]}  which messages have a goal of their own that is closed; is a goal written since the first of them still open?
  daily   {cwd}                   the first message of a day: which skills on this PC stand in no branch yet, and which of the tree are gone
  place   {names, branches}       gives skills a place in the tree of this PC (~/.claude/claude-plus/tree.json)
  away    {}                      why the person is not there: no sign of life, or a game; "" = they are there
  open    {sid}                   what is not done yet in this chat: goals and jobs. Only when both are empty Claude may talk
Nothing is guessed: the lists stand in packs/tree.json."""
import glob, hashlib, itertools, json, os, re, sqlite3, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import places, say, skill_list
NOTEBOOK = os.environ.get("LOGGER_DB") or os.path.join(ROOT, "logger", "logger.db")
PROJECTS = os.environ.get("CLAUDEPLUS_PROJECTS") or os.path.join(ROOT, "projects")


OWN = os.path.join(os.path.dirname(ROOT), ".claude", "claude-plus", "tree.json")      # {skill: [branches]}: the places of the skills this person has beside ours


def placed():
    """a broken file is kept as .bad and counts as empty: the next daily check asks for the places again"""
    if not os.path.isfile(OWN): return {}
    try:
        with open(OWN, encoding="utf-8") as f: d = json.load(f)
        if isinstance(d, dict) and all(isinstance(v, list) and all(isinstance(x, str) for x in v) for v in d.values()): return d
    except ValueError: pass
    os.replace(OWN, OWN + ".bad"); return {}


def patient(f):
    """Windows lets nobody swap or open a file in the very moment another chat does: a little later it works. After 2 seconds it is a real fault"""
    for i in range(100):
        try: return f()
        except PermissionError:
            if i == 99: raise
            time.sleep(0.02)


def tree():
    with open(os.path.join(ROOT, "packs", "tree.json"), encoding="utf-8") as f: t = json.load(f)
    for n, labels in placed().items():
        for q in t["questions"].values():
            for l in labels:
                l = "3D scene or render" if l == "Blender" else l      # its name up to 3.6
                if l in q["options"] and n not in q["options"][l].get("more", []): q["options"][l].setdefault("more", []).append(n)
    return t


def homeless(cwd):
    """the skills on this PC that no branch leads to. A part comes with the skill it lies in; ours have their place"""
    t = tree(); known = {s for q in t["questions"].values() for o in q["options"].values() for s in [*o["skills"], *o.get("more", [])]}; F = skill_list.files(cwd)
    return {n: x["when"] for n, x in skill_list.when(cwd).items() if n not in known and n.rsplit(":", 1)[-1] not in known and not n.startswith("claude-plus:") and os.path.basename(os.path.dirname(os.path.dirname(F[n]))) != "parts"}


def branches(): return [l for k, q in tree()["questions"].items() for l, o in q["options"].items() if k not in ("what", "others")]


def some(names, room):
    """as many names as fit into so many letters, then how many more there are"""
    out = []
    for n in names:
        if len(", ".join([*out, n])) > room: break
        out.append(n)
    return ", ".join(out) + (f" and {len(names) - len(out)} more" if len(names) > len(out) else "")


def yours():
    """the person's own skills and rules, by name, with what changed since the last look; "" when they have none. Short: it stands before Claude once a day"""
    C = os.path.join(os.path.dirname(ROOT), ".claude"); seen = os.path.join(ROOT, "own-seen.json"); now = {}
    def mark(f):
        with open(f, "rb") as h: return hashlib.sha256(h.read()).hexdigest()[:16]
    def add(name, f):
        try: now[name] = mark(f)
        except OSError: pass      # one that cannot be read is left out, the others count
    root = glob.escape(C)
    for f in glob.glob(os.path.join(root, "skills", "*", "SKILL.md")): add("skill " + os.path.basename(os.path.dirname(f)), f)
    for f in [os.path.join(C, "CLAUDE.md"), *glob.glob(os.path.join(root, "rules", "**", "*.md"), recursive=True)]:
        if os.path.isfile(f): add(os.path.relpath(f, C).replace(os.sep, "/"), f)
    try:
        with open(seen, encoding="utf-8") as h: was = json.load(h)
        if not isinstance(was, dict): was = None
    except (OSError, ValueError): was = None
    t = f"{seen}.{os.getpid()}"
    with open(t, "w", encoding="utf-8") as h: json.dump(now, h)
    patient(lambda: os.replace(t, seen))
    if not now: return ""
    skills, rules = sorted(n[6:] for n in now if n.startswith("skill ")), sorted(n for n in now if not n.startswith("skill "))
    new = sorted(n for n, h in now.items() if was is not None and was.get(n) != h)
    return "\n".join(["The person's own skills and rules win over Claude+: where one of theirs does the same job as one of ours, use theirs.",
        *([f"Their skills: {some(skills, 450)}."] if skills else []), *([f"Their rules (in ~/.claude): {some(rules, 200)}."] if rules else []),
        *([f"New or changed since the last look: {some(new, 200)}. Take it in with the skill own-rules, after what they asked."] if new else [])])


def daily(e):
    """a file for each day, made by exactly one chat: the first one. It brings the person's own skills and rules, and the skills that are new"""
    d = os.path.join(ROOT, "days"); os.makedirs(d, exist_ok=True); today = time.strftime("%Y-%m-%d")
    try: os.close(os.open(os.path.join(d, today), os.O_CREAT | os.O_EXCL))
    except FileExistsError: return {"say": ""}
    for old in os.listdir(d):
        if old < today: os.unlink(os.path.join(d, old))
    try: new = homeless(e.get("cwd", ""))
    except Exception: os.unlink(os.path.join(d, today)); raise      # not done: the next message of today does it
    F = skill_list.short(skill_list.files(e.get("cwd", ""))); lost = sorted(n for n in placed() if n not in F)
    say = [f"First message of the day: {len(new)} skills on this PC have no place in the questions of the card yet, so they are never brought along. In one go, before the work: give each the branches it helps with, by the command place \"SKILL, SKILL\" \"BRANCH, BRANCH\". For every job: Small, Medium, Big. The branches: {', '.join(branches())}. The skills:", *(f"- {n}: {w}" for n, w in sorted(new.items()))] if new else []
    if lost: say.append("These have a place in the tree but are not on this PC any more: " + ", ".join(lost) + ".")
    try: own = yours()
    except Exception: own = ""      # never the reason that the rest is lost
    return {"say": "\n".join([*(["First message of the day."] if own and not new else []), *say, *([own] if own else [])])}


def place(e):
    F, known, d = skill_list.files(e.get("cwd", "")), branches(), placed()
    if not e["names"] or not e["branches"]: return {"error": 'Right: /place "SKILL, SKILL" "BRANCH, BRANCH"'}
    if bad := [n for n in e["names"] if n not in F]: return {"error": f"not on this PC: {', '.join(bad)}"}
    if wrong := [b for b in e["branches"] if b not in known]: return {"error": f"no such branch: {', '.join(wrong)}. There are: {', '.join(known)}"}
    for n in e["names"]: d[n] = list(dict.fromkeys([*d.get(n, []), *e["branches"]]))
    os.makedirs(os.path.dirname(OWN), exist_ok=True); t = f"{OWN}.{os.getpid()}"
    with open(t, "w", encoding="utf-8") as h: json.dump(d, h, ensure_ascii=False, indent=1)
    patient(lambda: os.replace(t, OWN)); return {"placed": len(e["names"]), "left": len(homeless(e.get("cwd", "")))}


def walk(answers):
    """the way of these answers through the tree: the options behind them, and the question that comes next ("" = the end). Several answers to one question: each of their ways is followed, a question both lead to comes once. A question marked "extra" came later: answers without it, from before, go past it. None: these are no answers of this tree"""
    t = tree(); todo, seen, out = [t["start"]], {t["start"]}, []
    for a in answers:
        labels = a if isinstance(a, list) else [a]; fits = lambda q: all(isinstance(l, str) and l in q["options"] for l in labels); q = t["questions"].get(todo.pop(0)) if todo else None
        while q and q.get("extra") and not fits(q):      # all its answers lead to the same question (test_tree.py)
            n = next(iter(q["options"].values()))["next"]
            if n in todo or n not in seen: seen.add(n); todo = [n, *(x for x in todo if x != n)]      # it stood in this place before
            q = t["questions"].get(todo.pop(0)) if todo else None
        if q is None or not labels or len(labels) > 1 and not q.get("several") or len(set(map(str, labels))) < len(labels) or not fits(q): return None
        for l in labels:
            out.append(o := q["options"][l]); n = o.get("next")
            if n and n not in seen: seen.add(n); todo.append(n)
    return out, todo[0] if todo else ""


def picked(answers):
    """the options behind the answers; None when they are no whole way through the tree"""
    w = walk(answers) if isinstance(answers, list) else None; return w[0] if w and not w[1] else None


def step(e):
    """one click on the card: the answers so far and what was said to the question that is open -> the answers now and the next question. Several labels come joined by ", " and a label may hold a comma itself: compared with every set of labels, never cut"""
    done = e.get("answers", []); w = walk(done)
    if w is None: return {"error": "these answers are no way through the questions"}
    t, T = tree()["questions"], say.sayer(e.get("cwd", "")); of = " " + T('(your message "{0}")', e["of"]) if e.get("of") else ""
    if e.get("same") or e.get("first"): Q, *L = say.SAYS[:3] if e.get("same") else say.FIRST; return {"answers": done, "next": {"ask": T(Q) + of, "head": T("Job"), "options": [T(l) for l in L], "several": False}}
    if "said" in e:
        if not w[1]: return {"error": "no question is open"}
        q = t[w[1]]; L = list(q["options"]); hit = [c for n in range(1, len(L) + 1 if q.get("several") else 2) for c in itertools.combinations(L, n) if any(e["said"] in (", ".join(p), ", ".join(map(T, p))) for p in itertools.permutations(c))]
        if len(hit) != 1: return {"answers": done, "own": e["said"]}      # their own words
        done = [*done, list(hit[0]) if len(hit[0]) > 1 else hit[0][0]]; w = walk(done)
    if not w[1]: return {"answers": done}
    q = t[w[1]]; return {"answers": done, "next": {"ask": T(q["ask"]) + of + " " + T(say.CLOSE), "head": T(q["head"]), "options": [T(l) for l in q["options"]], "several": bool(q.get("several"))}}


def answers(e):
    """every project has a file of its own, so two chats never write into the same one unless they mean the same project"""
    f = os.path.join(PROJECTS, hashlib.sha256(os.path.normcase(os.path.abspath(e["cwd"])).encode()).hexdigest()[:24] + ".json")
    if "answers" in e:
        if picked(e["answers"]) is None: return {"error": "these answers are no way through the questions"}
        os.makedirs(PROJECTS, exist_ok=True); t = f"{f}.{os.getpid()}"
        with open(t, "w", encoding="utf-8") as h: json.dump({"cwd": e["cwd"], "answers": e["answers"], "at": time.strftime("%Y-%m-%d %H:%M:%S")}, h, ensure_ascii=False)
        try: patient(lambda: os.replace(t, f))
        finally: os.path.exists(t) and os.unlink(t)
        return {"answers": e["answers"]}
    if not os.path.isfile(f): return {"answers": None}
    try:
        a = json.loads(patient(lambda: open(f, "rb").read()))["answers"]
        if picked(a) is not None: return {"answers": a}
        if isinstance(a, list) and a[:1] == ["Game or 3D"]: return {"answers": None}      # the game and 3D questions of an older version: asked again, no damage
    except (ValueError, KeyError, TypeError): pass
    os.replace(f, f + ".bad"); return {"answers": None, "error": f"the saved answers of this project could not be read; kept as {f}.bad"}


def skills(e):
    ways = [picked(a) for a in e["ways"]]; way = [o for w in ways for o in w or []]
    if None in ways: return {"error": "these answers are no way through the questions"}
    F, when, put, gone = skill_list.short(skill_list.files(e.get("cwd", ""))), skill_list.short(skill_list.when(e.get("cwd", ""))), [], []
    goal, keepers = current(e.get("sid")); names = list(dict.fromkeys([*(s for o in way for s in o["skills"]), *keepers]))
    for n in names:
        if n in e.get("loaded", []): continue
        try:
            with open(F[n], encoding="utf-8", errors="replace") as h: t = h.read()
            put.append({"name": n, "text": f"SKILL {n}, put in by Claude+ for this job: follow it. A file it names: the command guide {n} FILE. Its programs run from {os.path.dirname(F[n])}\n".replace("\\", "/") + (t.split("---", 2)[-1].strip() if t.startswith("---") else t)})
        except (KeyError, OSError): gone.append(n)
    more, line = [], lambda n: f"- {n}: {when[n]['when']}"
    for n in dict.fromkeys([*names, *(s for o in way for s in o.get("more", []))]):      # a skill brings the parts that lie inside it
        if n not in F: continue
        if n not in names and n in when: more.append(line(n))
        d = os.path.join(os.path.dirname(F[n]), "parts"); inside = sorted(k for k, f in F.items() if ":" not in k and k in when and os.path.dirname(os.path.dirname(f)) == d)
        if inside: more += [f"Inside {n}, each a guide of its own, by the command guide NAME:", *map(line, inside)]
    return {"goal": goal, "put": put, "gone": gone, "more": more, "blocks": [sorted({b for o in w for b in o.get("block", [])}) for w in ways]}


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



def living(e):
    """a goal belongs to a message when the keeper wrote it after that message and copied its words: the one text stands whole in the other (15 letters at least). ended: every goal of the message is closed; a message without a goal of its own has no end here"""
    flat, first = lambda t: " ".join((t or "").split()).casefold(), min((t["since"] for t in e["trees"]), default=0); c = notebook()
    try: G = c.execute("SELECT words, at, done FROM goals WHERE session=? AND at>=?", (e["sid"], first)).fetchall()
    finally: c.close()
    ended = []
    for t in e["trees"]:
        x = flat(t["text"]); mine = [done for words, at, done in G if at >= t["since"] and (w := flat(words)) and min(len(w), len(x)) >= 15 and (w in x or x in w)]; ended.append(bool(mine) and None not in mine)
    return {"ended": ended, "open": any(done is None for _, _, done in G)}


if __name__ == "__main__":
    if sys.argv[1:2] == ["place"] and len(sys.argv) == 4:      # the command: python plus.py place "SKILL, SKILL" "BRANCH, BRANCH"
        sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8"); cut = lambda t: [x.strip() for x in t.split(",") if x.strip()]; r = place({"cwd": os.environ.get("CLAUDEPLUS_CWD", ""), "names": cut(sys.argv[2]), "branches": cut(sys.argv[3])})
        sys.exit(r["error"]) if "error" in r else print(say.T("{0} have their place. Without one: {1}.", r['placed'], r['left'])); sys.exit()
    sys.stdin.reconfigure(encoding="utf-8"); sys.stdout.reconfigure(encoding="utf-8")
    try: r = {"answers": answers, "skills": skills, "served": served, "living": living, "away": lambda e: {"why": places.away(said_so=bool(e.get("afk")))}, "daily": daily, "place": place, "open": open_, "tree": lambda e: tree(), "step": step, "say": lambda e: {"text": say.sayer(e.get("cwd", ""))(e["text"], *([e["with"]] if "with" in e else []))}}[sys.argv[1]](json.load(sys.stdin)); r["now"] = time.time()
    except Exception as x: r = {"error": f"{type(x).__name__}: {x}"}
    print(json.dumps(r, ensure_ascii=False))
