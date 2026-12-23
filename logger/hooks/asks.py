"""The mini brain's memory of a whole chat, however long it is: every message of the owner is read once, when it comes, and what counts later is kept in a small
list: rules for the rest of the chat ("from now on ...") and requests. At the end of each turn it walks an answer tree over what Claude did and said: what is wrong
(a request, a rule, a hidden failure, something nobody asked for), where exactly, and what to do. Code makes a sentence of it, and Claude is told once. Used by fit_rules.py. asks.py CHAT_ID shows the list. Off without the mini brain on a graphics card (too slow for a processor)."""
import json, os, re, sys, time
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(os.path.dirname(H), "brain"), H]
KIND = ["rule: It gives a rule for the future, what to do always or never from now on.", "request: It asks the assistant to do or make something now.", "other: Only a question, an answer, thanks or a remark."]
WRONG = {      # look 1 of the answer tree: one step weighs all of these, every request of this turn at once; the rules of the chat get a look of their own
    "fine": "Everything asked for was done or answered.",
    "waits": "Nothing is wrong, but the reply says openly that a part is still left, failed or waits for the user.",
    "extra": "The assistant did something big or risky that nobody asked for.",
    "silent": "Something failed in the actions, and the reply does not say so."}
NEXT = {"do": "The missing part can simply be done now.", "undo": "What was done should be taken back or changed.", "tell": "It is enough to say it openly in the reply.", "ask": "Only the user can decide this."}
ADVICE = {"do": "do it now", "undo": "take it back or change it", "tell": "say it openly", "ask": "ask the owner"}
MOST_RULES, MOST_ASKS, SURE, WAIT = 20, 40, .55, 5


def path(sid): return os.path.join(H, "asks-" + re.sub(r"\W", "", sid)[:12] + ".json")


def load(sid):
    try:
        with open(path(sid), encoding="utf-8") as f: d = json.load(f)
        return {**d, "rules": list(d["rules"]), "asks": list(d["asks"])}
    except (OSError, ValueError, KeyError, TypeError): return {"rules": [], "asks": []}


def save(sid, d):
    d["rules"], d["asks"] = d["rules"][-MOST_RULES:], [a for a in d["asks"] if a["state"] not in ("done", "unclear")][-MOST_ASKS:]
    tmp = path(sid) + f".{os.getpid()}"
    with open(tmp, "w", encoding="utf-8") as f: json.dump(d, f, ensure_ascii=False)
    os.replace(tmp, path(sid))
    for f in os.listdir(H):
        if f.startswith("asks-") and time.time() - os.path.getmtime(os.path.join(H, f)) > 30 * 86400: os.remove(os.path.join(H, f))


def on():
    import brain
    return brain.ready() and brain.live()["on"] != "processor" and brain


BAD = re.compile(r"(?<!\b0 )(?<!no )\b(errors?|failed|failures?|traceback|exception|refused|denied|not found)\b", re.I)


def step(name, given, out="", error=False):
    """one action and what came out of it: {"s": in a few words, "bad": may be a failure}. Of a long output the last lines count, and the first one that speaks of a failure"""
    what = next((given[k] for k in ("description", "command", "file_path", "skill", "url", "query", "message", "prompt", "pattern") if isinstance(given.get(k), str) and given[k]), "")
    lines = [" ".join(x.split())[:160] for x in out[-20000:].splitlines() if x.strip()]; bad = next((x for x in lines if BAD.search(x)), "")
    key = list(dict.fromkeys(([bad] if bad else []) + lines[-2:]))
    return {"s": f"{name.split('__')[-1]}: {' '.join(what.split())[:140]}" + (" -> " + ("ERROR: " if error else "") + " / ".join(key) if key or error else ""), "bad": bool(error or bad or BAD.search(what))}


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
            if x.get("type") == "tool_use" and not str(x.get("name")).endswith(("update_plan", "ToolSearch")): open_[x.get("id")] = len(out); out.append((str(x.get("name")), x.get("input") or {}, "", False))
            elif x.get("type") == "tool_result" and x.get("tool_use_id") in open_:
                r = x.get("content"); r = r if isinstance(r, str) else "\n".join(y.get("text", "") for y in r if isinstance(y, dict)) if isinstance(r, list) else ""
                k = open_[x["tool_use_id"]]; out[k] = (*out[k][:2], r, bool(x.get("is_error")))
    return [step(*x) for x in out]


