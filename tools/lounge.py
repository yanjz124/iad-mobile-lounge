"""Shared assemblies for both lounge types. s = distance back from the body front, y = L/2 - s."""
import math
from mathutils import Vector, Quaternion, Matrix
from kit import Kit

X = Vector((1, 0, 0)); Y = Vector((0, 1, 0)); Z = Vector((0, 0, 1)); O = Vector((0, 0, 0)); I = Quaternion(); ONE = Vector((1, 1, 1))
rot = lambda ax, deg: Quaternion(ax, math.radians(deg))
mrot = lambda deg, ax: Matrix.Rotation(math.radians(deg), 3, ax)

TEXTURED = ("PAINT_WHITE", "CHASSIS", "CAB_GRAY", "RUBBER", "CANOPY", "ALUMINUM", "FLOOR", "SEAT", "LINING", "PM_SIDE", "ML_SIDE")
MATS = {m: dict(tex=m) for m in TEXTURED}
MATS.update(
    DECALS=dict(tex="DECALS", blend=1, decal=1, metal=0.0),
    CONSOLE=dict(tex="CONSOLE", emistex=1, emissive=[1, 1, 1]),
    GLASS=dict(color=[.035, .045, .045, .52], metal=0.0, rough=.05, blend=1),
    CABGLASS=dict(color=[.05, .07, .07, .22], metal=0.0, rough=.04, blend=1),
    MIRROR=dict(color=[.85, .87, .88, 1], metal=1.0, rough=.03),
    L_WHITE=dict(color=[.8, .8, .78, 1], metal=0.0, rough=.12, emissive=[8, 7.6, 6.6]),
    L_AMBER=dict(color=[.75, .28, .02, 1], metal=0.0, rough=.18, emissive=[7, 2.4, .1]),
    L_RED=dict(color=[.5, .015, .015, 1], metal=0.0, rough=.18, emissive=[6, .12, .08]),
    L_CABIN=dict(color=[.85, .85, .8, 1], metal=0.0, rough=.5, emissive=[2.6, 2.4, 2.0]),
    BLACK=dict(color=[.02, .02, .022, 1], metal=0.0, rough=.45),
    SAFETY_RED=dict(color=[.42, .012, .012, 1], metal=0.0, rough=.32),
    NEEDLE=dict(color=[.9, .25, .05, 1], metal=0.0, rough=.5, emissive=[.5, .12, .02]))

# decal atlas cells: u0, u1, v0, v1
CELL = dict(ML_NUM=(0, .5, .75, 1), ML_CODE=(.5, .75, .75, 1), PM_NUM=(.75, 1, .75, 1), CAUTION=(0, .25, .625, .75),
            PM_CODE=(.25, .5, .625, .75), WARN=(.5, .625, .625, .75), TAPE=(.625, 1, .63, .745),
            ML_RED=(0, .25, .375, .625), PM_PLATE=(.375, .875, .5, .625), ML_PLATE=(.375, .875, .359375, .484375))


