---
name: one-piece
description: The simplest and most efficient way for any work - one solid piece instead of many parts patched together. For finding a fault, repairing, planning, code, 3D models, texts, data and checks, with examples of each. Use before you plan, build or repair anything, when something needs a second repair, and for "simplify", "efficient", "overengineered", "too complex", "is this needed", "is this worth it", "patches", "why does it keep breaking".
---

# One piece

**Think of a car chassis.** Cast in one piece, it has no joint that can break. Welded from fifty parts, every weld can crack, and each repair adds one more.
Good work is one piece: few joints, one rule, right by construction. The best piece is the one you do not need.

## Quick form
1. **What is it for?** One sentence, seen by a person. No sentence: leave it out.
2. **Is the answer there already?** A log, the history, a finished tool, the original. Read before you guess, reuse before you make.
3. **What is the one rule that covers every case?** Many special cases mean the rule is not found yet.
4. **Can it be wrong?** Look for one real input that breaks it. Found one: no exception for it. Build that piece again so that this fault, and its relatives, cannot happen.
5. **What is the dumbest thing that would do?** A question, a short reminder that comes back, a list, a file, one number. Take that. Then take out one part, one step, one option more: still does all of it, it stays out.

One line back: what the one piece is, and what you left out.

## Examples

| Work | Patched together | One piece |
|---|---|---|
| **Finding a fault** | Guess, change something, look, guess again | Read the log and the history: when did it last work, what changed since? Play exactly that back. The first step that differs is the cause |
| It worked yesterday | Search the whole program | Halve the changes since yesterday, test, halve again (`git bisect`): 1000 changes are 10 tests |
| It fails only sometimes | Wait a bit longer, try again | Two things race for one place. Give each its own place, or let one go after the other |
| **Repairing code** | One more `if` for the case that failed | Rewrite the part that fails with a way that has no such case: safer, better, faster. The old fault becomes a test |
| Lost messages in one shared file | Lock, wait, check, repair | Every message is a file of its own, taken by one reader. Nothing is shared, so nothing gets lost |
| Files damaged by a crash | Find and mend damaged files | Write beside it, push it onto the disk, then rename. Nobody ever meets a half file |
| Text breaks with odd letters | Replace the letters that made trouble | One alphabet (UTF-8) at every door in and out |
| **A plan** | Ten steps, and a plan B for each | One line from start to end. Each step takes what the step before it gives. A step that only repairs another one: change that other one |
| Many parts that talk to each other | A part between every two | One place that holds the truth, all others read it |
| **A 3D model** | Fifty bodies pushed into each other, gaps hidden | The chassis is the model: one closed body, shapes pulled out of it. Loose parts only where the real thing has a joint: wheel, door, lid |
| Repeating shapes | Copy and change each by hand | One shape, one rule for place, size and turn |
| **A text, a page** | A sentence for every question that came | Order it by what the reader does first. One idea stands in one place, the rest points there |
| **Data, a table** | The same number typed in three places | One source, the others are made from it by a program |
| **A check** | A list of bad words that grows each week | Let only the good form in. Or ask the one who knows |
| **A slow program** | Faster code for work that is not needed | Measure, then leave out the biggest piece of work |
| **Daily work** | Five questions, five small commands | One command that does all of it; what does not depend on each other runs side by side |

## Rules
- **Exact for anything you throw at it, or something simpler takes its place.** When it fails, look down (simpler) before you look up (cleverer).
- **A second repair in the same place is the last warning:** stop, write down its rules, build that piece again from them.
- **A joint must earn its place.** Two parts only where they really move apart: other owner, other speed, other lifetime.
- **Efficient = work left out**, not work done in a hurry. First fewer steps, then smaller, then side by side, then faster.
- **One big piece that nobody understands is no chassis.** One piece means one rule, not one heap.
- **Changing over costs too.** What works and is not in the way stays as it is.

## Smells
| You see | Take instead |
|---|---|
| Matching words to guess a meaning | Ask the one who knows, or let it be |
| A model that judges another model | A short reminder and an honest yes or no |
| A check that needs exceptions | A smaller check without exceptions, or none |
| An option that has always had one value | That value |
| Two parts that do almost the same | One |
| Something for later | Nothing, until later comes |
| Code that watches code that watches code | The one part that acts |
| A long rule that nobody follows | One line, shown at the right time |

## Is it worth it?
Name three things: who uses it and how often, what it costs (lines, seconds, tokens, faults), what is lost without it. Not used, or the loss is small: remove it, or put the useful bit into its neighbour. Say what you removed.

## Never simplify away
Protection of data, money, secrets and people; tests of what stays; what the person asked for.
