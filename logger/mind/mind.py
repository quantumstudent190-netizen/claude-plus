"""Mind: less context, nothing lost (owner 2026-12-22). One file: the hooks and the command line.

  mind.py load ITEM...        print the real text of every item in one go (put it into your own mind)
  mind.py pack NAME ITEM...   save a named set of items; use it as @NAME        mind.py packs
  mind.py windows [SESSION]   every folded chat window                          mind.py window N [WORD]   open one again
ITEM: path | path:10-80 | @pack | agent:ID (what a helper saw and said) | session:ID (its last save card) | window:N | note:N
In an Agent or SendMessage brief, lines "LOAD: ITEM; ITEM" do the same for the helper.

Hooks (settings.json, `mind.py hook`): PostToolUse = read guard; PreToolUse and SubagentStart = mind loading;
PreCompact, PostCompact, SessionStart(compact) = chat windows. While a chat is summarized, Claude still sees everything, so the
summary ends with a PACK (files for the next step + notes); it is saved as @NAME and opened again with one command. A hook that fails changes nothing (errors: mind.log)."""
import hashlib, json, os, re, sys, time
from pathlib import Path

HOME = Path(os.environ.get("MIND_HOME") or Path(__file__).resolve().parent)
CLAUDE, PLUS = Path.home() / ".claude", Path.home() / ".claude-plus"
SELF = f'python "{Path(__file__).resolve().as_posix()}"' if " " in str(Path(__file__).resolve()) else f"python {Path(__file__).resolve().as_posix()}"
SHELLS = ("Bash", "PowerShell")
LONG, HEAD, TAIL, SAME = 10000, 3500, 3500, 600     # trim shell output over LONG characters; repeats count from SAME characters
LONG_TOOL = 20000                                    # answers of other tools: later, for a page or a table is often needed whole; source code (codegraph) never
BUDGET = 80000                                       # most characters one load may bring (about 20,000 tokens)
PACK = 60000                                         # most characters a pack made during a summary may bring
PART = 8600             # characters of a pack that one hook brings (Claude Code allows 10,000)
CARD = 8600                                          # hook text is cut at 10,000 characters
BAD = re.compile(r"\b(errors?|fail(ed|ures?|s)?|warn(ings?)?|exception|traceback|fatal|denied|panic|not ok)\b", re.I)
SECRET = re.compile(r"(\.pem|\.key|\.pfx|\.p12|\.env(\.[\w-]+)?|credentials[^/]*|PERMANENT\.md|kaggle\.json|id_(rsa|ed25519))$|/\.[\w-]*signing/|/\.ssh/", re.I)


def db():
    import sqlite3                                   # here and not at the top: the hook runs before every action and mostly needs no database
    HOME.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(HOME / "mind.db", timeout=10); c.row_factory = sqlite3.Row
    c.executescript("""CREATE TABLE IF NOT EXISTS seen (who TEXT, hash TEXT, at REAL, copy TEXT, told INTEGER, PRIMARY KEY (who, hash));
        CREATE TABLE IF NOT EXISTS windows (id INTEGER PRIMARY KEY, session TEXT, path TEXT, start INTEGER, stop INTEGER, at REAL, card TEXT, summary TEXT);
        CREATE TABLE IF NOT EXISTS packs (name TEXT PRIMARY KEY, items TEXT, at REAL, notes TEXT);""")
    if "notes" not in [x["name"] for x in c.execute("PRAGMA table_info(packs)")]: c.execute("ALTER TABLE packs ADD COLUMN notes TEXT")   # databases from before 2026-12-23
    return c


def keep_copy(text):
    d = HOME / "out"; d.mkdir(exist_ok=True)
    for f in d.iterdir():
        if time.time() - f.stat().st_mtime > 2 * 86400: f.unlink(missing_ok=True)
    f = d / (hashlib.sha256(text.encode("utf-8", "replace")).hexdigest()[:16] + ".txt")
    f.write_text(text, encoding="utf-8", errors="replace")
    return f.as_posix()


# ---------- reading chats

def rows(path, start=0, stop=None):
    with open(path, "rb") as f:
        f.seek(start)
        while stop is None or f.tell() < stop:
            line = f.readline()
            if not line: break
            try: d = json.loads(line)
            except ValueError: continue
            if isinstance(d, dict): yield d


