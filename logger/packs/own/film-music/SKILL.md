---
name: film-music
description: Chooses and fits music so it matches a film - product reveal, launch, promo, trailer, showcase, demo, animation. Use BEFORE make-music whenever a song goes under pictures, and for "the music doesn't match", "calmer music", "reveal music", "score this video", "soundtrack for". Decides mood, tempo, instruments and structure from the film's story, then checks the fit by numbers.
---

# Music that fits the film

**A good song can be the wrong song.** Choose from the film, never from a list of liked styles.

make-music makes the song. This skill decides which song, and checks it on the picture.

## 1. Read the film first
Write one line for each, from the script and the real scenes:
- **Feeling of the product**, 2 or 3 words (warm, precise, playful). Not the energy of the edit.
- **Matter on screen**: what it is made of and how it moves (soft rope turning slowly; glass; fast screens).
- **The turn**: the one moment everything leads to, and what is wrong just before it.
- **How much there is to read.** Much text = fewer notes and no singing under it; the beat goes on.

**Every video gets a song of its own** in a style no earlier film had. The release film and the feature film of one version never share a song.

**First choice for a film: simply a cool, fast song.** Its beat is the speed of the picture: the film moves on that beat, never a slow song under a film that waits for it. A film made with the kit of film-recipe takes the song's tempo as one number: `BPM` in its `src/core.js`. Music and movement share one speed.

## 2. Pick the family
Starting points, not laws. The user's own words win. Take the fast end of a row; the slow rows only when the person asks for a calm film.

For a film made with the kit of film-recipe any tempo of this table will do: the number of the finished song goes into its `src/core.js`.

| The film is | Sound | Tempo |
|---|---|---|
| Warm, crafted, elegant object | felt piano, strings, harp, round sub bass | 90 to 106 |
| Clever, friendly technology | muted plucks, kalimba, warm analog pads, brushes | 100 to 112 |
| Precise engineering | clean electronic textures, small exact rhythms | 100 to 120 |
| Big, serious moment | cello, low strings, soft horns, felt drum | 80 to 100 |
| Natural, human, wellbeing | acoustic guitar, wood, room air | 80 to 100 |
| Fast, funny, street, sport, games | funk, baile funk, phonk | 118 to 135 |

Not sure: take the faster, cooler one. A song people would play without the film.

## 3. Give the music the shape of the story
Only for a film that tells of a trouble and a turn. Any other film: the song is there from the first second and keeps its drive to the end.

| Part | Picture | Music |
|---|---|---|
| Hook | the normal world | one instrument, a motif of 3 or 4 notes |
| Trouble | something goes wrong | layers leave, notes thin out |
| Breath | just before the turn | a short gap, the beat comes straight back |
| **Reveal** | the product acts | the same motif comes back wide: new instruments, deep warm low end |
| Flow | the features | steady; one new layer per scene |
| End | name and link | motif once more, a real last chord, no fade-out |

- A reveal is **an opening, not a hit**. It works through contrast with the breath, so it can be soft.
- Let the motif come from the film's idea (three threads: three notes that become one chord).
- Worn out, avoid: the huge orchestra crescendo, the club build that lands exactly where everyone expects, trailer booms.

The person wants a calm song: that order alone tends to sound sad, so also ask for a major key, light and relief, and compare the seeds under the picture before choosing.

## 4. Set the numbers
- Length of the film = beats x 60 / BPM. 68 beats: 31 s at 131, 39 s at 104. A calmer song makes the film longer and slower: another reason for the fast one.
- Beat of the reveal x 60 / BPM = second of the reveal. The maker puts the reveal late: at 15 to 18 s in 5 of 6 songs of 42 s, where the film needed it at 9 s. So what counts is the music AFTER the reveal: it must last as long as the film after its reveal, plus 2 s. Order `duration` = 18 + that time (a 39 s film with its reveal at 9 s: 18 + 30 + 2 = 50).
- Reading time grows with it: good for text, dull for empty scenes.

## 5. Order the songs
3 ideas from different families that all fit, 2 seeds each, through **make-music**. In `description`, in this order: style and mood; the beat and what carries it; how it lifts at the big picture; what must NOT be there ("no slow intro"); room and mix; BPM; "A sudden start: no long fade-in. A complete musical ending, no fade-out."

## 6. Check the fit (Claude cannot hear)
1. `python SOUND measure SONG@BPM...` (the BPM you ordered; without it soft songs are read 1.5 times too fast): tempo, where the reveal is, loudness before and after it, how steady the beat is. SOUND = `sound.py` in the folder of the skill make-music. Drop a song whose reveal is not clearly louder than its breath, or whose tempo is far from the order. A low steadiness means the tempo may be misread: say so.
2. Move the song so that its reveal lands on the picture's reveal, not the film to the song.
   Films made with film-recipe: its `scripts/fit.py` instead (puts its comeback on the moment, at exactly the film's tempo); below likeness 0.7 tell the user where the join may be heard.
3. After the render compare every scene change with its beat: within 2 frames.
4. **Always judge on the picture.** Send the user the film, not only the song. Send the other songs beside it.

Say openly: numbers prove timing and loudness, never taste.

## 6b. Rules from clients of launch films (motion-video-kit by echris6, MIT)
- **One piece, never cut**: lay the song so that its own last hit falls on the last scene, and let it play through. Move the picture onto the beats, not the music.
- Offer 3 or more songs **under the same picture**, equally loud: people choose by ear in one go.
- The music fits the person who watches, not "a tech launch". Calm still needs a pulse.
- A disliked sound is replaced by a cleaner one, not removed. Screen sounds: one soft family. Whooshes short, without rumble, only on real changes of scene.
- The big moment must be heard over the music: about 8 to 10 dB more in its own range; small sounds 3 to 4 dB.
- A pause just before the result holds more attention than one more effect.
- The song's pause comes too early or late: order the length of the part BEFORE the comeback too.

## 7. When the user says it does not match
Ask nothing, change the family (section 2) first, the seed last.

Sources: Audio Network, "How To Find Music for a Product Launch Video" (product feeling first, restraint before the reveal, judge on the edit, worn-out patterns); Morphic, "Technology music" (plucks, pulses, warm pads). The tempo ranges and the table in section 2 are our own starting points.
