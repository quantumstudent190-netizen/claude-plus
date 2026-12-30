---
name: make-music
description: Makes original songs with one standard command, free, in full quality - any style (funk, baile funk, phonk, pop, cinematic, sung or instrumental). Use for "make a song", "music for the video", "soundtrack", "beat", "jingle", release videos, promos, and any film or game that needs its own music.
---

# Make music

Songs are made by the free model ACE Music on a free private Kaggle notebook of the user's own account, not on this PC. Needed once: `pip install kaggle`, a free Kaggle account with a confirmed phone number (Kaggle asks for it before it gives graphics cards), `kaggle auth login`, and ffmpeg. `sound.py` (measuring a song) also needs `pip install numpy`.

## The one way
1. Write `songs.json` (examples: `${CLAUDE_SKILL_DIR}/styles.json`).
2. Run in the background: `python -u "${CLAUDE_SKILL_DIR}/music.py" make NAME songs.json`
3. Take `~/Music/claude-plus/NAME/*-final.mp3` (to listen) and `*-final.wav` (for a film). They are cut at the real end and set to about -14 LUFS.

Measured in December 2026: about 2 minutes to start, then 67 to 78 s per song of 60 s, two at a time. Kaggle's own line comes on top. Kaggle gives about 30 free graphics hours a week.

## Write a song
- `description`: style in its own words, then what is heard: real instruments and drum patterns by name (tamborzao, cowbell lead, slap bass), room, how the energy moves, tempo ("130 BPM"), "a complete musical ending". No names of artists.
- `lyrics`: sections in tags with a short note, `[Drop - Slap Bass, Brass, Full Drums]`; sung lines under them. Instrumental: only the tags. Sung: 2 to 3 words for each second, lines of 4 to 8 words, no two styles that fight (claude-music, MIT).
- `duration` in seconds. At least 2 seeds per idea. Nearly right: another seed before another text.
- For a film: load **film-music** first (which music fits, and how to check it). Ask for a cool, fast song with its beat from the first second and one clear lift; the picture takes the song's tempo. The model does not hit exact seconds: measure the drop in the finished song and move the song, not the film.

## Rules
- Small sounds (a message, a click, a landing) need no song maker. In films: skill film-recipe, section 7 (recorded sounds plus air and weight made in code; bare tones from code sound poor). Elsewhere: write them in code, in the key of the song.
- Never a known song.
- Claude cannot hear: length, ending and loudness are measured, taste is the user's.
- Once a song is chosen, delete the others; once its film is posted, delete it too. The recipe (`songs.json` with seeds) stays.
- Songs may be used in videos and ads. The files are marked as AI-made.
- Stuck in Kaggle's line for more than an hour: `music.py online NAME songs.json` (about 3 songs a day; the makers of the model can read the text, so ask the user first).
