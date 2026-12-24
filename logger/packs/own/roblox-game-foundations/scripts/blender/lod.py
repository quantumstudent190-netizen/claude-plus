# Far-away versions of the city (run: blender -b City.blend -P lod.py).
# Level k (1..3) keeps only the pieces (connected islands) at least SIZE[k] studs big: every time the distance
# doubles, the smallest detail kept doubles too; faces under half that size (under ~1 pixel there) go as well. Interiors and the underground are left out (never seen from far).
import bpy, bmesh, os, time
OUT = bpy.path.abspath("//")
LV = {1: 1.0, 2: 2.0, 3: 4.0}
def log(*a): print(*a, flush=True)
t0 = time.time()
src = [o for o in bpy.data.objects if o.type == 'MESH' and o.name[:1] in "GCWX" and not o.name.split("__")[0].endswith("i") and not o.name.startswith(("MK",))]
log("LOD sources", len(src))
ERR = {1: 0.0, 2: 0.0, 3: 0.0}; WHERE = {}; files = {}; tot = {0: 0, 1: 0, 2: 0, 3: 0}
for ob in src:
    me = ob.data
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    tot[0] += len(bm.faces)
    # islands: faces joined by shared verts
    seen = set(); isl = []
    for f in bm.faces:
        if f.index in seen: continue
        st = [f]; seen.add(f.index); fs = []
        lo = [1e9] * 3; hi = [-1e9] * 3
        while st:
            g = st.pop(); fs.append(g.index)
            for v in g.verts:
                c = v.co
                for k in range(3):
                    if c[k] < lo[k]: lo[k] = c[k]
                    if c[k] > hi[k]: hi[k] = c[k]
                for h in v.link_faces:
                    if h.index not in seen: seen.add(h.index); st.append(h)
        isl.append((max(hi[k] - lo[k] for k in range(3)), fs))
    edge = [max(e.calc_length() for e in f.edges) for f in bm.faces]
    from mathutils.bvhtree import BVHTree
    bvh = BVHTree.FromBMesh(bm)
    for L, s in LV.items():
        keep = set(i for (d, fs) in isl if d >= s for i in fs if edge[i] >= s / 2)
        if not keep: continue
        b2 = bm.copy(); b2.faces.ensure_lookup_table()
        dead = [b2.faces[i] for i in range(len(b2.faces)) if i not in keep]
        if dead: bmesh.ops.delete(b2, geom=dead, context='FACES')
        m2 = bpy.data.meshes.new(ob.name + "_L%d" % L); b2.to_mesh(m2); b2.free()
        for mt in me.materials: m2.materials.append(mt)
        o2 = bpy.data.objects.new(m2.name, m2); o2.matrix_world = ob.matrix_world; bpy.context.scene.collection.objects.link(o2)
        err = 0.0
        if o2.data.vertices:
            for v in list(o2.data.vertices)[::max(1, len(o2.data.vertices) // 200)]:
                hit = bvh.find_nearest(v.co)
                if hit[0] is not None and hit[3] > err: err = hit[3]; WHERE[L] = (o2.name, tuple(round(c, 1) for c in v.co), tuple(round(c, 1) for c in hit[0]))
        ERR[L] = max(ERR[L], err)
        files.setdefault(L, []).append(o2); tot[L] += len(o2.data.polygons)
    bm.free()
log("LOD faces full %d  L1 %d  L2 %d  L3 %d  (%.0fs)" % (tot[0], tot[1], tot[2], tot[3], time.time() - t0))
MKA = next(o for o in bpy.data.objects if o.name.startswith("MKA_") and "_lod" not in o.name)
MKB = next(o for o in bpy.data.objects if o.name.startswith("MKB_") and "_lod" not in o.name)
for L, obs in files.items():
    obs.sort(key=lambda o: o.name); h = len(obs) // 2
    for part, sub in (("a", obs[:h]), ("b", obs[h:])):   # two files per level: the upload limit is 20 MB
        f = "lod%d%s" % (L, part); sub = list(sub)
        for src_, nm in ((MKA, "MKA_" + f), (MKB, "MKB_" + f)):
            c = src_.copy(); c.data = src_.data.copy(); c.name = nm; bpy.context.scene.collection.objects.link(c); sub.append(c)
        for o in bpy.data.objects: o.select_set(o in sub)
        p = os.path.join(OUT, f + ".fbx")
        bpy.ops.export_scene.fbx(filepath=p, use_selection=True, apply_unit_scale=True, axis_forward='-Z', axis_up='Y',
                                 mesh_smooth_type='FACE', use_triangles=True, colors_type='SRGB', use_mesh_modifiers=False, add_leaf_bones=False, bake_anim=False)
        log("LOD EXPORT", f, len(sub), "objects", os.path.getsize(p) // 1024, "KB")
log("LOD done %.0fs" % (time.time() - t0))
