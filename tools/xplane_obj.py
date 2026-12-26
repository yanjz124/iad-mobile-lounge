"""blender -b --factory-startup -P xplane_obj.py -- PM|ML out_dir     Writes the vehicle as X-Plane OBJ8 files, one for each texture.
X-Plane axes: x right, y up, z back. The origin is the center of gravity, as in the MSFS version."""
import sys, os, math, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bpy                                                                 # first: as a Python package it makes mathutils available
import numpy as np, lounge
from mathutils import Vector
from xplane_tables import FLAT, CELLS, BUTTONS, GLASS_MATS, LAMP

A = sys.argv[sys.argv.index('--')+1:]; which, out = A[0], A[1]; k = lounge.build(which); M = lounge.MATS; acf = 'IAD_PlaneMate' if which == 'PM' else 'IAD_MobileLounge'
os.makedirs(out+'/objects', exist_ok=True); drop = k.D.cg
cv = lambda v: (v[0], v[2], -v[1])
f = lambda *a: ' '.join(f'{x:.5f}'.rstrip('0').rstrip('.') if abs(x) > 5e-6 else '0' for x in a)
REF = lambda a: 'iadml/anim/'+a[6:].lower()
moves = {}                                                              # node -> (animation, function)
for a, t in k.anims.items():
    for n, fn in t.items(): moves[n] = (a, fn)


def arrays(me, mat):
    me.calc_loop_triangles(); nl = len(me.loops); g = lambda src, at, n, ty=np.float32: (lambda b: (src.foreach_get(at, b), b)[1])(np.empty(n, ty))
    vi = g(me.loops, 'vertex_index', nl, np.int32); co = g(me.vertices, 'co', len(me.vertices)*3).reshape(-1, 3); no = g(me.corner_normals, 'vector', nl*3).reshape(-1, 3)
    uv = g(me.uv_layers[0].data, 'uv', nl*2).reshape(-1, 2); lt = g(me.loop_triangles, 'loops', len(me.loop_triangles)*3, np.int32)
    if mat in CELLS: uv = np.tile(np.array(CELLS[mat], np.float32), (nl, 1))
    return co[vi][lt], no[lt], uv[lt]


def texture_of(m): return 'GLASS' if m in GLASS_MATS else 'FLAT' if m in FLAT else m


groups = {}                                                             # (inside, texture) -> node -> [arrays]
for n, m, me, l in k.parts:
    if l < 1: continue
    P, N, U = arrays(me, m); parts = [(n, P, N, U)]
    if n == 'BELLOWS':                                                  # X-Plane cannot scale a part: cut the bellows into pleats that slide together
        y0 = k.nodes[n][1].y; w = 2.1/14; s = np.clip(((P[:, 1].reshape(-1, 3).mean(1)-y0)/w).astype(int), 0, 13); parts = []
        for i in range(14):
            q = np.repeat(s == i, 3); nn = f'BELLOWS_{i}'
            if nn not in k.nodes: k.node(nn, 'BODY', (0, y0, 3.0)); moves[nn] = ('IADML_CANOPY', lambda t, i=i: (Vector((0, i*w*(-.8+.8*t), 0)), lounge.I, lounge.ONE))
            parts.append((nn, P[q], N[q], U[q]))
    for q in parts: groups.setdefault((lounge.INT(n), texture_of(m)), {}).setdefault(q[0], []).append(q[1:])

kids = {}
for n in k.order: kids.setdefault(k.nodes[n][0], []).append(n)


def keys(fn, n=24):
    """Samples a motion and keeps only the key frames that a straight line would miss."""
    ts = [i/n for i in range(n+1)]; v = [fn(t) for t in ts]; d = np.array([cv(x[0]) for x in v]); ax = None; an = []
    for x in v:
        q = x[1]; s = math.sqrt(q.x*q.x+q.y*q.y+q.z*q.z)
        if s > 1e-6 and ax is None: ax = Vector((q.x, q.y, q.z))/s
        an.append(0 if ax is None else math.degrees(2*math.atan2(Vector((q.x, q.y, q.z)).dot(ax), q.w)))
    for i in range(1, len(an)):
        while an[i]-an[i-1] > 180: an[i] -= 360
        while an[i]-an[i-1] < -180: an[i] += 360
    def thin(a, tol):
        keep = [0]; i = 0
        while i < n:
            j = n
            while j > i+1 and any(np.abs(a[i]+(a[j]-a[i])*(m-i)/(j-i)-a[m]).max() > tol for m in range(i+1, j)): j -= 1
            keep.append(j); i = j
        return keep
    an = np.array(an)[:, None]; return ts, d, ax, an[:, 0], thin(d, .002), thin(an, .15)


