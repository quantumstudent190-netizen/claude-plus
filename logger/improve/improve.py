"""Claude+ gets better at your work over time. Part 1, the collector: reads your chat files (only what is new, no Claude usage) and finds what keeps coming back:
the same kind of command, the same fault, the same file read again, with what it really cost.
improve.py collect [SECONDS]   read what is new
improve.py top [N]             the most expensive repeats, with examples
Part 2, the improvements: one at a time, each in the cheapest form that works (leave something out, a check, a script, a rule, a skill, a cheaper helper).
improve.py next                                the most expensive repeat nobody has worked on yet, what the self-check found, and what was learned before
improve.py begin KEY "WHAT" FILE [FILE ...]    notes what it costs now and keeps a copy of these files, BEFORE they are changed
improve.py keep ID "COMMAND"                   the proof: a command that runs it on past cases; only if it succeeds does the improvement count
improve.py review                              did it really become cheaper? helps: kept; does not: everything is put back, and the lesson is noted
improve.py review look                         the same, but only says it: nothing is changed
improve.py undo ID | list
Never touched, by code: permissions and settings, hooks that guard, logs, sign-ins, and lines marked PERMANENT."""
import fnmatch, glob, hashlib, json, os, re, shutil, subprocess, sys, time
H = os.path.dirname(os.path.abspath(__file__)); STORE = os.path.join(H, "seen.json"); CHATS = os.path.expanduser("~/.claude/projects/*/*.jsonl")
DAYS, WEEK, MOST, CHARS = 30, 7, 4000, 3.6                       # how long a repeat counts, how many are kept, characters in one token (rough)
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


NOW = [""]                                              # the hour of the step that is being read


def add(seen, key, cost, where, what, new=1):
    """new=0: more cost of a step that was counted already"""
    d = seen.setdefault(hashlib.sha256(key.encode()).hexdigest()[:12], {"key": key, "n": 0, "cost": 0, "days": {}, "last": []}); t = d["days"].setdefault(NOW[0], [0, 0])
    d["n"] += new; d["cost"] += cost; t[0] += new; t[1] = round(t[1] + cost)
    if new: d["last"] = (d["last"] + [[where, " ".join(what.split())[:300]]])[-6:]


def read(path, at, seen):
    """one chat file from byte `at`: every action with its real size, and how many steps its result was carried along until the next summary"""
    waiting, steps, name = {}, 0, os.path.basename(path)[:8]; carried = []

    def close():
        for key, start, size, what, n in carried: add(seen, key, size * AGAIN * (steps - start), f"{name}:{n}", what, 0)
        carried.clear()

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
            NOW[0] = str(e.get("timestamp", ""))[:13]
            for x in (e.get("message") or {}).get("content") or []:
                if not isinstance(x, dict): continue
                if x.get("type") == "tool_use":
                    steps += 1; add(seen, "ALL", 0, "", ""); given = x.get("input") or {}; key = shape(x["name"], given); text = json.dumps(given, ensure_ascii=False); waiting[x.get("id")] = (key, str(given.get("description") or "") + " | " + str(given.get("command") or given.get("file_path") or text), at)
                    if key: add(seen, key, len(text) / CHARS * OUT, f"{name}:{at}", waiting[x["id"]][1])
                elif x.get("type") == "tool_result" and x.get("tool_use_id") in waiting:
                    key, what, n = waiting.pop(x["tool_use_id"]); r = x.get("content"); r = r if isinstance(r, str) else "\n".join(y.get("text", "") if y.get("type") != "image" else "I" * 5400 for y in r if isinstance(y, dict)) if isinstance(r, list) else ""; size = len(r) / CHARS
                    if key: add(seen, key, size * WRITE, f"{name}:{n}", what, 0); carried.append((key, steps, size, what, n))
                    if x.get("is_error"): add(seen, fault(r), (size * WRITE + len(what) / CHARS * OUT), f"{name}:{n}", what + " => " + r[:160])
    close(); return at


def collect(most=45):
    """reads for at most so many seconds, the newest chats first; the rest comes next time"""
    try:
        with open(STORE, encoding="utf-8") as f: d = json.load(f)
    except (OSError, ValueError): d = {"files": {}, "seen": {}}
    end, saved = time.time() + most, time.time(); d["left"] = 0

    def save():
        d["seen"] = dict(sorted(d["seen"].items(), key=lambda x: (x[1]["key"] != "ALL", -x[1]["cost"]))[:MOST])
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
    """what keeps coming back NOW, the most expensive first: only the last week counts, so finished projects drop out"""
    since, out = time.strftime("%Y-%m-%dT%H", time.gmtime(time.time() - WEEK * 86400)), []
    for x in d["seen"].values():
        new = [v for h, v in x["days"].items() if h >= since]; k, c = sum(v[0] for v in new), sum(v[1] for v in new)
        if k >= 5 and x["key"] != "ALL": out.append({**x, "n": k, "cost": c})
    return sorted(out, key=lambda x: -x["cost"])[:n]


