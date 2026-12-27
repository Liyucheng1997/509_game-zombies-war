"""Turns painted sheets and photo scans into game textures: seamless tiles with relief and gloss, decals with alpha, printed matter, UI art."""
import os, sys, glob, numpy as np, cv2
from PIL import Image
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); P = R + '/Art/paint/env/'; O = R + '/Art/tex/'; U = R + '/Art/ui/'; os.makedirs(O, exist_ok=True); os.makedirs(U, exist_ok=True)
def rd(p, s=None): im = Image.open(p).convert('RGB'); im = im.resize((s, s) if isinstance(s, int) else s, Image.LANCZOS) if s else im; return np.asarray(im).astype('f4') / 255
def wr(a, p): Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype('u1')).save(p)
def g(a, s): return cv2.GaussianBlur(np.pad(a, [(64, 64), (64, 64)] + [(0, 0)] * (a.ndim - 2), mode='wrap').astype('f4'), (0, 0), s)[64:-64, 64:-64]
def seamless(a):
    """cross-fade with a half shifted copy along a wandering seam, after flattening slow brightness drift"""
    lo = cv2.GaussianBlur(a, (0, 0), a.shape[0] / 7); a = np.clip(a * (.35 + .65 * lo.mean((0, 1)) / np.maximum(lo, .04)), 0, 1); h, w = a.shape[:2]; b = np.roll(a, (h // 2, w // 2), (0, 1)); y, x = np.mgrid[0:h, 0:w]; d = np.minimum(np.minimum(x, w - 1 - x) / w, np.minimum(y, h - 1 - y) / h); r = np.random.default_rng(1).random((24, 24)).astype('f4'); r = cv2.resize(r, (w, h), interpolation=cv2.INTER_CUBIC); k = np.clip((d - .06 - .07 * r) / .05, 0, 1)[..., None]; k = k * k * (3 - 2 * k); return a * k + b * (1 - k)
def wrapx(a):
    """a wall with a skirting board and a painted dado: only the left and right edges may meet"""
    h, w = a.shape[:2]; lo = cv2.GaussianBlur(a.mean(2), (0, 0), w / 7); row = lo.mean(1, keepdims=True); a = np.clip(a * (.25 + .75 * row / np.maximum(lo, .04))[..., None], 0, 1); b = np.roll(a, w // 2, 1); x = np.arange(w)[None].repeat(h, 0); d = np.minimum(x, w - 1 - x) / w; r = cv2.resize(np.random.default_rng(1).random((24, 24)).astype('f4'), (w, h), interpolation=cv2.INTER_CUBIC); k = np.clip((d - .04 - .07 * r) / .05, 0, 1)[..., None]; k = k * k * (3 - 2 * k); return (a * k + b * (1 - k)).astype('f4')
def shiftseam(a, ty):
    """for rows of tiles: only blend, keep the grid phase"""
    return seamless(a)
def maps(a, n, amt=5., rough=(.55, .95), inv=False, metal=0., spots=0., seam=True, sig=(1, 3, 9)):
    if n == 'Fabric': a = a @ np.array([.3, .59, .11], 'f4'); a = np.repeat((a / a.mean() * .19)[..., None], 3, 2)
    if seam: a = wrapx(a) if n == 'ClinicWall' else seamless(a)
    l = a @ np.array([.3, .59, .11], 'f4'); h = sum((g(l, s * .6) - g(l, s * 2.4)) * k for s, k in zip(sig, (1, 1, .8))) * (-1 if inv else 1); dx = np.roll(h, -1, 1) - np.roll(h, 1, 1); dy = np.roll(h, -1, 0) - np.roll(h, 1, 0); N = np.stack([-dx * amt * 4, -dy * amt * 4, np.ones_like(h)], -1); N /= np.linalg.norm(N, axis=2, keepdims=True); q = np.clip((l - np.percentile(l, 5)) / (np.percentile(l, 95) - np.percentile(l, 5) + 1e-3), 0, 1); wr(a, O + f'T_{n}_D.png'); wr(N * .5 + .5, O + f'T_{n}_N.png'); wr(np.stack([np.clip(1 + h * 4, .25, 1), rough[0] + (rough[1] - rough[0]) * (1 - q * .7), np.full_like(l, metal)], -1), O + f'T_{n}_M.png'); print(n, flush=True)
def decal(n, dark=.0, k=1.5):
    a = rd(P + n + '.png', 1024); w = a.min(2); bg = np.percentile(w, 92); al = np.clip((bg - .05 - w) * k * 1.6, 0, 1); al = al * al * (3 - 2 * al); y, x = np.mgrid[0:1024, 0:1024] / 512. - 1; e = np.clip((1 - np.maximum(abs(x), abs(y))) * 9, 0, 1); col = np.clip((a - (1 - al[..., None]) * bg) / np.maximum(al, .15)[..., None], 0, 1); m = (al > .6)[..., None]; col = np.where(al[..., None] > .02, col, (col * m).sum((0, 1)) / max(m.sum(), 1)); out = np.dstack([np.clip(col * (1 - dark), 0, 1), al * e]); Image.fromarray((out * 255).astype('u1'), 'RGBA').save(O + f'T_{n[2:]}_A.png'); print(n, flush=True)
def trim(a):
    """cut a border that is not part of the sheet"""
    c = np.concatenate([a[:6].reshape(-1, 3), a[-6:].reshape(-1, 3), a[:, :6].reshape(-1, 3), a[:, -6:].reshape(-1, 3)]); m = np.abs(a - np.median(c, 0)).max(2) > .11; r, q = m.mean(1) > .30, m.mean(0) > .30
    if r.sum() < .4 * len(r) or q.sum() < .4 * len(q): return a
    y, x = np.where(r)[0], np.where(q)[0]; y0, y1, x0, x1 = y[0], y[-1] + 1, x[0], x[-1] + 1; return a[y0:y1, x0:x1] if (y1 - y0) > .55 * len(r) and (x1 - x0) > .55 * len(q) else a
SURF = dict(s_asphalt=('Asphalt', 6, (.55, .95)), s_tilewhite=('TileWhite', 4, (.18, .75)), s_terrazzo=('Terrazzo', 2, (.12, .5)), s_clinicwall=('ClinicWall', 1.8, (.45, .95)), s_shutter=('Shutter', 7, (.4, .85)), s_ceiling=('Ceiling', 2, (.8, 1)), s_fabric=('Fabric', 6, (.75, 1)), s_deadskin=('DeadSkin', 7, (.45, .85)), s_gore=('Gore', 9, (.08, .4)), s_goods=('Goods', 2, (.3, .6)), s_rust=('Rust', 4, (.45, .95)), s_litter=('Litter', 5, (.45, .95)), s_moss=('Moss', 5, (.7, 1)), s_rock=('Rock', 5, (.5, .95)), s_woodfloor=('WoodFloor', 4, (.35, .75)), s_yard=('Yard', 4, (.6, .95)))
GAIN = dict(s_moss=2.3, s_rock=1.7, s_litter=1.35, s_yard=.85)
SCAN = dict(red_brick=('Brick', 4), plastered_wall_03=('PlasterOut', 3), rough_plaster_brick_02=('PlasterBrick', 4), concrete_floor_worn_02=('Concrete', 3), cracked_concrete_02=('ConcreteCrack', 4), worn_brick_wall=('BrickPaint', 4), dirt_floor=('Dirt', 4), dirt_aerial_02=('Mud', 4), rough_wood=('Wood', 4))
def one(n):
    f = P + n + '.png'
    if n in SURF: o, amt, rg = SURF[n]; maps(rd(f, 2048 if n in ('s_asphalt', 's_tilewhite', 's_terrazzo', 's_clinicwall') else 1024) ** (1 / 1.0) * GAIN.get(n, 1.), o, amt, rg, seam=n != 's_goods')
    elif 0: pass
    elif n.startswith('d_'): decal(n, .25 if 'blood' in n else 0)
    elif n.startswith('g_'): a = cv2.resize(trim(rd(f)), (1024, 256), interpolation=cv2.INTER_AREA); wr(a, O + 'T_' + n[2:] + '_S.png'); print(n)
    elif n.startswith('w_'):
        a = rd(f); a = cv2.resize(a, (1024, 512 if a.shape[0] / a.shape[1] > .36 else 341), interpolation=cv2.INTER_AREA); hsv = cv2.cvtColor(a, cv2.COLOR_RGB2HSV); l = a @ np.array([.3, .59, .11], 'f4'); al = np.clip((hsv[..., 1] - .42) * 4, 0, 1) if n != 'w_note' else np.clip((cv2.GaussianBlur(l, (0, 0), 30) - l - .10) * 7, 0, 1); al = np.maximum(al, np.clip((cv2.GaussianBlur(l, (0, 0), 40) - l - .16) * 6, 0, 1)); y, x = np.mgrid[0:a.shape[0], 0:a.shape[1]]; e = np.clip(np.minimum(np.minimum(x, a.shape[1] - x), np.minimum(y, a.shape[0] - y)) / 24., 0, 1); Image.fromarray((np.dstack([a, al * e]) * 255).astype('u1'), 'RGBA').save(O + f'T_{n[2:]}_A.png'); print(n)
    elif n.startswith('p_'): a = trim(rd(f)); wd = a.shape[1] > a.shape[0]; b = cv2.resize(a, (1024, 768) if wd else (768, 1024), interpolation=cv2.INTER_AREA); wr(b, U + 'N_' + n[2:] + '.png'); wr(cv2.resize(b, (512, 512), interpolation=cv2.INTER_AREA), O + 'T_' + n[2:] + '_S.png'); print(n)
    elif n.startswith('m_'): Image.open(f).convert('RGB').resize((1920, 1088), Image.LANCZOS).save(U + n[2:].capitalize() + '.png'); print(n)
def scans():
    s8 = R + '/../508_河南农村童年/assets/'
    for k, (o, _) in SCAN.items():
        if os.path.exists(O + f'T_{o}_D.png'): continue
        a = rd(s8 + k + '_diff.jpg', 2048); N = rd(s8 + k + '_nor_gl.jpg', 2048); N[..., 1] = 1 - N[..., 1]; h = rd(s8 + k + '_disp.jpg', 2048)[..., 0]; l = a.mean(2); wr(a, O + f'T_{o}_D.png'); wr(N, O + f'T_{o}_N.png'); wr(np.stack([np.clip(.45 + h * .8, 0, 1), np.clip(.95 - l * .35, .4, 1), 0 * l], -1), O + f'T_{o}_M.png'); print(o, flush=True)
def misc():
    rng = np.random.default_rng(3)                                               # hair cards: four strand clumps side by side
    S = np.zeros((1024, 1024), 'f4'); D_ = np.zeros_like(S); y = np.arange(1024)
    for c in range(4):
        for k in range(26 if c < 3 else 12): x0 = c * 256 + 128 + rng.normal() * 52; x0 = np.clip(x0, c * 256 + 14, c * 256 + 242); a = rng.normal() * 10; x = x0 + a * np.sin(y / 1024 * 3 + rng.random() * 6) + (c * 256 + 128 - x0) * .35 * (y / 1024); w = rng.uniform(1.6, 4.2) * (1 - .75 * (y / 1024) ** 2); end = rng.uniform(620, 1023); xx = np.arange(c * 256, c * 256 + 256); p = np.clip(1.4 - np.abs(xx[None] - x[:, None]) / w[:, None], 0, 1) * (y[:, None] < end); t = rng.uniform(.35, 1); m = p > S[:, xx]; D_[:, xx] = np.where(m, t, D_[:, xx]); S[:, xx] = np.maximum(S[:, xx], p)
    Image.fromarray((np.dstack([D_, D_, D_, S]) * 255).astype('u1'), 'RGBA').save(O + 'T_hair_A.png')
    y, x = np.mgrid[0:256, 0:256] / 128. - 1; r = np.hypot(x, y); q = rng.random((9, 9)).astype('f4'); q = cv2.resize(q, (256, 256), interpolation=cv2.INTER_CUBIC); rr = r + (q - .5) * .35
    hole = np.dstack([np.full((256, 256, 3), .02) + np.clip(rr - .3, 0, 1)[..., None] * .3, np.clip((.85 - rr) * 3, 0, 1) * np.clip(1.2 - rr, 0, 1)]); Image.fromarray((np.clip(hole, 0, 1) * 255).astype('u1'), 'RGBA').save(O + 'T_hole_A.png'); hm = np.dstack([np.where(rr[..., None] < .38, .015, .42) * np.ones(3), np.clip((.62 - rr) * 8, 0, 1)]); Image.fromarray((np.clip(hm, 0, 1) * 255).astype('u1'), 'RGBA').save(O + 'T_holem_A.png')
    q = sum(cv2.resize(rng.random((n, n)).astype('f4'), (512, 512), interpolation=cv2.INTER_CUBIC) * k for n, k in ((5, .5), (11, .3), (27, .2))); y, x = np.mgrid[0:512, 0:512] / 256. - 1; r = np.hypot(x, y) + (q - .5) * .7; Image.fromarray((np.dstack([np.full((512, 512, 3), .012), np.clip((.9 - r) * 1.6, 0, 1) * .9]) * 255).astype('u1'), 'RGBA').save(O + 'T_scorch_A.png'); print('misc')
def vsign():
    """the upright name board at the station gate; stored lying down and mirrored the way that quad reads it"""
    from PIL import ImageDraw, ImageFont
    im = Image.new('RGB', (256, 1024), (226, 224, 214)); d = ImageDraw.Draw(im); f = ImageFont.truetype('C:/Windows/Fonts/simkai.ttf', 150); [d.text((128, 98 + i * 165), c, font=f, fill=(24, 22, 22), anchor='mm', stroke_width=3, stroke_fill=(24, 22, 22)) for i, c in enumerate('柳河镇广播站')]
    a = np.asarray(im).astype('f4') / 255; n = cv2.resize(np.random.default_rng(4).random((60, 15)).astype('f4'), (256, 1024), interpolation=cv2.INTER_CUBIC); n2 = cv2.resize(np.random.default_rng(5).random((12, 60)).astype('f4'), (256, 1024), interpolation=cv2.INTER_CUBIC); a = a * (.72 + .3 * n)[..., None]; w = np.clip((n * .6 + n2 * .6 - .78) * 6, 0, 1)[..., None]; a = a * (1 - w * .6) + np.array([.42, .33, .24]) * w * .6; wr(a.transpose(1, 0, 2)[::-1, ::-1], O + 'T_guangbo_S.png'); print('vsign')
if __name__ == '__main__':
    if 'vsign' in sys.argv: vsign()
    a = sys.argv[1:]
    if 'scans' in a: scans()
    if 'misc' in a: misc()
    if 'env' in a:
        for f in sorted(glob.glob(P + '*.png')):
            n = os.path.basename(f)[:-4]; mark = O + '.' + n
            if not os.path.exists(mark) or os.path.getmtime(mark) < os.path.getmtime(f): one(n); open(mark, 'w').close()