class Obj:
    def __init__(o, path, head): o.path = path; o.head = head; o.V = []; o.I = []; o.nv = 0; o.cmd = []; o.tris = 0

    def geometry(o, arrs, org):
        P, N, U = (np.concatenate(x) for x in zip(*arrs)); org = np.array(org)
        r = np.concatenate([P-org, N, U], 1)[:, [0, 2, 1, 3, 5, 4, 6, 7]]; r[:, [2, 5]] *= -1; r = np.round(r, 5).astype(np.float32)+0.
        q, inv = np.unique(r, axis=0, return_inverse=True); ix = inv.reshape(-1, 3)[:, ::-1].reshape(-1)+o.nv; o.V.append(q); o.nv += len(q)      # clockwise faces the viewer
        o.cmd.append(f'TRIS {sum(map(len, o.I))} {len(ix)}'); o.I.append(ix); o.tris += len(ix)//3

    def write(o):
        ix = np.concatenate(o.I) if o.I else np.zeros(0, int); s = ['I', '800', 'OBJ', '']+o.head+[f'POINT_COUNTS {o.nv} 0 0 {len(ix)}', '']
        s += ['VT '+f(*r) for v in o.V for r in v]
        n = len(ix)//10*10; s += ['IDX10 '+' '.join(map(str, ix[i:i+10])) for i in range(0, n, 10)]+[f'IDX {i}' for i in ix[n:]]
        open(o.path, 'w', newline='\n').write('\n'.join(s+['']+o.cmd)+'\n'); print(os.path.basename(o.path), o.tris, 'tris')


def walk(o, geo, deco):
    """Writes the node tree. Only nodes with content below them are opened."""
    has = {}
    def needed(n): has[n] = any([needed(c) for c in kids.get(n, [])]) | (n in geo); return has[n]
    for r in kids[None]: needed(r)

    def go(n, org):
        if not has[n]: return
        at = k.nodes[n][1]; mv = moves.get(n)
        if mv:
            ts, d, ax, an, kd, ka = keys(mv[1]); ref = REF(mv[0]); o.cmd.append('ANIM_begin'); p = cv(at-org)
            if np.abs(d).max() < 1e-5:
                if max(map(abs, p)) > 1e-6: o.cmd.append(f'ANIM_trans {f(*p)} {f(*p)} 0 0 none')
            else: o.cmd += [f'ANIM_trans_begin {ref}']+[f'ANIM_trans_key {ts[i]*100:g} {f(*(np.array(p)+d[i]))}' for i in kd]+['ANIM_trans_end']
            if ax is not None: o.cmd += [f'ANIM_rotate_begin {f(*cv(ax))} {ref}']+[f'ANIM_rotate_key {ts[i]*100:g} {f(an[i])}' for i in ka]+['ANIM_rotate_end']
            org = at
        if n in geo: deco(n, lambda: o.geometry(geo[n], org) if not isinstance(geo[n], str) else o.cmd.extend(light(geo[n], at-org)))
        for c in kids.get(n, []): go(c, org)
        if mv: o.cmd.append('ANIM_end')
    for c in kids[None]: go(c, Vector((0, 0, drop)))


