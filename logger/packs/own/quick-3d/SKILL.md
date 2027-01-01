---
name: quick-3d
description: Makes, lightens and moves simple 3D models in seconds without Blender, from a few typed lines - props, machine parts, furniture, keys, gears, a walking figure. Use for "quick 3D model", "a GLB for the website", "make this model lighter", "fewer triangles", "collision shape", "LOD", "rig this", "3D without Blender", STL, OBJ, GLB. Not for textured characters, nature or photoreal scenes.
---

# Quick 3D

Three small programs, each a separate project of its own makers. Nothing of them is inside this skill: they are fetched when needed, always in the version tried here. Needs Node.js.

| Job | Tool | License |
|---|---|---|
| Make a shape, picture of it, drawing with measures | Sculta 0.5.1 | GPL-3.0 |
| Make a model light, repair it, LOD, collision hulls | Hullyeah 0.4.0 | MIT or Apache-2.0 |
| Joints, walking, moving parts | BoneDry 0.2.0 | MIT |

Take something else for: characters with textures, plants, landscapes (Blender), whole web scenes (`photoreal-threejs`).

## Make
```bash
npx -y sculta-3d@0.5.1 eval --strict --out key.glb --render key.png <<'EOF'
key = box(1.8, 1.8, 0.8)
  | mat("dark", color=(0.2, 0.2, 0.24), metallic=0.1, roughness=0.5)
  | cut(cyl(0.5, 2))
EOF
```
All words of its language: `npx -y sculta-3d@0.5.1 spec` (about 2 KB, read it first). Several parts in one file: `--scene`, otherwise only the last part is saved.

## Make lighter
```bash
npx -y hullyeah-3d@0.4.0 eval --strict --load key.glb --out light.glb <<'EOF'
k = key | weld(eps=0.0001) | decimate(tris=80) | assert(tris <= 90) | assert(watertight)
EOF
```
- The model carries the name of its file (`key.glb` is `key`). `load("key.glb")` does not work here.
- **Never `--no-strict`:** there a failed step says ROLLBACK, still writes the unchanged model, and ends as if all were well. Strict writes no file then.
- A wrong name for the model is not noticed, it takes the loaded one. So say with `assert` what must be true.
- `weld` first: without it the model falls apart into open pieces.
- All words: `npx -y hullyeah-3d@0.4.0 spec`.

## Move
BoneDry is not on npm. Fetch exactly this state into a folder of its own, once:
```bash
git clone -q https://github.com/wrong-nebula/bonedry && git -C bonedry checkout -q d9e347466d24891163e0ead9c23fe6a5d262b4a3
node bonedry/npm/bin/bonedry.mjs eval --strict --deny-warnings --out walk.glb --out walk.png bonedry/examples/biped_walk.bd
```
All words: `node bonedry/npm/bin/bonedry.mjs spec`. More to copy from: `bonedry/examples`.

## Check
- **Measured against a picture** (from a video of 2026-12): render the model from the picture's side on a plain background, lay both outlines over each other and count the pixels: overlap = both / either, in percent. Paint what is missing red, what is too much blue, and cure the biggest area first. Its maker went 60, 87, 93 percent in three rounds. Only for the shape: colour and material need eyes.
Read the first line of each answer: it must begin with OK, or be BoneDry's list without an error. Then count with `npx -y hullyeah-3d@0.4.0 inspect light.glb`: triangles (F), size, `WT=ok` means closed. A GLB from Sculta shows `WT=open` until `weld`: its edges are split for sharp shading, that is no hole.
A newer version: read what changed, try the three examples, then change the number here.
