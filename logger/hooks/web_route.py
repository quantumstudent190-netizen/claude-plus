"""PreToolUse: a web page is read with the hidden browser Obscura (text only, a few seconds, with the sign-ins you gave it) instead of WebFetch and its helper.
Only where that browser is installed and on; a second try of the same page in WebFetch goes through, so a page that Obscura cannot open is never out of reach."""
import json, os, sys, tempfile, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pathlib import Path
B = Path(__file__).resolve().parent.parent / "browser"


def main():
    e = json.load(sys.stdin); i = e.get("tool_input") or {}
    if e.get("tool_name") in ("Agent", "Task") and i.get("subagent_type") != "web-fetch": import helper_advice; return helper_advice.main(e)
    if not (e.get("tool_name") == "WebFetch" or e.get("tool_name") in ("Agent", "Task") and i.get("subagent_type") == "web-fetch") or not (B / "on").exists() or not any(B.glob("obscura/**/obscura*")): return
    import hashlib; f = Path(tempfile.gettempdir()) / ("claude-plus-web-" + hashlib.sha256(json.dumps([e.get("session_id"), i.get("url") or i.get("prompt")]).encode()).hexdigest()[:24])
    try: again = time.time() - f.stat().st_mtime < 600
    except OSError: again = False
    if again: f.unlink(missing_ok=True); return
    f.write_text("")
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": "Read web pages with the hidden browser: mcp__obscura__browser_navigate, then browser_markdown (ToolSearch loads them); clicks and forms: the gunwale tools. It cannot open this page, or the tools are not there: call this again, then it goes through."}}))


if __name__ == "__main__": main()
