"""The full log of Claude+: what every part did, and what did not happen. run.py writes it; nothing leaves this PC.
full_log.py              the programs beside the chats and the long jobs, then each part: how often it ran, spoke, stopped something, failed, was cut off or was switched off
full_log.py last [N]     the newest N lines (40)
full_log.py problems     only what went wrong or did not happen
full_log.py PART [N]     the newest lines of one part, such as mind
Switch it off:  python "$HOME/.claude-plus/setup.py" off full_log"""
import json, os, re, sys, time
from pathlib import Path
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "hooks"))
try: from say import T      # the person's language (hooks/say.py)
except ImportError: T = lambda text, *x: re.sub(r"\{(\d)\}", lambda m: str(x[int(m[1])]), text)      # this file alone: English
PLUS = Path(__file__).resolve().parent.parent; F = PLUS / "logger/full.log"; LIMIT = 4 << 20
LISTENS = {"wake"}                                                        # waits for days on purpose; it ends with the chat
SECRET = re.compile(r"-----BEGIN[^-]+-----.*|\b(sk|pk|rk|ghp|gho|ghs|github_pat|glpat|xox[a-z]|AKIA|AIza|ya29|eyJ)[-_\w.]{12,}|((?:pass(?:word|wd)?|secret|token|api[-_ ]?key|authorization|cookie|bearer)[\"']?\s*[:= ]\s*[\"']?(?:(?:bearer|basic|token)\s+)?)[^\s\"',;]{4,}|\b[A-Za-z0-9+/_-]*(?=[A-Za-z0-9+/_-]{40})(?=[^\s]*\d)(?=[^\s]*[A-Z])[A-Za-z0-9+/_-]{40,}", re.I | re.S)
clean = lambda t: SECRET.sub(lambda m: (m[2] or "") + "[hidden]", " ".join(str(t).split())[:2000])[:240]


def write(**line):
    """one line; never a reason for a part to fail"""
    try:
        if F.exists() and F.stat().st_size > LIMIT: os.replace(F, F.with_suffix(".old.log"))
        with open(F, "a", encoding="utf-8", errors="replace") as f: f.write(json.dumps({"at": round(time.time(), 2), **line}, ensure_ascii=False) + "\n")
    except OSError: pass


def lines():
    out = []
    for f in (F.with_suffix(".old.log"), F):
        try: t = f.read_text(encoding="utf-8", errors="replace")
        except OSError: continue
        for l in t.splitlines():
            try: out.append(json.loads(l))
            except ValueError: pass                                       # half a line: the PC went off just then
    ended = {x["id"] for x in out if x["what"] != "start"}; now = time.time()
    return [{**x, "what": "listens" if x["part"] in LISTENS else "cut off" if now - x["at"] > 60 else "running"} if x["what"] == "start" else x for x in out if x["what"] != "start" or x["id"] not in ended]


def due():
    """{part: events it belongs to}, from the list Claude Code itself reads"""
    d = {}
    try: hooks = json.loads((PLUS / "plugin/hooks/hooks.json").read_text(encoding="utf-8"))["hooks"]
    except (OSError, ValueError, KeyError): return d
    for ev, groups in hooks.items():
        for g in groups:
            for h in g["hooks"]:
                for p in re.findall(r"([\w-]+)\.py", h["command"].split("run.py", 1)[-1]): d.setdefault(p, {}).setdefault(ev, g.get("matcher") or "")
    return d


# the sign-in bridge and the hidden browser keep none: their errors go to Claude, in the chat that used them
# the programs that run beside the chats keep a log of their own; here is only whether they run, and their last word. name: (its script or exe, its log, its off mark, must it always run?)
SWITCH = Path.home() / ".claude/claude-switch"
BESIDE = {"account switcher": ("claude-account-switcher/app/", SWITCH / "tray.log", None, True), "PC watchdog": ("watchdog/watchdog.py", PLUS / "watchdog/watchdog.log", PLUS / "watchdog/no", True),
          "sign-in bridge": ("obscura-sync/server.py", None, PLUS / "browser/no", False), "hidden browser": ("gunwale/gunwale.js", None, PLUS / "browser/no", False)}


