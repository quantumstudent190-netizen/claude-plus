---
name: roblox-game-foundations
description: Load FIRST for ANY Roblox job (new game, map, model, system, fix). Hard-won lessons from real games: Blender-to-Roblox pipeline, geometry checks (gaps, holes, missing faces, flicker), chunk + distance LOD streaming, code-only testing, Studio MCP gotchas, performance. Example scripts in scripts/: names, folders and numbers of one game stand in them, so change those first.
---

# Roblox game foundations (start every Roblox job here)

Read all of this before planning. Then load the other matching roblox-* / blender-* skills.

## 1. Pipeline that works (Blender -> Roblox)
- Build worlds and assets in Blender by script, headless and in the background: `blender -b --factory-startup -P build.py > gen.log`. Log every pass with `print(..., flush=True)` and watch the log with Monitor. Never open the GUI to rebuild.
- Wrap every pass in `safe(fn)`: log start, end and time, and catch errors, so one bad pass never kills a 25-minute build.
- Axes: game (x, y, z) = Blender (x, -z, y). Write one helper `B(p)` and use it everywhere.
- FBX import turns meshes 180° about Y. Put two marker cubes (MKA at (400,1,0), MKB at (0,1,400)) in every exported file, and align the inserted model in Studio from the markers (`scripts/luau/swap_marker_align.lua`). Never guess the orientation. Reading EditableMesh vertices does NOT reveal the flip.
- Upload: Open Cloud `POST /assets/v1/assets` (Model). The limit is **20 MB per file**: split big exports into a/b halves. Uploads sometimes fail with a 500: retry.
- A decal id is NOT an image id. Get the image id with `InsertService:LoadAsset(decalId)` → `Decal.Texture`.
- Data the game needs (collider boxes, spawn points, etc.) can be sent as a PNG and decoded with EditableImage (`scripts/luau/reload_from_png.lua`). Localhost HTTP is blocked in Studio.
- One mesh per chunk (about 240 studs) and material. Keep parts ≤2048 studs. A piece wider than 2000 studs is a bug, so log it.
- Collision: visual MeshParts get CanCollide=false. Collision comes from invisible box colliders written by the same script. Never use PreciseConvexDecomposition from a script: the mesh turns into a white box.

## 2. Geometry QA: run ALL of these after every build, by code (no images)
Scripts in `scripts/blender/` (mesh_fix_passes.py = the passes, cut out of the city build; adapt `done` = list of (file, name, bmesh)).
1. **Gaps (tolerance 0).** Find axis-aligned rectangle faces that almost meet (facing each other, or side by side in one plane) within 0.08 studs, and close them. Use a grid index (CELL=16): comparing every face with every other face took 33 min; the index takes 45 s. Run 3 rounds. A larger maxgap (0.25) shuts gaps that are meant to be there, such as railings.
2. **When fixing, move the whole box, never one face.** Every face has its own corner points, so moving one face alone opens a hole beside it. Use `vhash` + `drag`: every vertex at the same spot moves too. Skip faces parallel to the moved one, so an overlapping neighbour in the same plane is not dragged along.
3. **Flicker (z-fighting).** Two faces facing the same way, in the same plane (within 0.03), overlapping: push the smaller box out by 0.06 (zfix, with drag). Check it with `zcheck.py`. Front/back pairs (faces facing opposite ways) are harmless.
4. **Missing faces / see-through from below.** Cast rays from spots above every up-facing face and below every down-facing face (`backfill` / `seen_check.py`). Count rays that hit the BACK of a face. Skip spots that are inside a solid (their up or down ray hits a back face). Fix by adding a reversed copy 0.01 behind the face, made from NEW verts; with the same verts Blender treats it as the same face and nothing is added.
5. **Open edges (holes).** Count edges with exactly one face (`open_edges`). Compare this number before and after each change; it must not go up.
6. **Stairs.** Check headroom above every step. Steps also need faces underneath: a stair that looks fine from above is often missing faces below.
7. **Ground under covered areas.** Don't draw a ground slab under roads and floors (z-fight). Keep ONE invisible collider and draw visible ground only where nothing covers it (`tile_cover`, `rect_minus`). Thin road slabs (0.2) need a z-band, ~0.45.
8. After the fixes, run the whole QA again and compare the numbers with the last build. Report numbers, not adjectives.

