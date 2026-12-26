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
   | 2 | A program finds it | a check that names words shown too short to read, hidden or cut off |
   | 3 | A line in the notes, read before the work | "the last line must be true in every scene" |
4. **Keep the tools** as a kit that is copied and filled in. No tool twice.
5. **Write `KIND-recipe`** (one project only: into the project's `.claude/skills`): SKILL.md with the way in 10 steps or fewer, NOTES.md with the faults, `kit/`, `scripts/`.
6. **Prove it**: copy the kit into an empty folder, build something small, run the check. Put one known fault in on purpose: the check must find it.
7. Name the recipe in the skills people reach first, so it is found.

## Using it afterwards
- One go: rules read first, check program silent, then **one fresh review**.
- The review finds more than 3 faults that matter: the recipe has a hole. Cure the job, close the hole, one more review.
- Each new fault goes back into the recipe the same day. A rule nobody needed in three jobs goes out.
- A new kind of job is not covered by an old recipe. Say so and go the long way once.
