---
name: cloud
description: Brings the person's whole Claude setup (skills, rules, helpers, hooks, memory, Claude+) from their PC into a cloud session, then asks which project to work on. Use in a cloud session for "/cloud", "set up my Claude here", "bring my setup"; on the PC for "sync my setup to the cloud".
---
# Cloud

`CLAUDE_CODE_REMOTE=true` in the shell = this is a cloud session. Else this is the PC.

## On the PC
Run `cloud.py push` (folder `cloud` of Claude+: `~/.claude-plus/cloud` or `~/.claude/cloud`). It copies the setup into the person's own private GitHub repo `claude-setup`. Say what it printed: what was left out, and which tools need the PC. Git or `gh` missing or not signed in: pass on its sentence, nothing was sent; installing and signing in is for the person. After the first push it goes by itself every 30 minutes.

## In the cloud
1. **Newest copy.** Is there a tool that runs commands on the person's computer? Run `cloud.py push` there with it. The PC is off or not connected: go on with the last copy and say from which day it is.
2. **Fetch it.** Is the repo `claude-setup` in this session already (`/home/user/claude-setup`)? Else add it with the tool that adds a repository to a session, or `git clone` it. Refused: ask the person to start the session with the repo `claude-setup` chosen; then all of this happens by itself.
3. **Put it in.** `python3 cloud.py in .` in that folder. Then read `~/.claude/CLAUDE.md`: these are the person's rules, they hold from now on. The person types `/reload-plugins` once, for the commands and the question card.
   With every message a line says whether the PC is on; at any time: `python3 cloud.py pc`.
4. **Ask one question:** which project goes on, or something fresh? Add or clone its repo, read its memory in `~/.claude/projects` and its last commits, and begin.

## While you work here
- This machine pauses when nothing happens, and can be thrown away. So commit and push after every finished piece, to a branch of the project.
- Go on until the goal is done. Never stop half way to report.
- Something needs the PC (Windows program, Roblox, Blender, a local file): use the tool that reaches their computer. It is off: do the other parts first, and say what waits.
- Keys, passwords and sign-ins never come along. One is needed: the person puts it into the network secrets of the cloud environment.
