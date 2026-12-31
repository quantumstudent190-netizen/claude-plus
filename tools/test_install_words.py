"""the installers find the person's language as hooks/say.py does, before there is a Python; a language we do not have is English"""
import json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path
WIN = os.name == "nt" and sys.argv[1:] != ["sh"]      # sh: the part of Linux and macOS, on Windows with Git
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT / "logger/hooks")); import say
TEXT = "The Python download is not signed by its makers. Nothing was installed." if WIN else "it was not switched on (reason above)."
SAID = ["pt-BR", "German", "Brazilian Portuguese", "FRENCH", "Português (Brasil)", "français", "Español", "日本語", "한국어", "हिन्दी", "es-419", "ja", "Polish", "Arabic", "ar", "", "en-US", "x\"; echo bad", "$(echo bad)"]
if WIN:
    t = (ROOT / "install.ps1").read_text(encoding="utf-8"); part = t[t.index("function Read-Key"):t.index("# What a new PC may lack")]
    run = lambda home: ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(home / "t.ps1")]
    make = lambda home: (home / "t.ps1").write_text(f"[Console]::OutputEncoding = [Text.Encoding]::UTF8\nSet-Variable HOME '{home}' -Force\n$env:APPDATA = '{home}'\n$src = '{ROOT}'\n{part}\nWrite-Output (T '{TEXT}')\nWrite-Output (T 'no such {{0}}' 'x$1')\n", encoding="utf-8-sig")
else:
    t = (ROOT / "install.sh").read_text(encoding="utf-8"); part = t[t.index("WORDS=''"):t.index("say() {")] + t[t.index("key() {"):t.index("# its own Python")]
    run = lambda home: ["sh", str(home / "t.sh")]
    make = lambda home: (home / "t.sh").write_bytes(f"set -eu\nO={'darwin' if sys.platform == 'darwin' else 'linux'}\nHOME='{home.as_posix()}'\nunset XDG_CONFIG_HOME || true\nSRC='{ROOT.as_posix()}'\n{part}\nT '{TEXT}'; echo\nT 'no such x$1'; echo\n".replace("$1'; echo", "\\$1'; echo").encode())
for said in SAID:
    home = Path(tempfile.mkdtemp()); make(home); (home / ".claude").mkdir(); (home / ".claude/settings.json").write_text(json.dumps({"model": "x", "language": said}, indent=2, ensure_ascii=False), encoding="utf-8")
    env = {k: v for k, v in os.environ.items() if k != "CLAUDE_CONFIG_DIR"}
    if said == "German": (home / ".claude").rename(home / "own"); env["CLAUDE_CONFIG_DIR"] = str(home / "own")      # they keep their settings elsewhere
    r = subprocess.run(run(home), env=env, capture_output=True, text=True, encoding="utf-8"); got = r.stdout.splitlines()
    assert r.returncode == 0 and got and got[0] == say.words(say.code(said)).get(TEXT, TEXT) and got[1].startswith("no such x"), (said, say.code(said), r.stdout, r.stderr); shutil.rmtree(home)
print("ALL OK")
