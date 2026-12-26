"""Plays the packaged sound.xml against recorded module signals (tools/trace_demo.js) and writes one listening demo for each vehicle.
A stand-in for the simulator's sound engine: same triggers and curves, no 3D position, distance or reverberation."""
import json, sys, wave, xml.etree.ElementTree as ET
import numpy as np
SR, FPS = 44100, 50
def load(p):
    with wave.open(p) as w: return np.frombuffer(w.readframes(w.getnframes()), '<i2')/32768
def mix(key, d, view):
    j = json.load(open(f'build/demo/{key}.json')); T = {'IADML_'+k: np.array(c, float) for k, c in zip(j['keys'], zip(*j['rows']))}; n = len(j['rows'])*SR//FPS; ft = np.arange(len(j['rows']))*SR/FPS; at = np.arange(n); out = np.zeros(n+3*SR); info = []
    for s in ET.parse(d+'/sound/sound.xml').iter('Sound'):
        if s.get('ViewPoint') != view: continue
        x = load(f"{d}/sound/{s.get('FileName')}.wav"); on = T[s.get('LocalVar')] >= float(s.find('Range').get('LowerBound')); c = {}
        for tag in ('PitchCurve', 'VolumeCurve'):
            e = s.find(tag); c[tag] = np.interp(at, ft, np.interp(T[e.get('LocalVar')], [float(p.get('SimValue')) for p in e], [float(p.get('Output')) for p in e])) if e is not None else np.ones(n)
        g = c['VolumeCurve']/100; y = np.zeros(n+3*SR); hits = np.flatnonzero(on & ~np.r_[False, on[:-1]])
        if s.get('Continuous') == 'true':
            pos = np.cumsum(c['PitchCurve']) % len(x); gate = np.interp(at, ft, on.astype(float)); k = max(1, int(float(s.get('FadeOutTime'))*SR/3)); a = 1/k; f = np.arange(6*k); w = np.exp(-f*a); w /= w.sum()
            m = 1 << int(np.ceil(np.log2(n+len(w)))); gate = np.fft.irfft(np.fft.rfft(gate, m)*np.fft.rfft(w, m), m)[:n]; i = pos.astype(int); y[:n] = (x[i]*(1-pos % 1)+x[(i+1) % len(x)]*(pos % 1))*g*gate
        else:
            for h in hits: q = int(h*SR/FPS); y[q:q+len(x)] += x[:len(y)-q]*g[q]
        out += y; info.append((s.get('FileName')[6:], len(hits), round(float(np.sqrt((y**2).max())), 2)))
    return out[:n+SR], info
for key, d in (('pm', 'IAD_PlaneMate'), ('ml', 'IAD_MobileLounge')):
    P = f'dist/iad-mobile-lounge/SimObjects/Airplanes/{d}'
    for view in ('Outside', 'Inside'):
        o, info = mix(key, P, view); pk = np.abs(o).max(); r = np.sqrt((o**2).mean()); silent = [i for i in info if not i[1] and i[0] != 'wiper']; print(key, view, f'peak {pk:.2f} rms {r:.3f}', info, 'NEVER PLAYED' if silent else '', silent or '')
        y = np.clip(o/max(pk, 1e-9)*.9, -1, 1)*32767
        with wave.open(f'dist/sound-demo-{key}-{view.lower()}.wav', 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(y.astype('<i2').tobytes())