## 3. Performance (do this from day one)
- **Chunks + view culling + distance LOD**: `scripts/luau/ChunkLOD.client.lua`. Pieces out of view are unparented locally. Every time the distance doubles, the smallest piece kept doubles: bands 250/500/1000 → 1/2/4-stud detail.
  - Build the far copies with `scripts/blender/lod.py`. It removes whole islands (and faces) smaller than the level size.
  - NEVER use collapse decimation: it warps buildings.
  - Check every piece every frame (cheap) so a fast camera turn never shows a gap. Use an 18° margin, 0.35 s grace, always keep anything within 90 studs, and 8% hysteresis on the bands.
- Interiors and underground: draw them only up close.
- Measure with Stats.RenderCPUFrameTime and RenderGPUFrameTime from the Client datamodel. Debug views (wireframes, mesh views) can cost 5 ms; keep them off by default.
- Cache heavy server builds and trust the cache while running. A rebuild at startup froze the server for about 1 min.
- Pool and BulkMoveTo many moving parts. EditableMesh budget: about 8.
- The loading screen waits for the real ready signals: the content queue empty for 0.6 s, steady frames, and a hard cap.

## 4. Testing (code only, no screenshots)
- Plan: one read command to gather everything, one change command, one test command that prints PASS/FAIL lines. Run Server and Client execute_luau in parallel.
- Test hooks: test attributes on the player or character (TestMove, TestPress, TestEye/TestLook), plus a BindableFunction that returns counts (e.g. ChunkCount).
- The game's own camera script overrides a Scriptable camera in play tests. Move the HRP, or use test attributes.
- Walk every route with Humanoid:MoveTo (the PlayerModule overwrites scripted Humanoid:Move). Raycast-grid the ground to prove there are no holes. GetPartsInPart over time catches overlaps.
- Studio becomes unreachable while a heavy server job runs. Start long jobs with `task.spawn`, poll an attribute, and wait with Monitor (a bare sleep is blocked).
- For hit detection, use a CollisionGroup for queries. Plain rays still hit body parts.

## 5. Studio MCP and Luau gotchas
- Every call needs `studio_id`. Edit scripts only in Edit mode. save_place after each milestone.
- `a and nil or b` always gives b.
- Use `time()` for animation clocks; Stepped's delta is the physics step.
- Never run two tweens on one property.
- Anything a script sets every frame ignores global effects such as slow motion, unless it multiplies by them itself (`scripts/luau/TimeWarp.client.lua` = a per-player slow motion that catches up afterwards).
- Text on world parts: SurfaceGui. Labels fade by distance.

## 6. Design and feel rules
- All motion is eased or spring, never linear. UI is stylized (unslop + game-ui-ux).
- Characters: R6 unless the project says otherwise. No ladders with fitted R6 legs. Free assets only, licences that allow selling.
- Map rules: everything connects (paths, platforms, bridges), no secret path that forces you to go down through a surface you ride, pits closed on all sides.
- Work one area at a time and finish it, including QA, before the next.

## 7. Tooling decisions already made
- Blender 5.3 with bmesh, BVH and FBX.
- A big city build uses about 10 GB of RAM. Free bmeshes as soon as they're written; run one Blender at a time.

