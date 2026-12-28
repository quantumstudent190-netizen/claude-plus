# A site that plays like a film

For a site that shows or sells something: scrolling plays a film the visitor can touch, a mix of 2D and 3D. A page for quick facts, a form or a tool stays a normal page. Tried on a real product page with ten scenes in December 2026.

1. **Order.** A header on top (name, 3 or 4 links, the main button). Then the film. After it a normal page part (facts, install, questions) and a footer. The first screen says what it is, for whom, and has the main button; the last scene leads to it again.
2. **The film.** One stage stays (sticky). Scrolling moves the story by ONE number; the picture is drawn from that number, the time and what the visitor did. Scrolling is never taken away, going back plays back, links and the Tab key bring their scene.
3. **Flat, then deep.** Each scene begins as a flat drawing and gets real depth: light, shadow and depth come in together while the camera swings.
4. **One cast** plays all scenes: what was a floor becomes a tower, a stack, a screen. Nothing pops in, nothing leaves without becoming something.
5. **One idea for each scene, and the thing itself shows it.** It answers: a button with a plain name, a tap on the thing, a drag, and one sentence that says what happened. Nothing that waits for a yes opens by itself.
6. **Movement.** Springs for what answers, eased for travel, never linear: leave fast, arrive slowly; things one after the other, 40 to 80 ms apart; what rushes past grows long. Sound off until the visitor wants it.
7. **Words and things never share a place.** On a phone the words stand above, and the things get exactly the room that is left (measured, not guessed). Words are gone while a scene changes.
8. **The other way in.** No 3D card, motion switched off, no script or too little room: the same words as a normal page with still pictures. It is tested like the film.
9. **Few colours, one letter family, true words.** What was measured says where and how often; an example is called an example.

## Proof
A test by code at about ten sizes: words on words, a thing under words, every button and tap, keyboard, the other way in, time for one picture. Then one sheet of pictures and one fresh critic.

## Faults that were found, and their cures
| Fault | Cure |
|---|---|
| Things lay under the words on small screens | measure the room for things from the words, for each scene |
| A scene's words could not be pressed | a layer that is off for the mouse is switched on again by name (`pointer-events: auto`) |
| A flat floor looked like steps from the front | depth itself shrinks to nearly nothing in the flat state |
| Black things looked like holes | a little light on dark edges and tops |
| The test said "too slow" on a busy PC | tests wait for the state, not for a time; at most four pages at a time |
| Scrolling opened the door without the visitor's yes | only a yes opens it |
| A long jump rushed through every scene | jump close to the place, then glide |
| The page was made small in the middle of the film | the film's handlers stop; the normal page keeps its words and the last answers |
| After the film the header was gone | it stays, with a solid ground |

**Scrolling always moves the picture** (the person, on a page whose movement came in blocks: "everything should be continuous, no static points"). No scene has a stretch where it only stands: the eye goes on around the things at one speed, words drift along, and the change to the next scene begins while this one is still there. The film is short: about one screen height of scrolling for each scene. Proof: a program holds time still, steps through the scrolling and names every place where the picture does not change. A first version had 172 still places of 475.
