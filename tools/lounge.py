"""Shared assemblies for both lounge types. s = distance back from the body front, y = L/2 - s."""
import math
from mathutils import Vector, Quaternion, Matrix
from kit import Kit
from cabin import Cabin

X = Vector((1, 0, 0)); Y = Vector((0, 1, 0)); Z = Vector((0, 0, 1)); O = Vector((0, 0, 0)); I = Quaternion(); ONE = Vector((1, 1, 1))
rot = lambda ax, deg: Quaternion(ax, math.radians(deg))
mrot = lambda deg, ax: Matrix.Rotation(math.radians(deg), 3, ax)

TEXTURED = ("PAINT_WHITE", "CHASSIS", "CAB_GRAY", "RUBBER", "CANOPY", "ALUMINUM", "FLOOR", "SEAT", "LINING", "FABRIC", "ROOF", "VINYL", "GREASE", "PM_SIDE", "ML_SIDE")
MATS = {m: dict(tex=m) for m in TEXTURED}
MATS.update(
    DECALS=dict(tex="DECALS", blend=1, decal=1, metal=0.0),
    CONSOLE=dict(tex="CONSOLE", emistex=1, emissive=[1, 1, 1]),
    GLASS=dict(color=[.020, .028, .028, .72], metal=0.0, rough=.04, blend=1),
    CABGLASS=dict(color=[.035, .05, .05, .30], metal=0.0, rough=.04, blend=1),
    MIRROR=dict(color=[.85, .87, .88, 1], metal=1.0, rough=.03),
    L_WHITE=dict(color=[.8, .8, .78, 1], metal=0.0, rough=.12, emissive=[8, 7.6, 6.6]),
    L_AMBER=dict(color=[.75, .28, .02, 1], metal=0.0, rough=.18, emissive=[7, 2.4, .1]),
    L_RED=dict(color=[.5, .015, .015, 1], metal=0.0, rough=.18, emissive=[6, .12, .08]),
    L_CABIN=dict(color=[.85, .85, .8, 1], metal=0.0, rough=.5, emissive=[2.6, 2.4, 2.0]),
    BLACK=dict(color=[.02, .02, .022, 1], metal=0.0, rough=.45),
    SAFETY_RED=dict(color=[.42, .012, .012, 1], metal=0.0, rough=.32),
    WHITE=dict(color=[.80, .80, .78, 1], metal=0.0, rough=.4),
    CREAM=dict(color=[.60, .585, .53, 1], metal=0.0, rough=.42),
    L_SIGN=dict(color=[.60, .20, .01, 1], metal=0.0, rough=.4, emissive=[9, 3.4, .15]),
    NEEDLE=dict(color=[.9, .25, .05, 1], metal=0.0, rough=.5, emissive=[.5, .12, .02]))

# decal atlas cells: u0, u1, v0, v1
CELL = dict(ML_NUM=(0, .5, .75, 1), ML_CODE=(.5, .75, .75, 1), PM_NUM=(.75, 1, .75, 1), CAUTION=(0, .25, .625, .75),
            PM_CODE=(.25, .5, .625, .75), WARN=(.5, .625, .09375, .3125), PM_BIG=(.2734, .4766, .625, .75), KEEP50=(0, .5, .1875, .3125), CHECK=(.625, 1, .2421875, .3046875), SCUFF=(.625, 1, .125, .234375), TAPE=(.625, 1, .63, .745),
            ML_RED=(0, .25, .375, .625), STAND=(0, .25, .3125, .375), PM_PLATE=(.375, .875, .5, .625), ML_PLATE=(.375, .875, .359375, .484375))


