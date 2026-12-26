"""Reads the finished package back from disk and checks that it is consistent. Usage: check_package.py [package] [reference package]"""
import glob, json, os, re, sys, wave, xml.etree.ElementTree as ET
import numpy as np
from PIL import Image
P = sys.argv[1] if len(sys.argv) > 1 else 'dist/iad-mobile-lounge'; REF = sys.argv[2] if len(sys.argv) > 2 else None; bad = 0


def check(name, ok, info=''):
    global bad; bad += not ok; print(('ok    ' if ok else 'FAIL  ')+name+(f'  [{info}]' if info != '' else ''))


files = {os.path.relpath(os.path.join(r, f), P).replace('\\', '/') for r, _, fs in os.walk(P) for f in fs}
lay = json.load(open(f'{P}/layout.json'))['content']; check('layout lists every file', {x['path'] for x in lay} == files-{'layout.json', 'manifest.json'}, len(lay)); check('layout sizes match', all(os.path.getsize(f"{P}/{x['path']}") == x['size'] for x in lay))
check('no path is too long', max(map(len, files)) < 120, max(map(len, files))); json.load(open(f'{P}/manifest.json'))
VT = np.dtype([('p', '<f4', 3), ('t', 'i1', 4), ('n', 'i1', 4), ('u0', '<f2', 2), ('u1', '<f2', 2), ('c', '<f2', 4)])
wasm = open(f'{P}/modules/iad_mobile_lounge.wasm', 'rb').read()
for d in sorted(glob.glob(f'{P}/SimObjects/Airplanes/*')):
    v = os.path.basename(d); tex = {f.upper() for f in os.listdir(d+'/texture')}; anims, nodes = set(), set()
    for g in sorted(glob.glob(d+'/model/*.gltf')):
        j = json.load(open(g)); blob = open(g.replace('.gltf', '.bin'), 'rb').read(); n = v+' '+os.path.basename(g); bv = j['bufferViews']; ok = len(blob) == j['buffers'][0]['byteLength'] and all(b['byteOffset']+b['byteLength'] <= len(blob) for b in bv); tris = 0; agree = []; nan = False; unit = []
        for m in j['meshes']:
            for p in m['primitives']:
                a = j['accessors'][p['attributes']['POSITION']]; o = bv[a['bufferView']]['byteOffset']+a['byteOffset']; vt = np.frombuffer(blob, VT, a['count'], o); ia = j['accessors'][p['indices']]; ix = np.frombuffer(blob, '<u2', ia['count'], bv[ia['bufferView']]['byteOffset']+ia['byteOffset']).reshape(-1, 3); e = p['extras']['ASOBO_primitive']; ix = ix[e.get('StartIndex', 0)//3:][:e['PrimitiveCount']].astype(int)+e.get('BaseVertexIndex', 0)
                ok &= int(ix.max()) < len(vt) and len(ix) == e['PrimitiveCount']; tris += len(ix); q = vt['p'][ix]; fn = np.cross(q[:, 1]-q[:, 0], q[:, 2]-q[:, 0]); ar = np.linalg.norm(fn, axis=1); nn = vt['n'][ix][..., :3].astype(float).mean(1); s = (fn*nn).sum(1); agree.append((ar[s < 0].sum(), ar.sum()))
                nan |= not np.isfinite(vt['p']).all() or not np.isfinite(vt['u0']).all(); unit.append(np.abs(np.linalg.norm(vt['n'][:, :3]/127., axis=1)-1).max())
        check(n+' one vertex buffer per mesh', all(len({(p['attributes']['POSITION'], p['indices']) for p in m['primitives']}) == 1 and sum(p['extras']['ASOBO_primitive'].get('VertexCount', 0) for p in m['primitives']) == j['accessors'][m['primitives'][0]['attributes']['POSITION']]['count'] and sum(p['extras']['ASOBO_primitive']['PrimitiveCount']*3 for p in m['primitives']) == j['accessors'][m['primitives'][0]['indices']]['count'] for m in j['meshes']), len(j['meshes']))
        w = sum(a for a, _ in agree)/max(1e-9, sum(b for _, b in agree)); check(n+' buffers and indices', ok and not nan, f'{tris} triangles'); check(n+' winding matches the simulator (reversed)', w > .995, f'{w:.4f}'); check(n+' normals are unit length', max(unit) < .05, f'{max(unit):.3f}')
        img = {i['uri'].split('\\')[-1].upper() for i in j['images']}; check(n+' textures present', img <= tex and {i+'.JSON' for i in img} <= tex, len(img))
        if 'LOD00' in g:
            anims |= {a['name'] for a in j.get('animations', [])}; nodes |= {x['name'] for x in j['nodes']}
            for a in j.get('animations', []):
                for s in a['samplers']: A, B = j['accessors'][s['input']], j['accessors'][s['output']]; ok &= A['count'] == B['count']
            check(n+' animation samplers', ok, len(j.get('animations', [])))
    used_a, used_n, lv = set(), set(), set()
    for x in glob.glob(d+'/model/*.xml'):
        t = ET.parse(x); s = open(x).read(); used_a |= {e.text for e in t.iter('ANIM_NAME')}; used_n |= {e.text for e in t.iter('NODE_ID')}; lv |= set(re.findall(r'L:(IADML_\w+)', s)); check(f'{v} {os.path.basename(x)} model files exist', all(os.path.exists(f"{d}/model/{e.get('ModelFile')}") for e in t.iter('LOD')))
    check(v+' behaviors and animations agree', used_a == anims, f'{len(used_a)} animations {sorted(used_a ^ anims)}'); check(v+' behavior nodes exist', used_n <= nodes, len(used_n)); check(v+' every variable is known to the module', all(x.encode() in wasm for x in lv), len(lv))
    # sounds: files, format, slots, variables, nodes
    ss = list(ET.parse(d+'/sound/sound.xml').iter('Sound')); want = {s.get('FileName')+'.wav' for s in ss}; have = {f for f in os.listdir(d+'/sound') if f.endswith('.wav')}; check(v+' sound files and entries agree', want == have, f'{len(ss)} sounds, {len(have)} files')
    fmt = set()
    for f in have:
        with wave.open(f'{d}/sound/{f}') as w: fmt.add((w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getcomptype()))
    check(v+' sounds are 16 bit PCM', fmt == {(1, 2, 44100, 'NONE')}, fmt); sl = [s.get('WwiseEvent') for s in ss]
    check(v+' sound slots are official and used once', len(set(sl)) == len(sl) and all(re.fullmatch(r'custom_(sound|ground_sound|instrument_sound|misc_sound)_(0[1-9]|1[0-2])', x) for x in sl)); sv = {e.get('LocalVar') for s in ss for e in s.iter() if e.get('LocalVar')}
    check(v+' sound variables come from the module', all(x.encode()+b'\0' in wasm for x in sv), len(sv)); check(v+' sound nodes exist', {s.get('NodeName') for s in ss} <= nodes)
    check(v+' sound volumes and curves are valid', all(0 <= float(p.get('Output')) <= 100 and [float(q.get('SimValue')) for q in c] == sorted(float(q.get('SimValue')) for q in c) for s in ss for c in s if c.tag.endswith('Curve') for p in c))
    cfg = open(d+'/systems.cfg').read(); check(v+' light nodes and effects exist', set(re.findall(r'Node:(\w+)', cfg)) <= nodes and all(os.path.exists(f'{P}/effects/{e}.fx') for e in re.findall(r'EffectFile:(\w+)', cfg)))
    title = re.search(r'Title = "(.*)"', open(d+'/aircraft.cfg').read()).group(1); check(v+' title starts the module', any(title.startswith(x) and x.encode() in wasm for x in ('IAD Plane-Mate', 'IAD Mobile Lounge')), title)
    guid = re.findall(r'Guid = (.*)', open(d+'/cameras.cfg').read()); check(v+' camera ids are unique', len(set(guid)) == len(guid), len(guid))
    # compiled textures against the painted originals
    worst = (99, '')
    for t in sorted(os.listdir(d+'/texture')):
        if not t.endswith('.DDS'): continue
        im = np.asarray(Image.open(f'{d}/texture/{t}').convert('RGBA'), np.float32); src = Image.open(f"build/tex/{t.replace('.PNG.DDS', '')}.png"); alpha = src.mode == 'RGBA'; o = np.asarray(src.convert('RGBA'), np.float32)
        if '_NORM' in t: e = im[..., :2]-o[..., :2]
        else: m = o[..., 3:]/255 if alpha else 1; e = (im[..., :3]-o[..., :3])*m
        db = 10*np.log10(255**2/max(1e-6, (e**2).mean())); worst = min(worst, (db, t))
    check(v+' compiled textures match the originals', worst[0] > 28, f'worst {worst[0]:.1f} dB {worst[1]}')
if REF:
    r = json.load(open(glob.glob(REF+'/SimObjects/Airplanes/*/model/*EXT_LOD00.gltf')[0])); m = json.load(open(glob.glob(P+'/SimObjects/Airplanes/*/model/planemate_LOD00.gltf')[0])); keys = lambda o: set(o.keys())
    check('same top level layout as a working package', keys(m) <= keys(r), sorted(keys(m) ^ keys(r)))
    ra, ma = r['asset']['extensions'], m['asset']['extensions']; check('same asset extensions', keys(ra) == keys(ma) and keys(ra['ASOBO_asset_optimized']) == keys(ma['ASOBO_asset_optimized']), sorted(ma))
    rp, mp = r['meshes'][0]['primitives'][0], m['meshes'][0]['primitives'][0]; check('same primitive layout', keys(rp) == keys(mp) and keys(rp['attributes']) == keys(mp['attributes']) and set(rp['extras']['ASOBO_primitive']) <= set(mp['extras']['ASOBO_primitive']), sorted(mp['attributes']))
    sig = lambda j, p: {k: (j['accessors'][i]['componentType'], j['accessors'][i]['type'], j['accessors'][i].get('normalized')) for k, i in p['attributes'].items()}; check('same vertex formats', sig(r, rp) == sig(m, mp), sig(r, rp) if sig(r, rp) != sig(m, mp) else '')
    check('same buffer views', [b['name'] for b in r['bufferViews']] == [b['name'] for b in m['bufferViews']] and r['bufferViews'][3].get('byteStride') == m['bufferViews'][3].get('byteStride')); print('      reference animation keys', sorted(r['animations'][0]['samplers'][0].items()) if 'animations' in r else 'none', '| ours', sorted(m['animations'][0]['samplers'][0].items()))
def _cfg(path):
    out = {}; cur = ''; dup = []
    for line in open(path, encoding='utf8'):
        line = re.split(r';|//', line, maxsplit=1)[0].strip()
        if line.startswith('['): cur = line.strip('[]').upper(); dup += [cur] if cur in out else []; out.setdefault(cur, {})
        elif '=' in line:
            k, v = line.split('=', 1); k = k.strip().lower(); dup += [k] if k in out.setdefault(cur, {}) else []; out[cur][k] = v.strip()
    return out, dup
def _grid(v): return len({len(r.split(':')) for r in v.replace(' ', '').split(',')}) == 1
# Every selectable jet that was compared has these; a build without them crashed when it was selected.
TURB = 'n1_and_mach_on_thrust_table corrected_airflow_table n2_to_n1_table corrected_n2_from_ff_table mach_0_corrected_commanded_ne_table mach_hi_corrected_commanded_ne_table n2_from_bleed_air_psi_table n1_to_oil_pressure_table low_idle_n1 low_idle_n2 high_n1 high_n2'.split()
for a in sorted(glob.glob(P+'/SimObjects/Airplanes/*')):
    n = os.path.basename(a)
    for f in ('engines.cfg', 'flight_model.cfg', 'systems.cfg'):
        c, dup = _cfg(f'{a}/{f}'); check(f'{n} {f}: no duplicate keys', not dup, dup or '')
        check(f'{n} {f}: tables are rectangular', all(_grid(v) for q in c.values() for k, v in q.items() if '_table' in k and ':' in v))
        if f == 'engines.cfg': check(f'{n}: turbine tables present', all(k in c['TURBINEENGINEDATA'] for k in TURB)); check(f'{n}: disabled controls section', 'DISABLED_CONTROLS' in c)
    check(f'{n}: base texture folder does not fall back to itself', not any(x.lower() == 'texture.cfg' for x in os.listdir(a+'/texture')))
print('all passed' if not bad else f'{bad} FAILED'); sys.exit(bad > 0)
