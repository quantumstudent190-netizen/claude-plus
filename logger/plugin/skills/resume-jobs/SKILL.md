---
name: resume-jobs
description: Claude Code restarted on the SAME account (app update, crash, closed and reopened, or a "background tasks didn't finish before the previous session ended" notice). Detached jobs kept running; only the watchers died. Check which jobs finished, act on them, re-arm one watcher per running job, carry on. Use for "/resume-jobs", "i restarted", "i'm back", "restarted claude", "resume jobs", or that orphan-task notice.
---

# /resume-jobs

Jobs started through `python ~/.claude-plus/jobs/jobs.py run ...` run detached from Claude, so a restart of Claude Code does not stop them. Only the watchers were lost. Do this, without asking:

1. `python ~/.claude-plus/jobs/jobs.py ls --all` — every job and its state (queued / running / done / failed / stopped / lost).
2. For each **done** or **failed** job: `python ~/.claude-plus/jobs/jobs.py status NAME` (log tail), act on the result exactly as if the watcher had fired (read the result, fix, continue the plan), then `python ~/.claude-plus/jobs/jobs.py forget NAME`.
3. For each **running** or **queued** job: start a new Monitor watcher with `until python ~/.claude-plus/jobs/jobs.py done NAME; do sleep 15; done; python ~/.claude-plus/jobs/jobs.py status NAME` (`python ~/.claude-plus/jobs/jobs.py rearm` prints these lines). Never restart a running job.
4. For each **lost** job (the PC was off, or its runner was ended): say so in one line, look at its log, and start it again only if the work still needs it. Several: in the order of the list, so the queue is the same as before.
5. Read logger goal_get and the project memory (resume file), then carry on with the work that was in progress. Report once, briefly: jobs finished meanwhile, jobs re-watched, jobs lost.
