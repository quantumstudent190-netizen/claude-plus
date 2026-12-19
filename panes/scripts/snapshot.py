"""Prints one read-only JSON snapshot of Claude+ for the panes: open goals, todos, latest notes, accounts."""
import json, os, re, sqlite3, subprocess, sys, time

out = {"switcher": os.path.expandvars(r"%LOCALAPPDATA%\claude-account-switcher\app\switch.py"), "goals": [], "todos": [], "notes": [], "accounts": [], "autoSwitch": False, "error": ""}
errs = []
try:
    db = os.environ.get("LOGGER_DB") or os.path.expanduser("~/.claude/logger/logger.db")
    if not os.path.exists(db): raise FileNotFoundError(f"no logger notebook at {db}")
    c = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=10)
    sid = sys.argv[1] if len(sys.argv) > 1 else ""
    # number every goal inside its own session (1, 2, ...), as people read them; the global id stays the key
    rows = list(c.execute("select id, session, words, meaning, at, done from goals order by id"))
    seen, num = {}, {}
    for r in rows:
        seen[r[1]] = seen.get(r[1], 0) + 1
        num[r[0]] = seen[r[1]]
    mine = [r for r in rows if r[5] is None and (r[1] == sid or not sid)]
    out["goals"] = [dict(id=r[0], n=num[r[0]], words=r[2] or "", meaning=r[3] or "", at=str(r[4])) for r in reversed(mine)][:12]
    ids = {str(r[0]): num[r[0]] for r in mine}
    todos = []
    for k, v in c.execute("select key, value from state where kind='todo' order by key"):
        m = re.match(r"goal\s*#?(\d+)\s*/\s*(.*)", k or "")
        if m and m.group(1) in ids:
            todos.append(dict(key=f"goal {ids[m.group(1)]} / {m.group(2)}", value=v or ""))
    out["todos"] = todos
    out["notes"] = [dict(id=r[0], at=time.strftime("%H:%M", time.localtime(r[1] or 0)), title=r[2] or "") for r in c.execute("select id, at, title from logs order by id desc limit 15")]
except Exception as e:
    errs.append(f"logger: {e}")
def save_live(limits_json):
    """write Claude's own live rate-limit reading (from the mod: $.session.usage) into the switcher's usage file for the
    signed-in account, so the tray and the pane never show a stale figure"""
    limits = json.loads(limits_json or "[]")
    if not limits: return
    from datetime import datetime
    sw_json = json.loads(subprocess.run([sys.executable, out["switcher"], "json"], capture_output=True, text=True, timeout=20, creationflags=0x08000000).stdout)
    who = sw_json.get("current")
    if not who: return
    path = os.path.expanduser("~/.claude/claude-switch/usage.json")
    data = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
    acc = data.get(who) or {}
    now = datetime.now().isoformat(timespec="seconds")
    for lim in limits:
        meter = {"five_hour": "hourly", "seven_day": "weekly"}.get(lim.get("kind"))
        if not meter: continue
        at = datetime.fromisoformat(lim["resetsAt"].replace("Z", "+00:00")).astimezone() if lim.get("resetsAt") else None
        pct = round(float(lim.get("percentUsed", 0)))
        resets = (at.strftime("%I:%M %p").lstrip("0") if meter == "hourly" else at.strftime("%b %d, %I:%M %p").replace(" 0", " ")) if at else ""
        acc[meter] = {"label": f"session: {'5-hour limit' if meter == 'hourly' else 'Weekly all models'} {pct}%", "percent": pct,
                      "window": "5-hour" if meter == "hourly" else "weekly", "resets": resets, "seen": now, "source": "session",
                      "resets_at": at.strftime("%Y-%m-%dT%H:%M") if at else ""}
    if "hourly" in acc: acc.update({k: acc["hourly"][k] for k in ("label", "percent", "window", "resets", "seen", "resets_at")})
    data[who] = acc
    tmp = path + ".tmp"
    json.dump(data, open(tmp, "w", encoding="utf-8"), indent=1)
    os.replace(tmp, path)


try:
    save_live(sys.argv[2] if len(sys.argv) > 2 else "")
except Exception as e:
    errs.append(f"live usage: {e}")
try:
    sw = out["switcher"]
    j = json.loads(subprocess.run([sys.executable, sw, "json"], capture_output=True, text=True, timeout=20, creationflags=0x08000000).stdout)
    u = j.get("usage", {})
    def us(d): return {"percent": d.get("percent", 0), "resets": d.get("resets", "")} if d else None
    out["accounts"] = [dict(name=n, current=n == j.get("current"), hourly=us(u.get(n, {}).get("hourly")), weekly=us(u.get(n, {}).get("weekly"))) for n in j.get("accounts", [])]
    out["autoSwitch"] = bool(j.get("autoSwitch"))
except Exception as e:
    errs.append(f"accounts: {e}")
out["error"] = "; ".join(errs)
print(json.dumps(out))
