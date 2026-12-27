"""Buildings of Willow River: petrol station, clinic, shophouses, bridge, radio station. Slots name materials (MI_<slot>).
Every building is modelled at the origin; +y is its front side unless noted. Enterable ones have real rooms."""
from kit import *
rng = np.random.default_rng(7)
def wallbox(b, x0, y0, x1, y1, z0, z1, slot, inner=None, t=.24, holes=()):
    """straight wall between two points with rectangular openings: holes = (u0, w0, u1, w1); both faces, reveals, top"""
    p, q = np.array([x0, y0], float), np.array([x1, y1], float); L = float(np.linalg.norm(q - p)); u = (q - p) / L; n = np.array([u[1], -u[0]]); P = lambda a, w, d: (*(p + u * a + n * d), w); xs = sorted({0, L, *[h[0] for h in holes], *[h[2] for h in holes]}); zs = sorted({z0, z1, *[z0 + h[1] for h in holes], *[z0 + h[3] for h in holes]}); inn = inner or slot; o, i = t / 2, -t / 2
    solid = lambda a, w: not any(h[0] - 1e-6 < a < h[2] + 1e-6 and z0 + h[1] - 1e-6 < w < z0 + h[3] + 1e-6 for h in holes)
    for a0, a1 in zip(xs[:-1], xs[1:]):
        for w0, w1 in zip(zs[:-1], zs[1:]):
            if solid((a0 + a1) / 2, (w0 + w1) / 2):
                b.q(P(a0, w0, o), P(a1, w0, o), P(a1, w1, o), P(a0, w1, o), slot, [(a0, w0), (a1, w0), (a1, w1), (a0, w1)]); b.q(P(a1, w0, i), P(a0, w0, i), P(a0, w1, i), P(a1, w1, i), inn, [(a1, w0), (a0, w0), (a0, w1), (a1, w1)])
    for h in holes:
        a0, w0, a1, w1 = h[0], z0 + h[1], h[2], z0 + h[3]; b.q(P(a0, w0, i), P(a0, w0, o), P(a0, w1, o), P(a0, w1, i), inn); b.q(P(a1, w0, o), P(a1, w0, i), P(a1, w1, i), P(a1, w1, o), inn); b.q(P(a0, w1, o), P(a1, w1, o), P(a1, w1, i), P(a0, w1, i), inn)
        if h[1] > .05: b.q(P(a0, w0, i), P(a1, w0, i), P(a1, w0, o), P(a0, w0, o), inn)
    b.q(P(0, z1, o), P(L, z1, o), P(L, z1, i), P(0, z1, i), slot); b.q(P(0, z0, i), P(0, z1, i), P(0, z1, o), P(0, z0, o), slot); b.q(P(L, z0, o), P(L, z1, o), P(L, z1, i), P(L, z0, i), slot)
def frame(b, x0, y0, x1, y1, z0, a0, w0, a1, w1, slot='Alu', f=.06, d=.08, mull=1, glass=None, bars=False, broken=False, trans=0):
    """window or door frame placed in an opening of the wall above"""
    p, q = np.array([x0, y0], float), np.array([x1, y1], float); u = (q - p) / np.linalg.norm(q - p); n = np.array([u[1], -u[0]]); P = lambda a, w, dd: (*(p + u * a + n * dd), z0 + w)
    def bar(a, w, c, v): b.hexa([P(a, w, d / 2), P(c, w, d / 2), P(c, w, -d / 2), P(a, w, -d / 2), P(a, v, d / 2), P(c, v, d / 2), P(c, v, -d / 2), P(a, v, -d / 2)], slot)
    bar(a0, w0, a0 + f, w1); bar(a1 - f, w0, a1, w1); bar(a0, w1 - f, a1, w1); (w0 > .05) and bar(a0, w0, a1, w0 + f)
    for k in range(1, mull): m = a0 + (a1 - a0) * k / mull; bar(m - f / 2, w0, m + f / 2, w1)
    if trans: bar(a0, trans - f / 2, a1, trans + f / 2)
    if glass and not broken: b.q(P(a0, w0, 0), P(a1, w0, 0), P(a1, w1, 0), P(a0, w1, 0), glass); b.q(P(a1, w0, -.006), P(a0, w0, -.006), P(a0, w1, -.006), P(a1, w1, -.006), glass)
    if broken:                                                                    # shards left in the frame
        for k in range(9): s = rng.random(); a, w = (a0 + f + (a1 - a0 - 2 * f) * rng.random(), w0 + f) if s < .5 else (a0 + f if s < .75 else a1 - f, w0 + f + (w1 - w0) * rng.random()); h = rng.uniform(.06, .28); t = [P(a, w, 0), P(a + rng.uniform(.05, .2) * (1 if a < (a0 + a1) / 2 else -1), w, 0), P(a + rng.uniform(-.05, .1), w + h, 0)]; b.tri(*t, glass or 'Glass'); b.tri(*t[::-1], glass or 'Glass')
    if bars:
        for a in np.arange(a0 + .12, a1 - .04, .12): b.tube([P(a, w0, .10), P(a, w1, .10)], .007, 'MetalRust', 5, cap=False)
        for w in (w0 + .05, (w0 + w1) / 2, w1 - .05): b.tube([P(a0 - .03, w, .10), P(a1 + .03, w, .10)], .008, 'MetalRust', 5, cap=False)
def slab(b, x0, y0, x1, y1, z, slot, up=True): P = [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]; b.q(*(P if up else P[::-1]), slot)
def acunit(b, x, y, z, yaw=0): b.cbox((x, y, z), (.82, .30, .56), 'AcWhite', yaw); a = math.radians(yaw); b.cbox((x + math.sin(a) * -.155, y + math.cos(a) * .155, z + .05), (.46, .02, .46), 'MetalDark', yaw); b.cbox((x, y, z - .05), (.86, .34, .04), 'MetalRust', yaw)
def sign(b, x0, x1, y, z0, z1, slot, d=.12):
    """shop fascia: the painted board on the front, UV 0..1"""
    b.box(x0, y - d, z0, x1, y, z1, 'MetalRust', 'n'); b.q((x1, y, z0), (x0, y, z0), (x0, y, z1), (x1, y, z1), slot, [(0, 0), (1, 0), (1, 1), (0, 1)])

