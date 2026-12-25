---
name: anti-overengineering
description: Finds and removes what is more complicated than its job - guessing checks, rules on top of rules, options nobody uses, big models for small questions. Use before building a check, a system or a feature, when something needs a third fix, and for "simplify", "overengineered", "too complex", "is this worth it".
---

# Anti-overengineering

**A thing is either exact for anything you throw at it, or something simpler takes its place.** When it fails, look down (simpler) before you look up (cleverer).

## Quick form
1. **What is it for?** One sentence, seen by a person. No sentence: remove it.
2. **Can it be wrong?** Find one real input that breaks it. Found one: do not patch it, replace it.
3. **What is the dumbest thing that would do?** A question, a short reminder that comes back, a list, a file, one number. Take that.

## Smells
| You see | Take instead |
|---|---|
| Matching words to guess a meaning | Ask the one who knows, or let it be |
| A model that judges another model | A short reminder and an honest yes or no |
| A check that needs exceptions | A smaller check without exceptions, or none |
| Third fix in the same place | Build that piece again from its rules |
| An option that has always had one value | That value |
| Two parts that do almost the same | One |
| Something for later | Nothing, until later comes |
| Code that watches code that watches code | The one part that acts |
| A long rule that nobody follows | One line, shown at the right time |

## Is it worth it?
Name three things: who uses it and how often, what it costs (lines, seconds, tokens, faults), what is lost without it. Not used, or the loss is small: remove it, or put the useful bit into its neighbour. Say what you removed.

## Never simplify away
Protection of data, money, secrets and people; tests of what stays; what the person asked for.
