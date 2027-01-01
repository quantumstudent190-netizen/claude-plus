# The notebook: how Claude uses it

One program, `~/.claude-plus/logger/logger.py`, one file, `~/.claude-plus/logger/logger.db` (safe for many sessions at once). Tools and commands do the same.

| What | Tool | Command (`python "$HOME/.claude-plus/logger/logger.py" ...`) |
|---|---|---|
| Write a note | `log_write` | `write "TITLE" "BODY"` |
| Days with notes, titles of a day, full text | `log_list`, `log_read` | `list`, `list 2026-12-09`, `read 3 7` |
| Find anything, old chats too | `search` | `search "WORDS"` (`--where notes,chats` narrows) |
| Say where you work; see who else does | `heartbeat`, `sessions` | `heartbeat "WHAT" --files "a.py,b.py"`, `sessions` |
| The current goals and their steps | `goal_get` | `goals` |
| Live things: facts, schedules, accounts | `state_set`, `state_get` | `state KIND KEY VALUE`, `states KIND` |
| Wake this chat later | `timer_set`, `timer_list` | `timer WHEN "MESSAGE"`, `timers` |
| The owner's own words, as proof | `owner_said` | `owner-said "SOME OF THE WORDS"` |

## The routine
1. **Start:** `sessions` and today's `list`.
2. **New fact, decision or milestone:** write it down at once, short, with numbers. Never secrets.
3. **Before you edit:** a file that an alive session lists is theirs. `folders PATH` says who owns a folder; `duplicate PATH` gives you your own copy.
4. **Do not remember something?** `search` first, then say so.

## Goals
- Small and clear, one is the current one: the oldest open goal of the chat. Its steps are state rows `todo`, key `goal N/step`.
- What was clicked on the question card is a row `choice CHAT/NUMBER` (the add-on writes it). It stays on until the keeper removes it with `state-del choice KEY`.
- Only the keeper writes goals, steps and plans, after the plan is approved, and closes them only with proof. Asked for "perfect": `goal-done` refuses until a row `state perfect "goal N" "clean: WHO, WHEN, what was searched, what small points are left"` stands there. Everybody may read them.
- For another chat: `goal "WORDS" "MEANING" --for SESSION_ID`.
- A long command: `jobs.py run NAME --goal N -- COMMAND`. It waits its turn; `--now` for a server or a job that only waits.

## Folders
One project folder, one writer. The keeper runs `acquire PATH OWNER --goal N` and `release PATH`. A finished goal saves its folders as a safe state (under `logger/safe`); `snapshot PATH` does it by hand. Another chat gets a copy to work in with `duplicate PATH`: of the latest safe state, or of the folder as it is when there is none yet.
