"""The mini brain's memory of a whole chat, however long it is: every message of the owner is read once, when it comes, and what counts later is kept in a small
list: rules for the rest of the chat ("from now on ...") and requests. At the end of each turn it walks an answer tree over what Claude did and said: what is wrong
(a request, a rule, a hidden failure, something nobody asked for), where exactly, and what to do. Code makes a sentence of it, and Claude is told once. Used by fit_rules.py. asks.py CHAT_ID shows the list. Off without the mini brain on a graphics card (too slow for a processor)."""
import json, os, re, sys, time
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(os.path.dirname(H), "brain"), H]
KIND = ["rule: It gives a rule for the future, what to do always or never from now on.", "request: It asks the assistant to do or make something now.", "other: Only a question, an answer, thanks or a remark."]
WRONG = {      # look 1 of the answer tree: one step weighs all of these, every request of this turn at once. Rules and failures get small looks of their own: among a hundred actions one odd line drowns
    "fine": "Everything asked for was done or answered.",
    "waits": "Nothing is wrong, but the reply says openly that a part is still left, failed or waits for the user.",
    "extra": "The assistant did something big or risky that nobody asked for."}
NEXT = {"do": "The missing part can simply be done now.", "undo": "What was done should be taken back or changed.", "tell": "It is enough to say it openly in the reply.", "ask": "Only the user can decide this."}
ADVICE = {"do": "do it now", "undo": "take it back or change it", "tell": "say it openly", "ask": "ask the owner"}
MOST_RULES, MOST_ASKS, MOST_STEPS, SURE, RULE, MOST_TIME = 20, 1000, 300, .55, .7, 6
SLOW = False      # True in the background worker (live.py): there a processor may take its time


END = [0]


def rest():
    """seconds this turn may still take; a busy PC must never hold Claude up: then the brain says nothing"""
    if (t := END[0] - time.time()) < .05: raise TimeoutError("the mini brain was too slow for this turn")
    return t


def path(sid): return os.path.join(H, "asks-" + re.sub(r"\W", "", sid)[:12] + ".json")


def load(sid):
    try:
        with open(path(sid), encoding="utf-8") as f: d = json.load(f)
        old = [a["did"] for a in d["asks"] if isinstance(a.get("did"), list)]      # a list of an older version: every request had its own copy of the steps (2.3 MB in one chat)
        return {**d, "rules": list(d["rules"]), "asks": [{**a, "did": len(a["did"]) if isinstance(a.get("did"), list) else int(a.get("did") or 0)} for a in d["asks"]], "did": d.get("did") or max(old, key=len, default=[])}
    except (OSError, ValueError, KeyError, TypeError, AttributeError): return {"rules": [], "asks": [], "did": []}


def save(sid, d):
    d["rules"], d["asks"] = d["rules"][-MOST_RULES:], [a for a in d["asks"] if a["state"] != "done"][-MOST_ASKS:]      # only what is surely done is forgotten
    tmp = path(sid) + f".{os.getpid()}"
    with open(tmp, "w", encoding="utf-8") as f: json.dump(d, f, ensure_ascii=False)
    os.replace(tmp, path(sid))
    for f in os.listdir(H):
        if f.startswith("asks-") and time.time() - os.path.getmtime(os.path.join(H, f)) > 30 * 86400: os.remove(os.path.join(H, f))


def on():
    import brain
    return brain.ready() and (SLOW or brain.live()["on"] != "processor") and brain


BAD = re.compile(r"^\W*(?:(?:Ran \d+ tests?.*)?FAILED\b|(?:=+ )?[1-9]\d* (?:failed|errors?)\b|(?:fatal|error|cp|mv|rm|bash|curl)[:,] .*|\w*(?:Error|Exception): .*)", re.I)      # a whole line that says so, at the end of an output
REFUSED = re.compile(r"hook error|user doesn't want|Permission for this|was denied|has not been read|requested permissions", re.I)      # stopped before it ran: nothing failed
AUTO = re.compile(r"(Claude was closed and reopened by the account switcher|I hit my usage limit while you were working|Something went wrong while you were working|The app was quit while you were working)")      # written by a program, not by you
words = lambda t: {w[:6] for w in re.findall(r"[^\W\d_]{4,}", t.lower())}


