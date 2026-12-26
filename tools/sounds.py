"""Synthesizes every sound from scratch (no recordings): sounds.py out_dir. 44.1 kHz, 16 bit, mono. Loops repeat without a seam."""
import os, sys, wave
import numpy as np
SR = 44100; TAU = 2*np.pi


def rng(seed): return np.random.default_rng(seed)
def t(n): return np.arange(n)/SR


def shape(x, gain):
    """Filter by a gain curve over frequency; circular, so loops stay seamless."""
    f = np.fft.rfftfreq(len(x), 1/SR); return np.fft.irfft(np.fft.rfft(x)*gain(np.maximum(f, 1)), len(x))
def low(fc, o=2): return lambda f: 1/np.sqrt(1+(f/fc)**(2*o))
def high(fc, o=2): return lambda f: 1/np.sqrt(1+(fc/f)**(2*o))
def peak(fc, q, g): return lambda f: 1+(g-1)/(1+(q*(f/fc-fc/f))**2)
def chain(*g): return lambda f: np.prod([k(f) for k in g], axis=0)
def noise(n, seed): return rng(seed).standard_normal(n)
def norm(x, level): return x/np.max(np.abs(x))*level
def env(n, a, d):                                                              # attack and decay times in seconds
    x = t(n); return np.minimum(1, x/a)*np.exp(-np.maximum(0, x-a)/d)
def place(out, x, at):
    i = int(at*SR); m = min(len(x), len(out)-i); out[i:i+m] += x[:m]


def diesel(hz, cyl, seed, fires, hard, bright):
    """Diesel at a fixed speed: hz firings per second, one pressure pulse and one knock for each. fires is a multiple of cyl, so the loop closes."""
    n = int(round(fires/hz*SR)); out = np.zeros(n); r = rng(seed); char = 1+.22*r.standard_normal(cyl); late = .035*r.standard_normal(cyl)
    m = int(.09*SR); x = t(m); 
    for i in range(fires):
        c = i % cyl; at = (i+late[c])*n/fires; a = char[c]*(1+.05*r.standard_normal())
        thump = np.exp(-x/.016)*np.sin(TAU*(68+r.uniform(-3, 3))*x+.3)+.6*np.exp(-x/.010)*np.sin(TAU*131*x); knock = np.exp(-x/.0035)*r.standard_normal(m)*hard
        idx = (int(at)+np.arange(m)) % n; out[idx] += a*(thump+.55*knock)
    whole = fires/6                                                          # gears, fan and auxiliaries: harmonics of the crank
    for h, g in ((3, .06), (6, .22), (12, .08), (7, .03), (11, .025), (19, .02*bright), (31, .014*bright)): out += g*np.sin(TAU*round(h*whole)/n*np.arange(n)+r.uniform(0, 6))
    air = shape(noise(n, seed+1), chain(high(300), low(2600*bright, 1))); air /= air.std(); out += .035*bright*air*(1+.5*np.sin(TAU*fires*np.arange(n)/n))
    out = shape(out, chain(high(32), peak(95, 1.2, 1.8), peak(420, 1.5, 1.5), peak(1500, 1.4, 1.3*bright), low(5200, 1.3))); return np.tanh(1.3*out/np.std(out)/3)


BANDS = (20, 60, 120, 250, 500, 1000, 2000, 4000, 11000)
CAB = (-33, -24, -31, -40, -43, -49, -53, -56)                                  # dB in each band inside a moving lounge: average of a ride video
def match(x, want=CAB, most=14):
    """Smooth equalizer that brings the band levels to the measured ones."""
    f = np.fft.rfftfreq(len(x), 1/SR); P = np.abs(np.fft.rfft(x))**2; have = np.array([10*np.log10(P[(f >= a) & (f < b)].sum()+1e-9) for a, b in zip(BANDS, BANDS[1:])]); d = np.array(want)-have; d -= d[1]; c = np.sqrt(np.array(BANDS[:-1])*np.array(BANDS[1:]))
    return shape(x, lambda q: 10**(np.interp(np.log(q), np.log(c), np.clip(d, -most, most))/20)*high(24)(q))


def soften(x, fc, wet, loop, seed=200):
    """Takes the raw edge off: rolls off the highs, evens out sharp peaks and adds a short, dark reflection like a body panel or a cab. Loops stay seamless."""
    top = np.max(np.abs(x)); pad = 0 if loop else int(.15*SR); y = np.r_[x, np.zeros(pad)]; n = len(y)
    y = shape(y, chain(low(fc, 1), low(fc*2.2, 1))); y = np.tanh(1.5*y/np.max(np.abs(y)))
    m = min(n, int(.14*SR)); ir = noise(m, seed)*np.exp(-t(m)/.028)*np.minimum(1, t(m)/.004); ir /= np.sqrt((ir**2).sum()); r = np.fft.irfft(np.fft.rfft(y)*np.fft.rfft(ir, n), n); r = shape(r, low(900, 1))
    y = y+wet*r; y = y if loop else y*np.minimum(1, (n-np.arange(n))/(.03*SR)); return norm(y, top)
