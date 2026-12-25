"""Forgotten background tasks: programs that a chat started and that do nothing any more, or that were left behind by a command that has ended,
and helpers that went silent half way. Every program carries the id of its chat, so each one is told to the chat that started it, once, as a live
warning (live.py). It stops nothing. stale.py shows what it would say now."""
import glob, json, os, re, sys, time
H = os.path.dirname(os.path.abspath(__file__)); NOTES = os.path.join(H, "live-tasks.json")
EVERY, OLD, QUIET, STAYS = 300, 900, 600, 3 * 3600          # seconds between two looks; younger is never stale; how long nothing happens; programs that are meant to stay
SHELL = re.compile(r"^(bash|sh|zsh|dash|pwsh|powershell|cmd)(\.exe)?$", re.I); APP = re.compile(r"^(claude|node|electron)(\.exe)?$", re.I)
OURS = re.compile(r"claude-account-switcher|[\\/]switcher[\\/]app|[\\/]watchdog[\\/]|[\\/]brain[\\/]|live\.py\W+work|recall\.py|remote-control|--mcp\b|[\w-]*mcp(\.exe|\b)", re.I)


WAITS = re.compile(r"\b(sleep|wait\w*|watch\w*|until|poll\w*|tail\s+-f|Start-Sleep|Monitor|jobs\.py\W+done)\b", re.I)          # it waits on purpose, for another computer or another program


def sid_of(p):
    try: return p.environ().get("CLAUDE_CODE_SESSION_ID") or ""
    except Exception: return ""


def inner(p, kids):
    """what a command of a chat really runs: the first program under its shells (the shell itself only shows its wrapping)"""
    todo = list(kids.get(p.pid, []))
    while todo:
        k = todo.pop(0)
        if SHELL.match(k.info["name"] or ""): todo += kids.get(k.pid, []); continue
        if (k.info["name"] or "").lower() == "conhost.exe": continue
        try: return k.cmdline()
        except Exception: pass
    return ["a shell command that only waits"]


def on_purpose(p, kids):
    """does this program, or one below it, say itself that it waits?"""
    todo = [p]
    while todo:
        k = todo.pop(); todo += kids.get(k.pid, [])
        try:
            if WAITS.search(" ".join(k.cmdline())): return True
        except Exception: pass
    return False


def logged(what):
    """when a job of jobs.py last wrote to its log: also a sign of life"""
    m = re.search(r"([^\s\"']*jobs)[\\/]jobs\.py\W+_wrap\W+(\S+)", what)
    try: return os.path.getmtime(os.path.join(m[1], m[2] + ".log")) if m else 0
    except OSError: return 0


def found(old, now):
    """every task that runs now: {key: {sid, what, start, cpu, left, seen}}; `old` spares reading what is known"""
    import psutil
    all_, out = {}, {}
    for p in psutil.process_iter(["name", "ppid", "create_time", "cpu_times"]): all_[p.pid] = p
    def above(p):
        q = all_.get(p.info["ppid"])
        if q and os.name != "nt" and (q.pid == 1 or q.info["name"] == "systemd"): return None      # Linux and macOS give a program whose parent ended to the first program of all
        return q if q and (q.info["create_time"] or 0) <= (p.info["create_time"] or 0) + 1 else None      # a number that was given to another program is no parent
    kids = {}
    for p in all_.values():
        if q := above(p): kids.setdefault(q.pid, []).append(p)
    def cpu(p): return sum((p.info["cpu_times"] or (0, 0))[:2]) + sum(cpu(k) for k in kids.get(p.pid, []))
    for p in all_.values():
        q, name = above(p), p.info["name"] or ""; start = p.info["create_time"] or 0
        if now - start < OLD / 3: continue
        inside = q is not None and APP.match(q.info["name"] or "") and SHELL.match(name) and not name.lower().startswith("cmd")      # a command of a chat
        if not inside and q is not None: continue
        key = f"{p.pid}:{int(start)}"; o = old.get(key)
        if o is None:
            sid = sid_of(p); cmd = []
            if sid:
                try: cmd = inner(p, kids) if inside else p.cmdline()
                except Exception: sid = ""
            o = {"sid": sid if not OURS.search(" ".join(cmd)) else "", "what": " ".join(" ".join([re.split(r"[\\/]", cmd[0])[-1], *cmd[1:]] if cmd else []).split())[:400] or name, "start": start, "cpu": -1, "seen": now, "left": not inside, "pid": p.pid}
        c = cpu(p); idle = c - o["cpu"] < max(.3, (now - o["seen"]) * .002)      # waiting costs next to nothing
        if inside or "jobs.py" in o["what"]: o = {**o, "waits": o.get("waits") or on_purpose(p, kids)}
        out[key] = {**o, "cpu": o["cpu"] if idle else c, "seen": o["seen"] if idle else now}
    return out


