"""The user's own rules, straight from their files: CLAUDE.md (theirs, the project's and every folder above it), rules folders and installed skills.
Nothing of Claude+ is among them. own.fitting(message, folder) gives the few that fit."""
import glob, math, os, re
HOME = os.path.expanduser("~")


def read(p):
    try:
        with open(p, encoding="utf-8", errors="replace") as f: return f.read()
    except OSError: return ""


def files(cwd):
    base = os.path.join(HOME, ".claude"); out = [os.path.join(base, "CLAUDE.md"), *glob.glob(os.path.join(base, "rules", "**", "*.md"), recursive=True)]; d = os.path.abspath(cwd or HOME)
    while True:
        out += [os.path.join(d, "CLAUDE.md"), os.path.join(d, "CLAUDE.local.md"), os.path.join(d, ".claude", "CLAUDE.md"), *glob.glob(os.path.join(d, ".claude", "rules", "**", "*.md"), recursive=True)]
        if os.path.dirname(d) == d: break
        d = os.path.dirname(d)
    return [p for p in dict.fromkeys(map(os.path.normpath, out)) if os.path.isfile(p)]


def lines(text):
    """each bullet or paragraph is one rule, with the heading it stands under; code, tables and headings alone are none"""
    out, head, fence, cur = [], "", False, []
    def end():
        t = re.sub(r"\s+", " ", " ".join(cur)).strip(); cur.clear()
        if len(t) >= 15: out.append((head, t))
    for l in re.sub(r"^---\n.*?\n---\n", "", text, flags=re.S).split("\n"):
        if l.lstrip().startswith("```"): fence = not fence; end(); continue
        if fence or l.lstrip().startswith("|"): continue
        if m := re.match(r"#+\s+(.*)", l): end(); head = m[1].strip(); continue
        if not l.strip(): end(); continue
        if m := re.match(r"\s*(?:[-*+]|\d+[.)])\s+(.*)", l): end(); cur.append(m[1])
        else: cur.append(l.strip())
    end(); return out


def rules(cwd): return [{"say": t, "head": h, "file": p} for p in files(cwd) for h, t in lines(read(p))]


def skills(cwd):
    out = {}
    for b in (os.path.join(cwd or HOME, ".claude"), os.path.join(HOME, ".claude")):
        for p in glob.glob(os.path.join(b, "skills", "*", "SKILL.md")):
            top = re.match(r"---\n(.*?)\n---", read(p), re.S); n = os.path.basename(os.path.dirname(p))
            d = top and re.search(r"^description:\s*[>|]?-?\s*(.*?)(?=^\S+:|\Z)", top[1] + "\n", re.S | re.M)
            if d: out.setdefault(n, {"say": f"Use the skill {n}: " + re.sub(r"\s+", " ", d[1]).strip().strip("\"'"), "skill": n, "file": p})
    return list(out.values())


words = lambda t: {w[:6] for w in re.findall(r"[a-zà-ÿ0-9]{3,}", t.lower())}
def near(text, all_, n):
    """the n that share the rarest words with the message; no model needed"""
    W = [words(r.get("head", "") + " " + r["say"]) for r in all_]; q = words(text); many = {w: sum(w in x for x in W) for w in q}
    score = [sum(math.log(1 + len(W) / many[w]) for w in q & x) / (4 + len(x) ** .5) for x in W]
    return [all_[i] for i in sorted(range(len(W)), key=lambda i: -score[i])[:n] if score[i] > 0]