SOFT = dict(engine=(750, .45), road=(700, .3), generator=(600, .2), air_brake=(2600, .35), lift=(1100, .35), door=(1500, .4), canopy=(1400, .35), wiper=(1300, .3), backup=(1900, .3), click=(3200, .25), blinker=(2400, .25))


def tick(freqs, decay, seed, dur=.05, click=.5):
    n = int(dur*SR); x = t(n); r = rng(seed); return sum(np.exp(-x/decay)*np.sin(TAU*f*x) for f in freqs)/len(freqs)+click*np.exp(-x/(decay*.3))*r.standard_normal(n)
def hiss(dur, a, d, seed, lo=900, hi=9000):
    n = int(dur*SR); return shape(noise(n, seed), chain(high(lo), low(hi)))*env(n, a, d)
def thud(seed, f=62, dur=.6):
    n = int(dur*SR); x = t(n); return np.exp(-x/.07)*np.sin(TAU*(f*x+6*(1-np.exp(-x/.02))/TAU))+.35*shape(noise(n, seed), low(700))*np.exp(-x/.03)*4+.12*shape(noise(n, seed+1), chain(high(900), low(3000)))*np.exp(-x/.018)*4
def whine(dur, parts, seed, wob=.004):
    """Steady machine tone: frequencies are rounded so that the loop closes."""
    n = int(dur*SR); x = np.arange(n)/n; r = rng(seed); return sum(g*np.sin(TAU*(round(f*dur)*x)+wob*f*dur/6*np.sin(TAU*3*x)/3+r.uniform(0, 6)) for f, g in parts)
def beep(f, on, period, n=1, harm=(1, .35, .2)):
    m = int(period*n*SR); out = np.zeros(m); k = int(on*SR); x = t(k); w = np.minimum(1, np.minimum(x/.006, (on-x)/.012)); b = sum(h*np.sin(TAU*f*(i*2+1)*x) for i, h in enumerate(harm))*np.clip(w, 0, 1)
    for i in range(n): place(out, b, i*period)
    return out