def said(d):
    """the owner's own words in one chat row, '' for anything else. Only rows the app marks as typed by a human count:
    helpers' reports, other sessions and notices are never shown as the owner's words"""
    a = d.get("attachment") if d.get("type") == "attachment" else None
    src = a if isinstance(a, dict) and a.get("type") == "queued_command" else d if d.get("type") == "user" else {}
    if (src.get("origin") or {}).get("kind") != "human" or d.get("isMeta") or d.get("isCompactSummary") or d.get("isSidechain"): return ""
    t = a.get("prompt") if src is a else (d.get("message") or {}).get("content")
    if isinstance(t, list): t = "\n".join(b.get("text", "") for b in t if isinstance(b, dict) and b.get("type") == "text")
    t = re.sub(r"<system-reminder>.*?</system-reminder>", "", str(t or ""), flags=re.S).strip()
    return "" if t.startswith(("<command-", "<local-command")) else t


def digest(path, start=0, stop=None):
    out = {"owner": [], "changed": {}, "read": {}, "plan": [], "last": "", "helpers": []}
    for d in rows(path, start, stop):
        t = said(d)
        if t: out["owner"].append(t)
        c = (d.get("message") or {}).get("content")
        for b in c if d.get("type") == "assistant" and isinstance(c, list) else []:
            if b.get("type") == "text" and b.get("text", "").strip(): out["last"] = b["text"].strip()
            if b.get("type") != "tool_use": continue
            n, i = b.get("name"), b.get("input") or {}
            p = str(i.get("file_path") or "").replace("\\", "/")
            if n in ("Edit", "Write", "NotebookEdit") and p: out["changed"][p] = out["changed"].get(p, 0) + 1
            elif n == "Read" and p: out["read"][p] = out["read"].get(p, 0) + 1
            elif n == "Agent": out["helpers"].append(str(i.get("description")))
            elif str(n).endswith("update_plan"):
                if isinstance(i.get("items"), list): out["plan"] = [[x.get("content"), x.get("status")] for x in i["items"] if isinstance(x, dict)]
                elif i.get("advance") and out["plan"]:
                    k = next((k for k, x in enumerate(out["plan"]) if x[1] == "in_progress"), None)
                    if k is not None: out["plan"][k][1] = "completed"
                    k = next((k for k, x in enumerate(out["plan"]) if x[1] == "pending"), None)
                    if k is not None: out["plan"][k][1] = "in_progress"
                else:
                    for k in i.get("done") or []:
                        if 0 < k <= len(out["plan"]): out["plan"][k - 1][1] = "completed"
                    k = i.get("start")
                    if k and 0 < k <= len(out["plan"]): out["plan"][k - 1][1] = "in_progress"
    return out


def cut(t, n): return t if len(t) <= n else t[:n] + f" [...{len(t) - n} more characters]"


def goals(session):
    """this chat's open goals from the logger, read only; [] when there is no logger"""
    f = Path(os.environ.get("MIND_LOGGER") or PLUS / "logger" / "logger.db")
    if not f.is_file(): return []
    import sqlite3; c = sqlite3.connect(f"file:{f.as_posix()}?mode=ro", uri=True, timeout=10)
    try: return [f"goal {i}: {cut(' '.join(str(m or w).split()), 300)}" for i, w, m in
                 c.execute("SELECT id, words, meaning FROM goals WHERE done IS NULL AND session=? ORDER BY id DESC LIMIT 5", (session,))]
    finally: c.close()


def pack_of(summary):
    """(name, items, notes) from the PACK block Claude wrote at the end of a summary, None when there is none"""
    lead = r"^[ \t>*`#-]*(?:\d+[.)][ \t]*)?[>*`#-]*[ \t]*"          # Claude may indent, number or bold it
    m = re.findall(rf"(?ms){lead}PACK:[ \t]*(.+?)$(.*?){lead}END PACK\b", summary or "")
    if not m: return None
    name, body = m[-1]; name = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:40] or "work"
    body = re.sub(rf"(?m){lead}LOAD:[*`]*", "LOAD:", body)
    return (name, wanted(body), re.sub(r"(?m)^[ \t]*LOAD:.*\n?", "", body).strip())


