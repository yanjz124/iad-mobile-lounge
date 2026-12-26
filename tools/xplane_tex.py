"""Converts the shared textures for X-Plane 12: color with occlusion baked in; normal map with metalness in blue and gloss in alpha."""
import os, sys, numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from xplane_tables import FLAT, GLASS_MATS, CELLS
T = 'build/tex'; O = 'build/xp/tex'; os.makedirs(O, exist_ok=True)
rd = lambda p: np.asarray(Image.open(p), np.float32)/255
def wr(p, a): os.makedirs(os.path.dirname(p), exist_ok=True); Image.fromarray(np.round(np.clip(a, 0, 1)*255).astype(np.uint8)).save(p, optimize=True)


def color(src, comp, dst):
    a = rd(src)
    if a.shape[2] == 4: wr(dst, a); return                                # decals keep their alpha
    ao = rd(comp)[..., :1]; wr(dst, a*(.35+.65*ao)**(1/2.2))


def normal(name):
    n = rd(f'{T}/{name}_NORM.png'); c = rd(f'{T}/{name}_COMP.png'); wr(f'{O}/{name}_NRM.png', np.stack([n[..., 0], 1-n[..., 1], c[..., 2], 1-c[..., 1]], 2))


def sheet(name, mats, src):
    a = np.zeros((256, 256, 4), np.float32); n = np.zeros((256, 256, 4), np.float32); n[..., :2] = .5; e = np.zeros((256, 256, 3), np.float32); a[..., 3] = 1
    for m in mats:
        d = src[m]; u, v = CELLS[m]; x, y = int(u*256)-32, int((1-v)*256)-32; s = np.s_[y:y+64, x:x+64]; c = d['color']
        a[s] = [q**(1/2.2) for q in c[:3]]+[c[3]]; n[s] = [.5, .5, d['metal'], 1-d['rough']]; em = d.get('emissive')
        if em: e[s] = [(q/max(em))**(1/2.2) for q in em]
    wr(f'{O}/{name}.png', a if name == 'GLASS' else a[..., :3]); wr(f'{O}/{name}_NRM.png', n)
    if name == 'FLAT': wr(f'{O}/FLAT_LIT.png', e)


if __name__ == '__main__':
    import types                                                          # lounge.py needs Blender only for its shapes
    for m in ('bpy', 'bmesh', 'mathutils'): sys.modules[m] = types.ModuleType(m)
    v = lambda *a: None; sys.modules['mathutils'].Vector = v; sys.modules['mathutils'].Quaternion = v; sys.modules['mathutils'].Matrix = v
    import lounge
    for n in lounge.TEXTURED+('CONSOLE', 'DECALS'):
        color(f'{T}/{n}_ALBD.png', f'{T}/{n}_COMP.png', f'{O}/{n}.png')
        if n != 'DECALS': normal(n)
    wr(f'{O}/CONSOLE_LIT.png', rd(f'{T}/CONSOLE_EMIS.png')); sheet('FLAT', FLAT, lounge.MATS); sheet('GLASS', GLASS_MATS, lounge.MATS)
    for l in sorted(os.listdir(f'{T}/liveries')):
        for f in os.listdir(f'{T}/liveries/{l}'): n = f.replace('_ALBD.png', ''); color(f'{T}/liveries/{l}/{f}', f'{T}/{n}_COMP.png', f'{O}/liveries/{l}/{n}.png')
