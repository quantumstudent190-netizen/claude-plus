"""SessionStart with asyncRewake: a chat that opens in the app and has a note waiting starts working by itself, where you can see it.
The account switcher writes the note (switch.py wake) and opens the chat with claude://resume. Exit code 2 wakes Claude with the text of the note."""
import json, os, re, sys, time
DIR = os.path.join(os.environ.get("CLAUDE_SWITCH_HOME") or os.path.join(os.path.expanduser("~"), ".claude", "claude-switch"), "wake")


def main():
    sid = re.sub(r"[^\w-]", "", str(json.load(sys.stdin).get("session_id") or "")); note = os.path.join(DIR, sid + ".txt")
    if not sid or os.environ.get("CLAUDE_CODE_ENTRYPOINT") == "sdk-cli": return
    mine = f"{note}.{os.getpid()}"
    try: os.replace(note, mine)                                           # of two that open at once, one gets it
    except OSError: return
    old = time.time() - os.path.getmtime(mine) > 86400
    with open(mine, encoding="utf-8") as f: text = f.read().strip()
    os.remove(mine)
    if text and not old: sys.stderr.buffer.write(text.encode("utf-8")); sys.stderr.flush(); sys.exit(2)


if __name__ == "__main__": main()
