# Flicker check on the finished City.blend: pairs of faces facing the SAME way, in (almost) the same plane, overlapping.
# Those are what flickers. Prints counts by plane gap and examples (game coords x, y, z).
import bpy, collections, math
from mathutils import Vector
F = []
for ob in bpy.data.objects:
    if ob.type != 'MESH' or ob.name.startswith(("MK", "K")) or "_L" in ob.name: continue
    me = ob.data
    for p in me.polygons:
        n = p.normal
        if p.area < 1e-4: continue
        vs = [me.vertices[i].co for i in p.vertices]
        F.append((n.copy(), n.dot(vs[0]), vs, ob.name, p.area))
print("ZC faces", len(F), flush=True)
B = collections.defaultdict(list)
for i, (n, d, vs, nm, a) in enumerate(F):
    key = (round(n.x, 2), round(n.y, 2), round(n.z, 2), round(d / 0.05))
    B[key].append(i)
def proj(n, vs):
    ax = max(range(3), key=lambda k: abs(n[k])); u, v = [k for k in range(3) if k != ax]
    return [(p[u], p[v]) for p in vs]
def poly_area_overlap_bbox(P, Q):
    ox = min(max(a[0] for a in P), max(a[0] for a in Q)) - max(min(a[0] for a in P), min(a[0] for a in Q))
    oy = min(max(a[1] for a in P), max(a[1] for a in Q)) - max(min(a[1] for a in P), min(a[1] for a in Q))
    return ox, oy
def inside(pt, P):
    x, y = pt; c = False; j = len(P) - 1
    for i in range(len(P)):
        (x1, y1), (x2, y2) = P[i], P[j]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1: c = not c
        j = i
    return c
hits = collections.Counter(); ex = []; seen = set()
for key, L in B.items():
    cand = []
    for dk in (-1, 0, 1): cand += B.get(key[:3] + (key[3] + dk,), [])
    for i in L:
        n, d, vs, nm, a = F[i]; P = proj(n, vs)
        for j in cand:
            if j <= i or (i, j) in seen: continue
            m, e, ws, nm2, a2 = F[j]
            if n.dot(m) < 0.999: continue
            gap = abs(d - e)
            if gap > 0.03: continue
            Q = proj(n, ws); ox, oy = poly_area_overlap_bbox(P, Q)
            if ox < 0.02 or oy < 0.02: continue
            # real overlap: a point of one inside the other (centroid test both ways + vertices)
            cP = (sum(p[0] for p in P) / len(P), sum(p[1] for p in P) / len(P)); cQ = (sum(p[0] for p in Q) / len(Q), sum(p[1] for p in Q) / len(Q))
            if not (inside(cP, Q) or inside(cQ, P)): continue
            seen.add((i, j)); g = "0" if gap < 0.001 else "<0.01" if gap < 0.01 else "<0.03"
            hits[g] += 1
            if len(ex) < 25:
                c = sum(vs, Vector()) / len(vs); ex.append((g, nm, nm2, round(c.x, 1), round(c.z, 1), round(-c.y, 1), round(min(a, a2), 2)))
print("ZC same-facing overlaps by gap", dict(hits), flush=True)
for e in ex: print("ZC", e, flush=True)
