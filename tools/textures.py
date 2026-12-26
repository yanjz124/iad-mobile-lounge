"""Procedural PBR texture generator for the lounge models.
Outputs PNG previews: *_ALBD, *_COMP (R=AO, G=roughness, B=metallic), *_NORM (DirectX), *_EMIS."""
import sys, os, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(626)
FB = "C:/Windows/Fonts/arialbd.ttf"

def noise(h, w, cells, octaves=4, seed=0, tile=True, aspect=1.0):
    r = np.random.default_rng(seed); out = np.zeros((h, w), np.float32); amp = 1.0; tot = 0
    for o in range(octaves):
        cy = max(1, int(cells * 2**o)); cx = max(1, int(cells * aspect * 2**o))
        g = r.random((cy, cx), np.float32)
        y = np.arange(h) * cy / h; x = np.arange(w) * cx / w
        y0 = y.astype(int); x0 = x.astype(int); fy = y - y0; fx = x - x0
        fy = (fy*fy*(3-2*fy))[:, None]; fx = (fx*fx*(3-2*fx))[None, :]
        y1 = (y0+1) % cy; x1 = (x0+1) % cx; y0 %= cy; x0 %= cx
        out += amp*((g[y0][:, x0]*(1-fx)+g[y0][:, x1]*fx)*(1-fy)+(g[y1][:, x0]*(1-fx)+g[y1][:, x1]*fx)*fy)
        tot += amp; amp *= 0.5
    return out / tot

def blur(a, r):
    if not r: return a
    k = np.exp(-.5*(np.arange(-int(3*r+1), int(3*r+2))/r)**2); k /= k.sum(); n = len(k)//2; a = a.astype(np.float32); out = np.zeros_like(a)
    for i, w in enumerate(k): out += w*np.roll(a, i-n, 0)
    a = out; out = np.zeros_like(a)
    for i, w in enumerate(k): out += w*np.roll(a, i-n, 1)
    return out
