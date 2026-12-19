# Claude+

Claude+ is **claude-logger** and **claude-account-switcher** merged into one tool for Claude Code on Windows.
Made by the team behind [Dylem](https://dylem.pages.dev), free and open source (MIT).

- **Logger** (`logger/`): a shared notebook for every Claude Code session on one PC: goals in your own words,
  to-dos, notes, timers, live state, detached jobs that survive restarts, and hooks that keep Claude on task.
- **Account switcher** (`switcher/`): watches your usage on each Claude account, switches when one runs out,
  tells you when a limit resets (even on the account you are not signed in to), and resumes your work.

Both histories are kept (git subtree), so nothing from the two old projects is lost.

## Install (Windows, PowerShell)

```powershell
irm https://raw.githubusercontent.com/quantumstudent190-netizen/claude-plus/main/install.ps1 | iex
```

This installs the switcher (its own installer) and copies the logger, hooks and jobs into `~/.claude/`
without overwriting files you already have. Then merge `logger/settings.example.json` into `~/.claude/settings.json`.

## Old repos
[claude-logger](https://github.com/quantumstudent190-netizen/claude-logger) and
[claude-account-switcher](https://github.com/quantumstudent190-netizen/claude-account-switcher) now live here.

## Native panes (new)

`panes/` is a Claude Code mod, `logger-plus`, that puts Claude+ right inside Claude Code: a **Logger** pane (this session's goals numbered 1, 2, 3..., their todos and what they wait on, the latest notes) and an **Accounts** pane (5-hour and weekly usage bars, one-click switch). Both refresh every 5 seconds in Claude Code's own colors. Install in Claude Code (two lines, in the chat box):

```
/plugin marketplace add quantumstudent190-netizen/claude-plus
/plugin install logger-plus@plus-tools
```

Then start a new session: the panes open by themselves (reopen with `/plus-logger` and `/plus-accounts`). The Accounts pane reads Claude's own live usage, so the 5-hour and weekly bars are never stale, and it writes that reading back for the tray switcher too. Needs Python on PATH; the Accounts pane needs the Claude+ switcher installed (`install.ps1`). The logger now also reports each goal's number inside its own session (`session_goal`), next to its global id. Stress test: `python -u panes/scripts/stress_test.py`.
