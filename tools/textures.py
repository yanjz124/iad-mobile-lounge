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
    p = n/tile; h = full(n, n, 0); y, x = np.mgrid[0:n, 0:n]
    seam = np.minimum(x % (n//2), n//2-(x % (n//2))); h -= 0.0012*np.exp(-(seam/1.6)**2)
    riv = np.zeros((n, n), np.float32)
    for off in (14, -14):
        cx = (x-off+n//4) % (n//2)-n//4; cy = (y+8) % 24-12
        riv = np.maximum(riv, np.clip(1-(cx**2+cy**2)/14, 0, 1))
    h += riv*0.0016 + (noise(n, n, 4, 3, 1)-.5)*0.004
    dirt = np.clip(noise(n, n, 5, 5, 2)*1.6-.75, 0, 1); st = np.clip(noise(n, n, 3, 5, 3, aspect=14)*1.9-1.0, 0, 1)
    a = col(n, n, base)*(0.96+.08*noise(n, n, 24, 3, 4)[..., None])
    a = mix(a, (.45, .41, .35), wear*(.32*dirt+.30*st)); a = mix(a, (.42, .40, .37), .55*np.exp(-(seam/2.2)**2))
    save("PAINT_WHITE", a, .42+.22*dirt+.1*st, full(n, n, 0), 1-.35*np.exp(-(seam/2)**2), normal(h, (p, p)))
def metal_dark(name, c, seed, n=1024, tile=1.5, metallic=.25, grime=.6, chips=1):
    p = n/tile; w = noise(n, n, 6, 6, seed); g = np.clip(noise(n, n, 4, 5, seed+1)*2-.8, 0, 1)
    chip = np.clip((noise(n, n, 60, 3, seed+2)-.70)*14, 0, 1)*np.clip(noise(n, n, 5, 3, seed+3)*2-.7, 0, 1)*chips
    h = (w-.5)*.0025-chip*.0004+(noise(n, n, 160, 2, seed+4)-.5)*.0003
    a = col(n, n, c)*(0.8+.4*w[..., None]); a = mix(a, (.085, .07, .055), grime*g); a = mix(a, (.33, .20, .12), chip*.8)
    save(name, a, np.clip(.52+.28*g+.12*w, 0, 1), metallic*(1-g)+chip*.2, 1-.3*g, normal(h, (p, p)))
def rubber(n=512):
    w = noise(n, n, 10, 5, 31); d = np.clip(noise(n, n, 4, 5, 33)*1.8-.7, 0, 1)
    a = mix(col(n, n, (.032, .031, .030))*(0.8+.4*w[..., None]), (.20, .175, .145), .38*d)
    save("RUBBER", a, .80+.15*d, full(n, n, 0), full(n, n, 1), normal((w-.5)*.002+(noise(n, n, 100, 2, 35)-.5)*.0006, (n, n)))
def bellows(n=512):
    w = noise(n, n, 6, 6, 41); weave = (np.sin(np.arange(n)*2*np.pi/8)[None]*np.sin(np.arange(n)*2*np.pi/8)[:, None])
    a = col(n, n, (.055, .056, .058))*(0.75+.5*w[..., None]); a = mix(a, (.22, .20, .17), .25*np.clip(noise(n, n, 4, 5, 43)*2-.9, 0, 1))
    save("CANOPY", a, .72+.15*w, full(n, n, 0), full(n, n, 1), normal(weave*.0003+(w-.5)*.012, (n, n)))
def alu(n=512):
    b = noise(n, n, 6, 6, 51, aspect=.12); w = noise(n, n, 5, 4, 52)
    a = col(n, n, (.62, .63, .63))*(0.88+.2*b[..., None]); a = mix(a, (.30, .27, .23), .35*np.clip(w*2-.9, 0, 1))
    save("ALUMINUM", a, .33+.25*w, full(n, n, .92), full(n, n, 1), normal((b-.5)*.0006, (n, n)))
def floor(n=512):
    sp = noise(n, n, 150, 2, 61); w = noise(n, n, 5, 4, 62)
    a = col(n, n, (.16, .17, .19))*(0.7+.6*sp[..., None])*(0.85+.3*w[..., None])
    save("FLOOR", a, .75+.15*sp, full(n, n, 0), full(n, n, 1), normal((sp-.5)*.0012, (n, n)))
def vinyl(n=512):
    g = noise(n, n, 70, 3, 71); w = noise(n, n, 5, 4, 72); y = np.arange(n)
    s = np.exp(-(np.minimum(y % 128, 128-y % 128)/3.)**2)[None].repeat(n, 0)
    a = col(n, n, (.075, .085, .115))*(0.8+.4*w[..., None])*(1-.5*s[..., None])
    save("SEAT", a, .42+.2*w, full(n, n, 0), 1-.5*s, normal((g-.5)*.0009-s*.004, (n, n)))
def lining(n=512):
    g = noise(n, n, 90, 2, 81); w = noise(n, n, 4, 4, 82)
    save("LINING", col(n, n, (.66, .65, .61))*(0.93+.12*w[..., None]), .55+.1*g, full(n, n, 0), full(n, n, 1), normal((g-.5)*.0004, (n, n)))

# ---------------------------------------------------------------- unique body sides
def side_planemate(L, z0, z1, windows, tall, paint=None, wear=1.0):
    W, H = 4096, 1024; pu, pv = W/L, H/(z1-z0); Y = lambda z: (z1-z)*pv
    panels = []
    for side in ('R', 'L'):
        # s = distance from the front end. R side: u grows toward the front.
        X = (lambda s: (L-s)*pu) if side == 'R' else (lambda s: s*pu)
        y, x = np.mgrid[0:H, 0:W].astype(np.float32); h = full(H, W, 0); riv = full(H, W, 0); seamv = full(H, W, 0)
        seams = [0.55, 1.95]+[1.95+(L-2.45)*i/9 for i in range(1, 10)]
        def rivrow_v(cx):
            yy = (y+7) % 14-7; return np.clip(1-((x-cx)**2+yy**2)/7.5, 0, 1)
        def rivrow_h(cy):
            xx = (x+7) % 14-7; return np.clip(1-((y-cy)**2+xx**2)/7.5, 0, 1)
        for s in seams:
            cx = X(s); seamv = np.maximum(seamv, np.exp(-((x-cx)/1.3)**2)); riv = np.maximum(riv, np.maximum(rivrow_v(cx-7), rivrow_v(cx+7)))
        for z in (z1-.12, z1-.42, z0+.38):
            riv = np.maximum(riv, rivrow_h(Y(z)))
        seamv = np.maximum(seamv, np.exp(-((y-Y(z0+.33))/1.5)**2))
        frame = full(H, W, 0)
        for (a, b, wz0, wz1) in windows+[tall]:
            xa, xb = sorted((X(a), X(b))); d = np.maximum(np.maximum(xa-x, x-xb), np.maximum(Y(wz1)-y, y-Y(wz0)))
            frame = np.maximum(frame, np.exp(-((d-10)/5.)**2)); riv *= (d > 6)
        oil = (noise(H, W, 5, 3, 101 if side == 'R' else 102, aspect=4)-.5)
        h = riv*.0017-seamv*.0015+oil*.010+blur(frame, 1)*.002
        a = (paint((L-x/pu) if side == 'R' else x/pu, z1-y/pv) if paint else col(H, W, (.83, .83, .805)))*(0.965+.07*noise(H, W, 20, 3, 103, aspect=4)[..., None])
        zrel = (y/H)
        streak = np.clip(noise(H, W, 2, 5, 104+(side == 'L'), aspect=130)*2.0-1.0, 0, 1)
        drip = np.zeros((H, W), np.float32)
        for (wa, wb, wz0, wz1) in windows+[tall]:
            xa, xb = sorted((X(wa), X(wb))); below = np.clip((y-Y(wz0))/40, 0, 1)*np.exp(-np.clip(y-Y(wz0), 0, None)/170)*(x > xa-4)*(x < xb+4)
            drip = np.maximum(drip, below*streak)
        low = np.clip((zrel-.72)/.28, 0, 1)**1.5; top = np.exp(-y/34); cl = noise(H, W, 4, 5, 106, aspect=4)
        a = mix(a, (.50, .44, .36), np.clip(wear*(.40*low*cl*1.6+.28*top*cl*1.4+.55*drip+.10*streak), 0, .75))
        a = mix(a, (.36, .34, .31), .72*seamv); a = mix(a, (.30, .27, .24), .30*np.clip(blur(riv, 1.5)*2, 0, 1)*(cl > .5))
        rough = np.clip(.36+.30*low*cl+.25*drip+.08*cl+.1*seamv, 0, 1); ao = np.clip(1-.45*seamv-.25*blur(frame, 3), 0, 1)
        panels.append((a, rough, full(H, W, 0), ao, normal(h, (pu, pv), False)))
    save("PM_SIDE", *[np.concatenate([panels[0][i], panels[1][i]], 0) for i in range(5)])

def side_lounge(L, z0, z1, windows, paint=None, wear=1.0):
    W, H = 4096, 1024; pu, pv = W/L, H/(z1-z0); Y = lambda z: (z1-z)*pv
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    wz0, wz1 = windows[0][2], windows[0][3]
    band = (y > Y(wz1+.05)) & (y < Y(wz0-.05)) & (x > .75*pu) & (x < W-.75*pu)      # smooth panels between the windows
    pitch = .034*pv; ph = (y/pitch) % 1.0; flute = np.where(ph < .62, np.sin(np.pi*ph/.62)**.6, 0)
    flute = blur(flute*(~band), .7); h = flute*.0065
    edge = np.exp(-((y-Y(wz1+.05))/2)**2)+np.exp(-((y-Y(wz0-.05))/2)**2); h -= edge*(.002)
    seam = np.zeros((H, W), np.float32)
    for s in (.75, 3.35, 4.55, 7.9, 11.25, 12.45, L-.75): seam = np.maximum(seam, np.exp(-((x-s*pu)/1.4)**2))
    diag = np.abs((x-.75*pu)+(y-Y(z0+1.25))*1.0*(pu/pv)*.55)*((y > Y(z0+1.25)))+1e3*(y <= Y(z0+1.25)); seam = np.maximum(seam, np.exp(-(diag/2)**2)*.6)
    h += (noise(H, W, 4, 3, 201, aspect=4)-.5)*.006*band-seam*.002
    cl = noise(H, W, 4, 6, 202, aspect=4); st = np.clip(noise(H, W, 2, 5, 203, aspect=110)*2.1-1.05, 0, 1); low = np.clip((y/H-.6)/.4, 0, 1)
    a = (paint(x/pu, z1-y/pv) if paint else col(H, W, (.71, .72, .715)))*(0.94+.1*noise(H, W, 30, 3, 204, aspect=4)[..., None])
    a = a if paint else mix(a, (.80, .80, .78), band*.6); a = mix(a, (.34, .31, .27), np.clip((1-flute)*(~band)*.42*(.6+.8*cl)*(.4+.6*wear)+wear*(.30*low*cl+.35*st), 0, .8)); a = mix(a, (.22, .21, .2), .7*seam)
    metal = np.where(band, .10, .55)*(1-.5*cl)
    save("ML_SIDE", a, np.clip(.34+.28*cl+.2*st+.1*band, 0, 1), metal, np.clip(1-.38*(1-flute)*(~band)-.4*seam, 0, 1), normal(h, (pu, pv), False))

# ---------------------------------------------------------------- decals (alpha) and cab console
def decals(num_pm, code_pm, num_ml, code_ml, ink=(133, 20, 24), red_ml='', size=2048):
    W = H = 2048; im = Image.new('RGBA', (W, H), (255, 255, 255, 0)); d = ImageDraw.Draw(im); f = lambda s: ImageFont.truetype(FB, s); red = (*ink, 255); wh = (232, 232, 226, 255)
    im.paste((225, 225, 220, 0), (0, 0, 1024, 512)); d.text((512, 256), num_ml, wh, f(420), anchor='mm')      # A 0..1024 x 0..512  ML number
    d.text((1280, 256), code_ml, wh, f(420), anchor='mm')                                                      # B 1024..1536 x 0..512 ML letter
    d.text((1792, 170), num_pm, red, f(190), anchor='mm'); d.text((1792, 350), code_pm, red, f(190), anchor='mm')  # C 1536..2048 x 0..512 PM number
    for i, t in enumerate(("CAUTION", "FOLDING", "STAIRS")): d.text((256, 562+i*76), t, red, f(74), anchor='mm')  # D 0..512 x 512..768
    d.text((768, 640), code_pm, red, f(250), anchor='mm')                                                      # E 512..1024 x 512..768 tower
    d.rectangle((1040, 528, 1264, 752), fill=(214, 132, 20, 255)); d.rectangle((1052, 540, 1252, 740), outline=(20, 20, 20, 255), width=6)
    d.polygon([(1152, 560), (1084, 690), (1220, 690)], outline=(20, 20, 20, 255), width=9); d.text((1152, 645), "!", (20, 20, 20, 255), f(84), anchor='mm')  # F 1024..1280 x 512..768
    for i in range(8): d.rectangle((1280+i*96, 512, 1280+i*96+95, 767), fill=((168, 18, 20, 255) if i % 2 == 0 else (225, 225, 225, 255)))           # G 1280..2048 reflective tape
    d.text((256, 1024), red_ml, (158, 16, 26, 255), f(480), anchor='mm')                                       # H 0..512 x 768..1280 ML red side letter
    for y0, t in ((768, f'{num_pm} {code_pm}'), (1056, f'{num_ml} {code_ml}')):                                 # I 768..1792 x 768..1024 and 1056..1312 plate in the cab
        d.rectangle((768, y0, 1791, y0+255), fill=(22, 22, 23, 255)); d.text((1280, y0+128), t.strip(), (200, 200, 190, 255), f(170), anchor='mm')
    arr = np.asarray(im, np.float32)/255; al = arr[..., 3]*(.86+.14*(noise(H, W, 60, 3, 301) > .33))
    if size < H:                                                      # liveries carry a smaller copy, averaged with the alpha as weight
        n = H//size; a = arr[..., :3]*al[..., None]; q = lambda m: m.reshape(size, n, size, n, -1).mean((1, 3)); s = q(al); rgb = q(a)/np.maximum(s, 1e-4); flat = q(arr[..., :3])
        arr = np.where(s > 1e-3, rgb, flat); al = s[..., 0]; H = W = size
    save("DECALS", arr[..., :3], full(H, W, .5), full(H, W, 0), full(H, W, 1), np.dstack([full(H, W, 0), full(H, W, 0), full(H, W, 1)]), alpha=al)

BUTTONS = ["FWD/REV", "RAISE", "LOWER", "CAB DOORS", "REAR DOORS", "CANOPY", "HEAD LT", "BEACON", "MARKER", "CABIN LT", "WIPER", "PARK BRK"]
def console():
    W, H = 2048, 2048; im = Image.new('RGB', (W, H), (84, 89, 91)); d = ImageDraw.Draw(im); em = Image.new('RGB', (W, H)); e = ImageDraw.Draw(em); f = lambda s: ImageFont.truetype(FB, s)
    for i, b in enumerate(BUTTONS):                                    # 4x3 cells of 512x256 in the top 768 px
        cx, cy = (i % 4)*512, (i//4)*256
        d.rounded_rectangle((cx+16, cy+16, cx+496, cy+240), 26, fill=(64, 67, 69), outline=(170, 173, 175), width=5); s = 88 if len(b) < 8 else 70
        d.text((cx+256, cy+128), b, (245, 245, 236), f(s), anchor='mm'); e.text((cx+256, cy+128), b, (255, 190, 90), f(s), anchor='mm')
    def dial(cx, cy, r, mx, step, title, unit):
        for dr, c in ((d, (246, 246, 236)), (e, (255, 190, 90))):
            if dr is d: dr.ellipse((cx-r, cy-r, cx+r, cy+r), fill=(30, 32, 33), outline=(170, 172, 174), width=12)
            n = int(mx/step)
            for k in range(n*2+1):
                a = np.radians(225-270*k/(n*2)); r0 = r*(.80 if k % 2 == 0 else .86)
                dr.line((cx+r0*np.cos(a), cy-r0*np.sin(a), cx+r*.93*np.cos(a), cy-r*.93*np.sin(a)), fill=c, width=10 if k % 2 == 0 else 5)
                if k % 2 == 0: dr.text((cx+r*.64*np.cos(a), cy-r*.64*np.sin(a)), f"{k//2*step:g}", c, f(74), anchor='mm')
            dr.text((cx, cy+r*.42), title, c, f(62), anchor='mm'); dr.text((cx, cy+r*.60), unit, c, f(50), anchor='mm')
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
    a = np.ones(S.shape+(3,), np.float32)*np.array((.80, .56, .035), np.float32); k = (np.floor(S/.45)+np.floor((Z-1.5)/.45)) % 2
    return mix(a, (.05, .05, .05), k*(S < .9))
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
    ML_1962=dict(num='', code='', paint=stripes((.76, .765, .76), []), base=(.84, .84, .82), wear=.12),
    ML_BLUE=dict(num='601', code='A', paint=stripes((.80, .80, .78), [(2.55, 3.05, BLUE), (3.09, 3.15, GOLD)]), base=(.82, .82, .80), wear=.3))
def liveries(D):
    global OUT; root = OUT
    for key, v in LIVERIES.items():
        if len(sys.argv) > 2 and key not in sys.argv[2:]: continue
        OUT = f'{root}/liveries/{key}'; os.makedirs(OUT, exist_ok=True); w = v.get('wear', 1.0); ink = v.get('ink', (133, 20, 24))
        pm = key[:2] == 'PM'; decals(*((v['num'], v['code'], '', '') if pm else ('', '', v['num'], v['code'])), ink, v['code'] if v.get('red') else '', 1024)
        if 'paint' in v:
            if pm: side_planemate(D.PM.L, D.PM.z0, D.PM.z1, D.PM.windows, D.PM.tall, v['paint'], w)
            else: side_lounge(D.ML.L, D.ML.z0, D.ML.z1, D.ML.windows, v['paint'], w)
        if 'base' in v: paint_white(base=v['base'], wear=w)
        for f in os.listdir(OUT):                                     # drop what the default vehicle already has
            if f != 'DECALS_ALBD.png' and (f.startswith('DECALS') or open(f'{OUT}/{f}', 'rb').read() == open(f'{root}/{f}', 'rb').read()): os.remove(f'{OUT}/{f}')
    OUT = root

if __name__ == '__main__':
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import dims as D
    if len(sys.argv) > 2 and sys.argv[2] == 'cab': metal_dark("CAB_GRAY", (.40, .435, .42), 21, metallic=.05, grime=.2, chips=.3); console(); sys.exit()
    if len(sys.argv) > 2: liveries(D); sys.exit()                      # textures.py out LIVERY ...: only these liveries
    paint_white(); metal_dark("CHASSIS", (.105, .115, .115), 11); metal_dark("CAB_GRAY", (.40, .435, .42), 21, metallic=.05, grime=.2, chips=.3); rubber(); bellows(); alu(); floor(); vinyl(); lining()
    side_planemate(D.PM.L, D.PM.z0, D.PM.z1, D.PM.windows, D.PM.tall); side_lounge(D.ML.L, D.ML.z0, D.ML.z1, D.ML.windows)
    decals(D.PM.num, D.PM.code, D.ML.num, D.ML.code); console(); liveries(D)
