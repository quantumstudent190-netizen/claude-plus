"""python test_folder_guard.py: in a folder that another chat has acquired nobody else writes, by whatever words, and everybody may read. Only the words are judged, nothing is run."""
import io, json, os, sys, tempfile, contextlib
from pathlib import Path
T = Path(tempfile.mkdtemp()).resolve(); os.environ["LOGGER_DB"] = str(T / "logger.db"); H = Path(__file__).resolve().parent
sys.path[:0] = [str(H), str(H.parent / "logger")]; import folder_guard as G, logger as L
F = T / "Their Project"; (F / "sub").mkdir(parents=True); (F / "a.txt").write_text("x"); M = T / "mine"; M.mkdir(); L.acquire(F, "THEM"); P = F.as_posix(); bad = []


def denied(cmd, cwd=M, tool="Bash", me="ME"):
    out = io.StringIO(); sys.stdin = io.StringIO(json.dumps({"tool_name": tool, "tool_input": cmd if isinstance(cmd, dict) else {"command": cmd}, "session_id": me, "cwd": str(cwd)}))
    with contextlib.redirect_stdout(out): G.main()
    LAST[:] = [out.getvalue()]; return '"deny"' in LAST[0]


LAST = [""]
def told(*cases, **kw):
    """goes through, but with the sentence whose folder it is"""
    for c in cases:
        if denied(c, **kw) or "belongs to another chat" not in LAST[0]: bad.append("no word about the owner: " + str(c) + str(kw))


def must(want, *cases, **kw):
    for c in cases:
        if denied(c, **kw) != want: bad.append(("writes, not stopped: " if want else "reads, but stopped: ") + str(c) + str(kw))


IN = ["git commit -am fix", "git reset --hard", "git add -A", "git pull", "rm a.txt", "echo x > file.txt", "echo x >> sub/b", "sed -i s/a/b/ a.txt", "touch new", "mkdir -p x/y", "cp /etc/hosts .", "mv a.txt b.txt", "cat x | tee out.txt", "ls | xargs rm", "find . -name '*.o' -delete",
      "cd sub && rm x", "bash -c 'rm a.txt'", "true\nrm a.txt", "make > log.txt 2>&1", "git stash", "X=1 rm a.txt", "cat > n.txt <<'E'\nhello\nE"]
IN += ["# don't touch the build\nrm -rf build\necho 'done'"]
TOOLS = ["curl -sLo x.zip https://x/y", "wget https://x/y", "tar -xzf ../a.tgz", "unzip ../a.zip", "patch -p1 < ../a.diff", "dd if=/dev/zero of=big bs=1M", "ffmpeg -i v.mp4", "tar -xOf a.tar x.txt", "npm install", "sc query x", "git submodule foreach git log -1"]      # they may read or write: told, not refused
must(True, *IN, cwd=F)
must(True, f"cd '{P}'\r\n# it's mine\r\nrm x\r\n")
must(False, f"tar -czf mine.tgz -C '{P}' .", f"tar tf '{P}/a.tar'", f"unzip -l '{P}/a.zip'", f"unzip '{P}/a.zip' -d ./here", f"curl -s https://x | head", f"# rm '{P}/a'\nls", f"echo a#b > c", f"curl -o x https://x/y#z")
must(True, "timeout 60 rm -rf x", "timeout --foreground 60 rm x", "nice rm x", cwd=F); must(True, f"git --git-dir='{P}/.git' --work-tree='{P}' checkout .", f"cmd //c del '{P}/a.txt'")
must(True, f"robocopy C:/x '{P}' /E", f"robocopy C:/x '{P}' *.py /MIR /R:1", f"xcopy C:/x '{P}' /E /Y", f"gci C:/x | Copy-Item -Destination '{P}'", f"Get-Process | Export-Csv '{P}/p.csv'", f"cmd /c del \"{P}/a.txt\"", tool="PowerShell")
must(False, f"robocopy '{P}' C:/x /E", f"xcopy '{P}' C:/x /E", f"gci '{P}' | Copy-Item -Destination ./here", f"cmd /c dir '{P}'", tool="PowerShell")
must(True, "gci . | Remove-Item", "<# it's\n fine #> rm x", cwd=F, tool="PowerShell"); must(True, f"gci '{P}' -Recurse | ? Name -like '*.o' | Remove-Item", tool="PowerShell")
must(False, f"Expand-Archive '{P}/a.zip' -DestinationPath ./here", f"gci '{P}' | Out-Null; Remove-Item x", f"Compress-Archive '{P}' mine.zip", tool="PowerShell")
must(True, f"git -C '{P}' commit -am x", f"git -C '{P}' add -A", f'git -c a.b=c -C "{P}" pull', f"rm -rf '{P}'", f"cp mine.txt '{P}/'", f"cp -t '{P}' a b", f"echo 1 > '{P}/x'", f"cd '{P}' && git commit -m x", f"cd '{P}'\ntouch q", f"mv '{P}/a.txt' .", f"rm {P.replace(' ', chr(92) + ' ')}/a.txt",
     f"git clone https://x/y '{P}/y'", f"find '{P}' -type f -exec rm {{}} +", f"sed -i -e s/a/b/ '{P}/a.txt'", f"(cd '{P}'; rm a)", f"echo x &> '{P}/l'")
