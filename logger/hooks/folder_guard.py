"""PreToolUse: a folder acquired by one session (logger acquire, keeper only) may be written only by that session. Reading is free for everybody.
Others get refused with the way out: `logger.py duplicate PATH` (a copy of their own).
A shell line is cut into its commands; of each one that writes, only the places it writes to count, seen from the folder the shell stands in at that point.
A program that writes by itself (python, npm) names no place that could be judged here: that is left to its user."""
import json, os, re, sys

WORD = {"Bash": r"(?:'[^']*'|\"(?:[^\"\\]|\\[\s\S])*\"|\\[\s\S]|[^\s'\"\\;|&<>()])+", "PowerShell": r"(?:'[^']*'|\"[^\"]*\"|[^\s'\";|&<>()])+"}
OVER = r"\d*>>?&\d|&>>?|\d*>>?\|?|<<-?|<"
INTO = {"curl": ("-o", "--output"), "wget": ("-o", "-p", "--output-document", "--directory-prefix"), "unzip": ("-d",), "invoke-webrequest": ("-outfile",), "iwr": ("-outfile",), "invoke-restmethod": ("-outfile",), "irm": ("-outfile",), "expand-archive": ("-destinationpath",),
        "compress-archive": ("-destinationpath",), "gcc": ("-o",), "ffmpeg": ()}      # they write to the place behind this word
HERE = {"wget", "unzip", "expand-archive", "patch"}                                                             # without it: into the folder they stand in
GIT = {"add", "am", "apply", "bisect", "checkout", "cherry-pick", "clean", "clone", "commit", "init", "merge", "mv", "pull", "rebase", "reset", "restore", "revert", "rm", "stash", "submodule", "switch"}
ALL_ = {"rm", "rmdir", "unlink", "mkdir", "touch", "tee", "truncate", "mv", "chmod", "chown", "shred", "del", "erase", "rd", "ri", "md", "remove-item", "new-item", "ni", "move-item", "mi", "move", "ren", "rni", "rename-item", "clear-content", "clc"}      # every place they name is written
LAST = {"cp", "ln", "rsync", "install", "scp", "copy", "xcopy", "robocopy", "copy-item", "cpi"}                  # they read the first places and write the last one
FIRST = {"set-content", "sc", "add-content", "ac", "out-file", "tee-object", "export-csv", "epcsv", "export-clixml"}                                    # the place first, then the text
NO_PLACE = {"-value", "-encoding", "-itemtype", "-type", "-filter", "-include", "-exclude", "-inputobject", "-m", "--mode", "--reference", "-erroraction", "-ea"}      # the word behind these is no place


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


