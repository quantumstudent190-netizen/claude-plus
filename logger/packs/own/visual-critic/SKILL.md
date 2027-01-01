---
name: visual-critic
description: The perfectness search for everything people look at - films, 3D models, scenes, sites, pages, pictures, animations. Fresh critics compare the picture with the person's own words, round after round, until two in a row find nothing that matters. Use for every visual job after its first version, before saying "done", and for "is it good", "it looks bad", "make it perfect".
---

# Visual critic

A first version made without being seen is nearly always weak. So the search goes on, however many rounds it takes, until only small faults are left and two critics in a row say so. It holds for every visual job.

**The maker never judges. Clean, smooth and without errors is not the same as good.**

## 0. Before version 1
- Write the brief: the person's words copied, who watches, what they must know at the end, what must be true, what is forbidden.
- Name 2 or 3 references whose way of working fits (films, models, pages), and say what makes them strong. Take ways of working, never pictures.
- Check the plan first, in words only: a fresh critic reads the shot list or the design. Cheapest round of all.
- Big work: each part (one scene, one model, the sound) gets its own first round before all is put together.

## 1. One round
1. `python -u ~/.claude-plus/packs/own/visual-critic/scripts/sheet.py OUT.jpg FILM.mp4` makes ONE sheet with times and prints the numbers (still stretches, black, loudness). Models and pages: give it the pictures instead: `sheet.py OUT.jpg a.png b.png ...` (all sides, close, far, in its light).
2. **Pictures per round: one sheet for the maker, one for the critic. Never a second one.** Need a closer look: the next round's sheet shows that part (`--from S --to S`).
3. Start one **fresh** critic (`worker`; the last two rounds `advisor` or another strong model). Never the same one twice.
   Big work: two side by side, each with its own angle named exactly (one for "everything" looks shallow): A = the person's request, story, truth; B = picture, movement, letters. Only B gets the sheet; A works from words, facts and numbers. In some searches one takes only the viewer's place: "you see it for the first time, on a phone, without sound".
   Every new search gets another angle, and always the newest cures, because cures bring new faults. Limits proved impossible are named to it as known.
4. Check each fault yourself, then cure everything graded important, easy or medium. A fault that comes back: plan that piece again.
5. Next round, new critic.

- **Measured against a picture** (from a video of 2026-12): render the model from the picture's side on a plain background, lay both outlines over each other and count the pixels: overlap = both / either, in percent. Paint what is missing red, what is too much blue, and cure the biggest area first. Its maker went 60, 87, 93 percent in three rounds. Only for the shape: colour and material need eyes.

## 2. The critic's orders (copy, fill the < >)
```
You are an independent, harsh critic. You did not make this. Judge what is seen and measured, not what was meant.
THE PERSON'S WORDS (copied): <...>
BRIEF: <who watches, what they must know, what must be true, what is forbidden>
LOOK AT: exactly one image, <sheet path>. NUMBERS: <what sheet.py printed>. Words and code: <paths>, only to check a fact.
STANDARD: <references, and what makes them strong>
Go through every angle: the request sentence by sentence; first look (would a stranger stay?); is it clear without sound what it is and what to do; story; size and place of the subject; empty space; variety of pictures; light, depth, material; colour; letters (size, collisions, time to read); movement and changes of scene; sound numbers; truth; does it look generated.
Each fault, one line: place or time, what is wrong, why it matters for the request, the exact change.
Grade each: IMPORTANT, EASY to see, MEDIUM to see, or SMALL. Report only what you can point at; do not invent faults to fill the list, and do not be kind.
Then say what you looked at and what you could not judge.
End with: NOTHING THAT MATTERS (only SMALL left) or ANOTHER ROUND.
```
From round 2 on add at the end: "After your own list, open <last report> and mark each point CURED, PARTLY or STILL THERE. Look for new damage the cures made." The critic writes its own list first, so the old one does not lead it. The maker's opinion, reasons and hopes never go in.

## 3. When it is finished
**There is a proven recipe for this kind of job** (`film-recipe`, other `*-recipe`): its check program is silent, then ONE fresh critic is enough. More than 3 faults that matter: close the hole in the recipe, one more critic. After every first job of a kind: skill **normalize**.
**No recipe yet:** Two fresh critics in a row say NOTHING THAT MATTERS about **the same version**, each with its list of what it looked at (without the list it does not count). A change in between starts the count again. No limit on rounds. Then the person looks: expect their own list, critics miss things (text over text in a crossfade, a dead band in a screen, music that does not fit).

Keep a table: round, version, worst faults, what changed, numbers. It goes into the report.

## 4. The bar
| What | Wanted |
|---|---|
| First picture | a finished picture, not one letter, not empty |
| Subject | fills 60 to 85 % of the picture in the main scenes; never a small thing in an empty field |
| Variety (film) | 12 to 15 different pictures in 30 s: close, wide, from above, screen, big words |
| The product | the real thing, doing its work, with a result to see |
| Still time (film) | no still stretch over 0.6 s except for reading and the end; at most about 1 s in 30 s |
| Change of scene | carried by an object or a matching movement; never one unrelated slide after another |
| Letters | readable on a phone; nothing over other words, also in the middle of a change |
| 3D | contact shadows, rounded edges, broken-up surface, big soft lights, no toy look, no flat light |
| Sound | what moves is heard; the big moment can be heard over the music |
| Stranger test, without sound | says what it is and what to do next |

Sources: the perfectness search of Claude+ (separate angles, proof for each fault, build anew what was patched), motion-video-kit by echris6 (MIT; critic loop, motion rules from 28 launch films, faults clients found), HyperFrames review guide.
