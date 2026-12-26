"""Passenger area of both lounge types, after photos of the real cabins: red carpet, black benches along the walls, poles and rails with hanging loops.
Sources: Wikimedia Commons "Dulles International Airport mobile lounge 0014" (Plane-Mate) and the DCist article of 2023-06-21 (Mobile Lounge)."""
import math
from mathutils import Vector

FONT = {c: r.split() for c, r in dict(A='01110 10001 10001 11111 10001 10001 10001', D='11110 10001 10001 10001 10001 10001 11110', E='11111 10000 10000 11110 10000 10000 11111', G='01110 10001 10000 10111 10001 10001 01110',
        H='10001 10001 10001 11111 10001 10001 10001', I='111 010 010 010 010 010 111', L='10000 10000 10000 10000 10000 10000 11111', N='10001 11001 10101 10101 10011 10001 10001', O='01110 10001 10001 10001 10001 10001 01110',
        P='11110 10001 10001 11110 10000 10000 10000', R='11110 10001 10001 11110 10100 10010 10001', S='01111 10000 10000 01110 00001 00001 11110', T='11111 00100 00100 00100 00100 00100 00100', U='10001 10001 10001 10001 10001 10001 01110',
        W='10001 10001 10001 10101 10101 11011 10001').items()}


class Cabin:
    def bench(k, sd, s0, s1, wall, ends=(True, True)):
        """Row of black cushions against a wall. Each cushion is pulled in at its seams."""
        fl = k.D.floor; n = max(1, round((s1-s0)/.56)); w = (s1-s0)/n; T = ((0, 1), (.035, .55), (.11, .14), (.30, 0), (.70, 0), (.89, .14), (.965, .55), (1, 1))
        seat = [(.13, .385), (.30, .375), (.50, .372), (.575, .385), (.603, .415), (.600, .452), (.565, .478), (.48, .487), (.34, .478), (.13, .462)]
        back = [(.02, .50), (.13, .47), (.185, .52), (.190, .60), (.160, .665), (.172, .73), (.170, .81), (.140, .875), (.09, .905), (.03, .90), (.00, .86)]
        for prof in (seat, back):
            c = (sum(p[0] for p in prof)/len(prof), sum(p[1] for p in prof)/len(prof))
            for i in range(n):
                L = []
                for t, q in T:
                    y = k.y(s0+w*(i+t)); L.append([(sd*(wall-(c[0]+(d-c[0])*(1-.10*q))), y, fl+c[1]+(z-c[1])*(1-(.16 if prof is seat else .05)*q)) for d, z in prof])
                k.loft('BODY', 'SEAT', L, 1, 60, cap=i in (0, n-1))
        y0, y1 = k.y(s0), k.y(s1); ym = (y0+y1)/2; B = 'BODY'
        k.box(B, 'BLACK', (sd*(wall-.32), ym, fl+.355), (.46, s1-s0-.04, .035), .006, lod=1)                                      # pan and legs
        for i in range(max(2, round((s1-s0)/1.12)+1)):
            m = max(2, round((s1-s0)/1.12)+1); y = k.y(s0+.10+(s1-s0-.20)*i/(m-1)); k.box(B, 'BLACK', (sd*(wall-.27), y, fl+.18), (.30, .045, .34), .008, lod=1); k.box(B, 'ALUMINUM', (sd*(wall-.27), y, fl+.012), (.34, .09, .02), .004, lod=1)
        for e, s in zip(ends, (s0-.035, s1+.035)):                                                                                # end screen with a metal rail around it
            if not e: continue
            y = k.y(s); k.box(B, 'BLACK', (sd*(wall-.29), y, fl+.50), (.58, .024, .84), .006, lod=1)
            k.sweep(B, 'ALUMINUM', k.bend([(sd*(wall-.01), y, fl+.945), (sd*(wall-.60), y, fl+.945), (sd*(wall-.60), y, fl+.02)], .09), .019, 8)

    def pole(k, x, y, top, rail=None):
        fl = k.D.floor; k.cyl('BODY', 'ALUMINUM', (x, y, fl), (x, y, top), .0175, 14, lod=1, caps=False)
        for z, d in ((fl, 1), (top, -1)): k.lathe('BODY', 'ALUMINUM', (x, y, z), (0, 0, d), [(0, .052), (.008, .050), (.014, .036), (.045, .022), (.05, .017)], 16, 1, 50)
        if rail: k.box('BODY', 'ALUMINUM', (x, y, rail), (.052, .060, .052), .012, lod=1, seg=2)              # clamp where the pole meets the rail

    def rail(k, x, s0, s1, z, top, loops=.46):
        """Overhead rail with metal hand loops."""
        A = 'ALUMINUM'; B = 'BODY'; k.cyl(B, A, (x, k.y(s0), z), (x, k.y(s1), z), .0165, 12, lod=1); n = int((s1-s0)/loops); m = max(2, round((s1-s0)/1.5)+1)
        for i in range(m): y = k.y(s0+.06+(s1-s0-.12)*i/(m-1)); k.cyl(B, A, (x, y, z), (x, y, top), .010, 8, lod=1, caps=False); k.lathe(B, A, (x, y, top), (0, 0, -1), [(0, .034), (.008, .032), (.012, .011)], 12, 1)
        for i in range(n):
            y = k.y(s0+(s1-s0)*(i+.5)/n); g = -1 if x < 0 else 1; k.cyl(B, 'BLACK', (x, y-.022, z), (x, y+.022, z), .024, 10, lod=1)
            p = [(q.y, q.x) for q in k.bend([Vector((-.014, 0, 0)), Vector((-.062, .075, 0)), Vector((-.062, .150, 0)), Vector((.062, .150, 0)), Vector((.062, .075, 0)), Vector((.014, 0, 0))], .034, 3)]             # stiff loops in pairs, one leaning to each side of the rail
            for h in (-1, 1): k.sweep(B, A, [(x-h*(.016+a*.42), y+b, z-.010-a*.90) for a, b in p], .0062, 6)

    def ceiling(k, s0, s1, z, half, lamps, gap=()):
        """Panels with narrow joints, lamps let into them. lamps = (center x, half width)."""
        D = k.D; B = 'BODY'; k.box(B, 'BLACK', (0, k.y((s0+s1)/2), z+.055), (half*2-.02, s1-s0, .03), 0, lod=1); n = round((s1-s0)/1.18); w = (s1-s0)/n
        cuts = [-half]+[q for x, h in sorted(lamps) for q in (x-h, x+h)]+[half]
        for i in range(n):
            y = k.y(s0+w*(i+.5))
            for a, b in zip(cuts, cuts[1:]):
                lit = any(abs((a+b)/2-x) < .01 for x, h in lamps); off = any(g0 < s0+w*(i+.5) < g1 for g0, g1 in gap)
                if not lit or off: k.box(B, 'LINING', ((a+b)/2, y, z+.02), (b-a-.007, w-.007, .04), .004, lod=1); continue
                k.box('LT_CABIN', 'L_CABIN', ((a+b)/2, y, z+.026), (b-a-.05, w-.07, .02), .006, lod=1)
                for c, d in (((a+.016, y), (.026, w-.012)), ((b-.016, y), (.026, w-.012)), (((a+b)/2, y+w/2-.022), (b-a-.012, .030)), (((a+b)/2, y-w/2+.022), (b-a-.012, .030))): k.box(B, 'CREAM', (c[0], c[1], z+.012), (d[0], d[1], .036), .005, lod=1)
        for i in range(1, n, 3):                                                                                                       # air outlets
            for sd in (-1, 1):
                x = sd*(half+max([abs(a)+h for a, h in lamps]))/2; y = k.y(s0+w*(i+.5)); k.box(B, 'CREAM', (x, y, z-.004), (.34, .13, .012), .004, lod=1)
                for j in range(5): k.box(B, 'BLACK', (x, y-.042+j*.021, z-.0105), (.30, .008, .002), 0, lod=1)

    def led_sign(k, y, e, z, text):
        """Sign above the door to the cab. Its letters are lit together with the cabin lights. e = direction that the wall faces."""
        n = sum(len(FONT[c][0])+1 if c != ' ' else 3 for c in text); p = 1.02/n; k.box('BODY', 'BLACK', (0, y+e*.03, z), (1.12, .06, .115), .008, lod=1); x = -.51; V = []; F = []
        for c in text:
            if c == ' ': x += 3*p; continue
            for r, row in enumerate(FONT[c]):
                for q, b in enumerate(row):
                    if b == '1':
                        u = x+(q+.5)*p; v = z+(3-r)*p*1.25; h = p*.40; i = len(V); s = -e; V += [(s*(u-h), y+e*.0615, v-h), (s*(u+h), y+e*.0615, v-h), (s*(u+h), y+e*.0615, v+h), (s*(u-h), y+e*.0615, v+h)]; F.append((i, i+1, i+2, i+3))
            x += (len(FONT[c][0])+1)*p
        k.add('LT_CABIN', 'L_SIGN', V, F, lod=1)

    def no_smoking(k, c, n, up=Vector((0, 0, 1)), r=.055):
        """The usual pictogram: seen above the windows in the photo."""
        c = Vector(c); n = Vector(n); t = up.cross(n).normalized(); k.lathe('BODY', 'WHITE', c, n, [(0, r*1.12), (.002, r*1.1), (.0025, .001)], 24, 1); k.lathe('BODY', 'SAFETY_RED', c, n, [(.0028, r), (.0042, r*.98), (.0042, r*.80), (.0028, r*.78)], 28, 1)
        def bar(a, b, w, m, h):
            a = Vector(a); b = Vector(b); d = (b-a).normalized(); q = Vector((-d.y, d.x))*w/2; P = lambda v: c+t*v.x*r+up*v.y*r+n*h; k.add('BODY', m, [P(a-q), P(b-q), P(b+q), P(a+q)], [(0, 1, 2, 3)], lod=1)
        bar(Vector((-.55, -.12)), Vector((.36, -.12)), .20, 'BLACK', .003); bar(Vector((.40, -.12)), Vector((.55, -.12)), .20, 'SAFETY_RED', .003); bar(Vector((-.60, .60)), Vector((.60, -.60)), .19, 'SAFETY_RED', .0044)

    def cab_door(k, y, e, z1):
        """Door between the passengers and the driver, seen from the cabin: window above, louvers below. e = direction that it faces."""
        fl = k.D.floor; B = 'BODY'; f = y+e*.028
        for x in (-.40, .40): k.box(B, 'ALUMINUM', (x, f, (fl+z1-.24)/2), (.035, .022, z1-.24-fl), .005, lod=1)
        k.box(B, 'ALUMINUM', (0, f, z1-.24), (.835, .022, .035), .005, lod=1); k.box(B, 'BLACK', (0, f+e*.004, fl+.40), (.46, .012, .30), .004, lod=1)
        for i in range(9): k.box(B, 'CREAM', (0, f+e*.014, fl+.275+i*.031), (.43, .012, .017), .003, lod=1)
        k.cyl(B, 'ALUMINUM', (.33, f, fl+1.02), (.33, f+e*.05, fl+1.02), .012, 12, lod=1); k.cyl(B, 'ALUMINUM', (.33, f+e*.05, fl+1.02), (.22, f+e*.05, fl+1.02), .010, 10, lod=1); k.box(B, 'ALUMINUM', (.33, f+e*.004, fl+1.02), (.05, .012, .17), .004, lod=1)

    def column(k, s, top, hx=.37, hy=.70):
        """Housing around a lift mast: gray fabric panels in a black frame, held by round latches."""
        fl = k.D.floor; y = k.y(s); B = 'BODY'; k.box(B, 'FABRIC', (0, y, (fl+top)/2), (hx*2, hy*2, top-fl), .03, lod=1, seg=2); k.box(B, 'BLACK', (0, y, fl+.05), (hx*2+.012, hy*2+.012, .10), .006, lod=1)
        for sd in (-1, 1):
            x = sd*(hx+.004); z0, z1 = fl+.36, top-.16
            for a, b in (((y, z0), (hy*2-.24, .022)), ((y, z1), (hy*2-.24, .022)), ((y-hy+.12, (z0+z1)/2), (.022, z1-z0+.022)), ((y+hy-.12, (z0+z1)/2), (.022, z1-z0+.022))): k.box(B, 'RUBBER', (x, a[0], a[1]), (.014, b[0], b[1]), .004, lod=1)
            for dy in (-.48, .48):
                for z in (z0+.16, z1-.16): k.lathe(B, 'ALUMINUM', (sd*(hx-.001), y+dy, z), (sd, 0, 0), [(0, .030), (.006, .029), (.009, .022), (.006, .018), (.010, .008), (.011, .001)], 18, 1, 50)
