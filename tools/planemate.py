"""Plane-Mate: tower type with screw lift and an accordion canopy around the cab.
Shapes after photos on Wikimedia Commons: 663 OR (May 2026), 670 IN (2010), 665 WY (front), 656 NJ (rear)."""
import math, random
from mathutils import Vector, Quaternion
import dims
from lounge import Base, O, I, ONE, X, Y, Z, mrot

F = -.10            # front edge of the white collar, as s
CF = -1.40          # face of the cab: it stands well ahead of the folded canopy


class PlaneMate(Base):
    inner = 'FABRIC'; frames = 'PAINT_WHITE'; rims = 'CHASSIS'; hub_rear = True; on_body = {'LT_HEAD', 'LT_TURN_L', 'LT_TURN_R', 'LT_BRAKE', 'LT_BEACON', 'LT_MARKER'}

    def __init__(k):
        k.visor = (.86, .46, 4.08); k.eye = Vector((0, dims.PM.L/2+.26, 3.36)); k.cabfloor = 2.05; k.shelf = dims.PM.L/2+1.34; super().__init__(dims.PM)

    def build(k):
        D = k.D; L = D.L; y = k.y; B = 'BODY'; W = 'PAINT_WHITE'; A = 'ALUMINUM'
        for n in sorted(k.on_body): k.node(n, B)
        prof = [(1.60, 2.12), (1.66, 2.24), (1.78, 2.33), (1.93, 2.36), (2.90, 2.36), (4.05, 2.24), (4.29, 2.205), (4.335, 2.185), (4.35, 2.14)]
        out = k.shell(prof, [(2.14*u, 4.35+.22*(1-u**2.0)) for u in (1, .94, .85, .72, .55, .36, .18, 0)], 'PM_SIDE', True)
        rect = [(1.95, 1.78), (1.95, 4.24), (-1.95, 4.24), (-1.95, 1.78)]; c = (0, 3.0)
        k.interior(.32, L-.12, [(1.75, 13.10, (True, True))], [(0, .24)], [(.88, 1.9, 13.4)], [(.88, (1.95, 4.35, 5.7, 7.0, 8.3, 9.05, 11.3, 12.9))], [(D.tower_f-.75, D.tower_f+.75), (D.tower_r-.75, D.tower_r+.75)])
        k.end_wall(out, rect, .30, c, 1); k.end_wall(out, rect, L-.10, c, -1)
        for sd in (-1, 1): k.box(B, W, (sd*2.196, y(L/2+.34), 4.337), (.030, L-.70, .020), .006, lod=1)      # drip edge where the roof sheet laps over the side
        k.collar(out, rect, c); k.rear(out, rect, c); front = {}
        for sd, nm in ((-1, 'L'), (1, 'R')):
            k.box(B, W, (sd*.722, y(.125), 2.96), (.052, .07, 2.24), .006)      # post between the door and the cab
            front.update(k.swing('DOOR_F'+nm, 1.93, .75, 1.86, 4.06, .10, 1, W, (.19, .99, 2.20, 3.88), sd))
        k.anim('IADML_DOOR_FRONT', front)
        k.box(B, W, (0, y(.10), 4.15), (3.9, .07, .18), .01); k.box(B, A, (0, y(.10), 1.82), (3.9, .09, .08), .01)
        k.canopy(); k.cab(CF, .71, .70, [(2.02, .02), (2.05, 0), (3.76, 0), (4.10, .33), (4.13, .42)], (.56, 2.80, 3.68), (-1.20, -.14, 2.80, 3.68), W, r=.055, sky=(-.44, .44, 3.80, 4.05))
        k.box(B, 'RUBBER', (0, y(-.32), 2.035), (1.28, 2.02, .03), .004, lod=1); k.decal(B, (0, y(CF-.004), 2.40), X*-1, .50, .50, 'PM_NUM'); k.cabface()
        for z, w in ((2.075, 1.30), (3.755, 1.30)): k.box(B, W, (0, y(CF-.002), z), (w, .0081, .016), .003, lod=1)
        for sd in (-1, 1):                                            # small number and code at both ends of each side, large code near the rear
            for s, z, w, h, cell in ((1.46, 2.08, .32, .32, 'PM_NUM'), (L-.56, 2.08, .24, .24, 'PM_NUM'), (L-.58, 3.40, .55, .72, 'PM_BIG')):
                sl = (k.hw(z-.2)-k.hw(z+.2))/.4; k.decal(B, (sd*(k.hw(z)+.004), y(s), z), (0, sd, 0), w, h, cell, up=(-sd*sl, 0, 1))
        for sd in (-1, 1): k.decal(B, (sd*.704, y(-.66), 2.42), (0, sd, 0), .24, .42, 'WARN')
        k.towers(); k.lights(); k.chassis(); k.axles(); k.led_sign(y(.92), -1, 4.10, 'WASHINGTON DULLES')
        for s in (3.40, 9.75): [k.no_smoking((sd*(k.hw(3.98)-.074), y(s), 3.98), (-sd, 0, 0)) for sd in (-1, 1)]

    def collar(k, out, rect, c):
        """White hood that reaches forward around the cab. Its top rises toward the front, its bottom meets the chin."""
        y = k.y; B = 'BODY'; W = 'PAINT_WHITE'; loops = []
        for s, up, dn, w in ((.700, .003, .003, .002), (.698, .015, .015, .013), (.45, .05, .06, .016), (.22, .115, .12, .016), (.02, .185, .16, .014), (F+.025, .215, .17, .008), (F, .205, .16, -.010)):
            L = []
            for x, z in out: t = max(0, min(1, (z-3.9)/.45)); b = max(0, min(1, (1.95-z)/.35)); g = abs(x)/2.4; L.append((x+math.copysign(w, x)*(1 if abs(x) > .01 else 0), y(s), z+up*t*(.55+.45*g*g)-dn*b))
            loops.append(L)
        k.loft(B, W, loops, 2, 30)
        lip = [(p[0], p[2]) for p in loops[-1]]; r2 = [(2.02, 1.66), (2.02, 4.36), (-2.02, 4.36), (-2.02, 1.66)]
        k.bridge(B, W, lip, r2, y(F), y(F), c, flip=True); k.ring('RUBBER', r2, r2, y(F), y(.05), c, 'in'); k.ring('RUBBER', r2, rect, y(.05), y(.05), c, 'front'); k.ring('RUBBER', rect, rect, y(.05), y(.30), c, 'in')
        k.sill()
        # chin: the white fairing below, cut off at a slant behind the front axle
        k.prism(B, W, [(y(F+.02), 1.64), (y(F+.02), 1.48), (y(F+.10), 1.39), (y(.35), 1.34), (y(2.30), 1.34), (y(2.40), 1.38), (y(2.50), 1.64)], -2.10, 2.10, bevel=.05)
        for sd in (-1, 1):
            for s in (.70,): [k.lathe(B, 'ALUMINUM', (sd*(k.hw(z)+.013), y(s-.03), z), (sd, 0, 0), [(0, .011), (.003, .009), (.004, .001)], 8, 1) for z in [1.95+i*.145 for i in range(14)]]

    def sill(k):
        """Dark step in front of the doors, on both sides of the cab. Its corners are cut off."""
        B = 'BODY'; y = k.y; poly = [(-1.86, y(.12)), (1.86, y(.12)), (1.86, y(-.20)), (1.50, y(-.44)), (-1.50, y(-.44)), (-1.86, y(-.20))]
        n = len(poly); V = [(p[0], p[1], z) for z in (1.765, 1.815) for p in poly]; k.add(B, 'RUBBER', V, [tuple(range(n)), tuple(range(n, 2*n))[::-1]]+[(i, n+i, n+(i+1) % n, (i+1) % n) for i in range(n)], bevel=.008, flip=True)
        k.box(B, 'ALUMINUM', (0, y(-.445), 1.792), (3.0, .012, .05), .003, lod=1)
        for i in range(5): k.box(B, 'BLACK', (0, y(-.38+i*.09), 1.818), (2.9, .018, .008), .002, lod=1)

    def cabface(k):
        """What the front of the real cab carries: a rail, a small dark box, rows of rivets at the edges."""
        B = 'BODY'; W = 'PAINT_WHITE'; y = k.y; f = CF
        for z in (2.70, 2.60): k.sweep(B, W, k.bend([(-.62, y(f+.01), z), (-.62, y(f-.075), z), (.62, y(f-.075), z), (.62, y(f+.01), z)], .03), .009, 8)
        for x in (-.62, -.24, .24, .62): k.cyl(B, W, (x, y(f-.075), 2.595), (x, y(f-.075), 2.705), .007, 8, lod=1)
        k.box(B, 'BLACK', (-.47, y(f-.05), 2.23), (.17, .10, .20), .014, lod=1, seg=2); k.lathe(B, 'ALUMINUM', (-.47, y(f-.10), 2.23), Y, [(0, .055), (.012, .052), (.014, .040), (.004, .036), (.003, .001)], 20, 1)
        for i in range(17): k.lathe(B, W, (-.64+i*.08, y(f), 2.085), Y, [(0, .0075), (.003, .005), (.004, .001)], 6, 1)
        for sd in (-1, 1):
            for i in range(18): k.lathe(B, W, (sd*.70, y(f+.10+i*.11), 2.085), X*sd, [(0, .0075), (.003, .005), (.004, .001)], 6, 1)

    def frustum(k, n, m, base, top, y0, y1, bevel=.03, seg=3):
        """Box whose outer face is smaller than its foot. base, top = (x0, x1, z0, z1)."""
        V = [Vector((x, yy, z)) for (x0, x1, z0, z1), yy in ((base, y0), (top, y1)) for x, z in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))]; F = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        c = sum(V, Vector())/8; f = F[0]; w = (V[f[1]]-V[f[0]]).cross(V[f[2]]-V[f[0]]).dot(V[f[0]]-c) < 0; k.add(n, m, V, F, bevel=bevel, seg=seg, flip=w)

    def rear(k, out, rect, c):
        """The roof and the sides reach back as a thin hood, open at the bottom. Inside it a flat center panel stands between the deep housings of two folding stairs."""
        D = k.D; L = D.L; y = k.y; B = 'BODY'; W = 'PAINT_WHITE'; A = 'ALUMINUM'; an = {}
        lip = lambda z, d=0: y(L+.05+.27*max(0, min(1, (z-1.62)/2.75))-d); pts = [p for p in out if p[1] > 1.61]; inn = [(x*.985, 3+(z-3)*.982) for x, z in pts]
        k.loft(B, W, [[(x, y(L-.002), z) for x, z in pts], [(x, lip(z), z) for x, z in pts]], 2, 30, closed=False); k.loft(B, W, [[(x, y(L), z) for x, z in inn], [(x, lip(z), z) for x, z in inn]], 2, 30, closed=False, inward=True)
        m = len(pts); k.add(B, W, [(x, lip(z), z) for x, z in pts]+[(x, lip(z), z) for x, z in inn], [(i, i+1, m+i+1, m+i) for i in range(m-1)], angle=40)
        k.ring(W, out, rect, y(L), y(L), c, 'rear'); k.ring('RUBBER', rect, rect, y(L), y(L-.10), c, 'in')
        k.box(B, W, (0, y(L-.02), 4.15), (3.9, .07, .18), .01); k.box(B, A, (0, y(L), 1.82), (3.9, .09, .08), .01)
        k.box(B, W, (0, y(L+.03), 3.075), (1.16, .09, 2.85), .012); k.box(B, 'LINING', (0, y(L-.045), 3.05), (1.26, .03, 2.38), .004, lod=1); k.prism(B, W, [(-.58, 4.44), (.58, 4.44), (.58, 4.540), (.38, 4.549), (0, 4.556), (-.38, 4.549), (-.58, 4.540)], y(L+.075), y(L), axis='y', bevel=.004)
        k.add(B, W, [(x, yy, z) for x in (-.13, .13) for yy, z in ((y(L+.07), 3.98), (y(L+.07), 3.62), (y(L+.34), 3.62), (y(L+.34), 3.72))], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 3, 7, 4), (3, 2, 6, 7), (2, 1, 5, 6), (1, 0, 4, 5)], bevel=.008); k.box(B, 'BLACK', (0, y(L+.27), 3.616), (.18, .09, .012), .004, lod=1)      # hooded lamp on the center panel
        for sd, nm in ((-1, 'L'), (1, 'R')):
            k.box(B, W, (sd*.638, y(L-.01), 2.96), (.040, .10, 2.24), .006); an.update(k.swing('DOOR_R'+nm, 1.93, .665, 1.86, 4.06, L, -1, W, None, sd)); n = f'DOOR_R{nm}_A'; q = lambda a, b: tuple(sorted((sd*a, sd*b)))
            k.frustum(n, W, (*q(.62, 1.99), 1.58, 4.13), (*q(.66, 1.66), 1.56, 3.80), y(L+.015), y(L+.36), .035)
            for x in (.70, 1.62):                                                # bracket, latch and a loop of hose at each lower corner
                k.add(n, W, [(sd*x+e, y(L+.355+o), z) for e in (-.035, .035) for o, z in ((0, 2.02), (0, 1.74), (.085, 1.74))], [(0, 1, 2), (5, 4, 3), (0, 2, 5, 3), (2, 1, 4, 5), (1, 0, 3, 4)], bevel=.004, lod=1, flip=False); k.box(n, 'BLACK', (sd*x, y(L+.40), 1.68), (.085, .085, .15), .012, lod=1, seg=2); k.cyl(n, A, (sd*x-.06, y(L+.41), 1.66), (sd*x+.06, y(L+.41), 1.66), .016, 10, lod=1)
                k.sweep(n, 'RUBBER', k.bend([(sd*x, y(L+.43), 1.72), (sd*(x-.02), y(L+.56), 1.69), (sd*(x-.10), y(L+.58), 1.52), (sd*(x-.14), y(L+.47), 1.38), (sd*(x-.10), y(L+.36), 1.50)], .12, 5), .013, 7)
            k.decal(n, (sd*1.16, y(L+.3645), 2.42), X, .62, .31, 'CAUTION')
            for x in (.86, 1.42):                                                # round lamps on short arms above the housings
                a = Vector((sd*x, y(L+.10), 4.14)); d = Vector((0, -1, -.30)).normalized(); b = a+Vector((0, -.20, .015)); k.cyl(B, 'BLACK', a+Vector((0, .10, 0)), b, .020, 10, lod=1); k.lathe(B, 'BLACK', b, d, [(-.05, .001), (-.05, .040), (-.02, .070), (.04, .082), (.045, .074), (.02, .068), (.018, .001)], 20, 1, 50); k.lathe('LT_MARKER', 'L_WHITE', b+d*.022, d, [(0, .066), (.012, .05), (.018, .001)], 18, 1, 60)
        k.anim('IADML_DOOR_REAR', an)
        k.decal(B, (0, y(L+.0785), 2.96), X, .50, .50, 'PM_NUM'); k.decal(B, (0, y(L+.0785), 2.42), X, .80, .20, 'KEEP50')

    def canopy(k):
        """Pleated bellows folded flat around the doors. They reach out past the cab, with a frame of padded bars at the tip."""
        yt = k.y(.05); k.node('BELLOWS', 'BODY', (0, yt, 3.0)); k.node('CANOPY_TIP', 'BODY', (0, yt, 3.0)); reach = 2.1; n = 28; base = .10; rr = lambda hx, hz, r: [(x, 3.0+z) for x, z in k.rrect(hx, hz, r, 3)]
        V = []
        for i in range(n+1): d = .10 if i % 2 else 0; V += [(x, yt+reach*i/n, z) for x, z in rr(2.00-d, 1.33-d, .14)]
        m = len(V)//(n+1); Q = [(i*m+j, i*m+(j+1) % m, (i+1)*m+(j+1) % m, (i+1)*m+j) for i in range(n) for j in range(m)]
        k.add('BELLOWS', 'CANOPY', V, Q, angle=20, flip=True); k.add('BELLOWS', 'CANOPY', [(x*.985, a, 3+(z-3)*.98) for x, a, z in V], Q, lod=1, angle=20)
        k.anim('IADML_CANOPY', {'BELLOWS': lambda t: (O, I, Vector((1, base+(1-base)*t, 1))), 'CANOPY_TIP': lambda t: (Vector((0, reach*(base+(1-base)*t), 0)), I, ONE)})
        # straight bars wrapped in black vinyl, a flat apron across the bottom, a black backing against the light
        T = 'CANOPY_TIP'; V = 'VINYL'; yc = yt+.075; rnd = random.Random(7)

        def bar(a, b, w, d, tw=()):
            a = Vector(a); b = Vector(b); t = (b-a).normalized(); v = t.cross(Y).normalized(); N = max(8, int((b-a).length/.16)); L = []; o = k.rrect(w/2, d/2, .055, 3); ph = rnd.uniform(0, 6)
            for i in range(N+1):
                q = i/N; e = .94 if i in (0, N) else 1; s = 1+.012*math.sin(q*23+ph)+rnd.uniform(-.008, .008); L.append([a.lerp(b, q)+v*(x*s*e)+Y*(z*s*e) for x, z in o])
            k.loft(T, V, L, 2, 50, cap=True)
            for q in tw:                                                         # turns of tape
                p = a.lerp(b, q); k.loft(T, 'BLACK', [[p+t*h+v*(x*g)+Y*(z*g) for x, z in o] for h, g in ((-.045, 1.0), (-.043, 1.030), (.043, 1.030), (.045, 1.0))], 1, 40)
        bar((-2.02, yc, 4.385), (2.02, yc, 4.385), .30, .22)
        for sd in (-1, 1): bar((sd*2.12, yc-.005, 1.42), (sd*2.12, yc-.005, 4.55), .29, .235, (.045, .33, .68, .93))
        nx = 40; nz = 6; x1 = 1.99; z0, z1 = 1.40, 1.80; f = lambda x, h: .020*math.sin(x*9.1+h*2)+.012*math.sin(x*21-h*4+1)+.05*h*(1-h)      # the apron hangs in shallow folds
        for off, fl in ((0, True), (-.035, False)): k.add(T, V, [(-x1+2*x1*i/nx, yt+.10+off+(1-j/nz)*f(-x1+2*x1*i/nx, j/nz), z0+(z1-z0)*j/nz) for i in range(nx+1) for j in range(nz+1)], [(i*(nz+1)+j, (i+1)*(nz+1)+j, (i+1)*(nz+1)+j+1, i*(nz+1)+j+1) for i in range(nx) for j in range(nz)], flip=fl, angle=60, uv=None)
        k.box(T, 'BLACK', (0, yt+.085, 1.795), (4.0, .07, .05), .012, lod=1); k.cyl(T, 'BLACK', (-1.99, yt+.085, 1.405), (1.99, yt+.085, 1.405), .022, 10, lod=1); k.box(T, 'WHITE', (0, yt+.155, 1.60), (.46, .012, .42), .018, lod=1, seg=3)
        for sd in (-1, 1): k.box(T, 'BLACK', (sd*2.02, yt-.01, 3.0), (.26, .03, 3.0), .006, lod=1); k.box(T, 'BLACK', (0, yt-.01, 3.0+sd*1.385), (4.2, .03, .25), .006, lod=1)

    def towers(k):
        D = k.D; zt = D.tower_top; W = 'PAINT_WHITE'; B = 'BODY'; C = 'CHASSIS'; top = 4.25
        for s in (D.tower_f, D.tower_r):
            y = k.y(s); f = lambda t: (.44-.13*t, .88-.28*t, .20-.05*t); ring = lambda z, g=0: [(x, y+v, z) for x, v in k.rrect(*(lambda a, b, r: (a+g, b+g, r+g*.5))(*f((z-4.52)/(zt-4.52))), 6)]
            k.loft(B, W, [ring(4.50, .075), ring(4.56, .070), ring(4.575, .058), ring(4.60, .004), ring(4.62), ring(5.5), ring(6.4), ring(zt-.10), ring(zt-.095, .008), ring(zt-.02, .008), ring(zt, -.012)], 2, 28)
            k.add(B, W, ring(zt, -.012), [tuple(range(28))]); k.lathe(B, 'BLACK', (0, y, zt-.003), Z, [(0, .16), (.05, .16), (.055, .13), (.02, .12), (.02, .001)], 20, 1)
            for i in range(28):                                       # rivets around the cap
                p = Vector(ring(zt-.055, .008)[i]); g = Vector((p.x/.35, (p.y-y)/.62, 0)).normalized(); k.lathe(B, W, p, g, [(0, .010), (.004, .007), (.005, .001)], 6, 1)
            for sd in (-1, 1):                                         # grab handles
                for dy in (-.45, .45): x = f((4.98-4.52)/(zt-4.52))[0]; k.sweep(B, 'BLACK', k.bend([(sd*(x-.01), y+dy-.09, 4.98), (sd*(x+.045), y+dy-.09, 4.98), (sd*(x+.045), y+dy+.09, 4.98), (sd*(x-.01), y+dy+.09, 4.98)], .02, 3), .009, 6)
            k.column(s, top); k.cyl(C, 'GREASE', (0, y, .75), (0, y, 3.15), .245, 32); k.cyl(C, 'GREASE', (0, y, 3.10), (0, y, 6.85), .195, 28); k.lathe(C, C, (0, y, 3.10), Z, [(-.10, .245), (-.10, .275), (.02, .275), (.06, .25), (.06, .19)], 28, 1, 40)
            k.lathe(C, C, (0, y, .62), Z, [(0, .001), (0, .30), (.10, .30), (.10, .25), (.72, .29), (.72, .345), (.80, .345), (.80, .29), (.92, .27), (.92, .24)], 28, 2, 40)
            for a in range(10): g = 2*math.pi*a/10; k.cyl(C, 'ALUMINUM', (.318*math.cos(g), y+.318*math.sin(g), 1.41), (.318*math.cos(g), y+.318*math.sin(g), 1.44), .014, 6, lod=1)
        y = k.y(D.tower_r); slope = .13/(zt-4.52)
        for sd in (-1, 1): k.decal(B, (sd*(.44-slope*(5.95-4.52)+.008), y, 5.95), (0, sd, 0), 1.00, 1.22, 'PM_BIG', up=(-sd*slope, 0, 1))

    def lights(k):
        L = k.D.L; y = k.y; B = 'BODY'; A = 'ALUMINUM'; f = F-.04; k.heads = [(sd*1.42, y(f-.10), 1.20) for sd in (-1, 1)]
        for sd, nm in ((-1, 'L'), (1, 'R')):
            # lamp pod under each front corner: two headlights and an arrow of five amber lamps
            k.box(B, 'CHASSIS', (sd*1.72, y(f+.06), 1.215), (.94, .10, .17), .03, seg=2); k.box(B, 'CHASSIS', (sd*2.06, y(f+.06), 1.215), (.23, .10, .37), .06, seg=3); k.box(B, 'CHASSIS', (sd*1.72, y(f+.10), 1.33), (.60, .06, .16), .01, lod=1)
            for x in (1.33, 1.53): k.lamp('LT_HEAD', 'L_WHITE', (sd*x, y(f), 1.215), Y, .080, A)
            for x, z in ((1.70, 0), (1.84, 0), (2.06, .105), (2.06, -.105), (1.97, 0), (2.13, 0)): k.lamp('LT_TURN_'+nm, 'L_AMBER', (sd*x, y(f), 1.215+z), Y, .050, 'BLACK')
            k.box(B, 'CHASSIS', (sd*1.70, y(L+.03), 1.50), (.62, .10, .19), .03, seg=2)
            for x, m, n in ((1.48, 'L_RED', 'LT_BRAKE'), (1.64, 'L_RED', 'LT_BRAKE'), (1.80, 'L_AMBER', 'LT_TURN_'+nm), (1.93, 'L_AMBER', 'LT_TURN_'+nm)): k.lamp(n, m, (sd*x, y(L+.10), 1.50), -Y, .060, 'BLACK')
            for s, z, m in ((1.20, 4.17, 'L_AMBER'), (1.20, 2.08, 'L_AMBER'), (L-.33, 4.17, 'L_RED'), (L-.33, 2.08, 'L_RED')):
                k.box(B, 'BLACK', (sd*(k.hw(z)+.006), y(s), z), (.016, .17, .075), .006, lod=1); k.box('LT_MARKER', m, (sd*(k.hw(z)+.020), y(s), z), (.030, .12, .044), .012, lod=1, seg=3)
            k.beacon(sd*1.45, .85 if sd > 0 else 11.9, 4.43); k.mirror(sd, .30, 3.05, 2.37, .34, reach=.74)
            # flood lamp on each corner of the hood
            c = Vector((sd*1.55, y(F+.16), 4.80)); k.cyl(B, 'BLACK', c-Vector((0, 0, .15)), c, .012, 8, lod=1); k.lathe(B, A, c, Vector((sd*.2, 1, -.25)).normalized(), [(-.11, .001), (-.10, .035), (-.03, .075), (.05, .092), (.055, .085), (.03, .078)], 20, 1, 50); k.lathe(B, 'L_WHITE' if 0 else 'WHITE', c, Vector((sd*.2, 1, -.25)).normalized(), [(.030, .080), (.042, .05), (.046, .001)], 18, 1, 60)
            # air conditioning units and mud flaps hang from the rear of the body
            for i in range(2):
                yc = y(12.45+i*1.00); G = 'CAB_GRAY'; x = sd*1.70; k.box(B, G, (x, yc, 1.24), (.74, .92, .66), .015); k.box(B, 'BLACK', (sd*2.066, yc, 1.24), (.02, .72, .54), .004, lod=1)
                k.lathe(B, A, (sd*2.070, yc, 1.24), (sd, 0, 0), [(0, .255), (.030, .250), (.032, .235), (.004, .225)], 28, 1, 40)
                k.fan(B, Vector((sd*2.072, yc, 1.24)), sd)
                k.lathe(B, 'BLACK', (sd*2.078, yc, 1.24), (sd, 0, 0), [(0, .045), (.02, .04), (.024, .001)], 14, 1)
                for q in (.09, .145, .20, .25): k.sweep(B, 'BLACK', [(sd*2.104, yc+q*math.cos(g), 1.24+q*math.sin(g)) for g in [2*math.pi*a/22 for a in range(22)]], .0028, 4, closed=True)
                for g in range(6): p = Vector((0, math.cos(g*math.pi/3), math.sin(g*math.pi/3))); k.cyl(B, 'BLACK', Vector((sd*2.104, yc, 1.24))+p*.05, Vector((sd*2.104, yc, 1.24))+p*.262, .003, 4, lod=1)
                for z in (.96, 1.52): k.box(B, A, (sd*2.074, yc, z), (.02, .90, .03), .004, lod=1)
            k.box(B, 'RUBBER', (sd*1.95, y(k.D.axle_r+.98), 1.12), (.52, .022, .95), .006, lod=1); k.box(B, 'CHASSIS', (sd*1.95, y(k.D.axle_r+.98), 1.56), (.56, .05, .06), .006, lod=1)
        k.lathe(B, 'BLACK', (0, y(F+.25), 4.665), Z, [(0, .10), (.05, .10), (.06, .05)], 16, 1); k.lathe('LT_BEACON', 'L_AMBER', (0, y(F+.25), 4.75), Z, [(0, .075), (.10, .07), (.135, .045), (.145, .001)], 18, 1, 50); k.beacons.append((0, y(F+.25), 4.95))
        k.sweep(B, 'BLACK', [(.55, y(F+.35), 4.62), (.55, y(F+.38), 5.55)], .005, 5)

    def chassis(k):
        y = lambda s: k.y(s-.18); C = 'CHASSIS'; A = 'ALUMINUM'; G = 'CAB_GRAY'; R = 'RUBBER'; H = 'BLACK'      # the numbers below count from a front axle at 3.88
        for sd in (-1, 1):
            k.box(C, C, (sd*.52, y(7.3), .98), (.16, 9.2, .30), .012); k.box(C, C, (sd*.52, y(7.3), 1.14), (.24, 9.2, .02), .004, lod=1); k.box(C, C, (sd*.52, y(7.3), .82), (.24, 9.2, .02), .004, lod=1)
            # battery and hydraulic box, open at the top
            k.box(C, G, (sd*1.66, y(5.62), 1.06), (.76, 1.70, .84), .010); k.box(C, H, (sd*1.64, y(5.62), 1.475), (.68, 1.60, .02), .004, lod=1); k.box(C, G, (sd*1.76, y(4.68), 1.10), (.34, .22, .40), .012, lod=1)
            for i in range(7): k.cyl(C, A, (sd*2.04, y(4.84+i*.26), .69), (sd*2.046, y(4.84+i*.26), .69), .009, 8, lod=1)
            for i in range(4): k.lathe(C, H, (sd*1.76-.12+.08*i, y(4.568), 1.10+.08*(i % 2)), Y, [(0, .020), (.010, .018), (.011, .001)], 12, 1)
            # generator housing: four doors with latches, a base with lifting holes, exhaust pipe and air filter on top
            k.box(C, C, (sd*1.60, y(7.72), 1.13), (.84, 2.02, .80), .014); k.box(C, C, (sd*1.60, y(7.72), .67), (.90, 2.10, .13), .012); k.box(C, A, (sd*2.052, y(7.72), .615), (.010, 2.06, .022), .003, lod=1)
            for i in range(4):
                q = y(6.97+i*.50); k.box(C, C, (sd*2.024, q, 1.13), (.016, .482, .73), .006, lod=1, seg=2); [k.box(C, H, (sd*2.036, q+.19, z), (.012, .030, .065), .004, lod=1) for z in (.90, 1.36)]
                for z in (.84, 1.13, 1.42): k.cyl(C, C, (sd*2.034, q-.228, z-.035), (sd*2.034, q-.228, z+.035), .008, 6, lod=1)
            for s in (6.98, 8.46): k.lathe(C, H, (sd*2.05, y(s), .67), (sd, 0, 0), [(.001, .036), (.002, .001)], 14, 1)
            for i in range(9): k.box(C, H, (sd*1.60, y(6.702), .84+i*.065), (.62, .008, .022), .002, lod=1)
            k.sweep(C, C, k.bend([(sd*1.02, y(7.75), 1.12), (sd*1.02, y(7.75), 1.46), (sd*1.02, y(8.05), 1.46), (sd*1.02, y(8.05), 1.34)], .09), .032, 10)
            k.lathe(C, C, (sd*1.00, y(8.62), 1.40), Y, [(-.24, .001), (-.24, .07), (-.22, .115), (.18, .115), (.20, .10), (.23, .10), (.24, .075), (.24, .001)], 22, 1, 40); k.box(C, C, (sd*1.00, y(8.62), 1.26), (.16, .12, .10), .008, lod=1)
            for s in (5.62, 7.72): k.box(C, C, (sd*1.05, y(s), 1.05), (1.0, .14, .14), .01, lod=1)
            k.box(C, A, (sd*2.044, y(5.62), .652), (.010, 1.70, .022), .003, lod=1); k.link(sd)
            # hydraulic lines and loose hoses around the front axle
            for i, (r, m) in enumerate(((.022, A), (.018, A), (.026, R), (.020, R), (.016, R))): k.sweep(C, m, k.bend([(sd*(.68+i*.055), y(3.55), 1.16+.02*(i % 2)), (sd*(.70+i*.055), y(5.2), 1.20), (sd*(.70+i*.055), y(9.4), 1.20), (sd*(.68+i*.05), y(10.5), 1.14)], .4), r, 6)
            for i in range(4): x = .98+i*.07; k.sweep(C, R, k.bend([(sd*.62, y(4.35+i*.10), 1.28), (sd*x, y(4.45+i*.09), 1.46-.03*i), (sd*(x+.12), y(4.60+i*.03), 1.05), (sd*1.42, y(4.76), .98+.03*i)], .15, 5), .017, 6)
            # accumulators, steering cylinder and guide rods
            for s in (3.95, 10.15): k.lathe(C, G, (sd*.92, y(s), .92), Z, [(0, .001), (0, .10), (.03, .13), (.44, .13), (.47, .10), (.50, .04), (.53, .04), (.53, .001)], 20, 1, 40)
            for s in (2.95, 11.05): k.lathe(C, R, (sd*.86, y(s), 1.02), Z, [(0, .11)]+[(.03+j*.045, .145 if j % 2 else .105) for j in range(11)]+[(.52, .10)], 18, 1, 60)
            k.cyl('BODY', C, (sd*1.02, y(2.62), 1.05), (sd*1.02, y(2.62), 1.62), .042, 12, lod=1); k.cyl(C, C, (sd*1.02, y(2.62), .66), (sd*1.02, y(2.62), 1.56), .022, 10, lod=1); k.box(C, C, (sd*.80, y(2.72), .72), (.56, .12, .07), .012, lod=1); k.lathe(C, C, (sd*1.02, y(2.62), .68), Z, [(0, .001), (0, .055), (.10, .055), (.12, .03)], 14, 1)
        for s in (2.9, 4.9, 6.9, 9.0, 11.6): k.box(C, C, (0, y(s), .98), (1.2, .18, .24), .012)
        k.cyl(C, C, (0, y(5.0), .95), (0, y(9.6), .85), .07, 16, lod=1); k.box(C, C, (0, y(7.3), 1.05), (.86, 2.1, .55), .04); k.box(C, C, (0, y(7.3), 1.36), (1.5, 1.7, .05), .012, lod=1)
        k.lathe(C, G, (.3, y(9.15), 1.36), X, [(-.36, .001), (-.36, .13), (-.32, .16), (.32, .16), (.36, .13), (.36, .001)], 22, 1, 40); k.lathe(C, C, (.26, y(5.55), 1.28), Z, [(0, .10), (.16, .10), (.18, .15), (.24, .16), (.28, .13), (.29, .001)], 20, 1, 40)
        for sd in (-1, 1):
            for i in range(6): k.sweep(C, R if i % 2 else A, k.bend([(sd*(.10+.05*i), y(5.7), 1.33), (sd*(.12+.05*i), y(6.3), 1.42), (sd*(.12+.05*i), y(8.6), 1.42), (sd*(.05+.05*i), y(9.5), 1.30)], .15), .013, 5)

    def fan(k, n, c, sd):
        """Six twisted blades in one dark metal, set back behind their guard."""
        for a in range(6):
            g = a*math.pi/3; V = []
            for r, w, tw in ((.045, .040, 38), (.12, .075, 30), (.215, .095, 20)):
                for e in (-1, 1): h = g+e*w/r/2; V.append(c+Vector((sd*(.012+e*w*.5*math.sin(math.radians(tw))*.55), r*math.cos(h), r*math.sin(h))))
            F = [(0, 1, 3, 2), (2, 3, 5, 4)]; k.add(n, 'CHASSIS', V, F, lod=1, angle=60); k.add(n, 'CHASSIS', V, F, lod=1, angle=60, flip=True)

    def link(k, sd):
        """Heavy arm between the chin of the body and the chassis. It turns about its lower end and slides into the chin while the body goes up."""
        D = k.D; x = sd*1.80; b = Vector((x, k.y(4.95), 1.52)); a = Vector((x, k.y(1.30), 1.47)); run = a.y-b.y; ln = math.hypot(run, D.lift)+.10; n = k.node(f'LINK_{"L" if sd < 0 else "R"}', 'CHASSIS', b); a0 = math.atan2(a.z-b.z, run); d = Vector((0, math.cos(a0), math.sin(a0))); u = Vector((0, -d.y*0-d.z, d.y))
        k.loft(n, 'CHASSIS', [[b+d*(ln*f)+Vector((p*w, 0, 0))+u*(q*h) for p, q in k.rrect(1, 1, .35, 3)] for f, w, h in ((-.02, .05, .05), (.02, .065, .062), (.45, .070, .070), (.98, .055, .055), (1, .05, .05))], 2, 50, cap=True)
        for e in (-1, 1): k.box('CHASSIS', 'CHASSIS', b+Vector((e*.09, 0, -.03)), (.025, .20, .18), .01, lod=1)
        k.cyl('CHASSIS', 'ALUMINUM', b-Vector((.115, 0, 0)), b+Vector((.115, 0, 0)), .024, 12, lod=1)
        k.anims['IADML_LIFT'][n] = lambda t: (O, Quaternion(X, math.atan2(a.z-b.z+D.lift*t, run)-a0), ONE)
