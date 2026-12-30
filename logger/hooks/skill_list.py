"""All skills Claude can load by itself in this chat, one line each: for the keeper, who picks the skills of a step, and for the daily check. Read from the disk, so it is the list of this person, whatever they installed.
Not in it: skills only the person may start, and the ones that come with the Claude app itself."""
import glob, json, os, re
CLAUDE = os.path.join(os.path.expanduser("~"), ".claude"); MOST, LONG = 400, 170; MOMENTS = ("goal", "message", "tidy")
ASKED = {"planmode", "laziness", "tools", "ponytail", "generalize", "robustness", "one-piece", "second-check", "good-habits", "pstatus", "own-rules"}


def read(f):
    try:
        with open(f, encoding="utf-8", errors="replace") as x: return x.read(6000)
    except OSError: return ""
def data(f):
    try: d = json.loads(read_all(f)); return d if isinstance(d, dict) else {}
    except ValueError: return {}
def read_all(f):
    try:
        with open(f, encoding="utf-8-sig", errors="replace") as x: return x.read()
    except OSError: return ""


def about(f):
    """what the head of a skill says it is for; None: Claude may not start it, or it has no head"""
    m = re.match(r"\ufeff?---\s*\n(.*?)\n---", read(f), re.S)
    if not m or re.search(r"(?mi)^disable-model-invocation:\s*true", m[1]): return None
    d = re.search(r"(?m)^description:[ \t]*(.*(?:\n[ \t]+.*)*)", m[1])
    return " ".join(re.sub(r"^[>|][+-]?\s", "", d[1] + "\n").split()).strip("\"'") if d else None


def places(cwd=""):
    """[(what stands before its names, folder)] where skills lie; the person's own first"""
    part = lambda f, k: x if isinstance(x := data(os.path.join(CLAUDE, f)).get(k), dict) else {}; on = part("settings.json", "enabledPlugins"); got = [("", os.path.join(cwd, ".claude"))] * bool(cwd) + [("", CLAUDE)]
    for name, all_ in part("plugins/installed_plugins.json", "plugins").items():
        if on.get(name) is False or not isinstance(all_, list): continue
        for p in all_[-1:]:
            if isinstance(p, dict) and p.get("installPath"): got.append((name.split("@")[0] + ":", str(p["installPath"])))
    return got


def skills(cwd=""):
    """{name: what for}; the same name twice: the person's own one counts"""
    out = {}
    for who, d in places(cwd):
        for f in sorted(glob.glob(os.path.join(glob.escape(d), "skills", "*", "SKILL.md"))):
            n = os.path.basename(os.path.dirname(f))
            if n not in ASKED and who + n not in out and (a := about(f)): out[who + n] = a
    return out


def lines():
    """({skill: its line}, [what is wrong]) from the two when lists: that of Claude+, then the person's own, which wins. A broken file or line is named and left out; the rest counts"""
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); out, bad = {}, []
    for f in (os.path.join(root, "packs", "when.json"), os.path.join(os.path.dirname(root), ".claude", "claude-plus", "when.json")):
        if not os.path.isfile(f): continue
        def once(pairs, f=f):
            names = [k for k, _ in pairs]; bad.extend(f"{f}: {k} stands there twice" for k in sorted({k for k in names if names.count(k) > 1})); return dict(pairs)
        try: d = json.loads(read_all(f), object_pairs_hook=once); assert isinstance(d, dict)
        except (ValueError, AssertionError, RecursionError): bad.append(f"{f}: cannot be read, it is no list of lines"); continue
        for n, x in d.items():
            if wrong := fault(x): bad.append(f"{f}: {n}: {wrong}")
            else: out[n] = {"at": list(x["at"]), "when": " ".join(x["when"].split()), "sure": x.get("sure", "")}
    return out, bad


def fault(x):
    """what is wrong with one line, or nothing"""
    if not isinstance(x, dict) or set(x) - {"at", "when", "sure"}: return "a line has at, when and perhaps sure"
    if not isinstance(x.get("at"), list) or not x["at"] or not all(isinstance(a, str) and a in MOMENTS for a in x["at"]): return "at is one or more of " + ", ".join(MOMENTS)
    if not isinstance(x.get("when"), str) or not 10 <= len(" ".join(x["when"].split())) <= LONG: return f"when has 10 to {LONG} letters"
    try: re.compile(x.get("sure", ""))
    except (re.error, TypeError, RecursionError): return "sure is no pattern"


def files(cwd=""):
    """{skill: its file} of every skill on this PC, the parts inside a bigger skill too"""
    out = {}
    for who, d in places(cwd):
        for f in sorted(glob.glob(os.path.join(glob.escape(d), "skills", "*", "SKILL.md"))) + sorted(glob.glob(os.path.join(glob.escape(d), "skills", "*", "parts", "*", "GUIDE.md"))):
            out.setdefault(who + os.path.basename(os.path.dirname(f)), f)
    return out


def short(d):
    """out of a plugin a skill is called claude-plus:NAME; its short name finds it too, the person's own first"""
    return {**{k.rsplit(":", 1)[-1]: v for k, v in reversed(d.items())}, **d}


def when(cwd=""):
    """{skill: {at, when, sure}} for every skill on this PC. One without a line of its own gets what its head says after "Use when"; "head": True marks it"""
    known, _ = lines(); out = {}
    for n, f in files(cwd).items():
        if not (a := about(f)): continue                                      # only the person may start it
        if x := known.get(n) or known.get(n.rsplit(":", 1)[-1]): out[n] = x; continue
        m = re.search(r"\bUse (?:this skill )?(?:when|for|whenever|it when|it for)\b[ :]*(.*)", a, re.S); out[n] = {"at": ["goal", "message"], "when": (m[1] if m and len(m[1]) > 9 else a)[:LONG], "sure": "", "head": True}
    return out


def save(to, cwd=""):
    L = [f"{n}: {a[:LONG]}" for n, a in sorted(skills(cwd).items())][:MOST]; os.makedirs(os.path.dirname(to), exist_ok=True); t = f"{to}.{os.getpid()}"
    with open(t, "w", encoding="utf-8") as f: f.write("\n".join(L))
    os.replace(t, to)


if __name__ == "__main__":      # python skill_list.py [FOLDER]    the list, for the keeper who picks the skills of a step
    import sys; sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    for n, a in sorted(skills(" ".join(sys.argv[1:])).items()): print(f"{n}: {a[:LONG]}")