## 8. Characters, input and movement
- Roblox REPLACES a StarterCharacter's Animate with defaults at spawn. Put the R6 Animate LocalScript (with your ids) in StarterCharacterScripts instead: native, replicated, no forcing script.
- Upload KeyframeSequences as real Animation assets: SerializationService:SerializeInstancesAsync({ks}) -> base64 in execute_luau output (pad the output past the size limit so it is saved to a file) -> decode to .rbxm -> Open Cloud assetType "Animation".
- Humanoid.CameraOffset set on StarterCharacter is reset at spawn: set it from a character script.
- PlayerScripts.PlayerModule may be absent: never WaitForChild it; read WASD/arrows/gamepad with UserInputService directly.
- GUI AbsolutePosition excludes the top-bar inset (GuiService:GetGuiInset()) even with IgnoreGuiInset: add it back before comparing to the viewport.
- Test movement with real keys: start a client sampler (task.spawn writing to an attribute), drive user_keyboard_input, then read the log.
- Universe description PATCH silently ignores; set the ROOT PLACE description (universe.place:write).
- R6 Animate only scales walk speed for Roblox's own walk id (180426354): patch onRunning to `if currentAnimInstance then setAnimationSpeed(speed/16)` for custom walks.
- Custom jump: read Space/ButtonA from InputBegan only and clear Humanoid.Jump every frame; reading both double-jumps.
- Fully transparent images get moderation-rejected; upload a 32px image at alpha 1/255 for a hidden cursor (Mouse.Icon).
- Custom movement controllers must hand control back to the engine in Humanoid Climbing state (WalkSpeed ~16, AutoRotate on, hum:Move camera-relative, no CFrame overrides) or ladders/trusses die. Studio ids change when Studio restarts: re-run list_roblox_studios.
- Procedural limb IK on R6: the Animator rewrites Motor6D.Transform every frame, so edits to Transform are lost; edit Motor6D.C0 (animator never touches it) from RunService.PostSimulation, keeping the original C0 and recomputing the animated pose from base*Transform*C1:Inverse(). R6 walk anim dips ~0.23 studs below flat ground: ignore sinking under ~0.3 on ground or legs lift phantomly. A vertical leg needs ~18 deg of swing for just 0.1 stud of lift.
- Test legs-in-blocks by code: GetPartsInPart with a shrunken probe at each leg CFrame vs a stairs folder; compare with the script disabled.
- R6 Animate has a second loop, move(), that calls playAnimation("walk") every tick while pose=="Running": patching onRunning alone never shows a run animation. Patch both, and decide run/walk from Humanoid.WalkSpeed, not from Running speed events.
- Blender terrain-like meshes: define the shape as pure math (sdf + height funcs) so Roblox colliders can be rebuilt from the same formulas in Luau; check agreement by raycasting both (temporarily CanQuery the meshes) and report % match + height error.
- Footstep sync for R6: fire a step when a leg's foot reaches its most-forward point (local max of (foot - torso)·look), debounce 0.2 s; mute HumanoidRootPart "Running" sound.
- Real footprint carving: EditableMesh (needs Experience Settings > Security > "Allow Mesh / Image APIs", toggle reachable via open_plugin GameSettings + click). Per-mesh triangle limit (~20k) -> cap fine cells per mesh. Build editable sheets from scratch (CreateEditableMesh) for flat tiles; math.round can give -0 -> "-0" string keys bug.
- MeshPart.CollisionFidelity set in a loop before parenting silently stayed Default; set it after parenting and read back.

## 9. Textures and rooms
- Roblox stores every uploaded image at 1024x1024 max (a 4096 PNG came back 1024 via AssetService:CreateEditableImageAsync(...).Size). For "4K" quality keep 4K masters and upload 1024 crops of one repeat unit, tiled over a quarter of the area (same px/stud as 4K). Noise in a cropped texture must be periodic at the crop size.
- Raycasts against concave MeshParts hit the rough collision hull, not the mesh: verify visuals against layout data/bounds instead, and keep collision on invisible box colliders built from the same layout.
- Seamless rooms: world-space UVs + room coordinates on the panel grid + trims (baseboard, rail at the colour split, crown, door frames, corner posts) over every junction. QA flicker must ignore faces pressed against a solid (opposite face covering them).
- Open Cloud asset upload needs asset:read + asset:write granted in Studio Assistant > MCP Permissions; FindFirstDescendant and Lighting.Technology are not available to the MCP execute_luau thread.

## 10. R6 animation by code
- Solve R6 legs from planted feet: foot target on the floor -> stiff 2-stud leg aimed at the hip, hips sink when out of reach (corner of the sole stays put). Drive the stance foot at exactly the ground speed: no sliding at any WalkSpeed.
- Pose.CFrame = C0^-1 * Part0^-1 * Part1 * C1. A .rbxmx folder of KeyframeSequences can be written as plain XML, no Studio needed.
- A held tool points along the arm's -Z: flat slashes need the arm twisted about 80 degrees or the blade points up.
- Every channel first keyed after t=0 needs its rest value at t=0, or the limb starts already moved.
- Check by numbers: loop pop, seam hitch vs the rest of the loop, hip gap, floor, foot slide, arm through body or head, degrees per frame.
