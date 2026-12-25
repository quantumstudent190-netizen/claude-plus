---
name: robustness
description: Make a plan or code extremely robust - it never gives a wrong answer silently, never hangs, never loses data, and every failure is named, tested and visible. Use at the start of every project or big task (after /laziness, /ponytail, /generalize), before shipping, and for "robust", "harden", "make it never break", "/robustness".
---

# Robustness: wrong is worse than refused

A robust program has only three outcomes: the right answer, a clear refusal with the reason, or a clear error with
what to do. Never a quiet wrong answer, a hang, or lost data. Apply each rule to every piece of the plan or code.

## Quick form
1. What can go wrong: wrong input, twice at once, stopped half way, no net, full disk? 2. For each: right answer, clear refusal, or clear error. Never a quiet wrong one. 3. Is it right **by construction**, from its rules, or was it patched until the tests passed? Patched = build that piece again.
One line back: the worst case and what happens then.

## The rules

1. **100 or 0.** Each input kind is fully supported or refused with a message. No half-support. Keep the list of
   supported kinds in one place, and make the program check it before starting.
2. **Fail loud, early, at the edge.** Check every input where it enters (files, user text, network, other tools'
   output). Reject it with the exact reason; never guess a fix.
3. **Always finish.** Every loop, wait, retry, child process and network call has a limit (count, size or time)
   and a named result when the limit is hit. A count of steps beats a clock: same answer on every machine.
4. **Isolate what can crash.** Run risky parts (third-party tools, solvers, parsers of untrusted files) in a child
   process; a crash there becomes a named error, and the parent keeps going.
5. **No data loss.** Write to a temp file, then rename. Never overwrite the input. Keep backups before deletes.
6. **One truth per fact.** Lists, versions and tables come from one generated source; copies drift.
7. **Self-checks for every answer that claims certainty.** A claim of "proved" or "always" carries its evidence
   (a witness, a proof, a hash) and the program re-checks the evidence before printing.
8. **Pinned and verified dependencies.** Exact versions; downloads checked against the publisher's sha256.
9. **Observable.** Every run can show what it did as a diagram or trace (`--trace`/`--graph`): each step, its
   input, its output, its time or step count. A failure points at the step that failed.
10. **Tests that try to break it.** For each part: a normal case, edge values (empty, zero, -1, max, huge, unicode,
    missing file), a deliberately wrong input, and a regression file where every past bug is kept forever.
    Fuzz anything that parses.
11. **Same input, same output.** No randomness or clocks in results; sort anything printed.
12. **Degrade, don't die.** If an optional part fails (cache, network, add-on), carry on without it and say so.

## Output

For a plan: a table `piece -> how it can break -> which rule covers it -> its test`. For code: the fixes made, then
any risk still open with its reason. Anything that cannot be made robust is stated in the README's limits.
