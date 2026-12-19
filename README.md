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

## Logger window and bar button (new)

Claude+ now sits in Claude's own bar the way the account switcher does: next to the account name, a quiet **✓ N** button shows the open steps in the logger. Click it for the **logger window**, a soft neumorphic pop-up with every open goal (numbered inside its own session, the ones a session is working on first), each goal's steps and what they wait on, and the latest notes, with search (`/`), Goals/Notes tabs, expand-to-read and copy. It follows any Claude layout (home or chat, sidebar open or closed, any window size) by reading Claude's buttons through Windows UI Automation; on a narrow bar it falls back to the account name alone. The tray menu has **Logger…** too.

Live usage: install the tiny `plus-usage-feed` plugin so Claude Code hands its own 5-hour and weekly figures to the switcher whenever they move (the on-screen label only shows now and then, so figures went stale):

```
/plugin marketplace add quantumstudent190-netizen/claude-plus
/plugin install plus-usage-feed@plus-tools
```

Tests: `python -u switcher/app/test_switch.py`, `python -u switcher/app/test_plus.py`, `claude plugin test usage-feed`.


## Claude+ Glass theme

Claude's own colors over a still warm gradient; sidebars, menus and chat are see-through with no blur; clear message boxes with thin rims, yours tinted clay. No blur, shadows or animation, so it stays light:

```
/plugin install plus-glass@plus-tools
```
