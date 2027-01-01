---
name: design-proof
description: Usability and proof for any design job - confusing, hard to use, form, sign-up, menu, landing page, app window, pop-up, slides, e-mail, poster, "design check", "is this good". Picks which design skill to use, sets who and which task it serves, then measures the result. Load it first for design work, and again before saying a design is done.
---

# Design proof

The other design skills make a thing look right. This one makes sure a person can use it, and that "it works" is measured, not felt. It adds only what they lack; do not repeat their checks by hand.

The user's own rules (CLAUDE.md) win over every skill. Where evidence disagrees with one of them, follow the rule and tell the user in one line.

## 1. Brief (five lines, before anything is drawn)

- **Who** opens it, and what they already know.
- **Top task**: the one thing most of them came to do. At most two more.
- **Done** looks like: what they see when the task worked.
- **Where**: phone or desk, in a hurry or not, first time or daily.
- **Must be true**: facts, prices and names, each with its source. Missing fact = leave it out and say so, never invent it.

Fill it from the request and the project. Ask only if the top task cannot be known.

## 2. Words and order first

Write the real words as plain text, in reading order, before layout.

1. The first screen answers: what is this, is it for me, what do I do now.
2. The heading and the main button alone must tell the story. Read only those, top to bottom. If it makes no sense, fix the words, not the style.
3. A button or link says what happens: "Send parcel", not "Submit" or "Learn more". The same thing has the same name everywhere.
4. Write the bad moments now: empty, loading, error, no internet, too long, done. An error says what happened and what to do, next to its cause, and keeps what was typed.
5. Cut a third. Then check no fact got lost.

## 3. Pick the tools

One builder per piece. Builders disagree, so mixing them makes mud.

| Work | Build with | Also |
|---|---|---|
| A site that shows or sells something | a film to touch, with header and footer: [references/page-film.md](references/page-film.md) | photoreal-threejs (pack web3d) for the 3D |
| New site or page | hallmark (or frontend-design) | build-threejs-scroll-worlds for a 3D journey |
| Existing screen that looks cheap | unslop | impeccable `polish` |
| App window, tool, dashboard | unslop + impeccable `mode-operate` | dataviz for charts |
| Form, sign-up, checkout | rules in part 4 | impeccable `clarify`, `harden` |
| First use, empty screens | impeccable `onboard` | |
| Motion | animate (one thing), choreograph (a group) | review-animations |
| Slides, document, e-mail | anthropic pptx / docx skills | parts 1, 2, 5 here |
| Poster, banner, store picture | Claude Design canvas | read it at the size it is shown |
| Critique only | impeccable `critique` | part 5 here |

**Ready moving parts** (free, in code; seen in three videos of December 2026, licenses read at their source on 2026-12-27, the last five on 2027-01-01). Look here before you write an effect by hand. Take one or two for a page, never one of each: that is mud too. Every one gets the still version for people who switch motion off, and part 5 measures it.
| Need | Library | License |
|---|---|---|
| Move things in React, springs | Motion (motion.dev) | MIT |
| Scroll scenes, split text | GSAP (gsap.com), all plugins | its own free license: read it before it goes into a site builder |
| Drawn art made by rules | p5.js | LGPL-2.1 |
| 3D in the page | Three.js: skill photoreal-threejs | MIT |
| Finished animated React parts | Magic UI (magicui.design), beUI (`starc007/ui-components`, React Native too) | MIT; beUI also sells a Pro part |
| Screens for AI agents: tool calls, approvals, chat | affectUI (`flohoeller/affectui`), OrbUI (`designeraashish/orbui`) | the free parts MIT, the rest is paid |
| Backgrounds, text effects, galleries | Originkit (originkit.dev) | its plugin is MIT; the code of a part needs a free key: the person makes it |
| Small React parts that react to a hand: charts, sliders, boards, with sounds | Bencho (bencho.dev, `cabralorenzo/bencho`): copy one folder | MIT; not its name, its goat mark and the photos |
| Sliders in the running page to tune motion, colour and distance by hand | DialKit (dialkit.dev, `joshpuckett/dialkit`): only while you build, never in the finished page | MIT |
| A skill for one narrow screen problem | `npx ui-skills list`, then `get NAME` (ui-skills.com, `ibelick/ui-skills`): read it first, it is a text by others | the list is MIT, each skill has its own |
| The style of a known site as a DESIGN.md: colours, letters, distances | styles.refero.design: for direction, never to copy a brand | no licence found: look only |
| Moving backgrounds, chrome, glass, particles | Vanta Supply (vanta.supply) | part free with an account (the person makes it), part paid; licence not found |

