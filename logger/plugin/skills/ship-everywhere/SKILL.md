---
name: ship-everywhere
description: After any change to a product (new feature, fix, rename, price, limit), put it everywhere it must show: code help texts, README, docs, specs, handbook, website, FAQ, in-app text, store listings, changelog/release notes, memory, and an announcement post on the product's channels. Use at the end of every change (it is part of finishing), and for "update everywhere", "ship it everywhere", "/ship-everywhere".
---

# Ship everywhere

A change is not done when the code works. It is done when every place that describes the product tells the truth
about it, and the people who follow the product hear about it. Stale docs are a quiet wrong answer.

## 1. Find every place (one search, never from memory)

Search the whole project for the words the change touches (old names, the feature's area, numbers it changed) and
for the places a product describes itself. Make the list, then update every item:

- **In the program:** `--help` / usage text, error messages, in-app tiles and labels, settings descriptions.
- **Docs:** README, user guide, handbook / architecture notes, specs, API/CLI references, add-on or plugin docs,
  "honest limits" / "known gaps" sections, legal pages that list features (EULA, terms) only if they name features.
- **Website:** feature lists, "what it reads/does", FAQ, pricing (if it changed), any page built from the docs.
  Rebuild and deploy it, then fetch the live page and check the new text is there.
- **Release:** version numbers (every file that holds one), changelog / release notes, the release itself
  (build, sign, publish) when the project ships builds. Follow the project's own release doc step by step.
- **Listings:** store pages, directories and marketplaces the product is listed on (update the description if the
  change matters there).
- **Memory and project instructions:** the project's CLAUDE.md / memory files when the change alters how to work.

## 2. Say it the same way everywhere

One short plain description of the change, reused in every place (adjusted to length). Same claims, same limits.
Never claim more than the tests showed; say what it does not do yet.

## 3. Tell people

Post the update on the product's own channels (the project's marketing doc lists them and the access, e.g.
a file the project keeps for it): what changed, why it matters to the reader, one real example, the link. Respect each
channel's rules and length. Log every post in that doc. Never cold email.

## 4. Check

- Grep again for the old wording: nothing stale left.
- Live site shows the change; the release (if any) is downloadable and reports the new version.
- Report once: every place updated (file or URL), what was posted where, anything that needs the owner.
