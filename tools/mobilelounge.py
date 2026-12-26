"""Original 1962 Mobile Lounge: flat roof, cab at each end, scissor lift on a truck chassis.
The two ends differ: the front (626 and 639 in the photos) has a pod below the cab, the rear (628 and the 1962 photo) a rounded cab floor and a grille."""
import math
from mathutils import Vector
import dims
from mathutils import Matrix
from lounge import Base, O, ONE, X, Y, Z, rot, mrot


class MobileLounge(Base):
    on_body = {'LT_BEACON', 'LT_MARKER', 'LT_FLOOD'}
    spokes = False; rims = 'CHASSIS'; ribs = True

    def __init__(k):
        k.visor = (.66, .50, 4.80); k.two_cabs = True; k.eye = Vector((0, dims.ML.L/2+.33, 4.14)); k.cabfloor = 2.76; k.shelf = dims.ML.L/2+1.13; k.dashdrop = .09; super().__init__(dims.ML)

    def build(k):
        D = k.D; L = D.L; y = k.y; B = 'BODY'; W = 'PAINT_WHITE'; G = 'CAB_GRAY'; C = 'CHASSIS'
        for n in ('LT_HEAD', 'LT_TURN_L', 'LT_TURN_R', 'LT_BRAKE', 'LT_MARKER_C'): k.node(n, C)
        for n in sorted(k.on_body): k.node(n, B)
        prof = [(2.42, 2.30), (2.435, 2.365), (2.48, 2.415), (2.56, 2.44), (4.86, 2.44), (4.96, 2.428), (5.05, 2.393), (5.12, 2.34), (5.165, 2.27), (5.18, 2.20)]
        out = k.shell(prof, [(2.20*u, 5.18+.15*(1-u**2.0)) for u in (1, .94, .85, .7, .5, .25, 0)], 'ML_SIDE', False); c = (0, 3.85)
        k.interior(.20, L-.20, [(6.02, 10.94, (True, True)), (4.50, 5.62, (True, True)), (11.34, 12.46, (True, True))], [(-.92, .17), (.92, .17)], [(.92, 1.7, L-1.7)], [(.70, (2.0, 3.7, 5.3, 6.9, 8.5, 10.1, 11.7, 13.3))]); k.walls()
        q = lambda hx, z0, z1, r: [(hx, z0)]+[(hx-r+r*math.cos(math.radians(a)), z1-r+r*math.sin(math.radians(a))) for a in range(0, 91, 15)]+[(-hx+r-r*math.sin(math.radians(a)), z1-r+r*math.cos(math.radians(a))) for a in range(0, 91, 15)]+[(-hx, z0)]; r1 = q(2.13, 2.70, 5.05, .15); r2 = q(1.98, 2.78, 4.98, .06)
        big = [(x*1.012, 3.8+(z-3.8)*1.012) for x, z in out]
        for e, s0, end, dn in ((1, 0, 'front', 'DOOR_F'), (-1, L, 'rear', 'DOOR_R')):
            d = lambda a: y(s0)+e*a; dr = {}
            sc = lambda f: [(x*f, 3.8+(z-3.8)*f) for x, z in out]; k.loft(B, W, [[(x, d(a), z) for x, z in sc(f)] for a, f in ((-.03, 1.0005), (-.02, 1.012), (.145, 1.012), (.178, 1.007), (.196, .996))], 2, 34); k.ring(W, sc(.996), r1, d(.196), d(.20), c, end); k.ring(G, r1, r2, d(.20), d(-.16), c, 'in'); k.box(B, 'BLACK', (0, d(.1995), 5.155), (.008, .004, .19), 0, lod=1)
            k.end_wall(out, r2, .16 if e > 0 else L-.16, c, e)
            k.box(B, G, (0, d(-.14), 4.92), (3.98, .07, .16), .01); k.box(B, 'CREAM', (0, d(-.186), 4.915), (3.98, .024, .18), .006, lod=1)
            for sd, nm in ((-1, 'L'), (1, 'R')):
                dr.update(k.bifold(dn+nm, 1.96, .72, 2.80, 4.84, .12 if e > 0 else L-.12, e, G, [(.29, .71, 3.48, 4.62)], sd)); k.hinges(f'{dn}{nm}', sd, d(-.12), e)
                k.box(B, G, (sd*.688, d(-.145), 3.80), (.056, .07, 2.12), .006)      # post between the door and the cab
                k.decal(f'{dn}{nm}_A', (sd*1.65, d(-.112), 3.12), (-e, 0, 0), .58, .58, 'ML_CODE'); k.mirror(sd, .20 if e > 0 else L-.20, 4.0, 2.44, .20, e, .46, brace=False); k.box(B, 'CHASSIS', (sd*1.34, d(-.12), 2.772), (1.32, .16, .066), .006, lod=1)
                k.prism(B, W, [(sd*x, z) for x, z in (((.70, 2.74), (2.40, 2.74), (2.40, 2.44), (2.30, 2.40), (.70, 2.05)) if e > 0 else ((.70, 2.74), (2.40, 2.74), (2.40, 2.44), (2.18, 2.38), (2.14, 2.16), (2.08, 2.10), (.70, 2.05)))], d(-.10), d(.215), axis='y', bevel=.012); k.decal(B, (sd*1.55, d(.2165), 2.62), (-e, 0, 0), 1.62, .23, 'SCUFF')      # white panel under the doors with its black scuffs: it rises toward the outside at the front, at the rear it is a plain sheet
            k.anim('IADML_DOOR_FRONT' if e > 0 else 'IADML_DOOR_REAR', dr)
            # cab: shape measured from photo LOC 00771v and photos of the real 626. It sticks out 1.2 m, and a hollow chin slopes back to the chassis
            k.cab(-1.2, .85, .68, ([(2.18, .34), (2.186, .25), (2.215, .15), (2.27, .07), (2.35, .018), (2.44, 0)] if e > 0 else [(2.10, .62), (2.115, .46), (2.16, .30), (2.24, .16), (2.35, .055), (2.47, .004), (2.56, 0)])+[(3.30, .004), (4.60, .15), (4.70, .165), (4.80, .185), (4.86, .215), (4.885, .28)], (.575, 3.42, 4.54), (-.86, -.02, 3.42, 4.52), G, e, .10, wiper_top=True); k.box(B, 'RUBBER', (0, (d(1.13)+d(-.80))/2, 2.735), (1.26, 1.93, .05), lod=1)
            k.visor_hood(e, d)
            if e > 0: k.pod(e, d)
            else: k.belly(d)
            k.decal(B, (0, d(1.206), 3.04), (-e, 0, 0), 1.24, .78, 'ML_NUM'); k.nose(e, d); k.checks(e, d); k.led_sign(d(-.92), -e, 4.86, 'WASHINGTON DULLES')
        k.heads = [(sd*1.02, y(-.30), 1.68) for sd in (-1, 1)]; k.undercarriage(); k.scissors(); k.axles()

    def cockpit(k):
        super().cockpit(); q = mrot(38, 'X'); c = k.eye+Vector((0, .60, -.62-k.dashdrop)); k.box('BTN_5', 'BLACK', c+q @ Vector((.215+.096, .145-.066, .0135)), (.0935, .0575, .016), .004, q, 1, 3)       # this type has no canopy: a blank in place of the switch
        k.turned_copy({n for n in k.order if n == 'CKPT' or k.nodes[n][0] == 'CKPT'}, '_R')      # same driver's station at the other end

    def walls(k):
        """Fixtures on the blank walls between the windows: louvers, pictograms, and a pillar beside each group of windows."""
        B = 'BODY'; y = k.y; x = k.D.HW-.072; fl = k.D.floor
        for sd in (-1, 1):
            for s in (5.06, 11.90):
                k.box(B, 'CREAM', (sd*(x-.012), y(s), fl+1.52), (.03, .78, 1.02), .010, lod=1, seg=2)
                for i in range(17): k.box(B, 'BLACK', (sd*(x-.0285), y(s), fl+1.08+i*.055), (.006, .68, .020), 0, lod=1); k.box(B, 'CREAM', (sd*(x-.033), y(s), fl+1.104+i*.055), (.014, .68, .012), .003, lod=1)
            for s in (5.84, 11.12): k.box(B, 'LINING', (sd*(x-.02), y(s), (fl+k.D.z1-.2)/2), (.05, .10, k.D.z1-.2-fl), .008, lod=1)
            for s in (6.77, 8.48, 10.19): k.no_smoking((sd*(x-.002), y(s), 4.86), (-sd, 0, 0), r=.040)
            for s, w in ((3.40, 1.68), (8.48, 5.10), (13.55, 1.68)): k.box(B, 'ALUMINUM', (sd*(x-.012), y(s), 3.375), (.035, w, .022), .006, lod=1)

    def hinges(k, n, sd, y, e):
        """Pivot brackets at the top and bottom of the folding doors, and a rain gutter above them."""
        B = 'BODY'; k.box(B, 'WHITE', (sd*1.34, y+e*.035, 4.865), (1.30, .035, .022), .005, lod=1)
        for x, nd in ((1.88, n+'_A'), (.80, n+'_B')):
            for z in (2.87, 4.74): k.box(nd, 'BLACK', (sd*x, y+e*.012, z), (.13, .020, .040), .005, lod=1); k.lathe(nd, 'BLACK', (sd*(x+(.05 if x > 1 else -.05)), y+e*.022, z-.03), Z, [(0, .001), (0, .020), (.06, .020), (.06, .001)], 12, 1)

    def pod(k, e, d):
        """Below the front cab: a flap with two ribs, then a panel that runs down to the bumper. As wide as the cab, so the sides are one surface."""
        B = 'BODY'; G = 'CAB_GRAY'; C = 'CHASSIS'; a = Vector((0, d(.93), 2.235)); b = Vector((0, d(.24), 1.10)); t = (b-a).normalized(); n = Vector((0, e*abs(t.z), -abs(t.y))).normalized(); X1 = Vector((-e, 0, 0)); L = (b-a).length; q = Matrix((X1, -t, n)).transposed(); P = lambda u, v, o=0: a+t*(v*L)+X1*u+n*o
        k.prism(B, G, [(a.y, a.z), (b.y, b.z), (d(-.48), 1.10), (d(-.48), 2.235)], -.668, .668, bevel=.03)
        for u0, u1 in ((-.62, -.235), (-.215, .62)): k.box(B, G, P((u0+u1)/2, .5, .003), (u1-u0, L*.93, .020), .008, q, 1, 2)
        k.box(B, 'BLACK', P(-.42, .64, .015), (.20, .22, .008), .003, q, 1); k.decal(B, P(.19, .62, .0145), X1, .44, .11, 'STAND', up=-t)
        prof = [(2.70, 0), (2.44, 0), (2.35, .018), (2.27, .07), (2.215, .15), (2.19, .24)]                     # the flap follows the round floor of the cab
        k.loft(B, G, [[(x, d(1.2-o+dd), z-dd*.4) for x, dd in ((-.41, -.02), (-.405, .028), (.405, .028), (.41, -.02))] for z, o in prof], 1, 40, closed=False); k.box(B, 'BLACK', (0, d(1.215), 2.712), (.86, .045, .020), .006, lod=1)
        for x in (-.30, .30): k.prism(B, C, [(d(1.226), 2.67), (d(1.290), 2.50), (d(1.290), 2.34), (d(1.23), 2.24), (d(1.15), 2.235)], x-.020, x+.020, bevel=.006, lod=1)

    def belly(k, d):
        """Ribbed box under the rear end of the body, dark with road dirt."""
        x = 2.02; z0, z1 = 2.03, 2.45; y0, y1 = d(-.10), d(-2.10); n = 9; pr = [(x, z1)]
        for i in range(n): z = z1-(i+.5)*(z1-z0)/n; h = (z1-z0)/n*.34; pr += [(x, z+h), (x-.014, z+h*.4), (x-.014, z-h*.4), (x, z-h)]
        pr += [(x, z0), (-x, z0)]+[(-a, b) for a, b in pr[::-1]]; pr = [p for i, p in enumerate(pr) if i == 0 or p != pr[i-1]]
        k.prism('BODY', 'CHASSIS', pr[:-1] if pr[0] == pr[-1] else pr, min(y0, y1), max(y0, y1), axis='y', bevel=0)
        for sd in (-1, 1): k.box('BODY', 'BLACK', (sd*(x+.02), d(-1.05), 2.10), (.05, .16, .14), .01, lod=1)

    def visor_hood(k, e, d):
        """Curved hood over the windshield. It is highest and deepest in the middle and ends at the sides of the cab."""
        L = []
        for i in range(-10, 11):
            u = i/10; a = abs(u); x = .665*math.copysign(min(1, a/.86), u); back = max(0, (a-.86)/.14); f = 1.045-.10*back*3.2; z = 4.745-.05*a**3-.10*back; p = .15*(1-.35*a**4)
            L.append([(x+math.copysign(.02*back, u), d(f-.05), z+.030), (x+math.copysign(.014*a, u), d(f+p), z-.030), (x+math.copysign(.014*a, u), d(f+p-.004), z-.052), (x, d(f-.05), z-.012)])
        k.loft('BODY', 'CAB_GRAY', L, 1, 45, cap=True)

    def checks(k, e, d):
        """Black and yellow strip above each pair of doors, seen from the cabin."""
        for sd in (-1, 1): k.decal('BODY', (sd*1.33, d(-.2), 4.915), (e, 0, 0), 1.18, .098, 'CHECK')

    def nose(k, e, d):
        """End of the chassis: a plate on each side with a raised rim and three lamps. Pontoon fenders carry the arrows of turn lamps."""
        C = 'CHASSIS'; G = 'CAB_GRAY'; zt, zb = 2.03, 1.05; f = lambda z: d(-.55-.25*(zt-z)/(zt-zb)); tilt = mrot(-e*14.3, 'X')
        k.prism(C, G, [(f(zt), zt), (f(zb), zb), (d(-1.6), zb), (d(-1.6), zt)], -1.52, 1.52, bevel=.03)
        k.box(C, G, (0, d(-1.0), .88), (2.3, .10, .40), .015)
        for i in range(6): k.box(C, C, (-.875+i*.35, d(-.94), .88), (.09, .05, .38), .01, lod=1)
        for sd in (-1, 1): k.box(C, C, (sd*1.24, d(-1.0), .86), (.10, .22, .50), .02); k.lathe(C, 'ALUMINUM', (sd*1.24, d(-.86), .68), X, [(-.04, .03), (-.04, .075), (.04, .075), (.04, .03), (-.04, .03)], 16, 1)
        if e < 0:                                              # grille between the lamps
            for sd in (-1, 1):
                k.box(C, 'BLACK', (sd*.33, f(1.56)+e*.006, 1.56), (.60, .020, .52), .006, tilt, 1)
                for i in range(13): z = 1.56+tilt.to_3x3()[2][2]*(-.23+i*.0383); k.box(C, C, (sd*.33, f(z)+e*.020, z), (.58, .010, .012), .002, tilt, 1)
                for x in (.02, .64): k.box(C, G, (sd*x, f(1.56)+e*.016, 1.56), (.025, .03, .56), .006, tilt, 1)
            for z in (1.29, 1.83): k.box(C, G, (0, f(z)+e*.016, z), (1.30, .03, .025), .006, tilt, 1)
        ax = Vector((0, e, -.255)).normalized()
        for sd, nm in ((-1, 'L'), (1, 'R')):
            for x, z, w, h in ((1.09, zt-.05, .80, .035), (1.09, zb+.05, .80, .035), (.70, (zt+zb)/2, .035, .93), (1.48, (zt+zb)/2, .035, .93)): k.box(C, G, (sd*x, f(z)+e*.012, z), (w, .045, h), .01, tilt, 1)
            for z, r, n, m in ((1.80, .085, 'LT_HEAD', 'L_WHITE'), (1.55, .085, 'LT_HEAD', 'L_WHITE'), (1.30, .078, 'LT_MARKER_C' if e > 0 else 'LT_BRAKE', 'L_RED')): k.lamp(n, m, (sd*1.05, f(z)+e*.045, z), ax, r, 'ALUMINUM')
            z = 1.615; k.box(C, C, (sd*1.80, d(-.452), z), (.36, .05, .13), .02, seg=2); k.box(C, C, (sd*2.03, d(-.452), z), (.20, .05, .34), .06, seg=3)
            for x, dz in ((1.67, 0), (1.82, 0), (2.00, .098), (2.00, -.098), (2.10, 0)): k.lamp('LT_TURN_'+nm, 'L_AMBER', (sd*x, d(-.418), z+dz), (0, e, 0), .052, 'BLACK', .03)

    def fender(k, sd, s):
        """Pontoon fender: a flat top that reaches forward past the tire, a blunt front face for the lamps, a round sweep down behind the wheel."""
        e = 1 if s < k.D.L/2 else -1; yc = k.y(s); r = k.D.tire_r; ri = r+.115; ro = r+.205; zt = r+1.02; P = lambda u, z: (yc+e*u, z)
        top = [(1.50, 1.42), (1.515, zt-.10), (1.49, zt-.03), (1.43, zt), (.30, zt)]; a0 = math.degrees(math.asin(min(1, (zt-r)/(ro+.03)))); m = 16
        top += [(ro*math.cos(math.radians(a)), r+ro*math.sin(math.radians(a))) for a in [92+(146-92)*i/m for i in range(m+1)]]; inner = [(ri*math.cos(math.radians(a)), r+ri*math.sin(math.radians(a))) for a in [146-(146-44)*i/28 for i in range(29)]]
        k.prism('CHASSIS', 'CAB_GRAY', [P(u, z) for u, z in top+inner+[(ri*math.cos(math.radians(44))+.03, 1.42)]], min(sd*1.42, sd*2.34), max(sd*1.42, sd*2.34), bevel=.022)
        for i in range(2): k.decal('CHASSIS', (sd*2.3415, yc+e*(1.15-i*.46), zt-.10), (0, sd, 0), .40, .05, 'TAPE')
        k.box('LT_TURN_'+('L' if sd < 0 else 'R'), 'L_AMBER', (sd*2.348, yc+e*1.42, zt-.10), (.02, .08, .05), .008, lod=1, seg=2)

    def undercarriage(k):
        D = k.D; L = D.L; y = k.y; C = 'CHASSIS'; k.box(C, C, (0, y(L/2), 1.52), (2.5, L-2.0, .92), .03)
        for sd in (-1, 1):                                                    # dark skirt that hangs from the body and covers the folded lift
            k.box('BODY', C, (sd*1.72, y(7.05), 2.235), (.05, 12.7, .39), .008); k.box('BODY', C, (sd*1.75, y(7.05), 2.07), (.05, 12.7, .05), .008, lod=1)
            for i in range(11): k.box('BODY', C, (sd*1.76, y(1.05+i*1.2), 2.235), (.05, .07, .37), .008, lod=1)
        k.box('BODY', C, (0, y(.75), 2.235), (3.4, .05, .39), .008, lod=1)
        for sd in (-1, 1):
            k.box(C, C, (sd*1.42, y(L/2), 1.98), (.42, L-3.6, .10), .015); k.box(C, C, (sd*1.45, y(L/2), 1.05), (.38, L-6.2, .12), .015)
            for i in range(9):
                s = 3.75+i*.97; k.box(C, C, (sd*1.27, y(s), 1.50), (.06, .86, .70), .012, lod=1)
                if i in (1, 2, 6): [k.box(C, 'BLACK', (sd*1.305, y(s), 1.28+j*.075), (.02, .66, .03), .004, lod=1) for j in range(7)]
                elif i == 4: k.box(C, 'ALUMINUM', (sd*1.31, y(s), 1.60), (.03, .42, .26), .01, lod=1)
            k.decal('BODY', (sd*(k.hw(4.06)+.012), y(11.87), 4.06), (0, sd, 0), 1.2, 1.2, 'ML_RED')      # red letter of the newer paint, blank on the others
            k.box(C, C, (sd*1.645, y(L/2), 1.05), (.012, L-6.1, .11), .003, lod=1)
            for i in range(16): k.decal(C, (sd*1.6525, y(L/2)-4.35+i*.58, 1.05), (0, sd, 0), .50, .055, 'TAPE')
            for s in (D.axle_f, D.axle_r): k.fender(sd, s)
            for s in (.42, L-.42):
                ax = Vector((sd, 0, -.7)).normalized(); k.lathe('BODY', 'ALUMINUM', (sd*2.45, y(s), 4.98), ax, [(-.02, .10), (.07, .09), (.10, .075), (.10, .06)], 16, 1)
                k.lathe('LT_FLOOD', 'L_AMBER', (sd*2.47, y(s), 4.965), ax, [(.05, .065), (.07, .045), (.08, .001)], 14, 1, 60); k.box('LT_MARKER', 'L_AMBER', (sd*2.35, y(s+(1.4 if s < 1 else -1.4)), 2.56), (.05, .12, .045), .012, lod=1, seg=2)
        for s in (2.2, L-2.2): k.beacon(0, s, 5.31)

    def scissors(k):
        """Two crossed pairs. The arms turn about a center that stays midway between chassis and body."""
        D = k.D; C = 'CHASSIS'; ar = 4.4; h0 = .22; zc = 2.09+h0/2; tg = {}
        pose = lambda sg: (lambda t: (Vector((0, 0, D.lift*t/2)), rot(X, sg*math.degrees(math.asin((h0+D.lift*t)/ar))), ONE))
        for j, s in enumerate((4.7, D.L-4.7)):
            y = k.y(s)
            for sg in (-1, 1):
                n = k.node(f'SCISSOR_{j}{"A" if sg > 0 else "B"}', C, (0, y, zc)); tg[n] = pose(sg)
                for sd in (-1, 1): k.box(n, C, (sd*(1.0+.06*sg), y, zc), (.09, ar, .15), .012)
                for ey in (0, -ar/2+.05, ar/2-.05): k.cyl(n, 'ALUMINUM', (-1.09, y+ey, zc), (1.09, y+ey, zc), .042, 12, lod=1)
        k.anims['IADML_LIFT'].update(tg)
