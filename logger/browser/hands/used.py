"""Which browser did each chat use? python used.py [days]   (reads the logger's list of calls, changes nothing)"""
import collections, re, sqlite3, sys, time
from pathlib import Path
days = float(sys.argv[1]) if len(sys.argv) > 1 else 1
db = sqlite3.connect(f"file:{(Path.home() / '.claude-plus/logger/logger.db').as_posix()}?mode=ro", uri=True)
cols = [r[1] for r in db.execute("PRAGMA table_info(calls)")]
text = next((c for c in ("detail", "args", "input", "what", "summary", "brief") if c in cols), None)
KIND = (("hands", r"mcp__(plugin_claude-plus_)?hands__|hands\.js"), ("obscura", r"obscura"), ("comet", r"comet\.exe|comet\.py|gemini_comet|import comet|ddlib"), ("chrome", r"claude-in-chrome"))
n = collections.defaultdict(collections.Counter)
for sid, tool, more in db.execute(f"SELECT session, tool, {text or 'NULL'} FROM calls WHERE at>?", (time.time() - days * 86400,)):
    for k, p in KIND:
        if re.search(p, f"{tool} {more or ''}", re.I): n[sid][k] += 1; break
print(f"last {days:g} day(s); command text {'read' if text else 'not kept, only tool names counted'}")
for sid, c in sorted(n.items(), key=lambda x: -sum(x[1].values())): print(str(sid)[:8], dict(c))
if not n: print("no browser use")