def normal(hgt, pxm, wrap=True):
    """height in meters, pxm = (px per m in u, px per m in v)"""
    dx = (np.roll(hgt, -1, 1)-np.roll(hgt, 1, 1))*0.5*pxm[0]; dy = (np.roll(hgt, -1, 0)-np.roll(hgt, 1, 0))*0.5*pxm[1]
    if not wrap: dx[:, [0, -1]] = 0; dy[[0, -1]] = 0
    n = np.stack([-dx, -dy, np.ones_like(dx)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return n
def save(name, alb, rough, metal, ao, nrm, emis=None, alpha=None):
    a8 = (np.clip(alb, 0, 1)*255+.5).astype(np.uint8)
    if alpha is not None: a8 = np.dstack([a8, (np.clip(alpha, 0, 1)*255+.5).astype(np.uint8)])
    Image.fromarray(a8).save(f"{OUT}/{name}_ALBD.png")
    Image.fromarray((np.clip(np.dstack([ao, rough, metal]), 0, 1)*255+.5).astype(np.uint8)).save(f"{OUT}/{name}_COMP.png")
    Image.fromarray(((nrm*0.5+0.5)*255+.5).astype(np.uint8)).save(f"{OUT}/{name}_NORM.png")
    if emis is not None: Image.fromarray((np.clip(emis, 0, 1)*255+.5).astype(np.uint8)).save(f"{OUT}/{name}_EMIS.png")
    print("tex", name, a8.shape)
def col(h, w, c): return np.ones((h, w, 3), np.float32)*np.array(c, np.float32)
def mix(a, b, m): return a*(1-m[..., None])+np.asarray(b, np.float32)*m[..., None]
def full(h, w, v): return np.full((h, w), v, np.float32)

# ---------------------------------------------------------------- tiling materials
def paint_white(n=1024, tile=2.0, base=(.80, .80, .775), wear=1.0):
    """Plain painted sheet: hardly any color change, a little orange peel, thin scuffs."""
    p = n/tile; w = noise(n, n, 3, 4, 1); st = np.clip(noise(n, n, 3, 5, 3, aspect=20)*2.2-1.35, 0, 1); sc = np.clip((noise(n, n, 90, 2, 5, aspect=.15)-.80)*9, 0, 1)*np.clip(noise(n, n, 5, 3, 6)*2.4-1.3, 0, 1)
    a = col(n, n, base)*(.985+.03*noise(n, n, 24, 3, 4)[..., None]); a = mix(a, (.62, .58, .50), wear*(.10*w+.16*st)); a = mix(a, (.45, .43, .40), wear*.45*sc)
    save("PAINT_WHITE", a, .34+.10*w+.12*st+.15*sc, full(n, n, 0), full(n, n, 1), normal((noise(n, n, 140, 2, 7)-.5)*.00016+(w-.5)*.002-sc*.0002, (p, p)))
def roof(n=1024, tile=2.8, base=(.80, .80, .775), wear=1.0):
    """Roof sheets: a riveted joint every 1.4 m, with the tan soot that settles there."""
    p = n/tile; y, x = np.mgrid[0:n, 0:n].astype(np.float32); q = n//2; d = np.abs((y % q)-q/2); seam = np.exp(-(d/1.3)**2); c = (x+5) % 12-6; riv = np.clip(1.15-(((y % q)-q/2-9)**2+c**2)/4.6, 0, 1)+np.clip(1.15-(((y % q)-q/2+9)**2+c**2)/4.6, 0, 1)
    cl = noise(n, n, 4, 5, 311); st = np.clip(noise(n, n, 3, 5, 312, aspect=.08)*2-.8, 0, 1); a = col(n, n, base)*(.98+.04*noise(n, n, 20, 3, 313)[..., None]); a = mix(a, (.56, .47, .37), wear*np.clip(.26+.48*cl*st+.16*cl, 0, 1)); a = mix(a, (.34, .31, .27), .6*seam+.18*np.clip(blur(riv, 1.2), 0, 1))
    save("ROOF", a, .46+.22*cl, full(n, n, 0), 1-.4*seam, normal(riv*.0014-seam*.0014, (p, p)))
def metal_dark(name, c, seed, n=1024, tile=1.5, metallic=.25, grime=.6, chips=1):
    p = n/tile; w = noise(n, n, 6, 6, seed); g = np.clip(noise(n, n, 4, 5, seed+1)*2-.8, 0, 1)
    chip = np.clip((noise(n, n, 60, 3, seed+2)-.70)*14, 0, 1)*np.clip(noise(n, n, 5, 3, seed+3)*2-.7, 0, 1)*chips
    h = (w-.5)*.0025-chip*.0004+(noise(n, n, 160, 2, seed+4)-.5)*.0003
    a = col(n, n, c)*(0.93+.14*w[..., None]); a = mix(a, (.13, .115, .095), grime*g*.75); a = mix(a, (.30, .20, .13), chip*.7)
    save(name, a, np.clip(.50+.24*g+.08*w, 0, 1), metallic*(1-g)+chip*.2, 1-.15*g, normal(h, (p, p)))
def rubber(n=512):
    w = noise(n, n, 10, 5, 31); d = np.clip(noise(n, n, 4, 5, 33)*1.8-.7, 0, 1)
    a = mix(col(n, n, (.032, .031, .030))*(0.8+.4*w[..., None]), (.20, .175, .145), .38*d)
    save("RUBBER", a, .80+.15*d, full(n, n, 0), full(n, n, 1), normal((w-.5)*.002+(noise(n, n, 100, 2, 35)-.5)*.0006, (n, n)))
def bellows(n=512):
    w = noise(n, n, 6, 6, 41); weave = (np.sin(np.arange(n)*2*np.pi/8)[None]*np.sin(np.arange(n)*2*np.pi/8)[:, None])
    a = col(n, n, (.115, .117, .12))*(0.85+.3*w[..., None]); a = mix(a, (.24, .225, .20), .30*np.clip(noise(n, n, 4, 5, 43)*2-.9, 0, 1))
    save("CANOPY", a, .72+.15*w, full(n, n, 0), full(n, n, 1), normal(weave*.0003+(w-.5)*.012, (n, n)))
def vinyl_black(n=1024):
    """Glossy black vinyl pulled around a pad: tight creases that run mostly one way, gray where it is worn."""
    h = full(n, n, 0)
    for i, (c, asp) in enumerate(((3, .5), (5, 2.2), (9, .6))): q = noise(n, n, c, 3, 440+i, aspect=asp); h += np.exp(-((q-.5)/.030)**2)*(.0050, .0036, .0020)[i]*np.clip(noise(n, n, 3, 3, 450+i)*2.6-.9, 0, 1)
    w = noise(n, n, 6, 5, 446); d = np.clip(noise(n, n, 5, 5, 447)*2-.95, 0, 1); a = col(n, n, (.075, .077, .080))*(.85+.3*w[..., None]); a = mix(a, (.21, .20, .185), .40*d); a = mix(a, (.17, .17, .17), np.clip(h/.006, 0, 1)*.35)
    save("VINYL", a, .36+.22*d+.08*w, full(n, n, 0), full(n, n, 1), normal(blur(h, 1.4)+(w-.5)*.008, (n, n)))
def grease(n=512):
    """Dark lift column with upright streaks of grease."""
    s = noise(n, n, 2, 5, 461, aspect=40); w = noise(n, n, 5, 5, 462); a = col(n, n, (.105, .105, .100))*(.8+.4*w[..., None]); a = mix(a, (.035, .032, .028), np.clip(s*2.4-1, 0, 1)*.8); a = mix(a, (.25, .24, .22), np.clip(noise(n, n, 2, 5, 463, aspect=60)*2.4-1.5, 0, 1)*.6)
    save("GREASE", a, .34+.3*w-.1*s, full(n, n, .35), full(n, n, 1), normal((s-.5)*.0012, (n/1.5, n/1.5)))
def alu(n=512):
    b = noise(n, n, 6, 6, 51, aspect=.12); w = noise(n, n, 5, 4, 52)
    a = col(n, n, (.62, .63, .63))*(0.94+.1*b[..., None]); a = mix(a, (.42, .40, .37), .16*np.clip(w*2-.9, 0, 1))
    save("ALUMINUM", a, .33+.10*w, full(n, n, .92), full(n, n, 1), normal((b-.5)*.0006, (n, n)))
def floor(n=1024):
    """Red loop carpet, a little darker and flatter where people walk."""
    y, x = np.mgrid[0:n, 0:n].astype(np.float32); lp = .5+.5*np.sin(x*2*np.pi/8)*np.sin(y*2*np.pi/8+np.pi*(np.floor(x/8) % 2)); sp = noise(n, n, 200, 2, 61); w = noise(n, n, 4, 4, 62)
    a = col(n, n, (.43, .105, .095))*(.62+.42*lp[..., None]*.8+.34*sp[..., None])*(.90+.16*w[..., None]); a = mix(a, (.20, .07, .065), .30*np.clip(w*2-1, 0, 1))
    save("FLOOR", a, .90+.06*sp, full(n, n, 0), .72+.28*lp, normal(lp*.0016+sp*.0012, (n, n)))
def vinyl(n=512):
    """Black upholstery with fine grain and soft creases."""
    g = noise(n, n, 110, 2, 71); w = noise(n, n, 5, 4, 72); cr = np.abs(noise(n, n, 7, 3, 73)-.5); cr = np.exp(-(cr/.012)**2)*np.clip(w*2-1.1, 0, 1)*.25
    a = col(n, n, (.105, .108, .112))*(.92+.14*w[..., None]); a = mix(a, (.19, .185, .18), .30*np.clip(noise(n, n, 9, 4, 74)*2-1.1, 0, 1))
    save("SEAT", a, .56+.10*w+.05*g, full(n, n, 0), full(n, n, 1), normal((g-.5)*.0004-cr*.0007+(w-.5)*.003, (n/.8, n/.8)))
def lining(n=1024):
    """Off-white laminate: almost flat, a few faint scuffs."""
    g = noise(n, n, 160, 2, 81); w = noise(n, n, 3, 3, 82); sc = np.clip((noise(n, n, 70, 2, 83, aspect=.2)-.82)*9, 0, 1)*np.clip(noise(n, n, 4, 3, 84)*2.4-1.4, 0, 1)
    a = col(n, n, (.735, .725, .69))*(.985+.03*w[..., None]); a = mix(a, (.50, .48, .44), .30*sc); save("LINING", a, .57+.06*g+.12*sc, full(n, n, 0), full(n, n, 1), normal((g-.5)*.00012+(w-.5)*.0012, (n/2, n/2)))
def fabric(n=512):
    """Gray woven wall covering."""
    y, x = np.mgrid[0:n, 0:n].astype(np.float32); th = .5+.5*np.sin(y*2*np.pi/8+1.2*np.sin(x*2*np.pi/64))*np.cos(x*2*np.pi/16); sp = noise(n, n, 130, 2, 91, aspect=.35); w = noise(n, n, 4, 3, 92)
    a = col(n, n, (.56, .555, .54))*(.84+.12*th[..., None]+.16*sp[..., None])*(.96+.08*w[..., None]); save("FABRIC", a, .88+.06*sp, full(n, n, 0), .85+.15*th, normal(th*.00012+sp*.00014, (n/.35, n/.35)))

# ---------------------------------------------------------------- unique body sides
def side_planemate(L, z0, z1, windows, tall, paint=None, wear=1.0):
    """Flat riveted sheets: a double row of rivets on the joint between every two windows, rows above and below the windows, a smooth skirt. Read from the photos of 663 OR and 670 IN."""
    W, H = 8192, 1024; pu, pv = W/L, H/(z1-z0); Y = lambda z: (z1-z)*pv; panels = []; ru, rv = .0062*pu, .0062*pv; pitch = .042
    for side in ('R', 'L'):
        X = (lambda s: (L-s)*pu) if side == 'R' else (lambda s: s*pu)          # s = distance from the front end. R side: u grows toward the front
        y, x = np.mgrid[0:H, 0:W].astype(np.float32); riv = full(H, W, 0); seam = full(H, W, 0); sk = z0+.35
        mids = [1.66]+[(p[1]+q[0])/2 for p, q in zip(windows, windows[1:])]+[windows[-1][1]+.22, L-.38]
        def dots(cx=None, cy=None, y0=0, y1=H):                               # one row of rivet heads, standing or lying
            nonlocal riv
            if cx is not None: i0, i1 = int(cx-ru*2)-1, int(cx+ru*2)+2; s_ = np.s_[int(y0):int(y1), max(0, i0):i1]; dy = (y[s_]+pitch*pv/2) % (pitch*pv)-pitch*pv/2; dx = x[s_]-cx
            else: j0, j1 = int(cy-rv*2)-1, int(cy+rv*2)+2; s_ = np.s_[max(0, j0):j1, :]; dx = (x[s_]+pitch*pu/2) % (pitch*pu)-pitch*pu/2; dy = y[s_]-cy
            riv[s_] = np.maximum(riv[s_], np.sqrt(np.clip(1-(dx/ru)**2-(dy/rv)**2, 0, 1)))
        for s in mids:
            cx = X(s); i = slice(max(0, int(cx)-8), int(cx)+9); seam[:int(Y(sk)), i] = np.maximum(seam[:int(Y(sk)), i], np.exp(-((x[:int(Y(sk)), i]-cx)/1.5)**2)); [dots(cx=cx+q*.020*pu, y0=Y(z1-.10), y1=Y(sk+.02)) for q in (-1, 1)]
        for z in (z1-.115, windows[0][3]+.10, sk+.03): dots(cy=Y(z))
        seam = np.maximum(seam, np.exp(-((y-Y(sk))/1.7)**2)*1.0)
        for s in (2.55, 5.95, 9.3, 12.4): cx = X(s); i = slice(int(cx)-8, int(cx)+9); j = slice(int(Y(sk)), H); seam[j, i] = np.maximum(seam[j, i], np.exp(-((x[j, i]-cx)/1.5)**2))
        for (a, b, wz0, wz1) in windows+[tall]:                             # no rivets below the frames, one row of screws around each of them
            m = .10 if (a, b) == tall[:2] else .034; xa, xb = sorted((X(a-m), X(b+m))); i = np.s_[int(Y(wz1+m)):int(Y(wz0-m)), int(xa):int(xb)]; riv[i] = 0; seam[i] = 0
            if (a, b) != tall[:2]:                                             # small screws around the thin frame
                for t in np.arange(0, 1.001, 1/7): [riv.__setitem__(np.s_[int(Y(zz)-rv):int(Y(zz)+rv), int(X(ss)-ru):int(X(ss)+ru)], .8) for ss, zz in ((a-.043+(b-a+.086)*t, wz1+.043), (a-.043+(b-a+.086)*t, wz0-.043), (a-.043, wz0-.043+(wz1-wz0+.086)*t), (b+.043, wz0-.043+(wz1-wz0+.086)*t))]
        cl = noise(H, W, 3, 5, 106, aspect=6); fine = noise(H, W, 24, 3, 103, aspect=6); streak = np.clip(noise(H, W, 2, 5, 104+(side == 'L'), aspect=220)*2.2-1.25, 0, 1)
        a = (paint((L-x/pu) if side == 'R' else x/pu, z1-y/pv) if paint else col(H, W, (.815, .81, .78)))*(.985+.03*fine[..., None]); zr = y/H
        drip = full(H, W, 0)
        for (wa, wb, wz0, wz1) in windows+[tall]:
            xa, xb = sorted((X(wa), X(wb))); i = np.s_[int(Y(wz0-.03)):int(Y(wz0-.85)), int(xa):int(xb)]; drip[i] = np.exp(-(y[i]-Y(wz0-.03))/(.24*pv))*streak[i]
        top = np.exp(-y/(.10*pv)); low = np.clip((zr-.80)/.20, 0, 1)**1.5; under = np.exp(-np.abs(y-Y(sk)-3)/(.03*pv))
        sm = np.clip((noise(H, W, 9, 4, 107+(side == 'L'), aspect=3)-.72)*6, 0, 1)*np.clip(noise(H, W, 60, 2, 109, aspect=5)*2-.7, 0, 1)        # patches of scraped paint
        a = mix(a, (.66, .52, .39), np.clip(wear*(.62*top*(.45+cl)+.22*low*cl+.07*cl), 0, .7)); a = mix(a, (.50, .43, .34), np.clip(wear*(.55*drip+.11*streak+.34*under*cl), 0, .6)); a = mix(a, (.52, .49, .44), wear*.38*sm)
        halo = np.clip(blur(riv, 2.2)*1.6, 0, 1); a = mix(a, (.42, .39, .34), .78*seam+.34*halo*(1-riv)+.16*riv)
        h = riv*.0016-seam*.0016+(noise(H, W, 5, 3, 101 if side == 'R' else 102, aspect=5)-.5)*.0045
        panels.append((a, np.clip(.30+.10*cl+.22*drip+.20*top*cl+.12*seam+.25*sm, 0, 1), full(H, W, 0), np.clip(1-.55*seam-.22*halo*(1-riv), 0, 1), normal(h, (pu, pv), False)))
    save("PM_SIDE", *[np.concatenate([panels[0][i], panels[1][i]], 0) for i in range(5)])

def side_lounge(L, z0, z1, windows, paint=None, wear=1.0):
    """Fluted sheets painted silver white, smooth between the windows and on the slanted plate at each lower corner. Read from the photos of 639 T, 628 I and the 2008 side view."""
    W, H = 8192, 1024; pu, pv = W/L, H/(z1-z0); Y = lambda z: (z1-z)*pv; y, x = np.mgrid[0:H, 0:W].astype(np.float32); wz0, wz1 = windows[0][2], windows[0][3]; X = lambda s: s*pu
    band = (y > Y(wz1+.06)) & (y < Y(wz0-.06)) & (x > X(L-windows[-1][1]-.05)) & (x < X(L-windows[0][0]+.05)); S = x/pu; Zm = z1-y/pv; plate = full(H, W, 0) > 1
    plate |= (L-S < .12+(5.02-Zm)*.82) & (Zm < 5.02) & (L-S < 1.70)                        # slanted smooth plate at the front end, as on 626, 628 and 639
    smooth = band | plate; pitch = .0385*pv; ph = (y/pitch) % 1.0; prof = np.where(ph < .66, np.sin(np.pi*ph/.66)**.55, 0); flute = blur(prof*(~smooth), .6)
    edge = np.clip(np.abs(blur(smooth.astype(np.float32), 1.6)-.5), 0, .5); edge = np.exp(-(edge/.16)**2)*(blur(smooth.astype(np.float32), 1.6) > .02); seam = full(H, W, 0)
    for s in (L-5.08, L-8.48, L-11.87): seam = np.maximum(seam, np.exp(-((x-s*pu)/1.4)**2)*(.35+.65*band))
    for i in range(6): s = 1.6+i*(L-3.2)/5; k = np.s_[int(Y(z0+.36)):int(Y(z0+.28)), int(X(s-.12)):int(X(s+.12))]; seam[k] = np.maximum(seam[k], (np.abs(((x[k]-X(s)) % (.08*pu))-.04*pu) < 2.2)*.9)     # small drain slots
    cl = noise(H, W, 3, 5, 202, aspect=6); st = np.clip(noise(H, W, 2, 5, 203, aspect=200)*2.2-1.3, 0, 1); low = np.clip((y/H-.72)/.28, 0, 1); fine = noise(H, W, 30, 3, 204, aspect=6)
    a = (paint(S, Zm) if paint else col(H, W, (.735, .745, .745)))*(.975+.05*fine[..., None])
    if not paint: a = mix(a, (.80, .80, .785), smooth*.7)
    groove = (1-prof)*(~smooth); a = mix(a, (.40, .39, .37), np.clip(groove*.50*(.75+.5*cl), 0, .7)); a = mix(a, (.52, .47, .40), np.clip(wear*(.40*low*cl+.22*st+.09*cl), 0, .6)); a = mix(a, (.26, .25, .24), .75*np.clip(seam+edge*.75, 0, 1))
    h = flute*.0070-seam*.0015-edge*.0018+(noise(H, W, 4, 3, 201, aspect=5)-.5)*.0050*smooth
    save("ML_SIDE", a, np.clip(.36+.16*cl+.12*st+.10*groove, 0, 1), np.where(smooth, .04, .22)*(1-.4*cl), np.clip(1-.42*groove-.4*seam-.35*edge, 0, 1), normal(h, (pu, pv), False))

# ---------------------------------------------------------------- decals (alpha) and cab console
def decals(num_pm, code_pm, num_ml, code_ml, ink=(118, 12, 17), red_ml='', size=2048, clean=False):
    W = H = 2048; im = Image.new('RGBA', (W, H), (255, 255, 255, 0)); d = ImageDraw.Draw(im); f = lambda s: ImageFont.truetype(FB, s); red = (*ink, 255); wh = (232, 232, 226, 255)
    im.paste((225, 225, 220, 0), (0, 0, 1024, 512)); d.text((512, 256), num_ml, wh, f(420), anchor='mm')      # A 0..1024 x 0..512  ML number
    d.text((1280, 256), code_ml, wh, f(420), anchor='mm')                                                      # B 1024..1536 x 0..512 ML letter
    d.text((1792, 170), num_pm, red, f(190), anchor='mm'); d.text((1792, 350), code_pm, red, f(190), anchor='mm')  # C 1536..2048 x 0..512 PM number
    for i, t in enumerate(("CAUTION", "FOLDING", "STAIRS")): d.text((256, 562+i*76), t, red, f(74), anchor='mm')  # D 0..512 x 512..768
    d.text((768, 640), code_pm, red, f(250 if len(code_pm) < 3 else 185), anchor='mm')                                                      # E 512..1024 x 512..768 tower
    d.rectangle((1032, 1416, 1272, 1848), fill=(214, 132, 20, 255)); d.rectangle((1032, 1416, 1272, 1492), fill=(172, 24, 22, 255))      # F 1024..1280 x 1408..1856 warning sign: the words on the real one cannot be read in the photos, so there are only lines
    d.polygon([(1152, 1512), (1072, 1652), (1232, 1652)], outline=(20, 20, 20, 255), width=9); d.text((1152, 1606), "!", (20, 20, 20, 255), f(84), anchor='mm')
    for y0, x0, x1, c in ((1440, 1062, 1242, (222, 200, 170, 255)), (1460, 1082, 1222, (222, 200, 170, 255)), (1690, 1062, 1242, (60, 40, 15, 255)), (1716, 1072, 1232, (60, 40, 15, 255)), (1742, 1062, 1242, (60, 40, 15, 255)), (1786, 1080, 1224, (60, 40, 15, 255)), (1812, 1062, 1242, (60, 40, 15, 255))): d.rectangle((x0, y0, x1, y0+10), fill=c)
    d.text((512, 1476), 'CAUTION', red, f(100), anchor='mm'); d.text((512, 1596), 'KEEP 50 FEET BACK', red, f(98), anchor='mm')                      # K 0..1024 x 1408..1664 center of the rear, as on 656
    for i in range(24):                                                                                        # L 1280..2048 x 1424..1552 black and yellow checks
        for j in range(4): d.rectangle((1280+i*32, 1424+j*32, 1311+i*32, 1455+j*32), fill=(24, 24, 24, 255) if (i+j) % 2 else (206, 164, 28, 255))
    rs = np.random.default_rng(39)                                                                             # M 1280..2048 x 1568..1792 black rubber scuffs
    for _ in range(0 if clean else 170): x0 = rs.uniform(1290, 1960); y0 = 1575+rs.beta(1.1, 3.2)*200; ln = rs.uniform(8, 90); d.line((x0, y0, min(2036, x0+ln), y0+rs.uniform(-5, 5)), fill=(34, 32, 30, int(rs.uniform(60, 220))), width=int(rs.integers(2, 9)))
    for i in range(0 if clean else 8): d.rectangle((1280+i*96, 512, 1280+i*96+95, 767), fill=((168, 18, 20, 255) if i % 2 == 0 else (225, 225, 225, 255)))           # G 1280..2048 reflective tape
    d.text((256, 1024), red_ml, (158, 16, 26, 255), f(480), anchor='mm')                                       # H 0..512 x 768..1280 ML red side letter
    d.text((256, 1322), '' if clean else 'STAND CLEAR', (200, 204, 200, 255), f(66), anchor='mm')                           # J 0..512 x 1280..1408 lettering below the cab
    for y0, t in ((768, f'{num_pm} {code_pm}'), (1056, f'{num_ml} {code_ml}')):                                 # I 768..1792 x 768..1024 and 1056..1312 plate in the cab
        d.rectangle((768, y0, 1791, y0+255), fill=(22, 22, 23, 255)); d.text((1280, y0+128), t.strip(), (200, 200, 190, 255), f(170), anchor='mm')
    arr = np.asarray(im, np.float32)/255; al = arr[..., 3]*(.86+.14*(noise(H, W, 60, 3, 301) > .33))
    if size < H:                                                      # liveries carry a smaller copy, averaged with the alpha as weight
        n = H//size; a = arr[..., :3]*al[..., None]; q = lambda m: m.reshape(size, n, size, n, -1).mean((1, 3)); s = q(al); rgb = q(a)/np.maximum(s, 1e-4); flat = q(arr[..., :3])
        arr = np.where(s > 1e-3, rgb, flat); al = s[..., 0]; H = W = size
    rgb = arr[..., :3].copy(); have = al > .02                       # spread the ink color into the clear pixels, or the lettering turns pale at a distance
    for r in (1, 2, 4, 8, 16, 32):
        for ax in (0, 1):
            for sh in (-r, r): m = np.roll(have, sh, ax) & ~have; rgb[m] = np.roll(rgb, sh, ax)[m]; have = have | m
    save("DECALS", rgb, full(H, W, .5), full(H, W, 0), full(H, W, 1), np.dstack([full(H, W, 0), full(H, W, 0), full(H, W, 1)]), alpha=al)

BUTTONS = ["FWD/REV", "RAISE", "LOWER", "CAB DOORS", "REAR DOORS", "CANOPY", "HEAD LT", "BEACON", "MARKER", "CABIN LT", "WIPER", "PARK BRK"]
def console():
    W, H = 2048, 2048; im = Image.new('RGB', (W, H), (84, 89, 91)); d = ImageDraw.Draw(im); em = Image.new('RGB', (W, H)); e = ImageDraw.Draw(em); f = lambda s: ImageFont.truetype(FB, s)
    for i, b in enumerate(BUTTONS):                                    # 4x3 cells of 512x256 in the top 768 px
        cx, cy = (i % 4)*512, (i//4)*256
        d.rounded_rectangle((cx+16, cy+16, cx+496, cy+240), 26, fill=(64, 67, 69), outline=(170, 173, 175), width=5); s = 84 if len(b) < 8 else 60
        d.text((cx+256, cy+128), b, (245, 245, 236), f(s), anchor='mm'); e.text((cx+256, cy+128), b, (255, 190, 90), f(s), anchor='mm')
    def dial(cx, cy, r, mx, step, title, unit):
        for dr, c in ((d, (246, 246, 236)), (e, (255, 190, 90))):
            if dr is d: dr.ellipse((cx-r, cy-r, cx+r, cy+r), fill=(30, 32, 33), outline=(170, 172, 174), width=12)
            n = int(mx/step)
            for k in range(n*2+1):
                a = np.radians(225-270*k/(n*2)); r0 = r*(.80 if k % 2 == 0 else .86)
                dr.line((cx+r0*np.cos(a), cy-r0*np.sin(a), cx+r*.93*np.cos(a), cy-r*.93*np.sin(a)), fill=c, width=10 if k % 2 == 0 else 5)
                if k % 2 == 0: dr.text((cx+r*.64*np.cos(a), cy-r*.64*np.sin(a)), f"{k//2*step:g}", c, f(74), anchor='mm')
            dr.text((cx, cy+r*.40), title, c, f(48), anchor='mm'); dr.text((cx, cy+r*.55), unit, c, f(40), anchor='mm')
    dial(512, 1312, 480, 30, 5, "SPEED", "MPH"); dial(1536, 1312, 480, 12, 2, "BODY LIFT", "FEET")
    d.rectangle((0, 1800, 1023, 2047), fill=(22, 22, 23))      # blank plate, the fleet number on it comes from the decals
    arr = np.asarray(im, np.float32)/255; w = noise(H, W, 6, 5, 401); hgt = blur(np.asarray(im.convert('L'), np.float32)/255, 2)*.004
    save("CONSOLE", arr**2.2*0+arr*(.9+.2*w[..., None]), .5+.2*w, full(H, W, 0), full(H, W, 1), normal(hgt, (1200, 1200), False), emis=np.asarray(em, np.float32)/255)

# ---------------------------------------------------------------- liveries: only the textures that differ from the default vehicle
def stripes(base, bands):
    """bands: (height from, height to, color), with a soft edge of a few millimeters"""
    def f(S, Z):
        a = np.ones(S.shape+(3,), np.float32)*np.array(base, np.float32)
        for lo, hi, c in bands: a = mix(a, c, np.clip((Z-lo)/.006, 0, 1)*np.clip((hi-Z)/.006, 0, 1))
        return a
    return f
def checker(S, Z):
    a = np.ones(S.shape+(3,), np.float32)*np.array((.80, .56, .035), np.float32); k = (np.floor(S/.21)+np.floor((Z-2.42)/.21)) % 2
    return mix(a, (.05, .05, .05), k*(S > 1.89)*(Z > 2.42)*(Z < 2.84))      # belt of two rows below the windows
def blossom(S, Z):
    r = np.random.default_rng(1912); a = np.ones(S.shape+(3,), np.float32)*np.array((.82, .80, .79), np.float32); lo = np.clip((3.0+.35*np.sin(S*.75)-Z)/.9, 0, 1); a = mix(a, (.79, .47, .55), lo*.85); H, W = S.shape
    im = Image.new('L', (W, H)); d = ImageDraw.Draw(im); eye = Image.new('L', (W, H)); de = ImageDraw.Draw(eye); pu = W/abs(float(S[0, -1]-S[0, 0])); pv = H/abs(float(Z[-1, 0]-Z[0, 0]))
    for _ in range(190):
        x, y, R, t = r.uniform(0, W), H*(1-r.beta(1.5, 2.2)), r.uniform(.05, .17), r.uniform(0, 6.28)
        for i in range(5): q = t+i*1.2566; cx, cy = x+R*.62*np.cos(q)*pu, y+R*.62*np.sin(q)*pv; d.ellipse((cx-R*.42*pu, cy-R*.42*pv, cx+R*.42*pu, cy+R*.42*pv), fill=235)
        de.ellipse((x-R*.17*pu, y-R*.17*pv, x+R*.17*pu, y+R*.17*pv), fill=255)
    return mix(mix(a, (.90, .70, .75), np.asarray(im, np.float32)/255), (.62, .20, .32), np.asarray(eye, np.float32)/255)
BLUE = (.035, .11, .30); GOLD = (.72, .47, .10)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import fleet
LIVERIES = {f'PM_{n}': dict(num=n, code=c) for n, c, *_ in fleet.PM}
LIVERIES.update({f'ML_{n}': dict(num=n, code=c, red=r) for n, c, r, *_ in fleet.ML})
LIVERIES.update(
    PM_BLOSSOM=dict(num='663', code='DC', paint=blossom, base=(.82, .74, .75), wear=.35, ink=(120, 28, 60)),
    PM_FOLLOW=dict(num='600', code='OPS', paint=checker, base=(.80, .56, .035), wear=.8, ink=(18, 18, 18)),
    ML_1962=dict(num='', code='', clean=True, paint=stripes((.76, .765, .76), []), base=(.84, .84, .82), wear=.12),
    ML_BLUE=dict(num='601', code='A', paint=stripes((.80, .80, .78), [(2.55, 3.05, BLUE), (3.09, 3.15, GOLD)]), base=(.82, .82, .80), wear=.3))
def liveries(D):
    global OUT; root = OUT
    for key, v in LIVERIES.items():
        if len(sys.argv) > 2 and key not in sys.argv[2:]: continue
        OUT = f'{root}/liveries/{key}'; os.makedirs(OUT, exist_ok=True); w = v.get('wear', 1.0); ink = v.get('ink', (118, 12, 17))
        pm = key[:2] == 'PM'; decals(*((v['num'], v['code'], '', '') if pm else ('', '', v['num'], v['code'])), ink, v['code'] if v.get('red') else '', 1024, v.get('clean', False))
        if 'paint' in v:
            if pm: side_planemate(D.PM.L, D.PM.z0, D.PM.z1, D.PM.windows, D.PM.tall, v['paint'], w)
            else: side_lounge(D.ML.L, D.ML.z0, D.ML.z1, D.ML.windows, v['paint'], w)
        if 'base' in v: paint_white(base=v['base'], wear=w); roof(base=v['base'], wear=w)
        for f in os.listdir(OUT):                                     # drop what the default vehicle already has
            if f != 'DECALS_ALBD.png' and (f.startswith('DECALS') or open(f'{OUT}/{f}', 'rb').read() == open(f'{root}/{f}', 'rb').read()): os.remove(f'{OUT}/{f}')
    OUT = root

if __name__ == '__main__':
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import dims as D
    if len(sys.argv) > 2 and sys.argv[2] == 'cab': metal_dark("CAB_GRAY", (.40, .435, .42), 21, metallic=.05, grime=.2, chips=.3); console(); sys.exit()
    if len(sys.argv) > 2: liveries(D); sys.exit()                      # textures.py out LIVERY ...: only these liveries
    paint_white(); metal_dark("CHASSIS", (.215, .225, .22), 11); metal_dark("CAB_GRAY", (.40, .435, .42), 21, metallic=.05, grime=.2, chips=.3); rubber(); bellows(); vinyl_black(); grease(); alu(); floor(); vinyl(); lining(); fabric(); roof()
    side_planemate(D.PM.L, D.PM.z0, D.PM.z1, D.PM.windows, D.PM.tall); side_lounge(D.ML.L, D.ML.z0, D.ML.z1, D.ML.windows)
    decals(D.PM.num, D.PM.code, D.ML.num, D.ML.code); console(); liveries(D)