def beside(cmdlines=None):
    """[(name, state, last word)]; long jobs, Kaggle runs included, come from the job list"""
    if cmdlines is None:
        try: import psutil; cmdlines = [" ".join((p.info["cmdline"] or [])[:3]) for p in psutil.process_iter(["name", "cmdline"]) if re.match(r"python|node", p.info["name"] or "", re.I)]      # a shell that only names it does not count
        except ImportError: cmdlines = None
    out = []
    for name, (script, log, off, always) in BESIDE.items():
        there = {"account switcher": SWITCH, "PC watchdog": PLUS / "watchdog"}.get(name, PLUS).exists()
        runs = None if cmdlines is None else any(script in c.replace("\\", "/") for c in cmdlines)
        state = "running" if runs else "off" if off and off.exists() else "not known (needs psutil)" if runs is None else "NOT RUNNING" if always and there else "rests until needed"
        try: word = [l for l in log.read_text(encoding="utf-8", errors="replace").splitlines() if l.strip()][-1]
        except (OSError, IndexError, AttributeError): word = ""
        out.append((name, state, clean(word)[:110]))
    try: jobs = json.loads((PLUS / "jobs/registry.json").read_text(encoding="utf-8"))
    except (OSError, ValueError): jobs = {}
    for n, j in sorted(jobs.items(), key=lambda x: x[1].get("started", ""))[-8:]:
        try: end = (PLUS / f"jobs/{n}.exit").read_text().strip()
        except OSError: end = None
        out.append((f"job {n}", "not ended" if end is None else "done" if end == "0" else f"FAILED ({end})", f"started {j.get('started', '')}"))
    return out


BAD = ("failed", "cut off", "missing")
def tell(x): return f"{time.strftime('%m-%d %H:%M:%S', time.localtime(x['at']))}  {x['part']:14} {x['what']:8} {x.get('event', ''):16} {x.get('tool', '')[:22]:22} {x.get('ms', ''):>6}  {x.get('text', '')}".rstrip()


def never(all_):
    """parts that belong to an event which took place, and that left no line at all"""
    seen = {(x["part"], x.get("event")) for x in all_}; took = {(x.get("event"), x.get("tool") or "") for x in all_}
    return [(p, ev) for p, evs in due().items() for ev, m in evs.items() if (p, ev) not in seen and any(e == ev and (m in ("", "*") or re.fullmatch(m, t)) for e, t in took)]


def main(a):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace"); all_ = lines(); n = next((int(x) for x in a if x.isdigit()), 40)
    if a[:1] == ["last"]: print("\n".join(map(tell, all_[-n:])) or T("nothing yet")); return
    if a[:1] == ["problems"]:
        print("\n".join([tell(x) for x in all_ if x["what"] in BAD][-n:]) or T("nothing failed"))
        off = sorted({x["part"] for x in all_ if x["what"] == "off"}); off and print((T("switched off, so it did not run:") + " ") + ", ".join(off))
        for n, state, word in beside():
            if state.isupper() or state.startswith("FAILED"): print(f"{n}: {state}  {word}".rstrip())
        for p, ev in never(all_): print(T("did not run although it should: {0} ({1})", p, ev))
        return
    if a: print("\n".join([tell(x) for x in all_ if x["part"] == a[0]][-n:]) or T("no line of {0}", a[0])); return
    for n, state, word in beside(): print(f"{n:24}{state:22}{word}".rstrip())
    if not all_: print(T("nothing yet")); return
    print()
    print(f"since {time.strftime('%Y-%m-%d %H:%M', time.localtime(all_[0]['at']))}\n{'part':16}{'ran':>7}{'spoke':>7}{'stopped':>9}{'failed':>8}{'cut off':>9}{'off':>6}{'middle ms':>11}  last")      # plain: the columns of a table
    for p in sorted({x["part"] for x in all_} | set(due())):
        mine = [x for x in all_ if x["part"] == p]; k = lambda w: sum(x["what"] == w for x in mine); ms = sorted(x["ms"] for x in mine if "ms" in x)
        print(f"{p:16}{sum(x['what'] in ('quiet', 'spoke', 'stopped', 'failed') for x in mine):7}{k('spoke'):7}{k('stopped'):9}{k('failed'):8}{k('cut off'):9}{k('off') + k('missing'):6}{ms[len(ms) // 2] if ms else '-':>11}  {time.strftime('%m-%d %H:%M', time.localtime(mine[-1]['at'])) if mine else 'never'}")


if __name__ == "__main__": main(sys.argv[1:])
