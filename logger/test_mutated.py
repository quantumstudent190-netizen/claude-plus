"""setup.py on a PC where Claude Code is heavily used and changed: all in a pretend home of its own, with a pretend `claude`. Never the real ones, never the network."""
import json, os, shutil, stat, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); SETUP = os.path.join(HERE, "setup.py")
FAKE = r'''import json, os, sys
a = sys.argv[2:]; c = os.environ["CLAUDE_CONFIG_DIR"]
def data(f):
    try:
        with open(f, encoding="utf-8-sig") as h: return json.load(h)
    except OSError: return {}
def put(f, d):
    os.makedirs(os.path.dirname(f), exist_ok=True)
    with open(f, "w", encoding="utf-8") as h: json.dump(d, h, indent=2)
S, P, M = os.path.join(c, "settings.json"), os.path.join(c, "plugins", "installed_plugins.json"), os.path.join(c, "fake-market.json")
s, p = data(S), data(P) or {"version": 2, "plugins": {}}
if a[:2] == ["marketplace", "add"]:
    put(M, {"at": a[2]}); s.setdefault("extraKnownMarketplaces", {})["claude-plus"] = {"source": {"source": "directory", "path": a[2]}}
elif a[:2] == ["marketplace", "remove"]: s.get("extraKnownMarketplaces", {}).pop(a[2], None); os.path.exists(M) and os.remove(M)
elif a[0] == "install":
    p["plugins"][a[1]] = [{"installPath": os.path.join(data(M)["at"], "plugin" if a[1].startswith("claude-plus@") else "quiet-addon")}]; s.setdefault("enabledPlugins", {})[a[1]] = True
elif a[0] == "uninstall":
    if not p["plugins"].pop(a[1], None): sys.exit(1)
    s.get("enabledPlugins", {}).pop(a[1], None)
elif a[0] == "disable": s["enabledPlugins"][a[1]] = False
else: sys.exit(0)
if s != data(S): put(S, s)
if p != data(P): put(P, p)
'''
SKILLS = ("planmode", "laziness", "plan-gaps", "helper", "baking")
HOOK = lambda what: [{"matcher": "", "hooks": [{"type": "command", "command": f"echo theirs-{what}"}]}]
EVENTS = ("UserPromptSubmit", "SessionStart", "Stop", "PreToolUse", "PostToolUse", "SubagentStop", "PreCompact")
SETTINGS = {"hooks": {e: HOOK(e) for e in EVENTS}, "permissions": {"allow": ["Bash(ls:*)", "Read"], "deny": ["Bash(rm:*)"]}, "statusLine": {"type": "command", "command": "echo mine"},
            "env": {"CLAUDE_CODE_AUTO_COMPACT_WINDOW": "111111", "THEIRS": "1"}, "enabledPlugins": {"other@market": True}, "model": "opus"}
CONFIG = {"mcpServers": {n: {"command": "theirs-" + n, "args": []} for n in ("logger", "obscura", "gunwale", "plus-quiet")}, "numStartups": 900}


def write(f, text, enc="utf-8"):
    os.makedirs(os.path.dirname(f), exist_ok=True)
    with open(f, "w", encoding=enc, newline="") as h: h.write(text)


def bytes_of(f):
    with open(f, "rb") as h: return h.read()


def snap(home):
    """every file of the home but ours: {name: bytes}"""
    out = {}
    for d, dirs, names in os.walk(home):
        if d == home: dirs[:] = [x for x in dirs if x not in (".claude-plus", "tmp")]
        for n in names: out[os.path.relpath(os.path.join(d, n), home).replace(os.sep, "/")] = bytes_of(os.path.join(d, n))
    return out


