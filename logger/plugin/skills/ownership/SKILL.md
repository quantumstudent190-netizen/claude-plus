---
name: ownership
description: Keeps the proof that a work is the person's own, from the first day - who made it and when, what came from others, which licence it has, what may never go public. Use in every project that is built or published (program, site, game, film, song), before a release, and for "is it mine", "patent", "copyright", "somebody copied it".
---

# Ownership

A work belongs to its maker from the moment it is made. What gets lost is the **proof**. So it is collected while the work is done, not when somebody copies it.

## In every project, once at the start
1. **History**: the project is in git from the first file, saved often, pushed to a private place of the person. The dates there are the diary of the making. Never rewrite it.
2. **Name and year**: `LICENSE` and the start page say who made it and since when, with the name the person uses in public. Nothing private.
3. **Licence**: they chose it. None chosen: ask once; until then "all rights reserved".
4. **Parts by others**: every library, font, sound, model and picture stands in one list with maker, licence and address. No licence found = it is not used.

## Before each release
- `git tag` the version, and note the SHA-256 of what goes out beside its date (`sha256sum FILE`). The public release page is a dated witness too.
- Look through the list of others' parts: does each licence allow this use (sold, closed, changed)?
- A trade secret (an engine, a model, a method) stays out of public code, films, posts and help texts. What was public once is no secret any more.
- **An idea that could be patented**: ask before it is shown to anybody. Showing it first can end that right, in most of Europe on the same day.

## They ask "is it mine?"
Say what is certain, what depends on the country, and what only a lawyer can say. Look the law up at its source; never from memory.
| Right | Comes from | Protects |
|---|---|---|
| Copyright | the making itself, no office needed; registering makes proof easier | the code, text, picture, sound as written; not the idea |
| Patent | an office, after a request, with fees every year | how a new technical thing works; it must be new, and it becomes public |
| Trademark | an office | the name and the sign |
| Trade secret | keeping it secret, with proof that one did | what nobody else knows |

What Claude helped with: write down what the person decided, chose and changed. In many countries only what a person made is protected.

## Somebody copied it
Save the proof first (page, date, file, its SHA-256), compare, then show the person. Writing to the other side, a takedown notice, a lawyer: only on their word.
