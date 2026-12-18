# Claude Account Switcher

Switch between your Claude accounts in the **Claude desktop app on Windows** in one click, without logging out and back in.

> Unofficial. Not made or endorsed by Anthropic.

## Install (one line)

Open **PowerShell** and paste:

```powershell
irm https://raw.githubusercontent.com/quantumstudent190-netizen/claude-account-switcher/main/install.ps1 | iex
```

Then restart Claude once. That's it. The installer sets up Python if you don't have it, the switcher, a tray icon, and the Claude Code plugin.


## The Claude browser extension follows too (optional)

Turn on **Switch the Claude extension too** in the account window. Each switch then also signs the Claude extension in your Chromium browsers (Chrome, Comet, Edge, Brave, Vivaldi; every profile that has it) into the same account: the browser closes, the extension's own sign-in folder is swapped like Claude's, and the browser reopens with your tabs. The first time an account is used, the extension starts signed out: sign it in once and it is kept from then on. Its data is moved, never read or sent anywhere.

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
irm https://raw.githubusercontent.com/quantumstudent190-netizen/claude-account-switcher/main/uninstall.ps1 | iex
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