def save_pack(summary):
    """keeps what can really be opened, names what cannot; '' when the summary has no pack"""
    p = pack_of(summary)
    if not p: return ""
    name, items, notes = p; c = db(); good, size = [], 0
    for i in dict.fromkeys(items):
        try:
            if i.startswith("@"): raise ValueError(f"a pack inside a pack: {i}")
            n = sum(len(t) for _, t in one(i, c))
            if size + n > PACK: raise ValueError(f"too big for the pack ({n} characters), open only the lines you need: {i}")
            good.append(i); size += n
        except (ValueError, OSError) as x: notes += f"\n(left out: {x})"
    with c: c.execute("INSERT OR REPLACE INTO packs (name, items, at, notes) VALUES (?,?,?,?)", (name, json.dumps(good), time.time(), notes.strip()))
    c.close()
    return name


def card_text(g, wid, open_goals=()):
    top = sorted(g["read"], key=g["read"].get, reverse=True)
    head = [f"SAVE CARD (made by program from chat window {wid}; it is exact, trust it over the summary)"]
    tail = ["Open goals (logger): " + " | ".join(open_goals)] if open_goals else []
    if g["plan"]: tail.append("Plan: " + "; ".join(f"[{s}] {c}" for c, s in g["plan"]))
    if g["changed"]: tail.append("Files changed: " + ", ".join(list(g["changed"])[-40:]))
    if top: tail.append("Files read most: " + ", ".join(top[:15]))
    if g["helpers"]: tail.append("Helpers started: " + "; ".join(g["helpers"][-10:]))
    tail.append(f"Anything missing: `{SELF} window {wid} WORD` finds it in the full old chat. Never guess, never re-read files to find it. "
                f"To get files back: one `{SELF} load PATH PATH:10-80`.")
    room, own = CARD - len("\n".join(head + tail)) - 200, []
    for t in reversed(g["owner"]):                # newest first, so an overflow drops the oldest
        t = "- " + cut(t, 1200)
        if room - len(t) < 0: own.append(f"- [{len(g['owner']) - len(own)} older messages are in the window]"); break
        own.append(t); room -= len(t) + 1
    return cut("\n".join(head + (["Owner's messages, word for word, oldest first:"] + own[::-1] if own else []) + tail), CARD + 500)


# ---------- loading minds

def one(item, c, deep=0):
    """[(title, text)] for one item; an item that cannot be loaded raises ValueError with its name"""
    if item.startswith("@"):
        r = c.execute("SELECT items, notes FROM packs WHERE name=?", (item[1:],)).fetchone()
        if not r: raise ValueError(f"no pack named {item}")
        if deep > 5: raise ValueError(f"pack {item} holds itself")
        if r["notes"] is None: return [x for i in json.loads(r["items"]) for x in one(i, c, deep + 1)]
        got = [(f"notes of {item}", r["notes"] or "(none)")]
        for i in json.loads(r["items"]):             # made by a summary: a file that is gone since must not hide the others
            try: got += one(i, c, deep + 1)
            except ValueError as x: got.append((f"NOT LOADED {i}", str(x)))
        return got
    kind, _, key = item.partition(":")
    if kind == "agent":
        if not re.fullmatch(r"[\w-]+", key): raise ValueError(f"bad helper id: {item}")
        f = next((CLAUDE / "projects").glob(f"*/*/subagents/agent-{key}.jsonl"), None)
        if not f: raise ValueError(f"no helper chat for {item}")
        g = digest(f)
        return [(item, "Files it read: " + ", ".join(g["read"]) + "\nFiles it changed: " + ", ".join(g["changed"]) + "\nIts last words:\n" + g["last"])]
    if kind in ("window", "session"):
        r = c.execute("SELECT * FROM windows WHERE " + ("id=?" if kind == "window" else "session LIKE ?||'%'") + " ORDER BY id DESC", (key,)).fetchone() if key else None
        if not r: raise ValueError(f"no chat window for {item}")
        return [(item, r["card"] + "\n\nSummary:\n" + (r["summary"] or "(none)"))]
    if kind == "note":
        sys.path.insert(0, str(PLUS / "logger"))
        try: import logger
        except ImportError: raise ValueError(f"the notebook is not installed: {item}")
        n = logger.log_read([int(key)]) if key.isdigit() else None
        if not n: raise ValueError(f"no note {item}")
        return [(item, json.dumps(n, ensure_ascii=False, indent=1))]
    m = re.fullmatch(r"(.+?):(\d+)-(\d+)", item)
    p = Path(os.path.expandvars(os.path.expanduser(m[1] if m else item)))
    if SECRET.search(p.as_posix()) or SECRET.search(p.resolve().as_posix()): raise ValueError(f"secret file, never loaded: {item}")
    if not p.is_file(): raise ValueError(f"no such file: {item}")
    raw = p.read_bytes()
    if b"\0" in raw[:4000]: raise ValueError(f"not a text file: {item}")
    lines = raw.decode("utf-8", "replace").splitlines()
    a, b = (int(m[2]), int(m[3])) if m else (1, len(lines))
    if m and not 1 <= a <= b: raise ValueError(f"bad line range: {item}")
    if a > max(len(lines), 1): raise ValueError(f"{item}: the file has only {len(lines)} lines")
    return [(f"{p.as_posix()} lines {a}-{min(b, len(lines))} of {len(lines)}", "\n".join(f"{n}\t{t}" for n, t in enumerate(lines[a - 1:b], a)))]


