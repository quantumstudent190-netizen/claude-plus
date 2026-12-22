# Claude+

Claude+ is **claude-logger** and **claude-account-switcher** merged into one tool for Claude Code on Windows.
Made by the team behind [Dylem](https://dylem.pages.dev), free and open source (MIT).

- **Logger** (`logger/`): a shared notebook for every Claude Code session on one PC: goals in your own words,
  to-dos, notes, timers, live state, detached jobs that survive restarts, and hooks that keep Claude on task.
- **Account switcher** (`switcher/`): watches your usage on each Claude account, switches when one runs out,
  tells you when a limit resets (even on the account you are not signed in to), and 2 minutes after the reset
  wakes EVERY session the limit stopped, on the signed-in account.
- **Helper pace** (`switcher/app/pace.py`): reads your live usage, learns what one helper (subagent) costs you, and works out how
  many can run so your 5-hour limit ends about when you want it to. [How it works](#helper-pace)
- **Usage containers** (`logger/watchdog/`): every program on the PC gets a ceiling that sizes itself, so Claude's builds slow down
  instead of your game. Games and Windows come first, Claude is medium, background programs are low. [How it works](logger/README.md#usage-containers-the-pc-watchdog-and-the-smart-queue)
- **Memory that stays true**: old notes fold into day summaries (undo any time), and a daily memory updater flags stale
  facts in your agent prompts and memory files. A keeper agent is the only writer of goals and plans and checks every claim.

Both histories are kept (git subtree), so nothing from the two old projects is lost.

## Install (Windows, PowerShell)

```powershell
irm https://raw.githubusercontent.com/quantumstudent190-netizen/claude-plus/main/install.ps1 | iex
```

This installs the switcher (its own installer) and copies the logger, hooks, jobs and the keeper agent into `~/.claude/`
(a file you changed is kept beside it as NAME.bak-claudeplus). Then merge `logger/settings.example.json` into `~/.claude/settings.json`.

## Old repos
claude-logger and claude-account-switcher now live only here (their old repos were removed).

## Accounts pop-up

No bar buttons or logger window any more: type **/account** in Claude to open the accounts (switch) pop-up. Usage tracking and auto-switch keep running quietly in the tray app.

Live usage: install the tiny `plus-usage-feed` plugin so Claude Code hands its own 5-hour and weekly figures to the switcher whenever they move (the on-screen label only shows now and then, so figures went stale):

```
/plugin marketplace add quantumstudent190-netizen/claude-plus
/plugin install plus-usage-feed@plus-tools
```

## Helper pace

A limit that runs out too early stops your work; one that resets half used is wasted. Type **/account** and press the sliders button:

- **Use the 5-hour limit up in**: 5 hours makes one account last to the reset; with two accounts, 2.5 hours each leaves no gap.
- **Most helpers at once** and **Stop when the week is at**: your own ceilings.
- The graph shows what is used, where it is going, and your goal.

There is no fixed number of helpers. Every live reading is kept with the number of helpers at work at that moment, a least-squares fit
splits the cost between the main chat and one helper (newer readings count more), and the count that reaches your goal follows from
that. It needs about 12 minutes of readings; until then only your own ceiling counts. A new helper waits when the pace is too
fast; running ones are never stopped. It is off until you turn it on.

It needs the `plus-usage-feed` plugin (the live figures) and the `pace_gate.py` hook (`logger/settings.example.json`). In a terminal:
`python %LOCALAPPDATA%\claude-account-switcher\app\pace.py` (`json` for all numbers, `set target 2.5` to change one).
It estimates from what Claude Code reports, so a sudden big task can still end a limit earlier than planned.

Tests: `python -u switcher/app/test_pace.py`, `python -u switcher/app/test_switch.py`, `python -u switcher/app/test_plus.py`, `claude plugin test usage-feed`.

