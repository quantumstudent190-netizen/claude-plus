"""With each message: what is still open from earlier ones (asks.py) and what the mini brain found meanwhile (live.py). At the end of a turn: is a request
undone or a rule broken? Rules come only from your own files and your own words; live.py reads them. Does nothing without the mini brain."""
import json, os, re, sys
H = os.path.dirname(os.path.abspath(__file__)); C = os.path.dirname(H)
sys.path[:0] = [os.path.join(C, "brain"), H]
import asks
ACTS = re.compile(r"^(Bash|PowerShell|Edit|Write|NotebookEdit|Agent|mcp__)")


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
    elif what == "Stop" and not ev.get("stop_hook_active"):
        import live, primed
        if primed.on(): return                                            # everybody saves and stops now
        did = calls(ev.get("transcript_path") or "")
        import brain
        if any(ACTS.match(c) for c in did) and brain.ready() and brain.live()["on"] == "processor": live.later(ev, reply=str(ev.get("last_assistant_message") or ""))      # judged afterwards; told with the next message
        if ev.get("last_assistant_message"): live.later(ev, said=str(ev["last_assistant_message"])[-4000:])
        try: seen = asks.judge(sid, asks.steps(ev.get("transcript_path") or ""), str(ev.get("last_assistant_message") or "")) if any(ACTS.match(c) for c in did) else []
        except (OSError, ValueError, KeyError): seen = []
        if seen: print(json.dumps({"decision": "block", "reason": "The mini brain read this turn (it can be wrong; check it):\n" + "\n".join("- " + x for x in seen) + "\nDo it now, or say in one line why it is fine."}))


if __name__ == "__main__":
    try: main()
    except Exception:                                                     # a helper of the rules, never a wall; the reason is kept in fit_rules.err
        import traceback
        with open(os.path.join(H, "fit_rules.err"), "w", encoding="utf-8") as f: f.write(traceback.format_exc())
