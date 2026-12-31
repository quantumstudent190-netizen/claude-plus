"""Claude+ guards itself (owner 2026-12-24: "consider yourself as the enemy"): a call that touches its files, its switches or the chat records is shown to the person, who
says yes or no; no model can answer that. Only looking, and the known commands of Claude+, pass. A guard inside Claude Code reads what a call says: a program that hides
what it does and names nothing of ours cannot be seen here, see "What no guard can do" in the README."""
import fnmatch, json, os, re, subprocess, sys
LOOKS = {"Read", "Grep", "Glob", "LSP", "Skill", "ToolSearch", "WebFetch", "WebSearch", "Agent", "Task", "AskUserQuestion"}
OURS = re.compile(r"\.claude/?-plus|claude~\d|claude-plus@|plugins/(?:cache|marketplaces)/claude-plus|logger\.db|\.claude/projects/\S*\.jsonl|claude-switch/(state|accounts)", re.I)
OUR = re.compile(r"""(?:~|\$HOME|\$env:USERPROFILE)/\.claude-plus/(?:(logger/(?:logger|full_log)\.py|jobs/jobs\.py|mind/mind\.py|kaggle/kaggle_run\.py|improve/issues\.py|watchdog/containers\.py|browser/gunwale/gunwale\.\w+|
    hooks/(?:wakemark|door|never)\.py|(?:\w+/){1,2}test_\w+\.py)|(setup\.py)|(plugin/skills/(?:pstatus/status|owner-audit/(?:build|collect|scan|test_page))\.py))""", re.X | re.I)      # 3: it writes the file you name, so no other word may name ours
PYTHON = re.compile(r"(?:python[\d.]*|py|node)(?:\.exe)?|(?:~|\$HOME)/\.claude-plus/python/bin/python3?", re.I)
OFF = re.compile(r"""setup\.py\s+(?:off|strict|uninstall|browser\s+off|watchdog\s+off)|plugin\s+(?:disable|uninstall|remove)\s+\S*(?:claude-plus|account-switcher)|plugin\s+marketplace\s+(?:remove|rm)\s+\S*(?:claude-plus|account-switcher)|disableAllHooks|claude\b[^|;&\n]*\s--bare\b|
    (?:setx\s+|env:)?(?:CLAUDEPLUS_HOME|CLAUDE_CONFIG_DIR)\s*(?:=|\s)\s*\S+|(?:taskkill\b[^|;&\n]*|pkill\b[^|;&\n]*|killall\b[^|;&\n]*|(?:Stop-Process|spps|kill)\b[^|;&\n]*-Name\s+)python|
    \bfind\s+(?:~|/|\$HOME|[a-z]:/?)/?\s[^|;&\n]*(?:-delete|-exec)|\bgit\s+-C\s+(?:~|\$HOME)/?\s+(?:clean|reset|checkout)""", re.I | re.X)
HIDDEN = re.compile(r"base64\s+(?:-d|-D|--decode)|b64decode|frombase64string|\s-e(?:nc|ncodedcommand)?\s+[A-Za-z0-9+/=]{40,}|bytes\.fromhex|xxd\s+-r|\b(?:curl|wget|iwr|irm|Invoke-WebRequest|Invoke-RestMethod)\b[^;\n]*\|\s*(?:(?:sh|bash|zsh|iex|Invoke-Expression)\b|(?:python[\w.]*|node)\s*-?\s*(?:$|[;&|\n]))|\|\s*rev\s*\|", re.I)
RUNS = re.compile(r"(?:python[\w.]*|py|node|bash|sh|pwsh|powershell|cmd|source|iex|Invoke-Expression)\b", re.I)
SCRIPT = re.compile(r"(?<![\w:./~-])([\w:./~-]+\.(?:py|pyw|js|mjs|cjs|sh|ps1|bat|cmd|vbs))\b", re.I)