LEDGER, KEPT = os.path.join(H, "ledger.json"), os.path.join(H, "undo")
GUARDS = re.compile(r"logger_guard|goal_gate|account_silent|web_route|log_calls|permission|settings(\.local)?\.json|\.claude\.json|credential|token|secret|PERMANENT\.md|\.db\b|watchdog|ledger\.json|improve\.py", re.I)
ENOUGH, FEW = 1500, 300                                 # steps after which an improvement that changed nothing is taken back; steps before anything is said


def ledger():
    try:
        with open(LEDGER, encoding="utf-8") as f: return json.load(f)
    except (OSError, ValueError): return []


def write(l):
    with open(LEDGER + ".new", "w", encoding="utf-8") as f: json.dump(l, f, ensure_ascii=False, indent=1)
    os.replace(LEDGER + ".new", LEDGER)


def rate(d, key, since="", until="~"):
    """(cost per step, steps) between two hours. A key with * stands for all that fit it"""
    def total(fits, k): return sum(v[k] for x in d["seen"].values() if fits(x["key"]) for h, v in x["days"].items() if since <= h < until)
    all_ = total(lambda n: n == "ALL", 0); return (total(lambda n: n != "ALL" and (n == key or "*" in key and fnmatch.fnmatchcase(n, key)), 1) / all_ if all_ else 0), all_


def permanent(text): return [l for l in text.splitlines() if "PERMANENT" in l]


def begin(d, key, what, files):
    r, n = rate(d, key, time.strftime("%Y-%m-%dT%H", time.gmtime(time.time() - WEEK * 86400)))
    if not r: sys.exit("No such repeat: use the exact key from `next` or `top`.")
    files = [os.path.abspath(os.path.expanduser(f)) for f in files]
    if bad := [f for f in files if GUARDS.search(f)]: sys.exit("Never by itself: " + ", ".join(bad) + ". Tell the owner what you would change there.")
    l = ledger(); i = max([x["id"] for x in l], default=0) + 1; os.makedirs(os.path.join(KEPT, str(i)))
    for k, f in enumerate(files):
        if os.path.isfile(f): shutil.copy2(f, os.path.join(KEPT, str(i), str(k)))
    l.append({"id": i, "key": key, "what": what, "files": files, "before": round(r, 2), "steps": n, "state": "begun", "at": time.strftime("%Y-%m-%dT%H", time.gmtime())}); write(l)
    return f"{i}: costs {r:.1f} for each step now. Change the files, then: improve.py keep {i} \"COMMAND that runs it on past cases\""


def undo(x, why):
    """takes out this one change. What was edited in these files later stays; where the two cannot be told apart, nothing is touched. True when it is out"""
    d, todo = os.path.join(KEPT, str(x["id"])), []; os.makedirs(d, exist_ok=True)
    for k, f in enumerate(x["files"]):
        old, tried = os.path.join(d, str(k)), os.path.join(d, f"tried-{k}"); now = read_(f)
        was = read_(old)                                                                        # None: a file it made, which is put aside, not deleted
        if x["state"] == "begun" or now == was or now is not None and now == read_(tried): todo.append((k, f, now, was)); continue
        r = None
        if now is not None and was is not None and os.path.isfile(tried):
            try: r = subprocess.run(["git", "merge-file", "-p", f, tried, old], capture_output=True, timeout=30)
            except (OSError, subprocess.SubprocessError): pass
        if r is None or r.returncode:
            x.update(state="by hand", lesson=f"{why}; {os.path.basename(f)} was edited later, so nothing was put back by itself. The copies from before are in {d}"); return False
        todo.append((k, f, now, r.stdout))
    for k, f, now, was in todo:
        if now is not None:
            with open(os.path.join(d, f"made-{k}"), "wb") as h: h.write(now)
        if was is None: now is None or os.remove(f); continue
        with open(f + ".undo", "wb") as h: h.write(was)
        os.replace(f + ".undo", f)
    x.update(state="taken back", lesson=why); return True


def read_(f):
    if not os.path.isfile(f): return None
    with open(f, "rb") as h: return h.read()


def same(x, k, f):
    old = os.path.join(KEPT, str(x["id"]), str(k)); a, b = os.path.isfile(old), os.path.isfile(f)
    return a == b and (not a or open(old, "rb").read() == open(f, "rb").read())


