"""blender -b --factory-startup -P blend_build.py -- PM|ML gltf_dir|- [render_dir shot,shot|all]"""
import sys, os, math, json, bpy
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
A = sys.argv[sys.argv.index('--')+1:]; which, out = A[0], A[1]; ren = A[2] if len(A) > 2 else None; shots = A[3].split(',') if len(A) > 3 and A[3] != 'all' else None
import lounge, msfs_gltf
from mathutils import Vector, Matrix
if os.environ.get('TRACE'): import faulthandler; faulthandler.dump_traceback_later(int(os.environ['TRACE']), exit=True)
import time; t0 = time.time(); k = lounge.build(which); print('built', round(time.time()-t0, 1), 's', len(k.parts), 'parts'); M = lounge.MATS; ints = {n for n in k.order if lounge.INT(n)}; base = 'planemate' if which == 'PM' else 'mobilelounge'


class Sub: pass
def sub(names):
    s = Sub(); s.order = [n for n in k.order if n in names]; s.nodes = {n: k.nodes[n] for n in s.order}; s.parts = [p for p in k.parts if p[0] in names]
    s.anims = {a: {n: f for n, f in t.items() if n in names} for a, t in k.anims.items()}; return s


if out != '-':
    os.makedirs(out, exist_ok=True); ext = sub(set(k.order)-ints)
    msfs_gltf.write(f'{out}/{base}_LOD00.gltf', ext, M, 1, drop=k.D.cg); msfs_gltf.write(f'{out}/{base}_LOD01.gltf', ext, M, 2, drop=k.D.cg); msfs_gltf.write(f'{out}/{base}_INT_LOD00.gltf', sub(ints), M, 1, drop=k.D.cg)
    json.dump(dict(cg=k.D.cg, half=k.D.L/2, axle_f=k.D.L/2-k.D.axle_f, axle_r=k.D.L/2-k.D.axle_r, track=k.D.track, tire=k.D.tire_r, empty=k.D.empty_lb, gross=k.D.gross_lb, eye=list(k.eye), nodes={n: list(v[1]) for n, v in k.nodes.items()}, anims={a: sorted(t) for a, t in k.anims.items()}), open(f'{out}/{base}_nodes.json', 'w'), indent=1)

