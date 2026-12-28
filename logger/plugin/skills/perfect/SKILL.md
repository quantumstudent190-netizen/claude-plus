---
name: perfect
description: The search for perfect, on whatever the person names - a project, a page, a text, a film, one function. Fresh helpers look for weak points, everything important is cured, round after round, until only small points are left. Use for "/perfect TARGET", "make it perfect", "search again for weak points", "start the perfect loop again".
---

# Perfect

**The words after the command are the target.** None there: the piece of work that was finished last; say which one it is.
Each `/perfect` begins again at round 1.

## When
- **At the end of a goal, never in the middle**: all its other steps are done, tests are green. What is still being built only brings finds that nobody needs. Only the release may come after it.
- The rounds count for one goal.
- **A new wish while the rounds run** becomes a goal of its own, at the end of the queue (helper `logger-keeper`). Answer it in one line, then go on with the round. It never changes what is being searched. Only when they say "now" or "into this one": build it, then the rounds begin again at 1.

## Before round 1
1. Say in one sentence what the target is for, and who uses it.
2. A goal for it (helper `logger-keeper`), with the person's words copied. It closes only after a clean search.
3. List the weak points you know already: known limits, "not checked", untried. Cure them first; a helper costs more than a look.

## One round
1. Start fresh helpers (`worker`; safety or hard thinking: `advisor`), named exactly **`Round K: ...`**, K = 1, 2, 3 ... One is enough for something small, two halves for a big project. Never one that built or searched it before.
2. Its orders: the person's words, copied; where the target stands; read only, in a copy of its own; try it as the real user would; report only what a real user can meet, with proof; for each point **important** or **small**; at the end one line: "only small points left: yes or no". Name what is known already, so it is not found twice.
3. Judge each point yourself. **Important** = a real user loses work, time or trust, or a promise is not kept. Cure it at the root and make it a test. **Small** = cure it only when that is quick, else drop it. You think it is wrong or does not matter: drop it, that needs no permission.
4. Test everything that the cures touched, once, at the end of the round.

## When to stop
- The helper and you both say that only small points are left: stop. Good enough is the goal, not an empty list.
- **After round 5 a sixth is refused**: good enough, or is something important still turning up? Then the command `rounds more` lets you go on, to round 10 at most. That is the end.
- The cures of one round bring the faults of the next: do not patch on. Build that piece again from its rules (`one-piece`), then one more round.

## At the end
The keeper gets who searched, when, and the small points that are left. Tell the person in a few lines: how many rounds, what was cured, what small points are left. The kind of work comes again: `normalize`.
