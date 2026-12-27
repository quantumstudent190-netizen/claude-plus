# Claude Account Switcher

Switch between your Claude accounts in the **Claude desktop app** (Windows; Linux and macOS [with small differences](../README.md#on-linux-and-macos)) in one click, without logging out and back in.

> Unofficial. Not made or endorsed by Anthropic.

## Install (one line)

Open **PowerShell** and paste:

```powershell
irm https://raw.githubusercontent.com/quantumstudent190-netizen/claude-plus/main/install.ps1 | iex
```

Then restart Claude once. That's it. The installer sets up Python if you don't have it, the switcher, a tray icon, and the Claude Code plugin.



## Usage tracking

The window shows each account's usage (for example "66% · resets 4:40 PM"), handed over by Claude Code itself: exact for the account in use, last seen for the others. You change the account with one click. At 100% the program also does it alone: it goes to the saved account with the most room, never while a chat is still answering. No account free: it waits, however long, and goes 5 minutes after the reset of one that was full. A tick box in the window (gear) turns this off. A Windows message tells you when a change begins; Claude closes and opens by itself.

**Your work goes on by itself, where you can see it.** Each chat is marked to be woken from your message on until its work is done; a chat can also set this itself (`wakemark.py on` or `off`). When the usage limit of the account in use resets, the marked chats go on two minutes later, and so do the chats a limit stopped. After a switch every chat with open work goes on too. They open in the app; nothing runs hidden, and archived chats stay asleep.

## For Claude (and scripts)

```
python "$HOME/AppData/Local/claude-account-switcher/app/switch.py" json
python "$HOME/AppData/Local/claude-account-switcher/app/switch.py" switch NAME
```
`switch.py tell SESSION_ID text` queues a message for any Claude Code session, sent at once when there is usage, else as soon as it is free. `json` lists accounts, the current one and usage.

## Use it

| Where | What you do |
|---|---|
| **Right-click** anywhere in a Claude Code chat | Pick **Switch to <account>**, or **Accounts…** |
| **Tray icon** (by the clock) | Click to open the window; right-click to switch straight away |

**First time:** open the window and type a name for the account you're signed in to now (for example `Work`), then press Enter.
**Add another:** type its name, press Enter. Claude reopens signed out: sign in with that account (Google sign-in works as usual).
**Switch:** click an account. Claude closes and reopens on it in about 5 seconds (longer while the PC is very busy).

Nothing of Anthropic's is shipped or shown: the symbol, a checked plus, is our own. This is an unofficial tool, not affiliated with Anthropic.

## How it works

Claude keeps one sign-in at a time. Switching closes Claude, swaps the few files that hold the sign-in
(the claude.ai cookie file and four sign-in entries in Claude's `config.json`), and reopens Claude.
The values are **moved, never read or sent anywhere**. Saved sign-ins stay on your PC in
`%USERPROFILE%\.claude\claude-switch\accounts`, protected the same way Claude protects them (Windows encryption tied to your user).

Safety:
- The account you leave is saved first, so its newest sign-in is kept.
- Your chats come along: while Claude is closed, every account gets the newest entry of each chat in its list. One you deleted in an account stays away from that list. The chats themselves stay where they are, on this PC. Phone links stay with their account.
- A sign-in that has no name yet is never thrown away.
- If anything fails, nothing half-done is kept, and the previous files are kept in `last-before-switch`.
- Don't use **Log out** on a saved account: it can cancel that saved sign-in. Just switch.

## Uninstall

```powershell
irm https://raw.githubusercontent.com/quantumstudent190-netizen/claude-plus/main/switcher/uninstall.ps1 | iex
```
Your saved accounts are kept. To delete them too: `Remove-Item -Recurse "$HOME/.claude/claude-switch"`

## Requirements

Windows 10/11, the Claude desktop app. Python 3.9+ (installed for you if missing).
The in-chat button and menu need Claude Code's plugin support; the tray icon works without it.

## Develop

```powershell
python app/test_switch.py          # helper tests (fake data folder, nothing real touched)
claude plugin test plugin          # plugin tests
```

[Claude+ License 1.0](LICENSE): free for any work; not to be sold, not to be built into a closed or paid product. No Anthropic code, fonts or icons are included: the symbol is our own.

## If you sign in by hand

The switcher looks at who Claude is really signed in as, so a sign-in by hand is noticed within seconds. It never writes one account's saved sign-in over another's, runs one switch at a time, and opens Claude again if a switch fails.
