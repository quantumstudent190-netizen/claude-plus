"""checks.py CHAT_ID: every test and check a chat ran, with how its latest run ended, and what the mini brain reads in the chat's last report.
For whoever has to decide "is it done?" (the keeper): the results come from the chat file itself, never from what somebody says about them."""
import json, os, re, sys
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from keep_going import CHECK, brain
RUNS = re.compile(r"\bpython\S*(?: -\S+)* (?:\S*/)?(test_\w+\.py)|\b(?:pytest|vitest|jest|(?:npm|cargo|go|dotnet)(?: run)? test)\b")


def checks(lines):
    """({name: [ended well?, runs, time]}, last report)"""
    runs, names, reply = {}, {}, ""
    for l in lines:
        try: e = json.loads(l)
        except ValueError: continue
        c = (e.get("message") or {}).get("content")
        for x in c if isinstance(c, list) and not e.get("isSidechain") else []:
            if not isinstance(x, dict): continue
            if x.get("type") == "text" and e.get("type") == "assistant" and x.get("text", "").strip(): reply = x["text"]
            elif x.get("type") == "tool_use" and x.get("name") in ("Bash", "PowerShell"):
                i = x.get("input") or {}; what = " ".join(str(i.get("description") or i.get("command") or "").split())[:110]
                files = " ".join(dict.fromkeys((m[1] or m[0] for m in RUNS.finditer(str(i.get("command") or "")))))          # a test named deep inside a long command counts too
                if files or CHECK.search(what): names[x.get("id")] = f"{files} | {what}"[:150] if files else what
            elif x.get("type") == "tool_result" and x.get("tool_use_id") in names:
                n = names[x["tool_use_id"]]; runs[n] = [not x.get("is_error"), runs.get(n, [0, 0])[1] + 1, str(e.get("timestamp", ""))[:16]]
    return runs, reply


def main(a):
    if len(a) != 1: print(__doc__); return 2
    f = [Path(a[0])] if a[0].endswith(".jsonl") else sorted((Path.home() / ".claude/projects").glob(f"*/{a[0]}*.jsonl"))
    if len(f) != 1 or not f[0].is_file(): print(f"{len(f)} chats fit {a[0]!r}; give the full id"); return 2
    with open(f[0], encoding="utf-8", errors="replace") as h: runs, reply = checks(h)
    for n, (ok, k, at) in runs.items(): print(f"{'ok    ' if ok else 'FAILED'} {at} (run {k} time{'s' * (k > 1)}) {n}")
    bad = sum(not r[0] for r in runs.values()); print(f"{len(runs)} checks, {bad} ended with an error. 'ok' means the command ended well, not that it tested the right thing: read what matters.")
    says = brain(reply, "left", "failure"); word = {True: "yes", False: "no", None: "not sure"}
    print(f"The last report, as the mini brain reads it: work left: {word[says['left']]}; tells of a failure: {word[says['failure']]}." + (" A check failed and the report does not say so." if bad and says["failure"] is False else ""))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace"); sys.exit(main(sys.argv[1:]))
