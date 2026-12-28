"""A goal handed to a helper: it has the goal alone, a folder of its own and a branch of its own, so several goals go on at the same time and nobody meets anybody.
logger.py hand-over GOAL REPO   prints the head of the brief | deliver GOAL   the helper: merges its branch and clears away folder and branch, here and online | take-back GOAL   the main chat works on it itself again
While a goal is handed over it is not the current goal of the chat (hooks/plus.py), and only a helper may write in its folder (folder_guard.py)."""
import contextlib, json, os, re, subprocess, time
from pathlib import Path
MARK = "GOAL {} IS YOURS"


def git(at, *a, ok=False):
    r = subprocess.run(["git", "-C", str(at), *a], capture_output=True, text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, env={**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_EDITOR": "true"})
    if r.returncode and not ok: raise ValueError(f"git {' '.join(a[:2])}: {(r.stderr or r.stdout).strip()[-400:]}")
    return r


def out(at, *a): return git(at, *a).stdout.strip()


def handed(L, goal=None):
    """{goal: what was written down} of every goal a helper has now"""
    d = {r["key"]: json.loads(r["value"]) for r in L.state_get("handed", str(goal) if goal else "")}
    if goal and str(goal) not in d: raise ValueError(f"goal {goal} is with no helper")
    return d


def hand_over(L, goal, repo, session=None):
    c = L.db(); g = c.execute("SELECT * FROM goals WHERE id=? AND done IS NULL", (goal,)).fetchone(); me = L.who(session)
    if not g: raise ValueError(f"no open goal {goal}")
    if g["session"] != me: raise ValueError(f"goal {goal} belongs to another chat")
    if str(goal) in handed(L): raise ValueError(f"goal {goal} is with a helper already; back to you: take-back {goal}")
    top = Path(out(repo, "rev-parse", "--show-toplevel")); base = out(top, "symbolic-ref", "--short", "HEAD"); branch = f"goal-{goal}"; to = L.WORK / f"{top.name}-{branch}"
    git(top, "rev-parse", "--verify", "HEAD"); git(top, "worktree", "prune"); left = len(out(top, "status", "--porcelain").splitlines())
    if not (to / ".git").exists():
        to.parent.mkdir(parents=True, exist_ok=True); there = not git(top, "rev-parse", "--verify", "-q", f"refs/heads/{branch}", ok=True).returncode
        git(top, "worktree", "add", *([str(to), branch] if there else ["-b", branch, str(to), base]))
    L.state_set("handed", str(goal), json.dumps({"repo": top.as_posix(), "base": base, "branch": branch, "folder": to.as_posix(), "session": me}), session)
    steps = "\n".join(f"  {r['key'].split('/', 1)[1]}: {r['value']}" for r in L.state_get("todo") if r["key"].startswith(f"goal {goal}/"))
    me_ = f'python "{(Path(__file__).with_name("logger.py")).as_posix()}"'
    return {"goal": goal, "folder": to.as_posix(), "branch": branch, **({"note": f"{left} changed files in {top.as_posix()} are not committed: the helper does not see them"} if left else {}), "brief": f"""{MARK.format(goal)}, nobody else works on it. Its words: {g['words']}
What it means: {g['meaning']}
{('Its steps:' + chr(10) + steps) if steps else 'It has no steps.'}
- Work only in {to.as_posix()} (branch {branch}, made from {base}); there you may commit. Jobs of jobs.py get --goal {goal}.
- Goals and steps are closed by the main chat, never by you.
- Finished, tests green, all committed: run, from outside your folder:  {me_} deliver {goal}  It brings your work into {base} and clears your folder and branch away. It names files that clash: put both sides together there, test, commit, run it again.
- You cannot finish it: commit what is good, do not deliver, and begin your answer with NOT DONE and what is missing.
- Your answer: what changed, and the proof lines you saw yourself."""}


def holder(top, base):
    """the folder where the main line is checked out (None: nowhere). Refused only while the main line itself is being rebased, in whatever folder: git puts its old state back over the delivery when that ends. A merge there git refuses by itself; what goes on in other branches is nobody's hurdle"""
    at = None
    for part in out(top, "worktree", "list", "--porcelain").split("\n\n"):
        lines = part.splitlines(); path = lines[0][9:]
        if not Path(path).is_dir(): continue
        if f"branch refs/heads/{base}" in lines: at = path
        if not (Path(path) / ".git").exists(): continue
        d = Path(path) / out(path, "rev-parse", "--git-dir")
        for n in ("rebase-merge/head-name", "rebase-apply/head-name"):
            if (d / n).is_file() and (d / n).read_text(encoding="utf-8").strip() == f"refs/heads/{base}": raise ValueError(f"{base} is being rebased in {path}: that has to end first, then deliver again. Nothing was changed")
    return at


@contextlib.contextmanager
def alone(top):
    """one delivery at a time in a project: git itself stumbles when two merges change one folder at the same moment. The system frees the lock when the program ends, however it ends"""
    f = open(Path(top) / out(top, "rev-parse", "--git-common-dir") / "handover.lock", "a+b")
    try:
        for again in range(1200):
            try:
                if os.name == "nt": import msvcrt; f.seek(0); msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
                else: import fcntl; fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError: time.sleep(.1)
        else: raise ValueError("another delivery has been going on for 2 minutes; deliver again")
        yield
    finally: f.close()


def deliver(L, goal):
    with alone(handed(L, goal)[str(goal)]["repo"]): return deliver_(L, goal)


def deliver_(L, goal):
    h = handed(L, goal)[str(goal)]; to, top, base, branch = h["folder"], h["repo"], h["base"], h["branch"]
    here = Path.cwd().resolve()
    if here == Path(to).resolve() or Path(to).resolve() in here.parents: raise ValueError(f"you stand in the folder that goes away. Step out first: cd \"{top}\"")
    holder(top, base)
    if out(to, "status", "--porcelain"): raise ValueError(f"not everything is committed in {to}")
    if out(to, "rev-parse", "HEAD") != out(top, "rev-parse", f"refs/heads/{branch}"): raise ValueError(f"{to} does not stand on its branch {branch}")
    if out(to, "rev-list", "--count", f"refs/heads/{base}..HEAD") == "0": raise ValueError(f"nothing to deliver: {branch} holds no new commit. Give the goal back: take-back {goal}")
    for again in range(20):                                                 # another helper may deliver in the same moment: then its work comes in first
        was = out(top, "rev-parse", f"refs/heads/{base}")
        if git(to, "merge", "--no-edit", was, ok=True).returncode:
            clash = out(to, "diff", "--name-only", "--diff-filter=U").splitlines()
            if clash: raise ValueError(f"your work and {base} clash in: {', '.join(clash)}. Put both sides together in {to}, test, commit, deliver again")
            git(to, "merge", "--abort", ok=True); continue
        at = holder(top, base); r = git(at, "merge", "--ff-only", branch, ok=True) if at else git(top, "update-ref", f"refs/heads/{base}", f"refs/heads/{branch}", was, ok=True)
        if not r.returncode: break
        if out(top, "rev-parse", f"refs/heads/{base}") == was and "lock" not in r.stderr: raise ValueError(f"{base} in {at or top} could not take it, nothing was changed there: {r.stderr.strip()[-400:]}")
        time.sleep(.2)
    else: raise ValueError(f"{base} was busy the whole time; deliver again")
    new = out(top, "rev-parse", "--short", f"refs/heads/{base}"); said = []
    remote = git(top, "config", f"branch.{base}.remote", ok=True).stdout.strip() or "origin"
    online = git(top, "ls-remote", "--exit-code", "--heads", remote, branch, ok=True).returncode if remote in out(top, "remote").split() else 2      # 2: not there
    if online not in (0, 2): said.append(f"{remote} could not be reached: if the branch {branch} went online, it is still there. Later: git push {remote} {base}, then git push {remote} --delete {branch}")
    if online == 0:      # its branch went online too: first the work is there in the main line, then the branch goes
        r = git(top, "push", remote, f"refs/heads/{base}", ok=True) if git(top, "merge-base", "--is-ancestor", f"refs/heads/{branch}", f"refs/heads/{base}", ok=True).returncode == 0 else None
        r = git(top, "push", remote, "--delete", branch, ok=True) if r and not r.returncode else r
        if not r or r.returncode: said.append(f"the online branch {branch} is still there: {r.stderr.strip()[-200:] if r else ''}")
    L.state_del("handed", str(goal)); said += clear(h)
    return {"delivered": goal, "into": base, "commit": new, **({"left behind": said} if said else {})}


def clear(h):
    """the folder and the branch go; only called when the main line holds every commit of the branch. What could not go is told"""
    said = []; r = git(h["repo"], "worktree", "remove", "--force", h["folder"], ok=True)
    if r.returncode: said.append(f"{h['folder']}: {r.stderr.strip()[-200:]}"); git(h["repo"], "worktree", "prune", ok=True)
    r = git(h["repo"], "branch", "-D", h["branch"], ok=True)
    if r.returncode: said.append(f"branch {h['branch']}: {r.stderr.strip()[-200:]}")
    return said


def take_back(L, goal):
    h = handed(L, goal)[str(goal)]; L.state_del("handed", str(goal))
    if not Path(h["folder"]).is_dir(): return {"taken back": goal}
    r = git(h["folder"], "status", "--porcelain", ok=True); n = git(h["folder"], "rev-list", "--count", f"refs/heads/{h['base']}..HEAD", ok=True)
    if r.returncode or r.stdout.strip() or n.stdout.strip() != "0": return {"taken back": goal, "its work so far": h["folder"], "branch": h["branch"], "note": "hand-over gives exactly this to the next helper"}
    return {"taken back": goal, **({"left behind": x} if (x := clear(h)) else {})}


def of_helper(text):
    """the goal a brief hands over, or None"""
    m = re.search(MARK.format(r"(\d+)"), text); return int(m[1]) if m else None


def goal_of(chat):
    """the goal that the brief of this helper hands over: only the first message of its chat file counts. None: no such brief"""
    try:
        with open(chat, encoding="utf-8", errors="replace") as f:
            for l in f:
                m = json.loads(l)
                if m.get("type") == "user": return of_helper(json.dumps(m.get("message"), ensure_ascii=False))
    except (OSError, ValueError, AttributeError): pass
