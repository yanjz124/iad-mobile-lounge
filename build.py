"""Builds everything from source: python build.py [msfs|xplane|all]

Result: dist/iad-mobile-lounge-msfs-VERSION.zip and dist/iad-mobile-lounge-xplane12-VERSION.zip
Needs Windows (fonts, Visual C++), Python 3.13 with requirements.txt, and Node for the driving tests.
Set BLENDER to a blender.exe (5.3) to use it in place of the bpy package.
"""
import hashlib, json, os, re, shutil, subprocess, sys, time, zipfile

os.chdir(os.path.dirname(os.path.abspath(__file__)))
WHAT = sys.argv[1] if len(sys.argv) > 1 else 'all'
VERSION = open('VERSION').read().strip()
WASM, STAMP, WASM_SOURCES = 'prebuilt/iad_mobile_lounge.wasm', 'prebuilt/iad_mobile_lounge.json', ('src/module.cpp', 'src/drive.h')


def run(title, *cmd):
    print(f'\n==== {title}', flush=True); t = time.time(); subprocess.run(cmd, check=True); print(f'---- {time.time()-t:.0f} s', flush=True)


def python(title, script, *args): run(title, sys.executable, script, *args)


def blender(title, script, *args):
    exe = os.environ.get('BLENDER')
    if exe: run(title, exe, '-b', '--factory-startup', '--python-exit-code', '1', '-P', script, '--', *args)
    else: python(title, script, '--', *args)


def sources():
    return {f: hashlib.sha256(open(f, 'rb').read().replace(b'\r\n', b'\n')).hexdigest() for f in WASM_SOURCES}


def check_wasm():
    """The MSFS SDK cannot be installed on a build server, so its module is compiled by hand. This stops a release with an outdated one."""
    s = json.load(open(STAMP))
    if s['sources'] != sources(): sys.exit('The MSFS module is older than its source. Run tools/build_wasm.sh with the MSFS SDK, then: python build.py stamp')
    if s['wasm'] != hashlib.sha256(open(WASM, 'rb').read()).hexdigest(): sys.exit('prebuilt/iad_mobile_lounge.wasm does not match its record')
    os.makedirs('build/wasm', exist_ok=True); shutil.copy(WASM, 'build/wasm')


def pack(name, folders):
    out = f'dist/{name}-{VERSION}.zip'
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for src, dst in folders:
            if os.path.isfile(src): z.write(src, dst); continue
            for r, _, fs in sorted(os.walk(src)):
                for f in sorted(fs): p = os.path.join(r, f); z.write(p, dst+'/'+os.path.relpath(p, src).replace('\\', '/'))
    print(out, round(os.path.getsize(out)/1e6, 1), 'MB', flush=True)


def check_xplane():
    n = 0
    for v in os.listdir('dist/xplane'):
        d = f'dist/xplane/{v}'; plugin = open(f'{d}/plugins/iadml/64/win.xpl', 'rb').read()
        if b'iadml/test' in plugin: sys.exit('the plugin is a test build')
        if not [f for f in os.listdir(d) if f.endswith('.acf')] or len(os.listdir(d+'/liveries')) < 20: sys.exit(v+': aircraft file or liveries missing')
        for r, _, fs in os.walk(d):
            for f in fs:
                if not f.endswith('.obj'): continue
                for t in re.findall(r'^TEXTURE\w*\s+(?:[\d.]+\s+)?(\S+\.png)', open(os.path.join(r, f)).read(), re.M):
                    n += 1
                    if not os.path.exists(os.path.join(r, t)): sys.exit(f'{v}/{f}: texture {t} is missing')
    print('X-Plane package:', n, 'texture references, all present')


def common():
    for v in ('PM', 'ML'): blender(f'holes in the {v} body', 'tools/check_leaks.py', v)
    python('textures and liveries', 'tools/textures.py', 'build/tex'); python('sounds', 'tools/sounds.py', 'build/snd')


def msfs():
    check_wasm()
    for v in ('PM', 'ML'): blender(f'MSFS model {v}', 'tools/blend_build.py', v, 'build/model')
    python('MSFS package', 'tools/package.py'); python('MSFS package check', 'tools/check_package.py'); run('driving tests', 'node', 'tools/test_module.js')
    pack('iad-mobile-lounge-msfs', [('dist/iad-mobile-lounge', 'iad-mobile-lounge'), ('docs/GUIDE.md', 'GUIDE.md')])


def xplane():
    for v in ('PM', 'ML'): blender(f'X-Plane model {v}', 'tools/xplane_obj.py', v, f'build/xp/{v}')
    python('X-Plane textures', 'tools/xplane_tex.py'); python('X-Plane plugin', 'tools/build_xpl.py'); run('X-Plane driving tests', os.path.abspath('build/xp/plugin/test_xplane.exe')); python('X-Plane package', 'tools/xplane_package.py'); check_xplane()
    pack('iad-mobile-lounge-xplane12', [('dist/xplane', 'IAD Mobile Lounges'), ('docs/GUIDE_XPLANE.md', 'GUIDE.md')])


if WHAT == 'stamp':
    shutil.copy('build/wasm/iad_mobile_lounge.wasm', WASM); json.dump(dict(sources=sources(), wasm=hashlib.sha256(open(WASM, 'rb').read()).hexdigest()), open(STAMP, 'w', newline='\n'), indent=2); print('recorded')
elif WHAT in ('msfs', 'xplane', 'all'):
    os.makedirs('dist', exist_ok=True); common()
    if WHAT != 'xplane': msfs()
    if WHAT != 'msfs': xplane()
else: sys.exit(__doc__)
