"""blender -b -P render_package.py -- vehicle_dir out.png : renders the finished, compiled model, read back from the package"""
import bpy, sys, os, json, math, io, numpy as np
from mathutils import Vector, Matrix, Quaternion
d, out = sys.argv[sys.argv.index('--')+1:][:2]; VT = np.dtype([('p', '<f4', 3), ('t', 'i1', 4), ('n', 'i1', 4), ('u0', '<f2', 2), ('u1', '<f2', 2), ('c', '<f2', 4)]); sc = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
B = Matrix(((-1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1))); model = [f for f in os.listdir(d+'/model') if f.endswith('_LOD00.gltf')]; T = {}
for f in model:
    j = json.load(open(f'{d}/model/{f}')); b = open(f'{d}/model/{f}'.replace('.gltf', '.bin'), 'rb').read(); bv = j['bufferViews']; mats = []
    for m in j['materials']:
        x = bpy.data.materials.new(m['name']); x.use_nodes = True; nt = x.node_tree; p = nt.nodes['Principled BSDF']; r = m['pbrMetallicRoughness']; c = r['baseColorFactor']; p.inputs['Base Color'].default_value = c; p.inputs['Metallic'].default_value = r['metallicFactor']; p.inputs['Roughness'].default_value = r['roughnessFactor']
        def tex(i, nc):
            n = nt.nodes.new('ShaderNodeTexImage'); u = j['images'][j['textures'][i]['extensions']['MSFT_texture_dds']['source']]['uri'].split('\\')[-1]; n.image = bpy.data.images.load(os.path.abspath(f'{d}/texture/{u}'), check_existing=True); n.image.colorspace_settings.name = 'Non-Color' if nc else 'sRGB'; return n
        if 'baseColorTexture' in r:
            a = tex(r['baseColorTexture']['index'], 0); nt.links.new(a.outputs[0], p.inputs['Base Color']); s = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(tex(r['metallicRoughnessTexture']['index'], 1).outputs[0], s.inputs[0]); nt.links.new(s.outputs[1], p.inputs['Roughness']); nt.links.new(s.outputs[2], p.inputs['Metallic'])
            if m.get('alphaMode') == 'BLEND': nt.links.new(a.outputs[1], p.inputs['Alpha'])
        elif m.get('alphaMode') == 'BLEND': p.inputs['Alpha'].default_value = c[3]
        mats.append(x)
    N = j['nodes']; W = {}
    def walk(i, M):
        n = N[i]; W[i] = M @ Matrix.Translation(n.get('translation', (0, 0, 0))); [walk(c, W[i]) for c in n.get('children', [])]
    [walk(i, Matrix()) for i in j['scenes'][0]['nodes']]
    for i, n in enumerate(N):
        if 'mesh' not in n: continue
        for p in j['meshes'][n['mesh']]['primitives']:
            a = j['accessors'][p['attributes']['POSITION']]; vt = np.frombuffer(b, VT, a['count'], bv[a['bufferView']]['byteOffset']+a['byteOffset']); ia = j['accessors'][p['indices']]; ix = np.frombuffer(b, '<u2', ia['count'], bv[ia['bufferView']]['byteOffset']+ia['byteOffset']).reshape(-1, 3); e = p['extras']['ASOBO_primitive']; ix = ix[e.get('StartIndex', 0)//3:][:e['PrimitiveCount']].astype(int)+e.get('BaseVertexIndex', 0); ix = ix[:, ::-1]
            me = bpy.data.meshes.new(n['name']); me.from_pydata(vt['p'].tolist(), [], ix.tolist()); uv = me.uv_layers.new(); u = vt['u0'].astype(float)[ix.ravel()]; uv.data.foreach_set('uv', np.stack([u[:, 0], 1-u[:, 1]], 1).ravel()); me.polygons.foreach_set('use_smooth', [True]*len(me.polygons)); me.normals_split_custom_set_from_vertices((vt['n'][:, :3]/127.).tolist()); me.materials.append(mats[p['material']]); o = bpy.data.objects.new(n['name'], me); o.matrix_world = B @ W[i]; sc.collection.objects.link(o)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; sky = w.node_tree.nodes.new('ShaderNodeTexSky'); bg = w.node_tree.nodes['Background']; w.node_tree.links.new(sky.outputs[0], bg.inputs[0]); sky.sun_elevation = .66; sky.sun_rotation = 2.36; bg.inputs[1].default_value = .12
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam; cam.location = (-9, 16.5, 3); cam.rotation_euler = (Vector((0, .6, 1.4))-cam.location).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = 35
sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.cycles.use_denoising = True; sc.render.threads_mode = 'FIXED'; sc.render.threads = max(4, os.cpu_count()//2); sc.view_settings.view_transform = 'AgX'; sc.render.resolution_x, sc.render.resolution_y = 1000, 560; sc.render.filepath = os.path.abspath(out); bpy.ops.render.render(write_still=True)
