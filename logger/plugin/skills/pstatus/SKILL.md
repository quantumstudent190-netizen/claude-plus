---
name: pstatus
description: Full status report of the current project's final goal, as one interactive explorable widget inline in chat (show_widget; never artifacts), written so a non-programmer understands it at a glance. Use for "/pstatus", "status report", "how far are we", "project status", "evaluate the plan".
---

# /pstatus

The reader may not be a programmer. Show the project's FINAL goal and everything about it in one interactive inline widget
that a person understands in seconds, with lots of visuals and very few words.

## Gather first (one command, real numbers only)
- Logger: `python ~/.claude-plus/logger/logger.py goals`, `python ~/.claude-plus/logger/logger.py states final`, `python ~/.claude-plus/logger/logger.py states plan` (holds PROJECT/category = project size), `python ~/.claude-plus/logger/logger.py states todo`,
  `python ~/.claude-plus/logger/logger.py states fact`, `python ~/.claude-plus/logger/logger.py states schedule`, `python ~/.claude-plus/logger/logger.py states account`.
- Jobs: `python ~/.claude-plus/jobs/jobs.py ls --all`.
- CI and git: `gh run list` for the main workflows, `git branch -r`, `git worktree list`.
- Project memory index (MEMORY.md) and results from this conversation.

Use only real numbers. A guess gets `~`. An unchecked item gets `?`. Never round an unverified item up to done.

## The done rule (never bend it)
A project is done only when EVERY part of the final goal is done AND perfect by its own definition of perfect.
Never write "done when a report lists...": a report is never the finish line. Show "Not done" until every part is perfect.

## Easy-to-read rules (from dashboard and cognitive-load research)
1. **Answer first, top left.** The first thing on screen answers "Are we done?" in one word (Yes / Not yet), with one big
   number (% to perfect) and one short sentence why.
2. **Fewer things at once.** Show at most 5 to 7 items per view. Everything else waits behind a "More" click.
3. **Pictures before words.** Every item has an icon (Tabler outline), a coloured status chip AND a status word
   (never colour alone), and a picture of its progress (ring, bar, or step dots).
4. **Plain words.** Sentences of at most 12 words. No technical words; when one is needed, explain it in 3 words.
   Use a metaphor when it helps (for example "like a spell-checker for loops").
5. **Same layout every time.** Same order of sections, same place for buttons, same colours for the same meaning:
   green = perfect, blue = working on it, amber = waiting on someone, red = broken, grey = not started.
6. **Round numbers.** 51%, not 50.6%. Times as "about 30 min".
7. **Context next to every number.** Say what it is compared to ("51% of the way to perfect").
8. **Show what to do next.** Each card ends with one button for its next step.

## Draw it: fill in data, never draw by hand
The look is ready: pink and wine, and a
rope of three threads that is twisted as far as the project is done. The engine draws all 12 sections, both themes, buttons and motion.
1. Call visualize read_me once per session, silently.
2. Read `widget.html` in this folder (11 KB) and send it with show_widget. Change ONE thing: put your data in place of `DATA`.
   If `link.html` has a real address in it (not the word ADDRESS), send that short piece instead: same look, 50 times fewer letters.
3. In data write `<\/` for `</`. Never change the style, the script or the order.

Data (shape: `example.json`; read it once). States: `p` perfect, `w` working, `o` waiting, `b` broken, `n` not started, anything else = not checked.
| Key | What |
|---|---|
| `name`, `answer` {pct, why, size, pace} | section 1. `pct` as "51", "~40" or "?" |
| `goal` {words, meaning} | 2. The owner's words, verbatim |
| `faces` [{n, icon, s, pct, d, perfect, proved, left, waits}] | 3. One per feature; `icon` is a Tabler outline name |
| `plan` {frozen, goals [{n, s, todos [{n, s, d, done, waits}]}]} | 4. Every goal, every step |
| `problems` [{n, why}], `jobs` / `checks` / `repo` [{n, s, d, t}] | 5 to 8 |
| `accounts` {use [{n, p, reset}], money, you} | 9 |
| `risks` ["..."], `next` [{n, d, ask}] | 10, 11. `ask` is what the button sends |
**Leave a key out = the report says "Not checked". An empty list `[]` = checked, none.** Never send `[]` for something you did not look at.
"Yes, done" appears by itself, only when all parts and steps are `p`, the number is 100 and `problems` is an empty list.

To change the look: `report.src.css` / `report.src.js`, then `python build.py`, then `python test.py` must say ALL OK.
Text around the report stays short.

## How much goes in
- **EXTREMELY EXHAUSTIVE**: every
  section and item below is in it, with its numbers, proof, what is left, what it waits on and what comes next. Size comes from
  more things to explore, never from longer text: at most 2 short sentences together, then a picture, chip or number.
  This wins over rule 2 below 7 items: group items instead of dropping them.

## Sections (always this order; each one is a card that opens for detail)
1. **The answer:** Are we done? Yes / Not yet. One big % to perfect, one sentence, a ring.
   Next to it, always: the **project size** from `states plan PROJECT/category` (small, medium, large or enormous; the keeper sets it)
   and the PACE line (gain or loss, which helpers fit now). Missing = say "size not set yet".
2. **The final goal:** the owner's words (verbatim), the meaning in one sentence, and the done rule above.
3. **The faces of the goal:** one card per feature, each with: its name in plain words, a one-line picture of what
   it does, its % to perfect, a status chip, and a "What perfect means" line (the measurable definition, in plain
   words), plus "What is proved", "What is left" and "What it waits on".
4. **The plan:** the freeze state (from `states plan`), every goal, and every todo as a step with its status chip, what
   it does in plain words, what finishes it, and what it waits on. Each todo has "Keep" and "Change" buttons; "Change"
   sends the request to the keeper, never edits the plan here.
5. **Problems right now:** broken things (red) and why, in one sentence each.
6. **Work running:** every job as a row with state chip, goal, start time; buttons filter by state.
7. **Checks and robots:** CI workflows and schedules, last run and result.
8. **Repo:** branches, what is pushed, what is backed up.
9. **People, money, accounts:** account usage with reset times, money spent (zero if none), what waits on the owner.
10. **Risks:** what could block the project, one plain sentence each.
11. **Next steps:** 3 to 5 steps, each with a button (`sendPrompt`).
12. **Your verdict:** "I like it, proceed" and "Keeper, update it" buttons.

## Rules
- Draw only with the visualize show_widget tool, inline in chat. Never claude-artifacts.
- Show every open goal and every todo, even when there are many (behind "More" if past 7 in a card).
- Never fill in a number that is not real.
- Extensive means all: read the project's memory folder first; every product, service, promise and outside wait in it gets a row.
