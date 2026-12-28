"""The levers of Claude+: small settings with fixed choices that the brain may move.
  levers.py state                 every lever: its value now, its normal value, who set it
  levers.py pull NAME VALUE       move one (VALUE as JSON or plain word)
  levers.py back NAME | all       to its normal value
  levers.py take NAME | give NAME the brain may not / may move this one
  levers.py off | on              the brain stops everywhere, at once; every lever counts as normal
A part of Claude+ asks  value("door.every", 12).  It never fails: the brain is off, silent for a minute or broken = the normal value.
Guards, money, publishing, deleting, passwords, permissions, the person's rules and the log are no levers: they are not in the list."""
import json, os, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent; HOME = Path(os.environ.get("CLAUDE_PLUS_LEVERS") or HERE)
LIST, STATE, LOG, BEAT, OFF = HERE / "levers.json", HOME / "state.json", HOME / "moves.jsonl", HOME / "beat", HOME / "off"
SILENT, KEEP = 60, 5_000_000      # seconds without a sign of life; bytes of the list of moves before the older half goes


def listed(): return json.loads(LIST.read_text(encoding="utf-8"))["levers"]


def off(): return OFF.exists() or "levers" in ((HERE.parent / "off.txt").read_text(encoding="utf-8").split() if (HERE.parent / "off.txt").exists() else ())


def same(a, b): return type(a) is type(b) and a == b      # True is not 1


def load():
    """{"set": {NAME: {"value", "at", "who"}}, "taken": [NAME]}; damaged = put aside, all normal"""
    try:
        s = json.loads(STATE.read_text(encoding="utf-8"))
        if isinstance(s.get("set"), dict) and isinstance(s.get("taken"), list) and all(isinstance(x, dict) and {"value", "at", "who"} <= set(x) for x in s["set"].values()): return s
    except FileNotFoundError: return {"set": {}, "taken": []}
    except (ValueError, AttributeError, UnicodeDecodeError): pass
    try: os.replace(STATE, f"{STATE}.damaged")
    except OSError: pass
    return {"set": {}, "taken": []}


def value(name, default=None):
    """what counts now; default only when there is no such lever or no list"""
    try:
        l = listed()[name]; now = l["normal"]
        if off(): return now
        x = json.loads(STATE.read_text(encoding="utf-8"))["set"].get(name)
        if not x or x["who"] == "brain" and not 0 <= time.time() - BEAT.stat().st_mtime < SILENT: return now
        return x["value"] if any(same(x["value"], v) for v in l["values"]) else now
    except Exception:
        try: return listed()[name]["normal"]
        except Exception: return default


def change(how):
    """reads, changes, writes; one after the other. A lock older than 10 seconds was left by a crash"""
    HOME.mkdir(parents=True, exist_ok=True); lock, end = HOME / "state.lock", time.time() + 15
    while True:
        try: os.close(os.open(lock, os.O_CREAT | os.O_EXCL)); break
        except OSError:
            try:
                if time.time() - lock.stat().st_mtime > 10: lock.unlink()
            except OSError: pass
            if time.time() > end: raise TimeoutError("the levers are in use; nothing was moved")
            time.sleep(.02)
    try:
        s = load(); out = how(s); new = HOME / "state.new"; new.write_text(json.dumps(s, ensure_ascii=False), encoding="utf-8"); swap(new, STATE); return out
    finally: lock.unlink(missing_ok=True)


def swap(a, b):
    for left in range(50, -1, -1):
        try: return os.replace(a, b)
        except PermissionError:
            if not left: raise
            time.sleep(.02)


def note(**x):
    if LOG.exists() and LOG.stat().st_size > KEEP: t = LOG.read_bytes(); n = LOG.with_suffix(".new"); n.write_bytes(t[t.index(b"\n", len(t) // 2) + 1:]); swap(n, LOG)
    with open(LOG, "a", encoding="utf-8") as f: f.write(json.dumps({"at": round(time.time(), 1), **x}, ensure_ascii=False) + "\n")


def check(name):
    l = listed()
    if name not in l: raise ValueError(f"no lever named {name}. Levers: {', '.join(l)}")
    return l[name]


def pull(name, to, who="person", why="", now=None):
    """True = moved; False = it stood there already. Refuses by name what is not allowed"""
    l = check(name); now = time.time() if now is None else now
    if not any(same(to, v) for v in l["values"]): raise ValueError(f"{name} cannot be {to!r}. Allowed: {', '.join(json.dumps(v) for v in l['values'])}")
    def how(s):
        x = s["set"].get(name); old = x["value"] if x else l["normal"]
        if who == "brain":
            if off(): raise PermissionError("the brain is switched off")
            if name in s["taken"] or x and x["who"] != "brain": raise PermissionError(f"{name} belongs to the person")
            if same(old, to): return False
            if x and 0 <= now - x["at"] < l["rest"] * 60: raise PermissionError(f"{name} was moved less than {l['rest']} minutes ago")
        s["set"][name] = {"value": to, "at": now, "who": who}; note(lever=name, was=old, now=to, who=who, why=why); return not same(old, to)
    return change(how)


def back(name, who="person", why=""):
    names = list(listed()) if name == "all" else [name] if check(name) else []
    def how(s):
        for n in names:
            x = s["set"].get(n)
            if x and (who != "brain" or x["who"] == "brain"): del s["set"][n]; note(lever=n, was=x["value"], now=check(n)["normal"], who=who, why=why or "back to normal")
    change(how)


def give(name, on):
    check(name)
    def how(s):
        s["taken"] = sorted(set(s["taken"]) - {name} if on else set(s["taken"]) | {name})
        if s["set"].get(name, {}).get("who") == "brain" or on: s["set"].pop(name, None)
        note(lever=name, who="person", why="given to the brain" if on else "taken from the brain")
    change(how)


def beat(): HOME.mkdir(parents=True, exist_ok=True); BEAT.write_text("", encoding="utf-8")


def switch(on):
    """works without the brain and without the state file"""
    HOME.mkdir(parents=True, exist_ok=True); OFF.unlink(missing_ok=True) if on else OFF.write_text("", encoding="utf-8"); note(who="person", why="brain on" if on else "brain off")


def show():
    s = load(); print("The brain is " + ("off: every lever is normal" if off() else "on")); w = max(map(len, listed()))
    for n, l in listed().items(): x = s["set"].get(n); v = value(n); print(f"{n:<{w}}  {json.dumps(v):>12}  normal {json.dumps(l['normal']):<12} {'yours' if n in s['taken'] or x and x['who'] != 'brain' else 'brain'}  {l['does']}")


if __name__ == "__main__":
    for o in (sys.stdout, sys.stderr): o.reconfigure(encoding="utf-8", errors="replace")
    a = sys.argv[1:]
    try:
        if a == ["state"]: show()
        elif a[:1] == ["pull"] and len(a) == 3:
            try: to = json.loads(a[2])
            except ValueError: to = a[2]
            print("moved" if pull(a[1], to) else "it stood there already")
        elif a[:1] == ["back"] and len(a) == 2: back(a[1]); print("normal")
        elif a[:1] in (["take"], ["give"]) and len(a) == 2: give(a[1], a[0] == "give"); print("noted")
        elif a in (["on"], ["off"]): switch(a == ["on"]); print(f"The brain is {a[0]}.")
        else: print(__doc__)
    except (ValueError, PermissionError, TimeoutError) as e: sys.exit(str(e))