def helpers(now):
    """helpers whose last sign is a step without an answer, and that is long ago"""
    for f in glob.glob(os.path.expanduser("~/.claude/projects/*/*/subagents/agent-*.jsonl")):
        quiet = now - os.path.getmtime(f)
        if not OLD < quiet < 6 * 3600: continue
        with open(f, "rb") as h: h.seek(max(0, os.path.getsize(f) - 60000)); tail = h.read().decode("utf-8", "replace").splitlines()
        for l in reversed(tail):
            try: e = json.loads(l)
            except ValueError: continue
            if e.get("type") not in ("assistant", "user"): continue
            m = e.get("message") or {}
            if e["type"] == "user" or any(isinstance(x, dict) and x.get("type") == "tool_use" for x in m.get("content") or []): yield os.path.basename(os.path.dirname(os.path.dirname(f))), os.path.basename(f)[6:-6], quiet
            break


def alive():
    """the chats that are open now, and since when"""
    out = {}
    for f in glob.glob(os.path.expanduser("~/.claude/sessions/*.json")):
        try:
            with open(f, encoding="utf-8") as h: d = json.load(h)
            import psutil; out[d["sessionId"]] = psutil.Process(d["pid"]).create_time()
        except Exception: continue
    return out


def look(stays=lambda what: False, now=None, force=False):
    """[(chat, id, text)] of what is newly stale. `stays` tells whether a command is meant to run without end"""
    now = now or time.time()
    try:
        with open(NOTES, encoding="utf-8") as f: n = json.load(f)
    except (OSError, ValueError): n = {"at": 0, "tasks": {}, "told": {}}
    if not force and now - n["at"] < EVERY: return []
    tasks, open_, out = found(n["tasks"], now), alive(), []; told = {k: t for k, t in n["told"].items() if now - t < 30 * 86400}
    for key, t in tasks.items():
        age, quiet = now - t["start"], now - max(t["seen"], logged(t["what"]))
        if not t["sid"] or age < OLD: continue
        closed = t["sid"] not in open_
        if not (quiet >= QUIET or t["left"] and closed): continue
        same = f"{t['sid']}|{re.sub(r'[0-9]+', '', t['what'])}|{t['left']}"
        if same in told or quiet < STAYS and (t.get("waits") or stays(t["what"])): continue
        told[same] = now; job = re.search(r"jobs\.py\W+_wrap\W+(\S+)", t["what"]); name = f"the job {job[1]}" if job else f'"{t["what"][:150]}"'
        out.append((t["sid"], key, f"- A background task looks forgotten: {name}, started {age / 60:.0f} minutes ago, " + (f"has done nothing for {quiet / 60:.0f} minutes" if quiet >= QUIET else "is still at work") + (", its chat is closed" if closed else ", the command that started it has ended" if t["left"] and not job else "")
                    + f". Still needed? Then leave it. If not, stop it: " + (f"taskkill /PID {t['pid']} /T /F (in Git Bash: MSYS_NO_PATHCONV=1 before it)" if os.name == "nt" else f"kill -- -{t['pid']} || kill {t['pid']}") + ". Never stop what another chat or the user started without being sure."))
    for sid, agent, quiet in helpers(now):
        if sid in open_ and now - quiet > open_[sid] and agent not in told: told[agent] = now; out.append((sid, agent, f"- The helper {agent} has been silent for {quiet / 60:.0f} minutes in the middle of a step. Look at it, ask it, or stop it (TaskStop)."))
    with open(NOTES + ".new", "w", encoding="utf-8") as f: json.dump({"at": now, "tasks": tasks, "told": told}, f)
    os.replace(NOTES + ".new", NOTES); return out


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace"); now = time.time(); t = found({}, now)
    print(*[f"{x['sid'][:8]}  {(now - x['start']) / 60:4.0f} min  {'left behind' if x['left'] else 'command    '}  {x['what'][:130]}" for x in t.values() if x["sid"]] or ["no background tasks"], sep="\n"); print(f"{time.time() - now:.1f} s")
