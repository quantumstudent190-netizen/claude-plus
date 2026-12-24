"""Which files will this request need? Learned from this PC's own chats: every past request, and the files that were then really used.
Measured on real chats (requests it had not seen): the first message of a chat gets a right file in 55% of cases, from three names. Later
messages: 12%, so it stays silent there. A helper's brief gets names only when it is very sure. Only names and paths, never the text of a file."""
import collections, json, os, re, time
from pathlib import Path

DAYS, MOST, NEAR, LEAST = 14, 1500, 12, .3                 # days of chats; requests kept; similar ones that count; how similar at least
ENDS = r"(?:py|js|mjs|ts|tsx|jsx|rs|md|html|ps1|json|css|yml|toml|sh|lua|lean|c|h|cpp|cs|go|java|rb|php|swift|kt|sql)"
PATH = re.compile(r"(?<![\w/])((?:[A-Za-z]:[\\/]|~/|/)?(?:[\w.@+-]+[\\/])*[\w.@+-]+\." + ENDS + r")\b")
SKIP = re.compile(r"/(Temp|tmp|jobs|backups|node_modules|tasks|\.git|sessions)/|/(CLAUDE|MEMORY|PERMANENT)\.md$|\.claude\.json$|settings(\.local)?\.json$|secret|token|credential|\.env", re.I)
HOME_DIR = str(Path.home()).replace("\\", "/")


def place(p, folder):
    """the whole path of what a command calls p, when it runs in folder"""
    p = p.replace("\\", "/")
    if os.name == "nt": p = re.sub(r"^/([a-z])(?=/|$)", lambda m: m[1].upper() + ":", p)
    if p == "~" or p.startswith("~/"): p = HOME_DIR + p[1:]
    return os.path.normpath(p if re.match(r"[A-Za-z]:|/", p) else (folder or "") + "/" + p).replace("\\", "/")


def full(p, folder):
    p = place(p, folder)
    return p if not SKIP.search(p) and os.path.isfile(p) else None


def used(call, folder):
    """the files that one tool call names"""
    i = call.get("input") or {}; text = str(i.get("file_path") or "")
    if not text:
        text = str(i.get("command") or "")[:4000]; m = re.search(r"\bcd\s+[\"']?([^\s\"'&;]+)", text)
        if m: folder = place(m[1], folder)
    return {f for p in set(PATH.findall(text)) if (f := full(p, folder))}


def usable(t): return len(t) >= 25 and not t.startswith(("<", "[SYSTEM", "This session is"))


def scan(projects, old):
    """reads what is new in the chats since `old`; {files: {path: {off, ask, got, at, cwd}}, jobs: [{at, ask, files, chat}]}"""
    now = time.time(); state = old or {"files": {}, "jobs": []}; jobs = state["jobs"]
    for f in [*projects.glob("*/*.jsonl"), *projects.glob("*/*/subagents/agent-*.jsonl")]:
        try: st = f.stat()
        except OSError: continue
        if now - st.st_mtime > DAYS * 86400: continue
        k = str(f); s = state["files"].get(k) or {"off": 0, "ask": "", "got": [], "at": "", "cwd": ""}; helper = "subagents" in f.parts
        if st.st_size <= s["off"]: continue
        chat = f.parts[-3] if helper else f.stem
        with open(f, "rb") as h:
            h.seek(s["off"])
            for raw in h:
                if not raw.endswith(b"\n"): break                    # half a line: next time
                s["off"] += len(raw)
                if raw[:20] == b'{"type":"api-request' or not (b'"tool_use"' in raw or b'"user"' in raw or b'"human"' in raw): continue
                try: e = json.loads(raw)
                except ValueError: continue
                s["cwd"] = (e.get("cwd") or s["cwd"]).replace("\\", "/"); a = e.get("attachment") or {}; c = (e.get("message") or {}).get("content")
                if (e.get("origin") or a.get("origin") or {}).get("kind") == "human" or helper and not s["ask"] and e.get("type") == "user":
                    if s["got"] and usable(s["ask"]): jobs.append({"at": s["at"], "ask": s["ask"], "files": s["got"], "chat": chat})
                    t = a.get("prompt") or c; t = t if isinstance(t, str) else " ".join(x.get("text", "") for x in t or [] if isinstance(x, dict))
                    s.update(ask=t[:1500], got=[], at=e.get("timestamp") or "")
                elif e.get("type") == "assistant" and isinstance(c, list):
                    for x in c:
                        if x.get("type") == "tool_use": s["got"] += sorted(used(x, s["cwd"]) - set(s["got"]))[:40]
        if helper and s["got"] and usable(s["ask"]) and now - st.st_mtime > 600: jobs.append({"at": s["at"], "ask": s["ask"], "files": s["got"], "chat": chat}); s["got"] = []
        state["files"][k] = s; time.sleep(0)
    state["files"] = {k: v for k, v in state["files"].items() if os.path.exists(k)}
    jobs.sort(key=lambda j: j["at"]); del jobs[:-MOST]
    return state


def pick(jobs, close, text, sure=0.0, n=3):
    """up to n files for a new request. close[i] = how much past request i is like it. A file that is best in both looks scores 2"""
    like, last = collections.Counter(), collections.Counter()
    for i in sorted(range(len(jobs)), key=lambda i: -close[i])[:NEAR]:
        if close[i] < LEAST: break
        for f in jobs[i]["files"]: like[f] += float(close[i]) ** 3
    for a, j in enumerate(reversed(jobs[-6:])):
        for f in j["files"]: last[f] += .7 ** a
    top = lambda c: max(c.values(), default=1) or 1; low = text.lower()
    score = {f: like[f] / top(like) + last[f] / top(last) for f in {*like, *last}}
    good = [f for f in sorted(score, key=lambda f: (-score[f], f)) if score[f] > sure and os.path.basename(f).lower() not in low and os.path.isfile(f)]
    return good[:n]
