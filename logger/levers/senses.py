"""What the brain feels: one row of numbers. A number that cannot be read is None, never 0.
  senses.py        prints the row now
The reader looks at the chats on this PC (the person's messages, what the model wrote, its tools and their results) and gives back counts only.
Nothing it reads is written down or sent; keys, passwords and addresses are cut out before anything else happens."""
import glob, hashlib, json, os, re, sqlite3, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; USER = Path.home()
CHATS, NOTES, JOBS, GAME = USER / ".claude" / "projects", ROOT / "logger" / "logger.db", ROOT / "jobs" / "registry.json", ROOT / "watchdog" / "containers-now.json"
USAGE = (USER / ".claude" / "claude-switch" / "usage.json", ROOT / "switcher" / "usage.json")
HIDE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+|\b(?:sk|pk|ghp|gho|xox\w|AKIA|eyJ)[\w\-.]{12,}|(?<=[:=\s\"'])(?=[\w\-+/=]*\d)(?=[\w\-+/=]*[A-Za-z])[A-Za-z0-9+/=_\-]{36,}|(?i:(?:token|password|passwd|secret|api[_-]?key)\"?\s*[:=]\s*)\S+")
COUNTS = ("messages", "words", "stopped", "actions", "failed", "repeat", "tokens", "wrote")
NAMES = ("hour", "cpu", "ram", "usage5", "usage7", "usage_age", "jobs", "open", "quiet", "game") + COUNTS
BIG = 40_000_000      # most bytes one look reads: a chat longer than that is read from its end


def parts(m): c = (m or {}).get("content"); return [{"type": "text", "text": c}] if isinstance(c, str) else [x for x in c if isinstance(x, dict)] if isinstance(c, list) else []


def when(e):
    try: import calendar; return calendar.timegm(time.strptime(str(e.get("timestamp"))[:19], "%Y-%m-%dT%H:%M:%S"))
    except ValueError: return None


def events(since, until, chats=None):
    """(time, chat, line) of every message between two times"""
    for f in sorted(chats if chats is not None else glob.glob(("\\\\?\\" if os.name == "nt" else "") + str(CHATS / "*" / "*.jsonl"))):
        try:
            if os.path.getmtime(f) < since: continue
            with open(f, "rb") as h:
                size = os.path.getsize(f)
                if size > BIG: h.seek(size - BIG); h.readline()
                lines = h.read().splitlines()
        except OSError: continue
        for l in lines:
            try: e = json.loads(l); t = when(e)
            except (ValueError, AttributeError): continue
            if t is not None and since <= t < until and isinstance(e.get("message"), dict): yield t, f, e


def count(all_):
    """numbers only. stopped = the person broke in, by the app's own mark"""
    n = dict.fromkeys(COUNTS, 0); seen_calls, paid = set(), set()
    for _, f, e in all_:
        m = e["message"]; u = m.get("usage")
        if isinstance(u, dict) and m.get("id") not in paid: paid.add(m.get("id")); n["tokens"] += sum(int(u.get(k) or 0) for k in ("input_tokens", "cache_creation_input_tokens", "output_tokens"))
        for p in parts(m):
            k = p.get("type"); s = HIDE.sub("", p["text"]) if k == "text" and isinstance(p.get("text"), str) else ""
            if k == "tool_result": n["failed"] += p.get("is_error") is True
            elif k == "tool_use":
                n["actions"] += 1; h = hashlib.blake2b(HIDE.sub("", json.dumps([f, p.get("name"), p.get("input")], sort_keys=True)).encode("utf-8", "replace"), digest_size=8).digest()
                n["repeat"] += h in seen_calls; seen_calls.add(h)
            elif k == "text" and e.get("type") == "assistant": n["wrote"] += len(s.split())
            elif k == "text" and e.get("type") == "user" and not e.get("isMeta"):
                if s.startswith("[Request interrupted"): n["stopped"] += 1
                elif not s.lstrip().startswith(("<", "[SYSTEM", "Another Claude session", "This session is being continued", "Caveat:")): n["messages"] += 1; n["words"] += len(s.split())
    return n


def read(since, until=None, chats=None):
    """counts over all chats between two times; None when there is no chat folder"""
    return None if chats is None and not CHATS.is_dir() else count(events(since, until or time.time(), chats))


def tried(f):
    try: return f()
    except Exception: return None


def usage(now):
    p = next(x for x in USAGE if x.exists()); d = json.loads(p.read_text(encoding="utf-8")); pick = lambda k: [a[k]["percent"] for a in d.values() if isinstance(a, dict) and isinstance(a.get(k), dict) and isinstance(a[k].get("percent"), (int, float))]
    return min(pick("hourly")), min(pick("weekly")), (now - p.stat().st_mtime) / 60


def notebook(q, *a):
    c = sqlite3.connect(NOTES.resolve().as_uri() + "?mode=ro", uri=True, timeout=2)
    try: return c.execute(q, a).fetchone()[0]
    finally: c.close()


def jobs(): return [j for j in json.loads(JOBS.read_text(encoding="utf-8")).values()]


def row(since, now=None, live=True, counts=None):
    """one row. live=False: a time that is over; what only today can tell stays None"""
    now = now or time.time(); r = dict.fromkeys(NAMES); r["hour"] = time.localtime(now).tm_hour
    if live:
        import importlib.util
        if importlib.util.find_spec("psutil"): import psutil; r["cpu"] = tried(lambda: psutil.cpu_percent(.3)); r["ram"] = tried(lambda: psutil.virtual_memory().percent)
        u = tried(lambda: usage(now)); r["usage5"], r["usage7"], r["usage_age"] = u or (None,) * 3
        r["jobs"] = tried(lambda: sum(j.get("state") in ("running", "queued") for j in jobs()))
        r["game"] = tried(lambda: int(bool(json.loads(GAME.read_text(encoding="utf-8")).get("game"))))
        r["open"] = tried(lambda: notebook("SELECT count(*) FROM goals WHERE done IS NULL")); r["quiet"] = tried(lambda: (now - notebook("SELECT max(at) FROM calls")) / 60)
    r.update(counts or tried(lambda: read(since, now)) or {}); return r


if __name__ == "__main__":
    for k, v in row(time.time() - 1800).items(): print(f"{k:<10} {'missing' if v is None else round(v, 1)}")
