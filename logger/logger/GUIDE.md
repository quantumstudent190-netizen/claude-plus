# Logger: shared notebook, session radar and clock for every Claude on this PC

One file, `~/.claude-plus/logger/logger.py`, one database, `~/.claude-plus/logger/logger.db` (SQLite, safe for many sessions at once).
Registered for every project as the user-scope MCP server `logger` (`claude mcp add --scope user logger -- python
~/.claude-plus/logger/logger.py serve`). If the MCP tools are not loaded in a session, use the command line: same
database, same answers.

Mini brain (off at first): `python ~/.claude-plus/setup.py brain on`, see "Mini brain" in the README; by hand: `python ~/.claude-plus/brain/brain.py ask "TEXT" "QUESTION"`.
Hidden browsers for Claude (off at first): `python ~/.claude-plus/setup.py browser on`, see "Hidden browsers" in the README.

## Why

- Context gets summarized: what is not written down is lost. Logs survive it.
- Several Claude sessions work on this PC at once. The session radar shows who works where, so two never edit the same files.
- A model has no clock. Time context says what time it is and how long each recent task took.

## Tools (MCP name / command line)

| What | MCP tool | Command line (`python ~/.claude-plus/logger/logger.py ...`) |
|---|---|---|
| Write a note | `log_write(title, body, session, project, tags)` | `write "TITLE" "BODY" --tags a,b` |
| Which days have notes | `log_span(query, project)` | `span [--query X]` |
| Titles in a day or day zone | `log_list(days="2026-12-09" or "2026-12-01..2026-12-09", query, project)` | `list 2026-12-09` |
| Read notes | `log_read(ids="3,7")` | `read 3 7` |
| Say where you are | `heartbeat(doing, project, files)` | `heartbeat "what I do" --files "a.py,b.py"` |
| Who else is working | `sessions(hours=24)` | `sessions` |
| Start / end a task | `task_start(title)` / `task_end(task, outcome)` | `start "TITLE"` / `end [ID] --outcome done` |
| Time context | `time_context(n=10, everyone=False)` | `time 10 [--all]` |
| User goal (their words + your meaning) | `goal_set(words, meaning)` / `goal_get()` / `goal_done(goal)` | `goal "WORDS" "MEANING"` / `goals` / `goal-done ID` |

Finding a note: `log_span` (which days) -> `log_list` (titles of a day or a span of days) -> `log_read` (the full text).

