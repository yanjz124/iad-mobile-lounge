"""blender -b --factory-startup -P check_leaks.py -- PM|ML : looks around from the passenger area with the doors closed and stops if the outside shows anywhere but through glass.
The simulators draw only the front of a surface, so a wall with no inside face is a hole."""
import bpy                                                                 # first: as a Python package it makes mathutils available
import sys, os, math, collections
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lounge
which = sys.argv[sys.argv.index('--')+1]; k = lounge.build(which); D = k.D; L = D.L; V = []; F = []; M = []; N = []
W = k.pose({a: 0 for a in k.anims} | dict(IADML_STEER_F=.5, IADML_STEER_R=.5, IADML_STEERWHEEL=.5))
for n, m, me, _ in k.parts:
    T = W[n] @ Matrix.Translation(-k.nodes[n][1]); b = len(V); V += [T @ v.co for v in me.vertices]; me.calc_loop_triangles()
    for t in me.loop_triangles: F.append([b+i for i in t.vertices]); M.append(m); N.append(n)
tree = BVHTree.FromPolygons(V, F, epsilon=0); GLASS = ('GLASS', 'CABGLASS'); G = math.pi*(3-5**.5); n = 12000; bad = collections.Counter(); at = {}; total = 0
nrm = [(V[b]-V[a]).cross(V[c]-V[a]) for a, b, c in F]
dirs = [Vector((math.cos(G*i)*r, math.sin(G*i)*r, z)) for i in range(n) for z in [1-2*(i+.5)/n] for r in [math.sqrt(1-z*z)]]


def look(o, d):
    """None if the view is fine, or the first surface seen from behind with nothing close behind it."""
    p = o; back = None; gone = 0
    for _ in range(40):
        h, _n, i, dist = tree.ray_cast(p, d)
        if h is None: return back or (o+d*min((L/2-.12-math.copysign(1, d.y)*o.y)/max(abs(d.y), 1e-9), (D.HW-math.copysign(1, d.x)*o.x)/max(abs(d.x), 1e-9), 9), 'nothing', '')
        gone += dist; p = h+d*1e-4
        if M[i] in GLASS and back is None: return None
        if nrm[i].length < 1e-10: continue
        if nrm[i].dot(d) < 0: return None if back is None or (h-back[0]).length < .06 else back
        if back is None: back = (h, N[i], M[i])
    return back


for x in (-1.5, -.7, .7, 1.5):
    for s in (1.4, 2.6, L/2, L-2.6, L-1.2):
        for h in (1.2, 1.7):
            o = Vector((x, L/2-s, D.floor+h))
            for d in dirs:
                total += 1; r = look(o, d)
                if r: c, nd, m = r; q = (nd, m, *((round(abs(c.x), 2), 'front' if c.y > 0 else 'rear') if abs(c.y) > L/2-1 else (round(abs(c.x), 2), 'middle'))); bad[q] += 1; at.setdefault(q, (tuple(round(a, 3) for a in c), tuple(round(a, 2) for a in o)))
for q, c in bad.most_common(40): print(c, q, 'first at x y z', at[q][0], 'seen from', at[q][1])
b = sum(bad.values()); print(f'{which}: {b} of {total} views reach the outside ({100*b/total:.3f} %)')
if b > total*float(os.environ.get('LEAKS', 1e-4)): sys.exit(1)
