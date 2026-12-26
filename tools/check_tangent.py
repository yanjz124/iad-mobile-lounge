"""Compares tangent handedness with a working package: sign of (bitangent from the file) . (direction of increasing v)."""
import glob, json, sys, numpy as np
VT = np.dtype([('p', '<f4', 3), ('t', 'i1', 4), ('n', 'i1', 4), ('u0', '<f2', 2), ('u1', '<f2', 2), ('c', '<f2', 4)])
def run(g):
    j = json.load(open(g)); b = open(g.replace('.gltf', '.bin'), 'rb').read(); bv = j['bufferViews']; U = V = N = 0
    for m in j['meshes']:
        for p in m['primitives']:
            a = j['accessors'][p['attributes']['POSITION']]; vt = np.frombuffer(b, VT, a['count'], bv[a['bufferView']].get('byteOffset', 0)+a.get('byteOffset', 0)); ia = j['accessors'][p['indices']]; ix = np.frombuffer(b, '<u2', ia['count'], bv[ia['bufferView']].get('byteOffset', 0)+ia.get('byteOffset', 0)).reshape(-1, 3); e = p['extras']['ASOBO_primitive']; ix = ix[e.get('StartIndex', 0)//3:][:e['PrimitiveCount']].astype(int)+e.get('BaseVertexIndex', 0)
            if 'normalTexture' not in j['materials'][p['material']]: continue
            q = vt['p'][ix].astype(float); u = vt['u0'][ix].astype(float); e1, e2 = q[:, 1]-q[:, 0], q[:, 2]-q[:, 0]; d1, d2 = u[:, 1]-u[:, 0], u[:, 2]-u[:, 0]; det = d1[:, 0]*d2[:, 1]-d2[:, 0]*d1[:, 1]; k = np.abs(det) > 1e-7; r = 1/det[k][:, None]
            dU = (e1[k]*d2[k, 1:2]-e2[k]*d1[k, 1:2])*r; dV = (e2[k]*d1[k, 0:1]-e1[k]*d2[k, 0:1])*r; t = vt['t'][ix[k][:, 0]].astype(float); n = vt['n'][ix[k][:, 0]].astype(float)[:, :3]; bt = np.cross(n, t[:, :3])*np.sign(t[:, 3:])
            U += ((dU*t[:, :3]).sum(1) > 0).sum(); V += ((dV*bt).sum(1) > 0).sum(); N += k.sum()
    print(g.split('/')[-1].split('\\')[-1], 'tangent along +u', round(U/N, 3), ' bitangent along +v', round(V/N, 3))
for g in sys.argv[1:]:
    for f in glob.glob(g): run(f)
