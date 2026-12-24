# claude-logger

A shared notebook, to-do list and finish line for every Claude Code session on one computer. Plain Python, one SQLite
file, no dependencies. Made by the team behind [Dylem](https://dylem.pages.dev).

Claude forgets. Its context gets summarized, sessions end, you switch accounts. claude-logger keeps what matters outside
the context window, where every session (and every account) reads the same thing:

- **Goals** in your own words, plus what "done" means. A summary can never blur them.
- **To-dos** under each goal, each one marked with the job it waits on.
- **A final goal** per project folder: the finish line, kept after every smaller goal is done.
- **Notes, heartbeats, tasks and a clock**: who works where, on what, since when. Sessions never edit the same files.
- **Live state** (schedules, accounts, repos, facts) and **every tool call** every session made.
- **Detached jobs** (`jobs/jobs.py`): long commands keep running if Claude Code closes; Claude only watches them.

And hooks that keep Claude honest:

| hook | what it does |
|---|---|
| `keep_going.py` (Stop) | refuses to end a turn while a goal is open and nothing runs for it, while a to-do does not wait on a running job, while your last message is not on the list, or while the folder's final goal is open with no goal under it. A usage limit always lets it stop. |
| `report_due.py` (Stop) | points out, once, that a finished task list in the Claude app has no `/pstatus` report yet |
| `goal_gate.py` (PreToolUse) | reminds Claude to set a goal and its full task list before working, and to name the goal of every background job. |
| `prompt_memory.py` (UserPromptSubmit) | marks each message so it must land on the to-do list; shows what the shared state holds. |
| `pace_gate.py` (PreToolUse on Agent) | starts a new helper only when the usage forecast has room for its kind: Haiku, Sonnet, Opus or Fable (settings: right-click, Accounts…, the sliders button; off by default). |
| `log_calls.py` (PostToolUse) | records every tool call. |
| `live.py` (PostToolUse) | live warnings: the mini brain compares each action with your CLAUDE.md files and this chat's rules in the background; a warning reaches Claude at its next step and stops nothing. |
| `after_compact.py` (SessionStart) | after a summary, puts back your rules and the live state. |
| `afk_answer.py` (AskUserQuestion, Windows) | when you are away 10+ minutes, Claude takes its own recommended option and logs it; money, publishing and deleting stay on hold. |

Your rules live in `hooks/directives.md` (`## SKILLS`, `## MID`, `## END`): the hooks print them so Claude checks each one.

## Install

Use the one install line in the [main README](../README.md#install-windows-powershell). By hand, from this folder: `python setup.py install`.
Then write your own rules in `~/.claude-plus/hooks/directives.md`.

Escape hatches: create `~/.claude-plus/hooks/ALLOW_STOP` to turn the stop gate off; `~/.claude-plus/hooks/ASKED` lets one turn end for a real question.

## Use

Same functions, two doors: the `logger` MCP server and the command line (`logger.py -h` lists every command).

```
python ~/.claude-plus/logger/logger.py goal "the user's exact words" "what done looks like"
python ~/.claude-plus/logger/logger.py state todo "goal 3/tests" "run the suite; waits: testjob"
python ~/.claude-plus/logger/logger.py state final "C:/work/myapp" "1.0 shipped and announced"
python ~/.claude-plus/logger/logger.py -h
```

Several Claude accounts on one PC share the same logger: `accounts`, `account-add EMAIL`, `account-del EMAIL`. The
logger never signs in or out; it only remembers which account hit its limit, so the next one picks up from the same list.

## Memory that stays small and true

- **Folds** (inspired by Billion Context): `fold "1..40" "title" "summary"` turns many notes into one summary; nothing is
  deleted, `fold-read N --notes` and `unfold N` bring them back, `recall "words"` searches folded and loose notes alike.
- **Search everything**: `search "keyword"` finds every entry holding it: notes, folds, goals, saved facts, the tool-call
  log and every Claude Code chat transcript (your words, Claude's replies, tool inputs and results), newest first.
  `"quoted words"` = exact phrase. Chats are kept in a separate full-text index (`transcripts.db`) that reads only new lines.
- **Guards**: a user goal must quote the owner's own words (checked against the chat) and covers at most 40 calls; the stop
  hook refuses to stop while any step is free, even when a background task runs, unless a task names that step.
- **Memory updater**: `memory-update` folds every day older than 2 days into a summary of its note titles, and scans your
  agent prompts, CLAUDE.md files, skills and memory files for facts that went stale: paths that no longer exist and
  time-bound words like "currently". It only reports them (state `memory/last-update`); nothing true is deleted by a guess.
  The prompt hook runs it once a day.

## Keeper, guards and helpers

- `plugin/agents/logger-keeper.md`: a subagent that is the only writer of goals, to-dos and plans. It checks every claim with its
  own commands before writing, and can freeze a plan. `hooks/logger_guard.py` blocks everyone else from writing them.
- `hooks/folder_guard.py`: one project folder, one writer; other sessions get their own copy (`duplicate PATH`).
- Helper subagents report only to the main session: `goal_gate.py` blocks them from starting agents, sending messages or
  writing logger notes. How many may run, and of which model, is decided by the usage forecast alone (`pace_gate.py`).
- `user-goal "WORDS"`: the user's own words let a session work without a planned goal for 6 hours (small asks, or fixing
  the logger itself). A command containing `USER_GIVEN_GOAL` passes too, even when the database is broken. Both are
  written to `logger/user_given_goal.log`.
- Optional: `logger.py state fact shutdown-at 22:00` makes the prompt hook suggest shutting the PC down near that time
  once every account is out of usage.

## After a usage limit

`limit-stopped` lists every session whose last message is a usage-limit error. The Claude+ switcher wakes the unfinished ones
in the app, 2 minutes after the limit of the account in use resets. It never changes the account for that.

MIT licence.

## Usage containers, the PC watchdog and the smart queue

`watchdog/watchdog.py` (comes with the install and starts with Windows; `setup.py watchdog off` ends it; needs `psutil`) puts every program on the PC in a container that
sizes itself every 2 seconds, and at once when you click another window, without closing anything:

| Container | What is in it | What it gets |
|---|---|---|
| game | games it finds by name or folder | never limited; its reserve follows its own recent busy level, at least half the PC |
| windows | Windows, launchers, sound, input and graphics drivers | never limited; a thread stays free for it |
| open | programs with a window on screen, the Claude app included | always at least half the PC, up to 90%; the one you are using has normal priority, the others give way to a game. A browser, or anything you start with a click, counts from its first moment, and for half an hour after you minimize it |
| claude | Claude, its helpers and jobs | medium priority, may only fill the PC up to 60%; long heavy jobs are also last in line for the disk and the graphics card |
| apps | everything else in the background | low priority, what it lately needed plus room to grow |

    python watchdog/containers.py                      show the containers
    python watchdog/containers.py claude 40            move a ceiling while everything keeps running
    python watchdog/containers.py limit chrome 25      give one program its own ceiling (off removes it)
    python watchdog/containers.py game NAME            a game it did not recognise
    python watchdog/containers.py off                  give every program the whole PC back

What it cannot do: the hard ceiling is processor threads, and Claude always keeps at least one, other programs two. RAM is
softer (memory over the ceiling is handed back to Windows), graphics cards have no hard limit in Windows (others only get a
lower turn while a game runs), and programs run as administrator refuse limits. A game is not changed, except one started from
inside a container, which is let out of it. Tests: `python watchdog/test_containers.py` (add `live` for a real load).

The watchdog also stops process storms: 40 copies of one program, started by the same parent within 20 seconds and all still
running. It stops the newest, keeps the 10 oldest and shows a notice. Builds (many tiny programs that end by themselves) and
browser tabs are left alone. `jobs/jobs.py run NAME --goal N --low` queues heavy jobs: one always runs, more start
while CPU, RAM and GPU have room, and the newest pause when the PC gets busier.

## Timers

A message for Claude at a PC-clock time or after a countdown, once or repeating:

    python logger/logger.py timer 09:00 "check the overnight jobs" --repeat weekdays
    python logger/logger.py timer 35m "look at the build"            # once
    python logger/logger.py timer 7PM "evening report" --repeat yes  # daily at 19:00
    python logger/logger.py timer 2h "stretch" --repeat yes          # every 2 hours
    python logger/logger.py timers / timer-del ID

**Alarms** are set by date, and never get lost: if the PC was off or Claude was closed, the message comes as soon as they are back (once,
however often it was missed). They wake the chat that set them, through the Claude+ tray program, without a Monitor.

    python logger/logger.py alarm "renew the domain" --day 2027-03-01 --time 09:00
    python logger/logger.py alarm "weekly report" --formula "0 9 * * mon"            # minute hour day month weekday, as in cron
    python logger/logger.py alarm "pay rent" --day friday --time 7PM --formula "0 19 1 * *"   # first on Friday, then on every 1st

`--repeat`: daily, weekly, monthly, yearly, weekdays, weekends, day names (`mon,fri`), `every 3 days`, `every 45m`.
Delivery: run `logger.py --session ID timer-watch` as a Claude Code Monitor (it prints the message and ends, which
wakes Claude); the prompt hook also lists due and upcoming timers. Timers only message Claude; they never run anything.
MCP tools: timer_set, alarm_set, timer_list, timer_del.
