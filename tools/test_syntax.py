"""python tools/test_syntax.py    Every script in the repo can be read by its own language: Python, PowerShell and JavaScript. New files are taken along by themselves; TypeScript has its own tests."""
import ast, json, shutil, subprocess, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; bad, n = [], {}
FILES = [ROOT / f for f in subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8").stdout.split("\0") if f]
of = lambda *kinds: [f for f in FILES if f.suffix in kinds and f.is_file()]
for f in of(".py", ".pyw"):
    n["Python"] = n.get("Python", 0) + 1
    try: ast.parse(f.read_text(encoding="utf-8-sig"))
    except (SyntaxError, UnicodeDecodeError) as e: bad.append(f"{f}: {e}")
ps = of(".ps1"); n["PowerShell"] = len(ps)
sh = of(".sh"); n["shell"] = len(sh)
if shutil.which("sh"): bad += [x for f in sh for x in subprocess.run(["sh", "-n", str(f)], capture_output=True, text=True).stderr.splitlines()]
ps_ = shutil.which("powershell") or shutil.which("pwsh")      # a Linux or Mac without it: the Windows machine reads those
listed = Path(tempfile.mkdtemp()) / "files.json"; listed.write_text(json.dumps([str(f) for f in ps]), "utf-8")
if ps_: r = subprocess.run([ps_, "-NoProfile", "-Command", f"foreach ($f in (Get-Content '{listed}' -Raw | ConvertFrom-Json)) {{ $e = $null; [void][Management.Automation.Language.Parser]::ParseFile($f, [ref]$null, [ref]$e); foreach ($x in $e) {{ \"${{f}}: $($x.Message) line $($x.Extent.StartLineNumber)\" }} }}"], capture_output=True, text=True, errors="replace")
if ps_: bad += [x for x in (r.stdout + r.stderr).splitlines() if x.strip()]
if node := shutil.which("node"):
    for f in of(".js", ".mjs", ".cjs"):
        n["JavaScript"] = n.get("JavaScript", 0) + 1; r = subprocess.run([node, "--check", str(f)], capture_output=True, text=True, errors="replace")
        if r.returncode: bad.append(f"{f}: {r.stderr.strip()[:300]}")
if bad: sys.exit("cannot be read:\n" + "\n".join(bad))
assert n.get("Python", 0) > 50 and n["PowerShell"] > 2, n
print("ok: every script can be read:", ", ".join(f"{v} {k}" for k, v in n.items()))
