---
name: planmode
description: Plan any request that changes something, small, medium or big, so completely that writing it is the only work left. Every question answered, every outside fact proved, every failure thought of, then one plan page to approve. Use for "/planmode", "plan this", a new project, a feature, a fix, and whenever the door asks.
---

# /planmode

**The plan is finished when nothing is left to find out.** Then only a slip of the pen can still go wrong.
Building something by error and fix means the plan was not finished: stop, plan that piece again, build it again.

## How much
| Size | What you do |
|---|---|
| Small: one place, easy to undo | Steps 1 to 4 in your head, say the plan in one or two lines, build, check |
| Medium: some files, one part | All steps, short. Plan page if there is a real choice |
| Big: a project, many parts, money, data or safety | All steps in full, plan page, keeper |

A new project starts only when the owner said so.

## 1. The best result
Say in one sentence what the person gets when it is perfect. Then what else they may have meant. An example they gave shows the idea; it is not the whole order.
**They asked for perfect:** the plan begins with the list of every weak point (known limits, notes with "not checked", untried, unmeasured, what a helper can break). Each one gets a step: cured with proof, or proved impossible with the proof. Nobody comes back with "not perfect yet": that is the next step, not a report.

## 2. Everything it must do
First everything that is already known: `python ~/.claude-plus/plugin/skills/owner-audit/collect.py PROJECT FACTS.json --name NAME` lists it from 23 places (files, git, notes, goals, chats, the person's words, memory, jobs, robots ...). Medium and big: read goals, steps, words, memory, rules and standing (`collect.py show FACTS.json PLACE`), search the rest for each part you will touch. An old wish, promise, limit or failed try that touches the plan stands in the plan.
List every use, input, output, edge (empty, zero, huge, strange letters, twice at once, no net, stopped half way), system, person and text. One line each, no "and so on". Then four questions:
- **Who solved this already?** (laziness; a skill `KIND-recipe` for this kind of job: follow it) **What is the least that does all of it?** (ponytail, one-piece)
- **Which cases does it leave out?** (generalize) **How can it fail, and what happens then?** (robustness)

## 3. Ways
At least two ways, one of them the simplest that could work. An unsafe way is no way: change it until it is safe. Take the safest one that does all of it. Hard decision: a second mind (the agent `advisor`, or another strong model), and say in one line what it added.

**Right by construction** (the heart of the plan). Ask of each piece: can it be built so that the fault cannot happen at all?
- One rule that covers every case, made from the source of truth by a program. A list or function written by hand, where one case can be missed, is no plan: find the rule, or a check that names every missing case.
- A new idea, a new structure or a finished part before a small tweak. When only tweaks come to mind, go back to step 1: what would it look like if it were built today from nothing?
- For each piece one line: **why it cannot go wrong** (the rule, the proof, the run that showed it). No such line = not planned yet.

## 4. No open assumption
Write down everything you believe about the world outside your own code: how a program answers, a limit, a format, a price, a right, a version. Each one gets a proof **now**: run it in the scratch folder (running is free before the plan stands), or read its document or source. What only the person can know becomes a question. **Ready = the list is empty.**

## 5. Questions
Ask only what changes the plan and has no clear best answer: best option first, all in one go. The person is away: take the best option, mark it "chosen for you", go on. Money, publishing that is not part of an approved plan, deleting and passwords always wait.

## 6. The build sheet
Goals are small: one thing a person would notice. Many small ones beat a few big ones. For each goal and each step:
- **files** with what changes in each; **interfaces**: names, what goes in, what comes out
- **data**: shape and one real example; **failure cases** and what happens then
- **test**: what proves it for any input; **done when**: something you can measure; **needs**: which step comes first

Every check in it is exact for any input, or something simpler takes its place.
Read the sheet once as a stranger: could they write it without one question? No = back to step 4.

## 7. The plan page
Medium and big: write the build sheet as `NAME-plan.json` (shape: skill owner-audit, "Plan data") and run
the command `planpage NAME-plan.json` (tool `command`). It refuses by name what is missing, a known thing too; all of it stands below the plan.
Fill every field with all the detail there is: real paths, names, numbers, examples. The page folds long lists by itself.
It tells you how to show the page in the chat. No show_widget here: send the file `NAME-plan.html`.
They click through it and tell you in the chat what should change; ask for their yes with AskUserQuestion. Change the plan, show it again, until they approve it. They said "do it alone": go on, and leave the page for them.

## 8. Goals
After the yes the keeper writes the goals and steps: small, in order, one is current, and it picks the skills for each step. Load those of the current step before you build it. Every later wish goes through the keeper too. The next goal starts when the keeper has checked and closed the current one, its skills included. Then build. Their yes to the plan is the yes to every step in it, a release too: never ask again at the end, do it and tell. Only money, passwords, codes, sign-ins and deleting what is theirs wait for them. Only a new wish of the person changes the plan (through the keeper), never your own change of mind. Something turns out otherwise while you build: do not tweak around it. Stop, prove what is true, plan that piece again, let the keeper change its steps, then go on.

## 9. After the build
Second check (skill second-check), clean up, status report.
