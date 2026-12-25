# Claude+

Claude+ is **claude-logger** and **claude-account-switcher** merged into one tool for Claude Code on Windows, Linux and macOS.
Made by [Lemwright](https://lemwright.pages.dev), the team behind Dylem. Free and open source (MIT). See it move: **[lemwright.pages.dev/claude-plus](https://lemwright.pages.dev/claude-plus/)**

- **Logger** (`logger/`): a shared notebook for every Claude Code session on one PC: goals in your own words,
  to-dos, notes, timers, live state, and long jobs that survive restarts.
- **The door** (`logger/hooks/door.py`): one short tip and a few yes or no questions with each message of yours, every 12th action and after a summary. A yes makes Claude load that skill
  before it goes on, a no lets it go on. It checks only facts (was the skill loaded?), it never judges words. [How it works](#the-door)
- **Account switcher** (`switcher/`): shows the usage of each Claude account and changes the account with one click, in about 5 seconds (longer while the PC is very busy). At 100% it goes by itself to a saved account that has room, never while a chat is still answering; a tick box turns that off.
  When the limit of the account in use resets, every chat that was not finished goes on 2 minutes later, in the app where you can see it; after a switch too. [How it works](switcher/README.md)
- **PC watchdog** (`logger/watchdog/`), with usage containers: every program on the PC gets a ceiling that sizes itself, so Claude's builds slow down
  instead of your game. Games and Windows come first, Claude is medium, background programs are low. [How it works](logger/README.md#usage-containers-and-the-pc-watchdog)
- **Keeper**: a helper that is the only writer of goals and plans, and checks every claim with its own commands first.
- **Mind** (`logger/mind/`): Claude reads far less. Chats are tidied near 267,000 tokens, repeated and very long command output is
  cut before Claude sees it, a helper gets the files it needs with its brief, and after a summary a work pack brings Claude back to its place. [How it works](#mind) and [all commands](logger/mind/GUIDE.md)

- **Skill packs** (`logger/packs/`): 92 skills in 7 packs, off until you want them. [Which ones](#skill-packs)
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

**It only gives hints.** A new install never stops Claude; the door and the guards only tell Claude what they would have asked or stopped. One exception: a change to Claude+ itself always asks you. An update keeps the strict mode of older versions.

**Your own setup stays yours.** Your hooks, agents, skills, commands and `CLAUDE.md` are not changed, even when they have the same names as ours: ours are called
`claude-plus:NAME`. Only three numbers go into your `settings.json`, and only if you have none there (when a long chat is summarized, how much output Claude may see, and how long skill descriptions may be).
If you already use a server named `logger`, it stays. An older Claude+ is moved over, with its notes. Our tests install it over a home full of other files with the same names,
then uninstall it and compare.

| You want to | Do this |
|---|---|
| Make the door a real door: Claude answers first, then works, and the guards really stop it | `python ~/.claude-plus/setup.py strict on` (`off` goes back to hints) |
| Add skills | `python ~/.claude-plus/setup.py pack list`, then `pack on NAME` (see [Skill packs](#skill-packs)) |
| See what ran, and what did not | `python ~/.claude-plus/logger/full_log.py` |
| Switch one part off | `python ~/.claude-plus/setup.py off door` (`on` brings it back) |
| Remove the hidden browsers, or the PC watchdog | `python ~/.claude-plus/setup.py browser off`, `... watchdog off` (updates leave them off) |
| Switch everything off for a while | `/plugin disable claude-plus@claude-plus` |
| Write your own rules | edit `~/.claude-plus/hooks/directives.md`; updates never replace it |
| Update | run the install line again |
| Uninstall | `python "$HOME/.claude-plus/setup.py" uninstall` (your notes and saved accounts stay; add `--all` to delete the notes too) |

Good to know: your hooks and ours both run. `off door` takes the tips and questions away.
The [PC watchdog](logger/README.md#usage-containers-and-the-pc-watchdog) sets a ceiling for every program on your PC, also at the next start of Windows. `setup.py watchdog off` ends that for good.

## What is inside

- **Skills** (`/claude-plus:NAME`): `planmode` (everything planned before the first line), `laziness` (reuse before building), `generalize`, `robustness`, `anti-overengineering` (simpler, or gone), `second-check` (a fresh helper checks the result), `ship-everywhere`, `owner-audit` (everything a project can do, on one map), `pstatus` (the status report, on the same map), `resume-jobs`, `keeper`.
- **Agents**: `logger-keeper` (checks every claim before a goal is closed), `light-helper` (cheap file work), `opus-advisor` (a second opinion).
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
| PC watchdog | a ceiling for every program | a ceiling for Claude's own work; other programs are left alone | Claude's heavy work steps back while a game runs or the Mac is busy; macOS has no ceiling for processors |

Needed: Linux with glibc (Ubuntu, Debian, Fedora, Arch and others; not Alpine), or macOS. The account switcher needs the Claude desktop app, which its maker offers for Ubuntu and Debian.

How it was tested: every test runs on Linux and on Macs with Apple and Intel chips; there Claude+ is also installed, updated and removed for real, and the real Claude app is closed, given another sign-in and opened again.
**Not tested: a change between two real accounts on Linux or macOS**, because the test machines are signed in to none. If something goes wrong there, please [tell us](https://github.com/quantumstudent190-netizen/claude-plus/issues).

### What no guard can do

In strict mode Claude+ treats Claude itself as the one who wants to get around it: whatever touches its files, its switches or the chat records is held back, and Claude Code asks you (`hooks/own_guard.py`; `test_own_guard.py` tries 82 ways around it, listed in `logger/hooks/WAYS.md`). Two honest limits:

- Claude's programs run as **you**. A program that hides what it does and names nothing of Claude+ cannot be recognised beforehand. Only Windows can stop that: a separate Windows user for Claude.
- In friendly mode (a new install) only a change to Claude+ itself asks you; everything else is a hint.

**What we use beside it**, from its makers (each is your choice):

| What | For | How |
|---|---|---|
| Anthropic's own plugins: `claude-md-management`, `claude-code-setup`, `feature-dev`, `pr-review-toolkit`, `code-simplifier`, `session-report` | rules files, setup ideas, planning code, reviews, tidying, usage | `/plugin install NAME@claude-plugins-official` |
| CodeGraph | finds its way in big code | an MCP server from npm |
| `blender-mcp`, `windows-computer-use-mcp` | Blender, and windows of other programs | MCP servers, run with `uvx NAME` |

## Skill packs

A pack that is off costs nothing. Each skill that is on adds one line to every chat, so switch on only what you need: `python ~/.claude-plus/setup.py pack on design`, then restart Claude Code once.

| Pack | Skills | For | Made by |
|---|---|---|---|
| `design` | 10 | better looking pages and motion | emilkowalski/skills, pbakaus/impeccable, Nutlope/hallmark, heydamir/unslop, anthropics/skills, Claude+ |
| `code` | 10 | review, tidy up, test web apps, build MCP servers | DietrichGebert/ponytail, caldoai/skills, anthropics/skills |
| `video` | 14 | videos made in code | heygen-com/hyperframes, latent-spaces/brag, Claude+ |
| `blender` | 31 | models, light, rigs and export | EL4CTEO/blender-skills, mromidev/claude-blender-skills |
| `roblox` | 18 | Roblox games | AshExplained/roblox-skills, Claude+ |
| `music` | 7 | songs and music theory | kennethreitz/pytheory-skill, Claude+ |
| `web3d` | 2 | 3D web pages | MengTo/Skills, Claude+ |

Skills by others are fetched from their makers' own GitHub pages, at one exact version, checked by fingerprint, and keep their licence (MIT, Apache-2.0 or CC-BY-4.0). If you already have a skill of the same name, yours stays.

## Kaggle runner

Kaggle gives everybody free computers. This sends a folder there, runs a command and brings back the log and the exit code:

```
python ~/.claude-plus/kaggle/kaggle_run.py push NAME FOLDER "python test.py"
python ~/.claude-plus/kaggle/kaggle_run.py wait NAME
```

Needed once: `pip install kaggle`, a free account, `kaggle auth login`. Everything is sent as private. With git, only the files git tracks are sent; files that look like keys or sign-ins are never sent, and it names them.
A command runs until it ends or Kaggle's own limit comes; `--limit 90` ends it after 90 minutes. Kaggle's own rules for its free computers apply.

## Full log

| Command (`python ~/.claude-plus/logger/full_log.py ...`) | Shows |
|---|---|
| (nothing) | the switcher, the watchdog and the browsers: running, off or missing, with their last word; the newest long jobs; then each part: how often it ran, spoke, stopped something, failed, was cut off or was switched off, and how long it takes |
| `problems` | only what failed, was cut off, is switched off, or should have run and did not |
| `last 40`, `door` | the newest lines, of all parts or of one |

The sign-in bridge and the hidden browser keep no log of their own: the table only says whether they run; their errors go to Claude, in the chat that used them.
The log stays on your PC, below about 8 MB, and hides what looks like a key or a password. Off: `python ~/.claude-plus/setup.py off full_log`.

## The door

Claude forgets good habits in long work. Older versions tried to guess from words when a habit was missing; that was often wrong. The door guesses nothing:

- **When:** with each message of yours, every 12th action, and after a chat was summarized.
- **What:** one tip, the current goal, and yes or no for each habit: `planmode` (with a new message), `laziness`, `ponytail`, `generalize`, `robustness`, `anti-overengineering`, `second-check`. A skill that is not installed is not asked for.
- **yes** = that skill must be loaded before the next action. One that is loaded already counts. **no** = go on. Not on the current goal = back to it, or the new wish goes to the keeper.
- **At the end of a round** in which something was done, it asks once for the status report.
- Helpers, planned runs and plain answers never meet it. It uses no model and reads none of your words.

What it cannot do: it knows that a skill was loaded, not that it was followed, and Claude can say no where yes was right. For that there is `second-check`.

## Signs of trouble

`python ~/.claude-plus/improve/issues.py 24` lists what went wrong in all chats of the last 24 hours, with the exact place: failed steps, refusals, limits, the same step again and again. No Claude usage.
For a daily check, make a scheduled task in the Claude app that runs it and sends what it finds to the chat of that project.

## Hidden browsers

They come with the install, without any sign-in; `python ~/.claude-plus/setup.py browser off` removes them. Claude gets two browsers without a window, so it leaves yours alone:

- **[Obscura](https://github.com/h4ckf0r0day/obscura)** (Apache-2.0) reads pages. It is small and quick, but in our test it could not write in a rich text box.
- **hands** clicks, types and fills in forms: Microsoft's [Playwright MCP](https://github.com/microsoft/playwright-mcp) (Apache-2.0) on [Moli](https://github.com/lexmount/moli) (Apache-2.0), a light browser made for agents (about 180 MB of memory in our test). If Moli cannot start, it uses your Edge or Chrome, hidden.

Both use one store of sign-ins. Sign in once in a window (`node ~/.claude-plus/browser/hands/hands.js login https://SITE`), or load our small extension to share your browser's sign-ins, both ways.
If a site signs the hidden browser out, your own browser stays signed in.
Files can be uploaded: 24 MB worked in our test on a page that sends in pieces, as most video sites do. A page that sends more than about 16 MB in one piece makes Moli close.

**Know this first:** the sign-ins are a plain file on your PC, and Claude can act as you on those sites. `browser off` and uninstalling delete that copy.
The clicking browser says openly that it is an automated agent, so a site can refuse it. We do not try to get around that. Some sites forbid automation in their rules: X does, and it can suspend the account. Check a site's rules first.

## Old repos
claude-logger and claude-account-switcher now live only here (their old repos were removed).

## Accounts pop-up

No bar buttons or logger window any more: right-click in a chat and choose **Accounts…** to open the accounts (switch) pop-up. The tray app keeps reading your usage and wakes your unfinished chats when the limit resets.

Live usage comes from Claude Code itself: the tiny `plus-usage-feed` plugin, installed with the rest, hands its 5-hour and weekly figures to the switcher whenever they move.

## Mind

Every step sends the whole chat again, so a long chat is what costs the most. `mind.py` is one file with no extra packages:

- **Smaller chat.** The chat is summarized near 267,000 tokens (`CLAUDE_CODE_AUTO_COMPACT_WINDOW`, also for chats already open).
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
- **Light helper.** The `light-helper` agent starts almost empty: 16,752 tokens for a small job where the general helper took 82,031 (one test each).

If a hook fails, Claude sees the normal output. How much you save depends on your work; we have not measured a full week yet.

## Tests

`python tools/all_tests.py` runs every test file, `python tools/test_guides.py` checks that every program a guide names is there, `claude plugin test usage-feed` tests the live usage.