class Pc:
    def __init__(self, base, name, settings=None, config=None, enc="utf-8"):
        self.home = os.path.join(base, name, "Zoë Ölmez & son (work)"); self.claude = os.path.join(self.home, ".claude"); self.plus = os.path.join(self.home, ".claude-plus")
        bin_ = os.path.join(base, name, "bin"); fake = os.path.join(bin_, "fake.py"); write(fake, FAKE)
        if os.name == "nt": write(os.path.join(bin_, "claude.cmd"), f'@"{sys.executable}" "{fake}" %*\r\n', "mbcs")
        else: write(os.path.join(bin_, "claude"), f'#!/bin/sh\nexec "{sys.executable}" "{fake}" "$@"\n'); os.chmod(os.path.join(bin_, "claude"), 0o755)
        temp = os.path.join(self.home, "tmp"); os.makedirs(temp)
        self.env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "LOGGER"))}
        self.env.update(CLAUDEPLUS_HOME=self.home, HOME=self.home, USERPROFILE=self.home, APPDATA=self.home + "/AppData/Roaming", LOCALAPPDATA=self.home + "/AppData/Local", TEMP=temp, TMP=temp, TMPDIR=temp,
                        GUNWALE_PORT="9", HTTPS_PROXY="http://127.0.0.1:9", HTTP_PROXY="http://127.0.0.1:9", PYTHONUTF8="1", PATH=bin_ + os.pathsep + os.environ["PATH"])
        C = self.claude
        write(os.path.join(C, "settings.json"), settings if settings is not None else json.dumps(SETTINGS, indent=4).replace("\n", "\r\n") + "\r\n", enc)
        write(os.path.join(self.home, ".claude.json"), config if config is not None else json.dumps(CONFIG))
        for n in SKILLS: write(os.path.join(C, "skills", n, "SKILL.md"), f"---\nname: {n}\ndescription: their own {n}. Use when they ask.\n---\nTHEIRS {n}\n")
        for n in ("helper", "worker", "logger-keeper"): write(os.path.join(C, "agents", n + ".md"), f"---\nname: {n}\ndescription: theirs\n---\nmine")
        write(os.path.join(C, "CLAUDE.md"), "Always answer in verse. ä\n" * 1600); write(os.path.join(C, "rules", "bread.md"), "salt\n"); write(os.path.join(C, "commands", "goal.md"), "their command")
        write(os.path.join(C, "plugins", "installed_plugins.json"), json.dumps({"version": 2, "plugins": {"other@market": [{"installPath": os.path.join(C, "plugins", "other")}]}}, indent=2))
        write(os.path.join(C, "hooks", "directives.md"), "their own file of the same name as one of ours"); write(os.path.join(C, "logger", "logger.py"), "# their own logger\n")
        for f in (os.path.join(C, "CLAUDE.md"), os.path.join(C, "skills", "baking", "SKILL.md"), os.path.join(C, "rules", "bread.md")): os.chmod(f, stat.S_IREAD)

    def setup(self, *a):
        r = subprocess.run([sys.executable, SETUP, *a], capture_output=True, text=True, encoding="utf-8", errors="replace", env=self.env, stdin=subprocess.DEVNULL, timeout=600)
        r.said = r.stdout + r.stderr; return r

    def plus_py(self, what, e):
        r = subprocess.run([sys.executable, os.path.join(self.plus, "hooks", "plus.py"), what], input=json.dumps({"sid": "s", "cwd": os.path.join(self.home, "proj"), **e}), capture_output=True, text=True, encoding="utf-8", env=self.env)
        assert r.returncode == 0, r.stderr; return json.loads(r.stdout)


def refused(pc, why):
    before = snap(pc.home); r = pc.setup("install")
    assert r.returncode and why in r.said and "Traceback" not in r.said and snap(pc.home) == before and not os.path.exists(os.path.join(pc.plus, "installed.json")), r.said


