# Mind: how to use it

Every step sends the whole chat again, so the goal is a small chat with nothing lost.
All commands: `python ~/.claude-plus/mind/mind.py ...` (one file, only Python needed).

## Works by itself
| What | When | What Claude sees |
|---|---|---|
| Small chat | about 33,000 tokens below `CLAUDE_CODE_AUTO_COMPACT_WINDOW` (300000: near 267,000 tokens) | The chat is summarized |
| Save card | before each summary | "SAVE CARD": the person's exact words, plan, files. Trust it over the summary |
| Work pack | during each summary | Claude writes a PACK (files with line ranges, notes, next step) while it still sees everything. With its first action afterwards the notes and the real text of those lines come by themselves. One hook may bring 10,000 characters, so a longer pack comes in numbered parts: up to three with a message, one with each action |
| Read guard | after shell and MCP calls | "Same output as ..." for a repeat; long shell and logger output keeps start, end and error lines, with the path of the full copy (kept 2 days) |
| Loading for helpers | when a brief has a `LOAD:` line | The helper gets the text as "LOADED FOR YOU" |
| Files for a new request | with the first message of a chat, and in a helper's brief when it is very sure (needs `recall.py install`) | Up to three file names that requests like this one needed before. Learned from this PC's own chats; only names, never the text. Test on 36 first requests it had not seen: 23 got a right file, 1 name in 5 was right. For later messages it was right in only 12%, so it stays silent there |

## What a summary costs, measured
From every summary in the real chats of one PC (342 of them, December 2026), counted until the first step that changes something again:

| | Summaries | Steps | Minutes | Characters read |
|---|---|---|---|---|
| Before Mind | 297 | 8.8 | 4.6 | 53,833 |
| Save card, no work pack | 30 | 2.2 | 2.8 | 36,728 |
| With a work pack | 15 | 2.9 | 2.5 | 16,538 |

These are averages; the usual (median) case was 4 steps before and 2 with a pack. It is one PC and different work, so take it as a sign, not a promise.
What Claude Code allows (official hooks page, read 2026-12-24): `PreCompact` can add instructions to the summary or stop it, `PostCompact` reads the finished summary and cannot change it,
`SessionStart` with `compact` can add text to the new window. So the pack is written during the summary, by the Claude that still sees everything, saved by `PostCompact`, and loaded with the first actions after it.

## Use it yourself
| Need | Do |
|---|---|
| Full output of one command | add `#full` to the command |
| Read several files at once | `mind.py load a.py b.py:10-80` |
| Give a helper its files | line in the brief: `LOAD: a.py; b.py:10-80; @pack; agent:ID` |
| Name a set of files | `mind.py pack NAME a.py b.py`, then `@NAME`; list them with `mind.py packs`. Packs made by a summary are there too: `mind.py load @NAME` opens an old issue again |
| Know what another helper learned | `mind.py load agent:ID` |
| Find something from before a summary | `mind.py windows`, then `mind.py window N WORD` (always give the word: only lines around it come back) |
| Start a cheap helper | agent `light-helper` for file, code and command work; not for browser or app work. It tidies near 97,000 tokens, because Haiku 5.5 costs more per token above 100,000 |
| See tokens per step | `python ~/.claude-plus/mind/measure.py [FROM] [TO]` (dates as YYYY-MM-DD) |

Items for `load`: `path`, `path:10-80`, `@pack`, `agent:ID`, `session:ID` (its last save card), `window:N`, `note:N` (logger note).

## Limits
- One load brings at most 80,000 characters. Above that it refuses and says why: use line ranges.
- Key and secret files are always refused.
- A hook that fails changes nothing: Claude sees the normal output. Errors are in `mind.log`.

## Settings (`~/.claude/settings.json`)
- `env.CLAUDE_CODE_AUTO_COMPACT_WINDOW`: the window. It wins over the per-model setting and also reaches chats already open. Too low is not cheaper: a chat restarts at 105,000 to 150,000 tokens after a summary, so a 200,000 window left little room and summarized again after a few steps.
- `skillListingMaxDescChars`: shorter skill descriptions. `bashOutputMaxChars`: lets the read guard see the whole output before it trims.
- `permissions.deny` with a bare tool name, `mcp__server` or `Agent(name)`: takes a tool you never use out of every step.
- `env.MIND_PACK` = `0`: no work packs.
- Old notes by themselves: `python ~/.claude-plus/mind/recall.py install` (once, about 234 MB). A small language model on this PC (bekko-embedding-v1-a25m, MIT) then adds
  at most two old notes that fit a new message, each once per chat. It can be wrong. About 350 MB of memory, ends after an hour without messages. `recall.py ask "text"` tries it,
  `recall.py stop` ends it, deleting the folder `~/.claude-plus/mind/model` turns it off. Nothing leaves the PC.
- Hooks: `mind.py hook` on PreToolUse, UserPromptSubmit, PostToolUse, SubagentStart, PreCompact, PostCompact and SessionStart (compact).
- Off: remove those hook entries. Numbers to tune (`LONG`, `BUDGET`) are at the top of `mind.py`.

## Files
`mind.py` (everything), `test_mind.py` (run after any change), `measure.py`, `mind.db` (chat parts and packs), `out/` (full copies).
