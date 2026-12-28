"""The wake mark of a chat: "on" from every message on, "off" once an answer was shown and nothing runs (quiet/hooks/register.ts), or as the chat sets it itself. The account switcher wakes
the chats that are on when the usage limit resets and after a switch, in the app; never archived ones."""
import os, re, sys
DIR = os.path.join(os.environ.get("CLAUDE_SWITCH_HOME") or os.path.join(os.path.expanduser("~"), ".claude", "claude-switch"), "marks")


def wake(sid, word):
    f = os.path.join(DIR, re.sub(r"[^\w-]", "", sid) + ".txt")
    try:
        os.makedirs(DIR, exist_ok=True)
        with open(f, "w", encoding="utf-8") as h: h.write(word)
    except OSError: pass                                                  # no mark: the switcher still sees who works or was stopped by a limit


if __name__ == "__main__":                                                # python wakemark.py on|off: a chat sets its own mark
    sid = os.environ.get("CLAUDE_CODE_SESSION_ID", "")
    if sys.argv[1:] not in (["on"], ["off"]) or not sid: sys.exit("usage, inside a chat: wakemark.py on|off")
    wake(sid, sys.argv[1]); print("this chat is " + ("woken after a reset or an account switch" if sys.argv[1] == "on" else "not woken any more, until its next message"))