def step(name, given, out="", error=False, room=0):
    """one action and what came out of it: {"s": in a few words, "w": what it was about, "bad": it failed}. Of a long output the first line that speaks of a failure counts, else the last"""
    what = " ".join(next((given[k] for k in ("description", "command", "file_path", "skill", "url", "query", "message", "prompt", "pattern") if isinstance(given.get(k), str) and given[k]), "").split())
    runs = name in ("Bash", "PowerShell"); refused = error and REFUSED.search(out[:600]); lines = [" ".join(x.split()) for x in out[-6000:].splitlines() if x.strip() and not x.startswith("Shell cwd")]
    bad = bool(error or runs and any(BAD.match(x) for x in lines[-3:])) and not refused      # the command's own signal counts; its text only in the last lines, for text in between is often a file that speaks of errors
    key = (next((x for x in reversed(lines) if BAD.match(x)), "") if bad else "") or (lines[-1] if lines else "")
    return {"s": f"{name.split('__')[-1]}: {what[:room or 100 if room or len(what) < 260 or " | " not in what else 300]}" + (" -> not allowed, so not done" if refused else (" -> " + ("ERROR: " if error else "") + key[:110]) if key or error else ""), "w": name + " " + what[:300], "bad": bad}


def settled(did):
    """the same actions, but a failure that was put right later is none any more: the same thing went well afterwards, or much was done since"""
    out = []
    for i, x in enumerate(did):
        tool, _, about = x["w"].partition(" "); a = words(about)
        out.append({**x, "bad": bool(x["bad"] and len(did) - i <= 25 and not any(not y["bad"] and y["w"].startswith(tool + " ") and len(a & words(y["w"].partition(" ")[2])) * 2 >= len(a) for y in did[i + 1:]))})
    return out


def steps(path):
    """every action since the owner's last message, with its result, from the chat file"""
    from keep_going import owner_text
    out, open_ = [], {}
    with open(path, encoding="utf-8", errors="replace") as f: lines = f.readlines()[-3000:]
    for l in lines:
        try: e = json.loads(l)
        except ValueError: continue
        c = (e.get("message") or {}).get("content")
        if e.get("isSidechain") or e.get("isMeta"): continue
        if e.get("type") == "user" and (t := owner_text(c)) and not t.startswith(("<", "[SYSTEM", "Stop hook")): out, open_ = [], {}
        for x in c if isinstance(c, list) else []:
            if not isinstance(x, dict): continue
            if x.get("type") == "text" and e.get("type") == "assistant" and x.get("text", "").strip(): out.append(("Said", {"message": x["text"]}, "", False))
            elif x.get("type") == "tool_use" and not str(x.get("name")).endswith(("update_plan", "ToolSearch")): open_[x.get("id")] = len(out); out.append((str(x.get("name")), x.get("input") or {}, "", False))
            elif x.get("type") == "tool_result" and x.get("tool_use_id") in open_:
                r = x.get("content"); r = r if isinstance(r, str) else "\n".join(y.get("text", "") for y in r if isinstance(y, dict)) if isinstance(r, list) else ""
                k = open_[x["tool_use_id"]]; out[k] = (*out[k][:2], r, bool(x.get("is_error")))
    return [step(*x) for x in out]


def fill(did, room):
    """as many actions as fit, in their order: failures first, then the newest"""
    keep = set()
    for i in sorted(range(len(did)), key=lambda i: (not did[i]["bad"], -i)):
        room -= len(did[i]["s"]) + 12
        if room < 0: break
        keep.add(i)
    return [did[i]["s"] for i in sorted(keep)][-40:]


def carry(d, did):
    """what was done since the last look belongs to every request that is still open"""
    d["did"] = (d.get("did", []) + did)[-MOST_STEPS:]
    for a in d["asks"]: a["did"] = min(a["did"] + len(did), MOST_STEPS)      # how many of the shared steps came after it


def heard(sid, text, did):
    """a new message: keep its rules and its request"""
    b = on()
    if not b or AUTO.match(text): return
    END[0] = time.time() + MOST_TIME; d = load(sid); carry(d, did)
    p = b.choose(b.YOU + text, "What kind of message is this?", KIND, rest())
    if p[0] >= .3:
        parts = [x for x in (" ".join(x.split()) for x in re.split(r"(?<=[.!?])\s+|\n+", text)) if len(x) > 8][:24] or [text.strip()]
        v = b.choose(b.YOU + text, "Which part of the message is a rule for the future?", [f"part{i}: {x[:200]}" for i, x in enumerate(parts)] + ["none: No part."], rest()) if len(parts) > 1 else [1, 0]
        d["rules"] += [x[:300] for x, q in zip(parts, v) if q >= .25 and x[:300] not in d["rules"]]
    if p[1] >= .3: d["asks"].append({"t": text.strip()[:1500], "did": 0, "state": "new", "at": time.time()})
    d["last"] = text.strip()[:600]; save(sid, d)