class Base(Kit, Cabin):
    inner = 'LINING'; frames = 'RUBBER'; on_body = (); two_cabs = False; visor = (1.0, .45, 4.0)      # visor: forward and up from the eye, then the cab's ceiling height

    def __init__(k, D):
        super().__init__(); k.D = D; k.beacons = []; k.heads = []
        k.node('BODY'); k.node('CHASSIS')
        k.anim('IADML_LIFT', {'CHASSIS': lambda t: (Vector((0, 0, -D.lift*t)), I, ONE)})
        k.build(); k.wheels(); k.cockpit(); k.emitters()

    def y(k, s): return k.D.L/2-s

    def decal(k, node, c, right, w, h, cell, up=Z):
        """right = the viewer's right hand direction, so text never mirrors."""
        c = Vector(c); r = Vector(right).normalized()*w/2; u = Vector(up).normalized()*h/2; u0, u1, v0, v1 = CELL[cell]
        k.quad(node, 'DECALS', [c-r-u, c+r-u, c+r+u, c-r+u], [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])

    def ring(k, mat, A, B, ya, yb, c, face, node='BODY'):
        """front/rear: annulus with B inside A. out/in: tube surface seen from outside or inside."""
        k.bridge(node, mat, A, B, ya, yb, c, flip=dict(front=True, rear=False, out=yb > ya)[face] if face != 'in' else yb < ya)

    def end_wall(k, out, opening, s, c, end):
        """Inside face of the wall around the end doors. Its outer edge lies within the thickness of the side walls and the roof."""
        k.bridge('BODY', k.inner if k.D.kind == 'PM' else 'LINING', [(x*.985, c[1]+(z-c[1])*.985) for x, z in out], opening, k.y(s), k.y(s), c, flip=end < 0)

    def trim(k, P, h, r, thick, flip, mat='RUBBER'): k.gasket('BODY', lambda u, v, o: P(u, v, thick-o), h, r, mat, w=.024, up=.008, depth=thick*.5, flip=not flip, seg=4)    # the same frame seen from inside

    def lamp(k, node, mat, c, axis, r, housing='CHASSIS', depth=.06, seg=16):
        c = Vector(c); a = Vector(axis).normalized()
        k.lathe(node, mat, c, a, [(0, r*.93), (r*.16, r*.8), (r*.26, r*.45), (r*.3, .001)], seg, 1, 60)
        k.lathe('BODY' if node in k.on_body else 'CHASSIS', housing, c, a, [(-depth, .001), (-depth, r*.8), (-.01, r*1.06), (.012, r*1.06), (.012, r*.93), (0, r*.9)], seg, 1)

    def beacon(k, x, s, z):
        c = (x, k.y(s), z); k.beacons.append((x, k.y(s), z+.25))
        k.lathe('BODY', 'BLACK', c, Z, [(0, .12), (.055, .12), (.055, .08)], 16, 1)
        k.lathe('LT_BEACON', 'L_AMBER', (x, k.y(s), z+.05), Z, [(0, .085), (.12, .08), (.155, .05), (.165, .001)], 16, 1, 50)

    def emitters(k):
        """Empty nodes that carry the simulator's light sources."""
        for i, c in enumerate(k.heads): k.node(f'LGT_HEAD_{i}', 'BODY' if 'LT_HEAD' in k.on_body else 'CHASSIS', c)
        for i, c in enumerate(k.beacons): k.node(f'LGT_BEACON_{i}', 'BODY', c)
        for i in range(3): k.node(f'LGT_CABIN_{i}', 'BODY', (0, k.D.L*(.3-.3*i), k.D.z1-.45))

    # ---- body shell
    def shell(k, prof, roof, sidemat, two_sided_atlas):
        D = k.D; L = D.L; y = k.y; zs = [p[0] for p in prof]

        def hw(z):
            for (za, a), (zb, b) in zip(prof, prof[1:]):
                if z <= zb+1e-9: return a+(b-a)*(z-za)/(zb-za)
            return prof[-1][1]
        k.hw = hw; holes = list(D.windows)+([D.tall] if D.tall else []); v = lambda z: (z-D.z0)/(D.z1-D.z0)
        for sd in (1, -1):
            P = lambda s, z, o, sd=sd: Vector((sd*(hw(z)-o), y(s), z))
            if two_sided_atlas: uv = (lambda s, z: ((L-s)/L, .5+.5*v(z))) if sd > 0 else (lambda s, z: (s/L, .5*v(z)))
            else: uv = lambda s, z: ((L-s)/L, v(z))                                # both sides show the same sheet, mirrored: the slanted plate belongs to the front end
            k.wall('BODY', P, [0, L], zs, holes, .07, sidemat, k.inner, 'RUBBER', uv, flip=sd > 0, glass='GLASS', gdepth=.30)
            for h in holes:
                r = .16 if h is D.tall else .035 if k.frames != 'RUBBER' else .075
                if h is D.tall: k.corners(P, h, r, sd > 0); k.gasket('BODY', P, h, r, 'PAINT_WHITE', flip=sd > 0, w=.065, up=.016, seg=7); k.gasket('BODY', P, tuple(a+b for a, b in zip(h, (.008, -.008, .008, -.008))), r-.008, 'RUBBER', flip=sd > 0, w=.014, up=.019, seg=7, ro=r+.004)
                else: k.gasket('BODY', P, h, r, k.frames, flip=sd > 0, w=.028 if k.frames != 'RUBBER' else .018, up=.006, seg=5)
                k.trim(P, h, r, .07, sd > 0, 'ALUMINUM' if k.frames != 'RUBBER' else 'BLACK')
        full = [(-x, z) for x, z in roof]+[(x, z) for x, z in roof[::-1]][1:]; n = 9; m = len(full)
        V = [(x, y(L*i/n), z) for i in range(n+1) for x, z in full]
        k.add('BODY', 'ROOF', V, [(i*m+j, (i+1)*m+j, (i+1)*m+j+1, i*m+j+1) for i in range(n) for j in range(m-1)], angle=25)
        b = prof[0][1]; k.add('BODY', 'CHASSIS', [(-b, y(0), D.z0), (b, y(0), D.z0), (b, y(L), D.z0), (-b, y(L), D.z0)], [(0, 1, 2, 3)])
        for i in range(12): k.box('BODY', 'CHASSIS', (0, y(.7+i*(L-1.4)/11), D.z0-.05), (b*1.9, .09, .11), lod=1)
        return [(p[1], p[0]) for p in prof]+list(roof[1:])+[(-x, z) for x, z in roof[-2:0:-1]]+[(-p[1], p[0]) for p in prof[::-1]]

    def corners(k, P, h, r, flip):
        """Fills the square corners of a hole behind a round frame, inside and outside."""
        for cx, cy, x, z, a0 in ((h[1]-r, h[3]-r, h[1], h[3], 0), (h[0]+r, h[3]-r, h[0], h[3], 90), (h[0]+r, h[2]+r, h[0], h[2], 180), (h[1]-r, h[2]+r, h[1], h[2], 270)):
            p = [(x, z)]+[(cx+r*math.cos(math.radians(a0+15*i)), cy+r*math.sin(math.radians(a0+15*i))) for i in range(7)]
            for o, m, f in ((0, 'PAINT_WHITE', flip), (.07, k.inner, not flip)): k.add('BODY', m, [P(u, q, o) for u, q in p], [(0, i+1, i+2) for i in range(6)], flip=f, lod=1)

    def interior(k, s0, s1, benches, lamps, rails, poles, gap=()):
        """Floor, ceiling, benches, poles and rails. s0, s1 = ends of the ceiling; rails and poles stand at +-x."""
        D = k.D; L = D.L; c = D.z1-.20; y = k.y; B = 'BODY'; wall = D.HW-.085; k.node('LT_CABIN', B)
        k.box(B, 'FLOOR', (0, y(L/2), D.floor-.02), ((k.hw(D.floor-.04)-.028)*2, L-.35, .04), bevel=0, lod=1)
        k.ceiling(s0, s1, c, k.hw(c+.03)-.075, lamps, gap)
        for sd in (-1, 1):
            k.box(B, 'BLACK', (sd*(k.hw(D.floor+.02)-.082), y(L/2), D.floor+.05), (.026, L-.4, .12), .004, mrot(sd*math.degrees(math.atan2(k.hw(D.floor+.11)-k.hw(D.floor), .11)), 'Y'), 1)                       # skirting and the molding under the ceiling
            k.box(B, 'CREAM' if D.kind == 'ML' else 'BLACK', (sd*(k.hw(c-.05)-.085), y(L/2), c-.035), (.035, L-.4, .07), .012, lod=1)
            for a, b, e in benches: k.bench(sd, a, b, wall, e)
            for x, a, b in rails: k.rail(sd*x, a, b, c-.17, c)
            for x, ss in poles: [k.pole(sd*x, y(q), c, c-.17 if any(abs(r[0]-x) < .01 and r[1] < q < r[2] for r in rails) else None) for q in ss]

    # ---- bi-fold doors: hinge at the outer edge, folding inward. end = +1 front, -1 rear
    def bifold(k, nm, xo, xi, z0, z1, s, end, mat, holes, sd):
        w = (xo-xi)/2; yy = k.y(s); flip = sd*end > 0
        a = k.node(nm+'_A', 'BODY', (sd*xo, yy, z0)); b = k.node(nm+'_B', a, (sd*(xo-w), yy, z0)); g = .004/w
        for nd, x1, x0 in ((a, xo, xo-w), (b, xo-w, xi)):
            P = lambda u, z, o, x0=x0, x1=x1: Vector((sd*(x0+(x1-x0)*u), yy-end*o, z))
            k.wall(nd, P, [g, 1-g], [z0+.005, z1-.005], holes, .045, mat, 'CREAM', 'RUBBER', flip=flip, glass='GLASS')
            for h in holes: k.gasket(nd, P, h, .03, 'RUBBER', flip=flip, w=.014, up=.005, seg=3); k.gasket(nd, lambda u, z, o, P=P: P(u, z, .045-o), h, .03, 'BLACK', flip=not flip, w=.02, up=.005, depth=.02, seg=3)
        k.cyl(a, 'ALUMINUM', (sd*(xo-w+.10), yy+end*.05, z0+.80), (sd*(xo-w+.10), yy+end*.05, z0+1.35), .011, 8, lod=1)
        zm, h, yd = (z0+z1)/2, z1-z0-.012, yy-end*.0225                       # rubber seals: hinge side, fold and closing edge
        k.box('BODY', 'RUBBER', (sd*(xo+.008), yd, zm), (.036, .030, h), .004, lod=1); k.box(a, 'RUBBER', (sd*(xo-w), yd+end*.002, zm), (.062, .056, h), .006, lod=1); k.box('BODY', 'RUBBER', (sd*xi, yd-end*.031, zm), (.030, .012, h), .003, lod=1)
        turn = sd*end
        return {a: lambda t: (O, rot(Z, turn*84*t), ONE), b: lambda t: (O, rot(Z, -turn*168*t), ONE)}

    def swing(k, nm, xo, xi, z0, z1, s, end, mat, hole, sd, proud=0):
        """Single leaf that opens inward, hinged at its outer edge."""
        yy = k.y(s); flip = sd*end < 0; a = k.node(nm+'_A', 'BODY', (sd*xo, yy, z0)); w = xo-xi; P = lambda u, z, o: Vector((sd*(xo-u), yy-end*o, z)); h = [hole] if hole else []
        k.wall(a, P, [.006, w-.006], [z0+.006, z1-.006], h, .05, mat, 'CREAM', 'RUBBER', flip=flip, glass='GLASS')
        for q in h:
            k.gasket(a, P, q, .10, 'RUBBER', flip=flip, w=.018, up=.006, seg=6); k.gasket(a, lambda u, z, o: P(u, z, .05-o), q, .10, 'BLACK', flip=not flip, w=.024, up=.006, depth=.025, seg=6)
            for o in (-.028, .078): k.cyl(a, 'ALUMINUM', P(q[0]-.03, q[2]+(q[3]-q[2])*.45, o), P(q[1]+.03, q[2]+(q[3]-q[2])*.45, o), .013, 10, lod=1); [k.cyl(a, 'ALUMINUM', P(u, q[2]+(q[3]-q[2])*.45, o), P(u, q[2]+(q[3]-q[2])*.45, .025), .009, 8, lod=1) for u in (q[0]-.028, q[1]+.028)]
        yd = yy-end*.025; h = z1-z0
        for x in (xo+.004, xi-.004): k.box('BODY', 'RUBBER', (sd*x, yd, (z0+z1)/2), (.024, .036, h), .004, lod=1)
        for z in (z0+.25, z1-.25): k.cyl('BODY', 'ALUMINUM', (sd*(xo+.012), yy+end*.012, z-.05), (sd*(xo+.012), yy+end*.012, z+.05), .012, 10, lod=1)
        return {a: lambda t: (O, rot(Z, sd*end*88*t), ONE)}

    # ---- driver's cab: one skin that wraps around the front corners. front/back are s values measured from that end
    def cab(k, front, back, half, zprof, shield, side, mat, end=1, r=.08, sky=None, wiper_top=False):
        """zprof = [(height, how far the front lies back there)]. shield = (half width, z0, z1), side = (s0, s1, z0, z1), sky = window in the sloping part above the windshield."""
        Lb = k.D.L; y = lambda s: end*(Lb/2-s); z0, z1 = zprof[0][0], zprof[-1][0]; q = half-r; arc = r*math.pi/2; depth = back-front-r; ul = q+arc+depth; B = 'BODY'

        def back_at(z):
            for (za, a), (zb, b) in zip(zprof, zprof[1:]):
                if z <= zb+1e-9: return a+(b-a)*(z-za)/(zb-za)
            return zprof[-1][1]
        yf = lambda z: y(front)-end*back_at(z)

        def P(u, z, o):
            a = abs(u); sg = 1 if u >= 0 else -1; f = yf(z)
            if a <= q: return Vector((u, f-end*o, z))
            if a <= q+arc+1e-9: t = (a-q)/r; return Vector((sg*(q+(r-o)*math.sin(t)), f-end*(r-(r-o)*math.cos(t)), z))
            t = (a-q-arc)/depth; f -= end*r; return Vector((sg*(half-o), f+(y(back)-f)*t, z))
        us = [q+arc*i/5 for i in range(6)]; us = [-ul]+[-u for u in us[::-1]]+us+[ul]; at = lambda s: q+arc+s-front-r
        panes = [(-shield[0], shield[0], shield[1], shield[2])]+[(sg*at(side[(1-sg)//2]), sg*at(side[(1+sg)//2]), side[2], side[3]) for sg in (-1, 1)]+([sky] if sky else [])
        k.wall(B, P, us, [z for z, _ in zprof], panes, .05, mat, 'LINING', 'RUBBER', flip=end > 0, glass='CABGLASS', edges=False)
        for h in panes: k.gasket(B, P, h, .075, w=.014 if wiper_top else .020, up=.006, flip=end > 0, seg=6); k.trim(P, h, .075, .05, end > 0, 'BLACK')
        for z, m, up in ((z1, mat, 1), (z0, mat, 0), (z1-.035, 'LINING', 0)):
            V = [P(u, z, 0 if m == mat else .01) for u in us]; k.add(B, m, V, [tuple(range(len(V)))], flip=(end > 0) == bool(up))
        # wall toward the passengers, with a window in the driver's door
        fl = k.D.floor; top = k.D.z1-.20; R = lambda u, z, o: Vector((u, y(back)+end*o, z)); h = (-.22, .22, fl+1.10, fl+1.88)
        k.wall(B, R, [-half-.004, half+.004], [fl, top], [h], .05, 'LINING', 'LINING', 'RUBBER', flip=end < 0, glass='GLASS'); k.gasket(B, R, h, .03, 'BLACK', flip=end < 0, w=.022, up=.006); k.trim(R, h, .03, .05, end < 0, 'BLACK'); k.cab_door(y(back), -end, top)
        # wiper: parked along the edge of the windshield so that it does not block the view
        w = 'WIPER_F' if end > 0 else 'WIPER_R'; n = P(0, shield[2], 0)-P(0, shield[1], 0); up = n.normalized(); n = Vector((0, end*n.z, -end*n.y)).normalized(); X1 = Vector((end, 0, 0))
        if wiper_top:                                          # two long arms from the middle of the upper edge, with the blade hanging at their end. Parked at one side
            a = P(0, shield[2]+.050, -.030); k.node(w, B, a); D = lambda g: (X1*math.sin(math.radians(g))-up*math.cos(math.radians(g))); g0 = 47; ln = .60; e = a+D(g0)*ln; bl = D(20)
            for o in (-.014, .014): k.sweep(w, 'BLACK', [a+X1*o, a+X1*o+D(g0)*(ln*.5)+n*.014, e+X1*o*.4+n*.004], .0055, 6)
            k.cyl(w, 'BLACK', a-n*.020, a+n*.020, .022, 14, lod=1); q = Matrix((X1*bl.dot(-up)+up*bl.dot(X1), -bl, n)).transposed(); q = Matrix(((-bl).cross(n), -bl, n)).transposed(); k.box(w, 'BLACK', e-n*.012, (.014, .52, .018), .004, q, 1); k.box(w, 'RUBBER', e-n*.022, (.007, .52, .012), .001, q, 1)
            k.lathe(B, 'BLACK', a-n*.03, n, [(-.02, .036), (.004, .034), (.016, .022), (.018, .001)], 16, 1); k.anims.setdefault('IADML_WIPER', {})[w] = lambda t: (O, rot(n, 80*t), ONE); return
        a = P(-end*shield[0]*.55, shield[1]-.03, -.038); k.node(w, B, a); r1 = min(shield[0]*1.35, shield[2]-shield[1]-.03)
        k.sweep(w, 'BLACK', [a, a+X1*(r1*.35)+n*.012, a+X1*(r1*.70)+n*.004], .0075, 6); k.cyl(w, 'BLACK', a-n*.012, a+n*.016, .020, 12, lod=1)
        c = a+X1*(r1*.70)-n*.012; k.box(w, 'BLACK', c, (r1*.60, .012, .016), .003, lod=1); k.box(w, 'RUBBER', c-n*.010, (r1*.60, .014, .006), .001, lod=1); k.lathe(B, 'BLACK', a-n*.03, n, [(-.01, .034), (.006, .032), (.018, .02), (.02, .001)], 16, 1)
        k.anims.setdefault('IADML_WIPER', {})[w] = lambda t: (O, rot(n, -end*100*t), ONE)

    def mirror(k, sd, s, z, hw, out, end=1, reach=.55, brace=True):
        """Flat mirror with a round one above and below, on two braced arms."""
        y = k.y(s); B = 'BODY'; A = 'ALUMINUM'; x = sd*(hw+out); f = Vector((x, y+end*reach, z+.35)); tilt = mrot(sd*end*-9, 'Z')
        for dz in (-.40, .40):
            p = [(sd*(hw-.02), y, z+.35+dz), (sd*(hw+.10), y+end*.06, z+.35+dz), f+Vector((0, 0, dz*1.02))]; k.sweep(B, A, k.bend(p, .08), .013, 8); k.box(B, A, (sd*(hw+.004), y, z+.35+dz), (.014, .20, .07), .004, lod=1)
        if brace: k.sweep(B, A, [(sd*(hw+.09), y+end*.05, z+.75), f.lerp(Vector((sd*hw, y, z+.35)), .45)+Vector((0, 0, .02)), (sd*(hw+.09), y+end*.05, z-.05)], .008, 6)
        k.cyl(B, A, f-Vector((0, 0, .56)), f+Vector((0, 0, .56)), .012, 10, lod=1)
        c = f+Vector((0, end*.02, 0)); k.box(B, 'WHITE' if k.D.kind == 'PM' else A, c, (.20, .075, .62), .030, tilt, 2, 4); k.box(B, 'BLACK', c-tilt @ Vector((0, end*.024, 0)), (.186, .012, .585), .004, tilt, 1); k.box(B, 'MIRROR', c-tilt @ Vector((0, end*.030, 0)), (.166, .006, .565), .002, tilt, 1)
        for dz in (-.47, .47):
            g = f+Vector((0, 0, dz)); k.lathe(B, 'BLACK' if k.D.kind == 'PM' else A, g, (0, end, 0), [(-.010, .098), (-.005, .102), (.005, .102), (.009, .097), (.013, .060), (.015, .001)], 26, 1, 50); k.lathe(B, 'MIRROR', g-Vector((0, end*.010, 0)), (0, -end, 0), [(0, .096), (.004, .070), (.007, .038), (.008, .001)], 26, 1, 70)

    def axles(k):
        D = k.D; C = 'CHASSIS'; r = D.tire_r
        for s in (D.axle_f, D.axle_r):
            y = k.y(s); k.cyl(C, C, (-D.track+.42, y, r), (D.track-.42, y, r), .10, 16)
            k.lathe(C, C, (0, y, r), Y, [(-.30, .05), (-.26, .16), (-.12, .25), (.12, .25), (.24, .14), (.40, .07)], 20)
            for sd in (-1, 1):
                k.prism(C, C, [(y-.10, r-.14), (y+.10, r-.14), (y+.16, r+.28), (y-.16, r+.28)], sd*(D.track-.62), sd*(D.track-.44), bevel=.02)
                for dy in (-.34, .34):
                    k.cyl(C, C, (sd*.95, y+dy, r-.02), (sd*.95, y+dy, r+.42), .035, 10, lod=1)
                    for j in range(7): k.lathe(C, 'CAB_GRAY', (sd*.95, y+dy, r+.02+j*.055), Vector((0, .25, 1)).normalized(), [(-.013, .085), (0, .098), (.013, .085), (0, .072), (-.013, .085)], 14, 1, 80)
                k.box(C, C, (sd*.95, y, r-.02), (.16, .92, .10), .02); k.cyl(C, 'ALUMINUM', (sd*.40, y-.42, r+.05), (sd*(D.track-.50), y-.36, r+.05), .032, 10, lod=1)

    LUGS, LUG_ANGLE, LUG_W, LUG_H = 30, 22, .112, .024; spokes = True; rims = 'CAB_GRAY'; hub_rear = False; ribs = False

    def wheels(k):
        D = k.D; r, w = D.tire_r, D.tire_w; steer = {'F': {}, 'R': {}}; spin = {}; h = w/2; rim = r*.54
        for ax, s in (('F', D.axle_f), ('R', D.axle_r)):
            for sd, nm in ((-1, 'L'), (1, 'R')):
                spokes = k.spokes and not (k.hub_rear and ax == 'R'); at = (sd*D.track, k.y(s), r); a = k.node(f'STEER_{ax}{nm}', 'CHASSIS', at); n = k.node(f'WHEEL_{ax}{nm}', a, at); c = Vector(at); o = Vector((sd, 0, 0))
                k.lathe(n, 'RUBBER', c, o, [(-h*.78, rim), (-h*.90, rim+.03), (-h*.97, rim+.09), (-h, r*.80), (-h*.95, r*.90), (-h*.84, r*.955), *([(-h*.62, r*.988), *[(h*(q+o), r*(.996-d)) for q in (-.36, 0, .36) for o, d in ((-.045, 0), (-.030, .022), (.030, .022), (.045, 0))], (h*.62, r*.988)] if k.ribs else [(-h*.60, r*.968), (h*.60, r*.968)]), (h*.84, r*.955), (h*.95, r*.90), (h, r*.80), (h*.985, r*.745), (h*.992, r*.735), (h*.97, rim+.09), (h*.90, rim+.03), (h*.78, rim)], 56, 2, 50)
                for i in range(0 if k.ribs else k.LUGS):
                    for sg in (-1, 1):
                        an = 2*math.pi*(i+(.5 if sg > 0 else 0))/k.LUGS; R = Matrix.Rotation(an, 3, 'X'); q = R @ mrot(sg*k.LUG_ANGLE, 'Z')
                        k.box(n, 'RUBBER', c+R @ Vector((sg*h*.47, 0, r*.980)), (h*.84, k.LUG_W, k.LUG_H), .010, q, 1)
                        k.box(n, 'RUBBER', c+R @ (Vector((sg*h*.925, sg*sg*.0, r*.915))+Vector((0, math.tan(math.radians(k.LUG_ANGLE))*h*.44, 0))), (.030, k.LUG_W*.8, r*.085), .008, R @ mrot(sg*14, 'Y'), 1)
                # rim: lock ring, dished well, spokes or a plain disc, hub
                k.lathe(n, k.rims, c, o, [(h*.76, rim*1.01), (h*.90, rim*1.005), (h*.93, rim*.965), (h*.88, rim*.93), (h*.70, rim*.905), (h*.66, rim*.88), (h*.20, rim*.85)], 48, 2, 40)
                k.lathe(n, 'CHASSIS', c, o, [(h*.20, rim*.86), (h*.14, rim*.5), (h*.14, .001)], 32, 2, 40)
                if spokes:
                    for i in range(10):
                        an = 2*math.pi*(i+.5)/10; R = Matrix.Rotation(an, 3, 'X'); k.box(n, k.rims, c+R @ Vector((sd*h*.36, 0, rim*.63)), (h*.16, .052, rim*.52), .010, R @ mrot(sd*-16, 'Y'), 1, 2)
                else: k.lathe(n, k.rims, c, o, [(h*.22, rim*.85), (h*.34, rim*.74), (h*.34, rim*.56), (h*.46, rim*.45), (h*.46, rim*.38)], 40, 1, 40)
                if k.ribs:                                                                                                                    # pale ring with a circle of bolts
                    k.lathe(n, 'ALUMINUM', c, o, [(h*.40, rim*.86), (h*.62, rim*.84), (h*.64, rim*.80), (h*.62, rim*.62), (h*.40, rim*.60)], 44, 1, 40)
                    for i in range(18): an = 2*math.pi*i/18; p = c+Vector((sd*h*.632, rim*.72*math.cos(an), rim*.72*math.sin(an))); k.cyl(n, 'CHASSIS', p, p+o*.020, .017, 6, lod=1)
                k.lathe(n, k.rims, c, o, [(h*.34, rim*.46), (h*.56, rim*.45), (h*.58, rim*.42), (h*.58, rim*.27), (h*.84, rim*.245), (h*.87, rim*.21), (h*.88, .001)], 36, 2, 40)
                k.lathe(n, 'CHASSIS', c, -o, [(h*.78, rim*1.01), (h*.88, rim), (h*.70, rim*.93), (h*.2, rim*.9), (h*.25, .001)], 32, 1, 28)
                for i in range(10):
                    an = 2*math.pi*i/10; p = c+Vector((sd*h*.575, rim*.355*math.cos(an), rim*.355*math.sin(an))); k.cyl(n, 'ALUMINUM', p, p+o*.026, .0135, 6, lod=1); k.cyl(n, 'CHASSIS', p, p+o*.006, .021, 12, lod=1)
                if not spokes: k.box(n, 'ALUMINUM', c+o*(h*.90), (.018, rim*(1.05 if k.ribs else .72), .050), .006, lod=1, seg=2)                       # the pale bar across the hub
                k.sweep(n, 'BLACK', [c+Vector((sd*h*.70, rim*.80, .02)), c+Vector((sd*h*.86, rim*.76, .02))], .007, 6)
                steer[ax][a] = lambda t: (O, rot(Z, -35*(2*t-1)), ONE); spin[n] = lambda t: (O, rot(X, -360*t), ONE)
        k.anim('IADML_STEER_F', steer['F']); k.anim('IADML_STEER_R', steer['R']); k.anim('IADML_WHEEL', spin)

    # ---- driver's station (interior model)
    def cockpit(k):
        e = k.eye; fz = k.cabfloor; n = k.node('CKPT'); q = mrot(38, 'X'); c = e+Vector((0, .60, -.62-k.dashdrop)); T = lambda p: c+q @ Vector(p)
        k.box(n, 'CAB_GRAY', T((0, 0, -.05)), (1.16, .46, .10), .028, q, 1, 4); k.box(n, 'CAB_GRAY', (0, c.y+.10, (fz+c.z-.1)/2), (1.10, .16, c.z-.1-fz), .02, lod=1)
        k.box(n, 'BLACK', T((-.3475, .10, -.003)), (.408, .222, .016), .007, q, 1, 2); k.box(n, 'BLACK', T((.359, .079, -.003)), (.426, .232, .016), .007, q, 1, 2)       # raised bezels for the gauges and the switches
        cell = lambda x0, y0, x1, y1: [(x0/2048, 1-y1/2048), (x1/2048, 1-y1/2048), (x1/2048, 1-y0/2048), (x0/2048, 1-y0/2048)]
        plate = lambda nd, x, y, w, h, z, uv: k.quad(nd, 'CONSOLE', [T((x-w, y-h, z)), T((x+w, y-h, z)), T((x+w, y+h, z)), T((x-w, y+h, z))], uv)
        nz = q @ Z; s, m = math.sin(math.radians(225)), math.cos(math.radians(225))
        for i, (dx, nm) in enumerate(((-.44, 'SPEED'), (-.255, 'LIFT'))):
            r = .088; u0 = 32+i*1024; ring = [(math.cos(2*math.pi*j/40), math.sin(2*math.pi*j/40)) for j in range(40)]; C0 = cell(u0, 832, u0+960, 1792); k.add(n, 'CONSOLE', [T((dx+r*.985*a, .10+r*.985*b, .0065)) for a, b in ring], [tuple(range(40))], uv=[[(C0[0][0]+(C0[1][0]-C0[0][0])*(.5+.4925*a), C0[0][1]+(C0[2][1]-C0[0][1])*(.5+.4925*b)) for a, b in ring]], lod=1); nd = k.node('NEEDLE_'+nm, n, T((dx, .10, .012)))
            p = lambda a, b: T((dx+a, .10+b, .012)); V = [p(m*.066, s*.066), p(-m*.012+s*.004, -s*.012-m*.004), p(-m*.012-s*.004, -s*.012+m*.004)]
            k.add(nd, 'NEEDLE', V, [(0, 1, 2)], lod=1); k.add(nd, 'NEEDLE', V, [(2, 1, 0)], lod=1)
            k.anim('IADML_'+('SPEED' if i == 0 else 'LIFTDIAL'), {nd: lambda t: (O, Quaternion(nz, math.radians(-270*t)), ONE)})
        plate(n, -.325, -.06, .16, .040, .003, cell(0, 1800, 1023, 2047)); k.decal(n, T((-.325, -.06, .0045)), X, .312, .078, k.D.kind+'_PLATE', up=q @ Y)      # fleet number and code, different for each livery
        for i in range(12):
            cx, cy = i % 4, i//4; px = .215+cx*.096; py = .145-cy*.066; nd = k.node(f'BTN_{i}', n, T((px, py, 0))); w, h = .044, .026
            k.box(nd, 'BLACK', T((px, py, .010)), (w*2+.005, h*2+.005, .016), .004, q, 1, 3); plate(nd, px, py, w-.003, h-.003, .0184, cell(cx*512+8, cy*256+8, cx*512+504, cy*256+248))
        q2 = mrot(28, 'X'); h = e+Vector((0, .375, -.60-k.dashdrop)); ax = q2 @ Z; sw = k.node('STEERING_WHEEL', n, h); R = .195; seg = 48; rr = .0135; V = []
        for i in range(seg):
            a = 2*math.pi*i/seg; d = Vector((math.cos(a), math.sin(a), 0)); V += [h+q2 @ (d*(R+rr*math.cos(b*math.pi/4))+Z*rr*math.sin(b*math.pi/4)) for b in range(8)]
        k.add(sw, 'BLACK', V, [(i*8+j, ((i+1) % seg)*8+j, ((i+1) % seg)*8+(j+1) % 8, i*8+(j+1) % 8) for i in range(seg) for j in range(8)], lod=1, angle=80)
        for a in (14, 166, 270):
            u = q2 @ Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0)); k.sweep(sw, 'ALUMINUM', k.bend([h-ax*.030+u*.03, h-ax*.030+u*.11, h+u*(R-.004)], .05), .0085, 8); k.lathe(sw, 'BLACK', h+u*(R-.030)-ax*.0045, u, [(-.012, .009), (0, .012), (.028, .013)], 10, 1)
        k.lathe(sw, 'BLACK', h-ax*.03, ax, [(-.030, .040), (-.012, .056), (.006, .058), (.016, .050), (.020, .040), (.021, .001)], 32, 1, 50); k.lathe(sw, 'ALUMINUM', h-ax*.0095, ax, [(0, .027), (.002, .025), (.003, .001)], 24, 1); k.cyl(n, 'BLACK', h-ax*.02, h-ax*.30, .026, 12, lod=1)
        k.anim('IADML_STEERWHEEL', {sw: lambda t: (O, Quaternion(ax, math.radians(-270*(2*t-1))), ONE)})
        k.fittings(n, T, q, nz, h, ax, c, fz)
        sx = Vector((0, e.y-.10, e.z)); k.seat(n, sx, fz)
        for dx in (.02, .20): k.box(n, 'RUBBER', (dx, c.y-.06, fz+.14), (.09, .02, .15), .008, mrot(-35, 'X'), 1)

    dashdrop = 0

    def seat(k, n, c, fz):
        """Driver's seat on an air spring: cushion and back with stitched panels between bolsters."""
        lens = lambda w, t, r=.45: [(math.copysign(abs(math.cos(a))**r, math.cos(a))*w, math.copysign(abs(math.sin(a))**r, math.sin(a))*t) for a in [2*math.pi*i/20 for i in range(20)]]
        def pad(at, u, v, d, ln, w, t, rows):                                # u = along the pad, v = across, d = away from the driver's body
            L = []
            for i in range(rows*6+1):
                f = i/(rows*6); g = abs(math.sin(math.pi*f*rows)); end = min(1, .55+min(f, 1-f)*9); L.append([at+u*(f*ln)+v*(x*(.90+.10*end))+d*(y*end*(.86+.14*g) if abs(x) < w*.99 else y) for x, y in lens(w, t)])
            k.loft(n, 'SEAT', L, 1, 60, cap=True)
        a = mrot(8, 'X'); up = a @ Z; bk = a @ (-Y); s = c+Vector((0, -.22, -.79)); pad(s, Vector((0, 1, .05)).normalized(), X, Vector((0, -.05, 1)).normalized(), .47, .20, .055, 3)
        b = c+Vector((0, -.235, -.74)); pad(b, up, X, -bk, .64, .19, .048, 4)
        for sd in (-1, 1): pad(s+Vector((sd*.215, .01, .018)), Vector((0, 1, .05)).normalized(), X, Z, .45, .040, .062, 1); pad(b+Vector((sd*.205, .022, .04)), up, X, -bk, .54, .036, .058, 1)
        k.box(n, 'BLACK', b+up*.32+bk*.052, (.40, .03, .62), .014, a, 1, 2); k.box(n, 'BLACK', c+Vector((0, .01, -.862)), (.44, .44, .045), .012, lod=1, seg=2); z0 = fz+.03; z1 = c.z-.885; m = 9
        k.lathe(n, 'RUBBER', (0, c.y, z0), Z, [((z1-z0)*i/m, .135 if i % 2 else .105) for i in range(m+1)], 24, 1, 60); k.box(n, 'CHASSIS', (0, c.y, fz+.016), (.42, .42, .03), .006, lod=1)
        k.cyl(n, 'BLACK', c+Vector((.235, .16, -.85)), c+Vector((.27, .20, -.83)), .008, 8, lod=1); k.sphere(n, 'BLACK', c+Vector((.272, .202, -.829)), .014, 10)

    # ---- things any driver's cab of this kind has. Typical parts, not copied from a photo of the real cab
    def fittings(k, n, T, q, nz, h, ax, c, fz):
        e = k.eye; A = 'ALUMINUM'; B = 'BLACK'; R = 'RUBBER'; vy, vz, top = k.visor
        k.box(n, R, T((0, .232, .022)), (1.17, .05, .075), .022, q, 1, 3)                                             # padded edge that shades the gauges
        for dx in (-.44, -.255): k.lathe(n, A, T((dx, .10, .002)), nz, [(0, .095), (.018, .094), (.022, .090), (.020, .087), (.0055, .083)], 48, 1, 40)
        for x0, x1, y0, y1 in ((.155, .56, -.03, .19),):                                                            # raised frame around the switches
            for a, b, w, d in (((x0+x1)/2, y0, x1-x0, .008), ((x0+x1)/2, y1, x1-x0, .008), (x0, (y0+y1)/2, .008, y1-y0), (x1, (y0+y1)/2, .008, y1-y0)): k.box(n, A, T((a, b, .004)), (w, d, .012), .002, q, 1)
        for dx in (-.545, .5625):                                                                                    # panel screws
            for dy in (-.19, .20): k.lathe(n, A, T((dx, dy, 0)), nz, [(0, .007), (.003, .006), (.004, .001)], 8, 1)
        # two-way radio with a hand microphone on a coiled cord
        k.box(n, B, T((.36, -.125, .022)), (.24, .075, .044), .006, q, 1, 2); k.lathe(n, A, T((.262, -.125, .044)), nz, [(0, .015), (.014, .013), (.015, .001)], 16, 1); k.lathe(n, B, T((.458, -.125, .044)), nz, [(0, .011), (.012, .010), (.013, .001)], 14, 1)
        for i in range(6): k.box(n, 'CAB_GRAY', T((.32+i*.018, -.125, .0445)), (.007, .046, .002), .0005, q, 1)
        m = T((.52, -.145, .035)); k.box(n, B, m, (.055, .085, .032), .012, q, 1, 2); k.box(n, A, T((.482, -.145, .02)), (.02, .03, .03), .003, q, 1); pts = []; a0 = T((.50, -.19, .03)); a1 = T((.27, -.165, .02))
        for i in range(169):
            t = i/168; p = a0.lerp(a1, t)+Vector((0, -.02, -.16*4*t*(1-t))); an = 2*math.pi*14*t; pts.append(p+Vector((0, .008*math.cos(an), .008*math.sin(an))))
        k.sweep(n, B, pts, .0032, 6)
        # steering column: shroud and turn signal stalk
        k.lathe(n, B, h, ax, [(-.24, .045), (-.07, .040), (-.05, .030), (-.045, .001)], 20, 1); s0 = h-ax*.09; s1 = s0+Vector((-.135, 0, .035)); k.cyl(n, A, s0, s1, .005, 8, lod=1); k.sphere(n, B, s1, .012, 10)
        # shelf up to the windshield with defroster slots, air vents, key switch, clipboard
        yp = T((0, .235, 0)); yw = k.shelf; w = .60
        if yw-yp.y > .06:
            k.box(n, 'BLACK', (0, (yp.y+yw)/2, yp.z-.055), (w*2, yw-yp.y+.04, .03), .010, lod=1, seg=2)
            for sd in (-1, 1): k.box(n, 'CHASSIS', (sd*.29, yw-.07, yp.z-.039), (.42, .035, .004), .001, lod=1); [k.box(n, B, (sd*.29-.195+i*.026, yw-.07, yp.z-.0365), (.006, .035, .003), 0, lod=1) for i in range(16)]
            tl = mrot(-8, 'Z'); cb = Vector((-.33, yp.y+.115, yp.z-.032)); k.box(n, 'CANOPY', cb, (.24, .17, .006), .002, tl, 1); k.box(n, 'WHITE', cb+Vector((0, 0, .005)), (.215, .15, .003), .0005, tl, 1); k.box(n, A, cb+tl @ Vector((-.108, 0, .010)), (.022, .08, .010), .003, tl, 1)
        for dx in (-.485, -.165):
            k.lathe(n, B, T((dx, -.155, 0)), nz, [(0, .043), (.008, .042), (.011, .037), (.004, .034), (-.004, .033), (-.005, .001)], 28, 1, 40)
            for i in range(-2, 3): k.box(n, B, T((dx, -.155+i*.0125, .004)), (2*math.sqrt(.033**2-(i*.0125)**2), .0022, .010), 0, q @ mrot(25, 'X'), 1)
        k.lathe(n, A, T((.175, -.115, 0)), nz, [(0, .017), (.007, .016), (.010, .012), (.010, .001)], 20, 1); k.box(n, A, T((.175, -.115, .024)), (.004, .020, .030), .001, q, 1)
        # sun visor, dome lamp, floor mat, extinguisher, grab rail
        k.box(n, R, (0, e.y+vy-.05, e.z+vz-.075), (.98, .018, .15), .008, mrot(-14, 'X'), 1, 2)
        for sd in (-1, 1): k.cyl(n, A, (sd*.40, e.y+vy-.03, e.z+vz), (sd*.40, e.y+vy-.03, e.z+vz+.05), .008, 8, lod=1)
        for f in ((1, -1) if k.two_cabs else (1,)): k.box('LT_CABIN', 'L_CABIN', (0, f*(e.y+.30), top-.052), (.22, .12, .03), .010, lod=1, seg=2)
        k.box(n, R, (0, e.y+.22, fz+.012), (1.05, .75, .018), .006, lod=1)
        for i in range(12): k.box(n, R, (0, e.y-.11+i*.06, fz+.023), (.98, .014, .006), .002, lod=1)
        x, y = -.52, e.y-.08; k.lathe(n, 'SAFETY_RED', (x, y, fz+.03), Z, [(0, .001), (0, .052), (.015, .058), (.29, .058), (.33, .040), (.345, .020), (.36, .018)], 24, 1, 40); k.lathe(n, B, (x, y, fz+.39), Z, [(0, .020), (.03, .018), (.032, .001)], 12, 1)
        k.box(n, B, (x+.03, y, fz+.43), (.11, .018, .012), .003, mrot(-12, 'Y'), 1); k.pipe(n, R, [(x+.02, y, fz+.40), (x+.075, y, fz+.36), (x+.07, y, fz+.12)], .009, 8); k.box(n, A, (x, y, fz+.20), (.125, .125, .022), .004, lod=1)
        for sd in (-1, 1): k.box(n, B, (sd*.275, e.y-.10, e.z-.60), (.055, .30, .035), .014, lod=1, seg=2); k.cyl(n, A, (sd*.275, e.y-.22, e.z-.62), (sd*.24, e.y-.24, e.z-.78), .011, 8, lod=1)
        k.box(n, 'SEAT', (0, e.y-.405, e.z-.03), (.27, .075, .17), .03, mrot(8, 'X'), 1, 3)
        for sd in (-1, 1): k.cyl(n, A, (sd*.07, e.y-.39, e.z-.17), (sd*.07, e.y-.40, e.z-.08), .007, 8, lod=1)


INT = lambda n: n.startswith(('CKPT', 'BTN_', 'NEEDLE_', 'STEERING'))


def build(which):
    if which == 'PM':
        from planemate import PlaneMate; return PlaneMate()
    from mobilelounge import MobileLounge; return MobileLounge()
