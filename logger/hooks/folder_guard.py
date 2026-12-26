"""PreToolUse: a folder acquired by one session (logger acquire, keeper only) may be written only by that session. Reading is free for everybody.
Two answers. A write that is certain is refused, with the way out: `logger.py duplicate PATH` (a copy of their own). Certain: a file tool with a path there, or a
shell command that is known to write, with a place that can be read from the line. Every other shell line that stands in the folder or names it goes through
with one sentence beside it: whose folder it is. So nothing is guessed: no reading is refused, and what cannot be judged (a program's own writing, a
name that is worked out only when it runs) is never passed over in silence."""
import json, os, re, sys

WORD = {"Bash": r"(?:'[^']*'|\"(?:[^\"\\]|\\[\s\S])*\"|\\[\s\S]|[^\s'\"\\;|&<>()])+", "PowerShell": r"(?:'[^']*'|\"[^\"]*\"|[^\s'\";|&<>()])+"}
OVER = r"\d*>>?&\d|&>>?|\d*>>?\|?|<<-?|<"
GIT = {"add", "am", "apply", "bisect", "checkout", "cherry-pick", "clean", "clone", "commit", "init", "merge", "mv", "pull", "rebase", "reset", "restore", "revert", "rm", "stash", "submodule", "switch"}
GIT_LOOKS = {"stash": {"list", "show"}, "bisect": {"log", "view", "visualize"}, "submodule": {"status", "summary"}, "apply": {"--check", "--stat", "--numstat", "--summary"}, "am": {"--show-current-patch"}}
GIT_TRY = {"add", "clean", "mv", "rm"}                                                                          # there -n means: only try (for commit it does not)
ALL_ = {"rm", "rmdir", "unlink", "mkdir", "touch", "tee", "truncate", "mv", "chmod", "chown", "shred", "del", "erase", "rd", "ri", "md", "remove-item", "new-item", "ni", "move-item", "mi", "move", "ren", "rni", "rename-item", "clear-content", "clc"}      # every place they name is written
LAST = {"cp", "ln", "rsync", "install", "scp", "copy", "xcopy", "robocopy", "copy-item", "cpi"}                  # they read the first places and write the last one
FIRST = {"set-content", "sc", "add-content", "ac", "out-file", "tee-object", "export-csv", "epcsv", "export-clixml"}      # the place first, then the text
OUT = {"invoke-webrequest": "-outfile", "iwr": "-outfile", "invoke-restmethod": "-outfile", "irm": "-outfile", "expand-archive": "-destinationpath", "compress-archive": "-destinationpath"}      # PowerShell: they write to the place behind this word
NO_PLACE = {"-value", "-encoding", "-itemtype", "-type", "-filter", "-include", "-exclude", "-inputobject", "-m", "--mode", "--reference", "-erroraction", "-ea"}      # the word behind these is no place
OWN = {"touch": {"-r", "-d", "-t"}, "truncate": {"-s", "-r"}, "shred": {"-n", "-s"}}                             # nor behind these of one command
BEFORE = {"{", "}", "!", "if", "then", "else", "do", "while", "until", "sudo", "command", "nohup", "time", "env", "nice"}


def bare(w, shell):
    """a word without its quotes and escape signs"""
    if shell == "Bash": return re.sub(r"'([^']*)'|\"((?:[^\"\\]|\\[\s\S])*)\"|\\([\s\S])", lambda m: m[1] if m[1] is not None else re.sub(r"\\([\"\\$`])", r"\1", m[2]) if m[2] is not None else m[3], w)
    return re.sub(r"'([^']*)'|\"([^\"]*)\"", lambda m: m[1] if m[1] is not None else m[2], w)


def place(w, cwd):
    """a word of a shell as a full path: Git Bash forms (/c/..., /tmp/...), ~, $HOME and relative ones too"""
    w = re.sub(r"\$\{?(?:env:)?(\w+)\}?", lambda m: os.environ.get(m[1]) or (os.path.expanduser("~") if m[1] in ("HOME", "USERPROFILE") else m[0]), w).replace("\\", "/")
    if os.name == "nt":
        if re.match(r"/[a-zA-Z](?:/|$)", w): w = w[1] + ":/" + w[3:]
        elif re.match(r"/tmp(?:/|$)", w): w = os.environ.get("TEMP", "/tmp").replace("\\", "/") + w[4:]
    return os.path.join(cwd, os.path.expanduser(w))


