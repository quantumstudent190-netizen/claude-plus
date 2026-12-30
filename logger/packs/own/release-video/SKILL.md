---
name: release-video
description: The film a release gets - launch, release, promo, product film, teaser, with original music. Decides which film, which facts, the idea, the tool, the music and the checks. Use first for any film about a product, before film-recipe, morph-promo or brag.
---

# Release video

All rules for making a film stand in ONE place: skill `film-recipe`. This one says which film, which facts, where it goes, and keeps the log.

## 1. Which of the two
- **Release video**: only what is new. For the media.
- **Feature video**: everything the product can do. Stands on the site; brought up to date when a feature came or went.

Two separate lists of facts. Run each feature and copy its real words and numbers: no fact, no claim.

## 2. Story in words first
1. One viewer, one real task, one thing to remember tomorrow. Write three storylines that are three different films; take the one a stranger would follow.
2. **The product itself does the work on screen**: its real words, screens and results, rebuilt sharp and big. An object may carry the idea, never replace the product.
3. Shot list with seconds: hook 0 to 3, trouble, the proof, the big moment, name and link held at least 2.2 s. 12 to 15 different pictures in 30 s; the subject fills 60 to 85 % of the picture.
4. `film-series`: what stays from the last film and what is new. A fresh critic reads the shot list before anything is built, and checks every word against the facts before the long render.

## 3. Pick the maker
| The film is | Use |
|---|---|
| Motion graphics: shapes that move and change, flat and deep, the usual case | `film-recipe` (method, kit, checks, notes) |
| The product at work: screens, words, results | `hyperframes`; 3D only where it explains or carries a moment |
| Every feature shown, 15 to 25 s | `morph-promo` |
| Fast and funny, from the site or the app | `brag` |

Then `epic-edit` for the shape: long build, breath, one moment, long hold.

## 4. Music
`film-music` picks it from the story and checks the fit, `make-music` makes it (3 ideas, 2 seeds each). Always original, never a known song. Simply a cool, fast song: the film moves at its tempo, never a slow one. The song dips quickly and a little under each sound (film-recipe, section 7). Cuts on beats, the drop on the biggest picture, each click and landing with its own small sound. About -14 LUFS, true peak under -1 dB. Mark the song as made by AI where the channel asks for it.

## 5. Look and measure
`visual-critic`: made with film-recipe, one review; any other film round after round. Render small first. Then length and fps (`ffprobe`), no black or frozen parts (`ffmpeg -vf blackdetect,freezedetect`), words at least 50 px of 1920 (reading time: film-recipe, section 6). Say openly when the sound was measured and not heard.

## 6. Hand over
A draft of the big moment (6 to 10 s) comes before the full render. 1920x1080 at 60 fps for site and YouTube, 1080x1920 for phones, a first picture, the words of the post. **Publishing waits for the person's yes**, unless an approved plan already holds it. Each post once; open it afterwards and see that the film plays. Keep the sources, delete the renders.

## 7. Log
One line per film in the project: product, version, date, what told it, song with its seed, what the person said.
