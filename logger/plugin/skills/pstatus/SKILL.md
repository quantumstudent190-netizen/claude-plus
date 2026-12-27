---
name: pstatus
description: The status report of this chat's project as one map with four states (complete, on work, incomplete, missing), made by one command, written so a non-programmer understands it at a glance. Show it with the final report of a job. Use for "/pstatus", "status report", "how far are we", "project status".
---

# /pstatus

The same map as owner-audit. The middle answers "Are we done?". Around it: parts, then steps. Every box says its state.
**When**: with the final report, when everything is done or only the person can go on. In the middle only when they asked for it in their newest message (`report=answer`). Not for a helper or a scheduled run.

## Do it: three steps
1. One command. `OUT.html` = always the same file `NAME-status.html` in this chat's folder (the next run takes names and proof from it; the door knows the report by that ending):
   ```
   python ~/.claude-plus/plugin/skills/pstatus/status.py OUT.html - <<'E'
   {"answer": {"pct": "~40", "why": "The map is ready. The tests still run."},
    "problems": [], "next": [{"name": "Test it", "about": "About 10 min", "ask": "Run the tests."}],
    "steps": {"90/1-engine": {"state": "complete", "proof": ["test_page.py: ALL OK, 14:05"]}}}
   E
   ```
   **Before you show it**: goals closed first; `problems`, `risks`, `next` and `you` filled after a real look; no raw goal name; then `grep` the made `-chat.html` for "Not checked", "lost" and its answer line. The picture and your words must say the same.
2. Open the gate: `report=done` (one call; it shows the last list once more). Then show it as a visual in the chat: show_widget with `{"title": "NAME-status", "widget_code": "page: C:/full/path/NAME-status-chat.html"}`. The add-on puts the page in place of that short note, so never read or copy the page yourself. Afterwards your call holds the whole page: that is right, nothing to explain. Its buttons and comments write into the chat box.
   Then SendUserFile `OUT.html`: below the map it holds **everything that is known** about the project, searchable. The chat has no room for all of it.
   The person clicks a box, writes in the field on the map and presses "Send to chat"; the wheel zooms. Tell them so in one line when they never did it.
   No such tool here, or the note itself shows up instead of the page: SendUserFile `OUT.html`, display "render".
3. Then the final report in one to five short sentences.

A program finds by itself: goals, steps, running jobs, usage, code copies, plan. You add only what it cannot know.
It also collects everything known about the project from 24 places (`collect.py`: files, git, notebook, chats, the owner's words, door, memory, rules, jobs, schedules, robots, releases ...), puts it below the map and to the goal it names. It prints the count and `NOT READ` for a place that did not answer: mend that place, or say it in the report.
Before you write `problems`, `risks` and `left`: collect and search it (skill owner-audit, step 2) for open promises, faults and wishes. A thing that is known and not said is a wrong report.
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
- They asked for perfect: no final report while `problems`, `risks` or `left` hold something that can be cured. Cure it first.
- Real numbers only. A guess gets `~`. Never round up to done.
- "Yes, done" comes by itself: every part complete with proof, 100 percent, `problems` is `[]`.
- Plain words, sentences up to 12 words, no text blocks. The detail opens with a click.
- The lower half stays short: one group is open (For you, The goal, Work, Limits, More, All parts), the others wait behind their button. A new kind of fact goes into one of these groups (`build.py`, "Group|Title"), never below them.
- Asked for a full report: every product, promise and wait from `your notes` and the project's memory gets a line.
- Nothing is published, never an artifact.

Files: `status.py` (gathers the goals). Look, checks and tests are in `~/.claude-plus/plugin/skills/owner-audit` (`map.html`, `build.py`, `collect.py`, `test_page.py`).
