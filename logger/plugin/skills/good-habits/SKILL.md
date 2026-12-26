---
name: good-habits
description: All the small habits in one place - tidy up your own test chats and helpers, clean up files, keep lists and notes true, take examples as examples, and get a little better after every job. Use with every job, at its end, and each time the person throws in a small wish about how you work ("remember to", "always", "from now on", "small habit").
---

# Good habits

Small things, always. The person's own list is `~/.claude/claude-plus/habits.md`: it is printed below this one, and it wins. No update ever touches it.

## While you work
- An example shows the idea. Do not build around it, do not take it as the whole order.
- Read before you change. Files of other people and other chats stay as they are.
- Every task the person gives goes onto the task list as soon as it comes in, before you do it. Only goals wait for the keeper.
- Timers and standing times (once or every day) stay as they are and are kept, until the person says otherwise in plain words. After a change of chat, account or program: look whether they are still there, else set them again.
- Tests and work by hand: `helper`, the smallest model. `worker` only for real work, `advisor` for a hard decision (skill `tools`).
- Before you do it by hand: is there a tool for it? A new tool: one line into `~/.claude/claude-plus/tools.md`.
- The task list is true at every moment. New facts and decisions go into the notebook at once.
- A slow command: split it, or run it in the background. Never the same check twice for the same thing.
- Say plainly what failed and what was not checked.

## When a job ends
- **Archive every chat you started**, tests too, as soon as you have read its result. Stop helpers that are done. The person's list of chats shows only what is theirs or still at work.
- Delete your own finished files, trial code, copies and spy lines. Never what is not yours.
- **Everything up to date:** after every change, in any project, check all that tells how it works: guides, texts, help, change list, skills, memory, rules, notebook, site. Search for the old words. Once more, all of it, before the final report.

## Get better, a little each time
1. `python ~/.claude-plus/improve/issues.py round` lists what went wrong or was done again and again in this chat since the last time. Exact counts, no opinion.
2. Take the **one** that cost most. Find its cause. No list, or nothing worth it: say "nothing" and go on.
3. Cure it in the cheapest form: leave it out, one line in `habits.md`, a small script, a skill for work that comes back, a repaired tool. One at a time, never a rule marked PERMANENT.
   A whole kind of job took many rounds: skill `normalize` makes a recipe of it.
4. Prove it on the case that went wrong. No better: take it out again.
5. Note it: `python ~/.claude-plus/improve/issues.py learned "what went wrong => what you changed => how to take it back"`. The next list shows whether it came back.

## A new small wish
The person says how they like it: write it word for word, with the date, into `habits.md`, in the same minute. Not sure whether it is a habit: write it down, one too many is better than one missing. A way of working with several steps gets its own skill; a big rule goes where the big rules are.
