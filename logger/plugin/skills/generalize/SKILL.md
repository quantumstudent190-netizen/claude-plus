---
name: generalize
description: Find every place a project reaches an advanced level for only one case (one language, one file type, one platform, one input shape) and widen that reach to every case it can apply to. Use at the start of every project or big task (after /laziness and /ponytail), and for "generalize", "make it work for everything", "/generalize".
---

# Generalize: let every strong idea reach everything it can

A project often builds something excellent for one case and leaves the neighbours behind: a perfect reader for
one language while the others use a weaker route, a careful check in one writer but not the others, a test for
64-bit but not 32-bit. Generalizing finds those and makes the strong version the only version.

## Quick form
1. For which cases does it work now? 2. Which neighbours are left out: other input, size, system, language, person? 3. Which **one rule** covers them all, instead of another special case?
One line back: was, now, and what is proved impossible. A rule that has to guess is no rule: refuse that case by name.

## 0. Least chance of wrong or missing

Pick the route where a mistake or a gap is hardest to make, then make whatever is left impossible to miss:
- **Take it from the source of truth, never retype it.** Copy meanings, lists and rules mechanically from what
  already holds them (the compiler, the spec, the build file, the real tool's output). A hand copy drifts
  (2026-12-18: z3 said "shift by 32 = 0", LLVM says poison: a hand-modelled meaning made a wrong rewrite;
  llama.cpp's 64 flash-attention switches were generated from its own CMake loop, not typed).
- **Closed lists get a completeness check:** every hand-made list has an automatic test that names any item it lacks.
- **Two independent ways agree** before a result counts (a proof plus a second checker, our score plus the
  official one). One way alone is a guess.
- **Test the whole space, not the example:** every edge (0, max, empty, the width, negative, both platforms),
  every kind (all 64 combinations, not the 5 seen), the bad cases too (false alarms, not only catches).
- **Not proved impossible = possible: cover it**. Never leave a case uncovered; a gap is
  only allowed once it is PROVED impossible, and then it is refused by name with the proof. While it is being built,
  it still says so plainly: never a quiet guess.
- **Fewest moving parts:** one existing piece beats a chain; every extra link is one more place to break.
- **Read the result, never assume it:** a job that ends silent, a 0 count, a missing file is a failure until shown otherwise.

## 1. Map the strengths

Read the README, the entry points and the main folders. For every feature, write one line:
`<feature> — reaches <level> for <which cases> — the other cases: <what they get instead>`.

Ask of each one:
- **Which cases does it cover, and which could it?** Same kind of input, other formats, other platforms, other
  sizes (32/64-bit, small/huge), other outputs.
- **Is the strong part tied to its case by accident?** A hard-coded name, extension, register, path, a list of
  values where a rule would do, a special `if` for one case.
- **Is there a closed list behind it?** (a published instruction set, a standard library's list of functions,
  a file format's fields). Then coverage can be complete and checked automatically.

## 2. Pick the rule behind each special case

For each gap, find the one rule that makes the special case unnecessary: a table instead of an if-chain, a
description read from the source of truth instead of hand-written entries, one shared helper instead of copies.
Prefer rules that come from finished, published sources (laziness): a standard's list, a compiler's own data, an
official header, a format's spec.

## 3. Widen, then prove it

- Move the strong version into the shared place; make every case use it. Delete the weaker copies.
- For every newly covered case, add one test that runs a real example of it and compares with the original or
  official tool. A widened feature without a test for the new cases is not done.
- Where a case truly cannot be covered (missing hardware, no published description, legal limits), say so in one
  line in the README's limits, with the reason, and make the program stop with a clear message there instead of
  a wrong answer.

## 4. Output

A short list, most leverage first: `<feature>: was <cases> → now <cases>; rule used; test added`. Then the cases
still not covered, each with its reason.
