"""PreToolUse hook for AskUserQuestion: when the owner has been away (no keyboard/mouse input for AFK_MIN minutes),
the question is not shown; Claude is told to take the first option, log it, and go on. Only
Claude's own questions: permission prompts are never touched."""
import json, os, subprocess, sys
for s in (sys.stdin, sys.stdout): getattr(s, "reconfigure", lambda **k: None)(encoding="utf-8", errors="replace")      # Windows would read and write another alphabet
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

AFK_MIN = 10


sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from places import idle_minutes


def main():
    try: data = json.load(sys.stdin)
    except Exception: return 0
    if data.get("tool_name") != "AskUserQuestion": return 0
    qs = (data.get("tool_input") or {}).get("questions") or []
    try:      # the card of Claude+ comes right after a message of the person, from a phone too: they are there
        with open(os.path.join(ROOT, "packs", "tree.json"), encoding="utf-8") as f: t = json.load(f)
        if qs and all(q.get("question") in {t["again"], *(x["ask"] for x in t["questions"].values())} for q in qs): return 0
    except (OSError, ValueError, KeyError, AttributeError): pass
    m = idle_minutes()
    if m < AFK_MIN: return 0          # owner is here: ask as usual
    picks = "; ".join(f"{q.get('question','?')} -> {(q.get('options') or [{}])[0].get('label','?')}" for q in qs)
    try: subprocess.run([sys.executable, os.path.join(ROOT, "logger/logger.py"), "write", "AFK auto-answer", picks[:900], "--tags", "afk"], timeout=20, capture_output=True)
    except Exception: pass
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
        "permissionDecisionReason": f"Owner is away ({m:.0f} min idle): do not wait. Take the first option of each question "
                                    f"({picks}), say so in your next message, and continue. Decisions that need the owner's own yes "
                                    f"(money, publishing, deleting) stay on hold: do the rest and list them for the owner."}}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
