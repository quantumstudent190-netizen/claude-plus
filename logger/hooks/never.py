"""What the owner forbade in this project, word for word, in front of Claude whenever work starts: at the start of a chat, after a summary, at every new step
of the task list, and for every helper. Old code and Claude's own plan are no proof that something is wanted (2026-12-24: a chat improved a part that ran
programs, one month after "we would never run it"). A small model could not judge this (it scored .2 for real cases, .5 for harmless work), so Claude judges.
  never.py find WORD          every sentence of the owner in this project's chats with exactly that word or phrase (never, don't, ...): pick the lasting ones
  never.py add "WORDS"        only words the owner really wrote are taken
  never.py drop N "WORDS"     the owner took number N back; WORDS: how they said it
  never.py list
All with --project FOLDER for another project than the one you are in; --from FOLDER: the words were written in that older project."""
import contextlib, glob, json, os, re, sys, time
HOME = os.path.join(os.path.expanduser("~"), ".claude", "projects")


def folder(cwd): return os.path.join(HOME, re.sub(r"[^A-Za-z0-9]", "-", os.path.abspath(cwd)))
def flat(t): return re.sub(r"\s+", " ", t).strip()


def load(d):
    try:
        with open(os.path.join(d, "never.json"), encoding="utf-8") as f: return json.load(f)
    except (OSError, ValueError): return []


@contextlib.contextmanager
def alone(d):
    """one writer at a time, from reading the list to writing it; a lock older than 10 seconds was left by a crash"""
    f, end = os.path.join(d, "never.lock"), time.time() + 20
    while True:
        try: os.close(os.open(f, os.O_CREAT | os.O_EXCL)); break
        except OSError:
            with contextlib.suppress(OSError):
                if time.time() - os.path.getmtime(f) > 10: os.remove(f)
            if time.time() > end: sys.exit("not saved: another chat holds the list. Try again.")
            time.sleep(.02)
    try: yield
    finally:
        with contextlib.suppress(OSError): os.remove(f)


def save(d, L):
    p = os.path.join(d, "never.json")
    with open(p + ".tmp", "w", encoding="utf-8") as f: json.dump(L, f, ensure_ascii=False, indent=1)
    for left in range(100, -1, -1):
        try: return os.replace(p + ".tmp", p)
        except PermissionError:                                           # Windows: somebody reads it this instant
            if not left: raise
            time.sleep(.02)


def owner(d):
    """(day, text) of each message the owner typed in this project's chats, oldest first"""
    from places import owner_text
    out = {}
    for p in glob.glob(os.path.join("\\\\?\\" + os.path.abspath(d) if os.name == "nt" and not d.startswith("\\\\") else d, "*.jsonl")):
        with open(p, encoding="utf-8", errors="replace") as h:
            for l in h:
                if '"user"' not in l or '"tool_result"' in l[:3000]: continue
                try: e = json.loads(l)
                except ValueError: continue
                if e.get("type") != "user" or e.get("isMeta") or e.get("isSidechain"): continue
                t = flat(owner_text((e.get("message") or {}).get("content")) or "")
                if t and not t.startswith(("<", "[", "Stop hook", "This session is", "Base directory")): out.setdefault(t, str(e.get("timestamp", ""))[:10])
    return sorted((day, t) for t, day in out.items())


def text(L, intro): return intro + "\n" + "\n".join(f'- {x["day"]}: "{x["words"]}"' for x in L)


def hook(ev):
    d = os.path.dirname(ev.get("transcript_path") or ""); L = load(d); what = ev.get("hook_event_name"); i = ev.get("tool_input") or {}
    if not L or not d: return ""
    if what == "PreToolUse":
        if not (i.get("items") or i.get("advance") or i.get("start") or i.get("todos") or i.get("subject") or i.get("status") == "in_progress"): return ""      # only ticking off
        return text(L, "BEFORE THIS STEP: which line of the goal does it serve, and does it go against one of these orders of the owner? If it does, or if no line fits: leave it. "
                       "Old code, an old test or your own plan is no proof that it is wanted.")
    return text(L, "THE OWNER FORBADE THIS IN THIS PROJECT (their own words; they hold until the owner takes them back):")


def main(a):
    if not a:
        ev = json.load(sys.stdin); say = hook(ev)
        if say: print(json.dumps({"hookSpecificOutput": {"hookEventName": ev["hook_event_name"], "additionalContext": say}}))
        return
    d = src = folder(os.getcwd())
    if "--project" in a: i = a.index("--project"); d = src = folder(a[i + 1]); del a[i:i + 2]
    if "--from" in a: i = a.index("--from"); src = folder(a[i + 1]); del a[i:i + 2]
    for x in (d, src):
        if not os.path.isdir(x): sys.exit(f"no chats of this project: {x}")
    L, cmd = load(d), a[0]
    said = lambda w: next((day for day, t in owner(src) if flat(w).lower() in t.lower()), None)
    if cmd == "find" and len(a) == 2 and flat(a[1]):
        for day, t in owner(src):
            for s in re.split(r"(?<=[.!?])\s+", t):
                if 12 < len(s) < 500 and flat(a[1]).lower() in flat(s).lower(): print(day, s[:300])
    elif cmd == "add" and len(a) == 2 and len(flat(a[1])) >= 12:
        w = flat(a[1]); day = said(w)
        if not day: sys.exit("refused: the owner did not write these words in this project's chats. Copy them from never.py find.")
        with alone(d):
            L = load(d)
            if all(x["words"].lower() != w.lower() for x in L): L.append({"day": day, "words": w}); save(d, sorted(L, key=lambda x: x["day"]))
        print(f"{len(L)} orders on the list")
    elif cmd == "drop" and len(a) == 3 and a[1].isdigit() and 1 <= int(a[1]) <= len(L):
        if len(flat(a[2])) < 8 or not said(a[2]): sys.exit("refused: only the owner takes an order back; give their exact words.")
        gone = L[int(a[1]) - 1]
        with alone(d): save(d, [x for x in load(d) if x != gone])
        print("taken back:", gone["words"])
    elif cmd == "list": print("\n".join(f'{n}. {x["day"]}: "{x["words"]}"' for n, x in enumerate(L, 1)) or "nothing on the list")
    else: sys.exit(__doc__)


if __name__ == "__main__":
    for s in (sys.stdout, sys.stderr): s.reconfigure(encoding="utf-8", errors="replace")
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); main(sys.argv[1:])
