"""A person's own setup, with the same names as ours wherever that is possible:  theirs.py make | check | gone
check: Claude+ is on and everything of theirs works on. gone: Claude+ is uninstalled and everything is byte for byte as before."""
import hashlib, json, os, shutil, subprocess, sys
from pathlib import Path
H, C, KEEP = Path.home(), Path.home() / ".claude", Path(os.environ["RUNNER_TEMP"]) / "theirs.json"
FILES = {"CLAUDE.md": "# My rules\n- Never push to main.\n", "rules/own.md": "- Always answer in French.\n", "commands/planmode.md": "mine\n", "commands/account.md": "mine\n",
         "skills/planmode/SKILL.md": "---\nname: planmode\ndescription: my own planning\n---\nmine\n", "skills/bake/SKILL.md": "---\nname: bake\ndescription: bakes bread\n---\nmine\n",
         "agents/logger-keeper.md": "---\nname: logger-keeper\ndescription: my own keeper\n---\nmine\n", "hooks/goal_gate.py": "print('mine')\n", "hooks/stop.py": "print('mine')\n", "logger/logger.py": "print('my own logger')\n"}
HOOK = lambda f: [{"hooks": [{"type": "command", "command": f"python {(C / 'hooks' / f).as_posix()}"}]}]
SETTINGS = {"model": "opus", "env": {"MINE": "\u00e9"}, "permissions": {"allow": ["Bash(ls:*)"], "deny": ["Read(./secret)"]}, "statusLine": {"type": "command", "command": "echo mine"},
            "hooks": {"PreToolUse": [{"matcher": "Bash", **HOOK("goal_gate.py")[0]}], "Stop": HOOK("stop.py")}}
say = lambda *a: subprocess.run([shutil.which(a[0]) or a[0], *a[1:]], capture_output=True, text=True, encoding="utf-8", errors="replace")
sums = lambda: {n: hashlib.sha256((C / n).read_bytes()).hexdigest() if (C / n).is_file() else "missing" for n in FILES}
servers = lambda: json.loads((H / ".claude.json").read_text("utf-8")).get("mcpServers", {})
version = lambda: say(sys.executable, "-c", "import importlib.metadata as m; print(m.version('tokenizers'), m.version('psutil'))").stdout.strip()


def make():
    for n, t in FILES.items(): (C / n).parent.mkdir(parents=True, exist_ok=True); (C / n).write_bytes(t.encode())
    (C / "settings.json").write_text(json.dumps(SETTINGS, indent=3, ensure_ascii=False), "utf-8")
    shop = H / "my-shop"; plug = shop / "bread"                             # a plugin of their own, from their own folder
    for f, d in ((shop / ".claude-plugin/marketplace.json", {"name": "my-shop", "owner": {"name": "me"}, "plugins": [{"name": "bread", "source": "./bread"}]}), (plug / ".claude-plugin/plugin.json", {"name": "bread", "version": "1.0.0", "description": "mine"})):
        f.parent.mkdir(parents=True, exist_ok=True); f.write_text(json.dumps(d))
    (plug / "commands").mkdir(); (plug / "commands/slice.md").write_text("mine\n")
    for a in (("plugin", "marketplace", "add", str(shop)), ("plugin", "install", "bread@my-shop"), ("mcp", "add", "--scope", "user", "logger", "--", "python", (C / "logger/logger.py").as_posix())):
        r = say("claude", *a); assert not r.returncode, (a, r.stdout, r.stderr)
    r = say(sys.executable, "-m", "pip", "install", "-q", "tokenizers", "psutil"); assert not r.returncode, r.stderr      # the newest ones, whatever they are
    KEEP.write_text(json.dumps({"files": sums(), "settings": (C / "settings.json").read_text("utf-8"), "mcp": servers(), "versions": version()}))


def inside(small, big, at="settings"):
    """everything of theirs is still in there, in the same words"""
    if isinstance(small, dict): [inside(v, big[k], f"{at}.{k}") for k, v in small.items()]
    elif isinstance(small, list): assert all(x in big for x in small), (at, small, big)
    else: assert small == big, (at, small, big)


def check(gone):
    was = json.loads(KEEP.read_text()); now = (C / "settings.json").read_text("utf-8")
    assert sums() == was["files"], {n: (was["files"][n][:8], s[:8]) for n, s in sums().items() if s != was["files"][n]}
    if gone: assert now == was["settings"], now
    else: inside(json.loads(was["settings"]), json.loads(now))
    inside(was["mcp"], servers(), "mcp"); assert not gone or servers() == was["mcp"], servers()
    assert version() == was["versions"], (version(), was["versions"])
    plugins = say("claude", "plugin", "list").stdout; assert "bread@my-shop" in plugins and ("claude-plus@claude-plus" in plugins) != gone, plugins
    print("all theirs, unchanged" + (", and nothing of ours left" if gone else ", with Claude+ beside it"))


{"make": make, "check": lambda: check(False), "gone": lambda: check(True)}[sys.argv[1]]()
