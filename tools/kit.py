"""Small modeling kit on top of Blender meshes. Axes: x right, y forward, z up, meters, z=0 is the ground."""
import bpy, bmesh, math, numpy as np
from mathutils import Vector, Matrix, Quaternion
TILE = dict(PAINT_WHITE=2.0, ROOF=2.8, FABRIC=.35, CHASSIS=1.5, CAB_GRAY=1.5, RUBBER=1.0, CANOPY=.8, ALUMINUM=1.0, FLOOR=1.0, SEAT=.8, LINING=2.0, VINYL=1.0, GREASE=1.5)

class Kit:
    def __init__(s): s.nodes = {}; s.parts = []; s.anims = {}; s.order = []
    def node(s, name, parent=None, at=(0, 0, 0)): s.nodes[name] = (parent, Vector(at)); s.order.append(name); return name
    def anim(s, name, targets): s.anims[name] = targets          # {node: f(t)->(Vector offset, Quaternion, Vector scale)}
    def add(s, node, mat, verts, faces, uv=None, bevel=0, seg=1, lod=2, angle=35, flip=False):
        me = bpy.data.meshes.new(node); me.from_pydata([tuple(v) for v in verts], [], [tuple(f)[::-1] if flip else tuple(f) for f in faces])
        if uv is not None and flip: uv = [u[::-1] for u in uv]
        ul = me.uv_layers.new(name='UVMap')
        if uv is not None:
            k = 0
            for f in uv:
                for u in f: ul.data[k].uv = u; k += 1
        bm = bmesh.new(); bm.from_mesh(me)
        if bevel: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=seg, profile=.6, affect='EDGES', clamp_overlap=True)
        if uv is None:
            T = TILE.get(mat, 1.0); L = bm.loops.layers.uv.verify(); bm.normal_update()
            for f in bm.faces:
                n = f.normal; a = max(range(3), key=lambda i: abs(n[i]))
                for l in f.loops:
                    c = l.vert.co; p = ((c.y if n.x < 0 else -c.y), c.z) if a == 0 else ((c.x if n.y < 0 else -c.x), c.z) if a == 1 else (c.x, c.y)
                    l[L].uv = (p[0]/T+.37, p[1]/T+.11)
        big = [f for f in bm.faces if len(f.verts) > 4]
        if big: bmesh.ops.triangulate(bm, faces=big)
        bm.to_mesh(me); bm.free(); me.polygons.foreach_set('use_smooth', [True]*len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(180 if bevel else angle)); me.update()
        if bevel: s.weighted(me)
        s.parts.append((node, mat, me, lod)); return me
    @staticmethod
    def weighted(me):
        """Normals weighted by face area: large faces stay flat and the narrow bevels between them catch the light like a real rounded edge."""
        n = np.zeros((len(me.vertices), 3)); fn = np.empty(len(me.polygons)*3); me.polygons.foreach_get('normal', fn); fn = fn.reshape(-1, 3); ar = np.empty(len(me.polygons)); me.polygons.foreach_get('area', ar)
        for f, q, a in zip(me.polygons, fn, ar): n[list(f.vertices)] += q*a
        l = np.linalg.norm(n, axis=1, keepdims=True); n = np.where(l > 1e-12, n/np.maximum(l, 1e-12), (0, 0, 1)); me.normals_split_custom_set_from_vertices(n.tolist())
    # --- primitives
    def loft(s, node, mat, loops, lod=1, angle=40, inward=False, cap=False, closed=True, uv=None):
        """Skin over a row of outlines with the same number of points each. cap closes both ends."""
        m = len(loops[0]); V = [Vector(p) for l in loops for p in l]; F = [(i*m+j, i*m+(j+1) % m, (i+1)*m+(j+1) % m, (i+1)*m+j) for i in range(len(loops)-1) for j in range(m if closed else m-1)]
        if cap: F += [tuple(range(m))[::-1], tuple(range(len(V)-m, len(V)))]
        c0 = sum(V, Vector())/len(V); mid = len(loops)//2; vol = 0          # turn the skin so that it faces away from the row of centers
        for i in range(len(loops)-1):
            c = sum((Vector(p) for p in loops[i]+loops[i+1]), Vector())/(2*m)
            for f in F[i*(m if closed else m-1):(i+1)*(m if closed else m-1)]:
                a, b, d, e = (V[q] for q in f); vol += (d-a).cross(e-b).dot((a+b+d+e)/4-c)
        s.add(node, mat, V, F, uv=uv, flip=(vol < 0) != inward, lod=lod, angle=angle)
    def sweep(s, node, mat, pts, r, seg=8, lod=1, closed=False, cap=True):
        """Round tube along a path, with mitered bends."""
        pts = [Vector(p) for p in pts]; n = len(pts); loops = []; ref = None
        for i, p in enumerate(pts):
            a = pts[i-1] if i or closed else p; b = pts[(i+1) % n] if i < n-1 or closed else p; t = (b-a).normalized()
            if ref is None: ref = t.orthogonal().normalized()
            ref = (ref-t*ref.dot(t)).normalized(); w = t.cross(ref); loops.append([p+ref*r*math.cos(2*math.pi*j/seg)+w*r*math.sin(2*math.pi*j/seg) for j in range(seg)])
        if closed: loops.append(loops[0])
        s.loft(node, mat, loops, lod, 60, cap=cap and not closed)
    @staticmethod
    def bend(pts, r, n=4):
        """Rounds the corners of a path for sweep()."""
        pts = [Vector(p) for p in pts]; o = [pts[0]]
        for a, b, c in zip(pts, pts[1:], pts[2:]):
            u = (a-b); v = (c-b); q = min(r, u.length*.48, v.length*.48); u = b+u.normalized()*q; v = b+v.normalized()*q
            for i in range(n+1): t = i/n; o.append(u*(1-t)**2+b*2*t*(1-t)+v*t*t)
        return o+[pts[-1]]
    @staticmethod
    def rrect(hx, hz, r, seg=4, cx=0, cz=0):
        o = []
        for x, z, a0 in ((hx-r, hz-r, 0), (-hx+r, hz-r, 90), (-hx+r, -hz+r, 180), (hx-r, -hz+r, 270)): o += [(cx+x+r*math.cos(math.radians(a0+90*i/seg)), cz+z+r*math.sin(math.radians(a0+90*i/seg))) for i in range(seg+1)]
        return o
    def box(s, node, mat, c, d, bevel=.01, rot=None, lod=2, seg=1):
        v = [Vector((sx*d[0]/2, sy*d[1]/2, sz*d[2]/2)) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
        if rot is not None: v = [rot @ p for p in v]
        v = [p+Vector(c) for p in v]; f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        s.add(node, mat, v, f, bevel=min(bevel, min(d)*.45), seg=seg, lod=lod)
    def cyl(s, node, mat, a, b, r, seg=16, r2=None, lod=2, caps=True, bevel=0):
        a = Vector(a); b = Vector(b); r2 = r if r2 is None else r2; q = (b-a).to_track_quat('Z', 'Y'); v = []
        for p, rr in ((a, r), (b, r2)): v += [p+q @ Vector((rr*math.cos(2*math.pi*i/seg), rr*math.sin(2*math.pi*i/seg), 0)) for i in range(seg)]
        f = [(i, (i+1) % seg, seg+(i+1) % seg, seg+i) for i in range(seg)]
        if caps: f += [tuple(range(seg))[::-1], tuple(range(seg, 2*seg))]
        s.add(node, mat, v, f, bevel=bevel, lod=lod)
    def lathe(s, node, mat, c, axis, prof, seg=32, lod=2, angle=35):
        """prof = [(axial, radius)], axis a unit vector"""
        c = Vector(c); q = Vector(axis).to_track_quat('Z', 'Y'); v = []; f = []; n = len(prof)
        for (a, r) in prof: v += [c+q @ Vector((r*math.cos(2*math.pi*i/seg), r*math.sin(2*math.pi*i/seg), a)) for i in range(seg)]
        for k in range(n-1): f += [(k*seg+i, k*seg+(i+1) % seg, (k+1)*seg+(i+1) % seg, (k+1)*seg+i) for i in range(seg)]
        s.add(node, mat, v, f, lod=lod, angle=angle)
    def pipe(s, node, mat, pts, r, seg=10, lod=1):
        for a, b in zip(pts, pts[1:]): s.cyl(node, mat, a, b, r, seg, lod=lod)
        for p in pts[1:-1]: s.sphere(node, mat, p, r, lod=lod)
    def sphere(s, node, mat, c, r, seg=10, lod=1): s.lathe(node, mat, c, (0, 0, 1), [(-r*math.cos(math.pi*i/6), max(1e-4, r*math.sin(math.pi*i/6))) for i in range(7)], seg, lod, 80)
    def prism(s, node, mat, poly, x0, x1, axis='x', bevel=.01, lod=2):
        """poly = [(y,z)] extruded along x, or [(x,z)] extruded along y"""
        mk = (lambda a, p: (a, p[0], p[1])) if axis == 'x' else (lambda a, p: (p[0], a, p[1])); n = len(poly)
        v = [mk(x0, p) for p in poly]+[mk(x1, p) for p in poly]; f = [tuple(range(n)), tuple(range(n, 2*n))[::-1]]+[(i, n+i, n+(i+1) % n, (i+1) % n) for i in range(n)]
        me = bpy.data.meshes.new('t'); me.from_pydata(v, [], f); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); f = [[w.index for w in q.verts] for q in bm.faces]; bm.free()
        s.add(node, mat, v, f, bevel=bevel, lod=lod)
    def quad(s, node, mat, p, uv, lod=1): s.add(node, mat, p, [(0, 1, 2, 3)], uv=[uv], lod=lod)
    # --- wall with rectangular holes. P(u, v, off) -> point, off is the depth behind the outer face
    def wall(s, node, P, us, vs, holes, thick, out, inn, reveal, uvf=None, flip=False, lod=2, glass=None, gdepth=.5, edges=True, inner_lod=1):
        holes = [tuple(round(q, 5) for q in h) for h in holes]
        us = sorted(set(round(u, 5) for u in list(us)+[h[i] for h in holes for i in (0, 1)])); vs = sorted(set(round(v, 5) for v in list(vs)+[h[i] for h in holes for i in (2, 3)]))
        inside = lambda u, v: any(h[0] < u < h[1] and h[2] < v < h[3] for h in holes); nu, nv = len(us), len(vs); idx = lambda i, j: i*nv+j
        cells = [(i, j) for i in range(nu-1) for j in range(nv-1) if not inside((us[i]+us[i+1])/2, (vs[j]+vs[j+1])/2)]
        V = [P(u, v, 0) for u in us for v in vs]; F = [(idx(i, j), idx(i+1, j), idx(i+1, j+1), idx(i, j+1)) for i, j in cells]
        uv = None if uvf is None else [[uvf(us[i], vs[j]), uvf(us[i+1], vs[j]), uvf(us[i+1], vs[j+1]), uvf(us[i], vs[j+1])] for i, j in cells]
        s.add(node, out, V, F, uv=uv, flip=flip, lod=lod, angle=30)
        if inn: s.add(node, inn, [P(u, v, thick) for u in us for v in vs], F, flip=not flip, lod=inner_lod, angle=30)
        rects = list(holes)+([(us[0], us[-1], vs[0], vs[-1])] if edges else [])
        for k, (a, b, c, d) in enumerate(rects):
            un = [u for u in us if a <= u <= b]; vn = [v for v in vs if c <= v <= d]; ring = [(u, c) for u in un]+[(b, v) for v in vn[1:]]+[(u, d) for u in un[-2::-1]]+[(a, v) for v in vn[-2:0:-1]]
            n = len(ring); V = [P(u, v, 0) for u, v in ring]+[P(u, v, thick) for u, v in ring]; F = [(i, n+i, n+(i+1) % n, (i+1) % n) for i in range(n)]
            s.add(node, reveal, V, F, flip=not flip if k < len(holes) else flip, lod=1)
        if glass:
            for (a, b, c, d) in holes: s.add(node, glass, [P(a, c, thick*gdepth), P(b, c, thick*gdepth), P(b, d, thick*gdepth), P(a, d, thick*gdepth)], [(0, 1, 2, 3)], flip=flip, lod=2)
    def gasket(s, node, P, h, r, mat='RUBBER', w=.03, up=.012, depth=.04, flip=False, seg=5, ro=None):
        a, b, c, d = h
        def rr(m, r):
            o = []
            for cx, cy, a0 in ((b+m-r, d+m-r, 0), (a-m+r, d+m-r, 90), (a-m+r, c-m+r, 180), (b+m-r, c-m+r, 270)): o += [(cx+r*math.cos(math.radians(a0+90*i/seg)), cy+r*math.sin(math.radians(a0+90*i/seg))) for i in range(seg+1)]
            return o
        ro = ro or min(r+w*.6, 3.2*w)      # tight enough outside to hide the square corner of the hole
        loops = [(rr(w, ro), 0), (rr(w*.8, ro-w*.1), -up), (rr(-w*.25, r), -up), (rr(-w*.5, r), 0), (rr(-w*.5, r), depth)]; n = len(loops[0][0]); V = [P(u, v, o) for l, o in loops for u, v in l]; F = []
        for k in range(len(loops)-1): F += [(k*n+i, k*n+(i+1) % n, (k+1)*n+(i+1) % n, (k+1)*n+i) for i in range(n)]
        s.add(node, mat, V, F, flip=flip, lod=1, angle=50)
    def bridge(s, node, mat, A, B, ya, yb, c, flip=False, lod=2):
        """Fill between closed outlines A (at y=ya) and B (at y=yb), both star shaped around c. Points are (x,z)."""
        def ang(p): return math.atan2(p[1]-c[1], p[0]-c[0])
        def ray(poly, t):
            d = (math.cos(t), math.sin(t)); best = 0
            for p, q in zip(poly, poly[1:]+poly[:1]):
                ex, ez = q[0]-p[0], q[1]-p[1]; den = d[0]*ez-d[1]*ex
                if abs(den) < 1e-12: continue
                px, pz = p[0]-c[0], p[1]-c[1]; r = (px*ez-pz*ex)/den; w = (px*d[1]-pz*d[0])/den
                if r > 0 and -1e-6 <= w <= 1+1e-6: best = max(best, r)
            return (c[0]+d[0]*best, c[1]+d[1]*best)
        T = sorted(set(round(ang(p), 5) for p in A+B)); n = len(T); V = [(x, ya, z) for x, z in (ray(A, t) for t in T)]+[(x, yb, z) for x, z in (ray(B, t) for t in T)]
        s.add(node, mat, V, [(i, (i+1) % n, n+(i+1) % n, n+i) for i in range(n)], flip=flip, lod=lod)

    def turned_copy(s, names, suffix):
        """Copies nodes, parts and animations turned half way around the vertical axis."""
        H = Quaternion((0, 0, 1), math.pi); R = H.to_matrix().to_4x4(); names = [n for n in s.order if n in names]
        for n in names: p, at = s.nodes[n]; s.node(n+suffix, p+suffix if p in names else p, H @ at)
        for n, m, me, l in list(s.parts):
            if n in names: c = me.copy(); c.transform(R); s.parts.append((n+suffix, m, c, l))
        for t in s.anims.values():
            for n in [n for n in t if n in names]: t[n+suffix] = lambda x, f=t[n]: (H @ f(x)[0], H @ f(x)[1] @ H.inverted(), f(x)[2])
    # --- pose evaluation (previews and checks)
    def pose(s, state):
        loc = {n: (Vector((0, 0, 0)), Quaternion(), Vector((1, 1, 1))) for n in s.nodes}
        for a, t in state.items():
            for n, f in s.anims.get(a, {}).items(): loc[n] = f(t)
        W = {}
        for n in s.order:
            p, at = s.nodes[n]; o = at-(s.nodes[p][1] if p else Vector()); d, q, sc = loc[n]
            W[n] = (W[p] if p else Matrix()) @ (Matrix.Translation(o+d) @ q.to_matrix().to_4x4() @ Matrix.Diagonal((*sc, 1)))
        return W
