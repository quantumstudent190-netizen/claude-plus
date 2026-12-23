---
name: pstatus
description: Full status report of the current project's final goal, as one interactive explorable widget inline in chat (show_widget; never artifacts), written so a non-programmer understands it at a glance. Use for "/pstatus", "status report", "how far are we", "project status", "evaluate the plan".
---

# /pstatus

The owner is not a programmer. Show the project's FINAL goal and everything about it in one interactive inline widget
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

## Style: explore it, don't read it
Replaces the neumorphic cards. The report is a small playable world where the picture explains the state:
- **A journey map** first (stops on a path, a ship that flies to the tapped stop, a "Fly the trip" button): one stop per
  step or feature, coloured by state, its detail opening under the map.
- **An instrument per number:** a dial with a needle for speed (goal marked), a field of dots for coverage (tap a kind to
  light it up), rings, sliders. Never a plain table where a thing to tap or drag can show it.
- Flat surfaces, theme colours for light and dark, no gradients, glows or emoji. Springs and ease-outs, never linear.
- **EXTREMELY EXHAUSTIVE**: every
  section and item below is in it, with its numbers, proof, what is left, what it waits on and what comes next. Size comes from
  more things to explore, never from longer text: at most 2 short sentences together, then a picture, chip or number.
  This wins over rule 2 below 7 items: group items instead of dropping them.

## Sections (always this order; each one is a card that opens for detail)
1. **The answer:** Are we done? Yes / Not yet. One big % to perfect, one sentence, a ring.
   Next to it, always: the **project size** from `states plan PROJECT/category` (small, medium, large or enormous) and how
   many Haiku helpers it allows (0, 1, 3 or 4; the keeper sets it), plus one Sonnet at a time. Missing = say "size not set yet".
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
- Draw only with the visualize show_widget tool, inline in chat. Never claude-artifacts. Call visualize read_me once
  per session before the first draw, silently.
- Show every open goal and every todo, even when there are many (behind "More" if past 7 in a card).
- Never fill in a number that is not real.
- EXTENSIVE MEANS ALL: before building the widget, read the project's memory folder; every product, service, promise and outside wait in them gets a row. Missing one = report not done.
