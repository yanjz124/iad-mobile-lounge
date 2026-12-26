"""Writes glTF in the compiled layout MSFS loads from a package (36 byte interleaved vertices, half float UVs)."""
import json, numpy as np
from mathutils import Vector
CONV = np.array([[-1, 0, 0], [0, 0, 1], [0, 1, 0]], np.float64)      # x right,y fwd,z up -> x left,y up,z fwd
def cv(v): return [float(-v[0]), float(v[2]), float(v[1])]
def cq(q): return [float(-q.x), float(q.z), float(q.y), float(q.w)]
def write(path, kit, mats, lod=2, frames=100, skip=(), only=None, drop=0.0):
    """drop: lowers the root nodes, so that the model origin is the center of gravity. lod: keep parts with part.lod >= lod threshold. skip/only filter node names."""
    use = [p for p in kit.parts if p[3] >= lod and p[0] not in skip and (only is None or p[0] in only)]
    group = {}
    for n, m, me, l in use: group.setdefault((n, m), []).append(me)
    names = kit.order; index = {n: i for i, n in enumerate(names)}; nodes = []; roots = []
    for n in names:
        p, at = kit.nodes[n]; o = at-(kit.nodes[p][1] if p else Vector((0, 0, drop))); nodes.append(dict(name=n, translation=cv(o)))
        for a, t in kit.anims.items():                                   # rest pose: everything closed, lowered and straight
            if n in t:
                d, q, c = t[n](.5 if 'STEER' in a else 0.0); nodes[-1]['translation'] = cv(o+d)
                if abs(q.w) < .999999: nodes[-1]['rotation'] = cq(q)
                if (c-Vector((1, 1, 1))).length > 1e-6: nodes[-1]['scale'] = [c[0], c[2], c[1]]
        if p: nodes[index[p]].setdefault('children', []).append(index[n])
        else: roots.append(index[n])
    acc = []; meshes = []; vb = bytearray(); ib = bytearray(); used = []; images = []; textures = []; materials = []; bmin = np.full(3, 1e9); bmax = -bmin; tris = 0
    def tex(f):
        if f not in images: images.append(f); textures.append(dict(extensions=dict(MSFT_texture_dds=dict(source=len(images)-1))))
        return dict(index=images.index(f))
    def material(m):
        if m in used: return used.index(m)
        used.append(m); d = mats[m]; o = dict(name="IADML_"+m); pbr = {}; t = d.get('tex')
        pbr['baseColorFactor'] = d.get('color', [1, 1, 1, 1]); pbr['metallicFactor'] = d.get('metal', 1.0); pbr['roughnessFactor'] = d.get('rough', 1.0)
        if t: pbr['baseColorTexture'] = tex(t+"_ALBD.PNG.DDS"); pbr['metallicRoughnessTexture'] = tex(t+"_COMP.PNG.DDS"); o['occlusionTexture'] = tex(t+"_COMP.PNG.DDS"); o['normalTexture'] = tex(t+"_NORM.PNG.DDS")
        o['pbrMetallicRoughness'] = pbr
        if 'emissive' in d: o['emissiveFactor'] = [x/max(1, max(d['emissive'])) for x in d['emissive']]
        if d.get('emistex'): o['emissiveTexture'] = tex(t+"_EMIS.PNG.DDS")
        if d.get('blend'): o['alphaMode'] = 'BLEND'
        if d.get('decal'): o['extensions'] = {'ASOBO_material_blend_gbuffer': {'metallicBlendFactor': 0.0, 'roughnessBlendFactor': 0.3, 'normalBlendFactor': 0.0, 'occlusionBlendFactor': 0.0, 'emissiveBlendFactor': 0.0}, 'ASOBO_material_draw_order': {'drawOrderOffset': 5}}
        materials.append(o); return len(used)-1
    parts = {}
    for (n, m), mes in group.items():
        P = []; N = []; T = []; W = []; U = []; org = np.array(kit.nodes[n][1])
        for me in mes:
            me.calc_loop_triangles(); me.calc_tangents(); nl = len(me.loops)
            vi = np.empty(nl, np.int32); me.loops.foreach_get('vertex_index', vi); co = np.empty(len(me.vertices)*3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
            no = np.empty(nl*3, np.float32); me.corner_normals.foreach_get('vector', no); tg = np.empty(nl*3, np.float32); me.loops.foreach_get('tangent', tg); bs = np.empty(nl, np.float32); me.loops.foreach_get('bitangent_sign', bs)
            uv = np.empty(nl*2, np.float32); me.uv_layers[0].data.foreach_get('uv', uv); lt = np.empty(len(me.loop_triangles)*3, np.int32); me.loop_triangles.foreach_get('loops', lt)
            P.append((co[vi]-org)[lt]); N.append(no.reshape(-1, 3)[lt]); T.append(tg.reshape(-1, 3)[lt]); W.append(bs[lt]); U.append(uv.reshape(-1, 2)[lt])
        P, N, T, W, U = (np.concatenate(a) for a in (P, N, T, W, U)); P = P @ CONV.T; N = N @ CONV.T; T = T @ CONV.T; U = np.stack([U[:, 0], 1-U[:, 1]], 1)
        if n not in ('X',): U = U-np.floor(U.min(0)) if abs(U).max() > 8 else U
        nt = len(P)//3
        for s0 in range(0, nt, 20000):                                   # keep 16 bit indices
            sl = slice(s0*3, min(nt, s0+20000)*3); k = sl.stop-sl.start; rec = np.zeros(k, dtype=[('p', '<f4', 3), ('t', 'i1', 4), ('n', 'i1', 4), ('u0', '<f2', 2), ('u1', '<f2', 2), ('c', '<f2', 4)])
            rec['p'] = P[sl]; rec['t'][:, :3] = np.round(T[sl]*127); rec['t'][:, 3] = np.where(W[sl] < 0, 127, -127)        # same handedness as the sim's own exporter (v runs down)
            rec['n'][:, :3] = np.round(N[sl]*127); rec['n'][:, 3] = 127; rec['u0'] = U[sl]; rec['u1'] = U[sl]; rec['c'] = 1
            uq, inv = np.unique(rec.view('V36'), return_inverse=True); uq = uq.view(rec.dtype); ix = inv.reshape(-1, 3)[:, ::-1].astype('<u2'); parts.setdefault(n, []).append((material(m), uq, ix))
    # One vertex block and one index block per mesh, shared by all its materials. The simulator sizes one buffer per mesh:
    # with separate accessors per material it writes past the end and crashes when the vehicle is selected.
    for n, ps in parts.items():
        org = np.array(kit.nodes[n][1]); vt = np.concatenate([u for _, u, _ in ps]); ix = np.concatenate([x for _, _, x in ps]); off = len(vb); vb += vt.tobytes(); ioff = len(ib); ib += ix.tobytes()
        while len(ib) % 4: ib += b'\0'
        base = len(acc); q = vt['p']; bmin = np.minimum(bmin, q.min(0)+cv(org-np.array([0, 0, drop]))); bmax = np.maximum(bmax, q.max(0)+cv(org-np.array([0, 0, drop]))); tris += len(ix)
        for nm, o, ct, ty in (('POSITION', 0, 5126, 'VEC3'), ('TANGENT', 12, 5120, 'VEC4'), ('NORMAL', 16, 5120, 'VEC4'), ('TEXCOORD_0', 20, 5122, 'VEC2'), ('TEXCOORD_1', 24, 5122, 'VEC2'), ('COLOR_0', 28, 5123, 'VEC4')):
            a = dict(bufferView=3, byteOffset=off+o, componentType=ct, count=len(vt), type=ty, name=f"{n}_{nm}")
            if nm == 'POSITION': a['min'] = q.min(0).tolist(); a['max'] = q.max(0).tolist()
            acc.append(a)
        acc.append(dict(bufferView=4, byteOffset=ioff, componentType=5123, count=ix.size, type='SCALAR', name=f"{n}_idx")); prims = []; bv0 = si = 0
        for mt, u, x in ps:
            e = dict(PrimitiveCount=len(x), VertexCount=len(u), VertexType='VTX', VertexVersion=2)
            if si: e.update(BaseVertexIndex=bv0, StartIndex=si)
            prims.append(dict(attributes=dict(COLOR_0=base+5, NORMAL=base+2, POSITION=base, TANGENT=base+1, TEXCOORD_0=base+3, TEXCOORD_1=base+4), indices=base+6, material=mt, mode=4, extras=dict(ASOBO_primitive=dict(sorted(e.items()))))); bv0 += len(u); si += x.size
        nodes[index[n]]['mesh'] = len(meshes); meshes.append(dict(primitives=prims, name=n))
    # animations: 30 fps, `frames` frames long, sampled at every 2nd frame
    fs = bytearray(); f3 = bytearray(); f4 = bytearray(); anims = []
    ts = np.linspace(0, 1, frames//2+1); inp = len(acc); fs += (ts*frames/30).astype('<f4').tobytes()
    acc.append(dict(bufferView=0, byteOffset=0, componentType=5126, count=len(ts), min=[0.0], max=[frames/30], type='SCALAR', name='animTime'))
    for a, tg in kit.anims.items():
        ch = []; sa = []
        for n, f in tg.items():
            if n not in index: continue
            v = [f(float(t)) for t in ts]; p, at = kit.nodes[n]; o = at-(kit.nodes[p][1] if p else Vector((0, 0, drop)))
            tr = np.array([cv(o+x[0]) for x in v], '<f4'); ro = [cq(x[1]) for x in v]
            for i in range(1, len(ro)):
                if sum(x*y for x, y in zip(ro[i], ro[i-1])) < 0: ro[i] = [-x for x in ro[i]]
            ro = np.array(ro, '<f4'); sc = np.array([[x[2][0], x[2][2], x[2][1]] for x in v], '<f4')
            for path_, arr, buf, bv, ty in (('translation', tr, f3, 1, 'VEC3'), ('rotation', ro, f4, 2, 'VEC4'), ('scale', sc, f3, 1, 'VEC3')):
                if path_ == 'scale' and np.allclose(sc, 1): continue
                acc.append(dict(bufferView=bv, byteOffset=len(buf), componentType=5126, count=len(ts), type=ty, name=f"{a}_{n}_{path_}")); buf += arr.tobytes()
                ch.append(dict(sampler=len(sa), target=dict(node=index[n], path=path_))); sa.append(dict(input=inp, output=len(acc)-1, interpolation='LINEAR'))
        if ch: anims.append(dict(name=a, channels=ch, samplers=sa))
    f3 = f3 or bytearray(12); f4 = f4 or bytearray(16); views = []; blob = bytearray()
    for nm, b, extra in (('bufferViewAnimationFloatScalar', fs, {}), ('bufferViewAnimationFloatVec3', f3, {}), ('bufferViewAnimationFloatVec4', f4, {}), ('BufferViewVertexND', vb, dict(byteStride=36, target=34962)), ('BufferViewIndex', ib, dict(target=34963))):
        views.append(dict(buffer=0, byteLength=len(b), byteOffset=len(blob), name=nm, **extra)); blob += b
    ext = ['ASOBO_normal_map_convention', 'ASOBO_material_draw_order', 'ASOBO_material_blend_gbuffer', 'MSFT_texture_dds', 'ASOBO_asset_optimized']
    g = dict(asset=dict(generator='IAD mobile lounge builder', version='2.0', extensions=dict(ASOBO_asset_optimized=dict(BoundingBoxMax=bmax.tolist(), BoundingBoxMin=bmin.tolist(), MajorVersion=4, MinorVersion=4, UseCheckerboardMaterialForMissingTextures=True, UseOnlyFilenameForImageURI=True), ASOBO_normal_map_convention=dict(tangent_space_convention='DirectX'))),
             extensionsUsed=ext, extensionsRequired=['MSFT_texture_dds'], accessors=acc, animations=anims, bufferViews=views, buffers=[dict(byteLength=len(blob), uri=path.replace('\\', '/').split('/')[-1].replace('.gltf', '.bin'))],
             images=[dict(uri='..\\TEXTURE\\'+i, extras='ASOBO_image_converted_meta') for i in images], materials=materials, meshes=meshes, nodes=nodes, scene=0, scenes=[dict(nodes=roots)], textures=textures)
    if not anims: del g['animations']
    open(path, 'w').write(json.dumps(g, separators=(',', ':'))); open(path.replace('.gltf', '.bin'), 'wb').write(blob); print('gltf', path.split('/')[-1], 'tris', tris, 'verts', len(vb)//36, 'materials', len(materials), 'MB', round(len(blob)/1e6, 1)); return tris