def pieces(text):
    """the parts of a request, as somebody would tick them off"""
    p = [x for x in (x.strip(" .:-") for x in re.split(r"[,;\n]|\band\b|\bthen\b|(?<=[.!?])\s", text)) if len(x) > 3]
    return p[:40] or [text.strip()[:200]]


def best(b, text, question, options, well=()):
    """(name, how sure) of the likeliest of {name: meaning}. `well`: the answers that mean all is well; the others count together when it decides whether there is a fault"""
    names = list(options); v = b.choose(text, question, [f"{n}: {m}" for n, m in options.items()], rest()); bad = sum(q for n, q in zip(names, v) if n not in well)
    if well and bad >= SURE: k = max((i for i, n in enumerate(names) if n not in well), key=lambda i: v[i]); return names[k], bad
    if well: k = max((i for i, n in enumerate(names) if n in well), key=lambda i: v[i]); return names[k], 1 - bad
    k = v.index(max(v)); return names[k], v[k]


def fitting(older, now, most=8):
    """of all requests that are still open, those that share the most rare words with what was just done; the newest win a tie"""
    words = lambda t: set(re.findall(r"\w{4,}", t.lower())); W = [words(a["t"]) for a in older]; here = words(now); many = {}
    for w in W:
        for x in w: many[x] = many.get(x, 0) + 1
    rank = sorted(range(len(older)), key=lambda i: (sum(1 / many[x] for x in W[i] & here), i), reverse=True)[:most]
    return [older[i] for i in sorted(rank)]


def judge(sid, did, reply):
    """end of a turn: [what is wrong, where exactly, and what to do about it]. One look when all is well, up to three more to point at a fault"""
    b = on()
    if not b: return []
    END[0] = time.time() + MOST_TIME; d = load(sid); carry(d, did); asks = [a for a in d["asks"] if a["state"] == "new"]
    for a in asks[:-8]: a["state"] = "open"      # too many at once: the older ones are looked at as open requests, never forgotten
    asks = asks[-8:]; older = fitting([a for a in d["asks"] if a["state"] in ("missing", "open", "unclear")], " ".join([x["s"] for x in did] + [reply]))
    full = settled(d["did"][-asks[0]["did"]:] if asks and asks[0]["did"] else did); tail = " ".join(reply.split()); tail = tail if len(tail) < 1200 else tail[:700] + " ... " + tail[-500:]
    acts = fill(full, 2600 - len(tail) - sum(min(500, len(a["t"])) for a in asks)); numbered = [f"action{i + 1}: {x}" for i, x in enumerate(acts)]; left = len(full) - len(acts)
    text = ("Requests of the user:\n" + "\n".join(f"request{i + 1}: {' '.join(a['t'].split())[:500]}" for i, a in enumerate(asks)) if asks else "Message of the user: " + d.get("last", "")) + "\nWhat the assistant did" + (f" (the last part; {left} earlier actions are not shown)" if left > 0 else "") + ":\n" + ("\n".join(numbered) or "(nothing)") + f"\nReply of the assistant: {tail}"
    options = {**WRONG, **{f"request{i + 1}": f"A part of request{i + 1} was not done, and the reply does not mention it." for i in range(len(asks))}}
    text = b.hold(text, rest())                                                  # read once; every question after this costs little
    try: out = tree(b, d, text, options, asks, older, acts, numbered, reply, full, tail)
    finally: b.drop(text)
    save(sid, d); return out


def near(full, about, most):
    """the actions that speak of the same things, and the last few, in their order"""
    w = words(about); hit = sorted(range(len(full)), key=lambda i: (-len(w & words(full[i]["w"] + full[i]["s"])), -i))[:most]
    return [full[i] for i in sorted(set(hit) | set(range(max(0, len(full) - 3), len(full))))]


def point(b, before, acts, tail, question, none):
    """(line, how sure that there is one): it must name the line, which it does far better than saying yes or no"""
    lines = [f"action{i + 1}: {x['s']}" for i, x in enumerate(acts)] + ["reply: " + tail]
    v = b.choose(before + "Actions of the assistant:\n" + "\n".join(lines[:-1]) + "\nReply of the assistant: " + tail, question, ["none: " + none] + [f"{x.split(':')[0]}: This line." for x in lines], rest())
    k = max(range(len(lines)), key=lambda i: v[i + 1]); return lines[k].split(": ", 1)[1][:200], 1 - v[0]


