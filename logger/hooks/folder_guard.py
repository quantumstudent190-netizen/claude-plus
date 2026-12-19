"""PreToolUse: a folder acquired by one session (logger acquire, keeper only) may be written only by that session.
Others get refused with the way out: `logger.py duplicate PATH` (their own copy of the latest safe state)."""
import json, os, re, sys
i = json.load(sys.stdin)
t, ti, me = i.get("tool_name", ""), i.get("tool_input") or {}, i.get("session_id", "")
paths = [ti.get(k) for k in ("file_path", "notebook_path", "path") if ti.get(k)] if t in ("Edit", "Write", "MultiEdit", "NotebookEdit") else []
cmd = ti.get("command", "") if t in ("Bash", "PowerShell") else ""
if not paths and not cmd: sys.exit(0)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "logger"))
try:
    import logger as L
    owned = L.folders()
except Exception: sys.exit(0)                              # no notebook: nothing is acquired
WRITE = re.compile(r"(>|\brm\b|\bmv\b|\bcp\b|sed\s+-i|\bgit\s+(commit|reset|checkout|clean|apply|merge|rebase|stash)|Remove-Item|Set-Content|Out-File|New-Item|Move-Item|Copy-Item|\bmkdir\b|\btouch\b|\btee\b)", re.I)
def win(t2):
    """Git Bash forms (/c/..., /tmp/...) to Windows paths."""
    t2 = str(t2).replace("\\", "/")
    if re.match(r"^/[a-zA-Z]/", t2): return t2[1] + ":" + t2[2:]
    if t2.startswith("/tmp/"): return os.environ.get("TEMP", "/tmp").replace("\\", "/") + t2[4:]
    return os.path.expanduser(t2)
def hit(text):
    """Folders of others named in a shell command: Windows paths, /c/... and /tmp/... (Git Bash) forms, ~ and quotes."""
    out = []
    for tok in re.findall(r"[\"']([^\"']+)[\"']|(\S+)", text):
        t2 = win((tok[0] or tok[1]).lstrip(">"))
        if "/" not in t2: continue
        try: f = L.folder_owner(t2)
        except Exception: f = None
        if f and f["owner"] != me: out.append(f)
    return out
bad = [f for p in paths for f in [L.folder_owner(win(p))] if f and f["owner"] != me]
if cmd and WRITE.search(cmd): bad += hit(cmd)
if bad:
    f = bad[0]["folder"]
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
        "permissionDecisionReason": f"{f} is acquired by another session (logger folders). Do not write there: run "
        f"`python C:/Users/traja/.claude/logger/logger.py duplicate \"{f}\"` and work in the copy it gives you."}}))