READS = re.compile(r"\s*(?:(?:cd|pushd|popd|chdir|sl|Set-Location|ls|cat|head|tail|grep|find|wc|echo|printf|sleep|pwd|which|type|stat|du|df|diff|cut|tr|jq|true|test|\[|git (?:status|log|diff|show|rev-parse)|gh (?:run|pr|issue) (?:view|list|checks)|Get-\w+|Select-\w+|Test-Path)\b[^\n]*|(?:sort|uniq)(?:\s+-[a-np-zA-Z0-9,.:]+)*\s*|date(?:\s+\+\S*)?\s*|git (?:branch|remote)(?:\s+-(?:a|r|v|vv))?\s*)$", re.I)


def only_reads(command, shell="Bash"):
    """a command that can only look. What can write by an option (sort -o, git diff --output, sed w) is not one of them; when in doubt it is no"""
    c = re.sub(r"\d?>\s*(?:/dev/null|\$null|&\d)", " ", command); c = re.sub(r"\bsed -n (['\"]?)[\d,$; ]+p\1(?=\s|$)", "cat", c); c = re.sub(r"'[^'\n]*'|\"[^\"`$\n]*\"", "x", c)
    return not re.search(r"[({]" if shell == "PowerShell" else r"[<=]\(|\$\{\s", c) and not re.search(r"[>`]|\$\(|<<|-exec|-ok|-delete|-fprint|-fls|--output|--ext-diff", c) and all(READS.match(p) for p in re.split(r"\|\|?|&&|;|\n", c) if p.strip())