with tempfile.TemporaryDirectory(**{"ignore_cleanup_errors": True} if sys.version_info >= (3, 10) else {}) as base:
    # a file we cannot read or may not write: a clear word, and nothing at all is changed
    refused(Pc(base, "comments", settings='{\n  // mine\n  "model": "opus"\n}'), "not valid JSON")
    refused(Pc(base, "broken", config='{"mcpServers": {'), "not valid JSON")
    refused(Pc(base, "shape", settings='{"env": ["x"]}'), "env")
    pc = Pc(base, "protected"); own = os.path.join(pc.claude, "settings.json"); os.chmod(own, stat.S_IREAD); refused(pc, "read-only"); os.chmod(own, stat.S_IREAD | stat.S_IWRITE)

    for name, enc in (("plain", "utf-8"), ("bom", "utf-8-sig")):
        pc = Pc(base, name, enc=enc); before = snap(pc.home); own = os.path.join(pc.claude, "settings.json")
        write(os.path.join(pc.plus, "packs", "on.txt"), "code")      # a pack with a skill of the same name as one of theirs
        r = pc.setup("install"); assert r.returncode == 0 and "Traceback" not in r.said and "plan-gaps" in r.said, r.said
        after = snap(pc.home)
        # nothing of theirs is lost or changed; the settings file only got more, and what it was lies beside it
        changed = {n for n in before if after.get(n) != before[n]}; assert changed <= {".claude/settings.json", ".claude/plugins/installed_plugins.json"}, changed
        assert before[".claude/settings.json"] in [b for n, b in after.items() if n.startswith(".claude/settings.json.bak-claudeplus")], sorted(after)
        s = json.loads(bytes_of(own).decode("utf-8-sig"))
        assert all(s[k] == v for k, v in SETTINGS.items() if k not in ("env", "enabledPlugins")) and s["env"] == SETTINGS["env"] and s["enabledPlugins"]["other@market"] is True, s
        assert {n for n in set(after) - set(before) if ".bak-claudeplus" not in n} <= {".claude/fake-market.json"}, sorted(set(after) - set(before))
        # theirs win: their skill is the one that is put in, ours of the same name never stands beside it under their name
        assert not os.path.exists(os.path.join(pc.plus, "plugin", "skills", "plan-gaps"))
        r = pc.plus_py("skills", {"ways": [["Program or other", "New program", "Big", "No"]], "loaded": []}); put = {x["name"]: x["text"] for x in r["put"]}
        for n in ("planmode", "laziness"): assert f"THEIRS {n}" in put[n], (n, put[n][:200])
        assert "THEIRS" not in put["ownership"] and len(put["ownership"]) > 300 and set(r["gone"]) <= {"ponytail"}, (list(put), r["gone"])      # ours that they do not have works (ponytail comes with its pack, which needs the network)
        said = pc.plus_py("daily", {})["say"]; assert "win over Claude+" in said and "baking" in said and "rules/bread.md" in said and len(said) < 3000, said
        # every hook of ours runs, from a path with spaces and odd letters
        git = shutil.which("git") or ""; bash = next((f for f in (os.path.join(git.rsplit(os.sep, n)[0], "bin", "bash.exe") for n in (2, 3)) if os.path.isfile(f)), "") if os.name == "nt" else "/bin/sh"      # Claude Code runs hooks in this shell
        hooks = json.loads(bytes_of(os.path.join(pc.plus, "plugin", "hooks", "hooks.json")).decode())["hooks"]; write(os.path.join(pc.plus, "autoupdate-off"), ""); ran = 0
        for event, groups in hooks.items():
            if event not in ("SessionStart", "UserPromptSubmit") or not bash: continue
            for h in (h for g in groups for h in g["hooks"]):
                x = subprocess.run([bash, "-c", h["command"]], input=json.dumps({"session_id": "s", "cwd": pc.home, "prompt": "hello", "hook_event_name": event, "source": "startup"}), capture_output=True, text=True, encoding="utf-8", errors="replace", env=pc.env, timeout=60)
                assert x.returncode == 0 and "Traceback" not in x.stdout + x.stderr, (h["command"], x.returncode, x.stderr[-800:]); ran += 1
        assert ran >= (5 if bash else 0), (ran, list(hooks))
        # once more over it, then away again: the home is as it was, byte for byte; only the copies of the settings stay
        d = json.loads(bytes_of(own).decode("utf-8-sig")); d["enabledPlugins"]["plus-quiet@claude-plus"] = False; write(own, json.dumps(d))
        r = pc.setup("install"); assert r.returncode == 0, r.said
        on = json.loads(bytes_of(own).decode("utf-8-sig"))["enabledPlugins"]; assert on["plus-quiet@claude-plus"] is False and on["claude-plus@claude-plus"] is True, on      # switched off stays off
        r = pc.setup("uninstall", "--all"); assert r.returncode == 0 and "Traceback" not in r.said, r.said
        after = snap(pc.home); left = {n for n in set(after) - set(before) if ".bak-claudeplus" not in n}
        assert {n for n in left if not n.startswith(".claude/claude-switch/")} == set(), left      # there: the marks our hooks left while they ran, shared with the account switcher
        assert [n for n in before if after.get(n) != before[n] and n != ".claude/plugins/installed_plugins.json"] == [], "changed"
        assert json.loads(after[".claude/plugins/installed_plugins.json"]) == json.loads(before[".claude/plugins/installed_plugins.json"])
        print(f"ok: {name}, {ran} hooks ran")
        for d, _, names in os.walk(pc.home):
            for n in names: os.chmod(os.path.join(d, n), stat.S_IREAD | stat.S_IWRITE)
    for d, _, names in os.walk(base):
        for n in names: os.chmod(os.path.join(d, n), stat.S_IREAD | stat.S_IWRITE)
print("ok: a much changed Claude Code keeps everything, and theirs win")
