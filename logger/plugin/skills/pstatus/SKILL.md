---
name: pstatus
description: The status report of this chat's project as one map with four states (complete, on work, incomplete, missing), made by one command, written so a non-programmer understands it at a glance. Show it at the end of every round, each time work stops or waits. Use for "/pstatus", "status report", "how far are we", "project status".
---

# /pstatus

The same map as owner-audit. The middle answers "Are we done?". Around it: parts, then steps. Every box says its state.
**When**: each time work stops or waits. Not for a helper or a scheduled run.

## Do it: two steps
1. One command. `OUT.html` = always the same file `NAME-status.html` in this chat's folder (the next run takes names and proof from it; the door knows the report by that ending):
   ```
   python ~/.claude-plus/plugin/skills/pstatus/status.py OUT.html - <<'E'
   {"answer": {"pct": "~40", "why": "The map is ready. The tests still run."},
    "problems": [], "next": [{"name": "Test it", "about": "About 10 min", "ask": "Run the tests."}],
    "steps": {"90/1-engine": {"state": "complete", "proof": ["test_page.py: ALL OK, 14:05"]}}}
   E
   ```
2. Show `OUT.html` with SendUserFile, display "render". Add one or two short sentences, no more.
   Buttons that write in the chat box work only with show_widget: read `OUT-chat.html` whole (`cat ... #full`) and send exactly that text, title "pstatus". It costs about 20,000 letters, so only when the owner wants the buttons.

A program finds by itself: goals, steps, running jobs, usage, code copies, plan. You add only what it cannot know.
It prints every step with its key and state. Wrong data is refused by name: repair the data, never the check.

## The four states
| State | Means |
|---|---|
| `complete` | Finished and proved. Needs `proof`: what was seen, and where |
| `on work` | Somebody or a job is doing it now |
| `incomplete` | Begun or planned, not finished. Say what is `left` or what it `waits` on |
| `missing` | Nothing of it exists yet |

Nobody looked = `not checked`. A closed goal is not a finished goal: it may be dropped.

## What you can add (every key may be left out)
| Key | What |
|---|---|
| `answer` | `pct` (40, "~40" for a guess), `why`, `size`, `pace` |
| `goals` | by number: `{"90": {"name", "does", "state", "pct", "perfect", "proof", "left", "waits"}}`. Give short names once |
| `steps` | by key: `{"90/1-engine": {"name", "does", "state", "proof", "done", "left", "waits"}}` |
| `parts` | parts that are in no goal: `[{"name", "does", "steps": [{"name", "does", "state", "proof"}]}]` |
| `problems` `risks` `next` `checks` `copies` `you` | lists: a sentence, or `{"name", "about", "state", "when", "ask", "button"}`. `ask` makes a button. `you` = waits on the owner |
| `goal` `name` `frozen` `money` | `goal` = `{"words", "meaning"}`, the owner's words copied |

**Left out = "Not checked". An empty list `[]` = looked at, there is none.** Never send `[]` for something you did not look at.
A chat without a goal: give `name` and `parts`.

## Rules
- Real numbers only. A guess gets `~`. Never round up to done.
- "Yes, done" comes by itself: every part complete with proof, 100 percent, `problems` is `[]`.
- Plain words, sentences up to 12 words, no text blocks. The detail opens with a click.
- Asked for a full report: every product, promise and wait from `your notes` and the project's memory gets a line.
- Nothing is published, never an artifact.

Files: `status.py` (gathers). Look, checks and tests are in `~/.claude-plus/plugin/skills/owner-audit` (`map.html`, `build.py`, `test_page.py`).
