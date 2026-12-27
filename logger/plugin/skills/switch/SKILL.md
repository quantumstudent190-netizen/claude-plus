---
name: switch
description: The Claude account of this PC was changed (another account is signed in now). Find what changed because of it, repair it unless that would be double work, then carry on with the work in progress. Use for "/switch", "switched", "i've switched accounts", "other account", "now on account B", "swapped account".
---

# The account changed

It is a heads-up, not a new task. Check quickly, without asking, then go straight back to the work.

1. **What belongs to one account only**
   - **Connected apps (connectors, MCP):** their ids change. A chat that ran through the change can still hold the one of the account before: it says "connected" and answers 404. Look with ToolSearch for the tools under a new id; none there: use another way until the chat is opened anew. Never send from another mailbox than before. One is missing: give the person the link to connect it.
   - **Planned runs in the cloud:** list them here. The other account already does the job: do not make it again, the same work would be done twice.
   - **Planned runs of the app:** `list_scheduled_tasks` shows only this account's. A needed one is missing: make it again from its `SKILL.md` in `~/.claude/scheduled-tasks`, under a new id.
   - **Thinking of the model:** it is lost with the account. Decisions and their why stand in the notebook: read them there.
2. **What both share:** files, git, memory, the notebook, jobs, the timers of the system, browser sign-ins. Leave them. Only an account id written into them by hand is corrected; better a name than an id, so the next change needs nothing.
3. **Jobs:** `python ~/.claude-plus/jobs/jobs.py ls --all`. Running ones get a new watcher (`jobs.py rearm` prints it), finished ones are read and acted on. Never start one that already runs.
4. **Repair** each real gap, **skip** what would be double, **note** new ids only when they are needed later.
5. **Carry on** from the last state. Do not begin again.

One short report: what changed, what was repaired, what was skipped and why, where the work stands.