def shop(i, w, floors, sgn, front, tile, seed, deep=8.0, room=False):
    """one shophouse, front at y=0 facing +y, width along x"""
    global rng; rng = np.random.default_rng(seed); b = B(); h0, hf = 3.5, 3.05; H = h0 + hf * (floors - 1); x0, x1 = -w / 2, w / 2; dep = deep if room else .0
    openw = w - .7; a0, a1 = .35, .35 + openw; wh = [(a0, 0, a1, 2.75)]; wallbox(b, x1, 0, x0, 0, 0, h0, tile, 'Plaster', .24, wh)
    if front == 'shut': b.q((x1 - .35, -.04, 0), (x0 + .35, -.04, 0), (x0 + .35, -.04, 2.75), (x1 - .35, -.04, 2.75), 'Shutter', [(0, 0), (openw / 2.75, 0), (openw / 2.75, 1), (0, 1)])
    elif front == 'half': b.q((x1 - .35, -.04, 1.15), (x0 + .35, -.04, 1.15), (x0 + .35, -.04, 2.75), (x1 - .35, -.04, 2.75), 'Shutter', [(0, .42), (openw / 2.75, .42), (openw / 2.75, 1), (0, 1)]); b.box(x0 + .35, -.07, 1.10, x1 - .35, -.01, 1.16, 'MetalRust')
    elif front == 'glass': frame(b, x1, 0, x0, 0, 0, a0, 0, a1, 2.75, 'Alu', .07, .1, 4 if w > 4.5 else 3, 'Glass', trans=2.15)
    elif front == 'broken': frame(b, x1, 0, x0, 0, 0, a0, 0, a1, 2.75, 'Alu', .07, .1, 3, 'Glass', trans=2.15, broken=True)
    b.box(x0 + .1, -.02, 2.76, x1 - .1, .26, 3.02, 'MetalRust'); sign(b, x0 + .08, x1 - .08, .30, 2.82, 3.62, sgn, .26)
    if front != 'shut':                                                           # a room behind the glass
        d = deep if room else 4.2; wallbox(b, x0 + .1, -d, x0 + .1, 0, 0, 3.2, 'Plaster', 'Plaster', .2); wallbox(b, x1 - .1, 0, x1 - .1, -d, 0, 3.2, 'Plaster', 'Plaster', .2); wallbox(b, x0, -d, x1, -d, 0, 3.2, 'Plaster', 'Plaster', .2); slab(b, x0, -d, x1, .0, .06, 'FloorTile'); slab(b, x0, -d, x1, 0, 3.2, 'Ceiling', False); b.box(x0, -.02, 0, x1, .14, .06, 'Concrete')
        for k in range(3): s = -1 if k % 2 else 1; y = -1.3 - k * .95; shelf(b, s * (w / 2 - .42), y, 90, 1.5, seed + k) if w > 4 else None
        b.cbox((0, -d + .9, .06), (1.7, .55, .95), 'WoodDark')
    for f in range(1, floors):
        z = h0 + hf * (f - 1); n = max(1, int(w // 2.2)); cw = w / n; hs = []
        for k in range(n): c = cw * (k + .5); ww = min(1.5, cw - .55); hs.append((c - ww / 2, .95, c + ww / 2, 2.45))
        wallbox(b, x1, 0, x0, 0, z, z + hf, tile, 'Plaster', .24, hs)
        for k, hh in enumerate(hs):
            r = rng.random(); frame(b, x1, 0, x0, 0, z, *hh, 'Alu', .05, .07, 2, 'GlassDark', bars=r < .55, broken=r > .9); cx_ = x1 - (hh[0] + hh[2]) / 2; b.box(cx_ - (hh[2] - hh[0]) / 2 - .06, .02, z + .87, cx_ + (hh[2] - hh[0]) / 2 + .06, .22, z + .95, 'Concrete'); slab(b, cx_ - .9, -.9, cx_ + .9, -.12, z + 2.6, 'BlackV', False); b.q((cx_ + .85, -.7, z + .5), (cx_ - .85, -.7, z + .5), (cx_ - .85, -.7, z + 2.6), (cx_ + .85, -.7, z + 2.6), 'Curtain' if r < .7 else 'BlackV')
            if rng.random() < .5: acunit(b, cx_ + rng.uniform(-.2, .2), .30, z + .22)
            if r < .22:                                                          # washing left out
                b.tube([(cx_ - .9, .75, z + 2.35), (cx_ + .9, .75, z + 2.35)], .010, 'MetalRust', 5)
                for q in range(3): u = cx_ - .55 + q * .5; ln = rng.uniform(.5, .85); b.q((u + .2, .75, z + 2.33 - ln), (u - .2, .77, z + 2.33 - ln), (u - .18, .75, z + 2.33), (u + .18, .75, z + 2.33), 'ClothA' if q % 2 else 'ClothB'); b.q((u - .2, .77, z + 2.33 - ln), (u + .2, .75, z + 2.33 - ln), (u + .18, .75, z + 2.33), (u - .18, .75, z + 2.33), 'ClothA' if q % 2 else 'ClothB')
        b.box(x0 - .02, -.05, z - .06, x1 + .02, .18, z + .06, 'Concrete')
    # sides, back, roof, parapet, drain pipe, tank
    for xx, s in ((x0, -1), (x1, 1)): P = [(xx, 0, 0), (xx, -8, 0), (xx, -8, H), (xx, 0, H)]; b.q(*(P if s < 0 else P[::-1]), 'Brick')
    b.q((x0, -8, 0), (x1, -8, 0), (x1, -8, H), (x0, -8, H), 'Brick'); slab(b, x0, -8, x1, 0, H, 'Roof'); [b.box(*q, 'Concrete') for q in ((x0, -.2, H, x1, .1, H + .75), (x0, -8, H, x0 + .2, 0, H + .75), (x1 - .2, -8, H, x1, 0, H + .75), (x0, -8.1, H, x1, -7.9, H + .75))]
    px = x0 + .14 if rng.random() < .5 else x1 - .14; b.tube([(px, .22, .1), (px, .22, H + .2)], .055, 'Pvc', 8); 
    if rng.random() < .6: b.cyl((rng.uniform(-w / 4, w / 4), -3, H + .5), .62, .62, 1.25, 'AcWhite', 16); b.box(-.7 - w / 8, -3.7, H, .7 + w / 8, -2.3, H + .5, 'MetalRust')
    b.save('town', f'Shop{i:02d}')
def shelf(b, x, y, yaw, L, seed, z=.06, h=1.75, goods=True):
    r = np.random.default_rng(seed); a = math.radians(yaw); ca, sa = math.cos(a), math.sin(a); T = lambda u, v: (x + u * ca - v * sa, y + u * sa + v * ca)
    for u in (-L / 2, L / 2): b.cbox((*T(u, 0), z), (.04, .42, h), 'AcWhite', yaw)
    b.cbox((*T(0, .20), z), (L, .02, h), 'AcWhite', yaw)
    for k in range(5):
        zz = z + .10 + k * .38; b.cbox((*T(0, 0), zz), (L, .40, .025), 'AcWhite', yaw)
        if goods and k < 4:
            u = -L / 2 + .08
            while u < L / 2 - .1:
                w = r.uniform(.07, .19); 
                if r.random() < .52: hh = r.uniform(.10, .29); b.cbox((*T(u + w / 2, r.uniform(-.1, .02)), zz + .025), (w * .92, r.uniform(.10, .22), hh), r.choice(['GoodsA', 'GoodsB', 'GoodsC', 'GoodsD']), yaw + r.uniform(-9, 9), col=tuple(r.uniform(.55, 1, 3)))
                u += w + r.uniform(0, .10)

def gas():
    global rng; rng = np.random.default_rng(3); b = B()                             # origin = generator frame minus (0,0,3.3): real coordinates kept
    # canopy
    for x in (-21, -11):
        for y in (190.5, 201.5): b.cbox((x, y, 0), (.42, .42, 4.9), 'AcWhite'); b.cbox((x, y, 0), (.52, .52, .9), 'PaintRed')
    b.box(-26, 185.5, 4.9, -6, 206.5, 5.75, 'AcWhite', 't'); slab(b, -26, 185.5, -6, 206.5, 5.75, 'Roof'); W_ = Wall(b, (-5.94, 185.5), (-5.94, 206.5)); W_.rect(0, 4.95, 21, 5.70, 0, 'SignGas', [(0, 0), (2, 0), (2, 1), (0, 1)]); Wall(b, (-26, 185.44), (-6, 185.44)).rect(0, 4.95, 20, 5.7, 0, 'SignGas', [(0, 0), (2, 0), (2, 1), (0, 1)])
    for x in (-21, -16, -11):
        for y in (190, 196, 202): b.box(x - .5, y - .5, 4.84, x + .5, y + .5, 4.9, 'LampGlass')
    for x in (-18.5, -13.5):
        b.box(x - .55, 189, 0, x + .55, 203, .18, 'Concrete')
        for y in (192, 200):
            b.box(x - .32, y - .5, .18, x + .32, y + .5, 1.75, 'PaintRed'); b.box(x - .335, y - .42, .95, x + .335, y + .42, 1.55, 'AcWhite'); b.box(x - .345, y - .30, 1.12, x + .345, y + .30, 1.42, 'BlackV'); b.box(x - .36, y - .55, 1.75, x + .36, y + .55, 1.95, 'AcWhite')
            for s in (-1, 1): b.box(x + s * .33 - .03, y - .47, .75, x + s * .33 + .03, y - .40, 1.0, 'Rubber'); t = np.linspace(0, 1, 12); b.tube([(x + s * (.36 + .22 * math.sin(np.pi * k)), y - .44 + .05 * k, 1.45 - 1.15 * math.sin(np.pi * k * .8) * .8) for k in t], .016, 'Rubber', 6)
    # price pillar
    b.cbox((-7.4, 180.5, 0), (.3, 1.7, 6.4), 'PaintRed'); b.box(-7.58, 179.75, 1.4, -7.22, 181.25, 5.9, 'AcWhite')
    # shop
    x0, y0, x1, y1, h = -38, 186, -26, 204, 3.6; wallbox(b, x1, y0, x1, y1, 0, h, 'TileWhite', 'Plaster', .24, [(1.2, .75, 6.2, 2.7), (8.0, 0, 9.8, 2.45), (11.2, .75, 16.8, 2.7)]); frame(b, x1, y0, x1, y1, 0, 1.2, .75, 6.2, 2.7, mull=3, glass='Glass', broken=True); frame(b, x1, y0, x1, y1, 0, 11.2, .75, 16.8, 2.7, mull=4, glass='Glass')
    frame(b, x1, y0, x1, y1, 0, 8.0, 0, 9.8, 2.45); wallbox(b, x0, y0, x1, y0, 0, h, 'TileWhite', 'Plaster'); wallbox(b, x1, y1, x0, y1, 0, h, 'TileWhite', 'Plaster'); wallbox(b, x0, y1, x0, y0, 0, h, 'Brick', 'Plaster', .24, [(2.6, 0, 3.7, 2.15), (10, 1.2, 12, 2.3)]); frame(b, x0, y1, x0, y0, 0, 10, 1.2, 12, 2.3, bars=True, glass='GlassDark', mull=2)
    slab(b, x0, y0, x1, y1, .05, 'FloorTile'); slab(b, x0, y0, x1, y1, 3.0, 'Ceiling', False); slab(b, x0 - .3, y0 - .3, x1 + .5, y1 + .3, h, 'Roof'); b.box(x0 - .3, y0 - .3, h, x1 + .5, y1 + .3, h + .55, 'AcWhite', 'tb'); W_ = Wall(b, (x1 + .56, y0), (x1 + .56, y1)); W_.box(3, 2.95, -.2, 15, 3.75, .02, 'MetalRust'); W_.rect(3, 2.98, 15, 3.72, .03, 'SignMart', [(0, 0), (1, 0), (1, 1), (0, 1)])
    for k in range(4): shelf(b, -29.3 - k * 1.95, 189.6, 90, 3.6, 40 + k, .05); shelf(b, -28.7 - k * 1.95, 189.6, 270, 3.6, 60 + k, .05)
    for k in range(3): shelf(b, -30.2 - k * 2.6, 203.6, 0, 2.3, 80 + k, .05, 2.0)
    b.box(-28.4, 196.6, .05, -27.6, 201.4, 1.0, 'WoodDark'); b.box(-28.5, 196.5, 1.0, -27.5, 201.5, 1.05, 'FloorTile'); b.cbox((-28, 198, 1.05), (.36, .42, .34), 'Plastic', 12); b.cbox((-28.1, 200.6, 1.05), (.5, .3, .24), 'Plastic', -20)
    for k in range(3): xx = -37.45; yy = 189.0 + k * 1.02; b.box(xx - .38, yy - .48, .05, xx + .38, yy + .48, 2.05, 'AcWhite', 'e'); b.box(xx - .30, yy - .43, .2, xx + .30, yy + .43, 1.9, 'BlackV', 'e'); b.q((xx + .385, yy - .46, .15), (xx + .385, yy + .46, .15), (xx + .385, yy + .46, 1.98), (xx + .385, yy - .46, 1.98), 'Glass'); [b.cyl((xx + rng.uniform(-.2, .2), yy + rng.uniform(-.36, .36), .22 + .42 * int(rng.integers(0, 4))), .033, .033, .21, 'GoodsA', 8, tuple(rng.uniform(.4, 1, 3))) for _ in range(12)]
    # yard: walls, gate frame, shed
    hw = 2.7
    for p, q, ho in (((-56, 182), (-38, 182), []), ((-38, 182), (-38, 186), []), ((-38, 204), (-38, 212), []), ((-38, 212), (-45, 212), []), ((-49, 212), (-56, 212), []), ((-56, 212), (-56, 199.5), []), ((-56, 194.5), (-56, 182), [])): wallbox(b, *q, *p, 0, hw, 'Brick', 'Brick', .24); w = Wall(b, p, q); w.box(-.06, hw, -.18, w.L + .06, hw + .10, .18, 'Concrete')
    for x in (-49.15, -44.85): b.cbox((x, 212, 0), (.4, .4, 3.6), 'Concrete')
    b.box(-49.3, 211.75, 3.25, -44.7, 212.25, 3.85, 'MetalRust'); wallbox(b, -49, 212.2, -45, 212.2, 3.2, 3.3, 'MetalRust')
    b.box(-55.6, 183, 2.35, -49.2, 188.6, 2.45, 'MetalRust'); [b.cbox((x, y, 0), (.10, .10, 2.35), 'MetalRust') for x in (-55.4, -49.4) for y in (183.3, 188.4)]
    # torn gap in the wall
    for k in range(26): b.cbox((-56 + rng.normal() * .7, rng.uniform(193.6, 200.4), -.05), (rng.uniform(.12, .5), rng.uniform(.1, .35), rng.uniform(.08, .3)), 'Brick', rng.uniform(0, 180))
    # fence closing the road side
    for y0_, y1_, x_ in ((206.8, 214, -26), ): pass
    fence(b, [(-26, 204), (-26, 211), (-9.5, 211)]); b.save('town', 'Gas')
def fence(b, P, h=2.3):
    for (x0, y0), (x1, y1) in zip(P[:-1], P[1:]):
        L = math.hypot(x1 - x0, y1 - y0); n = max(1, round(L / 2.4))
        for k in range(n + 1): t = k / n; b.tube([(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, -.1), (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, h + .1)], .03, 'MetalRust', 6)
        P4 = [(x0, y0, .05), (x1, y1, .05), (x1, y1, h), (x0, y0, h)]; uv = [(0, 0), (L, 0), (L, h), (0, h)]; b.q(*P4, 'Mesh', uv); b.q(*P4[::-1], 'Mesh', uv[::-1]); b.tube([(x0, y0, h), (x1, y1, h)], .022, 'MetalRust', 6)

def clinic():
    global rng; rng = np.random.default_rng(5); b = B(); h = 3.2; F = 'Terrazzo'; I = 'ClinicWall'; O = 'TileWhite'
    # outside shell, x -12..12, y 256..297
    wallbox(b, -12, 256, 12, 256, 0, h + .3, O, I, .26, [(1.2, .95, 4.4, 2.5), (5.6, .95, 8.6, 2.5), (10.7, 0, 13.3, 2.5), (15.4, .95, 18.4, 2.5), (19.6, .95, 22.8, 2.5)])
    for a0, a1 in ((1.2, 4.4), (5.6, 8.6), (15.4, 18.4), (19.6, 22.8)): frame(b, -12, 256, 12, 256, 0, a0, .95, a1, 2.5, mull=2, glass='GlassDark', bars=True)
    frame(b, -12, 256, 12, 256, 0, 10.7, 0, 13.3, 2.5, mull=2); ho = [(k, 1.0, k + 2.2, 2.5) for k in (3, 11.5, 15, 22, 26, 33, 37)]
    wallbox(b, 12, 256, 12, 297, 0, h + .3, O, I, .26, ho); wallbox(b, -12, 297, -12, 256, 0, h + .3, O, I, .26, ho); [frame(b, 12, 256, 12, 297, 0, *q, mull=2, glass='GlassDark', bars=True) for q in ho]; [frame(b, -12, 297, -12, 256, 0, *q, mull=2, glass='GlassDark', bars=True, broken=i == 5) for i, q in enumerate(ho)]
    wallbox(b, 12, 297, -12, 297, 0, h + .3, O, I, .26, [(11.35, 0, 12.65, 2.15), (2, 1, 5, 2.5), (18, 1, 21, 2.5)])
    slab(b, -12, 256, 12, 297, .05, F); slab(b, -12, 256, 12, 297, h, 'Ceiling', False)
    # two more storeys as a shell, flat roof
    for f in range(1, 3):
        z = h + .3 + (f - 1) * 3.2
        for p, q in (((-12, 256), (12, 256)), ((12, 256), (12, 297)), ((12, 297), (-12, 297)), ((-12, 297), (-12, 256))):
            L = math.dist(p, q); n = int(L // 4); hs = [(L / n * (k + .5) - 1.1, 1.0, L / n * (k + .5) + 1.1, 2.5) for k in range(n)]; wallbox(b, *p, *q, z, z + 3.2, O, O, .26, hs)
            for k, q2 in enumerate(hs): frame(b, *p, *q, z, *q2, mull=2, glass='GlassDark'); 
        slab(b, -12, 256, 12, 297, z + .02, 'BlackV')
    zt = h + .3 + 6.4; slab(b, -12, 256, 12, 297, zt, 'Roof'); [b.box(*q, 'Concrete') for q in ((-12.2, 255.8, zt, 12.2, 256.1, zt + .9), (-12.2, 296.9, zt, 12.2, 297.2, zt + .9), (-12.2, 256, zt, -11.9, 297, zt + .9), (11.9, 256, zt, 12.2, 297, zt + .9))]
    b.box(-4, 252.6, 3.15, 4, 256, 3.4, 'Concrete'); [b.cyl((x, 253, 0), .2, .2, 3.15, 'TileWhite', 16) for x in (-3.6, 3.6)]; Wall(b, (-5, 255.80), (5, 255.80)).rect(0, 3.55, 10, 4.85, 0, 'SignClinic', [(0, 0), (1, 0), (1, 1), (0, 1)]); b.box(-2.2, 253.8, 0, 2.2, 256, .05, 'Terrazzo')
    # corridor x -1.6..1.6 from y 266
    D = lambda y: (y, 0, y + 1.05, 2.12)
    wallbox(b, -1.6, 297, -1.6, 266, .05, h, I, I, .18, [D(297 - 271.5), D(297 - 282.0), D(297 - 292.5)]); wallbox(b, 1.6, 266, 1.6, 297, .05, h, I, I, .18, [D(3.4), (5.4, 1.0, 7.6, 2.3), D(12.0), D(22.5)])
    wallbox(b, -12, 266, -1.6, 266, .05, h, I, I, .18); wallbox(b, 1.6, 266, 12, 266, .05, h, I, I, .18); [wallbox(b, -12, y, -1.6, y, .05, h, I, I, .18) for y in (276, 287)]; [wallbox(b, 1.6, y, 12, y, .05, h, I, I, .18) for y in (275, 285)]
    for y, x in ((271.5 - 1.05, -1.6), (282 - 1.05, -1.6), (292.5 - 1.05, -1.6)): frame(b, x, 297, x, 266, .05, 297 - y - 1.05, 0, 297 - y, 2.12, 'WoodGreen', .07, .22)
    for a in (3.4, 12.0, 22.5): frame(b, 1.6, 266, 1.6, 297, .05, a, 0, a + 1.05, 2.12, 'WoodGreen', .07, .22)
    frame(b, 1.6, 266, 1.6, 297, .05, 5.4, 1.0, 7.6, 2.3, 'WoodGreen', .06, .2, 2, 'Glass')
    # skirting pipes, ceiling lamps
    for x in (-1.35, 1.35): b.tube([(x, 266.2, 2.95), (x, 296.8, 2.95)], .045, 'Pvc', 8)
    for y in (258.5, 262.5): [b.box(x - .6, y - .1, h - .07, x + .6, y + .1, h, 'LampGlass') for x in (-7, 0, 7)]
    for y in range(269, 297, 6): b.box(-.6, y - .1, h - .07, .6, y + .1, h, 'LampGlass')
    # furniture
    b.box(4.0, 262.4, .05, 10.5, 263.0, 1.1, 'WoodGreen'); b.box(3.9, 262.2, 1.1, 10.6, 263.2, 1.15, F); bench(b, -9.5, 258, 0); bench(b, -6.5, 258, 0); bench(b, -9.5, 260.6, 0); bench(b, -3.4, 264.8, 90)
    for x in (-10.9, -9.2, -7.5, -5.8): cabinet(b, x, 267.0 if x > -9 else 275.4, 0 if x < -9 else 180)
    [cabinet(b, x, 275.35, 0) for x in (-7.5, -5.8, -4.1)]; b.box(-6.5, 270.5, .05, -3.6, 271.3, .95, 'WoodGreen')
    for x, y, a in ((-10.4, 278.6, 0), (-10.4, 281.4, 4), (-10.4, 284.6, -3), (-5.2, 285.4, 90), (-10.4, 289.4, 0), (-10.4, 292.4, -6), (-6.4, 295.2, 90)): bed(b, x, y, a)
    b.box(3.2, 267.4, .05, 6.2, 268.1, .78, 'WoodGreen'); b.box(9.9, 268, .05, 11.4, 273, .8, 'WoodGreen'); cabinet(b, 8.0, 274.5, 0); cabinet(b, 9.7, 274.5, 0); b.box(6, 278, .05, 8.2, 279.1, .78, 'WoodDark'); cabinet(b, 11.5, 277.4, 90); cabinet(b, 11.5, 279.1, 90)
    for x, y, a in ((9.8, 287.4, 0), (9.8, 291.4, 5), (5.5, 295.5, 90)): bed(b, x, y, a)
    b.tube([(6.5, 290, .1), (6.5, 290, 2.3)], .02, 'Alu', 6); b.cyl((6.5, 290, 2.3), .34, .30, .1, 'AcWhite', 16)
    b.save('town', 'Clinic')
def bench(b, x, y, yaw):
    for k in (-.9, -.3, .3, .9): a = math.radians(yaw); b.cbox((x + k * math.cos(a), y + k * math.sin(a), .43), (.52, .46, .04), 'Alu', yaw); b.cbox((x + k * math.cos(a) - .22 * math.sin(a), y + k * math.sin(a) + .22 * math.cos(a), .5), (.52, .04, .40), 'Alu', yaw)
    b.cbox((x, y, .36), (2.3, .06, .06), 'MetalDark', yaw); [b.cbox((x + k * math.cos(math.radians(yaw)), y + k * math.sin(math.radians(yaw)), .05), (.05, .5, .33), 'MetalDark', yaw) for k in (-.95, .95)]
def cabinet(b, x, y, yaw):
    b.cbox((x, y, .05), (1.5, .45, .85), 'WoodGreen', yaw); a = math.radians(yaw); T = lambda u, v: (x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a)); b.cbox((*T(0, .2), .9), (1.5, .04, 1.15), 'AcWhite', yaw); [b.cbox((*T(k, 0), .9), (.04, .42, 1.15), 'AcWhite', yaw) for k in (-.73, 0, .73)]; [b.cbox((*T(0, 0), z), (1.5, .4, .02), 'AcWhite', yaw) for z in (1.25, 1.62, 2.03)]
    for z in (.91, 1.27, 1.64):
        for k in range(9):
            if rng.random() < .45: b.cbox((*T(rng.uniform(-.66, .66), rng.uniform(-.08, .1)), z), (rng.uniform(.04, .1), rng.uniform(.04, .1), rng.uniform(.07, .2)), rng.choice(['GoodsA', 'GoodsB', 'AcWhite']), yaw + rng.uniform(-20, 20), col=tuple(rng.uniform(.6, 1, 3)))
def bed(b, x, y, yaw):
    a = math.radians(yaw); T = lambda u, v: (x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a)); b.cbox((x, y, .50), (2.0, .9, .05), 'AcWhite', yaw); b.cbox((*T(.02, 0), .55), (1.92, .84, .13), 'Sheet', yaw); b.cbox((*T(-.75, 0), .68), (.36, .56, .1), 'Sheet', yaw + 8)
    for u in (-.97, .97): [b.tube([(*T(u, v), .05), (*T(u, v), 1.0 if u < 0 else .85)], .018, 'AcWhite', 6) for v in (-.42, .42)]; b.tube([(*T(u, -.42), 1.0 if u < 0 else .85), (*T(u, .42), 1.0 if u < 0 else .85)], .018, 'AcWhite', 6)

def bridge():
    b = B(); y0, y1 = 446, 487; n = 16; t = np.linspace(0, 1, n + 1)               # local z = 0 at deck
    b.box(-4.4, y0, -.9, 4.4, y1, -.02, 'Concrete', 't'); slab(b, -4.4, y0, 4.4, y1, 0, 'Asphalt2')
    for s in (-1, 1):
        x = s * 4.2; b.box(min(x, x - s * .9), y0, 0, max(x, x - s * .9), y1, .16, 'Concrete')
        for y in np.arange(y0 + .2, y1, 2.05): b.cbox((x, y, .1), (.24, .24, 1.12), 'Stone'); b.cbox((x, y, 1.22), (.30, .30, .16), 'Stone'); b.cyl((x, y, 1.38), .10, .02, .16, 'Stone', 8)
        for y in np.arange(y0 + 1.22, y1 - 1, 2.05): b.cbox((x, y, .98), (.14, 1.85, .13), 'Stone'); b.cbox((x, y, .22), (.12, 1.85, .10), 'Stone'); b.cbox((x, y, .34), (.09, 1.55, .54), 'Stone')
    for c in (456.5, 476.5):                                                       # two arches
        a = np.linspace(np.pi, 0, 15); R = 8.5
        for s in (-1, 1): P = [(s * 4.35, c + R * math.cos(q), -6.6 + 5.4 * math.sin(q)) for q in a]; [b.q(p, q, (q[0], q[1], -.85), (p[0], p[1], -.85), 'Stone') if s > 0 else b.q(q, p, (p[0], p[1], -.85), (q[0], q[1], -.85), 'Stone') for p, q in zip(P[:-1], P[1:])]
        for p, q in zip(a[:-1], a[1:]): f = lambda s, k: (s * 4.35, c + R * math.cos(k), -6.6 + 5.4 * math.sin(k)); b.q(f(-1, p), f(1, p), f(1, q), f(-1, q), 'Stone')
    b.box(-4.6, 464.6, -9, 4.6, 468.4, -.9, 'Stone'); b.box(-5, 445, -8, 5, 448.2, -.02, 'Stone'); b.box(-5, 485, -8, 5, 488, -.02, 'Stone'); b.save('town', 'Bridge')

def station():
    global rng; rng = np.random.default_rng(9); b = B(); hw = 2.6                   # z = 0 at yard level (18)
    seg = [((-25, 558), (-2.8, 558)), ((2.8, 558), (23, 558)), ((23, 558), (23, 573)), ((23, 581), (23, 584)), ((23, 592), (23, 606)), ((23, 606), (-25, 606)), ((-25, 606), (-25, 558))]
    for p, q in seg: wallbox(b, *p, *q, -.6, hw, 'BrickPaint', 'BrickPaint', .26); w = Wall(b, p, q); w.box(-.05, hw, -.2, w.L + .05, hw + .12, .2, 'Concrete')
    for x in (-3, 3): b.cbox((x, 558, -.6), (.6, .6, 4.0), 'BrickPaint'); b.cbox((x, 558, 3.4), (.8, .8, .16), 'Concrete')
    Wall(b, (-3.5, 557.6), (-2.5, 557.6)).rect(.26, .6, .74, 3.0, .11, 'SignRadio', [(0, 0), (0, 1), (1, 1), (1, 0)])
    # look-out railing on the east side
    for y in np.arange(584.3, 592, .95): b.tube([(23, y, -.3), (23, y, 1.1)], .03, 'MetalRust', 6)
    for z in (.45, 1.1): b.tube([(23, 584.2, z), (23, 591.9, z)], .028, 'MetalRust', 6)
    # building x -9..7, y 590..602, door at (0,590); studio on the left behind glass
    h = 3.1; wallbox(b, -9, 590, 7, 590, 0, h + .3, 'TileWhite', 'Plaster', .26, [(1.2, .95, 3.6, 2.4), (5.0, .95, 7.2, 2.4), (8.4, 0, 9.6, 2.15), (11.2, .95, 14.4, 2.4)]); [frame(b, -9, 590, 7, 590, 0, *q, mull=2, glass='GlassDark', bars=True) for q in ((1.2, .95, 3.6, 2.4), (5.0, .95, 7.2, 2.4), (11.2, .95, 14.4, 2.4))]
    wallbox(b, 7, 590, 7, 602, 0, h + .3, 'TileWhite', 'Plaster', .26, [(4, 1, 7, 2.4)]); frame(b, 7, 590, 7, 602, 0, 4, 1, 7, 2.4, mull=2, glass='GlassDark', bars=True); wallbox(b, 7, 602, -9, 602, 0, h + .3, 'TileWhite', 'Plaster'); wallbox(b, -9, 602, -9, 590, 0, h + .3, 'TileWhite', 'Plaster')
    slab(b, -9, 590, 7, 602, .05, 'OldWoodFloor'); slab(b, -9, 590, 7, 602, h, 'Ceiling', False); slab(b, -9.4, 589.4, 7.4, 602.4, h + .3, 'Roof'); [b.box(*q, 'Concrete') for q in ((-9.4, 589.3, h + .3, 7.4, 589.6, h + .8), (-9.4, 602.2, h + .3, 7.4, 602.5, h + .8), (-9.5, 589.4, h + .3, -9.2, 602.4, h + .8), (7.2, 589.4, h + .3, 7.5, 602.4, h + .8))]
    wallbox(b, -3, 602, -3, 590, .05, h, 'Acoustic', 'Plaster', .18, [(1.5, .9, 5.5, 2.2), (8.0, 0, 9.0, 2.1)]); frame(b, -3, 602, -3, 590, .05, 1.5, .9, 5.5, 2.2, 'WoodDark', .06, .2, 1, 'Glass'); frame(b, -3, 602, -3, 590, .05, 8, 0, 9, 2.1, 'WoodDark', .07, .22)
    # transmitter racks, desk, mixer, bed, stove
    for k in range(4): x = 6.35; y = 593.2 + k * .95; rack(b, x, y)
    b.box(-1.6, 598.6, .05, 2.8, 599.5, .80, 'WoodDark'); b.cbox((-.4, 599.0, .8), (1.1, .55, .13), 'Plastic', 0); [b.cyl((-.8 + .1 * k, 598.9 + .1 * (k % 3), .93), .012, .012, .025, 'AcWhite', 6) for k in range(9)]; b.tube([(.6, 599.2, .8), (.6, 599.1, 1.15), (.45, 598.85, 1.22)], .012, 'MetalDark', 6); b.sphere((.43, 598.82, 1.22), .035, 'MetalDark', 10, 7)
    b.cbox((1.7, 599.1, .8), (.5, .4, .36), 'Plastic', 8); bed(b, -6.4, 600.6, 0); b.box(-8.8, 591, .05, -8.2, 595, .75, 'WoodDark'); b.cyl((5.6, 600.8, .05), .22, .22, .6, 'MetalRust', 14); b.tube([(5.6, 600.8, .6), (5.6, 600.8, 2.9)], .06, 'MetalRust', 8)
    b.save('town', 'Station'); mast()
def rack(b, x, y):
    b.box(x - .4, y - .42, .05, x + .4, y + .42, 2.1, 'RackGreen')
    for z in (.3, .72, 1.14, 1.56): b.box(x - .43, y - .37, z, x - .39, y + .37, z + .36, 'MetalDark'); b.cyl_ = None; [b.cbox((x - .435, y - .28 + .11 * k, z + .24), (.015, .035, .035), 'LedGreen' if (k + int(z * 7)) % 3 else 'LedRed') for k in range(6)]; [b.cbox((x - .44, y - .22 + .22 * k, z + .1), (.03, .07, .07), 'AcWhite') for k in range(3)]
def mast():
    b = B(); H = 46; n = 23
    def leg(k, z): r = 1.7 * (1 - z / H) + .28; a = math.radians(90 + 120 * k); return (r * math.cos(a), r * math.sin(a), z)
    zs = np.linspace(0, H, n + 1)
    for i in range(n):
        slot = 'PaintRed' if (i // 3) % 2 == 0 else 'AcWhite'
        for k in range(3): b.tube([leg(k, zs[i]), leg(k, zs[i + 1])], .055, slot, 6, cap=False); b.tube([leg(k, zs[i]), leg((k + 1) % 3, zs[i])], .025, slot, 5, cap=False); b.tube([leg(k, zs[i]), leg((k + 1) % 3, zs[i + 1])], .022, slot, 5, cap=False)
    b.tube([(0, 0, H - .5), (0, 0, H + 5)], .05, 'Alu', 6); [b.tube([(-1.1, 0, H + z), (1.1, 0, H + z)], .02, 'Alu', 5) for z in (1.4, 2.4, 3.4)]; b.sphere((0, 0, H + .4), .16, 'LedRed', 10, 7); [b.sphere(leg(0, z), .11, 'LedRed', 8, 6) for z in (16, 31)]
    for z, a in ((9.5, 200), (9.5, 320), (10.6, 90)): horn(b, (.9 * math.cos(math.radians(a)), .9 * math.sin(math.radians(a)), z), a)
    b.cbox((0, 0, -.6), (4.6, 4.6, .75), 'Concrete'); b.save('town', 'Mast')
def horn(b, p, yaw):
    a = math.radians(yaw); d = np.array([math.cos(a), math.sin(a), -.12]); pr = [(0, .05), (.16, .06), (.30, .10), (.42, .17), (.52, .27), (.545, .28)]; b.tube([tuple(np.array(p) + d * u) for u, _ in pr], [r for _, r in pr], 'HornGrey', 18, cap=False); b.tube([tuple(np.array(p) + d * u) for u, _ in pr[::-1]], [r - .008 for _, r in pr[::-1]], 'MetalDark', 18, cap=True)
def doors():
    def one(n, w, h, slot, kind='wood', gl=None):
        b = B(); b.box(0, -.022, 0, w, .022, h, slot)
        if kind == 'panel': [b.box(.12, s * .022 - .008, z0, w - .12, s * .022 + .008, z1, slot) for s in (-1, 1) for z0, z1 in ((.18, .95), (1.12, h - .18))]
        if gl: b.box(.18, -.026, h - .85, w - .18, .026, h - .2, gl)
        for s in (-1, 1): b.tube([(w - .09, s * .03, 1.0), (w - .09, s * .075, 1.0), (w - .20, s * .075, 1.0)], .010, 'Alu', 6); b.box(w - .13, s * .026 - .004, .93, w - .05, s * .026 + .004, 1.1, 'Alu')
        b.save('town', n)
    one('DoorWood', 1.0, 2.1, 'WoodGreen', 'panel'); one('DoorWard', 1.0, 2.1, 'WoodGreen', 'panel', 'GlassDark'); one('DoorSteel', 1.07, 2.12, 'MetalPaint'); one('DoorStudio', 1.15, 2.12, 'MetalPaint', 'panel')
    b = B(); w, h = .9, 2.45; [b.box(*q, 'Alu') for q in ((0, -.025, 0, .06, .025, h), (w - .06, -.025, 0, w, .025, h), (0, -.025, 0, w, .025, .1), (0, -.025, h - .07, w, .025, h), (0, -.025, .95, w, .025, 1.02))]; b.q((0, 0, 0), (w, 0, 0), (w, 0, h), (0, 0, h), 'Glass'); b.q((w, .004, 0), (0, .004, 0), (0, .004, h), (w, .004, h), 'Glass'); b.tube([(w - .14, .06, .9), (w - .14, .06, 1.3)], .012, 'Alu', 6); b.tube([(w - .14, -.06, .9), (w - .14, -.06, 1.3)], .012, 'Alu', 6); b.save('town', 'DoorGlass')
    b = B(); W_, H_ = 4.0, 3.2; b.q((-W_ / 2, -.05, 0), (W_ / 2, -.05, 0), (W_ / 2, -.05, H_), (-W_ / 2, -.05, H_), 'Shutter', [(0, 0), (1.25, 0), (1.25, 1), (0, 1)]); b.q((W_ / 2, .05, 0), (-W_ / 2, .05, 0), (-W_ / 2, .05, H_), (W_ / 2, .05, H_), 'Shutter', [(0, 0), (1.25, 0), (1.25, 1), (0, 1)]); b.box(-W_ / 2, -.05, 0, W_ / 2, .05, .12, 'MetalRust'); b.save('town', 'Roller')
    b = B(); W_, H_ = 5.4, 2.3; [b.box(x - .03, -.03, .1, x + .03, .03, H_, 'MetalPaint') for x in np.linspace(-W_ / 2, W_ / 2, 7)]; [b.box(-W_ / 2, -.035, z, W_ / 2, .035, z + .06, 'MetalPaint') for z in (.1, 1.1, H_ - .05)]; b.q((-W_ / 2, .0, .14), (W_ / 2, 0, .14), (W_ / 2, 0, 1.12), (-W_ / 2, 0, 1.12), 'MetalPaint'); b.q((W_ / 2, .002, .14), (-W_ / 2, .002, .14), (-W_ / 2, .002, 1.12), (W_ / 2, .002, 1.12), 'MetalPaint'); [b.tube([(x, 0, 1.12), (x, 0, H_ + .18)], .011, 'MetalPaint', 5) for x in np.arange(-W_ / 2 + .15, W_ / 2, .15)]; b.save('town', 'Gate')
SIGNS = ['SignMian', 'SignYao', 'SignWujin', 'SignLifa', 'SignShouji', 'SignChaoshi', 'SignZhaodai', 'SignPhoto', 'SignWangba', 'SignShouyi', 'SignJiu', 'SignShaokao']
if __name__ == '__main__':
    todo = sys.argv[1:] or ['shops', 'gas', 'clinic', 'bridge', 'station', 'doors']
    if 'shops' in todo:
        fr = ['half', 'shut', 'broken', 'glass', 'shut', 'glass', 'shut', 'broken', 'shut', 'half', 'glass', 'shut']; tl = ['TileWhite', 'PlasterOut', 'TileGreen', 'TileWhite', 'PlasterOut', 'TilePink', 'TileWhite', 'PlasterOut', 'TileGreen', 'Brick', 'TileWhite', 'TilePink']; ws = [5.2, 6.4, 4.6, 5.6, 4.4, 7.2, 6.8, 5.0, 5.8, 4.8, 6.0, 5.4]; fl = [3, 2, 3, 2, 3, 3, 4, 2, 3, 2, 3, 3]
        for i in range(12): shop(i, ws[i], fl[i], SIGNS[i], fr[i], tl[i], 100 + i, 7, i in (0, 2, 3, 5, 7, 10))
    for k in ('gas', 'clinic', 'bridge', 'station', 'doors'): (k in todo) and globals()[k]()
