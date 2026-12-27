---
name: film-recipe
description: The standard way to make our animated films right in one go with one review - a ready kit (drawing tools, sounds, builder), a check program for the usual faults, and the notes from every critic so far. Use for every new launch, release or feature film drawn in code, before storyboarding, and for "make a video like the last one".
---

# Film recipe

The long way was paid once. This is what came out of it, so that the next film is right in one go with one review.
Made with the skill **normalize**. release-video decides which film, facts and place; this decides how it is made.

## The way (one go)
0. **Series**: skill film-series says what stays, what must be new, and which part goes into the feature film.
1. **Facts**: every sentence the film may say, each with its place on the page, in the README or in the order.
2. **Story on paper**: one storyline, one line per scene: `what goes wrong > who touches what > what is seen afterwards > caption`. Read [NOTES.md](NOTES.md), all "Rule" lines, against it. Cheapest place to repair.
3. **Places on paper**: per scene the camera (middle x, zoom), so the view is x ± 960 / zoom, and world y above 950 - 600 / zoom is kept free for the caption. While the name plate stands it covers x 170 to 1750, y 250 to 720 of the picture: hero and new things come in after it leaves. Write each thing's place down before drawing.
   All of 1 to 3 goes into one file, `SPEC.md`, in the film's folder.
4. **Kit**: once `npm install --prefix ~/.claude-plus/packs/own/film-recipe` (Node 20, ffmpeg and Chrome are needed). `mkdir -p FOLDER; cp -r ~/.claude-plus/packs/own/film-recipe/kit/. FOLDER`; the check stays in the skill, call it by its path. Lengths go into `timeline.json`, drawing into `film.js`, sounds into `score.py`; `node build.mjs` makes `film.html`. Every time counts from its scene's start: `T('scene', beat)`. `film.js` must hold `SKY` (colour of the ground by beat; `say` reads it to choose light or dark letters) and `frame(b)`. Another product's colours: `Object.assign(C, { ... })` at the top of `film.js` (the names stand in `pencils.js`). In `pencils.js` change address, systems and small print of the end card for another product, give your own `line` to `namePlate` and `endCard` (else they say "What it is, in one line") (long names get smaller by themselves). `frame(b)` calls `namePlate(...)` after `front()`; in `score.py` the line `DROP`. Scenes in `film.js` and `score.py` carry the names from `timeline.json`.
   `pencils.js`: `sp` spring, `seg`/`io`/`inn` ways, `track` many targets, `words`, `say` caption, `bubble`, `arrow` (you, Claude), `visitor`, `stamp`, `skill`, `prop` thing from-to, `view` camera.
5. **Check until it is silent**: `node ~/.claude-plus/packs/own/film-recipe/scripts/check.mjs film.html` (under a minute). SHORT, CUT, COVERED, POP and JUMP are cured; SMALL, STILL and SEAM are cured or have a reason.
6. **One look**: `node ~/.claude-plus/packs/own/film-recipe/scripts/stills.mjs film.html PICS 0.5-END:STEP` (END and STEP in beats; END / STEP = about 63), then `python -X utf8 ~/.claude-plus/packs/own/visual-critic/scripts/sheet.py SHEET.jpg PICS/*.png`; 64 pictures on one sheet. Look for what the check cannot see: does the name plate hide the hero, does each change of an object show clearly, does the first second move? Cure it, check again, and draw only the changed places once more (`stills.mjs film.html PICS A-B:STEP`).
7. **Song**: order it at step 2 (film-music, make-music). 120 BPM. `python -X utf8 ~/.claude-plus/packs/own/film-recipe/scripts/fit.py SONG FIT.wav MOMENT_OF_THE_FILM LENGTH` brings any song to exactly 120 BPM, puts its comeback on the big moment, repeats or drops whole bars and lets the last chord ring out; it lists all comebacks, so a second one can land on the end card (move the card by half a second for it). Then `python score.py FIT.wav MIX.wav MOMENT`, and `fit.py finish MIX.wav SOUND.wav` for -14 LUFS.
8. **One review**: one fresh strong critic (visual-critic, section 2) gets the sheet, the code, the facts and NOTES.md. Cure all but SMALL, run the check again.
9. **Render** (`node ~/.claude-plus/packs/own/film-recipe/scripts/render.mjs film.html SOUND.wav FILM.mp4 --n 8`, about 60 pictures in 4 s; draw with the sounds alone while the song is still being made, then `ffmpeg -i FILM -i SOUND -map 0:v -map 1:a -c:v copy`), `sheet.py` numbers of the real film, loudness -14 LUFS.
10. **Give back**: every new fault goes into NOTES.md; one that a program can see goes into check.mjs.

A new KIND of film (other look, 3D, real footage) is not covered: it needs the full search of visual-critic (two clean critics in a row) once, then its notes come here.
More than 3 faults above SMALL in the one review: the recipe has a hole. Cure the film, close the hole, one more review.

