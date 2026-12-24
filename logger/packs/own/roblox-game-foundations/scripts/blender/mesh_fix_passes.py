def rect_faces():
    """axis-aligned rectangular quads: {(axis, +/-, plane in cm): [(a, b, c, d, area, face, u, w)]}"""
    import collections
    G = collections.defaultdict(list)
    for (f, name, bm) in done:
        if f == 'clouds': continue
        bm.faces.ensure_lookup_table()
        for fc in bm.faces:
            if len(fc.verts) != 4 or not fc.is_valid: continue
            n = fc.normal; co = [v.co for v in fc.verts]
            ax = 0 if abs(n.x) > 0.999 else (1 if abs(n.y) > 0.999 else (2 if abs(n.z) > 0.999 else -1))
            if ax < 0: continue
            u, w = [i for i in range(3) if i != ax]
            us = [c[u] for c in co]; ws = [c[w] for c in co]
            a, b, c_, d = min(us), max(us), min(ws), max(ws)
            if abs(fc.calc_area() - (b - a) * (d - c_)) > 1e-3: continue
            G[(ax, n[ax] > 0, round(sum(c[ax] for c in co) / 4 * 100))].append((a, b, c_, d, (b - a) * (d - c_), fc, u, w, sum(c[ax] for c in co) / 4))
    return G
