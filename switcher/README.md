# Claude Account Switcher

Switch between your Claude accounts in the **Claude desktop app on Windows** in one click, without logging out and back in.

> Unofficial. Not made or endorsed by Anthropic.

## Install (one line)

Open **PowerShell** and paste:

```powershell
irm https://raw.githubusercontent.com/quantumstudent190-netizen/claude-plus/main/install.ps1 | iex
```

Then restart Claude once. That's it. The installer sets up Python if you don't have it, the switcher, a tray icon, and the Claude Code plugin.



## Usage tracking and switching by itself

The window shows each account's usage, read from Claude's own label (for example "66% · resets 4:40 PM"): exact for the account in use, last seen for the others. With **Switch by itself at the usage limit** on (the default), reaching 100% moves Claude to an account with room left.

**Every restart wakes your work, where you can see it.** Whenever the switcher closes and reopens Claude, every chat that was working, had helpers running, saved its work for the switch or was stopped by a limit is opened in the app and goes on there by itself. Nothing runs hidden. Archived chats stay asleep, and so does a chat that is done (a chat can set this itself: `primed.py on` or `off`). With several accounts it goes to the emptiest one, and only to one below 95% on both limits; while all are full it keeps looking and switches as soon as one has room. Nobody is stopped for a switch: while no other account is free, all go on working. At 95% of a limit, once another account is free, each chat hears once to save a short note; a minute later the app closes and opens on the other account.

If every account is full, it waits for the first reset (hourly, weekly or dated), then switches (or simply resumes if your own account freed first) and sends any queued messages.

## For Claude (and scripts)

```
python %LOCALAPPDATA%\claude-account-switcher\app\switch.py json
python %LOCALAPPDATA%\claude-account-switcher\app\switch.py switch NAME
```
`switch.py tell SESSION_ID text` queues a message for any Claude Code session, sent once usage is free. `json` lists accounts, the current one and usage.

## Use it

| Where | What you do |
|---|---|
| Click your **account name** in Claude's bar under the message box (home screen and chats) | Opens the account window |
| **Right-click** anywhere in a Claude Code chat | Pick **Switch to <account>**, or **Accounts…** |
| **Tray icon** (by the clock) | Click to open the window; right-click to switch straight away |

**First time:** open the window and type a name for the account you're signed in to now (for example `Work`), then press Enter.
**Add another:** type its name, press Enter. Claude reopens signed out: sign in with that account (Google sign-in works as usual).
**Switch:** click an account. Claude closes and reopens on it in a couple of seconds.

Your account name sits in the empty middle of Claude's bar under the message box, on the home screen and in every chat, so you always see which account you are on. Windows' own accessibility interface (UI Automation) tells it where Claude's buttons are.

Nothing of Anthropic's is shipped: the icons and logo are read at run time from the Claude app already installed on your PC. This is an unofficial tool, not affiliated with Anthropic.

## How it works

Claude keeps one sign-in at a time. Switching closes Claude, swaps the few files that hold the sign-in
(the claude.ai cookie file and four sign-in entries in Claude's `config.json`), and reopens Claude.
The values are **moved, never read or sent anywhere**. Saved sign-ins stay on your PC in
`%USERPROFILE%\.claude\claude-switch\accounts`, protected the same way Claude protects them (Windows encryption tied to your user).

Safety:
- The account you leave is saved first, so its newest sign-in is kept.
- A sign-in that has no name yet is never thrown away.
- If anything fails, nothing half-done is kept, and the previous files are kept in `last-before-switch`.
- Don't use **Log out** on a saved account: it can cancel that saved sign-in. Just switch.

## Uninstall

```powershell
irm https://raw.githubusercontent.com/quantumstudent190-netizen/claude-plus/main/switcher/uninstall.ps1 | iex
```
Your saved accounts are kept unless you run `uninstall.ps1 -Purge`.

## Requirements

Windows 10/11, the Claude desktop app. Python 3.9+ (installed for you via winget if missing).
The in-chat button and menu need Claude Code's plugin support; the tray icon works without it.

## Develop

```powershell
python app/test_switch.py          # helper tests (fake data folder, nothing real touched)
claude plugin test plugin          # plugin tests
```

MIT licensed. No Anthropic code, fonts or icons are included: the window borrows the icon from your own installed Claude at run time.

## If you sign in by hand

The switcher looks at who Claude is really signed in as, so a sign-in by hand is noticed within seconds. It never writes one account's saved sign-in over another's, runs one switch at a time, and opens Claude again if a switch fails.
