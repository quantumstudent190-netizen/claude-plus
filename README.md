# Claude+

Claude+ is **claude-logger** and **claude-account-switcher** merged into one tool for Claude Code on Windows.
Made by the team behind [Dylem](https://dylem.pages.dev), free and open source (MIT).

- **Logger** (`logger/`): a shared notebook for every Claude Code session on one PC: goals in your own words,
  to-dos, notes, timers, live state, detached jobs that survive restarts, and hooks that keep Claude on task.
- **Account switcher** (`switcher/`): watches your usage on each Claude account, switches when one runs out,
  tells you when a limit resets (even on the account you are not signed in to), and 2 minutes after the reset
  wakes EVERY session the limit stopped, on the signed-in account.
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

Tests: `python -u switcher/app/test_switch.py`, `python -u switcher/app/test_plus.py`, `claude plugin test usage-feed`.

