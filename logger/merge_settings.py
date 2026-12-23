"""Turns Claude+ on: adds what settings.example.json holds to ~/.claude/settings.json and the logger to ~/.claude.json.
Only adds: a value or hook you already have stays as it is. Backups: NAME.bak-claudeplus. Safe to run again."""
import json, os, re, shutil, sys
from pathlib import Path

HOME = Path(os.environ.get("CLAUDEPLUS_HOME") or Path.home())
full = lambda s: re.sub(r"~/\S+", lambda m: f'"{HOME.as_posix()}{m[0][1:]}"' if " " in str(HOME) else HOME.as_posix() + m[0][1:], s)


def read(p):
    if not p.exists(): return {}
    try: d = json.loads(p.read_text(encoding="utf-8-sig") or "{}")
    except ValueError as e: sys.exit(f"{p} is not valid JSON ({e}). Nothing was changed; repair it and run this again.")
    if not isinstance(d, dict): sys.exit(f"{p} does not hold a JSON object. Nothing was changed.")
    return d


def save(p, d):
    p.parent.mkdir(parents=True, exist_ok=True)
    if p.exists():                                     # a backup is never written over: the next one gets a number
        b, n = Path(f"{p}.bak-claudeplus"), 1
        while b.exists() and b.read_bytes() != p.read_bytes(): n += 1; b = Path(f"{p}.bak-claudeplus-{n}")
        if not b.exists(): shutil.copy2(p, b)
    t = Path(f"{p}.tmp-claudeplus"); t.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8"); os.replace(t, p)


def script(command): return (re.findall(r"[\w-]+\.py", command) or [command])[-1]


def main():
    new = json.loads(Path(__file__).with_name("settings.example.json").read_text(encoding="utf-8"))
    sp, cp = HOME / ".claude" / "settings.json", HOME / ".claude.json"
    s, c, added = read(sp), read(cp), []
    for k, v in new.items():
        if k in ("hooks", "mcpServers"): continue
        if k == "env":
            for n, x in v.items():
                if n not in s.setdefault("env", {}): s["env"][n] = x; added.append(n)
        elif k not in s: s[k] = v; added.append(k)
    for event, groups in new["hooks"].items():
        mine = s.setdefault("hooks", {}).setdefault(event, [])
        for g in mine:                               # our own setting from before work packs (23 December 2026): the pack comes with any action
            if event == "PreToolUse" and g.get("matcher") == "Agent|SendMessage" and any(script(h.get("command", "")) == "mind.py" for h in g.get("hooks", [])): g["matcher"] = "*"; added.append("work packs")
        have = {script(h.get("command", "")) for g in mine for h in g.get("hooks", [])}
        for g in groups:
            hooks = [{**h, "command": full(h["command"])} for h in g["hooks"] if script(h["command"]) not in have]
            if hooks: mine.append({**g, "hooks": hooks}); added += [f"{event}: {script(h['command'])}" for h in hooks]
    if added: save(sp, s)
    servers = [n for n in new["mcpServers"] if n not in c.get("mcpServers", {})]
    for n in servers: c.setdefault("mcpServers", {})[n] = {"type": "stdio", **new["mcpServers"][n], "args": [full(a).strip('"') for a in new["mcpServers"][n]["args"]]}
    if servers: save(cp, c)
    print("Settings: " + (", ".join(added + servers) + " turned on." if added or servers else "everything was already on."))


if __name__ == "__main__": main()
