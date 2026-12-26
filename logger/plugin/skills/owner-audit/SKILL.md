---
name: owner-audit
description: Audits a whole project for its owner - finds every part, feature and function (what it can do, not code functions) and shows them on one draggable map with strands; hover tells, click opens everything. Then a pstatus report. Use for "/owner-audit", "owner audit", "audit my project", "show me everything it can do", "map all features". Also holds the page engine that pstatus and planmode use.
---

# /owner-audit

The owner is no programmer. They want to see EVERYTHING the project can do, in plain words, on one map.
**A function = one detail of a feature that a person can use or notice**.
Good: "Repeat: daily, weekdays, every 45 minutes". Wrong: `parse_repeat()`.

Three levels: **part** (6 to 15) > **feature** (1 to 12 in a part) > **function** (1 to 14 in a feature). Tools: `$A` below stands for `~/.claude-plus/plugin/skills/owner-audit`; write it out in full in every command.

## Steps
1. **Which folder:** the one the owner names, else the project of this chat. Owned by another chat and refused: work in a copy (`logger.py duplicate`, or a fresh clone when it is on the owner's GitHub) and say which copy it was.
2. **Collect everything that is known** (only reads): `python "$A/collect.py" PROJECT SCRATCH/facts.json --name "Name it goes by"` (`--name` once for each other name).
   24 places: files, signs, git saves, branches, unsaved changes, goals, steps, notes, day summaries, facts, timers, chats, the owner's words, Claude's answers, helpers, actions, door answers, memory, rules, jobs, schedules, robots, releases, issues.
   `NOT READ` = a place that did not answer: mend it (sign in, net) and collect again, else it stands on the page with its reason.
   Then read it, place by place: `python "$A/collect.py" show SCRATCH/facts.json PLACE [WORD] #full`. Always in full: goals, steps, words, memory, rules, standing, releases, saves. The others by searching for every part you write about.
3. **Scan** (only reads): `python "$A/scan.py" PROJECT SCRATCH/inv.json`, then `python "$A/scan.py" show SCRATCH/inv.json [WORD] #full`.
   It lists every file and every sign of an ability: commands, options, buttons, pages, skills, helpers, tools, hooks, robots. FAILED files: read them yourself.
4. **Read** what both cannot know: README, guides, changelog (newest part and known limits), the words on screens and menus, the first lines of each main program. Program code only where the texts leave a gap. Games and apps without such texts: read the main scripts.
5. **Write the map** `NAME.map.md` in the folder of this chat (form below). As much detail as exists: every limit, promise, open wish, fault and decision found in step 2 goes into the feature it belongs to (`limit:`, `when:`, a function line). Nobody else's words: only what you read. Not sure = say so in `limit:`.
6. **Check and build:** `python "$A/build.py" SCRATCH/inv.json NAME.map.md NAME-map.html SCRATCH/facts.json`. It refuses by name until every file has a place, every sign is named and every found thing is on the page. Repair the map, never the check. A real false find: `ignore: file#sign = reason`; for a fact: `python "$A/collect.py" leave SCRATCH/facts.json PLACE/ID "reason"`. The reason stands on the page.
7. **Test the page:** `python "$A/test_page.py" NAME-map.html` must end with ALL OK. "left out: playwright is not installed" = the page was not tested: say so in the report.
8. **Show it in the chat**: show_widget with `{"title": "NAME-map", "widget_code": "page: C:/full/path/NAME-map-chat.html"}` (the build wrote it). The add-on puts the page in; never read or copy it yourself. Call visualize read_me once before.
   The whole page `NAME-map.html` also holds the proof (files, lines, saves) and, below the map, **everything that is known**, with a search field. SendUserFile it too: the chat has no room for all of it. Nothing is ever published.
9. **Report:** `python "$A/build.py" SCRATCH/inv.json NAME.map.md --report > SCRATCH/report.json` gives the status data: every part and feature, all "not checked". Fill in the states you can prove, then
   `python "$A/build.py" status SCRATCH/report.json NAME-status.html SCRATCH/facts.json` and show it (skill pstatus: states, keys, rules).
10. Delete your scratch files. Keep `NAME.map.md`: next time change only what is new.

Big project (over about 400 files): the show list by folder, one part of the map at a time; the check at the end covers all.

## Form of the map
```
project: Name
about: One sentence.
version: 1.2, copy of DATE
ignore: tests/* = test: proves a feature, is not one

# Part
One sentence.
## Feature
What it does, one sentence.
use: How a person uses it.
when: When it runs by itself.
limit: What it cannot do, or what is not tested.
state: off            (only when it is not simply on: off, taken out, not finished)
from: src/a.py, src/web/*, src/b.py#sign
link: Other feature = why they are connected
- Function: What it does. Command: name. Button: Name.
```
- `from:` is the proof. Signs are named after `Command:`, `Option:`, `Skill:`, `Name:`, `Button:`, `Page:`; "Commands: a, b" works too.
- `link:` reads as a sentence: "Timers" + "wakes the chat". Link every feature that uses, feeds, starts or guards another.
- Words: sentences up to 12 words, everyday words; explain a technical word in three words.
- Leave nothing out to make it look tidy. Limits and broken things belong on the map.

## One engine, three uses
| Use | Command | Data |
|---|---|---|
| Audit | `build.py INV.json MAP.md OUT.html FACTS.json` | the map above |
| Status | `build.py status DATA.json OUT.html FACTS.json` | skill pstatus; its `status.py` does it all in one go |
| Plan | `build.py plan DATA.json OUT.html FACTS.json` | below |

Each writes `OUT.html` (the page) and `OUT-chat.html` (small, for show_widget). Wrong data is refused by name. So is a page on which one found thing (step 2) is neither shown nor left out with a reason.

**Plan data** (skill planmode). Every step needs all its keys; an empty list = none:
```
{"name": "", "about": "", "goal": {"words": "the owner's words", "meaning": ""},
 "goals": [{"name": "", "does": "", "done": "", "steps": [
   {"name": "", "does": "", "files": [], "interfaces": [], "data": [], "fails": [], "test": "", "done": "", "open": [], "chosen": []}]}]}
```
`fails` = what can go wrong and what happens then. `open` = open points. `chosen` = choices made for the owner. Names up to 60 letters, texts up to 300.
On every map, status and plan one comment line is always in sight: click a box, write, "Send to chat" (or Enter). All comments go as one text, each as an attached quote with the name of its box; a plan also has "I approve this plan". In the file they are copied instead, so show a plan with show_widget and `page: C:/full/path/OUT-chat.html`.

Files: `scan.py`, `collect.py` (everything known; `test_collect.py` plants one thing in every place), `build.py` (checks, data shapes, page; with bun installed the chat text is a third shorter), `map.html` (the only source of look and code), `test_page.py` (run after any change, about 4 minutes).

## The look
Calm neumorphic: one soft grey, one quiet accent, lots of space. "Too close", "too colourful" and crossing lines were refused.
A tree from the middle outwards: every branch has its own band, so strands cannot cross; `test_page.py` measures it on the drawn curves. Solid strand = belongs to, dashed = works with.
A click opens one branch and never zooms closer than normal size.
The mouse wheel zooms; at the smallest and biggest size it moves the page again.
Lower half: short. In status and plan one group is open, the others wait behind their button. No scroll bar ever, texts side by side on wide views. In the page the details stand below the map.