def keep(x, command):
    if all(same(x, k, f) for k, f in enumerate(x["files"])): return "None of its files was changed, so there is nothing to try out."
    for k, f in enumerate(x["files"]):
        old = os.path.join(KEPT, str(x["id"]), str(k))
        if os.path.isfile(old) and permanent(open(old, encoding="utf-8", errors="replace").read()) != (permanent(open(f, encoding="utf-8", errors="replace").read()) if os.path.isfile(f) else []): undo(x, "it changed a line marked PERMANENT"); return "Taken back: a line marked PERMANENT was changed."
    r = subprocess.run(command, shell=True, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
    if r.returncode: return "The proof failed, so it does not count yet:\n" + (r.stdout + r.stderr)[-600:]
    for k, f in enumerate(x["files"]):
        if os.path.isfile(f): shutil.copy2(f, os.path.join(KEPT, str(x["id"]), f"tried-{k}"))      # so that undo can tell this change from later ones
    x.update(state="on trial", proof=command, since=time.strftime("%Y-%m-%dT%H", time.gmtime())); return f"On trial. Say to the owner in one line: Learned: {x['what']}"


def review(d, look=False):
    """look: only says what it would do; no file and no list is changed (for schedules, which only report)"""
    l, out = ledger(), []
    for x in l:
        if x["state"] != "on trial": continue
        r, n = rate(d, x["key"], x["since"]); less = 1 - r / x["before"] if x["before"] else 0
        if n < FEW: out.append(f"{x['id']}: too early ({n} steps): {x['what']}"); continue
        x["after"], x["steps after"] = round(r, 2), n
        if less >= .3: x.update(state="helps", lesson=f"cost of a step {x['before']} -> {r:.1f}"); out.append(f"{x['id']}: helps, {less * 100:.0f}% cheaper: {x['what']}")
        elif n >= ENOUGH and look: out.append(f"{x['id']}: changed nothing after {n} steps (cost of a step {x['before']} -> {r:.1f}); `improve.py review` takes it back: {x['what']}")
        elif n >= ENOUGH: ok = undo(x, f"changed nothing: cost of a step {x['before']} -> {r:.1f}"); out.append(f"{x['id']}: " + ("taken back, it changed nothing: " if ok else "it changed nothing, but its files were edited later, so nothing was put back. Take it out by hand: ") + x["what"])
        else: out.append(f"{x['id']}: {less * 100:.0f}% cheaper so far ({n} steps): {x['what']}")
    if not look: write(l)
    return out


def found(days=7):
    """what the daily self-check told the chats in the last days (issues.py keeps it), newest first"""
    try: told = json.load(open(os.path.join(H, "issues.json"), encoding="utf-8"))["told"]
    except (OSError, ValueError, KeyError): return ""
    fresh = {time.strftime("%m-%d", time.localtime(time.time() - k * 86400)) for k in range(days)}; l = [x for x in told if x[:5] in fresh][::-1][:8]
    return "\nFound by the self-check (check first whether it is cured; a real fault that comes back goes before a cost):\n" + "\n".join("- " + x for x in l) if l else ""


def next_(d):
    l = ledger(); done = {x["key"] for x in l}; all_ = sum(x["cost"] for x in top(d, MOST)) or 1
    x = next((x for x in top(d, 200) if x["key"] not in done and not GUARDS.search(x["key"])), None)
    if not x: return "Nothing new that is worth it." + found()
    return f"KEY {x['key']}\n{x['n']} times, {x['cost'] / all_ * 100:.1f}% of the cost of all steps. The last cases:\n" + "\n".join(f"- {w}: {t[:220]}" for w, t in x["last"]) \
        + "\nFirst ask what all these cases have in common, not only the ones shown. Then the cheapest cure that works: leave it out, a check by code, a script, a rule, a skill, a cheaper helper." + ("\nLearned before:\n" + "\n".join(f"- {y['what'][:120]}: {y.get('lesson', y['state'])}" for y in l[-8:]) if l else "") + found()


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace"); a = sys.argv[1:]
    if a[:1] == ["collect"]: t = time.time(); d = collect(int(a[1]) if len(a) > 1 else 45); print(f"{len(d['files'])} chats read, {d['left']} left for the next time, {len(d['seen'])} kinds of actions and faults, {time.time() - t:.0f} s")
    elif a[:1] == ["top"]:
        d = collect(5); all_ = sum(x["cost"] for x in top(d, MOST)) or 1
        for x in top(d, int(a[1]) if len(a) > 1 else 15): print(f"{x['cost'] / all_ * 100:5.1f}%  {x['n']:5} times  {x['key'][:130]}\n           e.g. {x['last'][-1][1][:150]}")
    elif a == ["next"]: print(next_(collect(5)))
    elif a[:1] == ["begin"] and len(a) > 3: print(begin(collect(5), a[1], a[2], a[3:]))
    elif a in (["review"], ["review", "look"]): print(*review(collect(5), a[-1] == "look") or ["nothing on trial"], sep="\n")
    elif a == ["list"]: print(*[f"{x['id']}: {x['state']}: {x['what']} ({x['before']} -> {x.get('after', '?')} for each step)" for x in ledger()] or ["nothing yet"], sep="\n")
    elif a[:1] in (["undo"], ["keep"]) and len(a) == (2 if a[0] == "undo" else 3) and a[1].isdigit():
        l = ledger(); x = next((x for x in l if x["id"] == int(a[1])), None) or sys.exit("No improvement with this number.")
        out = x["state"] == "taken back" or a[0] == "undo" and undo(x, "the owner or Claude took it back")
        print(keep(x, a[2]) if a[0] == "keep" else "This change is out; later edits stayed." if out else "Nothing was touched. " + x["lesson"]); write(l)
    else: print(__doc__)