def load(items):
    c = db(); parts, wrong, got = [], [], set()
    for i in items:
        try:
            for title, text in one(i, c):
                if title not in got: got.add(title); parts.append((title, text))
        except ValueError as e: wrong.append(str(e))
    c.close()
    if wrong: raise ValueError("; ".join(wrong))
    size = sum(len(t) for _, t in parts)
    if size > BUDGET:
        raise ValueError(f"{size} characters is over the limit of {BUDGET}; use line ranges. Biggest: "
                         + ", ".join(f"{t} = {len(x)}" for t, x in sorted(parts, key=lambda p: -len(p[1]))[:3]))
    return "\n\n".join(f"===== {t} =====\n{x}" for t, x in parts)


def wanted(prompt):
    return [i.strip().strip("`\"'") for l in re.findall(r"(?m)^[ \t]*LOAD:[ \t]*(.+)$", prompt) for i in l.split(";") if i.strip()]


# ---------- hooks

def say(event, **k): print(json.dumps({"hookSpecificOutput": {"hookEventName": event, **k}}))


def who(e): return str(e.get("session_id")) + "/" + str(e.get("agent_id") or "")


def text_of(r):
    """the text of a tool result, None when it holds anything but text"""
    if isinstance(r, str): return r
    if isinstance(r, list) and r and all(isinstance(b, dict) and b.get("type") == "text" for b in r): return "\n".join(b.get("text", "") for b in r)
    return None


def guard(e):
    tool, r = e.get("tool_name", ""), e.get("tool_response")
    shell = tool in SHELLS
    if shell:
        if not isinstance(r, dict) or r.get("isImage") or r.get("interrupted") or r.get("persistedOutputPath") or r.get("backgroundTaskId"): return
        text = r.get("stdout") or ""
    elif tool.startswith("mcp__"): text = text_of(r) or ""
    else: return                                     # Read already has its own "unchanged" answer
    cmd = str((e.get("tool_input") or {}).get("command", ""))
    if len(text) < SAME or "#full" in cmd or "mind.py" in cmd: return
    h = hashlib.sha256((tool + "\0" + text + "\0" + str(r.get("stderr") if shell else "")).encode("utf-8", "replace")).hexdigest()
    c = db()
    with c:
        old = c.execute("SELECT * FROM seen WHERE who=? AND hash=?", (who(e), h)).fetchone()
        if old and not old["told"]:                  # told once, then full again: old results can be gone from the chat
            c.execute("UPDATE seen SET told=1 WHERE who=? AND hash=?", (who(e), h))
            new = (f"[Same output as {int((time.time() - old['at']) / 60)} min ago in this chat, nothing changed ({len(text)} characters). "
                   f"It starts: {text[:120]!r}. No longer visible? Run it once more, or: {SELF} load {old['copy']}]")
        else:
            copy = keep_copy(text)
            c.execute("INSERT OR REPLACE INTO seen VALUES (?,?,?,?,0)", (who(e), h, time.time(), copy))
            if len(text) <= (LONG if shell or tool.startswith("mcp__logger__") else LONG_TOOL) or "codegraph" in tool: return   # a fold opened with all its notes can be 200,000
            mid = text[HEAD:-TAIL]; bad = [cut(l.strip(), 300) for l in mid.splitlines() if BAD.search(l)]
            new = (text[:HEAD] + f"\n[... {len(mid)} characters left out. Everything: {copy} (load a part with {SELF} load {copy}:10-80" + (", or add #full to the command)" if shell else ")")
                   + (f". {len(bad)} left-out lines speak of errors or warnings" + (", the first 40" if len(bad) > 40 else "") + ":\n" + "\n".join(bad[:40]) + "\n" if bad else "") + "]\n" + text[-TAIL:])
    if len(new) >= len(text): return
    say("PostToolUse", updatedToolOutput={**r, "stdout": new} if shell else new)


