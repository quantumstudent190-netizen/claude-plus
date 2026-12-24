# Evidence

Read 2026-12-23 from the source pages. Strength: **strong** = standard, or several studies agree; **fair** = one good study or a large benchmark; **weak** = old, small, or contested. An old number shows a direction, not today's exact size.

## First look and reading
| Claim | Number | Source | Strength |
|---|---|---|---|
| People judge looks almost at once; simple and familiar wins | effect already at 17 to 50 ms, 119 sites | [Tuch et al. 2012, Google](https://research.google/pubs/the-role-of-visual-complexity-and-prototypicality-regarding-first-impression-of-websites-working-towards-understanding-aesthetic-judgments/) | fair |
| Say the value early | leaving is likeliest in the first 10 s, flat after about 30 s | [NN/g 2011](https://www.nngroup.com/articles/how-long-do-users-stay-on-web-pages/) | fair, old |
| The top gets most attention, the rest is still seen | 57% of viewing time above the fold, 74% in two screens | [NN/g 2018](https://www.nngroup.com/articles/scrolling-and-attention/) | fair |
| People scan headings; clear ones work best | layer-cake pattern | [NN/g 2019](https://www.nngroup.com/articles/text-scanning-patterns-eyetracking/) | fair |
| Short, scannable, factual text is easier to use | +58%, +47%, +27%, all three +124% | [NN/g 1997](https://www.nngroup.com/articles/how-users-read-on-the-web/) | weak: old |
| Beauty hides faults, also in tests | no number | [NN/g 2024](https://www.nngroup.com/articles/aesthetic-usability-effect/) | fair |
| Line length | at most 80 letters is WCAG level AAA, so advice. Studies disagree: faster at long lines, preferred at medium | [W3C 1.4.8](https://www.w3.org/WAI/WCAG22/Understanding/visual-presentation.html), [Dyson 2004](https://gwern.net/doc/design/typography/2004-dyson.pdf) | weak |

## Finding and clicking
| Claim | Number | Source | Strength |
|---|---|---|---|
| Hidden menus are used less | desktop 27% against 48 to 50%; phone 57% against 86%; 179 people | [NN/g 2016](https://www.nngroup.com/articles/hamburger-menus/) | fair |
| Buttons that do not look like buttons cost time | 22% more time, 25% more looks | [NN/g 2017](https://www.nngroup.com/articles/flat-ui-less-attention-cause-uncertainty/) | fair |
| Vague links fail | "Learn more" says nothing alone | [NN/g 2019](https://www.nngroup.com/articles/better-link-labels/) | fair |
| Smallest target | 24 x 24 px or enough space (AA); about 1 cm for a finger | [W3C 2.5.8](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html), [NN/g](https://www.nngroup.com/articles/touch-target-size/) | strong |
| "At most 6 options" (the jam study) | 50 experiments, 5,036 people: average effect about zero, with large differences between cases | [Scheibehenne 2010](https://abcwest.cogs.indiana.edu/pmwiki/pdf/scheibehenne.options.2010.pdf) | **contested**. DESIGN_DIRECTIVE caps choices at about 6: keep it for hard or unfamiliar choices; do not cut a list people know and search |

## Forms and errors
| Claim | Number | Source | Strength |
|---|---|---|---|
| Mark required and optional fields | only optional marked: 32% hit an error | [Baymard 2018](https://baymard.com/blog/required-optional-form-fields) | fair |
| ...but GOV.UK says never use asterisks | they mark only optional, one question per page | [GOV.UK](https://design-system.service.gov.uk/patterns/question-pages/) | differs by kind: long page = mark both in words; one question per page = no marks |
| Check fields while filling, but not too early | 31% of shops do not check at all | [Baymard 2024](https://baymard.com/blog/inline-form-validation) | fair |
| A hint inside the field is not a label | it vanishes and strains memory | [NN/g 2014](https://www.nngroup.com/articles/form-design-placeholders/) | fair |
| Error text: near the cause, plain, what to do, never colour alone | no "invalid", no "an error occurred" | [NN/g 2023](https://www.nngroup.com/articles/error-message-guidelines/), [GOV.UK](https://design-system.service.gov.uk/components/error-message/) | fair |

## Access (WCAG 2.2)
Contrast 4.5:1, large text and controls 3:1. No sideways scroll at 320 px. Focus visible and not covered. Drag has a click alternative. Do not ask twice. Login works with paste and password managers. [What is new in 2.2](https://www.w3.org/WAI/standards-guidelines/wcag/new-in-22/). **Strong.**
Most sites fail: 95.9% of a million home pages have faults a program can find, 83.9% have pale text ([WebAIM 2026](https://webaim.org/projects/million/)). A program finds only part of the faults: a clean run is not proof of access.

## Speed and motion
| Claim | Number | Source | Strength |
|---|---|---|---|
| Feels instant / keeps the thought / loses attention | 0.1 s / 1 s / 10 s | [NN/g 1993](https://www.nngroup.com/articles/response-times-3-important-limits/) | strong |
| Animation length | 100 ms feedback, 200 to 300 ms panels, 500 ms drags | [NN/g 2020](https://www.nngroup.com/articles/animation-duration/) | fair |
| Page quality | main content in 2.5 s, answer in 200 ms, shift under 0.1 | [web.dev](https://web.dev/articles/vitals) | strong |
| Taking over the scroll hurts | control, finding and success all suffer | [NN/g 2023](https://www.nngroup.com/articles/scrolljacking-101/) | fair |

## AI as judge
| Finding | Number | Source |
|---|---|---|
| GPT-4 on screenshots | 80% of its faults were false; it found 14 to 26% of the real ones | [Baymard 2023](https://baymard.com/blog/gpt-ux-audit) |
| GPT-4o against experts | found 21.2% of the experts' faults; 24.3% of its own were false | [Guerino et al.](https://arxiv.org/html/2506.16345v1) |
| GPT-4 with a careful step-by-step method | found 73 and 77%, five experts 57 and 63% | [Synthetic heuristic evaluation](https://arxiv.org/html/2507.02306v1) |
| GPT-4o reading code, run three times | agrees with itself 84% on faults, 56% on how bad | [Catching UX flaws in code](https://arxiv.org/html/2512.04262v1) |
| Made-up users | too positive, too tidy; no stand-in for people | [arXiv 2603.11245](https://arxiv.org/html/2603.11245), [NN/g 2024](https://www.nngroup.com/articles/synthetic-users/) |

They conflict, and all tested older models, not this one. What they share: method matters, false faults are common, "how bad" is shaky. Hence the proof gate in SKILL.md.
Five test people find about 85% of the faults in one round, by a model that assumes each finds 31% ([NN/g 2000](https://www.nngroup.com/articles/why-you-only-need-to-test-with-5-users/)); weak as an exact number, good as "a few people are worth it".

Not read (page refused or missing), so never quote from here: measuringu.com SEQ, Apple design tips, NN/g on AI heuristic evaluation.