def writes(text, cwd, shell="Bash", deep=0):
    """every place that this shell line writes to"""
    if shell == "Bash": text = re.sub(r"(<<-?\s*(['\"]?)(\w+)\2[^\n]*\n)(?:[^\n]*\n)*?\s*\3(?=\n|\Z)", r"\1", text.replace("\\\n", " "))      # the lines of a text handed over are no commands
    else: text = re.sub(r"@(['\"])\n[\s\S]*?\n\1@", "x", text.replace("`\n", " "))
    out, words, over = [], [], None
    def end(piped=()):
        nonlocal cwd, words
        v = [bare(w, shell) for w in words]; words = []
        while v and (v[0] == "timeout" or v[0] in ("{", "}", "!", "if", "then", "else", "do", "while", "until", "sudo", "command", "nohup", "time", "env", "nice") or re.fullmatch(r"\w+=.*", v[0], re.S)):
            if v[0] == "timeout": v = v[next((k for k, w in enumerate(v) if k and w[:1] != "-"), len(v)):]      # then its seconds
            v = v[1:]
        if v and v[0] == "xargs": v = [w for w in v[1:] if not w.startswith("-")] + (list(piped) or ["."])      # its places come through the pipe: the words of the command before it, or names seen from here
        if not v: return []
        name, rest = os.path.basename(v[0].replace("\\", "/")).lower().removesuffix(".exe"), v[1:]; go = lambda ws: out.extend(place(w, cwd) for w in ws)
        plain, named, skip = [], [], False
        for k, w in enumerate(rest):
            if skip: skip = False; continue
            if w.startswith("-") and len(w) > 1:
                low = w.lower(); skip = low in NO_PLACE
                if low in ("-destination", "-t", "--target-directory", "-path", "-literalpath", "-filepath") and k + 1 < len(rest): named.append((low, rest[k + 1])); skip = True
                elif low.startswith("--target-directory="): named.append(("-t", w.split("=", 1)[1]))
            else: plain.append(w)
        if name in ("cd", "pushd", "set-location", "sl", "chdir"): cwd = place((plain or [n for _, n in named] or ["~"])[0], cwd) if (plain or named or [0])[0] != "-" else cwd
        elif name == "git":
            at, i = cwd, 0
            while i < len(rest) and rest[i].startswith("-"):
                if rest[i] in ("-C", "--work-tree") and i + 1 < len(rest): at = place(rest[i + 1], at)
                elif rest[i].startswith("--work-tree="): at = place(rest[i][12:], at)
                i += 2 if rest[i] in ("-C", "-c", "--git-dir", "--work-tree") else 1
            verb = rest[i:i + 1]; more = rest[i + 1:]
            if verb and verb[0] in GIT and more[:1] not in (["list"], ["show"], ["status"]) and "--dry-run" not in more:
                if verb[0] in ("clone", "init"): t = [w for w in more if not w.startswith("-")][verb[0] == "clone":]; out.append(place(t[0], at) if t else at)
                else: out.append(at)
        elif name in ALL_: to = plain + [n for _, n in named]; go(to or (list(piped) or ["."]) * (shell == "PowerShell"))      # there its places may come through the pipe
        elif name in INTO or name in HERE:
            to = [rest[k + 1] for k, w in enumerate(rest[:-1]) if w.lower() in INTO.get(name, ()) or name == "curl" and re.fullmatch(r"-[a-zA-Z]+o", w)] + [m[1] for w in rest for m in [re.match(r"--(?:output|output-document|directory-prefix)=(.+)", w)] if m]
            if name == "ffmpeg": to = plain[-1:]
            go([w for w in to if w != "-"] or ["."] * (name in HERE and "-l" not in rest and "-t" not in rest or name == "curl" and any(re.fullmatch(r"-[a-zA-Z]*O[a-zA-Z]*|--remote-name", w) for w in rest)))
        elif name in ("tar", "bsdtar") and rest:
            how = "".join(w for w in rest[:1] + [w for w in rest[1:] if re.fullmatch(r"-[a-zA-Z]+", w)]); at = next((rest[k + 1] for k, w in enumerate(rest[:-1]) if w in ("-C", "--directory")), ".")
            if "x" in how or "--extract" in rest: go([at])
            elif re.search(r"[cru]", how) and (f := next((rest[k + 1] for k, w in enumerate(rest[:-1]) if re.fullmatch(r"-?[a-zA-Z]*f", w)), None)): go([f])
        elif name == "dd": go([w[3:] for w in rest if w.startswith("of=")])
        elif name in ("robocopy", "xcopy"): go([w for w in rest if not re.fullmatch(r"/[-\w]+(:\S*)?", w)][1:2])      # /E and the like are options there
        elif name == "cmd" and deep < 3 and rest[:1] and rest[0].lower() in ("/c", "//c", "/k", "//k"): out.extend(writes(rest[1] if len(rest) == 2 else " ".join(f"'{w}'" if " " in w else w for w in rest[1:]), cwd, "PowerShell", deep + 1))
        elif name in LAST: to = [n for o, n in named if o in ("-destination", "-t", "--target-directory")]; go(to or (plain[-1:] if len(plain) + len(named) > 1 else []))
        elif name in FIRST: go([n for _, n in named] or plain[:1])
        elif name in ("sed", "perl") and any(re.match(r"-[a-zA-Z]*i|--in-place", w) for w in rest): go(plain if any(w in ("-e", "-f") for w in rest) else plain[1:])
        elif name == "find" and any(w in ("-delete", "-exec", "-execdir", "-ok") for w in rest) and ("-delete" in rest or any(w in ALL_ for w in rest)): go(rest[:next((k for k, w in enumerate(rest) if w.startswith("-")), 0)] or ["."])
        elif name in ("bash", "sh", "zsh", "pwsh", "powershell") and deep < 3:
            for k, w in enumerate(rest[:-1]):
                if re.fullmatch(r"-\w*c|-command", w, re.I): out.extend(writes(" ".join(rest[k + 1:]) if name[0] == "p" else rest[k + 1], cwd, "PowerShell" if name[0] == "p" else "Bash", deep + 1)); break
        return plain
    came = []
    for m in re.finditer(rf"(?P<note>(?<!\S)#[^\n]*|(?<!\S)<#[\s\S]*?#>)|(?P<over>{OVER})|(?P<end>&&|\|\|?|;|&|\n|[()])|(?P<word>{WORD[shell]})|\s|[\s\S]", text):
        if m["note"]: continue                                              # words for people; an apostrophe in there opens nothing
        if m["over"]: over = m["over"]; over = None if "&" in over and over[-1].isdigit() else over
        elif m["word"] and over: w = bare(m["word"], shell); out.extend([place(w, cwd)] if ">" in over and w.lower() not in ("/dev/null", "$null", "nul") else []); over = None
        elif m["word"]: words.append(m["word"])
        elif m["end"]: now = end(came); came = came + now if m["end"] == "|" else []; over = None
    end(came); return out


def main():
    i = json.load(sys.stdin); t, ti, me, cwd = i.get("tool_name", ""), i.get("tool_input") or {}, i.get("session_id", ""), str(i.get("cwd") or os.getcwd())
    paths = [place(str(ti[k]), cwd) for k in ("file_path", "notebook_path", "path") if ti.get(k)] if t in ("Edit", "Write", "MultiEdit", "NotebookEdit") else writes(str(ti.get("command") or ""), cwd, t) if t in ("Bash", "PowerShell") else []
    if not paths: return
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "logger"))
    try:
        import logger as L
        if not L.folders(): return
    except Exception: return                                             # no notebook: nothing is acquired
    for p in paths:
        try: f = L.folder_owner(p)
        except (OSError, ValueError, RuntimeError): continue             # no path that could exist
        if f and f["owner"] != me:
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                "permissionDecisionReason": f"{f['folder']} is acquired by another session (logger folders). Do not write there: run "
                f"`python \"$HOME/.claude-plus/logger/logger.py\" duplicate \"{f['folder']}\"` and work in the copy it gives you."}}))
            return


if __name__ == "__main__": main()
