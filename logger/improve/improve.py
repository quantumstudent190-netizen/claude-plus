"""Claude+ gets better at your work over time. Part 1, the collector: reads your chat files (only what is new, no Claude usage) and finds what keeps coming back:
the same kind of command, the same fault, the same file read again, with what it really cost.
improve.py collect [SECONDS]   read what is new
improve.py top [N]             the most expensive repeats, with examples"""
import collections, glob, hashlib, json, os, re, sys, time
H = os.path.dirname(os.path.abspath(__file__)); STORE = os.path.join(H, "seen.json"); CHATS = os.path.expanduser("~/.claude/projects/*/*.jsonl")
DAYS, MOST, CHARS = 30, 4000, 3.6                       # how long a repeat counts, how many are kept, characters in one token (rough)
OUT, WRITE, AGAIN = 5, 1.25, .1                         # what a token costs: written by Claude, read the first time, read again with every later step


def shape(tool, given):
    """what kind of action this is: the same work with other names, numbers and texts has the same shape"""
    if tool in ("Bash", "PowerShell"):
        c = re.sub(r"<<-?\s*['\"]?(\w+)['\"]?.*?\n\1\b", " <<TEXT ", str(given.get("command", "")), flags=re.S); c = re.sub(r"'[^']*'|\"[^\"]*\"", " S ", c); out = []
        for part in re.split(r"\|\|?|&&|;|\n|\bdo\b|\bthen\b", c):
            w = [x for x in part.split() if not re.match(r"\w+=|\(|\)|S$|\d?[<>]|for$|if$|while$|until$|done$|fi$|else$|timeout$|\d+$|!$", x)]
            if not w or w[0] in ("cd", "export", "echo", "sleep", "true", "date", "S", "set", "#full"): continue
            name = os.path.basename(w[0].rstrip(")")); more = next((os.path.basename(x) for x in w[1:] if re.search(r"\.(py|js|sh|ps1|mjs|ts)$", x)), "") or (w[1] if len(w) > 1 and re.fullmatch(r"[a-z][a-z-]+", w[1]) and name in ("git", "gh", "npm", "node", "pip", "cargo", "docker", "claude") else "") or ("<<TEXT" if "<<TEXT" in part else "")
            out.append(f"{name} {more}".strip())
        return "command: " + " + ".join(dict.fromkeys(out)) if out else ""
    if tool == "Read": return "read: " + re.sub(r"\d+", "N", os.path.basename(str(given.get("file_path", ""))))
    if tool in ("Edit", "Write"): return f"{tool.lower()}: *{os.path.splitext(str(given.get('file_path', '')))[1]}"
    return "tool: " + tool.split("__")[-1]


def fault(text):
    """what kind of fault this is: its last telling line without names and numbers"""
    line = next((x for x in reversed(text.strip().splitlines()) if re.search(r"error|fail|denied|refused|not found|cannot|invalid|exception|timed out|blocked", x, re.I)), "") or (text.strip().splitlines() or [""])[0]
    return "fault: " + " ".join(re.sub(r"[A-Za-z]:[\\/]\S+|~?/\S+|0x\w+|\d+|'[^']*'|\"[^\"]*\"", "_", line).split())[:110]


def add(seen, key, cost, where, what):
    d = seen.setdefault(hashlib.sha256(key.encode()).hexdigest()[:12], {"key": key, "n": 0, "cost": 0, "days": {}, "last": []}); day = time.strftime("%Y-%m-%d"); t = d["days"].setdefault(day, [0, 0])
    d["n"] += 1; d["cost"] += cost; t[0] += 1; t[1] += cost; d["last"] = (d["last"] + [[where, " ".join(what.split())[:300]]])[-6:]


