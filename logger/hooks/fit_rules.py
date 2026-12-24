"""Only the rules that fit. The mini brain reads each message (and each helper's brief) against the questions in brain/rules.json; Claude or the helper
sees just the fitting rules, and at the end code checks that the tool a rule names was really used (asked once). It also keeps the chat's own rules and requests
(asks.py). Does nothing without the mini brain.
rules.json: [{"when": yes/no question about the message, "say": the rule, "need": pattern of a tool call that proves it was followed (may be left out)}]"""
import json, os, re, sys
H = os.path.dirname(os.path.abspath(__file__)); C = os.path.dirname(H)
sys.path[:0] = [os.path.join(C, "brain"), H]
import asks
ACTS = re.compile(r"^(Bash|PowerShell|Edit|Write|NotebookEdit|Agent|mcp__)")


def rules():
    try:
        with open(os.path.join(C, "brain", "rules.json"), encoding="utf-8") as f: return [r for r in json.load(f) if r.get("when") and r.get("say")]
    except (OSError, ValueError): return []


def fitting(text):
    import brain
    all_ = rules()[:25]
    return [all_[i] for i in brain.fits(text, [r["when"] for r in all_])]


def keep(sid, kind): return os.path.join(H, f"fit-{kind}-" + re.sub(r"\W", "", sid)[:12])


def calls(path):
    """the tool calls since the owner's last message, as text"""
    from keep_going import owner_text
    out = []
    with open(path, encoding="utf-8", errors="replace") as f: lines = f.readlines()[-3000:]
    for l in lines:
        try: e = json.loads(l)
        except ValueError: continue
        c = (e.get("message") or {}).get("content")
        if e.get("type") == "user" and not e.get("isMeta") and (t := owner_text(c)) and not t.startswith(("<", "[SYSTEM", "Stop hook")): out = []
        elif e.get("type") == "assistant": out += [x.get("name", "") + " " + json.dumps(x.get("input") or {}) for x in c if isinstance(x, dict) and x.get("type") == "tool_use"] if isinstance(c, list) else []
    return out


def main():
    ev = json.load(sys.stdin); sid, what = str(ev.get("session_id", "")), ev.get("hook_event_name")
    if what == "UserPromptSubmit":
        from keep_going import owner_text
        text = owner_text(str(ev.get("prompt", "")))
        if text.startswith(("<", "[SYSTEM")): return
        left, _ = asks.still(sid)
        if left: print(left)
        import live
        if late := live.found(sid): print(late)
        import brain
        slow = brain.ready() and brain.live()["on"] == "processor"
        try: slow or asks.heard(sid, text, asks.steps(ev.get("transcript_path") or ""))
        except (OSError, ValueError, KeyError): pass                      # the brain is busy: this message is not remembered, nothing else is lost
        if slow: live.later(ev, heard=text)
        fit = fitting(text)
        with open(keep(sid, "main"), "w", encoding="utf-8") as f: json.dump(fit, f)
        if fit: print("RULES THAT FIT THIS MESSAGE (follow each one):\n" + "\n".join("- " + r["say"] for r in fit))
    elif what == "PreToolUse" and ev.get("tool_name") == "Agent":
        i = ev.get("tool_input") or {}; fit = fitting(f"{i.get('description', '')}. {i.get('prompt', '')}"[:3000])
        with open(keep(sid, "helper"), "w", encoding="utf-8") as f: json.dump(fit, f)
    elif what == "SubagentStart":
        try:
            with open(keep(sid, "helper"), encoding="utf-8") as f: fit = json.load(f)
        except (OSError, ValueError): return
        if fit: print(json.dumps({"hookSpecificOutput": {"hookEventName": "SubagentStart", "additionalContext": "RULES THAT FIT YOUR JOB (follow each one):\n" + "\n".join("- " + r["say"] for r in fit)}}))
    elif what == "Stop" and not ev.get("stop_hook_active"):
        import live, primed
        if primed.on(): return                                            # everybody saves and stops now
        did = calls(ev.get("transcript_path") or ""); left, n = live.unmet(sid, ev.get("transcript_path") or ""); left = left if n >= 3 else []      # fewer: an answer or a tiny thing, nothing to prove
        import brain
        if any(ACTS.match(c) for c in did) and brain.ready() and brain.live()["on"] == "processor": live.later(ev, reply=str(ev.get("last_assistant_message") or ""))      # judged afterwards; told with the next message
        if ev.get("last_assistant_message"): live.later(ev, said=str(ev["last_assistant_message"])[-4000:])
        try: seen = asks.judge(sid, asks.steps(ev.get("transcript_path") or ""), str(ev.get("last_assistant_message") or "")) if any(ACTS.match(c) for c in did) else []
        except (OSError, ValueError, KeyError): seen = []
        say = ("These rules fit the owner's message, but no tool call shows that you followed them:\n" + "\n".join("- " + x for x in left) + "\nFollow them now, or say in one line why one does not fit here.\n" if left else "") \
            + ("The mini brain read this turn (it can be wrong; check it):\n" + "\n".join("- " + x for x in seen) + "\nDo it now, or say in one line why it is fine." if seen else "")
        if say: print(json.dumps({"decision": "block", "reason": say.strip()}))


if __name__ == "__main__":
    try: main()
    except Exception:                                                     # a helper of the rules, never a wall; the reason is kept in fit_rules.err
        import traceback
        with open(os.path.join(H, "fit_rules.err"), "w", encoding="utf-8") as f: f.write(traceback.format_exc())
