# How Claude+ gets better, and why this way

The task: Claude Code gets better by itself over time, cheaply. Both halves count: the setup around it (hooks, rules, scripts)
and how Claude does its own work. No second copies of Claude that try things against each other.

## What others do (abstracts read, full texts searched for the key parts, 2026-12-24)

| Work | Idea | Taken over | Left out, and why |
|---|---|---|---|
| [Harness²](https://arxiv.org/abs/2610.14224), Google Cloud AI Research and others, October 2026 | For each task it proposes two changed setups, runs both on the same task, compares them with the first run and builds the next setup from what helped. Lessons go into a library for later tasks | Decide by what was seen in a run, not by opinion. Keeping today's setup is an allowed answer. Lessons are kept and shown before the next try | The extra runs. The paper names them as its own limit: every step needs more executions and more editor sessions, so more cost |
| [Meta-Harness](https://arxiv.org/abs/2603.28052), March 2026 | A search over the code around the model. The proposer may read the code, scores and full records of all earlier tries | Read the full records, not a summary: the collector reads the chat files themselves | The search over many candidates |
| [Do Agent Optimizers Compound?](https://arxiv.org/abs/2607.14004), July 2026 | Improves an agent, then again on new tasks. In its test, gains only added up when a check against getting worse was part of the loop | The check is part of the loop: no proof on past cases, no improvement. What does not help is put back | Its own method and test set |

These are the authors' own results; we did not repeat them.

## What Claude+ does instead

Your recorded chats are already thousands of runs that were paid for. Claude+ measures those instead of making new ones.

| Step | How | Claude usage |
|---|---|---|
| Collect | `improve.py collect` reads what is new in the chat files. Same kind of command, same fault, same file read again = one line, with what it cost | none |
| Rank | `improve.py top`: the most expensive repeats of the week first | none |
| Try | One at a time, in the cheapest form that works: leave it out, a check, a script, a rule, a skill, a cheaper helper. Cost before and a copy of the files are kept | Claude writes it |
| Prove | `improve.py keep ID "COMMAND"`: the command must succeed on past cases | as little as the proof needs |
| Judge | `improve.py review`: 30% cheaper or more stays. No change after 1,500 steps is put back by itself | none |
| Learn | The lesson is noted; `improve.py next` shows it before the next try | none |

Rules marked PERMANENT are never touched, and `improve.py undo ID` takes one change out again. Later edits in the same file stay;
where the two cannot be told apart, nothing is touched and it says so.

## Setup and way of working

- **Setup:** what tools, hooks and rules cost, and the faults they cause (`improve.py`).
- **How Claude works:** the same command typed again and again, the same file read again, the same fault made again (`improve.py`);
  the same step repeated, guards that refused, and what the person said, for Claude to check for complaints and repeats (`issues.py`, by chat).

## Known gaps

- Cost is estimated from the length of texts, not read from the bill.
- One change at a time is compared before and after. If the kind of work changes in between, the number moves too.
- `issues.py` gives no cost, so what it finds (repeated wishes, refused steps) is not in the ranking.
- It sees cost and faults. Whether a result was good is not measured.
- On the PC it was made on, two changes were on trial on 2026-12-24, after about 3,000 steps each: a reminder before a guard
  refuses cut that fault from 21.4 to 3.5 a step; shortening long tool answers brought no gain in this count (905.7 to 961.5).
