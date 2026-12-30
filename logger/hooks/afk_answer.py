"""PreToolUse hook for AskUserQuestion: while the person is away (places.away: no key, mouse, controller or message for 10 minutes, or a game is open)
the question is not shown; Claude is told to take the first option, log it, and go on. Only Claude's own questions: permission questions are answered in quiet/hooks/register.ts."""
import json, os, subprocess, sys
for s in (sys.stdin, sys.stdout): getattr(s, "reconfigure", lambda **k: None)(encoding="utf-8", errors="replace")      # Windows would read and write another alphabet
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from places import away


def main():
    try: data = json.load(sys.stdin)
    except Exception: return 0
    if data.get("tool_name") != "AskUserQuestion": return 0
    qs = (data.get("tool_input") or {}).get("questions") or []
    try:      # the card of Claude+ comes right after a message of the person, from a phone too: they are there
        with open(os.path.join(ROOT, "packs", "tree.json"), encoding="utf-8") as f: t = json.load(f)
        if qs and all(q.get("question") in {t["again"], *(x["ask"] for x in t["questions"].values())} for q in qs): return 0
    except (OSError, ValueError, KeyError, AttributeError): pass
    why = away()
    if not why: return 0          # they are here: ask as usual
    picks = "; ".join(f"{q.get('question','?')} -> {(q.get('options') or [{}])[0].get('label','?')}" for q in qs)
    try: subprocess.run([sys.executable, os.path.join(ROOT, "logger/logger.py"), "write", "AFK auto-answer", picks[:900], "--tags", "afk"], timeout=20, capture_output=True)
    except Exception: pass
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
        "permissionDecisionReason": f"The person is away ({why}): do not wait. Take the first option of each question "
                                    f"({picks}), say so in your next message, and continue. Decisions that need their own yes "
                                    f"(money, publishing, deleting) stay on hold: do the rest and list them for the person."}}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