if ren:
    os.makedirs(ren, exist_ok=True); TEX = os.path.join(HERE, '..', 'build', 'tex'); sc = bpy.context.scene
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)

    def mat(n, on):
        d = M[n]; m = bpy.data.materials.new(n); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; ln = nt.links.new; b = N['Principled BSDF']
        b.inputs['Base Color'].default_value = d.get('color', [1, 1, 1, 1]); b.inputs['Metallic'].default_value = d.get('metal', 1); b.inputs['Roughness'].default_value = d.get('rough', 1)

        def img(f, nc):
            t = N.new('ShaderNodeTexImage'); lf = f"{TEX}/liveries/{os.environ.get('LIVERY', '-')}/{f}"; t.image = bpy.data.images.load(os.path.abspath(lf if os.path.exists(lf) else f'{TEX}/{f}'), check_existing=True); t.image.colorspace_settings.name = 'Non-Color' if nc else 'sRGB'; return t
        if 'tex' in d:
            t = d['tex']; a = img(t+'_ALBD.png', 0); ln(a.outputs[0], b.inputs['Base Color']); s = N.new('ShaderNodeSeparateColor'); ln(img(t+'_COMP.png', 1).outputs[0], s.inputs[0]); ln(s.outputs[1], b.inputs['Roughness']); ln(s.outputs[2], b.inputs['Metallic'])
            s2 = N.new('ShaderNodeSeparateColor'); j = N.new('ShaderNodeCombineColor'); iv = N.new('ShaderNodeMath'); iv.operation = 'SUBTRACT'; iv.inputs[0].default_value = 1; nm = N.new('ShaderNodeNormalMap')
            ln(img(t+'_NORM.png', 1).outputs[0], s2.inputs[0]); ln(s2.outputs[0], j.inputs[0]); ln(s2.outputs[1], iv.inputs[1]); ln(iv.outputs[0], j.inputs[1]); ln(s2.outputs[2], j.inputs[2]); ln(j.outputs[0], nm.inputs['Color']); ln(nm.outputs[0], b.inputs['Normal'])
            if d.get('blend'): ln(a.outputs[1], b.inputs['Alpha'])
        elif d.get('blend'): b.inputs['Alpha'].default_value = d['color'][3]
        if 'emissive' in d and on and not d.get('emistex'): e = d['emissive']; q = max(e); b.inputs['Emission Color'].default_value = [x/q for x in e]+[1]; b.inputs['Emission Strength'].default_value = q
        # hide back faces to camera rays, as the simulator does, so a wrong winding shows up here
        g = N.new('ShaderNodeNewGeometry'); lp = N.new('ShaderNodeLightPath'); mu = N.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; tr = N.new('ShaderNodeBsdfTransparent'); mx = N.new('ShaderNodeMixShader')
        ln(g.outputs['Backfacing'], mu.inputs[0]); ln(lp.outputs['Is Camera Ray'], mu.inputs[1]); ln(mu.outputs[0], mx.inputs[0]); ln(b.outputs[0], mx.inputs[1]); ln(tr.outputs[0], mx.inputs[2]); ln(mx.outputs[0], N['Material Output'].inputs['Surface']); return m
    on = {n: mat(n, True) for n in M}; off = {n: mat(n, False) for n in M}; obs = []
    for n, m, me, l in k.parts:
        o = bpy.data.objects.new(n, me); sc.collection.objects.link(o); me.materials.clear(); me.materials.append(on[m]); obs.append((n, m, o))
    def apron():
        """Concrete apron: slabs of 6 x 6 m that differ a little, sealed joints, oil and rubber stains, haze toward the horizon."""
        m = bpy.data.materials.new('apron'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; ln = nt.links.new; b = N['Principled BSDF']; tc = N.new('ShaderNodeTexCoord')
        def new(t, **kw):
            n = N.new(t)
            for a, v in kw.items(): setattr(n, a, v)
            return n
        def noise(scale, detail, lo, hi, a, c):                         # noise mapped from lo..hi to a..c
            n = new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail; ln(tc.outputs['Object'], n.inputs['Vector']); r = new('ShaderNodeMapRange'); ln(n.outputs[0], r.inputs[0])
            for i, v in enumerate((lo, hi, a, c)): r.inputs[i+1].default_value = v
            return r.outputs[0]
        def mul(x, y, op='MULTIPLY'):
            n = new('ShaderNodeMath', operation=op)
            for i, v in enumerate((x, y)):
                if hasattr(v, 'is_output'): ln(v, n.inputs[i])
                else: n.inputs[i].default_value = v
            return n.outputs[0]
        mp = new('ShaderNodeMapping'); mp.inputs['Location'].default_value = (2.3, 1.1, 0); mp.inputs['Rotation'].default_value = (0, 0, .21); ln(tc.outputs['Object'], mp.inputs['Vector'])
        k_ = new('ShaderNodeTexBrick', offset=0, squash=1); ln(mp.outputs[0], k_.inputs['Vector'])
        for a, v in (('Color1', (.86, .86, .86, 1)), ('Color2', (1, 1, 1, 1)), ('Mortar', (.30, .30, .30, 1)), ('Scale', 1), ('Mortar Size', .016), ('Mortar Smooth', .3), ('Brick Width', 6), ('Row Height', 6)): k_.inputs[a].default_value = v
        g_ = new('ShaderNodeRGBToBW'); ln(k_.outputs[0], g_.inputs[0]); f = mul(g_.outputs[0], noise(.09, 5, .3, .7, .84, 1.08)); f = mul(f, noise(1.3, 9, .3, .7, .90, 1.06)); f = mul(f, noise(38, 4, .3, .7, .90, 1.08)); f = mul(f, noise(.45, 7, .60, .74, 1, .72))
        c = new('ShaderNodeCombineColor')
        for i, v in enumerate((.335, .322, .298)): ln(mul(f, v), c.inputs[i])
        ln(c.outputs[0], b.inputs['Base Color']); ln(mul(noise(1.3, 9, .3, .7, .95, .78), 1), b.inputs['Roughness']); b.inputs['Specular IOR Level'].default_value = .3
        bp = new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .35; bp.inputs['Distance'].default_value = .01; ln(f, bp.inputs['Height']); ln(bp.outputs[0], b.inputs['Normal'])
        cd = new('ShaderNodeCameraData'); h_ = mul(1, mul(2.718, mul(cd.outputs['View Distance'], -1/700), 'POWER'), 'SUBTRACT'); em = new('ShaderNodeEmission'); em.inputs[0].default_value = (.68, .76, .84, 1); em.inputs[1].default_value = haze; lp = new('ShaderNodeLightPath'); mx = new('ShaderNodeMixShader'); hz.append(em)
        ln(mul(h_, lp.outputs['Is Camera Ray']), mx.inputs[0]); ln(b.outputs[0], mx.inputs[1]); ln(em.outputs[0], mx.inputs[2]); ln(mx.outputs[0], N['Material Output'].inputs[0]); return m
    haze = 1.12; hz = []
    g = bpy.data.meshes.new('ground'); g.from_pydata([(-6000, -6000, 0), (6000, -6000, 0), (6000, 6000, 0), (-6000, 6000, 0)], [], [(0, 1, 2, 3)]); sc.collection.objects.link(bpy.data.objects.new('ground', g)); g.materials.append(apron())
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; sky = w.node_tree.nodes.new('ShaderNodeTexSky'); bg = w.node_tree.nodes['Background']; w.node_tree.links.new(sky.outputs[0], bg.inputs[0])
    for a, v in (('sun_elevation', math.radians(38)), ('sun_rotation', math.radians(135)), ('sun_intensity', .6)):
        try: setattr(sky, a, v)
        except Exception as ex: print(ex)
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 64; sc.cycles.use_denoising = True; sc.cycles.transparent_max_bounces = 24; sc.render.resolution_x, sc.render.resolution_y = 1600, 900; sc.view_settings.view_transform = 'AgX'
    sc.cycles.device = 'CPU'; sc.render.threads_mode = 'FIXED'; sc.render.threads = max(4, os.cpu_count()//2)   # leave the GPU to the simulator
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    rest = {a: 0 for a in k.anims} | dict(IADML_STEER_F=.5, IADML_STEER_R=.5, IADML_STEERWHEEL=.5); full = dict(IADML_LIFT=1, IADML_DOOR_FRONT=1, IADML_DOOR_REAR=1, IADML_CANOPY=1)
    L = k.D.L; e = k.eye; h = 3.0 if which == 'PM' else 2.9; day = .12
    S = dict(hero=(rest | dict(IADML_STEER_F=.75), (8.5, L/2+9.5, 4.2), (0, .6, h), 35, day), real=(rest, (-6.5, L/2+15, 6.6), (.2, L/2-1.5, 2.9), 62, day), side=(rest, (26, 0, 3.2), (0, 0, 3.4), 45, day), rear=(rest, (-9, -L/2-9, 4.6), (0, -.5, h), 35, day),
             raised=(rest | full, (11, L/2+9, 5.5), (0, .5, 4.0), 30, day), front=(rest, (1.0, L/2+13, 3.4), (0, 0, 3.0), 45, day), night=(rest | dict(IADML_STEER_F=.7), (8.5, L/2+9.5, 3.4), (0, .6, h), 35, .0015),
             lounge=(rest, (.62, -L/2+2.6, k.D.floor+1.65), (-.25, L/2-3, k.D.floor+.95), 18, day), cabside=(rest, (e.x+.50, e.y-.32, e.z+.18), (-.12, e.y+.62, e.z-.62), 17, day), cabdown=(rest, tuple(e), (0, e.y+.5, e.z-.62), 16, day),
             cab=(rest, tuple(e), (0, e.y+1, e.z-.42), 15, day), under=(rest, (7.5, 3.2, 1.3), (0, -.3, 1.3), 28, day), rearopen=(rest | full, (-7, -L/2-8, 5), (0, -.5, 4.2), 32, day))
    for nm, (st, loc, tgt, lens, sky_s) in S.items():
        if shots and nm not in shots: continue
        W = k.pose(st); dz = k.D.lift*st['IADML_LIFT']
        for n, m, o in obs: o.matrix_world = Matrix.Translation((0, 0, dz)) @ W[n] @ Matrix.Translation(-k.nodes[n][1]); o.data.materials[0] = (on if nm == 'night' else off)[m]
        cam.location = loc; cam.rotation_euler = (Vector(tgt)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens; cam.data.clip_start = .03; bg.inputs[1].default_value = sky_s; hz[0].inputs[1].default_value = haze*sky_s/.12
        sc.view_settings.exposure = 2.2 if nm in ('cab', 'cabdown', 'cabside', 'lounge') else 0
        if os.environ.get('QUICK'): sc.cycles.samples = 24; sc.render.resolution_x, sc.render.resolution_y = 960, 540
        sc.render.filepath = os.path.abspath(f'{ren}/{which}_{nm}.png'); bpy.ops.render.render(write_still=True); print('shot', nm)