def before(e):
    text = deliver(e)
    if text: say("PreToolUse", additionalContext=text)
    elif e.get("tool_name") in ("Agent", "SendMessage"): brief(e)


def brief(e):
    i = e.get("tool_input") or {}; key = "prompt" if e.get("tool_name") == "Agent" else "message"
    items = wanted(i[key]) if isinstance(i.get(key), str) else []
    if not items:
        if e.get("tool_name") != "Agent" or e.get("permission_mode") == "auto" or not isinstance(i.get(key), str) or not (HOME / "model").is_dir(): return
        sys.path.insert(0, str(Path(__file__).parent)); import recall
        got = recall.files(i[key], str(e.get("session_id")), 1.2) if recall.usable(i[key]) else []
        if got: say("PreToolUse", updatedInput={**i, key: i[key] + "\n\nFiles that jobs like this one needed before (a guess, look before you rely on it): " + "; ".join(got)})
        return
    try: text = load(items)
    except ValueError as x: return say("PreToolUse", permissionDecision="deny", permissionDecisionReason=f"LOAD line: {x}. Fix it and send again.")
    if e.get("permission_mode") == "auto": return    # auto mode has checked the brief as written, so the helper loads it itself (SubagentStart)
    say("PreToolUse", updatedInput={**i, key: i[key] + "\n\nLOADED FOR YOU (real text, read just now; do not read these files again):\n" + text})


def compact(e):
    if e.get("agent_id"): return forget(e)
    path = e["transcript_path"]; c = db()
    stop = os.path.getsize(path) if os.path.isfile(path) else 0       # a chat copied a moment ago has no file yet: it still gets its pack
    with c:
        r = c.execute("SELECT MAX(stop) m FROM windows WHERE path=?", (path,)).fetchone()
        start = r["m"] if r["m"] and r["m"] <= stop else 0
        n = c.execute("INSERT INTO windows (session, path, start, stop, at) VALUES (?,?,?,?,?)", (e["session_id"], path, start, stop, time.time())).lastrowid
        c.execute("UPDATE windows SET card=? WHERE id=?", (card_text(digest(path, start, stop) if stop else digest(os.devnull), n, goals(e["session_id"])), n))
    print("A program already saves the owner's exact messages, the files and the plan, and the full chat stays searchable. So do not repeat those. "
          "Keep: the goal, every decision with its reason, exact numbers, names, paths and commands still needed, what was proved and how, "
          "what failed and why, what is unproved, promises to the owner, running jobs and helpers, and the very next step. "
          "Leave out: file contents, long outputs, finished side steps.")
    if os.environ.get("MIND_PACK") == "0": return     # packs off
    print("Then end the summary with a work pack. Only you can write it, because you still see everything. A program saves it and opens its files again right after the summary. Exactly this form, plain text, no code fence:\n"
          "PACK: short-name-of-the-issue\n"
          "LOAD: C:/full/path/file.py:10-80; C:/full/path/other.md\n"
          "- up to 12 short notes: where you stopped, what you just learned, traps, what to check, the exact next step\n"
          "END PACK\n"
          f"LOAD holds only real files that the next steps need, the most needed first, with the line ranges that matter and at most {PACK} characters in all. "
          "Never logs, outputs, secrets or files you are done with. Nothing needed: leave the LOAD line out. Same issue as an earlier pack: use its name again.")