def read(path, at, seen):
    """one chat file from byte `at`: every action with its real size, and how many steps its result was carried along until the next summary"""
    waiting, steps, name = {}, 0, os.path.basename(path)[:8]; carried = []

    def close():
        for key, start, size, what, n in carried: add(seen, key, size * AGAIN * (steps - start), f"{name}:{n}", what); seen_n(key)
        carried.clear()

    def seen_n(key): seen[hashlib.sha256(key.encode()).hexdigest()[:12]]["n"] -= 1              # being carried is no new repeat
    with open(path, "rb") as f:
        f.seek(at)
        for l in f:
            if not l.endswith(b"\n"): break
            at += len(l)
            if b'"compact_boundary"' in l: close(); continue
            if not (b'"tool_use"' in l or b'"tool_result"' in l) or b'"api-request' in l[:60]: continue
            try: e = json.loads(l)
            except ValueError: continue
            if e.get("type") not in ("assistant", "user"): continue
            for x in (e.get("message") or {}).get("content") or []:
                if not isinstance(x, dict): continue
                if x.get("type") == "tool_use":
                    steps += 1; given = x.get("input") or {}; key = shape(x["name"], given); text = json.dumps(given, ensure_ascii=False); waiting[x.get("id")] = (key, str(given.get("description") or "") + " | " + str(given.get("command") or given.get("file_path") or text), at)
                    if key: add(seen, key, len(text) / CHARS * OUT, f"{name}:{at}", waiting[x["id"]][1])
                elif x.get("type") == "tool_result" and x.get("tool_use_id") in waiting:
                    key, what, n = waiting.pop(x["tool_use_id"]); r = x.get("content"); r = r if isinstance(r, str) else "\n".join(y.get("text", "") if y.get("type") != "image" else "I" * 5400 for y in r if isinstance(y, dict)) if isinstance(r, list) else ""; size = len(r) / CHARS
                    if key: add(seen, key, size * WRITE, f"{name}:{n}", what); seen_n(key); carried.append((key, steps, size, what, n))
                    if x.get("is_error"): add(seen, fault(r), (size * WRITE + len(what) / CHARS * OUT), f"{name}:{n}", what + " => " + r[:160])
    close(); return at


def collect(most=45):
    """reads for at most so many seconds, the newest chats first; the rest comes next time"""
    try:
        with open(STORE, encoding="utf-8") as f: d = json.load(f)
    except (OSError, ValueError): d = {"files": {}, "seen": {}}
    end, saved = time.time() + most, time.time(); d["left"] = 0

    def save():
        d["seen"] = dict(sorted(d["seen"].items(), key=lambda x: -x[1]["cost"])[:MOST])
        with open(STORE + ".new", "w", encoding="utf-8") as f: json.dump(d, f, ensure_ascii=False)
        os.replace(STORE + ".new", STORE)
    for p in sorted(glob.glob(CHATS), key=os.path.getmtime, reverse=True):
        size, at = os.path.getsize(p), d["files"].get(p, 0)
        if size <= at or time.time() - os.path.getmtime(p) > DAYS * 86400: continue
        if time.time() > end: d["left"] += 1; continue
        d["files"][p] = read(p, at, d["seen"])
        if time.time() - saved > 10: save(); saved = time.time()
    save(); return d


def top(d, n):
    """repeats, the most expensive first: at least 5 times and in at least one chat"""
    return [x for x in sorted(d["seen"].values(), key=lambda x: -x["cost"]) if x["n"] >= 5][:n]


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace"); a = sys.argv[1:]
    if a[:1] == ["collect"]: t = time.time(); d = collect(int(a[1]) if len(a) > 1 else 45); print(f"{len(d['files'])} chats read, {d['left']} left for the next time, {len(d['seen'])} kinds of actions and faults, {time.time() - t:.0f} s")
    elif a[:1] == ["top"]:
        d = collect(5); all_ = sum(x["cost"] for x in d["seen"].values())
        for x in top(d, int(a[1]) if len(a) > 1 else 15): print(f"{x['cost'] / all_ * 100:5.1f}%  {x['n']:5} times  {x['key'][:130]}\n           e.g. {x['last'][-1][1][:150]}")
    else: print(__doc__)
