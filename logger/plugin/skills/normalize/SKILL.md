---
name: normalize
description: Turns a job that was done the long way once into a standard way, so the next one is right in one go with one review. Collects every fault and its cure, turns faults into check programs, keeps the ready tools, and writes them as a small side skill for that kind of job. Use after any long job with several rounds of repair, when the same kind of job comes a second time, and for "normalize this", "make it one shot", "don't do all this process every time".
---

# Normalize

**Pay the long way once. Then the way itself is the product.**

## Before a job: is there a recipe?
Look for a side skill for this kind of job (`*-recipe`, or the project's own skills). There is one: follow it, one review at the end. There is none and the job will come again: do it the long way, and keep the notes from the first minute.

## While doing it the long way
Write each fault down the moment it is found: `what was wrong | what cured it | who found it`. Also every order that had to be repeated, and every value that took tries.

## Then make the side skill
1. **Collect** from the real record, not from memory: critics' reports, the table of rounds, commits, the person's words.
2. **Sort out** what belongs to this one job. What is left are the rules for its kind.
3. **For each fault take the strongest cure that works**, in this order:
   | | Cure | Example |
   |---|---|---|
   | 1 | It cannot happen any more | a film: every time counts from the start of its scene, so picture and sound never drift |
   | 2 | A program finds it | overlap.mjs of film-recipe: things that cover words, cut through each other or leave the picture |
   | 3 | A line in the notes, read before the work | "the last line must be true in every scene" |
   Until the recipe exists the list stands in one file next to the work (for films a file named ROUNDS).
4. **Keep the tools** as a kit that is copied and filled in. No tool twice.
5. **Write `KIND-recipe`** (into the user's own skills folder; for one project only: into the project's `.claude/skills`): SKILL.md with the way in about 10 steps, NOTES.md with the faults, `kit/`, `scripts/`.
6. **Prove it**: copy the kit into an empty folder, build something small, run the check. Give each test one planted fault and one good case: it must find the first and stay silent on the second.
7. Name the recipe in the skills people reach first, so it is found.

## Using it afterwards
- One go: rules read first, check program silent, then **one fresh review**.
- The review finds more than 3 faults that matter: the recipe has a hole. Cure the job, close the hole, one more review.
- Each new fault goes back into the recipe the same day. A rule nobody needed in three jobs goes out.
- A new kind of job is not covered by an old recipe. Say so and go the long way once.

Example: skill `film-recipe` (when it is installed): its `kit/overlap.test.sh` shows a check with one planted fault of each kind.

## Weak points of this way, and what holds them
| Weak point | What holds it |
|---|---|
| The check is silent although something is wrong (it cannot see it) | The one review stays; what it finds becomes a test or a rule the same day |
| The check itself has a hole | Each test gets one planted fault and one good case; both must come out right |
| Notes grow until nobody reads them | A rule nobody needed in three jobs goes out; what a program can find leaves the notes |
| The recipe fits an old kind of job only | The recipe says which kind it is for; another kind goes the long way once |
| The kit gets old while the jobs move on | The next job is built from the kit itself, and better parts go back into it |
| "One review" is believed too early | More than 3 faults that matter: close the hole, one more review |
| Taste: no program and no critic knows what this person likes | The person's words go into the notes, word for word; only the person can judge |
| No faults at all in a first try can never be promised | Nothing: a new job always holds something new, so the review stays |