def build():
    S = {}
    # engines: two speeds for each, blended and pitched by the simulator. The Mobile Lounge has two engines, so two slightly different ones run together
    for v, cyl, seed in (('pm', 6, 10), ('ml', 6, 40)):
        for nm, hz, fires, hard, br in (('idle', 75, 312, .55, .8), ('run', 112, 480, .42, 1.2)):
            a = diesel(hz, cyl, seed, fires, hard, br)
            if v == 'ml': b = diesel(hz*(fires+6)/fires, cyl, seed+5, fires+6, hard, br); m = min(len(a), len(b)); a = np.interp(np.arange(m), np.linspace(0, m, len(a), False), a)+.8*np.interp(np.arange(m), np.linspace(0, m, len(b), False), b)
            S[f'{v}_engine_{nm}'] = norm(a, .85); S[f'{v}_engine_{nm}_in'] = norm(match(a), .8)
    # generator: a steady 60 and 120 Hz hum heard in both videos, parked and driving
    n = 4*SR; w = shape(noise(n, 15), chain(high(200), low(1500))); w /= w.std(); g = whine(4, [(60, 1), (120, .75), (180, .16), (240, .12), (360, .06), (30, .10)], 16, 0); S['generator_in'] = norm(g+.03*w, .6); S['generator'] = norm(g+.4*whine(4, [(240, .3), (360, .4), (720, .2), (1080, .12)], 17, 0)+.16*w, .6)
    n = int(1.9*SR); x = t(n); cr = np.zeros(n)                                                             # starter: whining motor against compression, then the first firings
    lug = 1+.30*np.sin(TAU*8.5*x); cr += .35*np.sin(TAU*np.cumsum(205*lug*np.minimum(1, x/.15))/SR)+.16*np.sin(TAU*np.cumsum(615*lug)/SR)+.10*shape(noise(n, 3), chain(high(700), low(3500)))*lug
    cr *= np.clip((1.62-x)/.08, 0, 1)*np.minimum(1, x/.02); fire = np.zeros(n)
    for at in (1.02, 1.21, 1.36, 1.47, 1.56, 1.64, 1.71, 1.78, 1.84): place(fire, thud(int(at*100), 70, .12), at)
    S['engine_start'] = norm((cr+.7*fire)*np.clip((1.9-x)/.12, 0, 1), .85)
    n = int(1.6*SR); st = np.zeros(n)
    for i, at in enumerate(np.cumsum(np.linspace(.045, .15, 11))): place(st, thud(80+i, 70-2*i, .2)*(.9-.075*i), at-.045)
    st += .06*shape(noise(n, 9), chain(high(500), low(2500)))*env(n, .01, .5)*3; S['engine_stop'] = norm(st, .7)
    # driving
    n = 4*SR; road = shape(noise(n, 20), chain(high(38), low(260, 1.2), peak(74, 2, 2.2))); road /= road.std(); lug = .22*np.sin(TAU*188*np.arange(n)/n)+.12*np.sin(TAU*376*np.arange(n)/n); S['road'] = norm(road*(1+.18*np.sin(TAU*5*np.arange(n)/n))+lug, .75)
    a = hiss(1.1, .012, .22, 30, 1200, 11000); place(a, .5*thud(31, 90, .2), 0); S['air_brake'] = norm(a, .6)
    # lift. Plane-Mate: electric motors on screws. Mobile Lounge: hydraulic pump (the type of drive is an assumption for the sound only)
    S['pm_lift'] = norm(whine(4, [(58, .5), (116, .45), (174, .2), (348, .30), (696, .22), (1044, .10), (1392, .05)], 50)+.05*shape(noise(4*SR, 51), chain(high(200), low(1800)))*3, .6)
    S['ml_lift'] = norm(whine(4, [(98, .5), (196, .3), (294, .22), (882, .28), (1764, .10)], 55)+.10*shape(noise(4*SR, 56), chain(high(500), low(4200)))*3, .6)
    a = np.zeros(int(.9*SR)); place(a, thud(60, 48, .8), 0); place(a, .3*tick((310, 540), .05, 61, .3), .03); S['lift_stop'] = norm(a, .7)
    # doors and canopy
    n = 2*SR; slide = shape(noise(n, 70), chain(high(180), low(1400), peak(520, 2, 2))); slide /= slide.std(); S['door_move'] = norm(slide*(1+.35*np.sin(TAU*9*np.arange(n)/n))*.25+.35*whine(2, [(141, .5), (282, .3), (564, .12)], 71), .45)
    a = np.zeros(int(.8*SR)); place(a, thud(75, 84, .4), 0); place(a, .45*tick((420, 730, 1180), .04, 76, .25), .012); place(a, .18*hiss(.6, .01, .15, 77), .05); S['door_thud'] = norm(a, .7)
    n = 3*SR; cloth = shape(noise(n, 80), chain(high(300), low(3200))); cloth /= cloth.std(); fold = np.zeros(n)
    for i in range(14): place(fold, hiss(.2, .02, .05, 82+i, 300, 3000), i*3/14*.985)
    S['canopy_move'] = norm(.05*cloth+.6*fold/np.abs(fold).max()*.5+.4*whine(3, [(87, .5), (174, .35), (522, .14)], 81), .5)
    # cab
    S['click'] = norm(tick((1900, 3100), .004, 90, .06, .8), .5); n = int(.75*SR); a = np.zeros(n); place(a, tick((1450, 2600), .006, 91), 0); place(a, .7*tick((1050, 2100), .007, 92), .4); S['blinker'] = norm(a, .4)
    S['backup'] = norm(beep(1150, .5, 1.0), .5); a = np.zeros(int(1.4*SR)); x = t(int(1.2*SR)); place(a, sum(g*np.exp(-x/d)*np.sin(TAU*f*x) for f, g, d in ((660, 1, .35), (1320, .4, .2), (1985, .2, .1))), 0); S['lift_chime'] = norm(a*np.clip((1.4-t(len(a)))/.05, 0, 1), .45)
    n = int(1.5*SR); x = np.arange(n)/n; w = shape(noise(n, 95), chain(high(250), low(1500))); w /= w.std(); a = w*.2*np.abs(np.sin(TAU*x))**1.5+.18*whine(1.5, [(110, .5), (220, .25)], 96)
    for at in (.0, .75): place(a, .5*tick((190, 330), .02, 97, .12, .3), at)
    S['wiper'] = norm(a, .4); return S


if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True); LOOPS = ('engine_idle', 'engine_run', '_idle_in', '_run_in', 'generator', 'road', '_lift', '_move', 'blinker', 'backup', 'lift_chime', 'wiper'); bad = 0
    for k, x in build().items():
        fc, wet = next(v for q, v in SOFT.items() if q in k); x = soften(x, fc*(.8 if k.endswith('_in') else 1), wet, any(q in k for q in LOOPS))
        d = rng(1).random(len(x))-rng(2).random(len(x)); y = np.clip(np.round(x*32767+d), -32768, 32767).astype('<i2')
        with wave.open(f'{out}/iadml_{k}.wav', 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(y.tobytes())
        loop = any(q in k for q in LOOPS); seam = abs(int(y[0])-int(y[-1]))/max(1, np.percentile(np.abs(np.diff(y.astype(int))), 99.9)); ok = np.isfinite(x).all() and np.abs(y).max() < 32000 and (not loop or seam < 1.6); bad += not ok
        f = np.fft.rfftfreq(len(x), 1/SR); P = np.abs(np.fft.rfft(x))**2; print('ok  ' if ok else 'FAIL', f'{k:20s} {len(x)/SR:5.2f} s  peak {np.abs(x).max():.2f}  rms {np.sqrt((x**2).mean()):.3f}  center {(f*P).sum()/P.sum():6.0f} Hz', f' seam {seam:.2f}' if loop else '')
    sys.exit(bad > 0)
