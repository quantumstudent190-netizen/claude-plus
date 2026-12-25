# Claude+

Claude+ is **claude-logger** and **claude-account-switcher** merged into one tool for Claude Code on Windows, Linux and macOS.
Made by [Lemwright](https://lemwright.pages.dev), the team behind Dylem. Free and open source (MIT). See it move: **[lemwright.pages.dev/claude-plus](https://lemwright.pages.dev/claude-plus/)**

- **Logger** (`logger/`): a shared notebook for every Claude Code session on one PC: goals in your own words,
  to-dos, notes, timers, live state, detached jobs that survive restarts, and hooks that keep Claude on task.
- **Account switcher** (`switcher/`): shows the usage of each Claude account and changes the account with one click, in about 5 seconds (longer while the PC is very busy). At 100% it goes by itself to a saved account that has room, never while a chat is still answering; a tick box turns that off.
  When the limit of the account in use resets, every chat that was not finished goes on 2 minutes later, in the app where you can see it; after a switch too. [How it works](switcher/README.md)
- **Helper pace** (`switcher/app/pace.py`): reads your live usage, adds up what every chat and helper really uses, and works out how
  many more can run, and of which model, so your 5-hour limit ends about when you want it to. [How it works](#helper-pace)
- **PC watchdog** (`logger/watchdog/`), with usage containers: every program on the PC gets a ceiling that sizes itself, so Claude's builds slow down
  instead of your game. Games and Windows come first, Claude is medium, background programs are low. [How it works](logger/README.md#usage-containers-the-pc-watchdog-and-the-smart-queue)
- **Memory that stays true**: old notes fold into day summaries (undo any time), and a daily memory updater flags stale
  facts in your agent prompts and memory files. A keeper agent is the only writer of goals and plans and checks every claim.

- **Mind** (`logger/mind/`): Claude reads far less. Chats are tidied near 267,000 tokens, repeated and very long command output is
  cut before Claude sees it, a helper gets the files it needs with its brief, and after a summary a work pack brings Claude back to its place. Old notes and work packs that fit a new message or a helper's job come by themselves. [How it works](#mind) and [all commands](logger/mind/GUIDE.md)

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
The mini brain, two hidden browsers, the PC watchdog, the search through your old chats and the old notes that come by themselves are part of it. If one of them cannot be fetched, the installer names it and goes on.

**It only gives hints.** A new install never stops Claude; it tells Claude what it would have stopped. An update keeps the strict mode of older versions.

**Your own setup stays yours.** Your hooks, agents, skills, commands and `CLAUDE.md` are not changed, even when they have the same names as ours: ours are called
`claude-plus:NAME`. Only three numbers go into your `settings.json`, and only if you have none there (when a long chat is summarized, how much output Claude may see, and how long skill descriptions may be).
If you already use a server named `logger`, it stays. An older Claude+ is moved over, with its notes. Our tests install it over a home full of other files with the same names,
then uninstall it and compare.

| You want to | Do this |
|---|---|
| Let it really stop work that goes round your goals and task lists | `python ~/.claude-plus/setup.py strict on` (`off` goes back to hints) |
| Add skills | `python ~/.claude-plus/setup.py pack list`, then `pack on NAME` (see [Skill packs](#skill-packs)) |
| See what ran, and what did not | `python ~/.claude-plus/logger/full_log.py` |
| Switch one part off | `python ~/.claude-plus/setup.py off goal_gate` (`on` brings it back) |
| Make a small model ask Opus before it starts a goal | `python ~/.claude-plus/setup.py on advisor_gate` (off at first) |
| Remove the hidden browsers, or the PC watchdog | `python ~/.claude-plus/setup.py browser off`, `... watchdog off` (updates leave them off) |
| Switch the mini brain off (it is on by itself, see [Mini brain](#mini-brain)) | `python ~/.claude-plus/setup.py brain off` |
| Switch everything off for a while | `/plugin disable claude-plus@claude-plus` |
| Write your own rules | edit `~/.claude-plus/hooks/directives.md`; updates never replace it |
| Update | run the install line again |
| Uninstall | `python "$HOME/.claude-plus/setup.py" uninstall` (your notes and saved accounts stay; add `--all` to delete the notes too) |

Good to know: your hooks and ours both run. If you already have a hook that stops Claude from ending early, switch ours off with `off keep_going`.
The [PC watchdog](logger/README.md#usage-containers-the-pc-watchdog-and-the-smart-queue) sets a ceiling for every program on your PC, also at the next start of Windows. `setup.py watchdog off` ends that for good.

## What is inside

- **Skills** (`/claude-plus:NAME`): `planmode` (plan once, then freeze), `laziness` (reuse before building), `generalize`, `robustness`, `ship-everywhere`, `pstatus` (a clear status report; in the app Claude closes every finished task with it, off: `setup.py off report_due`), `resume-jobs`, `keeper`.
- **Agents**: `logger-keeper` (checks every claim before a goal is closed), `light-helper` (cheap file work), `opus-advisor` (a second opinion), `opus-worker` (one very hard job).
- **Hooks and tools**: the notebook, goals, work packs, long jobs, timers and the rest, described below and in [logger/README.md](logger/README.md).

Not inside, on purpose: our own rules, notes and accounts.

### On Linux and macOS

| Part | Windows | Linux | macOS |
|---|---|---|---|
| Notebook, goals, hooks, work packs, jobs, timers, skill packs | yes | yes | yes |
| Two hidden browsers, search through old notes | yes | yes | yes |
| Mini brain | yes | yes | with an Apple chip. On an Intel Mac it is left out: the makers of its engine have no ready file for it |
| Account switcher: menu in the app, switch at 100%, chats go on by themselves | yes | yes | yes |
| Accounts page | a window of its own, and an icon beside the clock | opens in your browser | opens in your browser |
| Live usage of the account in use | from Claude's label and from Claude Code | from Claude Code | from Claude Code |
| PC watchdog | a ceiling for every program | a ceiling for Claude's own work; other programs are left alone | Claude's heavy work steps back while a game runs or the Mac is busy; macOS has no ceiling for processors |
| Your Claude sign-in for the app's own browser panel | through a small helper | not there | not there |

Needed: Linux with glibc (Ubuntu, Debian, Fedora, Arch and others; not Alpine), or macOS. The account switcher needs the Claude desktop app, which its maker offers for Ubuntu and Debian.

How it was tested: every test runs on Linux and on Macs with Apple and Intel chips; there Claude+ is also installed, updated and removed for real, and the real Claude app is closed, given another sign-in and opened again.
**Not tested: a change between two real accounts on Linux or macOS**, because the test machines are signed in to none. If something goes wrong there, please [tell us](https://github.com/quantumstudent190-netizen/claude-plus/issues).

### What no guard can do

In strict mode Claude+ treats Claude itself as the one who wants to get around it: whatever touches its files, its switches or the chat records is held back, and Claude Code asks you (`hooks/own_guard.py`; `test_own_guard.py` tries 75 ways around it, listed in `logger/hooks/WAYS.md`). Two honest limits:

- Claude's programs run as **you**. A program that hides what it does and names nothing of Claude+ cannot be recognised beforehand. Only Windows can stop that: a separate Windows user for Claude.
- In friendly mode (a new install) nothing is stopped; you only get hints.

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
A command that does nothing for 5 minutes is stopped. Kaggle's own rules for its free computers apply.

## Full log

| Command (`python ~/.claude-plus/logger/full_log.py ...`) | Shows |
|---|---|
| (nothing) | the switcher, the watchdog, the mini brain and the browsers: running, off or missing, with their last word; the newest long jobs; then each part: how often it ran, spoke, stopped something, failed, was cut off or was switched off, and how long it takes |
| `problems` | only what failed, was cut off, is switched off, or should have run and did not |
| `last 40`, `goal_gate` | the newest lines, of all parts or of one |

The sign-in bridge and the hidden browser keep no log of their own: the table only says whether they run; their errors go to Claude, in the chat that used them.
The log stays on your PC, below about 8 MB, and hides what looks like a key or a password. Off: `python ~/.claude-plus/setup.py off full_log`.

## Mini brain

A small model on your own PC that reads along, so that Claude+ acts on what a message means instead of on fixed numbers. Nothing leaves your PC and no Claude usage is spent.
The installer fetches it in the background; Claude+ works without it until then. Off for good, also after updates: `python ~/.claude-plus/setup.py brain off`.

| It reads | Claude+ then |
|---|---|
| Is your message a small or a big task? | small: Claude just works, up to 120 actions; big: it must plan after 8 (in strict mode; else it is only told). Without the brain: 25 for everything |
| Did you say stop? Are you correcting Claude? | lets Claude stop at once; tells it to fix exactly that first |
| Does Claude's own report say that work is left? | sends Claude back to work, even when no task list says so |
| Did a check fail, and does the report keep quiet about it? | asks for a fix or an honest word |
| Does a step break one of your own rules, and which skill fits this request? | reads your `CLAUDE.md` files, rules folders, what you said in the chat and the skills you have; Claude hears it at its next step. Claude+ adds no rules of its own |
| **The whole chat**: what did you ask for, and which rules did you give ("from now on ...")? | keeps a list with the state of each request (`python ~/.claude-plus/hooks/asks.py CHAT_ID` shows it), also after a summary |
| **Every turn**: what is wrong, where, and what should happen next? | tells Claude once, for example: *asked for, but neither done nor mentioned: "update the calendar". Best next step: do it now* |
| **Every action, live**: does it break a rule in your CLAUDE.md, or one you gave in this chat? | warns Claude at one of its next steps, about 6 seconds later on a quiet PC, later on a busy one. It never stops anything and names each rule once an hour. In 48 real steps it gave no false warning in one run and 1 in another |
| **Every thought, live**: does Claude decide something that is yours to decide, or leave something out on purpose? | tells Claude to ask you, or to say it openly |
| Does Claude work against the goal you gave: a test made to pass, a made-up result, something deleted, a guard gone around? | warns Claude, with the step it means |
| Which of your installed skills are made for this request? | names them, and says so again when they were not loaded after five steps |
| Is the message a new request? | the planmode skill must be loaded before the first change; additions and answers need nothing |
| **Background tasks**: which one does nothing any more, or was left behind? (plain code; needs `psutil`) | tells the chat that started it, once, with its age and how to stop it. It stops nothing itself |

The whole chat, every turn and the live rows are best with a graphics card with 6 GB; without one they work too, only slower and with a smaller model. Each message is read once, when it comes, so the length of the chat does not matter: in our made-up chat of about a million tokens
the rule of the very first message was still enforced at the end. The end of a turn takes about 1 second for a short turn and 2 for one with a hundred actions; after 6 seconds (a very busy PC) it gives up and says nothing.

**The model:** [Sage-Decision 1.5](https://huggingface.co/internlm/Sage-Decision-1.5-4B) (Apache-2.0), run by [llama.cpp](https://github.com/ggml-org/llama.cpp) (MIT): 4B on a card with 6 GB or more (NVIDIA, AMD or Intel; 4 GB of downloads),
else 2B on the processor (1.3 GB). The old notes are found by a second, small model: [bekko-embedding-v1-a25m](https://huggingface.co/hotchpotch/bekko-embedding-v1-a25m) (MIT, 234 MB). Every download is one checked version, compared with a fingerprint. While a game runs it stays off the card. We chose it by an exam (`brain/exam.py`): on "did Claude break this rule?" the model before it was guessing (0.46, where 0.5 is chance), this one reaches 0.94.

**What it cannot do:** it errs. On our invented texts: 60 short questions, 0 wrong and 5 "not sure"; 37 whole turns, 14 of 17 faults found, each at the right place, and 2 false alarms.
On 19 long turns of our own real work it raised 4 alarms, and 3 of those were false or not worth a word. Live warnings: with a short rules file 4 of 4 broken rules noticed; with a very long one (about 130 rules) 5 to 6 of 10, so about every second one is missed. The smaller model for PCs without a card answers short questions in 0.8 seconds (measured on a 4-core PC) and errs more often.
So it only ever reminds, and when it is unsure, busy or off, the plain rules decide. Try it: `python ~/.claude-plus/brain/test_brain.py`.

## Gets better by itself

`improve/` looks for what keeps costing you, cures it, and checks that the cure really helped. No second Claude, no Claude usage for the search. [Why it works this way](logger/improve/DESIGN.md)

| Step | Command (`python ~/.claude-plus/improve/...`) |
|---|---|
| Find: what came back most this week, and what it cost | `improve.py top`, `improve.py next` |
| Find: every sign of trouble in all chats, with the exact place | `issues.py 24` |
| Try: note today's cost, keep a copy of the files | `improve.py begin KEY "WHAT" FILE` |
| Prove: run it on past cases; without proof it does not count | `improve.py keep ID "COMMAND"` |
| Judge: cheaper by 30% or more stays; no change after 1,500 steps is put back by itself | `improve.py review` |
| Take back at any time | `improve.py undo ID` |

It never touches permissions, settings, guards, logs or sign-ins, nor a line marked PERMANENT. For a daily check, make a scheduled task in the Claude app that runs `issues.py` and sends what it finds to the chat of that project.

## Hidden browsers

They come with the install, without any sign-in; `python ~/.claude-plus/setup.py browser off` removes them. Claude gets two browsers without a window, so it leaves yours alone:

- **[Obscura](https://github.com/h4ckf0r0day/obscura)** (Apache-2.0) reads pages. It is small and quick, but in our test it could not write in a rich text box.
- **hands** clicks, types and fills in forms: Microsoft's [Playwright MCP](https://github.com/microsoft/playwright-mcp) (Apache-2.0) on [Moli](https://github.com/lexmount/moli) (Apache-2.0), a light browser made for agents (about 180 MB of memory in our test). If Moli cannot start, it uses your Edge or Chrome, hidden.

Both use one store of sign-ins. Sign in once in a window (`node ~/.claude-plus/browser/hands/hands.js login https://SITE`), or load our small extension to share your browser's sign-ins, both ways.
If a site signs the hidden browser out, your own browser stays signed in.
Files can be uploaded: 24 MB worked in our test on a page that sends in pieces, as most video sites do. A page that sends more than about 16 MB in one piece makes Moli close.

**Know this first:** the sign-ins are a plain file on your PC, and Claude can act as you on those sites. `browser off` and uninstalling delete that copy.
The clicking browser says openly that it is an automated agent, so a site can refuse it. We do not try to get around that. Some sites forbid automation in their rules: X does, and it can suspend the account. Check a site's rules first.

**The Claude app's own browser panel** can use the same sign-ins, for sites that refuse hidden browsers. Its import window reads only Firefox on Windows, so our small helper puts
the sites you name, and nothing else, in that form: `python ~/.claude-plus/browser/hands/door.py open SITE`, import them in the panel's Browser settings, then `door.py close` deletes the helper file.

Which chat used which browser: `python ~/.claude-plus/browser/hands/used.py`.

## Old repos
claude-logger and claude-account-switcher now live only here (their old repos were removed).

## Accounts pop-up

No bar buttons or logger window any more: right-click in a chat and choose **Accounts…** to open the accounts (switch) pop-up. The tray app keeps reading your usage and wakes your unfinished chats when the limit resets.

Live usage: install the tiny `plus-usage-feed` plugin so Claude Code hands its own 5-hour and weekly figures to the switcher whenever they move (the on-screen label only shows now and then, so figures went stale):

```
/plugin marketplace add quantumstudent190-netizen/claude-plus
/plugin install plus-usage-feed@plus-tools
```

## Mind

Every step sends the whole chat again, so a long chat is what costs the most. `mind.py` is one file with no extra packages:

- **Smaller chat.** The chat is summarized near 267,000 tokens (`CLAUDE_CODE_AUTO_COMPACT_WINDOW`, also for chats already open).
- **Save card.** Just before that, a program saves your exact messages, the plan and the files. Claude gets the card back afterwards.
  The full old chat stays on disk: `mind.py windows` lists the parts, `mind.py window N WORD` shows only the lines around a word, so opening one again stays small.
- **Work packs.** While Claude writes the summary it still sees everything, so it also writes a small pack: which lines of which files
  the job needs, what it just learned, and the exact next step. The pack comes back by itself with Claude's first actions, so it does not
  search for its place again. One test, 6 runs each on Haiku 5.5: without packs Claude opened 3 or 4 files again before it could go on, with
  packs none, and it read about half the text (112,000 tokens, not 241,000). Time and cost were about the same. Old packs stay: `mind.py packs` lists them, `mind.py load @NAME` opens one.
- **Old notes by themselves** (about 234 MB, fetched in the background by the installer; `python ~/.claude-plus/mind/recall.py off` removes it for good). A small language model on your PC picks at most two
  old notes that fit your new message. In our test on 60 real messages, another AI judged 52 of its 61 picks useful (word search: 30 of 48, random notes: 16 of 60). Nothing leaves your PC.
- **Read guard.** The same output twice becomes one line. Shell output over 10,000 characters keeps its start, end and error lines;
  the full copy is on disk for 2 days. Add `#full` to a command to see it all.
- **Mind loading.** A line `LOAD: path; path:10-80; @pack; agent:ID` in a helper's brief hands it the real text, so it does not search.
  `mind.py load ITEM ITEM` does the same for the main chat (at most 80,000 characters). Key files and secrets are refused.
- **Light helper.** The `light-helper` agent starts almost empty: 16,752 tokens for a small job where the general helper took 82,031 (one test each).

If a hook fails, Claude sees the normal output. `python ~/.claude-plus/mind/measure.py` shows your own tokens per step. How much you save depends on your work; we have not measured a full week yet.

## Helper pace

A limit that runs out too early stops your work; one that resets half used is wasted. Right-click in a chat, choose **Accounts…** and press the sliders button:

- **Use the 5-hour limit up in**: 5 hours makes one account last to the reset; with two accounts, 2.5 hours each leaves no gap.
- **Stop when the week is at**: your own ceiling for the weekly limit.
- **Gain or loss**: how much less (gain) or more (loss) you have used than an even pace to your goal would have by now.
- The graph shows what is used, where it is going, and your goal.

There is no fixed number of helpers, for no model: the forecast alone decides. Claude Code writes down the tokens of every answer, of each open chat
and each of its helpers. Claude+ adds them up at the published prices, only to compare them (a re-read cached token weighs far less than a new one), and
your live readings say what that is in % of your plan's limit. So every chat and helper has its own % an hour, summaries and advisor calls included.
**Several chats at once** share the room: each that wants helpers may take an even part, and what one does not use the others may.
Claude sees it as one line with each of your messages ("GAIN 11% ... SAFE to add 20+ Haiku or 5 Sonnet or 2 Opus. % an hour: Website 12 + helpers 6; Game 9"), so it can pick a better model when there is room.
It works from the first reading: new users start from numbers measured on real use, scaled to the plan (Pro, Max 5x, Max 20x),
and your own readings take over from there. A new helper waits when the pace is too
fast; running ones are never stopped. It is off until you turn it on.

It needs the `plus-usage-feed` plugin (the live figures) and the `pace_gate.py` hook (`logger/settings.example.json`). In a terminal:
`python %LOCALAPPDATA%\claude-account-switcher\app\pace.py` (`who` for what each chat and helper used, `json` for all numbers, `set target 2.5` to change one).
It is a forecast: replayed on 145 past moments of one person's real use, the next half hour was 21% off on average (half of them under 13%), so a sudden big task can still end a limit earlier than planned. Only token counts, model names and times are kept, on your PC.

Tests: `python -u switcher/app/test_pace.py`, `python -u switcher/app/test_switch.py`, `python -u switcher/app/test_plus.py`, `claude plugin test usage-feed`.

