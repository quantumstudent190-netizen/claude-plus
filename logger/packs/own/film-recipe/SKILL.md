---
name: film-recipe
description: The one method for a short motion graphics film - launch, release, feature, promo, teaser, sample - with all rules in one place (story, motion, transitions, 2D that turns into 3D, sound, words, checks) and a ready kit. Use for every new film or motion graphics piece, before any storyboard, and for "make a video", "motion graphics", "launch film", "film like the last one".
---

# The film method

Which film, which facts, where it goes: **release-video**. Which song: **film-music**. Every fault critics found, with its cure: [NOTES.md](NOTES.md).

It makes one look: shapes that move, change into each other and go from flat to deep, with a camera that never stands. Reference for ways of working (learn them, copy nothing): https://showreel.design/launch/

## 0. The fast way: the standard for every film
Where a later section says something else, this one is right.
1. **Remade, never sped up.** 150 beats a minute (0.4 s a beat). A move takes half the beats it used to (0.4 to 1.6) and lands ON a beat; a change of scene takes 1.6 beats; a scene lasts 7 to 10 beats.
2. **Fewer words, not faster words.** One or two short lines a scene. Lines stay side by side; one never takes the place of another. The reading time of section 6 still holds and is measured.
3. **Music only, no sound effects** (section 7 is only for a film that is ordered with sounds). A small push of the camera (1 to 2 %) on chosen beats takes the place of the hits.
4. **Every film its own new song** in a style no earlier film had; the release film and the feature film never share one. Order it longer than the film (65 s for 44 s). Fit it: `python -X utf8 "${CLAUDE_SKILL_DIR}/scripts/mix.py" SONG.flac - FILM.json OUT.wav LAST 0` with FILM.json = `{"spb": 0.4, "seconds": 43.6, "cues": []}` and LAST = 2 beats before the end. A song with another tempo is refused. Measure the finished film: -14 to -16 LUFS, peak under -1 dB, less than 0.7 s of silence at the end; the packing for the web can add 1 dB, so measure after it.
5. **Lengths that were liked**: only the new things 26 s (7 scenes), everything 44 s (12 scenes).
6. **Something moves until the end**: idle movement runs about 1.8 times as fast as in a slow film, the end card gets one last eased move near its end.
7. **The faults two critics found, look for them first**: a main thing or its label nearer than 60 px to the edge; words nearer than 40 px to a thing; labels under 50 px or lying turned away; a first second in which nothing happens; a riddle in place of a plain line ("Three count twice" became "Three are in two packs").
8. **Order that worked**: a try-out of the short film first, the person's yes, then the long one in the same way; check programs, one sheet, one fresh critic for each film, cure, draw.

## 1. Story
1. One thing to remember, in one line. One trouble everybody knows, seen before it is named; the product acts; the same trouble comes back solved.
2. **No characters, no places.** Shapes carry the story: a dot, a field, a block, a card, a ring, a plus. The product's own words and screens are the content.
3. Each thing is caused by the one before: a click, a hit, a roll. Show it first, a beat later the words.
4. Every sentence has its source on the page or in the README. No sentence, no caption. Read all captions in a row: one word for one thing, no second meaning, the product is named, never "it".
5. Name and what it is ("Free add-on for ...") large, and the address. The end is whole 3 s before the last picture.

6. Think of three different story lines on paper, take the one a stranger follows.
7. Screens show made-up data that looks lived in, never real people's.

8. Leave fast, arrive slowly; real motion blur on what rushes past; one take without a cut, one thing becomes the next; 40 to 80 ms between things; few sounds, only for what matters, in the key of the song, never a stock whoosh; one small thing is there the whole film and is named in the last line, so people start again.

## 2. The plan: one table before any code
One row for every 2 to 4 s: `from beat | flat or deep | what becomes what | camera | what else moves | sound`.
The row is right only when:
- the thing of this row **grows out of** the thing of the last one;
- the next movement starts **before** the last one ends (0.3 to 1 beat);
- at least **three layers** move: lead (the shape), support (parts, letters), camera. A fourth, small one (waves, bits, a breath) keeps holds alive;
- flat and deep change at least every 8 s, 4 changes or more in 30 s;
- **every line of words has its reading time in the table** (section 6). Too long: shorter words, or the line moves aside and stays while the next thing already happens.

A fresh critic reads the table before anything is built (cheapest round of all).