must(False, f"ls '{P}' 2>/dev/null", f"cat '{P}/a.txt' 2>&1 | head", f"git -C '{P}' log > log.txt", f"git -C '{P}' stash list", f"cp '{P}/a.txt' ./mine.txt", f"cp -r '{P}' .", f"diff '{P}/a.txt' b > d.txt", f"grep -rn 'rm x > y' '{P}'", f"python logger.py duplicate \"{P}\" 2>&1", f"cat '{P}/a.txt' | tee mine.txt",
     f"cd '{P}' && git status && ls | wc -l", f"echo 'rm {P}/a'", f"cat > note.md <<'E'\nrm '{P}/a.txt'\ncp a '{P}/'\nE", f"rsync -a '{P}/' ./copy/", f"find '{P}' -name a.txt", f"sed -n 1,9p '{P}/a.txt'", f"rm mine.txt; cat '{P}/a.txt'", f"tar czf mine.tgz '{P}'", "rm x", "git commit -m 'x > y'")
must(False, "ls 2>/dev/null", "cat a.txt", "git status", "git log --oneline | head", f"cp a.txt '{M.as_posix()}/'", f"cat a.txt > '{M.as_posix()}/b'", f"cd '{M.as_posix()}' && rm x", "python tool.py --rm", cwd=F)
must(True, "Set-Content a.txt 'x'", "Remove-Item a.txt", "'x' | Out-File b.txt", "New-Item -ItemType Directory x", "git commit -m x", "Get-Date > d.txt", "Copy-Item C:/x.txt .", "Add-Content -Path a.txt -Value y", cwd=F, tool="PowerShell")
must(True, f"Set-Content -Path '{P}/a.txt' -Value 1", f'Move-Item "{P}/a.txt" b', f"Copy-Item a -Destination '{P}'", f"cd '{P}'; ni x", tool="PowerShell")
must(False, f"Get-Content '{P}/a.txt' 2>$null", f"Copy-Item '{P}/a.txt' mine.txt", f"Set-Content mine.txt '{P}/a.txt'", f"Get-ChildItem '{P}' | Select-Object Name > list.txt", f"Get-Content '{P}/a.txt' | Out-File mine.txt", tool="PowerShell")
must(True, {"file_path": f"{P}/new.txt"}, {"file_path": "a.txt"}, tool="Write", cwd=F); must(False, {"file_path": str(M / "a")}, tool="Edit"); must(False, *IN, cwd=F, me="THEM"); must(False, *IN)
must(False, "", "''", "'", '"', ">", "> ", "rm", "cp", "git", "git -C", "cd", "cd -", "xargs", "&&", "rm \0x", "find -exec", "bash -c", "a" * 9000)
must(True, f"(cd '{M.as_posix()}' && ls) && rm a", "cd /; cd -; rm a", f"pushd '{M.as_posix()}'; popd; rm a", "ln -s /other/a", "ls | xargs -n 1 rm", "ls | xargs -I{} rm {}", "git commit -nam x", "[[ 3 > 2 ]] && rm a", "chmod +x a", "touch -r /etc/hosts a", "find . -exec sed -i s/a/b/ {} +", cwd=F)
must(True, "$x = New-Item a", "Set-Content -Path:a -Value x", "Remove-Item a -Confirm:$false", cwd=F, tool="PowerShell")
must(False, "git clean -nd", "git add -n .", "git apply --check x.diff", "git apply --stat x.diff", "git submodule status", "wget -qO- https://x", "wget -O - https://x", "unzip -p a.zip README", 'out=$(mktemp); git diff > "$out"', 'cp -r . "$(mktemp -d)"', "tar -czf - . | ssh host cat", f"find . | xargs -I{{}} cp {{}} '{M.as_posix()}/'",
     "(( $(ls | wc -l) > 3 )) && echo many", "[[ $(ls | wc -l) > 3 ]] && echo many", "scp a.txt me@host:/x/", "rsync -an . host:/x", "rsync -an . ../copy", f"chmod 755 '{M.as_posix()}/x'", "find . -exec grep touch {} +", "perl -Mstrict -ne 'print' a.txt", "rm --help", f"tar -xf a.tar -C '{M.as_posix()}'", f"git -C '{M.as_posix()}' commit -am x", cwd=F)