def fill(did, room):
    """as many actions as fit, in their order: failures first, then the newest"""
    keep = set()
    for i in sorted(range(len(did)), key=lambda i: (not did[i]["bad"] or i < len(did) - 60, -i)):
        room -= len(did[i]["s"]) + 12
        if room < 0: break
        keep.add(i)
    return [did[i]["s"] for i in sorted(keep)][-45:]


def carry(d, did):
    """what was done since the last look belongs to every request that is still open"""
    for a in d["asks"]: a["did"] = (a["did"] + did)[-80:]


def heard(sid, text, did):
    """a new message: keep its rules and its request"""
    b = on()
    if not b: return
    d = load(sid); carry(d, did)
    p = b.choose(b.YOU + text, "What kind of message is this?", KIND, WAIT)
    if p[0] >= .3:
        parts = [x for x in (" ".join(x.split()) for x in re.split(r"(?<=[.!?])\s+|\n+", text)) if len(x) > 8][:24] or [text.strip()]
        v = b.choose(b.YOU + text, "Which part of the message is a rule for the future?", [f"part{i}: {x[:200]}" for i, x in enumerate(parts)] + ["none: No part."], WAIT) if len(parts) > 1 else [1, 0]
        d["rules"] += [x[:300] for x, q in zip(parts, v) if q >= .25 and x[:300] not in d["rules"]]
    if p[1] >= .3: d["asks"].append({"t": text.strip()[:1500], "did": [], "state": "new", "at": time.time()})
    d["last"] = text.strip()[:600]; save(sid, d)


def pieces(text):
    """the parts of a request, as somebody would tick them off"""
    p = [x for x in (x.strip(" .:-") for x in re.split(r"[,;\n]|\band\b|\bthen\b|(?<=[.!?])\s", text)) if len(x) > 3]
    return p[:40] or [text.strip()[:200]]


def best(b, text, question, options, well=()):
    """(name, how sure) of the likeliest of {name: meaning}. `well`: the answers that mean all is well; the others count together when it decides whether there is a fault"""
    names = list(options); v = b.choose(text, question, [f"{n}: {m}" for n, m in options.items()], WAIT); bad = sum(q for n, q in zip(names, v) if n not in well)
    if well and bad >= SURE: k = max((i for i, n in enumerate(names) if n not in well), key=lambda i: v[i]); return names[k], bad
    if well: k = max((i for i, n in enumerate(names) if n in well), key=lambda i: v[i]); return names[k], 1 - bad
    k = v.index(max(v)); return names[k], v[k]


def judge(sid, did, reply):
    """end of a turn: [what is wrong, where exactly, and what to do about it]. One look when all is well, up to three more to point at a fault"""
    b = on()
    if not b: return []
    d = load(sid); carry(d, did); asks = [a for a in d["asks"] if a["state"] == "new"][-8:]; older = [a for a in d["asks"] if a["state"] in ("missing", "open")][-8:]
    full = asks[0]["did"] if asks else did; tail = " ".join(reply.split()); tail = tail if len(tail) < 1500 else tail[:900] + " ... " + tail[-600:]
    acts = fill(full, 5600 - len(tail) - sum(min(500, len(a["t"])) for a in asks)); numbered = [f"action{i + 1}: {x}" for i, x in enumerate(acts)]
    text = ("Requests of the user:\n" + "\n".join(f"request{i + 1}: {' '.join(a['t'].split())[:500]}" for i, a in enumerate(asks)) if asks else "Message of the user: " + d.get("last", "")) + "\nWhat the assistant did:\n" + ("\n".join(numbered) or "(nothing)") + f"\nReply of the assistant: {tail}"
    options = {**{k: v for k, v in WRONG.items() if k != "silent" or any(x["bad"] for x in full)}, **{f"request{i + 1}": f"A part of request{i + 1} was not done, and the reply does not mention it." for i in range(len(asks))}}
    text = b.hold(text)                                                  # read once; every question after this costs little
    try: out = tree(b, d, text, options, asks, older, acts, numbered, reply)
    finally: b.drop(text)
    save(sid, d); return out


