---
name: laziness
description: Lazy planning before building. Before writing a plan or any code for a project or big task, find who already solved each piece (compilers, standards, official builds, old code in git history) and plan to reuse it instead of hand-making it. Use at the start of every project, for "plan this", "how should we build X", "laziness", "/laziness", or when a design keeps leaving gaps.
---

# Laziness: plan by finding what already exists

Ponytail makes the code small. Laziness makes the plan small: the best piece of work is the one somebody else
already finished, tested and published. Run this before planning; then run ponytail on the code.

## Quick form
1. Who had to solve this **completely** for their own thing to work? Use theirs. 2. Is it already here: this project, its history, the system, an installed tool? 3. Can a program copy the list or table from its source? Never type it.
One line back: what you reuse, what little is left to make.

## The one question, asked of every piece of the plan

**"Who already had to solve this, completely, to make their own thing work?"**

Whoever had to solve it fully (to ship a compiler, a runtime, an operating system, a standard) has a complete,
tested answer. A hand-made copy always leaves gaps. Go find theirs.

## Simplest first: one piece beats a chain

Before planning any chain of tools, ask: **"Is there ONE existing format or tool that already covers every case?"**
Pick the plan with the fewest pieces, even if each piece is bigger. Every extra link in a chain is one more place
to break. Only split into several pieces when no single one exists, and say why.

## Never hand-write data

Never write definitions, dictionaries, mappings or data tables of any kind by hand. Always extract or generate
them mechanically from the thing that already holds the truth (its source code, its grammar file, its spec, its
own generated files). If no source can be found, stop and say so; don't fill the gap by hand.

## Where finished answers hide (look in this order)

1. **This project's own history.** `git log --all -S<word>`, old branches, removed files. A feature built once and
   deleted is a free restore (example: a toolchain downloader removed two versions ago).
2. **The tools themselves.** A language's compiler and standard library are the full dictionary of what its code
   means; never re-write that as rules. Interpreters accept code on the command line; compilers have flags that
   emit an intermediate form.
3. **A shared middle form.** If many inputs must reach many outputs, find the one format all of them already
   produce (WebAssembly, LLVM IR, JSON, SQL, PDF...). N inputs + M outputs instead of N×M bridges.
4. **Official prebuilt pieces.** Makers often publish exactly the build you need (an interpreter as WebAssembly, a
   runtime pack on a package registry). Search the release pages before building anything.
5. **Published closed lists.** Standards with a fixed list (an instruction set, a system-call list, a file format)
   can be covered completely, and the coverage can be checked automatically.

## Plan shape

- For each piece, write: the finished thing reused, its licence, and how it is fetched (from the publisher, on
  demand, if it may not be shipped).
- The only hand-made parts should be **closed and small**: glue between finished pieces, and lists with a known end.
  Give every hand-made list an automatic check that names any missing item.
- Prefer the route where a missing piece costs tidiness, never correctness (a slower or longer result that is
  still right beats a neat one with holes).
- When a reused piece fails, look for the next finished piece before writing your own (a second compiler, an older
  version, another official build). Say plainly what is left uncovered and why.

## Output

A short plan in plain words: each piece → what already exists that does it → what little is left to make. Add the
licence check and anything that needs the user's decision (size, cost, legal). Then hand over to ponytail for the code.