must(False, f"(cd '{P}' && git log -1); touch note.txt", f"pushd '{P}'; ls; popd; touch note.txt", f"touch -r '{P}/a.txt' mine.txt", f"cd '{P}'; cd -; rm x")
told(f"ls '{P}'", f"cd '{P}' && python build.py", f"P='{P}'; rm $P/a.txt", f"python tool.py '{P}/a.txt'"); told("python build.py", "rm $(ls)", "git status", "npm install", cwd=F); told("gci | ForEach-Object { Remove-Item $_ }", cwd=F, tool="PowerShell"); told(f"python x.py '{F}'", tool="PowerShell")
told(*TOOLS, cwd=F); told("sc.exe query x", "Invoke-WebRequest https://x -OutFile x.zip", "Expand-Archive ../a.zip", cwd=F, tool="PowerShell")
told("python -c \"open('Their Project/a','w')\"", "npm --prefix='Their Project' install", "rm {'Their Project',mine}/a", "python -c \"open('Their Project\\\\a','w')\"", cwd=T); told("$p='Their Project'; Remove-Item $p\\a", cwd=T, tool="PowerShell"); must(False, f"cp -T '{P}/a.txt' mine/a")
if os.name == "nt": U = f"/{P[0].lower()}{P[2:]}"; told(f"D='{U}'; rm -rf \"$D/a\"", f"python -c \"open('{U}/a','w')\"", "python -c \"open('" + str(F).replace("\\", "\\\\") + "\\\\a','w')\"")
denied("cat 'Their Projects/a' Their.md", cwd=T); bad += ["another folder with a longer name"] * ("belongs" in LAST[0])
must(False, "ls", "python x.py"); bad += ["a word without need"] * ("belongs" in LAST[0]); denied("ls", cwd=F, me="THEM"); bad += ["the owner is told"] * ("belongs" in LAST[0])
import time                                                               # a long line never holds the chat
for c in ("((" * 9000, "[[ " * 9000, "$((1" * 9000, " " * 60000 + "(", "x" * 60000, "'a' \"b\" " * 8000, "cat <<E\n" * 2000, "curl " + "-" * 30000):
    for sh in ("Bash", "PowerShell"): at = time.process_time(); G.Line(c, str(M), sh); bad += [f"slow: {c[:9]!r} {sh}"] * (time.process_time() - at > 3)
if os.name == "nt": must(True, f"rm '/{P[0].lower()}{P[2:]}/a.txt'", f"rm \"{F / 'a.txt'}\"")
# the way out works while nothing of theirs is finished yet; a goal is closed also when its folder is gone, and says so
w = Path(L.duplicate(F, "ME")["work_in"]); assert (w / "a.txt").read_text() == "x" and not L.folders()[0]["safe"], "a copy without a finished goal"
(F / "a.txt").write_text("newer"); w = Path(L.duplicate(F, "ME2")["work_in"]); assert (w / "a.txt").read_text() == "newer", "unfinished work is never kept as a safe state"
import shutil; g = L.goal_set("some words", "a meaning", session="THEM")["goal"]; D = T / "Gone"; L.acquire(D, "THEM", goal=g); shutil.rmtree(D); r = L.goal_done(g); assert r["done"] and "not saved" in str(r["safe_states"]), r
print("\n".join(bad) if bad else "ok: nobody else writes in an acquired folder, everybody reads, and the way out works"); sys.exit(bool(bad))
