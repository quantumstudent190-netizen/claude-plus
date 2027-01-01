---
name: plan-gaps
description: Test a finished big thing once, from real use, then repair everything in one go. Use when something large is built and about to be reported done, or "did we forget anything", "planning left gaps", "test it all".
---

# Plan gaps

A plan says what will be built, seldom everything that was promised. Find the gaps in one pass, not one complaint at a time.

## 1. List the promises
Write one line for each thing said it will do: the person's own words, the plan, texts the user reads, help, README, buttons, menus. Each line gets: how it is tried, and what must be seen.

## 2. Add what plans usually miss
| Moment | Ask |
|---|---|
| First use | nothing set up, no data, no account yet |
| Second use | old files, settings and names already there |
| Twice at once | two windows, two users, a double click |
| Stopped half way | closed, crashed, no net, disk full, then started again |
| Another language | translated words, other letters in names and paths, other date form |
| Someone else's setup | other system, small screen, their own tools and settings in the way |
| Old version | data and settings from before still open; going back works |
| Away person | nobody there to answer a question or press a button |
| Undo and remove | what is left behind afterwards |

## 3. Try all of it before repairing anything
- By code wherever code can tell; by real use (the built thing, started the way the user starts it) where only use can.
- Mark every line: works, fails (with what was seen), or not tried (with why). A line that was only read in the source is not tried.
- Do not repair while testing: a repair moves things under the lines still open, and faults with one cause show only side by side.

## 4. Repair everything in one go
Group the failures by cause, then repair all causes.

## 5. Try again only what failed
The failed lines and what the repair touched. Then report: what works, what is still open, what was not tried.
