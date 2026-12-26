"""python test_folder_guard.py: in a folder that another chat has acquired nobody else writes, by whatever words, and everybody may read. Only the words are judged, nothing is run."""
import io, json, os, sys, tempfile, contextlib
from pathlib import Path
T = Path(tempfile.mkdtemp()).resolve(); os.environ["LOGGER_DB"] = str(T / "logger.db"); H = Path(__file__).resolve().parent
sys.path[:0] = [str(H), str(H.parent / "logger")]; import folder_guard as G, logger as L
F = T / "Their Project"; (F / "sub").mkdir(parents=True); (F / "a.txt").write_text("x"); M = T / "mine"; M.mkdir(); L.acquire(F, "THEM"); P = F.as_posix(); bad = []


def denied(cmd, cwd=M, tool="Bash", me="ME"):
    out = io.StringIO(); sys.stdin = io.StringIO(json.dumps({"tool_name": tool, "tool_input": cmd if isinstance(cmd, dict) else {"command": cmd}, "session_id": me, "cwd": str(cwd)}))
    with contextlib.redirect_stdout(out): G.main()
    return '"deny"' in out.getvalue()


def must(want, *cases, **kw):
    for c in cases:
        if denied(c, **kw) != want: bad.append(("writes, not stopped: " if want else "reads, but stopped: ") + str(c) + str(kw))


IN = ["git commit -am fix", "git reset --hard", "git add -A", "git pull", "rm a.txt", "echo x > file.txt", "echo x >> sub/b", "sed -i s/a/b/ a.txt", "touch new", "mkdir -p x/y", "cp /etc/hosts .", "mv a.txt b.txt", "cat x | tee out.txt", "ls | xargs rm", "find . -name '*.o' -delete",
      "cd sub && rm x", "bash -c 'rm a.txt'", "true\nrm a.txt", "make > log.txt 2>&1", "git stash", "X=1 rm a.txt", "cat > n.txt <<'E'\nhello\nE"]
must(True, *IN, cwd=F)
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
if os.name == "nt": must(True, f"rm '/{P[0].lower()}{P[2:]}/a.txt'", "rm " + str(F / "a.txt").replace(" ", "' '").join("''") if False else f"rm \"{F / 'a.txt'}\"")
# the way out works while nothing of theirs is finished yet; a goal is closed also when its folder is gone, and says so
w = Path(L.duplicate(F, "ME")["work_in"]); assert (w / "a.txt").read_text() == "x" and L.folders()[0]["safe"], "a copy without a finished goal"
import shutil; g = L.goal_set("some words", "a meaning", session="THEM")["goal"]; D = T / "Gone"; L.acquire(D, "THEM", goal=g); shutil.rmtree(D); r = L.goal_done(g); assert r["done"] and "not saved" in str(r["safe_states"]), r
print("\n".join(bad) if bad else "ok: nobody else writes in an acquired folder, everybody reads, and the way out works"); sys.exit(bool(bad))
