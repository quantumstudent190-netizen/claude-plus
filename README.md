# Claude+

<picture><source media="(prefers-color-scheme: dark)" srcset="media/name-dark.svg"><img alt="Claude+: an open door" src="media/name-light.svg" height="120"></picture>

Claude+ is **claude-logger** and **claude-account-switcher** merged into one tool for Claude Code on Windows, Linux and macOS.
Made by [Lemwright](https://lemwright.pages.dev), the team behind Dylem. An independent project, not made by Anthropic. Free, and all of its source is here to read, change and share. Use it for any work; only do not sell it or build it into a closed or paid product ([license](LICENSE)). See it move: **[lemwright.pages.dev/claude-plus](https://lemwright.pages.dev/claude-plus/)**

- **Logger** (`logger/`): a shared notebook for every Claude Code session on one PC: goals in your own words,
  to-dos, notes, timers, live state, and long jobs that go on when Claude restarts.
- **The door** (`logger/hooks/door.py`): one small tip and a few yes or no questions with each message of yours, every 12th action and after a summary. A yes makes Claude load that skill
  before it goes on, a no lets it go on. It checks only facts (was the skill loaded?), it never judges words. [How it works](#the-door)
- **Account switcher** (`switcher/`): shows the usage of each Claude account and changes the account with one click, in about 5 seconds (longer while the PC is very busy). At 100% it goes by itself to a saved account that has room, never while a chat is still answering; a tick box turns that off.
  When the limit of the account in use resets, every chat that was not finished goes on 2 minutes later, in the app where you can see it; after a switch too. [How it works](switcher/README.md)
- **PC watchdog** (`logger/watchdog/`), with usage containers: every program on the PC has a place in line, so what you see and play stays quick
  while Claude's builds use the rest. Games and Windows come first, then your windows, then Claude, then the background. Heavy jobs of all chats wait for each other in a queue. [How it works](logger/README.md#usage-containers-and-the-pc-watchdog)
- **Keeper**: a helper that is the only writer of goals and plans, and checks every claim with its own commands first.
- **Mind** (`logger/mind/`): Claude reads far less. Chats are tidied near 467,000 tokens, repeated and very long command output is
  cut before Claude sees it, a helper gets the files it needs with its brief, and after a summary a work pack brings Claude back to its place. [How it works](#mind) and [all commands](logger/mind/GUIDE.md)

- **Skill packs** (`logger/packs/`): 131 skills in 7 packs, shown as 22 lines, on from the start; switch off what you do not need. [Which ones](#skill-packs)
- **Kaggle runner** (`logger/kaggle/`): long work runs on a free Kaggle notebook of your own account, and your PC stays free. [How](#kaggle-runner)
- **Full log** (`logger/logger/full_log.py`): what every part did, and what did not happen. [How to read it](#full-log)

Both histories are kept (git subtree), so nothing from the two old projects is lost.

What changed in each version: [CHANGELOG.md](CHANGELOG.md).

## Install

Windows, in PowerShell:

```powershell
irm https://raw.githubusercontent.com/quantumstudent190-netizen/claude-plus/main/install.ps1 | iex
```

Linux and macOS, in a terminal (from 2.7.1 on; no administrator rights, everything stays in your home folder):

```sh
curl -fsSL https://raw.githubusercontent.com/quantumstudent190-netizen/claude-plus/main/install.sh | sh
```

There it brings its own Python. Wherever this page says `python`, write `~/.claude-plus/python/bin/python3`. What is different there: [On Linux and macOS](#on-linux-and-macos).

Restart Claude Code once. The line installs the account switcher and puts everything else in **its own folder**, `~/.claude-plus`, switched on as one Claude Code plugin.
Two hidden browsers, the PC watchdog and the search through your old chats are part of it. If one of them cannot be fetched, the installer names it and goes on.

**You are never stopped.** The door is for Claude alone: it answers a few yes or no questions, then works. The guards hold Claude to its rules on every PC in the same way. Only a change to Claude+ itself asks you.

**Your own setup stays yours.** Your hooks, agents, skills, commands and `CLAUDE.md` are not changed, even when they have the same names as ours: ours are called
`claude-plus:NAME`. Only three numbers go into your `settings.json`, and only if you have none there (when a long chat is summarized, how much output Claude may see, and how long skill descriptions may be).
If you already use a server named `logger`, it stays. An older Claude+ is moved over, with its notes. Our tests install it over a home full of other files with the same names,
then uninstall it and compare.

The commands work in PowerShell and in every shell of Linux and macOS. In the old Windows `cmd` write `%USERPROFILE%` in place of `$HOME`.

| You want to | Do this |
|---|---|
| Let the guards only give Claude hints | `python "$HOME/.claude-plus/setup.py" strict off` (`on` holds it to the rules again) |
| Skills you do not need | `python "$HOME/.claude-plus/setup.py" pack list`, then `pack off NAME` (see [Skill packs](#skill-packs)) |
| See what ran, and what did not | `python "$HOME/.claude-plus/logger/full_log.py"` |
| Switch one part off | `python "$HOME/.claude-plus/setup.py" off door` (`on` brings it back) |
| Remove the hidden browsers, or the PC watchdog | `python "$HOME/.claude-plus/setup.py" browser off`, `... watchdog off` (updates leave them off) |
| Switch everything off for a while | `/plugin disable claude-plus@claude-plus` |
| Take your own rules into Claude+ | nothing: in your first new chat Claude does it (skill `own-rules`). It copies them and changes none of your files. Again later: `/claude-plus:own-rules`. Take it back: delete the lines you do not want in the three files below (keep `rules.md`, even empty), and ask Claude to remove the timers and never-rules it made from your rules |
| Write your own rules by hand | in `~/.claude/claude-plus`: `rules.md` (in every chat), `habits.md` (small wishes), `tools.md` (your tools). No update and no uninstall touches them; `~/.claude-plus/hooks/directives.md` still works. The directives of Claude+ itself (when, what, why) stand in `~/.claude-plus/hooks/claude-plus.md` |
| Update | nothing: once a day it looks for a new release and installs it with the same installer; then Claude tells you, and you restart Claude Code once. Chats at work go on meanwhile: every file changes in one go (`test_update_live.py`). At once: `python "$HOME/.claude-plus/setup.py" update`. Never by itself: `... autoupdate off` |
| Uninstall | `python "$HOME/.claude-plus/setup.py" uninstall` (your notes and saved accounts stay; add `--all` to delete the notes too) |

Good to know: your hooks and ours both run. `off door` takes the tips and questions away.
The [PC watchdog](logger/README.md#usage-containers-and-the-pc-watchdog) gives every program on your PC a place in line, and ceilings while a game runs, also at the next start of Windows. `setup.py watchdog off` ends that for good.

## What is inside

- **Skills** (`/claude-plus:NAME`): `tools` (every tool, the two browsers too, with the moment to use it), `own-rules` (takes your own rules into Claude+), `planmode` (everything planned before the first line), `laziness` (reuse before building), `generalize`, `robustness`, `one-piece` (simpler, or gone), `second-check` (a fresh helper checks the result), `perfect` (type `/claude-plus:perfect` and any target: fresh helpers search it for weak points round after round, 5 rounds, 10 at most), `fast-route` (stop looping: the shortest way to the end), `normalize` (a long job becomes a recipe for the next one), `good-habits` (all small wishes in one place, and one lesson after every job), `ship-everywhere`, `owner-audit` (everything a project can do, on one map), `pstatus` (the status report, on the same map), `release` (a new version, step by step, nothing forgotten), `switch` (after a change of account), `resume-jobs`, `keeper`.
- **Agents**: `logger-keeper` (checks every claim before a goal is closed), `helper` (Haiku: work without thinking), `worker` (Sonnet: real work with a clear end), `advisor` (Opus: a second mind, only reads), `art` (Opus: films, music, pages and posts from your facts; it publishes nothing. Its skills are in the packs design, video, music and web3d). How many work side by side: Claude goes by the usage it sees with each message.
- **Hooks and tools**: the notebook, goals, work packs, long jobs, timers and the rest, described below and in [logger/README.md](logger/README.md).

Not inside, on purpose: our own rules, notes and accounts.

### On Linux and macOS

| Part | Windows | Linux | macOS |
|---|---|---|---|
| Notebook, goals, hooks, work packs, jobs, timers, skill packs | yes | yes | yes |
| Two hidden browsers, search through old chats | yes | yes | yes |
| Account switcher: menu in the app, switch at 100%, chats go on by themselves | yes | yes | yes |
| Accounts page | a window of its own, and an icon beside the clock | opens in your browser | opens in your browser |
| Live usage of the account in use | from Claude Code | from Claude Code | from Claude Code |
| PC watchdog | a place in line for every program, ceilings while a game runs | a ceiling for Claude's own work; other programs are left alone | Claude's heavy work steps back while a game runs or the Mac is busy; macOS has no ceiling for processors |

Needed: Linux with glibc (Ubuntu, Debian, Fedora, Arch and others; not Alpine), or macOS. The account switcher needs the Claude desktop app, which its maker offers for Ubuntu and Debian.

How it was tested: every test runs on Linux and on Macs with Apple and Intel chips; there Claude+ is also installed, updated and removed for real, and the real Claude app is closed, given another sign-in and opened again.
**Not tested: a change between two real accounts on Linux or macOS**, because the test machines are signed in to none. If something goes wrong there, please [tell us](https://github.com/quantumstudent190-netizen/claude-plus/issues).

### What no guard can do

Claude+ treats Claude itself as the one who wants to get around it: whatever touches its files, its switches or the chat records is held back, and Claude Code asks you (`hooks/own_guard.py`; `test_own_guard.py` tries 230 ways around it, listed in `logger/hooks/WAYS.md`). Two honest limits:

- Claude's programs run as **you**. A program that hides what it does and names nothing of Claude+ cannot be recognised beforehand. Only Windows can stop that: a separate Windows user for Claude.
- After `strict off` only a change to Claude+ itself asks you; everything else is a hint.

**What we use beside it**, from its makers:

| What | For | How |
|---|---|---|
| Anthropic's own plugins: `claude-md-management`, `claude-code-setup`, `feature-dev`, `pr-review-toolkit`, `code-simplifier`, `session-report` | rules files, setup ideas, planning code, reviews, tidying, usage | come with the install; away: `/plugin uninstall NAME@claude-plugins-official` |
| CodeGraph | finds its way in big code | an MCP server from npm |
| `blender-mcp`, `windows-computer-use-mcp` | Blender, and windows of other programs | MCP servers, run with `uvx NAME` |

## Skill packs

All packs are on after an install, so every PC works the same way. Skills that belong together share one line in every chat: 131 skills take 22. The others lie whole inside them as parts (`parts/NAME/GUIDE.md`), and Claude still finds each by its name. A pack you do not need can go: `python "$HOME/.claude-plus/setup.py" pack off roblox`, then restart Claude Code once. An update keeps your choice.

| Pack | Skills | For | Made by |
|---|---|---|---|
| `design` | 11 | better looking pages and motion | emilkowalski/skills, pbakaus/impeccable, Nutlope/hallmark, heydamir/unslop, anthropics/skills, Claude+ |
| `code` | 12 | review, tidy up, test web apps, build MCP servers, hand work over, find more skills | DietrichGebert/ponytail, caldoai/skills, anthropics/skills, mattpocock/skills, vercel-labs/skills |
| `video` | 22 | videos made in code, watching and sorting videos | heygen-com/hyperframes, latent-spaces/brag, HUANGCHIHHUNGLeo/claude-real-video, Claude+ |
| `blender` | 35 | models, light, rigs and export | EL4CTEO/blender-skills, mromidev/claude-blender-skills, arjun988/blender-skills, majidmanzarpour/blender-game-skills |
| `roblox` | 43 | Roblox games, game menus | AshExplained/roblox-skills, TabooHarmony/roblox-brain, gamedev-skills/awesome-gamedev-agent-skills, Claude+ |
| `music` | 8 | songs and music theory | kennethreitz/pytheory-skill, Claude+ |
| `web3d` | 3 | 3D web pages and quick 3D models | MengTo/Skills, Claude+ |

Skills by others are fetched from their makers' own GitHub pages, at one exact version, checked by fingerprint, and keep their licence (MIT, Apache-2.0 or CC-BY-4.0). If you already have a skill of the same name, yours stays.

## Kaggle runner

Kaggle gives everybody free computers. This sends a folder there, runs a command and brings back the log and the exit code:

```
python "$HOME/.claude-plus/kaggle/kaggle_run.py" push NAME FOLDER "python test.py"
python "$HOME/.claude-plus/kaggle/kaggle_run.py" wait NAME
```

Needed once: `pip install kaggle`, a free account, `kaggle auth login`. Everything is sent as private. With git, only the files git tracks are sent; files that look like keys or sign-ins are never sent, and it names them.
A command runs until it ends or Kaggle's own limit comes; `--limit 90` ends it after 90 minutes. Kaggle's own rules for its free computers apply.

## Full log

| Command (`python "$HOME/.claude-plus/logger/full_log.py" ...`) | Shows |
|---|---|
| (nothing) | the switcher, the watchdog and the browsers: running, off or missing, with their last word; the newest long jobs; then each part: how often it ran, spoke, stopped something, failed, was cut off or was switched off, and how long it takes |
| `problems` | only what failed, was cut off, is switched off, or should have run and did not |
| `last 40`, `door` | the newest lines, of all parts or of one |

The sign-in bridge and the hidden browser keep no log of their own: the table only says whether they run; their errors go to Claude, in the chat that used them.
The log stays on your PC, below about 8 MB, and hides what looks like a key or a password. Off: `python "$HOME/.claude-plus/setup.py" off full_log`.

## The door

Claude forgets good habits in long work. Older versions tried to guess from words when a habit was missing; that was often wrong. The door guesses nothing. It asks Claude, yes or no, at fixed moments:

| Moment | Asked |
|---|---|
| your message asks for work and a goal is open | does it need a new goal? Does every task of it stand on the task list? |
| a new goal is needed | `planmode`, `laziness`, `tools` (is there a tool for it?), `ponytail`, `generalize`, `robustness`, `one-piece`, and the task list; wishes in a row: once for 12 actions |
| every 12th action | two of these habits, in turn, and: still on the goal? Is the task list true? And in turn: is all that is new saved in the notes; does every text say the new way; is every skill that fits loaded? |
| a chat was summarized | the six habits again, for their texts are gone, and all the "is it true?" questions |
| You say you are away ("afk") | the flag `userafk`: Claude works alone and asks nothing until you write again |
| Claude says a job is done | `second-check`, `good-habits` |

- A question stays until it is answered: no new message, summary or report drops it.
- **yes** = the answer itself prints the skill, so Claude has read it before the next action. One that was read already is not printed twice. **no** = go on. Task list, notes or texts not true = the answer says what to do now. Not on the current goal = back to it, or the new wish goes to the keeper.
- **Work or only words?** A small quick model (Haiku) sees only your newest message and says it. Only words: no questions at all. No answer in 5 seconds: the door asks. Tested on 200 real messages it had not seen: 2% of the work missed, 89% right, 0.7 seconds; half of the messages with only words (18 of 36) still got a question. Whether the open goal covers the work, the door asks Claude itself, for the small model got that wrong in 1 of 4 cases.
- **The right skills with the plan.** The keeper writes each step together with the skills it needs, one or several, picked from the list of what is on your PC. A step that names none is refused. The door shows them with the step, and Claude is sent back once when it says they are loaded and they are not.
- **One goal after the other.** Goals are small, at most 6 open steps. The keeper closes one when its steps are proved, and looks into the door log whether its skills were loaded; before that no later goal can be closed. A goal that waits for you, or for a later open goal, holds nothing up.
- **Perfect means perfect.** A goal in which you ask for perfect is refused by the notebook itself until fresh helpers searched for weak points and only small, not very significant points are left. An approved plan is your yes to all of it, a release too; only money, passwords, sign-ins and deleting your things still wait for you.
- **Nothing left out.** Plan, status and map pages (`planmode`, `pstatus`, `owner-audit`) list everything that is known about the project from 24 places, searchable, and are refused by name while one thing is missing. A place that cannot be read is named.
- **The right skill for a message** that has no step yet: the same small model reads your newest message and the list of the skills on your PC (your own, your project's, your plugins'), and proposes one skill or several, up to 3. The door loads them with Claude's next answer, whatever that answer is (Claude itself said no nearly always), and asks again while it works whether something is missing. What stands in another plugin is only named. Tested with Haiku, 135 skills and 200 real messages, each asked alone; two readers named the right skills first and agreed on 189. The proposal alone: 169 right (89%), and 12 proposals among the 146 where none fits (8%). That is why it only proposes. With Claude's decision behind it (a fresh Sonnet that saw only the message and the proposal): 179 right (95%), and 4 of 146 loaded where none fits (3%). Not in the list: skills that come with the Claude app itself; Claude sees those anyway.
- **The task list** is asked about with every message that brings work and every 12th action. Claude says "true" although nobody touched the list since the last question: it is sent back, once.
- **The log:** `python "$HOME/.claude-plus/hooks/door.py" log all 24` shows every question, answer, printed skill, refusal, gate and end, for 90 days, without your words. The keeper reads it before a goal is closed.
- Helpers and planned runs never meet the door.

What it cannot do: it knows that a skill was read, not that it was followed, and Claude can say no where yes was right.

### What acts by itself

Everything is one of three kinds: the **goal** question, a question of the **door**, or a **fixed** situation. Nothing else looks for a meaning in words.

| Part | Kind | Acts when |
|---|---|---|
| `register.ts` | goal | you write a message; it also proposes skills, and holds words back while the gate is shut |
| `door.py` | door | the moments above; a round ends; a visual, file or question card is sent |
| `prompt_memory.py` | fixed | you write a message: other account, due timer, usage; once a day the backup and the look for a new version |
| `mind.py` | fixed | a summary is made or read, a helper starts with `LOAD:` lines, an output is over 10,000 letters or the same as before |
| `wake.py` | fixed | a chat starts or rests, and a note for it is there; what it waits for shows no sign of life for 5 minutes |
| `helper_end.py` | fixed | a helper ends while commands it started still run: it is sent back once, then they end with it; also when it was stopped or broke down (once no other helper works). `family.py` knows which programs belong to a task |
| `after_compact.py` | fixed | a chat starts, was summarized or opened again: the directives of Claude+ (`claude-plus.md`) and your own rules; until yours were taken over once, a note to do that |
| `never.py` | fixed | a chat, a helper or a step of the task list starts, and you put orders on its list |
| `afk_answer.py` | fixed | Claude asks a question and no key or mouse moved for 10 minutes |
| `log_calls.py` | fixed | after every action |
| `logger_guard.py` | fixed | somebody else than the keeper writes goals |
| `folder_guard.py` | fixed | a chat writes into a folder another chat has reserved |
| `web_route.py` | fixed | Claude wants to read a web page: the hidden browser does it |
| `own_guard.py` | fixed | something touches Claude+ itself: you are asked |

Outside the chats:

| Program | Kind | Acts when |
|---|---|---|
| `watchdog.py`, `containers.py` | fixed | measured numbers: processor and memory in use, the window in front, the game folders and names on your list |
| `tray.py`, `switch.py` | fixed | the usage Claude reports is 100%, a limit resets, or you click |
| `register.tsx` | fixed | Claude Code reports new usage: it is written down |
| `server.py` | fixed | a cookie changes in a browser whose add-on you loaded yourself |

The three guards must read commands to know what they do. They go by fixed lists, and in doubt they refuse or ask; that can be one time too often, never quietly too few for what stands on the list.
Two places outside Claude have no exact sign, so they wait a fixed time: the account switcher takes a chat for resting after 30 seconds of silence behind a finished answer, and Kaggle's upload is known by its answer "successfully pushed".

## The quiet chat

The chat holds your messages and the true final report, nothing else. While Claude works its words are neither shown nor stored; the lines for its steps stay.

| Claude is... | You see |
|---|---|
| working, or waiting for something that runs | no words |
| stopping although nothing runs and the job is not done | no words; it is sent back to work |
| done | the report. Commands and jobs of the chat that still run are named to Claude once, then the program ends them, so nothing stays behind. What you see: a visual with the state of every step, then a few sentences. One call opens the gate and shows Claude the last list (every wish done, every text up to date, checked by a helper, tidy); the same list comes back with every 12th action |
| stopped by something only you can solve | the one question |
| asked or told something by you, also in the middle of the work | the short answer, at once: when a small model says that words are enough, the gate is open by itself; else one call opens it, as often as needed |
| asked by you how it goes, in the middle of the work | a short report, through the same gate as an answer |

In a visual: turn the mouse wheel to zoom. Click a box, write in the field at the bottom of the map and press "Send to chat".
Claude's thoughts, visuals, sent files, notices to your phone and question cards wait for the same gate; it shuts again at the next piece of work. Pages published as artifacts do not wait for it. Three empty stops in a row open it, so a chat never falls silent for good. Helpers and planned runs are never held back, and if the add-on has a fault you see everything.
Chats that were open during the installation become quiet after a restart of Claude. You want the talk back: `claude plugin disable plus-quiet@claude-plus`.

### Resting on something that hangs

While Claude waits for something in the background, `wake.py` looks for signs of life of each piece: new output, a new line of a helper, processor time. None for 5 minutes: Claude is woken and told which one, and to which goal it belongs; still nothing: again after 10, 20, 40 minutes. So nothing hangs unseen, and waiting on a program that does nothing is no rest.
What runs belongs to the goal that was current when Claude began to wait for it. When all of it belongs to another goal than the current one, Claude is sent back to the current one, once.

What it cannot do: other chats that Claude started are not watched this way. A program that prints a line now and then without getting anywhere looks alive. For PowerShell commands, and where `psutil` is missing, only the output counts, so a silent one that works hard can be named too: then Claude looks and goes on waiting.

## Signs of trouble

`python "$HOME/.claude-plus/improve/issues.py" 24` lists what went wrong in all chats of the last 24 hours, with the exact place: failed steps, refusals, limits, the same step again and again. No Claude usage.
`issues.py round` gives the exact numbers of one chat: steps, failed steps, repeats, words written. After a job Claude takes the one thing that cost most, cures it, proves it and notes the lesson (skill `good-habits`). Your own small wishes stand in `~/.claude/claude-plus/habits.md`; no update touches that file.
For a daily check, make a scheduled task in the Claude app that runs it and sends what it finds to the chat of that project.

## Hidden browsers

They come with the install, without any sign-in; `python "$HOME/.claude-plus/setup.py" browser off` removes them. Claude gets two browsers without a window, so it leaves yours alone:

- **[Obscura](https://github.com/h4ckf0r0day/obscura)** (Apache-2.0) reads pages. It is small and quick, but in our test it could not write in a rich text box.
- **gunwale** clicks, types and fills in forms, with Microsoft's [Playwright MCP](https://github.com/microsoft/playwright-mcp) (Apache-2.0). Until 3.3.1 it was called `hands`.
  - **Windows:** on [Gunwale](https://github.com/Hansolox80/gunwale) (its makers give it away under MIT), a young browser, still a beta, on the Edge engine of Windows. The install brings one checked version; it does not update itself and never touches the window or the data of a Gunwale of your own (without the checked copy it starts the program you installed, again with a profile of its own). It runs on a hidden desktop of its own: no window on your screen, and it never takes the keyboard. About 500 MB of memory in our test. If it cannot start, or Claude runs as administrator: your Edge or Chrome, hidden.
  - **Linux and macOS:** on [Moli](https://github.com/lexmount/moli) (Apache-2.0), a light browser made for agents (about 180 MB in our test), because Gunwale cannot be driven from outside there. If it cannot start: your Edge or Chrome, hidden.

Both use one store of sign-ins. Sign in once in a window (`node "$HOME/.claude-plus/browser/gunwale/gunwale.js" login https://SITE`), or load our small extension to share your browser's sign-ins, both ways.
If a site signs the hidden browser out, your own browser stays signed in.
Files can be uploaded: 24 MB worked in our test on a page that sends in pieces, as most video sites do. A page that sends more than about 16 MB in one piece makes Moli close (Linux, macOS).

**Know this first:** the sign-ins are a plain file on your PC, and Claude can act as you on those sites. `browser off` and uninstalling delete that copy.
On Linux and macOS the clicking browser says openly that it is an automated agent, so a site can refuse it. On Windows it shows itself as the Edge engine it is and says nothing about an agent. Either way Claude stops at a robot check: that one is yours. Some sites forbid automation in their rules: X does, and it can suspend the account. Check a site's rules first.

## Old repos
claude-logger and claude-account-switcher now live only here (their old repos were removed).

## Accounts pop-up

No bar buttons or logger window any more: right-click in a chat and choose **Accounts…** to open the accounts (switch) pop-up. The tray app keeps reading your usage and wakes your unfinished chats when the limit resets.

Live usage comes from Claude Code itself: the tiny `plus-usage-feed` plugin, installed with the rest, hands its 5-hour and weekly figures to the switcher whenever they move.

## Mind

Every step sends the whole chat again, so a long chat is what costs the most. `mind.py` is one file with no extra packages:

- **Smaller chat.** The chat is summarized near 467,000 tokens (`CLAUDE_CODE_AUTO_COMPACT_WINDOW`, also for chats already open).
- **Save card.** Just before that, a program saves your exact messages, the plan and the files. Claude gets the card back afterwards.
  The full old chat stays on disk: `mind.py windows` lists the parts, `mind.py window N WORD` shows only the lines around a word, so opening one again stays small.
- **Work packs.** While Claude writes the summary it still sees everything, so it also writes a small pack: which lines of which files
  the job needs, what it just learned, and the exact next step. The pack comes back by itself with Claude's first actions, so it does not
  search for its place again. One test, 6 runs each on Haiku 5.5: without packs Claude opened 3 or 4 files again before it could go on, with
  packs none, and it read about half the text (112,000 tokens, not 241,000). Time and cost were about the same. Old packs stay: `mind.py packs` lists them, `mind.py load @NAME` opens one.
- **Read guard.** The same output twice becomes one line. Shell output over 10,000 characters keeps its start, end and error lines;
  the full copy is on disk for 2 days. Add `#full` to a command to see it all.
- **Mind loading.** A line `LOAD: path; path:10-80; @pack; agent:ID` in a helper's brief hands it the real text, so it does not search.
  `mind.py load ITEM ITEM` does the same for the main chat (at most 80,000 characters). Key files and secrets are refused.
- **Light helpers.** `helper` and `worker` start almost empty: 16,752 tokens for a small job where the general helper took 82,031 (one test each).

If a hook fails, Claude sees the normal output. How much you save depends on your work; we have not measured a full week yet.

## Tests

`python tools/all_tests.py` runs every test file, `python tools/test_guides.py` checks that every program a guide names is there, `claude plugin test usage-feed` tests the live usage.