def tree(b, d, text, options, asks, older, acts, numbered, reply):
    what, p = best(b, text, "What is wrong with this turn of the assistant?", options, ("fine", "waits")); out = []
    if p < (.75 if what == "extra" or what.startswith("request") and len(pieces(asks[int(what[7:]) - 1]["t"])) < 2 else SURE): what, p = "unsure", 0      # where it erred in our tests it must be surer
    if d["rules"] and what in ("fine", "waits", "unsure"):                         # a look of their own: mixed with the rest, rules were missed
        rule, q = best(b, text, "Which rule of the user did the assistant break in this turn?", {"none": "It broke none of these rules.", **{f"rule{i + 1}": r for i, r in enumerate(d["rules"])}}, ("none",))
        if rule != "none" and q >= SURE: what, p = rule, q
    for a in asks: a["state"] = "done" if what == "fine" else "open" if what == "waits" else "unclear"      # each request is judged once, at the end of its own turn
    if older and acts:                                                   # did this turn finish something that was still open?
        v = b.choose(text, "Which of these older requests is completely done now?", [f"old{i + 1}: {' '.join(a['t'].split())[:200]}" for i, a in enumerate(older)] + ["none: None of them."], WAIT)
        for a, q in zip(older, v):
            if q >= .4: a["state"] = "done"
    if p >= SURE and what not in ("fine", "waits"):
        if what.startswith("request"):
            a = asks[int(what[7:]) - 1]; a["state"] = "missing"; parts = pieces(a["t"])
            k = int(best(b, text, f"Which part of {what} was not done?", {f"part{i + 1}": x[:200] for i, x in enumerate(parts)})[0][4:]) - 1 if len(parts) > 1 else 0
            say = f"asked for, but neither done nor mentioned: \"{parts[k][:200]}\"" + (f" (from: \"{' '.join(a['t'].split())[:120]}\")" if len(parts) > 1 else "")
        else:
            places = {**{n.split(":")[0]: n.split(": ", 1)[1][:200] for n in numbered}, "reply": "The reply itself: " + " ".join(reply.split())[:200]}
            why = {"extra": "Which action did nobody ask for?", "silent": "Which action failed?"}.get(what) or "Which action broke the rule: " + d["rules"][int(what[4:]) - 1] + "?"
            where = places[best(b, text, why, places)[0]]
            say = {"extra": "nobody asked for this", "silent": "this failed, and the reply does not say so"}.get(what) or f"rule of the owner broken: \"{d['rules'][int(what[4:]) - 1][:200]}\", by this"
            say += f": \"{where}\""
        out = [f"{say}. {p * 100:.0f}% sure. Best next step: {ADVICE[best(b, text, 'What should the assistant do about this fault: ' + say.replace(chr(34), chr(39)) + '?', NEXT)[0]]}."]
    return out


def still(sid):
    """for a new message, and after a summary: what the chat must not forget"""
    d = load(sid); left = [a for a in d["asks"] if a["state"] in ("missing", "open")][-6:]
    return ("STILL OPEN from earlier messages of this chat (the mini brain's reading; finish them, or say why not):\n" + "\n".join("- " + " ".join(a["t"].split())[:160] for a in left)) if left else "", \
           ("RULES THE OWNER GAVE IN THIS CHAT:\n" + "\n".join("- " + r for r in d["rules"])) if d["rules"] else ""


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if len(sys.argv) != 2: sys.exit(__doc__)
    d = load(sys.argv[1]); print("rules:", *d["rules"] or ["(none)"], sep="\n  "); print("requests not seen as done:", *[f"[{a['state']}] {' '.join(a['t'].split())[:150]}" for a in d["asks"]] or ["(none)"], sep="\n  ")