def light(kind, p):
    x = f(*cv(p)); T = lambda nm, rgb, i, power, d, w: f'LIGHT_PARAM airplane_generic_{nm} {x} {rgb} {i} {power} {d} {w}'
    if kind == 'head': return [T('bb', '1 .93 .82', LAMP['LT_HEAD'], '20000cd', '0 -.05 -1', .4), T('pm', '1 .93 .82', LAMP['LT_HEAD'], '60000cd', '0 -.07 -.9975', .86)]
    if kind == 'beacon': return [T('bb', '1 .42 .05', LAMP['LT_BEACON'], '3000cd', '0 0 0', 1), T('pm', '1 .42 .05', LAMP['LT_BEACON'], '25cd', '0 0 0', 1)]
    return [T('pm', '1 .94 .84', LAMP['LT_CABIN'], '110cd', '0 0 0', 1)]


def deco_lamps(o):
    def d(n, draw):
        lit = LAMP.get('LT_CABIN' if n == 'LT_CABIN' else n)
        if lit is None: draw(); return
        o.cmd.append(f'ATTR_light_level 0 1 iadml/light/{n[3:].lower()} {dict(LT_HEAD=30000, LT_CABIN=900, LT_MARKER=700, LT_MARKER_C=700, LT_FLOOD=900).get(n, 5000)}'); draw(); o.cmd.append('ATTR_light_level_reset')
    return d


def deco_console(o):
    def d(n, draw):
        if n.startswith('BTN_'):
            i = int(n.split('_')[1]); tip, cmd = BUTTONS[i]
            if which == 'ML' and i == 5: o.cmd.append('ATTR_light_level 0 1 iadml/lamp/5 260'); draw(); o.cmd.append('ATTR_light_level 0 1 iadml/light/panel 60'); return     # no canopy on this one, so its light stays off
            o.cmd += [f'ATTR_light_level 0 1 iadml/lamp/{i} 260', f'ATTR_manip_command button {cmd} {tip}']; draw(); o.cmd += ['ATTR_manip_none', 'ATTR_light_level 0 1 iadml/light/panel 60']
        else: draw()
    return d


files = []; prefix = which+'_'
for (inside, tex), geo in sorted(groups.items()):
    glass = tex == 'GLASS'; cock = tex == 'CONSOLE'; up = 'objects/' if cock else ''
    head = [f'TEXTURE {up}{tex}.png']+([f'TEXTURE_LIT {up}{tex}_LIT.png'] if tex in ('FLAT', 'CONSOLE') else [])+([] if tex == 'DECALS' else [f'TEXTURE_NORMAL {up}{tex}_NRM.png', 'NORMAL_METALNESS'])
    head += ['GLOBAL_specular 1.0']+(['BLEND_GLASS'] if glass else [])+(['GLOBAL_cockpit_lit'] if inside else [])
    name = f'{acf}_cockpit.obj' if cock else f'{prefix}{"in_" if inside else ""}{tex}.obj'; o = Obj(f'{out}/{name}' if cock else f'{out}/objects/{name}', head)
    if cock: o.cmd.append('ATTR_light_level 0 1 iadml/light/panel 60')
    walk(o, geo, deco_console(o) if cock else deco_lamps(o) if tex == 'FLAT' else (lambda n, draw: draw())); o.write(); files.append((name, inside, tex))

# light sources, on the node that carries them
o = Obj(f'{out}/objects/{prefix}LIGHTS.obj', ['TEXTURE']); geo = {n: 'head' if 'HEAD' in n else 'beacon' for n in k.order if n.startswith(('LGT_HEAD', 'LGT_BEACON'))}
for i, u in enumerate((.42, .25, .08, -.08, -.25, -.42)): n = k.node(f'LGT_CAB_{i}', 'BODY', (0, k.D.L*u, 4.80 if which == 'ML' else 3.95)); kids.setdefault('BODY', []).append(n); geo[n] = 'cabin'
walk(o, geo, lambda n, draw: draw()); o.write(); files.append((f'{prefix}LIGHTS.obj', False, 'LIGHTS'))
D = k.D; json.dump(dict(acf=acf, files=files, cg=D.cg, L=D.L, HW=D.HW, axle_f=D.L/2-D.axle_f, axle_r=D.L/2-D.axle_r, track=D.track, tire=D.tire_r, tire_w=D.tire_w, empty=D.empty_lb, gross=D.gross_lb, eye=[k.eye.x, k.eye.z-D.cg, -k.eye.y]), open(f'{out}/info.json', 'w'), indent=1)
