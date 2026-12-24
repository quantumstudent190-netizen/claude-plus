# Claude+

Claude+ is **claude-logger** and **claude-account-switcher** merged into one tool for Claude Code on Windows.
Made by [Lemwright](https://lemwright.pages.dev), the team behind Dylem. Free and open source (MIT). See it move: **[lemwright.pages.dev/claude-plus](https://lemwright.pages.dev/claude-plus/)**

- **Logger** (`logger/`): a shared notebook for every Claude Code session on one PC: goals in your own words,
  to-dos, notes, timers, live state, detached jobs that survive restarts, and hooks that keep Claude on task.
- **Account switcher** (`switcher/`): watches your usage on each Claude account, switches when one runs out,
  tells you when a limit resets (even on the account you are not signed in to), and 2 minutes after the reset
  wakes EVERY session the limit stopped, on the signed-in account.
  When it restarts Claude, it also wakes the sessions that were working. [How it works](switcher/README.md)
- **Helper pace** (`switcher/app/pace.py`): reads your live usage, adds up what every chat and helper really uses, and works out how
  many more can run, and of which model, so your 5-hour limit ends about when you want it to. [How it works](#helper-pace)
- **PC watchdog** (`logger/watchdog/`), with usage containers: every program on the PC gets a ceiling that sizes itself, so Claude's builds slow down
  instead of your game. Games and Windows come first, Claude is medium, background programs are low. [How it works](logger/README.md#usage-containers-the-pc-watchdog-and-the-smart-queue)
- **Memory that stays true**: old notes fold into day summaries (undo any time), and a daily memory updater flags stale
  facts in your agent prompts and memory files. A keeper agent is the only writer of goals and plans and checks every claim.

- **Mind** (`logger/mind/`): Claude reads far less. Chats are tidied near 267,000 tokens, repeated and very long command output is
  cut before Claude sees it, a helper gets the files it needs with its brief, and after a summary a work pack brings Claude back to its place. Old notes and work packs that fit a new message or a helper's job come by themselves. [How it works](#mind) and [all commands](logger/mind/GUIDE.md)

Both histories are kept (git subtree), so nothing from the two old projects is lost.

What changed in each version: [CHANGELOG.md](CHANGELOG.md).

## Install (Windows, PowerShell)

```powershell
irm https://raw.githubusercontent.com/quantumstudent190-netizen/claude-plus/main/install.ps1 | iex
```

Restart Claude Code once. The line installs the account switcher and puts everything else in **its own folder**, `~/.claude-plus`, switched on as one Claude Code plugin.

**Your own setup stays yours.** Your hooks, agents, skills, commands and `CLAUDE.md` are not changed, even when they have the same names as ours: ours are called
`claude-plus:NAME`. Only three numbers go into your `settings.json`, and only if you have none there (when a long chat is summarized, how much output Claude may see, and how long skill descriptions may be).
If you already use a server named `logger`, it stays. An older Claude+ is moved over, with its notes. Our tests install it over a home full of other files with the same names,
then uninstall it and compare.

| You want to | Do this |
|---|---|
| Switch one part off | `python ~/.claude-plus/setup.py off goal_gate` (`on` brings it back) |
| Make a small model ask Opus before it starts a goal | `python ~/.claude-plus/setup.py on advisor_gate` (off at first) |
| Give Claude two hidden browsers that can use your sign-ins | `python ~/.claude-plus/setup.py browser on` (off at first, see [Hidden browsers](#hidden-browsers)) |
| Switch the mini brain off (it is on by itself, see [Mini brain](#mini-brain)) | `python ~/.claude-plus/setup.py brain off` |
| Switch everything off for a while | `/plugin disable claude-plus@claude-plus` |
| Write your own rules | edit `~/.claude-plus/hooks/directives.md`; updates never replace it |
| Update | run the install line again |
| Uninstall | `python "$HOME/.claude-plus/setup.py" uninstall` (your notes and saved accounts stay; add `--all` to delete the notes too) |

Good to know: your hooks and ours both run. If you already have a hook that stops Claude from ending early, switch ours off with `off keep_going`.
The [PC watchdog](logger/README.md#usage-containers-the-pc-watchdog-and-the-smart-queue) controls your whole PC, so you start it yourself.

## What is inside

- **Skills** (`/claude-plus:NAME`): `planmode` (plan once, then freeze), `laziness` (reuse before building), `generalize`, `robustness`, `ship-everywhere`, `pstatus` (a clear status report), `resume-jobs`, `keeper`.
- **Agents**: `logger-keeper` (checks every claim before a goal is closed), `light-helper` (cheap file work), `opus-advisor` (a second opinion), `opus-worker` (one very hard job).
- **Hooks and tools**: the notebook, goals, work packs, long jobs, timers and the rest, described below and in [logger/README.md](logger/README.md).

Not inside, on purpose: skills made by other people (get them from their makers), our own rules and accounts.

## Mini brain

A small model on your own PC that reads along, so that Claude+ acts on what a message means instead of on fixed numbers. Nothing leaves your PC and no Claude usage is spent.
The installer fetches it in the background; Claude+ works without it until then. Off for good, also after updates: `python ~/.claude-plus/setup.py brain off`.

| It reads | Claude+ then |
|---|---|
| Is your message a small or a big task? | small: Claude just works, up to 120 actions; big: it must plan after 8. Without the brain: 25 for everything |
| Did you say stop? Are you correcting Claude? | lets Claude stop at once; tells it to fix exactly that first |
| Does Claude's own report say that work is left? | sends Claude back to work, even when no task list says so |
| Did a check fail, and does the report keep quiet about it? | asks for a fix or an honest word |
| Does a step break one of your own rules, and which skill fits this request? | reads your `CLAUDE.md` files, rules folders, what you said in the chat and the skills you have; Claude hears it at its next step. Claude+ adds no rules of its own |
| **The whole chat**: what did you ask for, and which rules did you give ("from now on ...")? | keeps a list with the state of each request (`python ~/.claude-plus/hooks/asks.py CHAT_ID` shows it), also after a summary |
| **Every turn**: what is wrong, where, and what should happen next? | tells Claude once, for example: *asked for, but neither done nor mentioned: "update the calendar". Best next step: do it now* |
| **Every action, live**: does it break a rule in your CLAUDE.md, or one you gave in this chat? | warns Claude at one of its next steps, 8 to 14 seconds later in our test. It never stops anything and names each rule once an hour. In 27 random steps of real chats it gave 1 false warning, and that kind is cured since |
| **Every thought, live**: does Claude decide something that is yours to decide, or leave something out on purpose? | tells Claude to ask you, or to say it openly |
| Does Claude work against the goal you gave: a test made to pass, a made-up result, something deleted, a guard gone around? | warns Claude, with the step it means |
| Which of your installed skills are made for this request? | names them, and says so again when they were not loaded after five steps |
| Is the message a new request? | the planmode skill must be loaded before the first change; additions and answers need nothing |
| **Background tasks**: which one does nothing any more, or was left behind? (plain code; needs `psutil`) | tells the chat that started it, once, with its age and how to stop it. It stops nothing itself |

The whole chat, every turn and the live rows are best with a graphics card with 6 GB; without one they work too, only slower and with a smaller model. Each message is read once, when it comes, so the length of the chat does not matter: in our made-up chat of about a million tokens
the rule of the very first message was still enforced at the end. The end of a turn takes about 1 second for a short turn and 2 for one with a hundred actions; after 6 seconds (a very busy PC) it gives up and says nothing.

**The model:** [Sage-Decision 1.5](https://huggingface.co/internlm/Sage-Decision-1.5-4B) (Apache-2.0), run by [llama.cpp](https://github.com/ggml-org/llama.cpp) (MIT): 4B on a card with 6 GB or more (NVIDIA, AMD or Intel; 4 GB of downloads),
else 2B on the processor (1.3 GB). While a game runs it stays off the card. We chose it by an exam (`brain/exam.py`): on "did Claude break this rule?" the model before it was guessing (0.46, where 0.5 is chance), this one reaches 0.94.

**What it cannot do:** it errs. On our invented texts: 60 short questions, 0 wrong and 5 "not sure"; 37 whole turns, 14 of 17 faults found, each at the right place, and 2 false alarms.
On 19 long turns of our own real work it raised 4 alarms, and 3 of those were false or not worth a word. Live warnings: 7 of 12 broken rules noticed, and no false warning on 81 real actions at the limit we ship. The smaller model for PCs without a card answers short questions in 0.8 seconds (measured on a 4-core PC) and errs more often.
So it only ever reminds. Money, deleting, folders and browsers stay hard rules, and when it is unsure, busy or off, the plain rules decide. Try it: `python ~/.claude-plus/brain/test_brain.py`.

## Gets better by itself

`improve/` looks for what keeps costing you, cures it, and checks that the cure really helped. No second Claude, no Claude usage for the search.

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

Off until you run `python ~/.claude-plus/setup.py browser on` (needs Node.js). Claude then gets two browsers without a window, so it leaves yours alone:

- **[Obscura](https://github.com/h4ckf0r0day/obscura)** (Apache-2.0) reads pages. It is small and quick, but in our test it could not write in a rich text box.
- **hands** clicks, types and fills in forms: Microsoft's [Playwright MCP](https://github.com/microsoft/playwright-mcp) (Apache-2.0) on [Moli](https://github.com/lexmount/moli) (Apache-2.0), a light browser made for agents (about 180 MB of memory in our test). If Moli cannot start, it uses your Edge or Chrome, hidden.

Both use one store of sign-ins. Sign in once in a window (`node ~/.claude-plus/browser/hands/hands.js login https://SITE`), or load our small extension to share your browser's sign-ins, both ways.
If a site signs the hidden browser out, your own browser stays signed in.

**Know this first:** the sign-ins are a plain file on your PC, and Claude can act as you on those sites. `browser off` and uninstalling delete that copy.
The clicking browser says openly that it is an automated agent, so a site can refuse it. We do not try to get around that. Some sites forbid automation in their rules: X does, and it can suspend the account. Check a site's rules first.

**The Claude app's own browser panel** can use the same sign-ins, for sites that refuse hidden browsers. Its import window reads only Firefox on Windows, so our small helper puts
the sites you name, and nothing else, in that form: `python ~/.claude-plus/browser/hands/door.py open SITE`, import them in the panel's Browser settings, then `door.py close` deletes the helper file.

Which chat used which browser: `python ~/.claude-plus/browser/hands/used.py`.

## Old repos
claude-logger and claude-account-switcher now live only here (their old repos were removed).

## Accounts pop-up

No bar buttons or logger window any more: right-click in a chat and choose **Accounts…** to open the accounts (switch) pop-up. Usage tracking and auto-switch keep running quietly in the tray app.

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
- **Old notes by themselves** (optional: `python ~/.claude-plus/mind/recall.py install`, about 234 MB). A small language model on your PC picks at most two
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

