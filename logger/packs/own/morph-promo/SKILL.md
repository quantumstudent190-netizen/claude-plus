---
name: morph-promo
description: Fast product promo video (15-25 s) where one glyph morphs like a rope between a sign per feature, every feature shown with its real output, springy motion, and original music composed to the cut. Use for "promo video", "launch video", "showcase all features", "/morph-promo". Chains existing skills; adds nothing they already do.
---
# Morph promo

Lazy by design: reuse, don't rebuild.
- **Story, laws, delivery:** `/brag --full` (hook first, real UI/output, no SaaS words, readable holds, poster as frame 0).
- **Render engine:** `/hyperframes` + `hyperframes-cli` (`check` is the gate; `snapshot` before render).
- **Music:** `/composing-with-pytheory` (pip install pytheory). Never a downloaded famous song.

## Pipeline
1. **Ground every claim.** Run each feature for real and copy its exact words (verdicts, file names, counts).
   An invented number or message is a bug.
2. **One showcase per feature, 2-5 s each**, plus a 3 s hook and a 2.7 s outro. Elements may appear or leave only
   at a seam between showcases, never in the middle of one.
3. **One glyph carries the film.** Draw one SVG sign per feature, each a **single continuous stroke** (retrace
   lines instead of `M` jumps), with an orange node (`<circle>`) riding along. The logo's own mark is the first and the
   last sign.
4. **Rope seam** (MorphSVGPlugin, free in GSAP 3.13+): the sign pulls taut into one straight line (`power3.in`,
   45% of the seam), then springs into the next sign (`elastic.out(1, 0.7)`). The glyph swells on the way out, then
   settles. Its travel uses `slow(0.5, 0.6, false)` (EasePack): fast in, slow through the middle, fast out.
5. **Easing by role:** arrivals `back.out(1.7)` with a 40 px slide + blur 8 -> 0; exits short `power3.in` blur-out;
   the node `elastic.out(1.1, 0.45)`; a changed value rolls like a slot (`yPercent`, `power3.inOut`); the outro
   lines `elastic.out(1, 0.75)`. Never pulse, float or breathe.
6. **Music** first: its tempo sets the beat and the bar of the film (at 150 BPM: 0.4 s and 1.6 s), so seams land on bars: a cool, fast song with drums + bass + arp + pad from the first bar
   (sidechained). Every sign that moves or changes has its own sound, and the song dips a little under it; camera and
   signs take turns (film-recipe, sections 3 and 7), `ring_out`, export WAV, peak about -1 dB. Add it as `<audio id="music" data-fade-out="1.5">`.
7. **Gate:** `check` passes with no errors, then snapshot every seam (`--range a,b --frames 6`) and look at it.
   Text >= 28 px, last line held >= 2.2 s.
8. **Deliver:** render; bake the best frame (the payoff, not frame 1) as frame 0 with ffmpeg; put the video on the site
   with `controls muted autoplay loop`; deploy; commit and push.

Finished? Things to look at are not done before a fresh critic has compared the picture with the person's own words: skill `visual-critic`.
