"""SessionStart hook: a chat starts, is opened again or was summarized: the directives of Claude+ (claude-plus.md) and your own lines (directives.md). Its stdout is added to the context.
A summary also gets what must never be lost: goals and live facts. As long as your own rules were never taken over (skill own-rules writes rules.md), a new chat is told so."""
import json, os, re, sys
for s in (sys.stdin, sys.stdout): getattr(s, "reconfigure", lambda **k: None)(encoding="utf-8", errors="replace")      # Windows would read and write another alphabet
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H = os.path.dirname(os.path.abspath(__file__))
MINE = os.path.join(os.path.dirname(ROOT), ".claude", "claude-plus", "rules.md")
try: e = dict(json.load(sys.stdin))
except (ValueError, TypeError): e = {}
new = e.get("source") in ("startup", "clear")
SKILLS = ""
rules = ""
try:
    t = open(os.path.join(H, "directives.md"), encoding="utf-8").read()
    rules = t.split("## MID", 1)[1].split("## END", 1)[0].strip()
    if "## SKILLS" in t: SKILLS = t.split("## SKILLS", 1)[1].split("\n## ", 1)[0].strip()
except Exception: pass
ours = ""
try:
    with open(os.path.join(H, "claude-plus.md"), encoding="utf-8") as f: ours = f.read().strip()
    ours = re.sub(r"~/\.claude-plus/([\w/.-]+)", lambda m: '"' + ROOT.replace("\\", "/") + "/" + m[1] + '"', ours)      # where it really stands, in quotes: right in every shell
except OSError: pass
rules = "\n".join(l for l in rules.splitlines() if not l.startswith("- ") or l[2:].strip() not in ours)      # an older version wrote four of ours into your file: said once is enough
def fit(text, most, *files):
    """Claude Code keeps about 10,000 letters of what one hook says and puts the rest into a file nobody opens: so it is cut here, at a line, and says where the rest stands"""
    return text if len(text) <= most else text[:most].rsplit("\n", 1)[0] + f"\n(cut here: the last {len(text) - most} letters did not fit. " + (f"The rest stands in {' and '.join(files)}" if files else "Tell the person in one line: their own lines in directives.md are too long and belong, shorter, into rules.md") + ".)"


if sys.argv[1:] == ["theirs"]:                                             # a call of its own, so that long rules never push the directives out
    out = []
    for name, words in ((MINE, "The person's own rules, they win over Claude+:"), (os.path.join(os.path.dirname(MINE), "habits.md"), "How they like it, in their own words (habits.md):")):
        if os.path.isfile(name):
            with open(name, encoding="utf-8", errors="replace") as f: out.append(f"{words}\n" + f.read().strip())
    if out: print(fit("\n\n".join(out), 9000, MINE, os.path.join(os.path.dirname(MINE), "habits.md")))
    sys.exit()
print(fit("\n\n".join(x for x in (ours, SKILLS, rules and "Mid-task rules:\n" + rules) if x), 8500))
if new:
    try:
        with open(os.path.join(ROOT, "updated.txt"), encoding="utf-8") as f: said = f.read()
        m = re.match(r"Claude\+ updated itself from (\d+\.\d+)\S* to (\d+\.\d+)", said)      # the updater up to 3.6.0 writes this for small things too
        if not (m and m[1] == m[2]): print("\n" + said + " Tell the person in one line with your next answer.")
        os.remove(os.path.join(ROOT, "updated.txt"))
    except OSError: pass
    if not os.path.isfile(MINE): print("\nClaude+ does not know this person's own rules yet. If a person writes to you here (not in a planned run): do what they ask first, then load the skill claude-plus:own-rules once. It copies their rules into Claude+ and changes none of their files.")
    sys.exit()
print("\nRead the open goals (logger goals) and the project memory resume file before going on. For anything older than this window run logger.py search WORD first (notes, every chat); never re-find it in files or guess.")

try:   # supreme memory: what is live right now (schedules of both accounts, jobs, rigs, facts)
    import sys as _s; _s.path.insert(0, os.path.join(ROOT, "logger")); import logger as _l
    _rows = _l.state_get(); _k = {}
    for _r in _rows: _k[_r['kind']] = _k.get(_r['kind'], 0) + 1
    print("\nSUPREME MEMORY (read only what you need: logger.py states KIND [KEY]): " + ", ".join(f"{a} {n}" for a, n in sorted(_k.items())))
except Exception as _e:
    print(f"(supreme memory unreadable: {type(_e).__name__})")