Paid only: HorizonX (horizonx.so). Not taken.

## 4. Rules by kind

Numbers and sources: [references/evidence.md](references/evidence.md). Read it when a choice is disputed or a number is quoted.

**Page that sells or explains.** Value clear within the first 10 seconds. The main button is in the first screen and again where doubts end. Look familiar for its kind and be original in one place: plain and familiar pages are liked most at first sight. Show price, limits and who is behind it openly. Every claim can be checked.

**Tool or app window.** Visible navigation on wide screens; hiding it cuts its use by about half. What can be clicked looks clickable. The state is always visible: saved, working, failed. Undo beats "are you sure"; ask only when it cannot be undone. Daily users need speed: keys, defaults, remembered choices.

**Form.** Ask only what is needed now. One column. Label above the field, always visible; the grey hint is never the label. In a long form mark both required and optional. Check a field after the person leaves it, not while they type, and clear the error the moment it is fixed. Never ask twice for the same thing. Allow paste and password managers.

**Phone.** Touch targets 44 px, never under 24. No sideways scroll at 320 px. Nothing works by hover or drag alone.

**Motion and scrolling.** 100 ms for feedback, 200 to 300 ms for a panel, under 500 ms for anything a person waits on; leaving is quicker than arriving. Never take the scroll away: no locked sections, no changed direction. Weight is fine when a press stops it and the other way answers at once.

**Slides, document, e-mail, poster.** One message per slide or poster, said in its title. An e-mail's first line says what is wanted and by when.

**Never:** a hidden cost, a pre-ticked box, a shaming "no" button, false hurry, a fake review, or leaving made harder than joining.

**Taste rules that came back again and again** (makers' opinions, not studies)
- One line shouts, the rest is quiet. Delete until half is empty. You do not need more colours, only one that stands out.
- Colours in threes: two that agree and one that wakes them up (navy, cobalt, red; ink, warm ivory, electric teal; burnt orange, ivory, black). No second colour at hand: turn the hue of the main one by 137.5 degrees for the accent, and take the main one at about 40 % of its strength as the calm third. Then measure the contrast.
- Look at the page for two seconds, then away: what stays? It must be the thing, then the price.
- A button looks lit from above: thin light line on top, darker one below, tight dark shadow, soft wide glow in its own colour; pressed, the light goes and the shadow moves inside. A glow only here, never as decoration.
- Six laws of a clear screen: let the next card peek in; dim what is behind the focus; important things must not look like adverts; fill in what is known already; draw a line between the steps of a flow; show fewer choices first.
- "Make it realistic" or "more professional" says nothing: name the exact word (type scale, grid, light, movement) and the place where it goes.

## 5. Prove it
After the measuring below comes skill **visual-critic**: fresh critics, one sheet per round, until two in a row find nothing that matters.


Do all that apply, in this order.

1. **Measure** (web pages and HTML apps):
   `python -u ${CLAUDE_SKILL_DIR}/scripts/check.py URL_OR_FILE` (needs once: `pip install playwright`, `python -m playwright install chromium`; without them it ends with 2 = not checked)
   It covers contrast, labels, target size, sideways scroll, covered buttons, keyboard, focus, jumps and motion at three sizes. FAIL = fix. CAN'T TELL = look into it by other means (sample the picture behind the words, read the canvas code); it is never a pass. Exit 2 = nothing was checked.
2. **Walk the top task** in the hidden browser, from the first screen, using only what the page says. At each step write: what would this person try, is it visible, does the page show it worked. Then once with the keyboard only, and once with a mistake in it.
3. **Worst case**: break-ui (long names, zero, huge numbers). **Jumps**: fix-layout-shift. **Slop**: `impeccable detect PATH`.
4. **Not a web page**: do the walk on the file's text and structure; size and contrast come from its own values. Say that the script did not cover it.

**A finding counts only with proof**: the element plus a measured value, or the step of the walk that failed. Everything else is a hunch: at most three, called hunches, never fixed unasked. This matters because AI design reviews invent faults (evidence.md, "AI as judge").

Fix, then run the same check again. If the user calls a site finished, report faults and do not change it unasked.

## 6. Report

Short: what was built, what was measured (with numbers), what was fixed, hunches. Always say what is **not** proved: no real person has tried it, no real phone, whether people like it. A walk by Claude is not a user test. When it matters, suggest that the user watches one to five people try the top task without help.
