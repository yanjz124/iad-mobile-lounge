"""Plane-Mate: tower type with screw lift and an accordion canopy around the cab."""
import math
from mathutils import Vector
import dims
from lounge import Base, O, I, ONE, X, Y, Z


class PlaneMate(Base):
    on_body = {'LT_HEAD', 'LT_TURN_L', 'LT_TURN_R', 'LT_BRAKE', 'LT_BEACON', 'LT_MARKER'}

    def __init__(k):
        k.visor = (.98, .46, 4.02); k.eye = Vector((0, dims.PM.L/2+.12, 3.36)); k.cabfloor = 2.05; super().__init__(dims.PM)

    def build(k):
        D = k.D; L = D.L; y = k.y; B = 'BODY'; W = 'PAINT_WHITE'; A = 'ALUMINUM'
        for n in sorted(k.on_body): k.node(n, B)
        prof = [(1.60, 2.12), (1.78, 2.33), (1.93, 2.36), (2.90, 2.36), (4.05, 2.24), (4.33, 2.11), (4.45, 1.93)]
        out = k.shell(prof, [(1.93*u, 4.45+.12*(1-u**2.4)) for u in (1, .94, .85, .7, .5, .25, 0)], 'PM_SIDE', True)
        rect = [(1.95, 1.78), (1.95, 4.24), (-1.95, 4.24), (-1.95, 1.78)]; c = (0, 3.0); k.interior(2.0, 1.7, (D.tower_f, D.tower_r))
        # front face, chin and rear face
        k.ring(W, out, rect, y(0), y(-.03), c, 'front'); k.ring('RUBBER', rect, rect, y(-.03), y(.30), c, 'in')
        k.prism(B, W, [(y(-.02), 1.66), (y(-.02), 1.33), (y(.25), 1.28), (y(2.7), 1.34), (y(3.3), 1.62)], -2.08, 2.08, bevel=.03)
        k.ring(W, out, rect, y(L), y(L+.03), c, 'rear'); k.ring('RUBBER', rect, rect, y(L+.03), y(L-.10), c, 'in')
        k.end_wall(out, rect, .30, c, 1); k.end_wall(out, rect, L-.10, c, -1)
        k.box(B, W, (0, y(L), 2.96), (1.24, .07, 2.20), .012); k.box(B, W, (0, y(L), 4.15), (3.9, .07, .18), .01); k.box(B, A, (0, y(L), 1.82), (3.9, .09, .08), .01)
        rear = {}; front = {}
        for sd, nm in ((-1, 'L'), (1, 'R')):
            rear.update(k.bifold('DOOR_R'+nm, 1.93, .64, 1.86, 4.06, L, -1, W, [], sd))
            k.box(B, W, (sd*.718, y(.125), 2.96), (.076, .07, 2.24), .006); k.box(B, W, (sd*.622, y(L-.02), 2.96), (.03, .06, 2.24), .004)      # posts between the doors and the cab, and beside the rear panel
            k.decal(f'DOOR_R{nm}_A', (sd*1.62, y(L)-.004, 2.55), X, .46, .23, 'CAUTION')
            front.update(k.bifold('DOOR_F'+nm, 1.93, .76, 1.86, 4.04, .10, 1, W, [(.17, .83, 2.15, 2.86), (.17, .83, 2.92, 3.86)], sd))
        k.anim('IADML_DOOR_REAR', rear); k.anim('IADML_DOOR_FRONT', front)
        k.decal(B, (0, y(L+.039), 3.10), X, .48, .48, 'PM_NUM'); k.decal(B, (0, y(L+.039), 3.66), X, 1.20, .60, 'PM_CODE')
        k.box(B, W, (0, y(.10), 4.14), (3.9, .07, .20), .01); k.box(B, A, (0, y(.10), 1.82), (3.9, .09, .08), .01)
        k.canopy(); k.cab(-1.26, .85, .70, 2.02, 4.02, (2.86, 3.80), W, .10, (-1.04, -.10))
        k.decal(B, (0, y(-1.264), 2.47), X*-1, .50, .50, 'PM_NUM')
        for sd in (-1, 1):                                            # small number and code at both ends of each side, large code near the rear
            for s, z, w, h, cell in ((1.22, 2.18, .32, .32, 'PM_NUM'), (L-.46, 2.15, .24, .24, 'PM_NUM'), (L-.46, 3.43, .66, .33, 'PM_CODE')):
                sl = (k.hw(z-.2)-k.hw(z+.2))/.4; k.decal(B, (sd*(k.hw(z)+.010), y(s), z), (0, sd, 0), w, h, cell, up=(-sd*sl, 0, 1))
        for sd in (-1, 1): k.decal(B, (sd*.704, y(-.52), 2.49), (0, sd, 0), .24, .32, 'WARN')
        k.towers(); k.lights(); k.chassis(); k.axles()

    def canopy(k):
        """Pleated bellows that reach out around the cab, with a padded frame at the tip."""
        yt = k.y(-.03); k.node('BELLOWS', 'BODY', (0, yt, 3.0)); k.node('CANOPY_TIP', 'BODY', (0, yt, 3.0)); reach = 2.1; n = 28; base = .20

        def rr(hx, hz, r, seg=3):
            o = []
            for cx, cz, a0 in ((hx-r, hz-r, 0), (-hx+r, hz-r, 90), (-hx+r, -hz+r, 180), (hx-r, -hz+r, 270)):
                o += [(cx+r*math.cos(math.radians(a0+90*i/seg)), 3.0+cz+r*math.sin(math.radians(a0+90*i/seg))) for i in range(seg+1)]
            return o
        V = []
        for i in range(n+1):
            d = .13 if i % 2 else 0; V += [(x, yt+reach*i/n, z) for x, z in rr(2.20-d, 1.40-d, .16)]
        m = len(V)//(n+1); F = [(i*m+j, i*m+(j+1) % m, (i+1)*m+(j+1) % m, (i+1)*m+j) for i in range(n) for j in range(m)]
        k.add('BELLOWS', 'CANOPY', V, F, angle=20, flip=True); k.add('BELLOWS', 'CANOPY', [(x*.985, a, 3+(z-3)*.98) for x, a, z in V], F, lod=1, angle=20)
        k.anim('IADML_CANOPY', {'BELLOWS': lambda t: (O, I, Vector((1, base+(1-base)*t, 1))), 'CANOPY_TIP': lambda t: (Vector((0, reach*(base+(1-base)*t), 0)), I, ONE)})
        for c, d in (((0, 4.38), (4.52, .22)), ((0, 1.62), (4.52, .16)), ((2.175, 2.985), (.17, 2.57)), ((-2.175, 2.985), (.17, 2.57))):
            k.box('CANOPY_TIP', 'CANOPY', (c[0], yt+.05, c[1]), (d[0], .11, d[1]), .045, seg=2)

    def towers(k):
        D = k.D; zt = D.tower_top; W = 'PAINT_WHITE'; B = 'BODY'; C = 'CHASSIS'
        for s in (D.tower_f, D.tower_r):
            y = k.y(s); b = [(.42, .86), (-.42, .86), (-.42, -.86), (.42, -.86)]; t = [(.29, .57), (-.29, .57), (-.29, -.57), (.29, -.57)]
            k.add(B, W, [(x, y+v, 4.52) for x, v in b]+[(x, y+v, zt) for x, v in t], [(4, 5, 6, 7)]+[(i, (i+1) % 4, 4+(i+1) % 4, 4+i) for i in range(4)], bevel=.09, seg=3)
            k.box(B, W, (0, y, 4.56), (1.0, 1.9, .05), .015, lod=1)
            for sd in (-1, 1):
                for dy in (-.45, .45): k.box(B, 'BLACK', (sd*.40, y+dy, 4.98), (.03, .16, .05), .006, lod=1)
            k.box(B, 'LINING', (0, y, (D.floor+4.25)/2), (.62, .62, 4.25-D.floor), .03, lod=1)
            k.cyl(C, 'ALUMINUM', (0, y, .75), (0, y, 6.85), .16, 24); k.cyl(C, C, (0, y, .70), (0, y, 1.45), .27, 24, bevel=.02)
        y = k.y(D.tower_r); slope = .13/(zt-4.52)
        for sd in (-1, 1): k.decal(B, (sd*(.42-slope*(6.2-4.52)+.008), y, 6.2), (0, sd, 0), 1.16, .58, 'PM_CODE', up=(-sd*slope, 0, 1))

    def lights(k):
        L = k.D.L; y = k.y; B = 'BODY'; k.heads = [(sd*1.54, y(-.10), 1.43) for sd in (-1, 1)]
        for sd, nm in ((-1, 'L'), (1, 'R')):
            for i, (nd, mt) in enumerate((('LT_TURN_'+nm, 'L_AMBER'), ('LT_HEAD', 'L_WHITE'), ('LT_HEAD', 'L_WHITE'))): k.lamp(nd, mt, (sd*(1.90-i*.24), y(-.04), 1.43), Y, .085, 'BLACK')
            k.lamp('LT_BRAKE', 'L_RED', (sd*1.98, y(L+.04), 1.70), -Y, .075, 'BLACK'); k.lamp('LT_TURN_'+nm, 'L_AMBER', (sd*1.80, y(L+.04), 1.70), -Y, .075, 'BLACK')
            for s, z, m in ((.60, 4.12, 'L_AMBER'), (.60, 1.98, 'L_AMBER'), (L-.25, 4.12, 'L_RED'), (L-.25, 1.98, 'L_RED')): k.box('LT_MARKER', m, (sd*(k.hw(z)+.012), y(s), z), (.035, .13, .05), .012, lod=1, seg=2)
            k.beacon(sd*1.45, .55 if sd > 0 else L-.6, 4.50); k.mirror(sd, .25, 3.05, 2.36, .55)
            # rear air conditioning units and mud flaps hang from the body
            k.box(B, 'CHASSIS', (sd*1.55, y(L-2.05), 1.27), (.95, 2.1, .62), .02)
            for i in range(2):
                c = (sd*2.03, y(L-2.55+i), 1.27); k.lathe(B, 'BLACK', c, (sd, 0, 0), [(0, .24), (.02, .24), (.02, .20), (.001, .19), (.001, .001)], 20, 1)
                k.box(B, 'ALUMINUM', (sd*2.045, c[1], 1.27), (.02, .38, .03), .004, lod=1); k.box(B, 'ALUMINUM', (sd*2.045, c[1], 1.27), (.02, .03, .38), .004, lod=1)
            k.box(B, 'RUBBER', (sd*1.95, y(k.D.axle_r+.98), 1.12), (.52, .025, .95), .006, lod=1)

    def chassis(k):
        y = k.y; C = 'CHASSIS'; A = 'ALUMINUM'
        for sd in (-1, 1):
            k.box(C, C, (sd*.52, y(7.3), .98), (.16, 9.2, .30), .012); k.box(C, C, (sd*1.62, y(6.15), .83), (.72, 1.75, .72), .02); k.box(C, C, (sd*1.60, y(8.25), .80), (.80, 1.75, .92), .02)
            for i in range(4): k.box(C, C, (sd*2.01, y(7.6+i*.43), .80), (.02, .38, .80), .008, lod=1); k.box(C, A, (sd*2.03, y(7.72+i*.43), .84), (.02, .03, .10), .004, lod=1)
            for s in (6.15, 8.25): k.box(C, C, (sd*1.05, y(s), 1.05), (1.0, .14, .14), .01, lod=1)
            k.box(C, A, (sd*1.99, y(6.15), .50), (.05, 1.75, .035), .006, lod=1)
            k.pipe(C, A, [(sd*.80, y(3.5), 1.20), (sd*.92, y(5.0), 1.24), (sd*.92, y(9.4), 1.24), (sd*.80, y(10.6), 1.15)], .035)
            k.pipe(C, 'RUBBER', [(sd*.70, y(3.9), 1.05), (sd*.80, y(5.3), 1.12), (sd*.74, y(7.2), 1.18), (sd*.78, y(9.9), 1.10)], .024)
        for s in (2.9, 4.9, 6.9, 9.0, 11.6): k.box(C, C, (0, y(s), .98), (1.2, .18, .24), .012)
        k.cyl(C, A, (0, y(5.0), .95), (0, y(9.6), .85), .07, 16, lod=1); k.box(C, C, (0, y(7.3), 1.05), (.75, 1.5, .55), .04)
        k.lathe(C, 'RUBBER', (.3, y(8.55), 1.36), X, [(-.3, .001), (-.3, .13), (.3, .13), (.3, .001)], 18, 1)
