---
name: photoreal-threejs
description: Makes a Three.js or WebGL scene look real on the first try, from a short prompt such as "make a jungle with a cave and a ravine in Three.js". Use for any 3D web scene, landscape, room, building, nature or product set, and when a scene looks like a video game, plastic, flat, fake, copy-pasted or empty, or the user says realistic, photoreal, cinematic or "more realistic".
---

# Photoreal Three.js

A short prompt gives a game-looking scene because "realistic" names no technique. The fix: **pair each graphics technique with one exact place in the scene**, before writing code. Do this yourself; the user's prompt stays short.

Source: Prompting Atlas on Instagram (December 2026), "make a jungle with a cave and a ravine in Three.js", 16 terms, one agent each. The four rows on built parts, slopes, smoke and breaking come from a train film of December 2026, those on the sea and on fluid from a jet ski film; the numbers in them are ours and not yet tried. Naming the first ten terms alone **still looked like a game**. It worked when each term got one specific fix at one place: "Give each keyword a job". Rows marked + come from six more videos (2026-12-24: DhVpJ4YObnr, DhS05cCghUN, DhVKMwOzeMP, DhSCD86tbrs, DhU1G0ayoca, DhSETtNuYYt); three of them teach nearly the same 7 to 12 words, so those are the core. Rows marked # come from DhYORTdzDAp (2026-12-25, a jet flight in twelve words), the wording of the last column is ours, each row tried 2026-12-26 in one tiny scene and measured in code (nobody judged the look); DhYAcN0BPSK (a mountain valley) names ten we already had, DhXzeGTxZJw (a dragon, twelve terms) all but height fog. Rows marked * are the first video's 16 terms; the other rows, the numbers and the code advice are ours.

## 1. Write the place table first
List every surface and object the camera will see. Give each one a row: *place, technique, what must be visible because of it*. No row may say "everywhere" or "more realistic". A place without a row will look like a game.

