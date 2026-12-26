"""All skills Claude can load by itself in this chat, one line each, for the small model that proposes one (register.ts). Read from the disk, so it is the list of this person, whatever they installed.
Not in it: what the door asks about anyway, skills only the person may start, and the ones that come with the Claude app itself."""
import glob, json, os, re
CLAUDE = os.path.join(os.path.expanduser("~"), ".claude"); MOST, LONG = 400, 170
ASKED = {"planmode", "laziness", "tools", "ponytail", "generalize", "robustness", "anti-overengineering", "second-check", "good-habits", "pstatus", "own-rules"}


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


def skills(cwd=""):
    """{name: what for}; the same name twice: the person's own one counts"""
    part = lambda f, k: x if isinstance(x := data(os.path.join(CLAUDE, f)).get(k), dict) else {}; on = part("settings.json", "enabledPlugins"); places = [("", os.path.join(cwd, ".claude"))] * bool(cwd) + [("", CLAUDE)]
    for name, all_ in part("plugins/installed_plugins.json", "plugins").items():
        if on.get(name) is False or not isinstance(all_, list): continue
        for p in all_[-1:]:
            if isinstance(p, dict) and p.get("installPath"): places.append((name.split("@")[0] + ":", str(p["installPath"])))
    out = {}
    for who, d in places:
        for f in sorted(glob.glob(os.path.join(glob.escape(d), "skills", "*", "SKILL.md"))):
            n = os.path.basename(os.path.dirname(f))
            if n not in ASKED and who + n not in out and (a := about(f)): out[who + n] = a
    return out


def save(to, cwd=""):
    L = [f"{n}: {a[:LONG]}" for n, a in sorted(skills(cwd).items())][:MOST]; os.makedirs(os.path.dirname(to), exist_ok=True); t = f"{to}.{os.getpid()}"
    with open(t, "w", encoding="utf-8") as f: f.write("\n".join(L))
    os.replace(t, to)


if __name__ == "__main__":      # python skill_list.py [FOLDER]    the list, for the keeper who picks the skills of a step
    import sys; sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    for n, a in sorted(skills(" ".join(sys.argv[1:])).items()): print(f"{n}: {a[:LONG]}")