CELL = 16.0
def index(L):
    """grid index of rects (a,b,c,d) in a plane: cell -> rects (big rects sit in every cell they cover)"""
    I = {}
    for r in L:
        for i in range(int(r[0] // CELL), int(r[1] // CELL) + 1):
            for j in range(int(r[2] // CELL), int(r[3] // CELL) + 1): I.setdefault((i, j), []).append(r)
    return I
def query(I, a, b, c, d):
    out = {}
    for i in range(int(a // CELL), int(b // CELL) + 1):
        for j in range(int(c // CELL), int(d // CELL) + 1):
            for q in I.get((i, j), ()): out[id(q)] = q
    return out.values()
def plane_index(G):
    return {k: index(L) for k, L in G.items()}
def ov(x0, x1, y0, y1): return min(x1, y1) - max(x0, y0)
def find_gaps(G, I, maxgap, moved=None):
    """yields (kind, small_rect, other, gap, axis info): faces facing each other across a gap, and faces in one plane
    whose edges almost meet"""
    for (ax, sg, pk), L in G.items():
        dirn = 1 if sg else -1
        for r in L:
            if moved is not None and id(r[5]) in moved: continue
            done_ = False
            for k in range(0, int(maxgap * 100) + 2):
                Ik = I.get((ax, not sg, pk + dirn * k))
                if not Ik: continue
                for q in query(Ik, r[0], r[1], r[2], r[3]):
                    gap = (q[8] - r[8]) * dirn
                    if 0.0005 < gap <= maxgap and ov(r[0], r[1], q[0], q[1]) > 0.02 and ov(r[2], r[3], q[2], q[3]) > 0.02:
                        yield ('facing', r, q, gap, ax); done_ = True; break
                if done_: break
            if done_: continue
            for k in (-1, 0, 1):
                Ik = I.get((ax, sg, pk + k))
                if not Ik: continue
                for q in query(Ik, r[0] - maxgap, r[1] + maxgap, r[2] - maxgap, r[3] + maxgap):
                    if q is r: continue
                    g1 = q[0] - r[1]; g2 = q[2] - r[3]
                    if 0.0005 < g1 <= maxgap and ov(r[2], r[3], q[2], q[3]) > 0.02 and ov(r[0], r[1] + maxgap + 1, q[0], q[1]) > 0:
                        yield ('inplane', r, q, g1, 0); done_ = True; break
                    if 0.0005 < g2 <= maxgap and ov(r[0], r[1], q[0], q[1]) > 0.02:
                        yield ('inplane', r, q, g2, 1); done_ = True; break
                if done_: break
def gapfix(maxgap=0.08):
    """tolerance 0: parts that almost meet are made to meet (the smaller face moves)"""
    G = rect_faces(); I = plane_index(G); moved = {}; nf = ni = 0; H = vhash(); sv = set()
    for (kind, r, q, gap, ax) in list(find_gaps(G, I, maxgap)):
        if id(r[5]) in moved or id(q[5]) in moved or not r[5].is_valid or not q[5].is_valid: continue
        if kind == 'facing':
            sm, mv = (r, gap * (1 if r[5].normal[ax] > 0 else -1)) if r[4] <= q[4] else (q, -gap * (1 if r[5].normal[ax] > 0 else -1))
            d_ = Vector((0, 0, 0)); d_[ax] = mv; drag(H, sm[5].verts, d_, sv, sm[5].normal.copy())
            nf += 1
        else:
            ui = r[6] if ax == 0 else r[7]
            if r[4] <= q[4]: sm, edge, mv = r, (r[1] if ax == 0 else r[3]), gap
            else: sm, edge, mv = q, (q[0] if ax == 0 else q[2]), -gap
            d_ = Vector((0, 0, 0)); d_[ui] = mv
            drag(H, [v for v in sm[5].verts if abs(v.co[ui] - edge) < 1e-4], d_, sv, sm[5].normal.copy())
            ni += 1
        moved[id(sm[5])] = 1
    log("GAPFIX facing", nf, "inplane", ni)
    return nf + ni
def gapcount(maxgap=0.08):
    G = rect_faces(); I = plane_index(G); n = {'facing': 0, 'inplane': 0}; ex = []
    for (kind, r, q, gap, ax) in find_gaps(G, I, maxgap):
        n[kind] += 1
        if len(ex) < 12: ex.append((kind[0], tuple(round(v, 1) for v in (r[5].calc_center_median().x, r[5].calc_center_median().z, -r[5].calc_center_median().y)), round(gap, 3)))
    log("GAPCHECK facing", n['facing'], "inplane", n['inplane'], ex)
    return n['facing'] + n['inplane']
def cull_hidden():
    """remove faces fully pressed against an opposite face (back to back in one plane): never visible"""
    G = rect_faces(); I = plane_index(G); kill = set()
    for (ax, sg, pk), L in G.items():
        Io = I.get((ax, not sg, pk))
        if not Io: continue
        for r in L:
            cand = [q for q in query(Io, r[0], r[1], r[2], r[3]) if q[1] > r[0] and q[0] < r[1] and q[3] > r[2] and q[2] < r[3]]
            if not cand: continue
            ok = True
            for i in range(7):
                x = r[0] + (r[1] - r[0]) * (0.02 + 0.96 * i / 6)
                for j in range(7):
                    y = r[2] + (r[3] - r[2]) * (0.02 + 0.96 * j / 6)
                    if not any(q[0] - 1e-4 <= x <= q[1] + 1e-4 and q[2] - 1e-4 <= y <= q[3] + 1e-4 for q in cand): ok = False; break
                if not ok: break
            if ok: kill.add(id(r[5]))
    n = 0
    for (f, name, bm) in done:
        dead = [fc for fc in bm.faces if id(fc) in kill]
        if dead: bmesh.ops.delete(bm, geom=dead, context='FACES_ONLY'); n += len(dead)
    log("CULL hidden faces", n)
def seen_inside(maxd=80):
    """missing faces: from every walkable spot (above AND below every stair step, every volume, the walk zones) rays
    in 33 directions; a ray that first meets the BACK of a face looks into a model through a missing face"""
    from mathutils.bvhtree import BVHTree
    vs = []; ps = []
    for (f, name, bm) in done:
        if f == 'clouds': continue
        bm.verts.index_update(); off = len(vs); vs.extend(v.co.copy() for v in bm.verts)
        for fc in bm.faces: ps.append([off + v.index for v in fc.verts])
    T = BVHTree.FromPolygons(vs, ps, all_triangles=False)
    def G2B(p): return Vector((p[0], -p[2], p[1]))
    DIRS = [Vector((math.cos(a), math.sin(a), dz)).normalized() for a in [k * math.pi / 8 for k in range(16)] for dz in (0.0, -0.5, 0.5)] + [Vector((0, 0, -1)), Vector((0, 0, 1))]
    pts = []
    for (x, y, z) in STEPS: pts += [(x, y + 2.5, z), (x, y - 1.5, z)]
    for V in VOLS:
        x0, x1, y0, y1, z0, z1 = V['b']; pts.append(((x0 + x1) / 2, y0 + 3, (z0 + z1) / 2))
    for wz in walk:
        cx_ = sum(q[0] for q in wz) / len(wz); cy_ = sum(q[1] for q in wz) / len(wz); cz_ = sum(q[2] for q in wz) / len(wz); pts.append((cx_, cy_ + 3, cz_))
    bad = 0; ex = []; used = 0
    for gp in pts:
        o = G2B(gp)
        h = T.ray_cast(o, Vector((0, 0, -1)), 200)
        if h[0] is not None and h[1].dot(Vector((0, 0, -1))) > 0: continue          # the spot is inside a solid: not a place anyone stands
        used += 1
        for d_ in DIRS:
            h = T.ray_cast(o, d_, maxd)
            if h[0] is not None and h[1].dot(d_) > 0.05:
                bad += 1
                if len(ex) < 14: ex.append(tuple(round(v, 1) for v in (h[0].x, h[0].z, -h[0].y)))
    log("SEEN_INSIDE spots", used, "rays_into_models", bad, ex)
    return bad
def vhash():
    """every vertex by position: a face that moves takes the corners of its neighbours (same box) along, so no hole opens"""
    H = {}
    for (f, name, bm) in done:
        if f == 'clouds': continue
        for v in bm.verts: H.setdefault((round(v.co.x, 3), round(v.co.y, 3), round(v.co.z, 3)), []).append(v)
    return H
def drag(H, verts, delta, seen_, n=None):
    # n: the moving face's normal. Corners of faces parallel to it (an overlapping face in the same plane) stay put,
    # only the box's own side faces stretch along
    own = set(id(v) for v in verts)
    for v in list(verts):
        for w in H.get((round(v.co.x, 3), round(v.co.y, 3), round(v.co.z, 3)), [v]):
            if id(w) in seen_: continue
            if n is not None and id(w) not in own and any(abs(f.normal.dot(n)) > 0.99 for f in w.link_faces): continue
            seen_.add(id(w)); w.co += delta
def zfix(passes=3, nudge=0.06):
    """flicker fix: two coplanar faces facing the same way that overlap -> the smaller one is pushed out along its normal"""
    import collections
    for ps_ in range(passes):
        G = collections.defaultdict(list)
        for (f, name, bm) in done:
            if f == 'clouds': continue
            bm.faces.ensure_lookup_table()
            for fc in bm.faces:
                if len(fc.verts) != 4: continue
                n = fc.normal; co = [v.co for v in fc.verts]
                ax = 0 if abs(n.x) > 0.999 else (1 if abs(n.y) > 0.999 else (2 if abs(n.z) > 0.999 else -1))
                if ax < 0: continue
                u, w = [i for i in range(3) if i != ax]
                us = [c[u] for c in co]; ws = [c[w] for c in co]
                a, b, c_, d = min(us), max(us), min(ws), max(ws)
                if abs(fc.calc_area() - (b - a) * (d - c_)) > 1e-3: continue
                G[(ax, n[ax] > 0, round(co[0][ax] * 100))].append((a, b, c_, d, (b - a) * (d - c_), fc))
        move = {}
        for (ax, sg, dk), L in G.items():
            L2 = L + G.get((ax, sg, dk + 1), []) + G.get((ax, sg, dk + 2), [])
            if len(L2) < 2: continue
            L2.sort(key=lambda r: r[0]); act = []
            for r in L2:
                act = [q for q in act if q[1] > r[0] + 0.01]
                for q in act:
                    if min(q[1], r[1]) - max(q[0], r[0]) > 0.02 and min(q[3], r[3]) - max(q[2], r[2]) > 0.02:
                        sm = r if r[4] <= q[4] else q
                        move[id(sm[5])] = sm[5]
                act.append(r)
        H = vhash(); sv = set()
        for fc in move.values():
            if not fc.is_valid: continue
            drag(H, fc.verts, fc.normal.copy() * nudge, sv, fc.normal.copy())
        log("ZFIX pass", ps_, len(move))
        if not move: break
def rect_faces():
    """axis-aligned rectangular quads: {(axis, +/-, plane in cm): [(a, b, c, d, area, face, u, w)]}"""
    import collections
    G = collections.defaultdict(list)
    for (f, name, bm) in done:
        if f == 'clouds': continue
        bm.faces.ensure_lookup_table()
        for fc in bm.faces:
            if len(fc.verts) != 4 or not fc.is_valid: continue
            n = fc.normal; co = [v.co for v in fc.verts]
            ax = 0 if abs(n.x) > 0.999 else (1 if abs(n.y) > 0.999 else (2 if abs(n.z) > 0.999 else -1))
            if ax < 0: continue
            u, w = [i for i in range(3) if i != ax]
            us = [c[u] for c in co]; ws = [c[w] for c in co]
            a, b, c_, d = min(us), max(us), min(ws), max(ws)
            if abs(fc.calc_area() - (b - a) * (d - c_)) > 1e-3: continue
            G[(ax, n[ax] > 0, round(sum(c[ax] for c in co) / 4 * 100))].append((a, b, c_, d, (b - a) * (d - c_), fc, u, w, sum(c[ax] for c in co) / 4))
    return G
def backfill(maxd=60):
    """a face seen from BEHIND from any place a player can be (above every floor, below every ceiling, stairs, rooms)
    gets a reversed copy: no see-through holes. Repeats the same rays seen_inside counts."""
    from mathutils.bvhtree import BVHTree
    vs = []; ps = []; owner = []
    for (f, name, bm) in done:
        if f == 'clouds': continue
        bm.verts.index_update(); bm.faces.ensure_lookup_table(); off = len(vs); vs.extend(v.co.copy() for v in bm.verts)
        for fc in bm.faces: ps.append([off + v.index for v in fc.verts]); owner.append((bm, fc))
    T = BVHTree.FromPolygons(vs, ps, all_triangles=False)
    DIRS = [Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))) for a in [k * math.pi / 8 for k in range(16)] for e in (-0.6, -0.2, 0.2, 0.6)] + [Vector((0, 0, 1)), Vector((0, 0, -1))]
    S = set(); spots = []
    for (bm, fc) in owner:
        n = fc.normal
        if abs(n.z) < 0.9: continue
        c = fc.calc_center_median(); o = c + Vector((0, 0, 2.5 if n.z > 0 else -1.5))
        k = (round(o.x / 2), round(o.y / 2), round(o.z / 2))
        if k not in S: S.add(k); spots.append(o)
    for (x, y, z) in STEPS: spots += [Vector((x, -z, y + 2.5)), Vector((x, -z, y - 1.5))]
    hit = set()
    for o in spots:
        up = T.ray_cast(o, Vector((0, 0, 1)), 400); dn = T.ray_cast(o, Vector((0, 0, -1)), 400)
        if (up[0] is not None and up[1].z > 0.05) or (dn[0] is not None and dn[1].z < -0.05): continue   # inside a solid
        hs = [T.ray_cast(o, d, maxd) for d in DIRS]
        back = [h for h, d in zip(hs, DIRS) if h[0] is not None and h[1].dot(d) > 0.05]
        if len(back) > len(DIRS) * 0.3: continue
        for h in back: hit.add(h[2])
    n = 0
    for i in hit:
        bm, fc = owner[i]
        if not fc.is_valid: continue
        off_ = fc.normal * -0.01            # its own verts, 0.01 behind: never merged back into the front face
        nv = [bm.verts.new(v.co + off_) for v in reversed(fc.verts)]
        nf = bm.faces.new(nv, fc); nf.normal_update(); n += 1
    log("BACKFILL faces given a back side", n, "of spots", len(spots))
    return n
import traceback
def tile_cover(G=8):
    """8-stud ground cells completely covered by a surface lying on the ground (roads, pavements, tops 0..0.4):
    the visible slab there sits a hair below them and flickers from afar, so it is left out (a see-through collider stays)"""
    unit = set()
    for (f, name, bm) in done:
        if f == 'clouds': continue
        for fc in bm.faces:
            if fc.normal.z < 0.9: continue
            zs = [v.co.z for v in fc.verts]
            if max(zs) > 0.45 or min(zs) < -0.12: continue      # roads/pavements lie on the ground: tops at 0..0.4
            P = [(v.co.x, -v.co.y) for v in fc.verts]
            for i in range(int(math.floor(min(q[0] for q in P))), int(math.ceil(max(q[0] for q in P)))):
                for j in range(int(math.floor(min(q[1] for q in P))), int(math.ceil(max(q[1] for q in P)))):
                    x, y = i + 0.5, j + 0.5; inside = False; k = len(P) - 1
                    for m in range(len(P)):
                        (x1, y1), (x2, y2) = P[m], P[k]
                        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1: inside = not inside
                        k = m
                    if inside: unit.add((i, j))
    cells = set()
    for (i, j) in {(i // G, j // G) for (i, j) in unit}:
        if all((i * G + a, j * G + b) in unit for a in range(G) for b in range(G)): cells.add((i, j))
    return cells
COVER = safe(tile_cover) or set()
def rect_minus(x0, x1, z0, z1, holes):
    H = [(max(a, x0), min(b, x1), max(c, z0), min(d, z1)) for (a, b, c, d) in holes]
    H = [h for h in H if h[1] - h[0] > 1e-6 and h[3] - h[2] > 1e-6]
    xs = sorted({x0, x1} | {v for h in H for v in h[:2]}); zs = sorted({z0, z1} | {v for h in H for v in h[2:]})
    rows = []
    for j in range(len(zs) - 1):
        za, zb = zs[j], zs[j + 1]; cur = None; segs = []
        for i in range(len(xs) - 1):
            xa, xb = xs[i], xs[i + 1]; mx, mz = (xa + xb) / 2, (za + zb) / 2
            inside = any(h[0] < mx < h[1] and h[2] < mz < h[3] for h in H)
            if not inside:
                if cur and abs(cur[1] - xa) < 1e-9: cur[1] = xb
                else:
                    cur = [xa, xb]; segs.append(cur)
            else: cur = None
        rows.append((za, zb, [tuple(s) for s in segs]))
    out = []; open_ = {}
    for (za, zb, segs) in rows:
        nxt = {}
        for s in segs:
            if s in open_: r = open_[s]; r[3] = zb; nxt[s] = r
