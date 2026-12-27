# Notes: every fault critics found, and its cure
From the first films made this way. "Found by" names what finds it: a check of the kit (`overlap.mjs`, `still.mjs`, `cues.mjs`), a look at the sheet, the table of the plan, or "Rule" = keep it in mind when you write. Add a line for each new fault, with its film.

## Story
| Fault | Cure | Found by |
|---|---|---|
| A list of features in disguise | ONE story; each scene causes the next; the start comes back changed at the end (You slept, so did Claude / You slept, Claude did not) | Rule |
| Nobody learns what the product is | Name and what it is ("Free add-on for ...", "Free app") large, within 8 s, at least 2 s long; again at the end with the address | Rule |
| The last line is not true in the picture (Claude slept in two scenes) | Read the last line, then look at every scene for its opposite | Rule |
| A promise bigger than the fact ("restart of the PC", "really tested", "always") | Each caption gets its sentence on the page or in the README; no sentence, no caption | Rule |
| The result is told before it is seen | Order of the peak: it happens, a beat of rest, then the words | Rule |
| A joke without a last line; "remembers" without having been told | Plant it early, let it pay off late | Rule |
| One word for two things ("programs" are stopped, then "the program" stops them) | Read all captions in a row, each word means one thing; the one who acts is the product's name | Rule |
| A saying with a dark second meaning ("ends it all") | Read each caption as an English native would; ask the critic for it by name | Rule |
| The picture says the opposite of the caption ("its programs stop", but the oven beside it runs) | In each scene only the thing the words speak of moves or stops | Rule |
| "It" in a caption points at the last thing the viewer saw (the cake), not at the product | Name the product instead of "it" | Rule |
| A caption or a word that only works because of a scene that is not in this film any more ("tries again?") | After every cut or glue read all captions in a row from the start, as if you had never seen the rest | Rule |
| An inside name without danger or gain ("The door asks") | First line: the trouble everybody knows; second line: what the product does about it | Rule |
| A refusal, a problem or a cure is only written | It is touched: the door is tried and shakes | Rule |
| Foreign words ("reais", a tool's name) | An everyday word, or the name with what it is ("free computers. On Kaggle ...") | Rule |

## Picture
| Fault | Cure | Found by |
|---|---|---|
| One small wide picture for a minute | Camera close (1.5 to 1.9 times) on each action, wide only between scenes and at the end | Rule |
| Things cut by the edge (half a price, half a bubble) | No thing may lie across the edge of the picture at any time | overlap.mjs |
| A thing of the story changes size, place or goes missing between two scenes (a cake) | It stands where it was left, the same size, until somebody takes it, and the taking is seen | Rule |
| Caption and a sign in the scene touch | The sign's upper left corner, worked out through the camera, stays 60 px away from the last word | Rule |
| Letters fill their box to the edge | Box = letters + one letter on each side | Rule |
| Someone or something appears, goes or jumps in one frame, also at the seam of two scenes | It walks, a shutter closes over it, or it fades 0.3 beat; the new scene starts with the old one's exact size | look |
| Empty places, everything the same size | Main thing 60 to 85 % of the width | Rule |

## Words
| Fault | Cure | Found by |
|---|---|---|
| Too short to read | 0.5 s + 0.3 s a word, counted from the moment the line is whole | the table |
| A label for half a second | Leave it out | the table |
| Badge read into the headline ("Not New loaded yet") | Badges never on the line of a sentence | Rule |
| The same thing said twice in one picture | One of them goes | Rule |
| Letters too small on a phone | 50 px or more of 1920; small print 58 or more | look |

## Movement and sound
| Fault | Cure | Found by |
|---|---|---|
| Still for too long, above all in the first 3 s | Something happens by beat 1; everything breathes a little | still.mjs |
| Bare cut between two scenes | An object of the old scene grows into the new one, or the camera travels | Rule |
| The last click comes when the film is over | The end card is complete 3 s before the end; its scene is at least 12 beats long | Rule |

## Shapes, flat and deep
| Fault | Cure | Found by |
|---|---|---|
| Feels dead: one thing moves, lands, waits, the next begins | three layers, next move starts before the last ends; letters hop; camera never stands | still.mjs, the table |
| Poor sounds: bare tones from code | recorded body + moving air + low push + one room | Rule |
| Few transitions, only one way of looking | 6 or more kinds, flat and deep in turns | the table |
| A thing behind the shadow wall is gone, with no error | the wall never writes depth (`depthWrite: false`) | look |
| A round thing becomes a square with round corners while it bounces | give the corner far more than half the size, `solid` cuts it | look |
| Things lie over or cut through each other in a scene of several parts | edge to edge; one stack with air between, turned as one piece | overlap.mjs |
| A wave or line goes over the edge of its sheet | its largest size is smaller than the sheet | overlap.mjs |
| A sign stays big while the disc under it shrinks | it gets the disc's own size (`scale`) | look |
| Cards of a stack half cover the signs on them | the signs go before the stack closes | look |
| Two lines on one card run into each other while leaving | the lower one leaves first | overlap.mjs |
| First picture is one empty colour | the opening has already begun at time 0 | look |
| A dark empty moment after flying through a thing | the next words start while the thing still passes | look |
| Words whole for 0.3 to 0.6 s although they need 1.4 | reading time stands in the table; the line moves aside and stays; fewer letters' delay | the table |
| The product acts before anybody knows its name | name and what it is the first time it acts | Rule |
| "Them" has no clear meaning, because the rings became other loaders | the same thing keeps its look through every change | Rule |
| 177 of 289 sounds were ticks of letters | one soft sound a word | cues.mjs |
| Three same stops at the same distance | uneven distances, the next begins inside the last | Rule |
| "Nothing left running" says more than is true (whole PC) | "All 3 stopped" | Rule |
