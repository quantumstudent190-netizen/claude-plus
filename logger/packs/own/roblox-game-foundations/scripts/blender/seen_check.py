# Missing-face check on the finished City.blend (run: blender -b City.blend -P seen_check.py).
# From above every upward face and below every downward face (walkable spots, stair treads and their undersides),
# rays in 50 directions; a ray whose FIRST hit is the back of a face looks into a model through a missing face.
# Spots inside a solid (most rays hit backs) are not places anyone can be: skipped.
import bpy, math, json, collections, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
vs, ps, src = [], [], []
for ob in bpy.data.objects:
    if ob.type != 'MESH' or ob.name.startswith(('KM', 'MK')): continue
    me = ob.data; M = ob.matrix_world; off = len(vs)
    vs.extend(M @ v.co for v in me.vertices)
    for p in me.polygons: ps.append([off + i for i in p.vertices]); src.append(ob.name)
T = BVHTree.FromPolygons(vs, ps, all_triangles=False)
print("faces", len(ps), flush=True)
DIRS = [Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))) for a in [k * math.pi / 8 for k in range(16)] for e in (-0.6, -0.2, 0.2, 0.6)]
DIRS += [Vector((0, 0, 1)), Vector((0, 0, -1))]
spots = []
for pi_, poly in enumerate(ps):
    co = [vs[i] for i in poly]
    if len(co) < 3: continue
    n = (co[1] - co[0]).cross(co[2] - co[0])
    if n.length < 1e-9: continue
    n.normalize(); c = sum(co, Vector()) / len(co)
    area = n.length
    if c.z > 14 or c.z < -100: continue                     # walkable street + underground (Blender z = game y)
    if n.z > 0.9: spots.append(c + Vector((0, 0, 2.5)))
    elif n.z < -0.9: spots.append(c + Vector((0, 0, -1.5)))
# thin out: one spot per 2x2x2 cell
seen = set(); S = []
for p in spots:
    k = (round(p.x / 2), round(p.y / 2), round(p.z / 2))
    if k in seen: continue
    seen.add(k); S.append(p)
print("spots", len(S), flush=True)
bad = collections.Counter(); ex = []; used = 0; inside = 0
for o in S:
    up = T.ray_cast(o, Vector((0, 0, 1)), 400); dn = T.ray_cast(o, Vector((0, 0, -1)), 400)
    if (up[0] is not None and up[1].z > 0.05) or (dn[0] is not None and dn[1].z < -0.05): inside += 1; continue   # inside a slab / solid
    hits = [T.ray_cast(o, d, 60) for d in DIRS]
    back = [(h, d) for h, d in zip(hits, DIRS) if h[0] is not None and h[1].dot(d) > 0.05]
    if len(back) > len(DIRS) * 0.3: inside += 1; continue
    used += 1
    for (h, d) in back:
        name = src[h[2]] if h[2] is not None else "?"
        bad[name.split("__")[1] if "__" in name else name] += 1
        if len(ex) < 40: ex.append((round(h[0].x, 1), round(h[0].z, 1), round(-h[0].y, 1), name))
print("SEEN2 spots_used", used, "inside_solid", inside, "rays_into_models", sum(bad.values()), flush=True)
print("SEEN2 by_material", dict(bad.most_common(12)), flush=True)
for e in ex: print("SEEN2 at", e, flush=True)
json.dump(ex, open(bpy.path.abspath("//seen2.json"), "w"))