class Base(Kit):
    on_body = (); two_cabs = False; visor = (1.0, .45, 4.0)      # visor: forward and up from the eye, then the cab's ceiling height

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
        k.bridge('BODY', 'LINING', [(x*.985, c[1]+(z-c[1])*.985) for x, z in out], opening, k.y(s), k.y(s), c, flip=end < 0)

    def trim(k, P, h, r, thick, flip): k.gasket('BODY', lambda u, v, o: P(u, v, thick-o), h, r, 'RUBBER', w=.02, up=.008, depth=thick*.5, flip=not flip, seg=4)    # the same frame seen from inside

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
            else: uv = lambda s, z: (s/L, v(z))
            k.wall('BODY', P, [0, L], zs, holes, .07, sidemat, 'LINING', 'RUBBER', uv, flip=sd > 0, glass='GLASS', gdepth=.45)
            for h in holes: k.gasket('BODY', P, h, .16 if h is D.tall else .05, 'RUBBER', flip=sd > 0, w=.028); k.trim(P, h, .16 if h is D.tall else .05, .07, sd > 0)
        full = [(-x, z) for x, z in roof]+[(x, z) for x, z in roof[::-1]][1:]; n = 9; m = len(full)
        V = [(x, y(L*i/n), z) for i in range(n+1) for x, z in full]
        k.add('BODY', 'PAINT_WHITE', V, [(i*m+j, (i+1)*m+j, (i+1)*m+j+1, i*m+j+1) for i in range(n) for j in range(m-1)], angle=25)
        b = prof[0][1]; k.add('BODY', 'CHASSIS', [(-b, y(0), D.z0), (b, y(0), D.z0), (b, y(L), D.z0), (-b, y(L), D.z0)], [(0, 1, 2, 3)])
        for i in range(12): k.box('BODY', 'CHASSIS', (0, y(.7+i*(L-1.4)/11), D.z0-.05), (b*1.9, .09, .11), lod=1)
        return [(p[1], p[0]) for p in prof]+list(roof[1:])+[(-x, z) for x, z in roof[-2:0:-1]]+[(-p[1], p[0]) for p in prof[::-1]]

    def interior(k, clear_f, clear_r, posts=()):
        D = k.D; L = D.L; w = 2.18; c = D.z1-.20; y = k.y
        k.box('BODY', 'FLOOR', (0, y(L/2), D.floor-.04), (w*2+.1, L-.35, .08), bevel=0, lod=1)
        k.box('BODY', 'LINING', (0, y(L/2), c+.03), (k.hw(c+.055)*2-.07, L-.3, .05), bevel=0, lod=1)
        k.node('LT_CABIN', 'BODY')
        for x in (-1.05, 1.05): k.box('LT_CABIN', 'L_CABIN', (x, y(L/2), c-.01), (.22, L-2.6, .035), bevel=.008, lod=1)

        def seat(x, s, deg):
            q = mrot(deg, 'Z'); r = lambda p: Vector((x, y(s), D.floor))+q @ Vector(p)
            k.box('BODY', 'SEAT', r((0, .02, .43)), (.49, .46, .10), .03, q, 1, 2)
            k.box('BODY', 'SEAT', r((0, -.23, .72)), (.49, .08, .52), .03, q @ mrot(8, 'X'), 1, 2)
            k.box('BODY', 'ALUMINUM', r((0, 0, .19)), (.05, .30, .38), .01, q, 1)
        for i in range(int((L-clear_f-clear_r)/.54)):
            s = clear_f+.27+i*.54
            for sd in (-1, 1): seat(sd*(w-.30), s, 90*sd)
            if any(abs(s-p) < .62 for p in posts) or i % 7 == 3: continue
            for sd in (-1, 1): seat(sd*.27, s, -90*sd)
        for sd in (-1, 1):
            for i in range(5):
                yy = y(clear_f+.3+i*(L-clear_f-clear_r-.6)/4); k.cyl('BODY', 'ALUMINUM', (sd*.98, yy, D.floor), (sd*.98, yy, c), .018, 10, lod=1)
            k.pipe('BODY', 'ALUMINUM', [(sd*.98, y(clear_f), c-.22), (sd*.98, y(L-clear_r), c-.22)], .016, 8)

    # ---- bi-fold doors: hinge at the outer edge, folding inward. end = +1 front, -1 rear
    def bifold(k, nm, xo, xi, z0, z1, s, end, mat, holes, sd):
        w = (xo-xi)/2; yy = k.y(s); flip = sd*end > 0
        a = k.node(nm+'_A', 'BODY', (sd*xo, yy, z0)); b = k.node(nm+'_B', a, (sd*(xo-w), yy, z0)); g = .004/w
        for nd, x1, x0 in ((a, xo, xo-w), (b, xo-w, xi)):
            P = lambda u, z, o, x0=x0, x1=x1: Vector((sd*(x0+(x1-x0)*u), yy-end*o, z))
            k.wall(nd, P, [g, 1-g], [z0+.005, z1-.005], holes, .045, mat, mat, mat, flip=flip, glass='GLASS')
        k.cyl(a, 'ALUMINUM', (sd*(xo-w+.10), yy+end*.05, z0+.80), (sd*(xo-w+.10), yy+end*.05, z0+1.35), .011, 8, lod=1)
        zm, h, yd = (z0+z1)/2, z1-z0-.012, yy-end*.0225                       # rubber seals: hinge side, fold and closing edge
        k.box('BODY', 'RUBBER', (sd*(xo+.008), yd, zm), (.036, .030, h), .004, lod=1); k.box(a, 'RUBBER', (sd*(xo-w), yd, zm), (.022, .030, h), .004, lod=1); k.box('BODY', 'RUBBER', (sd*xi, yd-end*.031, zm), (.030, .012, h), .003, lod=1)
        turn = sd*end
        return {a: lambda t: (O, rot(Z, turn*84*t), ONE), b: lambda t: (O, rot(Z, -turn*168*t), ONE)}

    # ---- cab box with a raked windshield. front/back are s values measured from that end
    def cab(k, front, back, half, z0, z1, wz, mat, rake, side, end=1):
        Lb = k.D.L; y = lambda s: end*(Lb/2-s); yf = lambda z: y(front)-end*rake*max(0, z-wz[0]+.1)/(z1-wz[0]+.1); hx = 1-.09/half
        P = lambda u, z, o: Vector((u*half, yf(z)-end*o, z)); pane = (-hx, hx, wz[0], wz[1])
        k.wall('BODY', P, [-1, 1], [z0, wz[0]-.1, z1], [pane], .05, mat, 'LINING', 'RUBBER', flip=end > 0, glass='CABGLASS', edges=False)
        k.gasket('BODY', P, pane, .045, w=.022, flip=end > 0); k.trim(P, pane, .045, .05, end > 0)
        for sd in (-1, 1):
            Q = lambda s, z, o, sd=sd: Vector((sd*(half-o), yf(z) if s < front+.001 else y(s), z)); h = (side[0], side[1], wz[0]+.02, wz[1])
            k.wall('BODY', Q, [front, back], [z0, wz[0]-.1, z1], [h], .05, mat, 'LINING', 'RUBBER', flip=sd*end > 0, glass='CABGLASS', edges=False)
            k.gasket('BODY', Q, h, .05, w=.022, flip=sd*end > 0); k.trim(Q, h, .05, .05, sd*end > 0)
        k.box('BODY', mat, (0, (y(front+rake*.9)+y(back))/2, z1), (half*2+.04, abs(front-back)-rake*.8, .07), .025)
        k.box('BODY', mat, (0, (y(front)+y(back))/2, z0), (half*2-.004, abs(front-back)-.01, .06), .02)
        k.box('BODY', 'LINING', (0, y(back), (z0+z1)/2), (half*2+.006, .05, z1-z0), .01, lod=1)
        # hinged at the bottom corner on the driver's left, parked along the bottom edge so that it does not block the view
        w = 'WIPER_F' if end > 0 else 'WIPER_R'; yw = yf(wz[0])+end*.03; a = Vector((-end*.5, yw, wz[0]+.03)); k.node(w, 'BODY', a); X = Vector((end, 0, 0))
        r = min(.84, wz[1]-wz[0]-.06); n = Vector((0, 1, end*rake/(z1-wz[0]+.1))).normalized()
        k.pipe(w, 'BLACK', [a, a+X*(r-.2)], .009, 8); k.pipe(w, 'RUBBER', [a+X*(r-.5), a+X*r], .008, 6)
        k.lathe('BODY', 'BLACK', a-Vector((0, end*.02, 0)), (0, end, 0), [(0, .001), (0, .03), (.03, .03), (.03, .001)], 12, 1)
        k.anims.setdefault('IADML_WIPER', {})[w] = lambda t: (O, rot(n, -end*88*t), ONE)

    def mirror(k, sd, s, z, hw, out, end=1, reach=.55):
        y = k.y(s); f = Vector((sd*(hw+out), y+end*reach, z+.35)); b = 'BODY'
        for dz in (-.38, .38): k.pipe(b, 'ALUMINUM', [(sd*(hw-.03), y, z+.35+dz), f+Vector((0, 0, dz*.9))], .016, 8)
        k.cyl(b, 'ALUMINUM', f-Vector((0, 0, .5)), f+Vector((0, 0, .5)), .014, 8, lod=1)
        k.box(b, 'BLACK', f+Vector((0, end*.02, 0)), (.22, .06, .62), .025, lod=1, seg=2); k.box(b, 'MIRROR', f-Vector((0, end*.012, 0)), (.18, .006, .56), .002, lod=1)
        k.lathe(b, 'BLACK', f-Vector((0, 0, .47)), (0, end, 0), [(-.02, .10), (.03, .09), (.06, .05), (.07, .001)], 16, 1, 60)
        k.lathe(b, 'MIRROR', f-Vector((0, end*.022, .47)), (0, -end, 0), [(0, .095), (.02, .06), (.028, .001)], 16, 1, 60)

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

    LUGS, LUG_ANGLE, LUG_W, LUG_H = 26, 24, .085, .042

    def wheels(k):
        D = k.D; r, w = D.tire_r, D.tire_w; steer = {'F': {}, 'R': {}}; spin = {}; h = w/2; rim = r*.56
        for ax, s in (('F', D.axle_f), ('R', D.axle_r)):
            for sd, nm in ((-1, 'L'), (1, 'R')):
                at = (sd*D.track, k.y(s), r); a = k.node(f'STEER_{ax}{nm}', 'CHASSIS', at); n = k.node(f'WHEEL_{ax}{nm}', a, at); c = Vector(at); o = Vector((sd, 0, 0))
                k.lathe(n, 'RUBBER', c, o, [(-h*.80, rim), (-h*.98, rim+.05), (-h, r*.80), (-h*.88, r*.94), (-h*.70, r*.975), (h*.70, r*.975), (h*.88, r*.94), (h, r*.80), (h*.98, rim+.05), (h*.80, rim)], 48, 2, 30)
                for i in range(k.LUGS):
                    for sg in (-1, 1):
                        an = 2*math.pi*(i+(.5 if sg > 0 else 0))/k.LUGS; R = Matrix.Rotation(an, 3, 'X')
                        k.box(n, 'RUBBER', c+R @ Vector((sg*h*.46, 0, r*.982)), (h*.86, k.LUG_W, k.LUG_H), .006, R @ mrot(sg*k.LUG_ANGLE, 'Z'), 1)
                k.lathe(n, 'CAB_GRAY', c, o, [(h*.80, rim*1.02), (h*.86, rim), (h*.72, rim*.93), (h*.05, rim*.86), (h*.12, rim*.62), (h*.35, rim*.52), (h*.35, rim*.36), (h*.72, rim*.33), (h*.80, rim*.26), (h*.82, .001)], 36, 2, 28)
                k.lathe(n, 'CHASSIS', c, -o, [(h*.80, rim*1.02), (h*.70, rim*.95), (h*.2, rim*.9), (h*.25, .001)], 28, 1, 28)
                for i in range(10):
                    an = 2*math.pi*i/10; e = lambda q, d: c+Vector((sd*h*d, rim*q*math.cos(an), rim*q*math.sin(an)))
                    p = e(.44, .36); k.cyl(n, 'ALUMINUM', p, p+o*.035, .016, 6, lod=1); p = e(.74, .10); k.cyl(n, 'BLACK', p, p+o*.022, .042, 10, lod=1)
                steer[ax][a] = lambda t: (O, rot(Z, -35*(2*t-1)), ONE); spin[n] = lambda t: (O, rot(X, -360*t), ONE)
        k.anim('IADML_STEER_F', steer['F']); k.anim('IADML_STEER_R', steer['R']); k.anim('IADML_WHEEL', spin)

    # ---- driver's station (interior model)
    def cockpit(k):
        e = k.eye; fz = k.cabfloor; n = k.node('CKPT'); q = mrot(38, 'X'); c = e+Vector((0, .60, -.62)); T = lambda p: c+q @ Vector(p)
        k.box(n, 'CAB_GRAY', T((0, 0, -.05)), (1.14, .44, .10), .015, q, 1); k.box(n, 'CAB_GRAY', (0, c.y+.10, (fz+c.z-.1)/2), (1.10, .16, c.z-.1-fz), .02, lod=1)
        cell = lambda x0, y0, x1, y1: [(x0/2048, 1-y1/2048), (x1/2048, 1-y1/2048), (x1/2048, 1-y0/2048), (x0/2048, 1-y0/2048)]
        plate = lambda nd, x, y, w, h, z, uv: k.quad(nd, 'CONSOLE', [T((x-w, y-h, z)), T((x+w, y-h, z)), T((x+w, y+h, z)), T((x-w, y+h, z))], uv)
        nz = q @ Z; s, m = math.sin(math.radians(225)), math.cos(math.radians(225))
        for i, (dx, nm) in enumerate(((-.44, 'SPEED'), (-.255, 'LIFT'))):
            r = .088; u0 = 32+i*1024; plate(n, dx, .10, r, r, .003, cell(u0, 832, u0+960, 1792)); nd = k.node('NEEDLE_'+nm, n, T((dx, .10, .008)))
            p = lambda a, b: T((dx+a, .10+b, .008)); V = [p(m*.066, s*.066), p(-m*.012+s*.004, -s*.012-m*.004), p(-m*.012-s*.004, -s*.012+m*.004)]
            k.add(nd, 'NEEDLE', V, [(0, 1, 2)], lod=1); k.add(nd, 'NEEDLE', V, [(2, 1, 0)], lod=1)
            k.anim('IADML_'+('SPEED' if i == 0 else 'LIFTDIAL'), {nd: lambda t: (O, Quaternion(nz, math.radians(-270*t)), ONE)})
        plate(n, -.325, -.06, .16, .040, .003, cell(0, 1800, 1023, 2047)); k.decal(n, T((-.325, -.06, .0045)), X, .312, .078, k.D.kind+'_PLATE', up=q @ Y)      # fleet number and code, different for each livery
        for i in range(12):
            cx, cy = i % 4, i//4; px = .215+cx*.096; py = .145-cy*.066; nd = k.node(f'BTN_{i}', n, T((px, py, 0))); w, h = .044, .026
            k.box(nd, 'BLACK', T((px, py, .004)), (w*2+.004, h*2+.004, .012), .002, q, 1); plate(nd, px, py, w, h, .0115, cell(cx*512+8, cy*256+8, cx*512+504, cy*256+248))
        q2 = mrot(28, 'X'); h = e+Vector((0, .40, -.60)); ax = q2 @ Z; sw = k.node('STEERING_WHEEL', n, h); R = .15; seg = 40; rr = .012; V = []
        for i in range(seg):
            a = 2*math.pi*i/seg; d = Vector((math.cos(a), math.sin(a), 0)); V += [h+q2 @ (d*(R+rr*math.cos(b*math.pi/4))+Z*rr*math.sin(b*math.pi/4)) for b in range(8)]
        k.add(sw, 'BLACK', V, [(i*8+j, ((i+1) % seg)*8+j, ((i+1) % seg)*8+(j+1) % 8, i*8+(j+1) % 8) for i in range(seg) for j in range(8)], lod=1, angle=80)
        for a in (20, 160, 270): k.cyl(sw, 'ALUMINUM', h, h+q2 @ Vector((R*math.cos(math.radians(a)), R*math.sin(math.radians(a)), 0)), .009, 8, lod=1)
        k.lathe(sw, 'BLACK', h, ax, [(-.035, .034), (.004, .036), (.012, .030), (.014, .001)], 24, 1); k.cyl(n, 'BLACK', h-ax*.02, h-ax*.30, .026, 12, lod=1)
        k.anim('IADML_STEERWHEEL', {sw: lambda t: (O, Quaternion(ax, math.radians(-270*(2*t-1))), ONE)})
        k.fittings(n, T, q, nz, h, ax, c, fz)
        sx = Vector((0, e.y-.10, e.z)); k.box(n, 'SEAT', sx+Vector((0, .02, -.80)), (.50, .48, .12), .04, lod=1, seg=2)
        k.box(n, 'SEAT', sx+Vector((0, -.26, -.44)), (.48, .10, .68), .04, mrot(8, 'X'), 1, 2); k.cyl(n, 'ALUMINUM', (0, sx.y, fz), (0, sx.y, sx.z-.86), .05, 14, lod=1)
        for dx in (.02, .20): k.box(n, 'RUBBER', (dx, c.y-.06, fz+.14), (.09, .02, .15), .008, mrot(-35, 'X'), 1)

    # ---- things any driver's cab of this kind has. Typical parts, not copied from a photo of the real cab
    def fittings(k, n, T, q, nz, h, ax, c, fz):
        e = k.eye; A = 'ALUMINUM'; B = 'BLACK'; R = 'RUBBER'; vy, vz, top = k.visor
        k.box(n, R, T((0, .232, .022)), (1.17, .05, .075), .022, q, 1, 3)                                             # padded edge that shades the gauges
        for dx in (-.44, -.255): k.lathe(n, A, T((dx, .10, .002)), nz, [(0, .093), (.012, .092), (.015, .088), (.004, .083)], 40, 1, 40)
        for x0, x1, y0, y1 in ((.155, .56, -.03, .19),):                                                            # raised frame around the switches
            for a, b, w, d in (((x0+x1)/2, y0, x1-x0, .008), ((x0+x1)/2, y1, x1-x0, .008), (x0, (y0+y1)/2, .008, y1-y0), (x1, (y0+y1)/2, .008, y1-y0)): k.box(n, A, T((a, b, .004)), (w, d, .012), .002, q, 1)
        for dx in (-.545, .5625):                                                                                    # panel screws
            for dy in (-.19, .20): k.lathe(n, A, T((dx, dy, 0)), nz, [(0, .007), (.003, .006), (.004, .001)], 8, 1)
        # two-way radio with a hand microphone on a coiled cord
        k.box(n, B, T((.36, -.125, .022)), (.24, .075, .044), .006, q, 1, 2); k.lathe(n, A, T((.262, -.125, .044)), nz, [(0, .015), (.014, .013), (.015, .001)], 16, 1); k.lathe(n, B, T((.458, -.125, .044)), nz, [(0, .011), (.012, .010), (.013, .001)], 14, 1)
        for i in range(6): k.box(n, 'CAB_GRAY', T((.32+i*.018, -.125, .0445)), (.007, .046, .002), .0005, q, 1)
        m = T((.52, -.145, .035)); k.box(n, B, m, (.055, .085, .032), .012, q, 1, 2); k.box(n, A, T((.482, -.145, .02)), (.02, .03, .03), .003, q, 1); pts = []; a0 = T((.50, -.19, .03)); a1 = T((.27, -.165, .02))
        for i in range(73):
            t = i/72; p = a0.lerp(a1, t)+Vector((0, -.02, -.16*4*t*(1-t))); an = 2*math.pi*14*t; pts.append(p+Vector((0, .008*math.cos(an), .008*math.sin(an))))
        for p0, p1 in zip(pts, pts[1:]): k.cyl(n, B, p0, p1, .0028, 5, lod=1, caps=False)
        # steering column: shroud and turn signal stalk
        k.lathe(n, B, h, ax, [(-.24, .045), (-.07, .040), (-.05, .030), (-.045, .001)], 20, 1); s0 = h-ax*.09; s1 = s0+Vector((-.135, 0, .035)); k.cyl(n, A, s0, s1, .005, 8, lod=1); k.sphere(n, B, s1, .012, 10)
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
