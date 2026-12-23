"""SessionStart hook (source "compact" or "resume"): after the context is summarized, put back what must never be lost:
your standing skills (## SKILLS in directives.md) and the mid-task rules. Its stdout is added to the context."""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H = os.path.dirname(os.path.abspath(__file__))
SKILLS = ""
try: info = json.load(sys.stdin)
except Exception: info = {}
rules = ""
try:
    t = open(os.path.join(H, "directives.md"), encoding="utf-8").read()
    rules = t.split("## MID", 1)[1].split("## END", 1)[0].strip()
    if "## SKILLS" in t: SKILLS = t.split("## SKILLS", 1)[1].split("\n## ", 1)[0].strip()
except Exception: pass
print(SKILLS + "\n\nMid-task rules:\n" + rules + "\n\nRead the open goals (logger goals) and the project memory resume file before going on. For anything older than this window run logger.py search WORD first (notes, folds, every chat); never re-find it in files or guess.")

try:   # what this chat must not forget, however long it is (asks.py)
    sys.path.insert(0, H); import asks; print(*[x for x in asks.still(str(info.get("session_id", ""))) if x], sep="\n")
except Exception: pass
try:   # supreme memory: what is live right now (schedules of both accounts, jobs, rigs, facts)
    import sys as _s; _s.path.insert(0, os.path.join(ROOT, "logger")); import logger as _l
    _rows = _l.state_get(); _k = {}
    for _r in _rows: _k[_r['kind']] = _k.get(_r['kind'], 0) + 1
    print("\nSUPREME MEMORY (read only what you need: logger.py states KIND [KEY]): " + ", ".join(f"{a} {n}" for a, n in sorted(_k.items())))
    pass   # todo keys left out to save tokens (owner 2026-12-18): read with logger.py states todo
except Exception as _e:
    print(f"(supreme memory unreadable: {type(_e).__name__})")