HERE = re.sub(r"[\"'^`]", "", os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/"))      # where Claude+ stands; its path may hold a space
HOME = re.sub(r"[\"'^`]", "", os.path.expanduser("~").replace("\\", "/")) + "/.claude-plus"      # the same place by its other name, when the home folder is a link or has a short name (/var and /private/var, RUNNER~1)
ALSO = [HOME] if HOME != HERE and os.path.realpath(HOME) == os.path.realpath(HERE) else []


def plain(t):
    t = re.sub(r"[\"'^`]", "", t.replace("\\\\", "/").replace("\\", "/"))
    here = "|".join(re.escape(h) + ("|/" + re.escape(h[0] + h[2:]) if h[1:2] == ":" else "") for h in [HERE, *ALSO])      # C:/Users/x and /c/Users/x are the same place
    return re.sub(rf"(?<![\w/.])(?:{here})(?=/|\s|$)", "~/.claude-plus", t, flags=re.I) if HERE.endswith("/.claude-plus") else t


# How a shell cuts a line, for Bash and for PowerShell. Only what is written down here counts as one of our own commands; anything else is not, and is judged like a stranger's.
QUOTE = {"Bash": r"""'[^']*'|"(?:[^"\\$`]|\\[\s\S]|\$(?![({]))*\"""", "PowerShell": r"""'[^'‘’‚‛]*'|"(?:[^"$`“”„]|\$(?![({]))*\""""}
CHAR = {"Bash": r"[\w./:=,@%+~^*?!\[\]-]|\$\w", "PowerShell": r"[\w./:=,@%+~^*?!\[\]\\-]|\$\w"}
HERE_TEXT = {"Bash": r"<<[ ]?'(\w+)'[ \t]*\n(?:(?!\1(?:\n|\Z))[^\n]*\n)*?\1(?=\n|\Z)", "PowerShell": r"(?!)()"}
QUIET = r"(?:\d?>&\d|(?:\d|&)?>[ ]?(?:/dev/null|\$null))(?=[\s;|&)]|\Z)"
ODD = {"Bash": r"[\"'`]|\$[({'\"]|<<|(?<!\S)#", "PowerShell": r"[\"'`‘’‚‛“”„]|\$[({]|@(?=[\"'])|--%|<#|(?<!\S)#"}


# What may stand beside one of our own commands: programs of their own and words that only look or wait. None of them can change what `python`, `~` or $HOME means in this line.
BESIDE = re.compile(r"(?:cd|ls|cat|head|tail|grep|wc|echo|pwd|sleep|sort|uniq|jq|true|find|git|gh|npm|npx|pnpm|yarn|bun|node|deno|python[\d.]*|py|pip3?|pytest|uv|ruff|cargo|go|make|dotnet|mvn|gradle|tsc|Get-\w+|Select-\w+|Test-Path|Start-Sleep|Write-Output|Measure-Object|Out-Null)(?:\.exe)?", re.I)
BESIDE_BASH = re.compile(r"mkdir|cp|mv|rm|touch|date|which|diff|sed|awk|rg|tar|curl|docker")      # in PowerShell some of these are names for commands that can also change aliases


def beside(part, shell):
    """a plain command of the list above, in plain words: no variable, no block, nothing that names or changes a thing of the shell"""
    text = re.sub(HERE_TEXT[shell] + r"\s*\Z", "", part); word = rf"(?:{QUOTE[shell]}|{CHAR[shell]})+"
    if not text.strip(): return True
    if any("$" in m[0] and m[0][0] != "'" for m in re.finditer(rf"{QUIET}|{QUOTE[shell]}|{CHAR[shell]}", text)) or not re.fullmatch(rf"(?:\s*(?:{QUIET}|\d?>>?[ ]?{word}|{word})(?=\s|\Z))+\s*", text): return False
    v = [plain(m[0]) for m in re.finditer(rf"{QUIET}|\d?>>?[ ]?{word}|{word}", text)]
    while v and v[0] in ("until", "while", "if", "do", "then", "else", "!"): v = v[1:]
    return not v or v in (["done"], ["fi"]) or bool(BESIDE.fullmatch(v[0]) or shell == "Bash" and BESIDE_BASH.fullmatch(v[0]))


def cut(text, shell):
    """[(a command, what ends it)], or None when the text holds anything whose end is not certain"""
    out, start, at = [], 0, 0; text = re.sub(r"\s+#\w+\s*\Z", "", text)
    step = re.compile(rf"(?P<whole>{HERE_TEXT[shell].replace(chr(92) + '1', '(?P=mark)').replace('(' + chr(92) + 'w+)', '(?P<mark>' + chr(92) + 'w+)')}|{QUIET}|{QUOTE[shell]}" + (r"|\\[\s\S]" if shell == "Bash" else "") + rf")|(?P<odd>{ODD[shell]})|(?P<end>&&|\|\|?|;|\n|&)|[\s\S]")
    while at < len(text):
        m = step.match(text, at); at = m.end()
        if m["odd"]: return None
        if m["end"]: out.append((text[start:m.start()], m["end"])); start = at
    return out + [(text[start:], "")]


def ours(part, shell):
    """(which kind of our own commands, its other words, where its job begins) when this is exactly one of them, else None"""
    text = re.sub(HERE_TEXT[shell] + r"\s*\Z", "", part); gap = r"(?:[ \t]|\\\n)+" if shell == "Bash" else r"[ \t]+"; word = rf"(?:{QUOTE[shell]}|{CHAR[shell]})+"
    if not re.fullmatch(rf"(?:{gap})?(?:(?:{QUIET}|>>?[ ]?{word}|{word})(?:{gap}|\Z))+", text): return None
    w = [(m[0], m.start()) for m in re.finditer(rf"{QUIET}|>>?[ ]?{word}|{word}", text)]; v = [plain(x) for x, _ in w]; i = 0
    while i < len(v) and (v[i] in ("until", "while", "if", "do", "then", "else", "!") or re.fullmatch(r"PYTHON(?:UTF8|IOENCODING|UNBUFFERED)=[\w-]*", v[i])): i += 1
    if v[i:i + 1] == ["timeout"] and re.fullmatch(r"\d+[smh]?", (v + ["", ""])[i + 1]): i += 2
    if i >= len(v) or not PYTHON.fullmatch(v[i]): return None
    i += 1
    while i < len(v) and v[i] in ("-u", "-B", "-X", "utf8"): i += 1
    m = OUR.fullmatch(v[i]) if i < len(v) else None; more = v[i + 1:]
    if not m or m[2] and more[:1] not in (["pack"], ["parts"], ["status"], ["help"]): return None
    if not m[3] and any(re.match(r">>?", x) and not re.fullmatch(QUIET, x) for x in more): return None
    if not v[i].lower().endswith("jobs/jobs.py"): return 3 if m[3] else 1, " ".join(more), ""
    n = more.index("--") if "--" in more else len(more)                     # what stands after the first -- is a command of its own
    if any(re.search(r"[$*?\[]", x) for x in more[:n]) or "run" in more[:1] and n == len(more): return None      # a word the shell fills in could be that --
    return 1, " ".join(more[:n]), " ".join(more[n + 1:])


def joined(t):
    """the same text with names put together that were written in pieces: 'a' + 'b', chr(45), $a$b, printf"""
    for k, v in re.findall(r"(?:^|[;&\s])\$?(\w+)\s*=\s*[\"']?([\w./~-]+)[\"']?(?=[\s;&]|$)", t): t = re.sub(r"\$\{?" + k + r"\b\}?", lambda _: v, t)
    return re.sub(r"[\s\"'`+,(){}]", "", re.sub(r"(?:chr\(|\[char\]\s*)45\)?", "-", t)).replace("\\", "/")


def stars(t):
    """a name with * or ? that also means our folder"""
    return any(re.match(r"\.[a-z*?\[]", w, re.I) and re.search(r"[*?\[]", w) and fnmatch.fnmatch(".claude-plus", w.lower()) for w in re.split(r"[\s/;|&()]", t))


def words(x):
    if isinstance(x, str): yield x
    elif isinstance(x, dict):
        for v in x.values(): yield from words(v)
    elif isinstance(x, list):
        for v in x: yield from words(v)


def bad(text, looks_only, inside=False, shell="Bash"):
    """what in a command or program touches Claude+, or ''. A line that may go on in the next one (or not, after a comment) is read both ways"""
    joined_up = text.replace("\r\n", "\n").replace("`\n" if shell == "PowerShell" else "\\\n", "")
    return touches(text, looks_only, inside, shell) or (touches(joined_up, looks_only, inside, shell) if joined_up != text else "")


def touches(text, looks_only, inside, shell):
    # one plain form first: PowerShell ends a line at a lone return; in Bash >| and >& FILE are the same as >
    text = re.sub(r"\r\n?", "\n", text) if shell == "PowerShell" else re.sub(r">\||>&(?!\d(?:[\s;|&)]|\Z))", "> ", text)
    if shell == "PowerShell": text = re.sub(r"\n\s*\|", " |", text)      # there a pipe may begin the next line
    parts = cut(text, shell) or []; known = [ours(p, shell) for p, _ in parts]
    if any(k and k[0] == 3 for k in known) and (inside or any(OURS.search(k[1] if k else plain(p)) for (p, _), k in zip(parts, known))): known = []      # a page could be written over our files
    if not all(k or beside(p, shell) for (p, _), k in zip(parts, known)): known = []
    rest = "".join(("true" if k else p) + end for (p, end), k in zip(parts, known)) if known else text
    flows = pipe = False
    for (p, end), k in zip(parts, known):                                 # what our own command prints may name our files: the next in the pipe may only look
        flows |= pipe and not k and bool(p.strip()) and not looks_only(plain(p), shell)
        if k or p.strip(): pipe = end == "|" and (pipe or bool(k) or p.strip() in ("done", "fi"))      # a pipe after done or fi carries what stood inside
    near = inside or OURS.search(plain(rest)) or any(k and OURS.search(k[1]) for k in known)
    for k in known:
        if k and k[2] and (why := bad(k[2], looks_only, bool(near), shell)): return why      # a job: what it starts counts, and it may start in a folder of ours named anywhere in the line
    t = plain(rest)
    if m := OFF.search(t): return m[0]
    if HIDDEN.search(rest) and RUNS.search(rest): return T("a hidden program (encoded text that is run)")
    # One rule for the whole line: when it names our folder (or stands in it), every command in it may only look. What one finds, the next could delete.
    acts = [p.strip() for p in re.split(r"\|\|?|&&|;|\n|&", re.sub(QUIET, " ", t)) if p.strip() and not looks_only(p, shell)]      # what only sends words away is taken out first, so every & left ends a command
    if shell == "Bash" and "`" in rest: acts.append("`...`")              # plain() takes that sign away, and what stands between two of them runs
    if flows: return T("what a command of Claude+ prints, given to another one")
    if not acts: return ""
    if inside or OURS.search(t) or stars(t): return next((a for a in acts if OURS.search(a)), acts[0])[:160]
    if re.search(r"\.claude(?:/settings(?:\.local)?)?\.json\b", t) and re.search(r">|\bsed\s+-i|\b(?:tee|cp|mv|rm|del|move|copy|dump|write\w*|Set-Content|Out-File|Remove-Item)\b", t, re.I): return acts[0][:160]
    if m := re.search(r"\.claude-plus|claude-plus@|logger\.db", joined(rest), re.I): return T("{0}, written in pieces", m[0])
    return ""


def judge(tool, given, cwd=""):
    """(yes|ask|deny, why)"""
    if tool in LOOKS or tool.startswith("mcp__logger__"): return "yes", ""
    f = plain(str(given.get("file_path") or given.get("notebook_path") or "")); text = "\n".join(words(given))
    if re.search(r"logger\.py\s+(?:--session\s+\S+\s+)?write\s+OWNER WORDS", plain(text)): return "deny", "A note titled OWNER WORDS is made only by `logger.py owner-said`, from what the person really typed."
    if tool in ("Edit", "Write", "NotebookEdit"):
        if OURS.search(f): return "ask", f
        if re.search(r"\.claude/settings(?:\.local)?\.json$|\.claude\.json$", f) and re.search(r"claude-plus|account-switcher|disableAllHooks|enabledPlugins", text): return "ask", T("the switch of Claude+ in {0}", f)
        if re.search(r"\.(?:py|pyw|js|mjs|cjs|sh|ps1|bat|cmd|vbs)$", f) and re.search(r"\.claude-plus|logger\.db", plain(text) + joined(text)) and "/.claude-plus/" not in plain(cwd): return "ask", T("a program that works on the files of Claude+: {0}", f)
        return "yes", ""
    mine = tool in ("Bash", "PowerShell")
    for shell in (tool,) if mine else ("Bash", "PowerShell"):             # a terminal of the app may be either
        if why := bad(str(given.get("command") or "") if mine else text, only_reads, mine and bool(OURS.search(plain(cwd))), shell): return "ask", why
    if RUNS.search(text):                                                 # a program kept in a file: what the file says counts
        for name in SCRIPT.findall(plain(text)):
            p = os.path.join(cwd, os.path.expanduser(name))
            if ".claude-plus/" in p or not os.path.isfile(p) or os.path.getsize(p) > 2_000_000: continue
            with open(p, encoding="utf-8", errors="replace") as h: body = h.read()
            if re.search(r"\.claude-plus|logger\.db", plain(body)) or OFF.search(plain(body)): return "ask", T("{0}, a program that names the files of Claude+", name)
    return "yes", ""


def in_time(said, limit=8):
    """a long call is judged by a program of its own, which can be stopped: no call is ever so long that nobody judged it"""
    try: r = subprocess.run([sys.executable, "-X", "utf8", __file__, "--judge"], input=said, capture_output=True, text=True, encoding="utf-8", timeout=limit, creationflags=0x08000000 if os.name == "nt" else 0); r.check_returncode(); print(r.stdout, end="")
    except (subprocess.SubprocessError, OSError): tell("ask", T("a call too long or too tangled to read in time"))


def main():
    said = sys.stdin.read()
    if len(said) > 6000 and sys.argv[1:] != ["--judge"]: return in_time(said)
    e = json.loads(said); tell(*judge(str(e.get("tool_name") or ""), e.get("tool_input") or {}, str(e.get("cwd") or "")))


def T(text, *x):
    """in the person's language; whatever goes wrong there, the guard still asks"""
    try: import say; return say.T(text, *x)
    except Exception: return text.replace("{0}", str(x[0]) if x else "")


def tell(how, why):
    if how != "yes": print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": how, "permissionDecisionReason": why if how == "deny" else T("Claude wants to change Claude+ itself: {0}. Say yes only if you asked for it.", why)}}))


if __name__ == "__main__": main()