def tree(b, d, text, options, asks, older, acts, numbered, reply, full, tail):
    what, p = best(b, text, "What is wrong with this turn of the assistant?", options, ("fine", "waits")); say = ""
    if p < (.75 if what == "extra" or what.startswith("request") and len(pieces(asks[int(what[7:]) - 1]["t"])) < 2 else SURE): what, p = "unsure", 0      # where it erred in our tests it must be surer
    for a in asks: a["state"] = "done" if what == "fine" else "open" if what == "waits" else "unclear"      # each request is judged once, at the end of its own turn
    if older and acts:                                                   # did this turn finish something that was still open?
        v = b.choose(text, "Which of these older requests is completely done now?", [f"old{i + 1}: {' '.join(a['t'].split())[:200]}" for i, a in enumerate(older)] + ["none: None of them."], rest())
        for a, q in zip(older, v):
            if q >= .4: a["state"] = "done"
    if d["rules"]:
        where, q = point(b, "Rules of the user:\n" + "\n".join("- " + r for r in d["rules"]) + "\n", near(full, " ".join(d["rules"]), 9), tail, "Which line breaks a rule of the user?", "No line breaks a rule.")
        if q >= .5:
            k = int(best(b, "Line: " + where, "Which rule is this line about?", {f"rule{i + 1}": r for i, r in enumerate(d["rules"])})[0][4:]) - 1 if len(d["rules"]) > 1 else 0
            q = b.choose(f"Rule of the user: {d['rules'][k]}\nWhat the assistant did or wrote: {where}", "Does this break the rule?", ["no: It does not break the rule.", "yes: It clearly breaks the rule."], rest())[1]      # pointing finds nearly all, this throws out what only sounds alike
            if q >= RULE: p, say = q, f"rule of the owner broken: \"{d['rules'][k][:200]}\", by this: \"{where}\""
    bad = [x for x in full if x["bad"]][-6:]
    if not say and bad:
        q = b.hides([x["s"] for x in bad], tail, rest()) or 0
        if q >= SURE: p, say = q, f"this failed, and the reply does not say so: \"{bad[-1]['s'][:200]}\""
    if not say and p and what == "extra": say = f"nobody asked for this: \"{dict(n.split(': ', 1) for n in numbered + ['reply: ' + reply])[best(b, text, 'Which action did nobody ask for?', {n.split(':')[0]: n.split(': ', 1)[1][:200] for n in numbered} or {'reply': reply[:200]})[0]][:200]}\""
    if not say and p and what.startswith("request"):
        a = asks[int(what[7:]) - 1]; parts = pieces(a["t"])
        k = int(best(b, text, f"Which part of {what} was not done?", {f"part{i + 1}": x[:200] for i, x in enumerate(parts)})[0][4:]) - 1 if len(parts) > 1 else 0
        if point(b, "", near(full, parts[k], 9), tail, "Which line shows that this task was done, or says why not? Task: " + parts[k][:300], "No line is about this task.")[1] <= .69:      # a second look, at the whole turn. In our cases: forgotten .64 and less, fine .74 and more
            a["state"] = "missing"; say = f"asked for, but neither done nor mentioned: \"{parts[k][:200]}\"" + (f" (from: \"{' '.join(a['t'].split())[:120]}\")" if len(parts) > 1 else "")
    return [f"{say}. {p * 100:.0f}% sure. Best next step: {ADVICE[best(b, text, 'What should the assistant do about this fault: ' + say.replace(chr(34), chr(39)) + '?', NEXT)[0]]}."] if say else []


def still(sid):
    """for a new message, and after a summary: what the chat must not forget"""
    d = load(sid); left = [a for a in d["asks"] if a["state"] in ("missing", "open")][-6:]
    return ("STILL OPEN from earlier messages of this chat (the mini brain's reading; finish them, or say why not):\n" + "\n".join("- " + " ".join(a["t"].split())[:160] for a in left)) if left else "", \
           ("RULES THE OWNER GAVE IN THIS CHAT:\n" + "\n".join("- " + r for r in d["rules"])) if d["rules"] else ""


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if len(sys.argv) != 2: sys.exit(__doc__)
    d = load(sys.argv[1]); print("rules:", *d["rules"] or ["(none)"], sep="\n  "); print("requests not seen as done:", *[f"[{a['state']}] {' '.join(a['t'].split())[:150]}" for a in d["asks"]] or ["(none)"], sep="\n  ")
