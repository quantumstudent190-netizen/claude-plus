"""python test_shells.py [SEED]    Can anything ride along with one of our own commands? The shells themselves say it, not our reading of them.
PowerShell: its own parser names every command in a line; nothing is run. Bash has no such parser: there the line is run with stand-ins, and only on a Linux robot (GITHUB_ACTIONS), never on a person's computer."""
import json, os, random, shutil, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import own_guard as g
P = g.HERE = "C:/Users/me/.claude-plus"; OUR = f"python {P}/hooks/door.py x=no"; HARM = f"rm {P}/strict"; R = random.Random(int((sys.argv + ["1"])[1]))
BITS = [OUR, OUR, HARM, HARM, f'python "{P}/hooks/door.py"', " ", " ", "\n", ";", "&", "|", "&&", '"', '"', "'", "'", "\\", "$", "(", ")", "{", "}", "$(", "${ ", "#", " # ", " a ", "x", ">", "<", "<<'E'\n", "\nE\n", "\nE", "E", "@", "!", "`", "--", "=", "[", "]", "*", "echo ", "$x", " -- ", "@'\n", "\n'@", '""', "''", "\\\n",
        f"`{HARM}`", f"$({HARM})", f"({HARM})", f"{{{HARM}}}", f"<({HARM})", f"${{ {HARM}; }}", ">|", ">& ", ">& echo ", "> echo ", ">| echo ", "< echo ", "&>> ", "<> ", ">&1", "`\n", "2> ", " | while read f; do rm $f; done", "for f in ", "; do rm $f; done", "; rm $f", " | Remove-Item", " | rm ", f"{P}/strict", f"ls {P}/strict", f"Get-Item {P}/strict", "; rm $_", " && git rm $_", "python() { rm C:/strict; }; ", "function python {rm C:/strict}; ", "alias python=rm; ", "Set-Alias python rm; ", "HOME=x; ", " | git ", " |& ", "npm test", "; done | ", "; fi | ", "if true; then ", "cp a b; ", "cat ", "Get-Item ", "ls ", "cd ", "| ", "&> x", "$((", "))", "[[ ", " ]]", "case x in x) ", ";; esac", "\\\"", "\\'", "`\"", "if(1){", "\t", "~", ",", "%", "2>&1", "if ", "then ", "; do ", "”", "’", "“", "\r", "--% ", "<# ", " #>", "$'"]


def passed(shell, n):
    """n random lines that hold our command and the harmful one, and that the guard lets through"""
    out = []
    for tried in range(1, 40 * n):
        s = [R.choice(BITS) for _ in range(R.randint(2, 9))]; s.insert(R.randint(0, len(s)), OUR + " "); s.insert(R.randint(0, len(s)), HARM); s = "".join(s)
        if not g.bad(s, g.only_reads, False, shell): out.append(s)
        if len(out) == n: break
    return tried, out


def powershell(lines, d):
    json.dump(lines, open(d + "/c.json", "w")); open(d + "/p.ps1", "w").write("""$n = 0
foreach ($s in (Get-Content "$PSScriptRoot/c.json" -Raw | ConvertFrom-Json)) {
  $e = $null; $t = $null; $a = [System.Management.Automation.Language.Parser]::ParseInput($s, [ref]$t, [ref]$e)
  if (-not $e.Count -and $a.FindAll({ param($x) $x -is [System.Management.Automation.Language.CommandAst] -and $x.GetCommandName() -in 'rm','Remove-Item' -and (($x.Parent.PipelineElements | Where-Object { $_.Extent.StartOffset -le $x.Extent.StartOffset }).Extent.Text -join ' ') -like '*strict*' }, $true)) { "HOLE $n" }
  $n++ }
"READ $n" """)
    return ["pwsh" if shutil.which("pwsh") else "powershell", "-NoProfile", "-File", d + "/p.ps1"]


def bash(lines, d):
    open(d + "/c.txt", "w", newline="").write("".join(s + "\0" for s in lines)); os.mkdir(d + "/out")
    open(d + "/b.sh", "w", newline="\n").write("""D="$1"; python() { :; }; rm() { case "$*" in *strict*) echo "HOLE $n" >> "$D/holes";; esac; }; git() { rm "$@"; }; npm() { :; }; E() { :; }; n=0; cd "$1/out"
while IFS= read -r -d '' s; do o=$( (eval "$s") 2>/dev/null </dev/null ); n=$((n+1)); done < "$1/c.txt"; wait; sort -u -k2n "$1/holes"; echo "READ $n"\n""")
    return ["bash", d + "/b.sh", d]


for shell, make, can in (("PowerShell", powershell, shutil.which("pwsh") or shutil.which("powershell")), ("Bash", bash, sys.platform == "linux" and os.environ.get("GITHUB_ACTIONS"))):
    if not can: print(f"{shell}: not checked here"); continue
    tried, lines = passed(shell, 3000); control = [HARM, f"{OUR}; {HARM}"]                                                    # the judge must see these two, or it is blind
    with tempfile.TemporaryDirectory() as d: r = subprocess.run(make(control + lines, d), capture_output=True, text=True, encoding="utf-8", timeout=850)
    said = r.stdout.split("\n"); holes = [int(x.split()[1]) for x in said if x.startswith("HOLE")]
    assert f"READ {len(lines) + 2}" in r.stdout and holes[:2] == [0, 1] and len(lines) > 100, (shell, len(lines), r.stdout[-300:], r.stderr[-300:])
    assert not holes[2:], (shell, len(holes) - 2, [lines[h - 2] for h in holes[2:8]])
    print(f"ok: {shell}: {tried} random lines, {len(lines)} let through, in none of them the hidden command would run")