## 3. Motion
- **The pace is fast, and the song sets it**: moves start and land on its beats.
- **Camera and things take turns**: a thing moves and changes shape, then the camera moves and changes (angle, lens, distance), then the next thing. Much camera work; neither does all of it alone.
- Every movement is a spring or an ease chosen by its job: arrive = ease out, leave = ease in, travel = S-curve, land = small bounce. Never linear.
- Before a big move a small one the other way (80 to 150 ms). Soft things squash on landing, stretch in flight.
- Letters come one by one (`letters`), each on its own spring; a line that stands gets one hop through its letters (`wave`). It never stands dead.
- Rows and groups start a little apart, never all at the same distance in time and strength.
- One hit on the whole picture at most every 8 s; the others move only their object.
- Speed changes: slow into the thing to read, fast out of it.
- One point leads the eye: the next thing starts where the eye is.

## 4. Changes of scene (take 6 or more different ones in 30 s)
| Change | How in the kit |
|---|---|
| Flat drawing gets depth | `F` to 0 while the camera tips and shapes get thick; light and shadow come by themselves |
| Depth seen from exactly above or in front is a flat board | `F` to 1, camera angles to 0 |
| A colour floods the picture, then it was only the face of a card | shape grows over the edge, ground changes behind it, shape shrinks and turns |
| Fly through a thing | camera goes on through a ring; the next scene stands far behind it |
| Sheets shut, open again as cards that slide into one stack; the stack turns as ONE piece and its back is the next card | `sheets` |
| A card rolls up into a line, a second line crosses it: a sign | `card`, `la`, `lb` |
| New ground opens as a circle from what caused it | `G0` |
| A shape becomes the next (dot, field, block) | one `solid`, new size, corner, thickness |
Opening circles and floods uncover the next scene, never the old one on a new colour. Something must hide or cause each change. No bare cut, no fade to empty: the new thing is there before the old one is gone.

**Things that move together keep their room**: neighbours stand edge to edge, never over each other; a stack has more air between its cards than a card and what stands on it are thick; several things turn around ONE middle, never each around its own.

## 5. Flat and deep (2D and 3D)
One number for the whole film, `flat`: 1 = drawing (no light, no shadow, far lens), 0 = real depth. The camera's lens goes with it, so nothing jumps. In the flat parts use what is flat by nature: rings, loaders, waves, full colour sheets, big letters. In the deep parts use what needs depth: thick letters, blocks that rise, a camera that goes around, things flying past.

## 6. Words
0.5 s + 0.3 s a word, counted from the moment the line is whole. 2 to 5 words a line. 50 px or more of 1920. Nothing over other words, 40 px of air, a letter of room on both sides in a box. English everybody knows. The main thing fills 60 to 85 % of the picture.