def behind(rest, letters, names):
    """the values of options such as -o FILE, -sLoFILE, --output FILE, --output=FILE; letters: the one-letter options of that program that take a value"""
    got, i = [], 0
    while i < len(rest):
        w = rest[i]; i += 1
        if w.startswith("--"):
            n, eq, v = w.partition("=")
            if n in names:
                if not eq: v = rest[i] if i < len(rest) else ""; i += 1
                got.append((n, v))
        elif w.startswith("-") and (k := next((k for k, x in enumerate(w) if k and x in letters), 0)):
            v = w[k + 1:]
            if not v: v = rest[i] if i < len(rest) else ""; i += 1
            got.append((w[k], v))
    return got


class Line:
    """one shell line: .out = the places it certainly writes to, .seen = every place it stands in or names"""
    def __init__(s, text, cwd, shell="Bash", deep=0):
        s.shell, s.cwd, s.was, s.deep, s.out, s.seen, s.stack, s.outer = shell, cwd, cwd, deep, [], [cwd], [], []
        if shell == "Bash": text = re.sub(r"(<<-?\s*(['\"]?)(\w+)\2[^\n]*\n)(?:[^\n]*\n)*?\s*\3(?=\n|\Z)", r"\1", text.replace("\\\n", " "))      # the lines of a text handed over are no commands
        else: text = re.sub(r"@(['\"])\n[\s\S]*?\n\1@", "x", text.replace("`\n", " "))
        words, over, came = [], None, []
        counts = r"\$?\(\((?:(?!\)\))[^\n]){0,200}\)\)|\[\[\s(?:(?!\]\])[^\n]){0,200}\]\]" if shell == "Bash" else r"(?!)"      # sums and comparisons: a > in there writes nothing
        for m in re.finditer(rf"(?P<note>(?<!\S)#[^\n]*|(?<!\S)<#[\s\S]*?#>|{counts})|(?P<over>{OVER})|(?P<end>&&|\|\|?|;|&|\n|[()])|(?P<word>{WORD[shell]})|\s|[\s\S]", text):
            if m["note"]: continue                                          # words for people; an apostrophe in there opens nothing
            if m["over"]: over = m["over"]; over = None if "&" in over and over[-1].isdigit() else over
            elif m["word"] and over:
                w = bare(m["word"], shell)
                if ">" in over and w.lower() not in ("/dev/null", "$null", "nul"): s.write([w])
                over = None
            elif m["word"]: words.append(m["word"])
            elif m["end"]:
                now = s.command([bare(w, shell) for w in words], came); words, over = [], None; came = came + now if m["end"] == "|" else []
                if m["end"] == "(": s.outer.append(s.cwd)
                elif m["end"] == ")" and s.outer: s.cwd = s.outer.pop()     # what a bracket does with the folder ends with it
        s.command([bare(w, shell) for w in words], came)

    def at(s, w, cwd=None):
        """the full path of a word; None when its beginning is known only when the line runs"""
        w = place(w, ""); return None if w[:1] in "$`" and w else os.path.join(cwd or s.cwd, w)

    def write(s, words, cwd=None): s.out += [p for w in words if w and w != "-" and (p := s.at(w, cwd))]

    def go(s, to): s.was, s.cwd = s.cwd, s.at(to) or s.cwd; s.seen.append(s.cwd)

    def inner(s, text, shell):
        if s.deep < 3: x = Line(text, s.cwd, shell, s.deep + 1); s.out += x.out; s.seen += x.seen

    def command(s, v, piped):
        """judges one command; gives back the words that name places, for the next one in the pipe"""
        if s.shell == "PowerShell":
            v = [x for w in v for x in (w.split(":", 1) if re.match(r"-[a-zA-Z]+:.", w) else [w])]      # -OutFile:a
            if len(v) > 2 and v[0].startswith("$") and v[1] == "=": v = v[2:]
        while v and (v[0] == "timeout" or v[0] in BEFORE or re.fullmatch(r"\w+=.*", v[0], re.S)):
            if v[0] == "timeout": v = v[next((k for k, w in enumerate(v) if k and w[:1] != "-"), len(v)):]      # then its seconds
            v = v[1:]
        if v and v[0] == "xargs":                                         # its places come through the pipe: the words of the command before it, or names seen from here
            i, mark = 1, None
            while i < len(v) and v[i].startswith("-"):
                if v[i][:2] == "-I": mark = v[i][2:] or "".join(v[i + 1:i + 2])
                i += 2 if v[i] in ("-I", "-n", "-P", "-L", "-d", "-s", "-a", "-E") else 1
            names = list(piped) or ["."]; v = [x for w in v[i:] for x in (names if w == mark else [w])] + (names if mark is None else [])
        if not v: return []
        s.seen += [os.path.normpath(p) for w in v if len(w) < 400 and (p := s.at(w))]
        name, rest = os.path.basename(v[0].replace("\\", "/")).lower(), v[1:]; name = name[:-4] if name.endswith(".exe") else name
        plain, named, skip = [], [], False
        for k, w in enumerate(rest):
            if skip: skip = False; continue
            if w.startswith("-") and len(w) > 1:
                low = w.lower(); skip = low in NO_PLACE or w in OWN.get(name, ())
                if not skip and low in ("-destination", "-t", "--target-directory", "-path", "-literalpath", "-filepath") and k + 1 < len(rest): named.append((low, rest[k + 1])); skip = True
                elif low.startswith("--target-directory="): named.append(("-t", w.split("=", 1)[1]))
            else: plain.append(w)
        if "--help" in rest or "--version" in rest: return plain
        if name in ("cd", "pushd", "set-location", "sl", "chdir", "push-location"):
            if "push" in name: s.stack.append(s.cwd)
            to = (plain or [n for _, n in named] or ["-" if "-" in rest else "~"])[0]; s.go(s.was if to == "-" else to)
        elif name in ("popd", "pop-location"):
            if s.stack: s.go(s.stack.pop())
        elif name == "git": s.git(rest)
        elif name in ALL_: s.write((plain[1:] if name in ("chmod", "chown") else plain) + [n for _, n in named] or (list(piped) or ["."]) * (s.shell == "PowerShell"))      # there its places may come through the pipe
        elif name in OUT or name in ("curl", "wget") and s.shell == "PowerShell" and any(w.lower() == "-outfile" for w in rest):
            to = [rest[k + 1] for k, w in enumerate(rest[:-1]) if w.lower() == OUT.get(name, "-outfile")]; s.write(to or ["."] * (name == "expand-archive"))
        elif name == "curl":
            got = behind(rest, "oAbcCdDeEFHKmPQrTuUwxXyYz", ("--output", "--output-dir")); s.write([v for n, v in got if n in ("o", "--output", "--output-dir")])
            if any(re.fullmatch(r"-[a-zA-Z]*O[a-zA-Z]*|--remote-name(-all)?", w) for w in rest) and not any(n == "--output-dir" for n, _ in got): s.write(["."])
        elif name == "wget":
            got = behind(rest, "OoPaieUtTwQlARDIXB", ("--output-document", "--output-file", "--directory-prefix")); to = [v for n, v in got if n in ("O", "P", "--output-document", "--directory-prefix")]
            s.write([v for n, v in got if n in ("o", "a", "--output-file")]); s.write(to or ["."] * ("--spider" not in rest))
        elif name == "unzip":
            if not any(re.match(r"-[a-zA-Z]*[lptvZcz]", w) for w in rest if not w.startswith("-d")): s.write([v for _, v in behind(rest, "d", ())] or ["."])
        elif name == "patch": s.write([v for n, v in behind(rest, "dpioFrBYzVD", ("--directory",)) if n in ("d", "--directory")] or plain[:1] or ["."]) if "--dry-run" not in rest else None
        elif name in ("tar", "bsdtar") and rest:
            rest = rest if rest[0].startswith("-") else ["-" + rest[0], *rest[1:]]      # tar xf and tar -xf are the same
            got = behind(rest, "fCTXIbHV", ("--file", "--directory")); how = "".join(re.sub(r"C.*", "", w) for w in rest if re.fullmatch(r"-[a-zA-Z]+", w))
            if "x" in how or "--extract" in rest or "--get" in rest: s.write([v for n, v in got if n in ("C", "--directory")] or ["."])
            elif re.search(r"[cru]", how) or "--create" in rest: s.write([v for n, v in got if n in ("f", "--file")])
        elif name == "gcc": s.write([v for _, v in behind(rest, "o", ())])
        elif name == "ffmpeg": s.write(plain[-1:])
        elif name == "dd": s.write([w[3:] for w in rest if w.startswith("of=")])
        elif name in ("robocopy", "xcopy"): s.write([w for w in rest if not re.fullmatch(r"/[-\w]+(:\S*)?", w)][1:2]) if not {"/l", "/L"} & set(rest) else None      # /E and the like are options there
        elif name == "cmd" and rest[:1] and rest[0].lower() in ("/c", "//c", "/k", "//k"): s.inner(rest[1] if len(rest) == 2 else " ".join(f"'{w}'" if " " in w else w for w in rest[1:]), "PowerShell")
        elif name in LAST:
            to = [n for o, n in named if o in ("-destination", "-t", "--target-directory")] or (plain[-1:] if len(plain) + len(named) > 1 else ["."] * (name == "ln" and len(plain) == 1))
            far = name in ("scp", "rsync") and to and re.match(r"[\w.@-]{2,}:", to[0]); tried = name == "rsync" and any(re.fullmatch(r"-[a-zA-Z]*n[a-zA-Z]*|--dry-run", w) for w in rest)
            if not far and not tried: s.write(to)
        elif name in FIRST: s.write([n for _, n in named] or plain[:1])
        elif name in ("sed", "perl") and s.in_place(rest): s.write(plain if any(w in ("-e", "-f") for w in rest) else plain[1:])
        elif name == "find":
            runs = [rest[k + 1:] for k, w in enumerate(rest[:-1]) if w in ("-exec", "-execdir", "-ok", "-okdir")]
            if "-delete" in rest or any(os.path.basename(r[0]) in ALL_ or r[0] in ("sed", "perl") and s.in_place(r) for r in runs): s.write(rest[:next((k for k, w in enumerate(rest) if w.startswith("-")), 0)] or ["."])
        elif name in ("bash", "sh", "zsh", "pwsh", "powershell"):
            for k, w in enumerate(rest[:-1]):
                if re.fullmatch(r"-\w*c|-command", w, re.I): s.inner(" ".join(rest[k + 1:]) if name[0] == "p" else rest[k + 1], "PowerShell" if name[0] == "p" else "Bash"); break
        return plain + [n for _, n in named]

    @staticmethod
    def in_place(rest): return any(re.match(r"-(?![MmI])[a-zA-Z]*i|--in-place", w) for w in rest)

    def git(s, rest):
        at, i = s.cwd, 0
        while i < len(rest) and rest[i].startswith("-"):
            to = rest[i + 1] if rest[i] in ("-C", "--work-tree") and i + 1 < len(rest) else rest[i][12:] if rest[i].startswith("--work-tree=") else ""
            if to: at = s.at(to, at)
            if not at: return
            i += 2 if rest[i] in ("-C", "-c", "--git-dir", "--work-tree") else 1
        verb, more = "".join(rest[i:i + 1]), rest[i + 1:]; s.seen.append(at)
        if verb not in GIT or GIT_LOOKS.get(verb, set()) & set(more[:1] if verb in ("stash", "bisect", "submodule") else more) or "--dry-run" in more or "-h" in more: return
        if verb in GIT_TRY and any(re.fullmatch(r"-[a-zA-Z]*n[a-zA-Z]*", w) for w in more): return
        if verb == "submodule" and not more: return
        t = [w for w in more if not w.startswith("-")][verb == "clone":] if verb in ("clone", "init") else []; s.write(t[:1] or ["."], at)


