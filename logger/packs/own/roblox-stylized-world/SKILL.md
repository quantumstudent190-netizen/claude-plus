---
name: roblox-stylized-world
description: Build organic, stylized (Fisch-like) Roblox islands, villages and interiors from parts via Studio MCP, with zero flicker, no gaps and walkable routes. Use for islands, coastlines, cliffs, villages, docks/wharves, furnished houses, or when the user complains about z-fighting, gaps, overlapping blocks or a "too perfect / too round" look.
---

# Stylized Roblox world building

Pairs with `building-maps` (phases, folder layout) and `building-3d-objects` (CSG, wedge rules).

## Look (study the reference first)
- Get a real reference image of the target style (wiki screenshot) and, for buildings, a real-world one (e.g. Nova Scotia fishing villages: clapboard, white trim, steep gables, porches, fish shacks on pilings, timber wharves with pile bents, gangway to a floating dock).
- Imperfect on purpose: lopsided outlines, coves/peninsulas, off-centre terraces, tilted chunky boulders, chunky cube-cluster trees, mixed green/autumn palette, dirt paths with jittered slabs. Never concentric ovals.
- Muted, slightly dark colours: Roblox exposure washes light colours to white (sand ~ 184,160,116; grass ~ 92,128,58; rock ~ 84-108 grey).

## Geometry recipe
1. Shape module (ReplicatedStorage) = single source of truth: per level centre, radius(a) from cos harmonics k=2..11 plus gaussian bumps for coves/peninsulas, contained in level below with margin. Every later script `require(module:Clone())`.
2. Tops: triangle fan from each level centre using two WedgeParts per triangle (fromMatrix method). Different thickness per level.
3. Hidden skirts inset ~2 studs, top 0.35 under grass. Beach: sloped slabs into an underwater sand shelf.
4. Cliff faces: boulders every 4-8 studs along the edge, random size and tilt, top within ±1.5 of the edge.
5. Stairs: landing 4 deep inside the edge (top +0.08 above grass), steps of run 2 and rise ≤1, each step block reaching below the lower level; clear rocks, skirts and bushes in a corridor box first; boulder cheeks beside, not on, the tread.
6. Village: a reusable builder ModuleScript (ServerStorage) for houses (walls built as strips around openings, corner boards proud, windows with frames and shutters, gable wedges in the side-wall plane, roof slopes `Angles(s*pitch)`, chimney, porch, sign), plus interiors (bed, table+chairs, stove with pipe, open bookcase with books, rug half-sunk, chest, barrel, lights). Validate footprints against the shape module before placing.

## Zero-flicker rule
Two parts overlapping in volume with a face in the same plane flicker. Prevent it in builders (offset every attached layer ≥0.06). Then scan:
- For each block part: probe = same CFrame, size−0.1 → GetPartsInPart(probe). For each hit, compare all six face planes (same normal, |d|<0.05).
- Fix: nudge the smaller part along that normal 0.04-0.07 (shrink 0.08 on that axis if big). Repeat until 0.
- Never use an unshrunk (touching) scan to drive fixes; it cracks walls apart.

## Verify cheaply
1. Numbers first: raycast columns along routes (find holes), overlap scan, footprint checks.
2. Walk test in play: a Humanoid:MoveTo route through every zone, printing ok/STUCK and the position.
3. Screenshots last, few, and batched into one image.

Finished? Things to look at are not done before a fresh critic has compared the picture with the person's own words: skill `visual-critic`.