| Technique | Put it on | What it must show |
|---|---|---|
| Displacement mapping * | cliffs, cave walls, ground, bark near the camera | a broken outline against the sky, not only shading. Needs enough triangles; far away a normal map is enough |
| Procedural texture * | wood, rock, mud, plaster | grain that follows the shape, and two sizes of variation (large stains, small grain) so no tile repeats |
| Alpha mask * | leaves, ferns, grass, nets | cut leaf edges with holes, no square cards. `alphaTest` or alpha hash, not plain transparency |
| Fractal tree * | trunks, branches, roots, the canopy | branches that thin at every fork; at least 5 different trees, never one copied |
| Soft shadows * | across planks, paths, floors | one sun, sharp near the object and softer far away; leaves cast them too |
| Planar reflection * | still water, wet floor, glass | the real scene mirrored, stronger at a low angle, broken by small waves |
| Flow map distortion * | rivers, waterfalls, rapids | water that speeds up in narrow parts and bends around rocks |
| Particle system * | spray, dust, insects, embers | born at a real cause (where water hits rock), different sizes and lifetimes |
| Ambient occlusion * | cracks, corners, under roots and objects | contact darkness, so nothing floats |
| Volumetric lighting * | sun through leaves, a cave mouth, a window | shafts that start at a real opening and stop behind objects |
| Poisson disk sampling * | where plants, stones and litter stand | natural spacing: no grid, no overlaps. Change density by place (more near water) |
| Texture splatting * | where two grounds meet: moss into limestone, sand into grass | a blend with a ragged edge that follows height and wetness, never a straight line |
| Turbulence texture * | waterfalls, smoke, clouds | water broken into separate strands, not one smooth sheet |
| Edge wear * | planks, ropes, stairs, tools, corners | chipped planks, frayed ropes, paler edges where hands and feet touch |
| Global illumination * | light bounced off water, bright ground, coloured walls | a soft moving glow or tint on nearby surfaces, colour in the shadows |
| Instancing with variation | every repeated thing | each copy has its own turn, size, tilt and small colour change |
| Physically based material | everything | measured-like roughness that varies inside one object; metalness 0 or 1 |
| Environment light | the whole scene's fill light | sky colour in the shadows; never a flat ambient light alone |
| Subsurface scattering * | thin leaves, cloth, wax, skin | leaves glow yellow-green when the sun is behind them |
| Normal mapping + | brick joints, cracks in rock, planks | cut joints and cracks that catch the light, on a flat wall far from the edge |
| Roughness map + | paving, metal, paint | half of the same floor wet and shiny, half dry and dull; chrome next to rust. This one map removes most of the "plastic" |
| Fresnel rim light + | boats, spikes, hair, glass | a thin bright line only where the surface turns away from the eye |
| Water caustics + | steps, stones and walls under or beside water | moving light lines. No setting in three.js: own shader, plan extra rounds |
| Refraction + | ponds, glass, bottles | the bottom is visible and bent |
| Translucency + | paper lamps, awnings, flags | the lamp's light comes through the paper |
| Space colonization + | trees with blossom | branches grow toward free space; blossoms are instances on the thin ends |
| Shape grammar + | houses, temples, streets | plain boxes split by rules into floors, posts, roofs, windows |
| Emissive bloom + | neon, fire, lit windows | only the lit thing glows and its light falls on what stands near it |
| Night change + | windows, torches, lanterns | lights come on by themselves when the sun goes down |
| Big soft light + | metal and glass products | a large light surface that the metal can mirror; never one small point |
| Bevel + | every edge of a made object | a thin highlight along each edge; no real edge is perfectly sharp |
| Hydraulic erosion # | mountains, hills, canyons seen from afar | gullies that run downhill and join, fans of loose stone at the foot; no smooth cones. Simulate rain drops on the height map once, before the first picture. Scale heights to 0..1 first (with metres the usual drop settings dug pits kilometres deep) and let each drop leave its load where it ends, or the foot gets almost no fans. Tried: valley cells 0 to 8.5%, foot +4.5 m |
| Geometry clipmaps # | ground that runs to the horizon | fine triangles near the eye, coarser rings far away, no edge of the world and no popping. Bare rings crack and pop: snap each ring to 2 of its cells, shift its hole by 0 or 1 cell to fit the ring inside, and slide its outer vertices onto the next coarser grid (morph). Tried: gap pixels 23291 to 0 (497771 when the hole does not shift), height jump 0.99 to 0.03 m |
| Rayleigh scattering # | far peaks, the sky | far things turn blue with distance, the sky pales toward the horizon. `Sky`/`SkyMesh` colours only the dome, never the peaks: add `FogExp2` in the horizon colour, or fog per colour channel. Tried: blue/red of a grey plate at 3 km 1.0 with Sky alone, 1.6 with FogExp2, 2.5 per channel (red, green, blue 5.8, 13.5, 33.1 x 1e-6 per metre) |
| Image-based light # | metal, paint, glass, a whole jet | the sky around it mirrored on the skin; one environment map for all. Tried: metalness 1, roughness 0 equals the flipped sky within 1.5% on average |
| Wingtip vortices, shock diamonds # | a plane in a hard turn; an afterburner | thin white ribbons that fade behind the wing; bright knots at equal distances in the flame. Tried: ribbon opacity 0.65 to 0.00 along its age; 8 knots, 0.79 to 0.80 m apart |
| Wave function collapse # | streets, rooms, floors made of tiles | tiles that only join where their edges fit; no dead ends that make no sense. Matching edges alone does not stop dead ends: leave dead-end tiles out of the set, then check that all roads connect and redo the map if not. Tried on 20 x 20: 0 wrong edges (random 368), dead ends 112 to 0, one connected road net after 1.7 tries on average (at most 5) |
| Interior mapping # | windows of many houses, by day and by night | a room with depth behind each pane that shifts when you move past; a shader on the flat pane, no real rooms. Tried: at most 0.03% of pixels differ from a real room at 3 angles (flat picture 82 to 95%) |
| Vapor cone # | a jet near the speed of sound, only for a moment | a short white cone around the body, thickest behind the widest place, gone when it slows down. Tried: thickest 0.5 m behind the widest place, 0 pixels at Mach 0.9 and 1.2 |
| Quaternion rotation # | planes, drones, free cameras | a roll and a loop without a jump or a stuck axis; turn with `Quaternion`, never by adding up Euler angles; `lookAt` with a fixed up flips 180 degrees when the nose passes straight up or down. Tried: 720 steps with 0.00 degrees error, Euler sums up to 2.05 off per 1.15 degree step |
| Height fog # | valleys, lakes, foot of a mountain | mist that lies low and thins out upward, hills stand out of it; denser near the ground, not the same everywhere. `Fog`/`FogExp2` know only distance: in WebGLRenderer add own fog code to the material (density falling with height, times slow noise), in WebGPURenderer use `exponentialHeightFogFactor` from `three/tsl`. Tried at 60 m distance: own code 0.77 at 2 m height, 0.27 at 40 m; the node 0.71 and 0.00 |
| Air and lens | distance, final picture | far things paler and bluer, filmic tone mapping, very light grain. Blur and glow last, and little |
| Procedural modelling + | machines, bridges, buildings near the camera | small real parts made by a rule (bolts, rails, beams, seams), so it reads as built, not as smooth toy blocks |
| Slope mask + | snow, moss, dust, sand on ground and roofs | it lies only where the surface is flat enough to hold it (the normal's upward part above about 0.7, a soft edge); steep faces stay bare |
| Ray-marched volume + | smoke, steam, thick cloud near the camera | density read step by step through noise, lit from one side, open torn edges; never a pile of balls or flat pictures |
| Procedural destruction + | the one thing that breaks: bridge, wall, ice | uneven pieces cut before (Voronoi), let go one after the other from where it is hit, with dust at the breaks |
| FFT ocean + | sea and big lakes | many wave lengths added up, so swells roll, cross and never repeat; the horizon stays flat, white tops only on steep waves |
| Fluid simulation + | foam, wake, spray, waterfalls | foam born where water hits something or folds, carried along by the flow, fading in seconds; not a white picture that slides |

## 2. Build in this order
Each step must hold before the next, because later effects hide earlier faults.
1. **Scale and camera.** 1 unit = 1 metre, eye height 1.6, lens 35 to 50 mm (vertical angle about 27 to 38 degrees). Something near, something in the middle, something far.
2. **Big shapes** with broken outlines. **Light:** one sun, environment light, exposure, tone mapping. It must already look right in plain grey.
3. **Materials**, then **placing** (Poisson disk plus instancing), then **water, air and particles**.
4. **Final passes:** ambient occlusion, light shafts, tiny glow, grain, smoothing of edges.
5. **Wear:** moss on the wet side, dirt in corners, fallen leaves under trees, one broken or leaning thing. Nature has causes; every detail needs one.

**The same order in four videos:** surfaces (noise, normal map, roughness map), then shadows and light (ambient occlusion, soft sun shadows, light through thin things), then water and edges (mirror, caustics, rim light), and last fog, glow and ACES or AgX tone mapping. **Add one, look, then add the next.** Never all at once.

**Starting numbers** (read off the screen of DhS05cCghUN; not tried by us, tune by eye): noise in world space at scale 4; roughness 0.7 dry to 0.05 wet of the same stone; rim light = (1 - N.V) to the power 3.2; glow through glass or cloth, power 1.6; fog = exp(-distance x 0.05); bloom only from the part of the colour above 1.0; mirror = the same scene drawn upside down; caustics add light and move with time.

**Product shot (one object):** big soft lights, a bevel on every edge, brush lines and uneven gloss on the surface. These three fix most fake-looking renders, in Blender too.

## 3. Use what three.js already has
Look in the installed version (`node_modules/three/examples/jsm`) before writing a shader; names change between versions. In 0.188:
- WebGPURenderer with `tsl/display`: `GTAONode` (ambient occlusion), `GodraysNode` (light shafts), `SSRNode` (reflections), `SSGINode` (bounced light), `TRAANode` (smooth edges), `DepthOfFieldNode`, `FilmNode`. The old GTAOPass and SSAOPass are gone from `postprocessing`.
- `Reflector`, `Water`, `WaterMesh`, `Water2Mesh` (flowing water), `Sky`/`SkyMesh`, `CSM` (sharp shadows over long distances), `MeshSurfaceSampler`, `SimplexNoise`.
- Scroll-driven page: also load build-threejs-scroll-worlds. Any page: design-proof before "done".

## 4. Stay fast
Instances for anything repeated, 3 detail levels for trees and rocks, shadows only near the camera, textures at most 2048, pixel ratio at most 2. Phones get fewer plants and no light shafts, never a different scene. Aim for 60 frames a second and measure on a quiet PC.

## 5. Prove it: by numbers, then by eyes
Write a small test that reads the scene and a few drawn frames in code:
- every row of the place table names an object that exists, is inside the camera view and uses its technique
- turn each technique off and on: the drawn picture must change at its place, and hardly elsewhere
- copies: no two neighbours with the same turn and size; smallest distance between plants kept
- light: under 1% pure white and under 2% pure black pixels, unless the scene wants it
- nothing floats: a ray down from each object meets ground within 2 cm
- frame time, triangle count and draw calls, with no console errors
Say openly that no person has judged the look yet, and ask the user to look.

## When it still looks like a game
Do not add "more realistic". Name the worst spot, name what gives it away (same copies, clean edges, no contact shadow, same roughness, flat light), choose the row that fixes it, and change only that place. One place per round.

## A sky that lives
One still sky picture looks like a game. Give the scene a time of day (the sun moves, its colour changes with it), weather as ONE system (rain, snow, fog, and the ground gets wet or white with it), and let the world answer: windows and torches light up when it gets dark.

## The eyes
After the numbers skill **visual-critic** (pack design): one sheet per round (close, far, from both sides, in its light), until two fresh critics in a row find nothing that matters. Numbers alone let flat, empty and toy-like pictures through.
