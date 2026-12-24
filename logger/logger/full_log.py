"""The full log of Claude+: what every part did, and what did not happen. run.py writes it; nothing leaves this PC.
full_log.py              each part: how often it ran, spoke, stopped something, failed, was cut off or was switched off
full_log.py last [N]     the newest N lines (40)
full_log.py problems     only what went wrong or did not happen
full_log.py PART [N]     the newest lines of one part, such as goal_gate
Switch it off:  python ~/.claude-plus/setup.py off full_log"""
import json, os, re, sys, time
from pathlib import Path
PLUS = Path(__file__).resolve().parent.parent; F = PLUS / "logger/full.log"; LIMIT = 4 << 20
LISTENS = {"wake"}                                                        # waits for days on purpose; it ends with the chat
SECRET = re.compile(r"-----BEGIN[^-]+-----.*|\b(sk|pk|rk|ghp|gho|ghs|github_pat|glpat|xox[a-z]|AKIA|AIza|ya29|eyJ)[-_\w.]{12,}|((?:pass(?:word|wd)?|secret|token|api[-_ ]?key|authorization|cookie|bearer)[\"']?\s*[:= ]\s*[\"']?(?:(?:bearer|basic|token)\s+)?)[^\s\"',;]{4,}|\b[A-Za-z0-9+/_-]*(?=[A-Za-z0-9+/_-]{40})(?=[^\s]*\d)(?=[^\s]*[A-Z])[A-Za-z0-9+/_-]{40,}", re.I | re.S)
clean = lambda t: SECRET.sub(lambda m: (m[2] or "") + "[hidden]", " ".join(str(t).split())[:2000])[:240]


def write(**line):
    """one line; never a reason for a part to fail"""
    try:
        if F.exists() and F.stat().st_size > LIMIT: os.replace(F, F.with_suffix(".old.log"))
        with open(F, "a", encoding="utf-8") as f: f.write(json.dumps({"at": round(time.time(), 2), **line}, ensure_ascii=False) + "\n")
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


BAD = ("failed", "cut off", "missing")
def tell(x): return f"{time.strftime('%m-%d %H:%M:%S', time.localtime(x['at']))}  {x['part']:14} {x['what']:8} {x.get('event', ''):16} {x.get('tool', '')[:22]:22} {x.get('ms', ''):>6}  {x.get('text', '')}".rstrip()


def never(all_):
    """parts that belong to an event which took place, and that left no line at all"""
    seen = {(x["part"], x.get("event")) for x in all_}; took = {(x.get("event"), x.get("tool") or "") for x in all_}
    return [(p, ev) for p, evs in due().items() for ev, m in evs.items() if (p, ev) not in seen and any(e == ev and (m in ("", "*") or re.fullmatch(m, t)) for e, t in took)]


def main(a):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace"); all_ = lines(); n = next((int(x) for x in a if x.isdigit()), 40)
    if a[:1] == ["last"]: print("\n".join(map(tell, all_[-n:])) or "nothing yet"); return
    if a[:1] == ["problems"]:
        print("\n".join([tell(x) for x in all_ if x["what"] in BAD][-n:]) or "nothing failed")
        off = sorted({x["part"] for x in all_ if x["what"] == "off"}); off and print("switched off, so it did not run: " + ", ".join(off))
        for p, ev in never(all_): print(f"did not run although it should: {p} ({ev})")
        return
    if a: print("\n".join([tell(x) for x in all_ if x["part"] == a[0]][-n:]) or f"no line of {a[0]}"); return
    if not all_: print("nothing yet"); return
    print(f"since {time.strftime('%Y-%m-%d %H:%M', time.localtime(all_[0]['at']))}\n{'part':16}{'ran':>7}{'spoke':>7}{'stopped':>9}{'failed':>8}{'cut off':>9}{'off':>6}{'middle ms':>11}  last")
    for p in sorted({x["part"] for x in all_} | set(due())):
        mine = [x for x in all_ if x["part"] == p]; k = lambda w: sum(x["what"] == w for x in mine); ms = sorted(x["ms"] for x in mine if "ms" in x)
        print(f"{p:16}{sum(x['what'] in ('quiet', 'spoke', 'stopped', 'failed') for x in mine):7}{k('spoke'):7}{k('stopped'):9}{k('failed'):8}{k('cut off'):9}{k('off') + k('missing'):6}{ms[len(ms) // 2] if ms else '-':>11}  {time.strftime('%m-%d %H:%M', time.localtime(mine[-1]['at'])) if mine else 'never'}")


if __name__ == "__main__": main(sys.argv[1:])
