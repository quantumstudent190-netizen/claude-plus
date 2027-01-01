---
name: tools
description: Every tool Claude+ gives you, with the moment to reach for it, who does which work (helper, worker, advisor), and the person's own list of tools. Use before new work, before doing by hand what a program does, when a tool fails or seems to be missing, and for "which tool", "do we have", "what can you use".
---

# Tools

Look here before you do it by hand, write a script, or say "I cannot". The person's own list, `~/.claude/claude-plus/tools.md`, is printed below this one when there is one. `P` = `python ~/.claude-plus`; the whole path stands in quotes when it holds a space.

## Who does it
| Who | Model | For |
|---|---|---|
| `helper` | Haiku | no real thinking: run, fetch, sort, copy, count, search, run tests |
| `worker` | Sonnet | real work with a clear end: code, texts, repairs, judging a result |
| `advisor` | Opus | a second mind before a hard decision; only reads |
| `art` | Opus | what people see and hear: films, music, pages, posts; gives you files and texts, publishes nothing |
| `logger-keeper` | Sonnet | the only one who writes goals and plans |
| you | | plan, brief, check, decide; what is seen (design, pictures) goes to the strongest model |

**How many?** With each message you see the usage of every account. Much room: one for each piece that can run on its own, side by side. Over 80% of a limit: one at a time, the smallest model that can do it. The work itself never stops for a limit. Two never write the same file. A brief holds: the words of the person, `LOAD:` lines, the number of the goal (jobs ask for it), what done means, how to prove it.

## At this moment, this tool
| Moment | Tool |
|---|---|
| Something that is done the same way each time: goals, note, find, timer, jobs, accounts, status page, plan page, diagram ... | the tool `command` of Claude+ ; the person types the same with a slash |
| The text of a skill, a part inside one, a file beside it | the command `guide NAME [FILE]`. Never open the files of Claude+ yourself: Claude Code would ask the person |
| A skill that stands in no branch of the card | the command `place "SKILL, SKILL" "BRANCH, BRANCH"`; the first message of a day names them |
| Something from the past: a decision, a file, an old chat | `P/logger/logger.py search "WORDS"`; a fact: `state_get`; their exact words: `owner_said` |
| A new fact, decision or milestone | `log_write`; a lasting fact: `state_set` |
| A whole goal for a helper, several at the same time | the command `handover GOAL REPO` prints the head of its brief (folder, branch, steps); it delivers by itself; `take-back GOAL` makes it yours again |
| Before you touch a folder: who else is there | `sessions`, `P/logger/logger.py folders PATH`; your own copy: `duplicate PATH` |
| Something at a day and time, once or every day, also after the PC was off | `timer_set`, `timer_list` |
| Two files or more to read | `P/mind/mind.py load A B:10-80`; a set with a name: `pack NAME A B` |
| Something from before a summary | `P/mind/mind.py window N WORD` |
| A command over 2 minutes | `P/jobs/jobs.py run NAME --goal N -- COMMAND`; it goes on when Claude restarts (not when the PC was off) and waits its turn behind the heavy jobs of other chats. `--gpu` = needs the graphics card, `--now` = a server or a job that only waits, `--after JOB` = a chain |
| Heavy work that needs no Windows and not this PC | `P/kaggle/kaggle_run.py push NAME REPO "COMMAND"`: a free computer of Kaggle; with a graphics card: `--gpu-or-cpu`, no card after 5 minutes = it runs without |
| The work should go on in the cloud with this whole setup, or the PC will be off | `P/cloud/cloud.py push`: copies the setup into the person's own private GitHub repo `claude-setup`, afterwards by itself every 30 minutes while the PC is on; needs Git and GitHub's `gh`, and says so when one is missing. In the cloud `cloud.py pc` tells whether the PC is on, `cloud.py check` what works there |
| Read a web page | browser **Obscura**: `browser_navigate`, `browser_markdown`; light and hidden |
| Click, type, fill a form, a page behind a sign-in | browser **gunwale**: `browser_navigate`, `browser_snapshot`, `browser_click`, `browser_type` |
| Sign-ins from their own browser are needed | they load the add-on in `~/.claude-plus/browser/obscura-sync` themselves; never ask for a password |
| The PC is slow, or a game must stay smooth | `P/watchdog/containers.py`; `P/watchdog/measure_feel.py` measures whether a window stays smooth beside a heavy job |
| They forbid something for good | `P/hooks/never.py add "THEIR WORDS"` |
| A limit is near, another account | the account switcher does it at 100% by itself; by hand: right-click in a chat, **Accounts…** |
| This chat must, or must not, go on after a limit resets | `P/hooks/wakemark.py on` or `off` |
| What did every part do, what did not happen | the command `problems`; all of it: `P/logger/full_log.py` |
| The end of a job: what went wrong most | `P/improve/issues.py round` |
| No skill of yours fits, and others surely did this work before | skill `find-skills`: it searches the open directory skills.sh (more than a million skills by strangers). First your own list. Then, before one goes in: read every file of it (does it load programs, send something out, ask for keys?), look at its licence, and ask the person. Needs Node.js; `DISABLE_TELEMETRY=1` before the command keeps the search tool from reporting its use |
| Watch a video (link or file) | skill `claude-real-video` |
| Skills for design, code, video, Blender, Roblox, music, 3D web | on after an install: `P/setup.py pack list`; `pack off NAME` or `pack on NAME` |
| A part of Claude+ on or off | `P/setup.py parts`; the newest version now: `P/setup.py update` |

## Skills
`planmode` before building; `fast-route` when the work goes round in circles or they want it now; `laziness`, `ponytail` (pack code), `generalize`, `robustness`, `one-piece` while planning and building; `second-check`, `good-habits`, `pstatus` at the end; `perfect` for the search round after round, on any target; `ownership` in every project (proof that it is theirs, licences of others); `ship-everywhere` after a change to a product; `normalize` after a job with many rounds, so the next one is right at once; `owner-audit` to see all of a project; `release` for a new version; `switch` after the account changed; `resume-jobs` after a restart; `own-rules` to take the person's rules into Claude+; `keeper` is typed by the person only.

## Beside Claude+
Look at the tools of this chat too, also those that are only listed by name (ToolSearch loads them): connected apps, a browser inside the app, pictures in the chat, planned runs, other chats. A tool for exactly this app beats a browser, a browser beats clicking on the screen.

A tool fails: read its error, repair it or take the next one, and say so. A new tool, or one that is gone: one line into `~/.claude/claude-plus/tools.md` at once (moment, tool, how to call it; never a key or password).