## 7. Sound
- **The film names its own sounds**: `cue(beat, name, left-right, loudness)` stands beside the movement in `main.js`. **Only the moments that matter have a sound**: a hit, a click, a tick, a change of scene, one for a whole row of things; about 7 in 10 seconds. Camera moves, typed lines, lines that vanish and small settling are silent. The same kind comes back only after about 5 beats, and each change of scene gets another one. A sound for everything that moves is too much and sounds all the same (a viewer's words, and they were right).
- Each sound has layers: **a recorded body** (`sfx/`, CC0, see `sfx/SOURCE.txt`) + **moving air** (`air`, its pitch follows the movement) + **a low push** for weight. Bare computer tones alone sound poor.
- One shared room (`room`) for all, so they belong together. Left and right follow the picture.
- Repeats take another take and another pitch; a row climbs. Words are silent; only a huge word that lands gets one hit.
- A thing that is gone makes no sound any more.
- Sound tells the story too: what runs hums, and its hum falls when it is stopped.
- A movement's sound starts with it; a hit sits on the frame of the hit (`mid`).
- No long silence outside the end; -14 to -16 LUFS, peak under -1 dB. Say openly: measured, not heard.
- With a song: film-music picks it. **Like in a game, the song dips quickly under every sound and comes straight back**, only while the sound lasts and only a little: the sound is heard, the song never seems to stop.

## 8. Make it
Once: `npm install --prefix "${CLAUDE_SKILL_DIR}"` (Node 20, ffmpeg and Chrome are needed; `score.py` and `fit.py` need Python with numpy and scipy).

1. Facts, story line, table (1 and 2) into `SPEC.md` in the film's folder.
2. `mkdir -p FOLDER; cp -r "${CLAUDE_SKILL_DIR}"/kit/{src,sfx,score.py,letters.css} FOLDER/`. All commands below run inside FOLDER. The kit is a complete 30 s example film about an invented helper: write your scenes in `src/main.js` in its place, keep `F`, `cam`, `eye`, `ground`, `cue`. `src/things.js` has `solid` (ball, pill, card, sheet), `letters`, `words`, `arc`, `wave`, `pointer`, `tick`, `tr` (a value with many springs), `step`, `bump`, `vis`. Every picture comes from the beat alone. `BEATS` and `BPM` stand in `src/core.js`: first the song, then its tempo goes there, and the whole picture follows it (120 is only the example's). The letters are three free fonts (`LETTERS.txt` in the kit).
3. `node "${CLAUDE_SKILL_DIR}/kit/build.mjs"` makes `film.html`. Then one sheet of 64 pictures (numbers are beats):
   `node "${CLAUDE_SKILL_DIR}/scripts/stills.mjs" film.html PICS 0.02-59.8:0.94`, then `python -X utf8 ~/.claude-plus/packs/own/visual-critic/scripts/sheet.py SHEET.jpg PICS/*.png`. Cure, look again.
4. `node "${CLAUDE_SKILL_DIR}/kit/overlap.mjs"` (4 s; `... overlap.mjs" 13 21` = only these seconds): measures every thing 30 times a second and names what CUTS THROUGH another, COVERS WORDS, STICKS OUT of its sheet or LEAVES the PICTURE. Ticks and buttons get `key = true` and count like words. It must say "silent". Something meant so (a field that grows out of a dot) gets a line in `window.MEANT` in `main.js` with its reason and seconds; those are printed too. Give new things a name there. It knows only what `solid`, `letters` and `ring` make; anything drawn another way (the white tick, `picture`) it does not see, and cards that lie behind each other in depth are no fault to it: look at the sheet for those. Run it again after every small nudge: a small repair can make two new faults. Changed the checker itself: `bash "${CLAUDE_SKILL_DIR}/kit/overlap.test.sh"` (one planted fault of each kind, on the example film).
   `node "${CLAUDE_SKILL_DIR}/kit/still.mjs"`: names every stretch where hardly anything moves. It must say none before the end card.
5. `node "${CLAUDE_SKILL_DIR}/kit/cues.mjs"`, then `python -X utf8 score.py score.wav`: a sound without a maker stops it by name; it keeps only the sounds that matter and lists them, so `main.js` may name more. `score.py` belongs to the film: its length (`N`, 30 s; change it with `BEATS`) and its long sounds (hums, a fly-by) are the example's, set them for yours.
6. One fresh critic (visual-critic, section 2) with sheet, table, numbers and [NOTES.md](NOTES.md). Cure all but small things.
7. With a song: `python -X utf8 "${CLAUDE_SKILL_DIR}/scripts/fit.py" SONG@BPM song.wav MOMENT LENGTH` (BPM = the speed you ordered) puts its comeback on the big moment (seconds). The film moves at the song's tempo: `BPM` in `src/core.js` is that number, any fast song will do; more than 5 % beside it is refused. The program believes the number you give and cannot hear a wrong one, so give the speed you really ordered. Lay the sounds over it, then set the loudness:
   `python -X utf8 "${CLAUDE_SKILL_DIR}/scripts/fit.py" mix song.wav score.wav mix.wav` and `python -X utf8 "${CLAUDE_SKILL_DIR}/scripts/fit.py" finish mix.wav sound.wav`. The sounds stand at one and a half times the song (approved by the owner on 2026-12-30). The song dips under each sound by itself (measured with six sounds of the kit: 3 to 5 dB, never more than about 5). Too much or too little by ear: `mix=0.45` in `mix()`: 0.3 (at most 3 dB) to 0.6 (at most 8 dB).
8. Render through jobs.py, about 5 minutes for 30 s: `node "${CLAUDE_SKILL_DIR}/scripts/render.mjs" film.html sound.wav FILM.mp4 --n 16` (without a song: `score.wav`).
   Then `ffmpeg -i FILM.mp4 -vf "blackdetect=d=0.1" -f null -`; letters against their ground at least 4.5 to 1.
9. Send it. Each new fault goes into NOTES.md.

A new KIND of film (another look, real footage) is not covered: it needs the full search of visual-critic (two clean critics in a row) once, then its notes go into NOTES.md.