def forget(e):
    c = db()
    with c: c.execute("DELETE FROM seen WHERE who=? OR at<?", (who(e), time.time() - 7 * 86400))
    if not e.get("agent_id"): (PLUS / "hooks" / f"card-{str(e.get('session_id'))[:12]}").unlink(missing_ok=True)


def folded(e):
    if e.get("agent_id"): return
    c = db()
    name = save_pack(e.get("compact_summary"))
    if not name and "PACK:" in (e.get("compact_summary") or ""): trouble("PostCompact: a pack that could not be read")
    drop(e["session_id"])
    if name: lay_out(name, e["session_id"])
    with c: c.execute("UPDATE windows SET summary=? WHERE id=(SELECT MAX(id) FROM windows WHERE session=?)", (e.get("compact_summary"), e["session_id"]))


def back(e):
    forget(e)
    r = db().execute("SELECT card FROM windows WHERE session=? ORDER BY id DESC", (e["session_id"],)).fetchone()
    if r: print(r["card"])


def trouble(text):
    HOME.mkdir(parents=True, exist_ok=True)
    with open(HOME / "mind.log", "a", encoding="utf-8") as f: f.write(f"{time.strftime('%F %T')} {text}\n")


def waiting(session): return sorted(HOME.glob("pack-" + re.sub(r"[^A-Za-z0-9-]", "", str(session)) + ".*"))


def drop(session):
    for f in waiting(session): f.unlink(missing_ok=True)


def lay_out(name, session):
    """cuts a pack into parts, because one hook can bring only 10,000 characters. A piece of a file is kept as its line numbers, so it is read fresh when it comes"""
    parts, size = [[]], 0
    for title, body in one("@" + name, db()):
        m = re.fullmatch(r"(.+) lines (\d+)-\d+ of \d+", title); first = int(m[2]) if m else 0
        lines, at = body.split("\n"), 0
        while at < len(lines):
            stop, n = at + 1, len(lines[at])
            while stop < len(lines) and n + len(lines[stop]) + 1 <= PART: n += len(lines[stop]) + 1; stop += 1
            if size + n + len(title) > PART and parts[-1]: parts.append([]); size = 0
            size += n + len(title) + 20
            parts[-1].append({"item": f"{m[1]}:{first + at}-{first + stop - 1}"} if m else {"title": title, "text": "\n".join(lines[at:stop])})
            at = stop
    base = "pack-" + re.sub(r"[^A-Za-z0-9-]", "", str(session))
    for n, pieces in enumerate(parts, 1): (HOME / f"{base}.{n:02}").write_text(json.dumps({"name": name, "n": n, "of": len(parts), "pieces": pieces}), encoding="utf-8")


def deliver(e):
    """one part of the pack comes by itself with each action, and up to three with a message. The summary reaches a program only after
    SessionStart has run, so SessionStart cannot bring it; and a note saying "load your pack" can be ignored."""
    if e.get("agent_id"): return ""
    for f in waiting(e.get("session_id")):
        mine = f.with_name(f"taken-{f.name}")
        try: os.rename(f, mine)                       # hooks run side by side: a part goes to the one that moves it first
        except OSError: continue
        part = json.loads(mine.read_text(encoding="utf-8")); mine.unlink()
        if "load @" + part["name"] in str((e.get("tool_input") or {}).get("command", "")): drop(e["session_id"]); return ""
        text = ""
        for x in part["pieces"]:
            try: title, body = one(x["item"], None)[0] if "item" in x else (x["title"], x["text"])
            except ValueError as y: title, body = "NOT LOADED " + x["item"], str(y)
            text += f"\n\n===== {title} =====\n{body}"
        more = "" if part["of"] == 1 else (f" This is part {part['n']} of {part['of']}: all parts belong to the same job. The others come with this message or with your next actions. "
                                           f"Before you answer or finish, check that you have every part from 1 to {part['of']}; if not, run: {SELF} load @{part['name']} (or read the files its notes name).")
        return cut(f"YOUR WORK PACK @{part['name']}: written during the summary, while everything was still in view. Files are as they are now; do not search for or re-read these lines.{more}{text}", 9800)
    return ""


