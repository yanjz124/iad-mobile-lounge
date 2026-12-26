"""Original 1962 Mobile Lounge: flat roof, cab at each end, scissor lift on a truck chassis."""
import math
from mathutils import Vector
import dims
from lounge import Base, O, ONE, X, Y, Z, rot, mrot


class MobileLounge(Base):
    on_body = {'LT_BEACON', 'LT_MARKER', 'LT_FLOOD'}
    LUGS, LUG_ANGLE, LUG_W, LUG_H = 40, 0, .10, .022

    def __init__(k):
        k.visor = (.66, .50, 4.80); k.two_cabs = True; k.eye = Vector((0, dims.ML.L/2+.33, 4.14)); k.cabfloor = 2.76; super().__init__(dims.ML)

    def build(k):
        D = k.D; L = D.L; y = k.y; B = 'BODY'; W = 'PAINT_WHITE'; G = 'CAB_GRAY'; C = 'CHASSIS'
        for n in ('LT_HEAD', 'LT_TURN_L', 'LT_TURN_R', 'LT_BRAKE', 'LT_MARKER_C'): k.node(n, C)
        for n in sorted(k.on_body): k.node(n, B)
        prof = [(2.42, 2.12), (2.62, 2.37), (2.90, 2.44), (4.90, 2.44), (5.08, 2.39), (5.18, 2.27)]
        out = k.shell(prof, [(2.27*u, 5.18+.15*(1-u**2.4)) for u in (1, .94, .85, .7, .5, .25, 0)], 'ML_SIDE', False); k.interior(1.9, 1.9); c = (0, 3.85)
        r1 = [(2.10, 2.70), (2.10, 5.04), (-2.10, 5.04), (-2.10, 2.70)]; r2 = [(1.98, 2.78), (1.98, 4.98), (-1.98, 4.98), (-1.98, 2.78)]
        big = [(x*1.012, 3.8+(z-3.8)*1.012) for x, z in out]
        for e, s0, end, dn in ((1, 0, 'front', 'DOOR_F'), (-1, L, 'rear', 'DOOR_R')):
            d = lambda a: y(s0)+e*a; dr = {}
            k.bridge(B, W, out, big, d(-.02), d(-.02), c, flip=e > 0); k.ring(W, big, big, d(-.02), d(.16), c, 'out'); k.ring(W, big, r1, d(.16), d(.20), c, end); k.ring(W, r1, r2, d(.20), d(-.16), c, 'in')
            k.end_wall(out, r2, .16 if e > 0 else L-.16, c, e)
            k.box(B, G, (0, d(-.14), 4.92), (3.98, .07, .16), .01)
            for sd, nm in ((-1, 'L'), (1, 'R')):
                dr.update(k.bifold(dn+nm, 1.96, .72, 2.80, 4.84, .12 if e > 0 else L-.12, e, G, [(.27, .73, 3.50, 4.60)], sd))
                k.box(B, G, (sd*.688, d(-.145), 3.80), (.056, .07, 2.12), .006)      # post between the door and the cab
                k.decal(f'{dn}{nm}_A', (sd*1.65, d(-.112), 3.12), (-e, 0, 0), .58, .58, 'ML_CODE'); k.mirror(sd, .35 if e > 0 else L-.35, 4.0, 2.44, .42, e, 1.0)
                k.prism(B, W, [(sd*x, z) for x, z in ((.70, 2.74), (2.36, 2.74), (2.36, 2.52), (2.22, 2.44), (.70, 2.09))], d(-.45), d(.215), axis='y', bevel=.012)      # white panel under the doors, lower toward the cab
            k.anim('IADML_DOOR_FRONT' if e > 0 else 'IADML_DOOR_REAR', dr)
            # cab: shape measured from photo LOC 00771v and photos of the real 626. It sticks out 1.2 m, and a hollow chin slopes back to the chassis
            k.cab(-1.2, .85, .68, 2.22, 4.80, (3.42, 4.57), G, .15, (-.92, -.02), e); k.box(B, 'FLOOR', (0, (d(1.15)+d(-.80))/2, 2.735), (1.26, 1.95, .05), lod=1)
            k.box(B, G, (0, d(1.12), 4.80), (1.42, .24, .11), .045, lod=1, seg=2)
            k.prism(B, G, [(d(1.0), 2.23), (d(-.38), 1.10), (d(-.46), 1.10), (d(-.46), 2.23)], -.62, .62, bevel=.02); k.box(B, C, (.27, d(.283), 1.63), (.30, .012, .40), .004, mrot(-e*50.7, 'X'), 1)
            k.box(B, G, (0, d(1.215), 2.44), (.86, .05, .44), .02, lod=1, seg=2); k.box(B, 'BLACK', (0, d(1.225), 2.67), (.90, .05, .03), .008, lod=1)
            for x in (-.30, .30): k.box(B, 'ALUMINUM', (x, d(1.245), 2.45), (.07, .02, .42), .005, lod=1)
            k.decal(B, (0, d(1.206), 3.02), (-e, 0, 0), 1.24, .78, 'ML_NUM'); k.nose(e, d)
        k.heads = [(sd*1.02, y(-.30), 1.68) for sd in (-1, 1)]; k.undercarriage(); k.scissors(); k.axles()

    def cockpit(k):
        super().cockpit(); k.turned_copy({n for n in k.order if n == 'CKPT' or k.nodes[n][0] == 'CKPT'}, '_R')      # same driver's station at the other end

    def nose(k, e, d):
        """Chassis front: one plate on each side of the cab's chin with a raised rim and three lamps, an arrow of turn lamps in front of each fender."""
        C = 'CHASSIS'; G = 'CAB_GRAY'; zt, zb = 2.03, 1.05; f = lambda z: d(-.55-.25*(zt-z)/(zt-zb)); tilt = mrot(-e*14.3, 'X')
        k.prism(C, G, [(f(zt), zt), (f(zb), zb), (d(-1.6), zb), (d(-1.6), zt)], -1.52, 1.52, bevel=.03)
        k.box(C, G, (0, d(-1.0), .88), (2.3, .10, .40), .015)
        for i in range(6): k.box(C, C, (-.875+i*.35, d(-.94), .88), (.09, .05, .38), .01, lod=1)
        for sd in (-1, 1): k.box(C, C, (sd*1.24, d(-1.0), .86), (.10, .22, .50), .02); k.lathe(C, 'ALUMINUM', (sd*1.24, d(-.86), .68), X, [(-.04, .03), (-.04, .075), (.04, .075), (.04, .03), (-.04, .03)], 16, 1)
        nd, mt = ('LT_HEAD', 'L_WHITE') if e > 0 else ('LT_BRAKE', 'L_RED'); ax = Vector((0, e, -.255)).normalized()
        for sd, nm in ((-1, 'L'), (1, 'R')):
            for x, z, w, h in ((1.09, zt-.05, .80, .035), (1.09, zb+.05, .80, .035), (.70, (zt+zb)/2, .035, .93), (1.48, (zt+zb)/2, .035, .93)): k.box(C, G, (sd*x, f(z)+e*.012, z), (w, .045, h), .01, tilt, 1)
            for z, r, n, m in ((1.80, .085, nd, mt), (1.55, .085, nd, mt), (1.30, .078, 'LT_MARKER_C', 'L_RED')): k.lamp(n, m, (sd*1.05, f(z)+e*.045, z), ax, r, 'ALUMINUM')
            k.box(C, C, (sd*1.92, d(-1.03), 1.72), (.40, .07, .13), .02); k.box(C, C, (sd*2.14, d(-1.03), 1.72), (.19, .07, .37), .05); k.box(C, G, (sd*1.72, d(-1.16), 1.76), (.80, .20, .16), .02)
            for x, z in ((1.80, 0), (1.95, 0), (2.09, .105), (2.09, -.105), (2.18, 0)): k.lamp('LT_TURN_'+nm, 'L_AMBER', (sd*x, d(-.975), 1.72+z), (0, e, 0), .055, 'BLACK')

    def fender(k, sd, s):
        r = k.D.tire_r+.14; yc, zc = k.y(s), k.D.tire_r; x0, x1, x2 = sd*1.40, sd*2.32, sd*2.29; A = [math.radians(a) for a in (range(36, 181, 12) if s < k.D.L/2 else range(0, 145, 12))]    # open toward the end of the vehicle, as on the real 626
        V = []; F = []; n = len(A)-1
        for a in A: V += [(x, yc+q*math.cos(a), zc+q*math.sin(a)) for x, q in ((x0, r+.035), (x1, r+.035), (x1, r-.10), (x0, r), (x2, r), (x2, r-.10))]
        for i in range(n):
            a, b = i*6, i*6+6; F += [(a+p, b+p, b+q, a+q) for p, q in ((0, 1), (1, 2), (2, 5), (5, 4), (4, 3))]
        e = n*6; F += [(0, 1, 4, 3), (1, 2, 5, 4), (e+3, e+4, e+1, e), (e+4, e+5, e+2, e+1)]; k.add('CHASSIS', 'CAB_GRAY', V, F, flip=sd < 0, angle=40)

    def undercarriage(k):
        D = k.D; L = D.L; y = k.y; C = 'CHASSIS'; k.box(C, C, (0, y(L/2), 1.52), (2.5, L-2.0, .92), .03)
        for sd in (-1, 1):
            k.box(C, C, (sd*1.42, y(L/2), 1.98), (.42, L-3.6, .10), .015); k.box(C, C, (sd*1.45, y(L/2), 1.05), (.38, L-6.2, .12), .015)
            for i in range(9):
                s = 3.75+i*.97; k.box(C, C, (sd*1.27, y(s), 1.50), (.06, .86, .70), .012, lod=1)
                if i in (1, 2, 6): [k.box(C, 'BLACK', (sd*1.305, y(s), 1.28+j*.075), (.02, .66, .03), .004, lod=1) for j in range(7)]
                elif i == 4: k.box(C, 'ALUMINUM', (sd*1.31, y(s), 1.60), (.03, .42, .26), .01, lod=1)
            k.decal('BODY', (sd*(k.hw(4.06)+.012), y(11.505), 4.06), (0, sd, 0), 1.2, 1.2, 'ML_RED')      # red letter of the newer paint, blank on the others
            for i in range(4): k.decal(C, (sd*1.644, y(L/2)-3.6+i*2.4, 1.05), (0, sd, 0), .52, .09, 'TAPE')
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
