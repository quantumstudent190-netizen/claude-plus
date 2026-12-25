"""The levers of Claude+: a list (levers.json), and yours beside it (levers.json in your .claude folder), one line each: {"name": {"means": "when it is right", "run": ["program", "{word}"], "undo": "how"}}.
Every lever is always there. Who decides (the mini brain) names one; this only carries it out and says what really happened. A lever without "run" is an answer: whoever asked acts on it.
levers.py list | pull NAME word=value ..."""
import json, os, re, subprocess, sys
from pathlib import Path
PLUS = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(PLUS / "hooks")); import places; HOME = Path(os.environ.get("CLAUDEPLUS_HOME") or Path.home())
WHERE = {"python": sys.executable, "plus": str(PLUS), "switcher": places.SWITCHER.replace("\\", "/")}


def all_():
    out = json.loads((PLUS / "brain/levers.json").read_text("utf-8"))
    try: own = json.loads((HOME / ".claude/levers.json").read_text("utf-8-sig"))
    except FileNotFoundError: return out
    except ValueError as e: raise SystemExit(f"your levers.json cannot be read: {e}")
    return {**own, **out}                      # yours are added; they never replace one of these


def pull(name, words=None, timeout=60):
    """{"lever", "done": True / False / None (an answer, nothing to carry out), "said": what happened, "undo"}"""
    lever = all_().get(name); words = {k: str(v) for k, v in (words or {}).items()}
    if lever is None: return {"lever": name, "done": False, "said": "there is no such lever"}
    if not lever.get("run"): return {"lever": name, "done": None, "said": lever["means"]}
    need = {w for part in lever["run"] for w in re.findall(r"\{(\w+)\}", part)} - set(WHERE)
    if missing := sorted(need - {k for k, v in words.items() if v.strip()}): return {"lever": name, "done": False, "said": "missing: " + ", ".join(missing)}
    if bad := sorted(k for k in need if words[k].startswith("-")): return {"lever": name, "done": False, "said": "a word may not start with a dash: " + ", ".join(bad)}      # else it would be read as an option
    args = [re.sub(r"\{(\w+)\}", lambda m: WHERE.get(m[1]) or words[m[1]], part) for part in lever["run"]]      # a list, never a shell line: a word can start nothing by itself
    try: r = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout, stdin=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except subprocess.TimeoutExpired: return {"lever": name, "done": False, "said": f"no end after {timeout} s, stopped"}
    except OSError as e: return {"lever": name, "done": False, "said": f"could not start: {e}"}
    return {"lever": name, "done": r.returncode == 0, "said": ((r.stdout + r.stderr).strip() or f"ended with {r.returncode}")[-600:], "undo": lever.get("undo", "")}


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["list"]: print("\n".join(f"{n}: {x['means']}" for n, x in all_().items()))
    elif len(a) > 1 and a[0] == "pull": r = pull(a[1], dict(x.split("=", 1) for x in a[2:] if "=" in x)); print(json.dumps(r, ensure_ascii=False)); sys.exit(r["done"] is False)
    else: sys.exit(__doc__)
