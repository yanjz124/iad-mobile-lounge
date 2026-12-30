"""Builds the X-Plane plugin with Visual C++: build_xpl.py [test]. The test build has a camera that scripts can place; never ship it.
Also builds test_xplane.exe, which runs the same code against a mock of X-Plane.
The link library is made from the calls declared in src/xplm.h, so the X-Plane SDK is not needed."""
import json, os, re, subprocess, sys
O = 'build/xp/plugin'; os.makedirs(O, exist_ok=True); r = []
for v in ('PM', 'ML'):
    d = json.load(open(f'build/xp/{v}/info.json')); r.append(f"{{ {d['axle_f']:.4f}, {-d['axle_r']:.4f}, {d['track']:.4f}, {d['cg']:.4f}, {d['eye'][2]:.4f}, {-d['eye'][2]:.4f}, {d['eye'][1]:.4f} }}")
open(O+'/xplane_shape.inc', 'w').write(f'    if (isPM) body = {r[0]}; else body = {r[1]};\n')
calls = sorted(set(re.findall(r'\b(XPLM[A-Z]\w+)\(', open('src/xplm.h').read())))
open(O+'/XPLM_64.def', 'w').write('LIBRARY XPLM_64.dll\nEXPORTS\n'+''.join(f'  {c}\n' for c in calls))
where = os.path.expandvars(r'%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe')
vs = subprocess.run([where, '-latest', '-products', '*', '-requires', 'Microsoft.VisualStudio.Component.VC.Tools.x86.x64', '-property', 'installationPath'], capture_output=True, text=True, check=True).stdout.strip()
if not vs: sys.exit('Visual C++ was not found')
defs = '/DIADML_TEST' if 'test' in sys.argv[1:] else ''; w = O.replace('/', '\\')
bat = f'''@echo off
call "{vs}\\VC\\Auxiliary\\Build\\vcvars64.bat" >nul || exit /b 1
lib /nologo /def:{w}\\XPLM_64.def /machine:x64 /out:{w}\\XPLM_64.lib || exit /b 1
cl /nologo {defs} /std:c++17 /O2 /MT /EHsc /W3 /I{w} /Fo{w}\\ src\\xplane.cpp /LD /Fe:{w}\\win.xpl /link /nologo {w}\\XPLM_64.lib || exit /b 1
cl /nologo /std:c++17 /O2 /MT /EHsc /W3 /I{w} /Fo{w}\\ tools\\test_xplane.cpp /Fe:{w}\\test_xplane.exe || exit /b 1
'''
open(O+'/build.bat', 'w').write(bat); subprocess.run(['cmd', '/c', w+'\\build.bat'], check=True); print('win.xpl', os.path.getsize(O+'/win.xpl'), 'bytes')
