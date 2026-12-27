---
name: film-series
description: Keeps our films one series - the same hero and a few fixed things in every film, a completely new world around them that shows what changed, and one feature film glued together from the release films. Use before the story of every release or feature film, and for "make it a series", "same character", "next episode", "update the feature film".
---

# Film series

Each film keeps its main character and a few fixed things, in a completely different world that reflects what changed. The feature film is all release films, glued together well.

`release-video` says which film and which facts, **this says what stays and what is new**, film-recipe says how it is made.

## What stays, in every film
| Fixed | How |
|---|---|
| Hero | one figure, for example the pink arrow with eyes (`arrow(..., { claude: 1 })`). Works hard, is proud too early, learns it |
| You | the white arrow without eyes. Gives the order at the start, gets the result at the end |
| Helpers | small arrows in orange |
| Look | colours `C`, the three letters, flat strong grounds, springs, 120 BPM |
| Name plate | drops in once, version large, what it is in one line |
| End card | name, one line, address, systems, same places |
| Shape | trouble everybody knows > name plate > the same work with the new version > the first trouble comes back and is solved |
| One wink | a small thing of the last film stands somewhere in the new one |

Every product keeps these rows: hero, you, look (its own colours), name plate and end card with its own line, shape; helpers, version and wink only if it has them; a chapter only when it gets a feature film.
Each product has its own hero, chosen once and written into the table "Worlds used" of its own project folder.

## What must be new, every time
World, place, objects, order of colours, way of the camera, song, the joke. **The world is the change:** ask "what does this version do, and in which place does everybody know that trouble?"
Two films may not share a world, a main object or a camera way. Look into the list first.

## The part for the feature film
Each release film has one **chapter**: the 10 to 16 seconds with trouble, cure and result of its main new thing. Plan it on paper as one piece:
1. It works alone: nobody needs to have seen the rest.
2. **The hero is in the picture at the first and the last beat of the chapter**, and the ground line is y 950. That is all the glue needs: at the seam both worlds slide by, and one hero walks from his place in the old world to his place in the new one.
3. All times count from the scene's start (`T('scene', beat)`), so the chapter can move.
4. No name plate, no version number, no order from outside inside the chapter.
5. In `SPEC.md` one line: `CHAPTER: scenes A to B`.

## The feature film
**Glue** (`glue/`, copied to a folder beside the films' folders): `chapters.json` names film, first and last beat (scene + beat) of every part: `[{"film": "FOLDER", "from": ["scene", 0], "to": ["scene", 8], "swap": [["find", "put in"]]}]`; `node build.mjs` joins the finished `film.html` files, each untouched in a room of its own; `python score.py SONG OUT DROP` takes the sounds from each film's own score. At the seam (1.6 beats) captions step back, one hero walks across. Then `~/.claude-plus/packs/own/film-recipe/scripts/check.mjs` on the result, as with any film. When two captions in a row now say the same thing, change the one in the base film. `swap` changes a word or a colour of a part for this film only: a joke that was set up in the release film needs its plain words here, the sky of the chapter becomes the sky of the scenes around it, and the hero never fades out near a seam (he must be whole in every frame there). A clock of the base film runs on over everything.
Hook, name plate, then the chapters in the order that makes one story (one day, one job), then all worlds seen once more together, end card. At most about 90 s: when it gets longer, the weakest chapter goes, or several become a quick row of 3 s each.
What the product did before the series stands in a base film. A new chapter replaces the scene about the same thing. After each release: put the chapter in, check, one review.

## Worlds used
Keep a table in the project: film, world, main object, camera, chapter. Read it before you choose the next world.
