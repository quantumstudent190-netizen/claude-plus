# claude-logger

A shared notebook for every Claude Code session on one computer. Plain Python, one SQLite file, no dependencies. Made by the team behind [Dylem](https://dylem.pages.dev).

Claude forgets. Its context gets summarized, sessions end, you switch accounts. The notebook keeps what matters outside, where every session and every account reads the same thing:

- **Goals** in your own words, plus what "done" means, each with small steps. One is the current goal.
- **Notes and heartbeats**: who works where, on what. Sessions never edit the same files.
- **Live state** (schedules, accounts, repos, facts) and **every tool call** every session made.
- **Long jobs** (`jobs/jobs.py`): they keep running if Claude Code closes; Claude only watches them.
  Heavy jobs of all chats stand in a queue: one after another, so each has the whole speed. There are two lines, one for the processor and one (`--gpu`) for the
  graphics card. `--now` is for servers and for jobs that only wait, `--after JOB` for a chain. `jobs.py ls` shows who waits for whom.
  Jobs go on when Claude Code is closed. When the PC itself was off they are shown as "lost"; Claude starts those that are still needed again, in their order.
- **Timers** that wake the chat that set them.

| Hook | What it does |
|---|---|
| `quiet/hooks/register.ts` | the add-on: the question card, the skills for your answers, the blocker for medium and big jobs, the commands, and only answers are shown: [how a message goes](../README.md#how-a-message-goes) |
| `plus.py`, `commands.py`, `diagram.py` | what the add-on asks the disk; the one table of all commands; the diagram of Claude+ |
| `prompt_memory.py` | with your message Claude sees: a changed account, due timers, your own rules (`hooks/card.txt`, optional), the usage of each account. Once a day it saves a checked copy of the notebook |
| `logger_guard.py` | only the keeper writes goals and plans; a helper starts no helpers and writes no notes |
| `folder_guard.py` | one project folder, one writer; everybody may read, others write in their own copy (`duplicate PATH`); the folder of a goal that a helper has is the helper's alone |
| `own_guard.py` | a change to Claude+ itself asks you first |
| `web_route.py` | web pages are read with the hidden browser instead of WebFetch; the second try goes through |
| `never.py` | a wish you withdrew does not come back onto the task list |
| `after_compact.py` | a chat starts or was summarized: the directives (`claude-plus.md`), your rules and habits (a call of its own: `theirs`), and what the notebook holds |
| `afk_answer.py` | you are away (no key, mouse, controller or message for 10 minutes, or a game is open): Claude takes the first option of its question and writes it down. Money, publishing and deleting wait for you. A permission question gets the answer No meanwhile (the add-on does that), never a Yes. The question card right after your message always opens |
| `wake.py` | goes on with a chat after a reset or a switch; wakes Claude when what it waits for shows no sign of life for 5 minutes |
| `helper_end.py` | a helper that ends takes the commands it started with it: told once, then ended; jobs, the chat's own commands and those of other helpers stay; a goal it did not deliver goes back to the chat |
| `skill_list.py` | the list of the skills on this PC, with the moment each is for (`packs/when.json`) |
| `log_calls.py` | writes down every tool call |

Your own rules live in `~/.claude/claude-plus`: `rules.md` (Claude gets it in every new chat and after every summary), `habits.md` (the same), and `tools.md` (printed with the skill `tools`). Ours stand in `hooks/claude-plus.md`: when, what to do, and why, the daily getting better too; every chat gets them at its start, yours win. `hooks/directives.md` (`## SKILLS`, `## MID`) still takes your lines.

## Install

Use the one install line in the [main README](../README.md#install). By hand, from this folder: `python setup.py install`.

## Use

Same functions, two ways in: the `logger` MCP server and the command line.

```
python "$HOME/.claude-plus/logger/logger.py" goal "the user's exact words" "what done looks like"
python "$HOME/.claude-plus/logger/logger.py" state todo "goal 3/tests" "run the suite; skills: none"
python "$HOME/.claude-plus/logger/logger.py" search "invoice"
python "$HOME/.claude-plus/logger/logger.py" -h
```

`search` finds every entry with the word: notes, goals, saved facts, tool calls and every Claude Code chat (your words, Claude's replies, tool results), newest first. An exact phrase stands in single quotes inside double ones: `search "'over budget'"` (right in every shell).
Chats are kept in a separate full-text index (`transcripts.db`) that reads only new lines.

`logger.py state fact shutdown-at 22:00` (your choice, every day until you take it out with `logger.py state-del fact shutdown-at`): from half an hour before that time until three hours after it, once every account is out of usage, Claude is told to save everything and shut the PC down.

## Timers

A message for Claude at a time, after a while, or again and again:

    python "$HOME/.claude-plus/logger/logger.py" timer 35m "look at the build"
    python "$HOME/.claude-plus/logger/logger.py" timer 09:00 "check the overnight jobs" --repeat weekdays
    python "$HOME/.claude-plus/logger/logger.py" timer "friday 19:00" "weekly report" --repeat weekly
    python "$HOME/.claude-plus/logger/logger.py" timer "2027-03-01 09:00" "renew the domain"
    python "$HOME/.claude-plus/logger/logger.py" timer "0 9 * * mon" "plan the week"        # minute hour day month weekday, as in cron
    python "$HOME/.claude-plus/logger/logger.py" timers        # and: timer-del ID

`--repeat`: daily, weekly, monthly, yearly, weekdays, weekends, day names (`mon,fri`), `every 3 days`, `every 45m`, or a formula.
A timer never gets lost: if the PC was off or Claude was closed, it comes as soon as they are back, once. The Claude+ tray program wakes the chat; without it the message comes with your next one.
Timers only message Claude; they never run anything.

## Usage containers and the PC watchdog

`watchdog/watchdog.py` (comes with the install and starts with Windows; `setup.py watchdog off` ends it; needs `psutil`) gives every program on the PC a place in line. It
looks every 2 seconds, and at once when you click another window, and closes nothing:

| Container | What is in it | What it gets |
|---|---|---|
| game | games it finds by name or folder | never limited; its reserve follows its own recent busy level, at least half the PC |
| windows | Windows, launchers, sound, input and graphics drivers | never limited; a thread stays free for it |
| open | programs with a window on screen, the Claude app included | first after a game: normal priority and a full turn on the graphics card. A browser, or anything you start with a click, counts from its first moment, and for half an hour after you minimize it |
| claude | Claude, its helpers and jobs | medium priority; heavy jobs are last in line, also for the disk and the graphics card |
| apps | everything else in the background | low priority |

**No game runs:** everybody may use the whole PC except one thread, and the place in line decides. A heavy job gives way the moment your window needs the processor.
**A game runs:** nobody touches the threads of the game. Claude may only fill the PC up to 60%, background programs up to 90%, counting what everyone uses.

Measured nine times on empty Windows PCs with 4 threads (`watchdog/measure_feel.py`, the numbers of one run in `watchdog/MEASURED.md`: a made-up window draws 60 pictures a second beside a job that wants everything). With the place in line and one thread
free, no picture came late, and the job got 54% to 66% more done than under the ceiling of 60% that Claude+ had before. Without a place in line, up to 33% of the pictures came late.

    python watchdog/containers.py                      show the containers
    python watchdog/containers.py claude 40            move the ceiling for the time a game runs
    python watchdog/containers.py limit chrome 25      give one program its own ceiling, always (off removes it; claude and apps work too)
    python watchdog/containers.py game NAME            a game it did not recognise
    python watchdog/containers.py off                  give every program the whole PC back

What it cannot do: the hard ceiling is processor threads, and Claude always keeps at least one, other programs two. RAM is
softer (memory over the ceiling is handed back to Windows), graphics cards have no hard limit in Windows (others only get a
lower turn while a game runs), and programs run as administrator refuse limits. A game is not changed, except one started from
inside a container, which is let out of it. Tests: `python watchdog/test_containers.py` (add `live` for a real load).

It also stops process storms of Claude's own work: 40 copies of one program, started by the same parent within 20 seconds and all still running.
It stops the newest, keeps the 10 oldest and shows a notice. Programs you started yourself are never closed.

[Claude+ License 1.0](LICENSE): free for any work; not to be sold, not to be built into a closed or paid product.