def first(e):
    """is this the first message of a chat? Later ones get no file names: Claude has its files open by then"""
    try:
        if os.path.getsize(e["transcript_path"]) > 2_000_000: return False
        with open(e["transcript_path"], encoding="utf-8", errors="replace") as f: return not any('"type":"assistant"' in l.replace('": "', '":"') for l in f)
    except (OSError, KeyError, TypeError): return True


def message(e):
    text = deliver(e)
    if not text and sys.argv[2:] == [] and (HOME / "model").is_dir():      # old notes that fit, when `recall.py install` was run
        sys.path.insert(0, str(Path(__file__).parent)); import recall
        ask = str(e.get("prompt") or ""); text = recall.ask(ask, str(e.get("session_id")))
        if first(e) and recall.usable(ask) and (got := recall.files(ask, str(e.get("session_id")))):
            text = (text + "\n\n" if text else "") + "FILES THAT REQUESTS LIKE THIS ONE NEEDED BEFORE (a guess by a small model on this PC; often one of them is right, so look at a name before you open it): " + "; ".join(got)
    if text: say("UserPromptSubmit", additionalContext=text)


def helper(e):
    say("SubagentStart", additionalContext=f"If your brief has LOAD: lines and no 'LOADED FOR YOU' part, your first step is one command: {SELF} load ITEM ITEM "
        "(each item in quotes). It prints all those files at once, so do not open them one by one.")


HOOKS = {"PostToolUse": guard, "PreToolUse": before, "UserPromptSubmit": message, "PreCompact": compact, "PostCompact": folded, "SessionStart": back, "SubagentStart": helper}


def main(a):
    if a[:1] == ["hook"]:
        e = {}
        try: e = json.load(sys.stdin); HOOKS[e["hook_event_name"]](e)
        except Exception as x:
            try:
                trouble(f"{e.get('hook_event_name')} {type(x).__name__}: {x}")
            except OSError: pass
        return 0
    try:
        if a[:1] == ["load"] and a[1:]: print(load(a[1:]))
        elif a[:1] == ["pack"] and len(a) > 2:
            load(a[2:]); c = db()
            with c: c.execute("INSERT OR REPLACE INTO packs (name, items, at) VALUES (?,?,?)", (a[1].lstrip("@"), json.dumps(a[2:]), time.time()))
            print(f"saved @{a[1].lstrip('@')}")
        elif a == ["packs"]:
            for r in db().execute("SELECT * FROM packs ORDER BY at DESC"): print("@" + r["name"], time.strftime("%F %H:%M", time.localtime(r["at"])), "(made by a summary)" if r["notes"] is not None else "", *json.loads(r["items"]))
        elif a[:1] == ["windows"]:
            for r in db().execute("SELECT * FROM windows WHERE session LIKE ?||'%' ORDER BY id DESC LIMIT 40", (a[1] if a[1:] else "",)):
                print(r["id"], time.strftime("%F %H:%M", time.localtime(r["at"])), r["session"][:12], f"{(r['stop'] - r['start']) // 1024} KB")
        elif a[:1] == ["window"] and a[1:]:
            if not a[2:]: print(load([f"window:{a[1]}"])); return 0
            r = db().execute("SELECT * FROM windows WHERE id=?", (a[1],)).fetchone()
            if not r: raise ValueError(f"no window {a[1]}")
            word, n = " ".join(a[2:]).lower(), 0
            for d in rows(r["path"], r["start"], r["stop"]):
                if d.get("type") not in ("user", "assistant"): continue
                c = (d.get("message") or {}).get("content")
                for b in c if isinstance(c, list) else [{"text": c}]:
                    if not isinstance(b, dict): continue
                    t = str(b.get("text") or b.get("content") or b.get("input") or ""); at = t.lower().find(word)
                    if at >= 0 and n < 12: n += 1; print(f"--- {d.get('timestamp', '')[:19]} {d['type']} {b.get('name', '')}\n{t[max(0, at - 300):at + 900]}")
            print(f"{n} found" + (" (first 12 shown)" if n == 12 else ""))
        else: print(__doc__); return 2
    except ValueError as x: print(f"NOT LOADED: {x}", file=sys.stderr); return 1
    return 0


if __name__ == "__main__":
    for s in (sys.stdout, sys.stdin, sys.stderr): s.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv[1:]))