def main():
    i = json.load(sys.stdin); t, ti, me, cwd = i.get("tool_name", ""), i.get("tool_input") or {}, i.get("session_id", ""), str(i.get("cwd") or os.getcwd())
    x = Line(str(ti.get("command") or ""), cwd, t) if t in ("Bash", "PowerShell") else None
    paths = x.out if x else [place(str(ti[k]), cwd) for k in ("file_path", "notebook_path", "path") if ti.get(k)] if t in ("Edit", "Write", "MultiEdit", "NotebookEdit") else []
    if not x and not paths: return
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "logger"))
    try:
        import logger as L
        theirs = [f["folder"] for f in L.folders() if f["owner"] != me]
    except Exception: return                                             # no notebook: nothing is acquired
    if not theirs: return
    way = "`python \"$HOME/.claude-plus/logger/logger.py\" duplicate \"{}\"`"
    for p in dict.fromkeys(paths):
        try: f = L.folder_owner(p)
        except (OSError, ValueError, RuntimeError): continue             # no path that could exist
        if f and f["owner"] != me: return say(permissionDecision="deny", permissionDecisionReason=f"{f['folder']} is acquired by another session (logger folders). Do not write there: run {way.format(f['folder'])} and work in the copy it gives you.")
    if x:
        flat = lambda p: re.sub(r"['\"]", "", str(p)).replace("\\", "/").rstrip("/").lower() + "/"
        near = {flat(p) for p in x.seen}; all_ = flat(ti.get("command"))
        for f in theirs:
            if re.search(re.escape(flat(f)[:-1]) + r"(?![\w-])", all_) or any(n.startswith(flat(f)) for n in near): return say(additionalContext=f"{f} belongs to another chat: read there and copy out of it, but write nothing in it. To change something: {way.format(f)} gives you a copy.")


def say(**what): print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", **what}}))


if __name__ == "__main__": main()