Session id: pass `session` (or `--session`); default is `$CLAUDE_SESSION_ID`, then `$LOGGER_SESSION`, then the parent
process. Use the same id for the whole session (your conversation's session id is best).

## The routine (required)

1. **Session start:** `sessions` (who is alive and on which files), `time_context`, and `log_list` for today and the
   project, to pick up where things stood.
2. **Every task switch, every notification (a background job ended, a message arrived) and every milestone, however
   small:** `log_write` a short note (what happened, numbers, what is next) and `heartbeat` (what you now do, which files).
3. **Around each task:** `task_start` when it begins, `task_end` when it ends (outcome: done / failed / parked).
4. **Before editing files:** check `sessions`; if an alive session lists those files, do not touch them; log it and work
   elsewhere or ask the user.
5. **When you lose track of time** (long waits, after a summary, before saying "a while ago"): `time_context`.

Notes are plain facts, never secrets: no passwords, keys, recovery codes or licence keys.

## Goals drive everything (owner's orders 2026-12-15)
- Many goals can be open at once (one per folder or several). Set each with the owner's exact words + your meaning.
- `hooks/goal_gate.py` (PreToolUse): no open goal for the folder -> every tool is refused (the logger, questions and
  tool loading stay free). Anything that keeps running (background Bash, Monitor, subagent, new session) must say
  "goal N" in its description; detached jobs: `jobs.py run NAME --goal N ...` (refused without an open goal).
- `hooks/keep_going.py` (Stop): an open goal of the folder with no job running for it -> stop refused, that goal named
  (other goals that are only waiting on jobs are listed). All open goals waiting on jobs -> one reminder of the
  mid-task rules, then the turn may end. A goal finished in the last day, nothing running -> one reminder of the
  end-of-task rules. Rules live in `hooks/directives.md` (MID / END sections; edit them there).
- Escapes: `hooks/ASKED` (write just before a real question to the owner), `hooks/ALLOW_STOP` (owner: turn it all off).

## Supreme memory (2026-12-16)
- `state` table: live things by container. `logger.py state schedule cloud/trig_X '{"cron":...}'`, `logger.py states schedule`, `logger.py state-del job old`. Both accounts write here; `account` column says who.
- `calls` table: every tool call (hooks/log_calls.py, PostToolUse). `logger.py calls 30 --tool Bash`.
- hooks/prompt_memory.py (UserPromptSubmit): reminds to update memory/schedules/state and lists what state holds.

TIMERS (owner 2026-12-16): `logger.py timer WHEN MESSAGE [--repeat R]` (WHEN = 09:00 / 7PM / 35m / 1h30m, PC clock; R = yes/daily/weekly/monthly/yearly/weekdays/weekends/mon,fri/every 3 days). Timers ONLY message Claude, never run anything. Delivery: a Monitor running `logger.py --session ID timer-watch` (ends on fire: re-arm it, and re-arm each 30-60 min while waiting); the prompt hook lists due/next timers.

## Goals for other sessions (2026-12-17)
Every session sees every goal (`logger.py goals --all`) and every todo (`states todo`). To give work to another
session: `logger.py goal "words" "meaning" --for SESSION_ID` (or `--for main` = the session holding the final goal);
MCP goal_set(for_session=...). It is stored as that session's goal, marked `added_by_other_session`; its stop hook
shows "ADDED BY ANOTHER SESSION ...: check it before acting". Todos a session adds carry its session id in the state row.

## brief + progress (2026-12-19)
- `logger.py brief`: open goals + every todo split FREE / waits running job / waits outside / waits DEAD job, + unread finished jobs, in one call.
- `logger.py progress-set ITEM PCT "why"` keeps the old value and why; `logger.py progress` shows each part, its change and the overall (mean). Reports quote these, never fresh guesses.

## Memory folds (inspired by Billion Context, 2026-12-19)
Billion Context keeps month-long chats small by folding old message ranges into detailed summaries that can be unfolded again. The logger does the same for notes:
- `logger.py memory` — how many notes are folded, and older days with many loose notes (candidates, with their id ranges).
- `logger.py fold "1..40 52" "title" "detailed summary"` — fold notes into one summary. Nothing is deleted: `list` shows the fold in their place.
- `logger.py fold-read N [--notes]` — read a fold's summary, or the original notes too (decompress).
- `logger.py unfold N` — undo a fold.
- `logger.py recall "words"` — search everything, folded or not, best matches first.
- `logger.py search "keyword"` (MCP `search`) — EVERY entry holding it: notes (folded too), folds, goals, state (facts, todos,
  schedules), the tool-call log and every chat transcript (owner words, Claude replies, tool inputs and results), newest first.
  Several words = all must appear; "quoted words" = exact phrase; `--where notes,chats` narrows; `--in-session ID`.
  Chats come from `transcripts.db` (trigram full-text index, rebuildable), updated by only the new bytes each search
  (20 s budget); `logger.py tx-index` brings it fully up to date. Use it before saying "I don't remember".
MCP: fold, unfold, fold_read, recall, memory_status. Refuses empty summaries, missing ids and double folds by name.

## Folder acquisition (owner 2026-12-19)
One project folder, one writer. The keeper alone runs `acquire PATH OWNER --goal N` / `release PATH`.
- hooks/folder_guard.py refuses Edit/Write and writing shell commands into an acquired folder from any other session.
- `goal-done` saves each folder of that goal as its latest SAFE state (copy under logger/safe/).
- Other agents run `duplicate PATH`: their own copy of the latest safe state (under logger/work/), and work there.
- `snapshot PATH` saves a safe state by hand; `folders` lists owners and safe states; `owner PATH` says who holds a path.
Tests: python -u logger/test_logger.py

## Waiting on a task or keeper (owner 2026-12-19)
keep_going.py lets a turn end while background tasks or subagents run, when together they name every active goal of the session (text like "goal 64" or "G-64" in their description/prompt/command). Parked goals (all todos waiting on outside things) do not count. So: start the keeper or a background task with the active goal number(s) in its prompt, then you may wait for its notification.
