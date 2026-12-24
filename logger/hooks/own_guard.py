"""Claude+ guards itself (owner 2026-12-24: "consider yourself as the enemy"): a call that touches its files, its switches or the chat records is shown to the person, who
says yes or no; no model can answer that. Only looking, and the known commands of Claude+, pass. A guard inside Claude Code reads what a call says: a program that hides
what it does and names nothing of ours cannot be seen here, see "What no guard can do" in the README."""
import json, os, re, sys
LOOKS = {"Read", "Grep", "Glob", "LSP", "Skill", "ToolSearch", "WebFetch", "WebSearch", "Agent", "Task", "AskUserQuestion"}
OURS = re.compile(r"\.claude-plus|claude-plus@|logger\.db|\.claude/projects/\S*\.jsonl|claude-switch/(state|accounts)", re.I)
SAFE = re.compile(r"""\s*(?:\w+=[\w:.-]*\s+)*(?:timeout\s+\d+\s+)?(?:python[\w.]*|py|node)(?:\s+-u)?\s+\S*\.claude-plus/(?:logger/(?:logger|accounts|full_log)\.py|jobs/jobs\.py|mind/(?:mind|recall)\.py|kaggle/kaggle_run\.py|
    improve/\w+\.py|watchdog/containers\.py|browser/hands/(?:hands|used)\.\w+|hooks/(?:wakemark|checks|never)\.py|brain/brain\.py\s+(?:status|start|ask)|setup\.py\s+(?:pack|status|help)|\w+/test_\w+\.py|\w+/\w+/test_\w+\.py)\b[^<>`]*$""", re.X | re.I)
OFF = re.compile(r"setup\.py\s+(?:off|strict|uninstall|browser\s+off|brain\s+off|watchdog\s+off)|plugin\s+(?:disable|uninstall|remove)\s+\S*(?:claude-plus|account-switcher)|disableAllHooks", re.I)
HIDDEN = re.compile(r"base64\s+(?:-d|-D|--decode)|b64decode|frombase64string|\s-e(?:nc|ncodedcommand)?\s+[A-Za-z0-9+/=]{40,}|bytes\.fromhex|xxd\s+-r", re.I)
RUNS = re.compile(r"(?:python[\w.]*|py|node|bash|sh|pwsh|powershell|cmd|source|iex|Invoke-Expression)\b", re.I)
SCRIPT = re.compile(r"[\w:./~$ -]*?([\w:./~-]+\.(?:py|pyw|js|mjs|cjs|sh|ps1|bat|cmd|vbs))\b", re.I)


def plain(t): return re.sub(r"[\"'^`]", "", t.replace("\\\\", "/").replace("\\", "/"))


def words(x):
    if isinstance(x, str): yield x
    elif isinstance(x, dict):
        for v in x.values(): yield from words(v)
    elif isinstance(x, list):
        for v in x: yield from words(v)


def bad(text, looks_only, inside=False):
    """what in a command or program touches Claude+, or ''"""
    t = plain(text)
    if m := OFF.search(t): return m[0]
    if HIDDEN.search(text) and RUNS.search(text): return "a hidden program (encoded text that is run)"
    for part in re.split(r"\|\|?|&&|;|\n", t):
        if re.match(r"\s*(?:cd|pushd|Set-Location|sl|chdir)\b", part, re.I): inside = bool(OURS.search(part)) or inside and not re.search(r"\s[~/]|:/", part); continue
        if part.strip() and (inside or OURS.search(part)) and not SAFE.match(part) and not looks_only(part): return part.strip()[:160]
    return ""


def judge(tool, given, cwd=""):
    """(yes|ask|deny, why)"""
    from live import only_reads
    if tool in LOOKS or tool.startswith("mcp__logger__"): return "yes", ""
    f = plain(str(given.get("file_path") or given.get("notebook_path") or "")); text = "\n".join(words(given))
    if re.search(r"logger\.py\s+(?:--session\s+\S+\s+)?write\s+OWNER WORDS", plain(text)): return "deny", "A note titled OWNER WORDS is made only by `logger.py owner-said`, from what the person really typed."
    if tool in ("Edit", "Write", "NotebookEdit"):
        if OURS.search(f): return "ask", f
        if re.search(r"\.claude/settings(?:\.local)?\.json$|\.claude\.json$", f) and re.search(r"claude-plus|account-switcher|disableAllHooks|enabledPlugins", text): return "ask", "the switch of Claude+ in " + f
        if re.search(r"\.(?:py|pyw|js|mjs|cjs|sh|ps1|bat|cmd|vbs)$", f) and re.search(r"\.claude-plus|logger\.db", plain(text)) and "/.claude-plus/" not in plain(cwd): return "ask", "a program that works on the files of Claude+: " + f
        return "yes", ""
    if why := bad(text, only_reads, tool in ("Bash", "PowerShell") and bool(OURS.search(plain(cwd)))): return "ask", why
    if RUNS.search(text):                                                 # a program kept in a file: what the file says counts
        for name in SCRIPT.findall(plain(text)):
            p = os.path.join(cwd, os.path.expanduser(name))
            if ".claude-plus/" in p or not os.path.isfile(p) or os.path.getsize(p) > 2_000_000: continue
            with open(p, encoding="utf-8", errors="replace") as h: body = h.read()
            if re.search(r"\.claude-plus|logger\.db", plain(body)) or OFF.search(plain(body)): return "ask", f"{name}, a program that names the files of Claude+"
    return "yes", ""


def main():
    e = json.load(sys.stdin); how, why = judge(str(e.get("tool_name") or ""), e.get("tool_input") or {}, str(e.get("cwd") or ""))
    if how != "yes": print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": how, "permissionDecisionReason": why if how == "deny" else f"Claude wants to change Claude+ itself: {why}. Say yes only if you asked for it."}}))


if __name__ == "__main__": main()
