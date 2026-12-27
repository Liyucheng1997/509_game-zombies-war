"""Vehicles, wrecks and street clutter. Forward is +x for vehicles."""
from kit import *; import struct
from gen_town import horn, fence, frame
from land import vn
OUTC = os.path.join(ROOT, 'Art/mesh/cars')
def read(n):
    d = open(os.path.join(OUTC, f'_{n}.mbin'), 'rb').read(); nv, nt, ns = struct.unpack('<iii', d[4:16]); o = 16; S = []
    for _ in range(ns): l = struct.unpack('<i', d[o:o + 4])[0]; S.append(d[o + 4:o + 4 + l].decode()); o += 4 + l
    def g(c, t, w): nonlocal o; a = np.frombuffer(d, t, c * w, o).reshape(-1, w); o += a.nbytes; return a
    v, n_, uv, c, T, M = g(nv, '<f4', 3) / 100. * [1, -1, 1], g(nv, '<f4', 3) * [1, -1, 1], g(nv, '<f4', 2) * [1, -1] + [0, 1], g(nv, 'u1', 4) / 255., g(nt, '<i4', 3), g(nt, '<i4', 1)[:, 0]; return v, n_, uv, c, T, M, S
WH = dict(Sedan=('WheelA', 1.42, .80, .345), Police=('WheelA', 1.42, .80, .345), Van=('WheelA', 1.60, .88, .36), Pickup=('WheelC', 1.67, .86, .405), Suv=('WheelC', 1.46, .85, .395), Hatch=('WheelA', 1.27, .76, .33))
def car(name, src, crash=0., seed=0, flat=(), noglass=0., side=0.):
    r = np.random.default_rng(seed); m = Mesh(); v, n, uv, c, T, M, S = read(src); v = v.copy(); n = n.copy()
    if crash:
        x0, x1 = v[:, 0].min(), v[:, 0].max(); k = np.clip((v[:, 0] - (x1 - 1.15)) / 1.15, 0, 1) ** 1.3; q = vn(v[:, 1] * 3.3 + 5 + seed, v[:, 2] * 4.1 + 3, seed) - .35; q2 = vn(v[:, 0] * 7 + seed, v[:, 1] * 7 + v[:, 2] * 5, seed + 3) - .5; v[:, 0] -= k * (.55 * q + .22) * crash; v[:, 2] += k * (q2 * .24 + .06) * crash; v[:, 1] += k * q2 * .14 * crash; n[:] = n + np.c_[q2, q - .2, q2 * .5] * (k * .8 * crash)[:, None]; n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
    if side: k = np.exp(-((v[:, 0] - .2) / .7) ** 2) * np.clip(v[:, 1], 0, 1); v[:, 1] -= k * side * .45
    for i, s in enumerate(S):
        f = M == i; t = T[f]
        if s == 'CarGlass' and noglass: ce = v[t].mean(1); hole = vn(ce[:, 0] * 1.3 + seed, ce[:, 1] * 1.3 + 4, seed + 9) < noglass; t = t[~hole]
        if len(t): u, j = np.unique(t, return_inverse=True); m.add(v[u], j.reshape(-1, 3), s, n=n[u], uv=uv[u], c=c[u])
    w, wx, wy, wr = WH[src]; wv, wn, wu, wc, wt, wm, ws = read(w)
    for i, (sx, sy) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1))):
        a = r.uniform(0, 6); R_ = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]]); st = r.uniform(-.35, .35) if sx > 0 else 0; Z = np.array([[math.cos(st), -math.sin(st), 0], [math.sin(st), math.cos(st), 0], [0, 0, 1]]); p = wv @ R_.T @ Z.T + [sx * wx - (crash * .16 if sx > 0 else 0), sy * wy, wr]; nn = wn @ R_.T @ Z.T
        if i in flat: p[:, 2] = np.maximum(p[:, 2], .075) 
        for k, s in enumerate(ws): t = wt[wm == k]; u, j = np.unique(t, return_inverse=True); m.add(p[u], j.reshape(-1, 3), s, n=nn[u], uv=wu[u], c=wc[u])
    if flat: 
        for q in range(len(m.v)): x = m.v[q]; m.v[q] = x - [0, 0, .06] * (x[:, 2:3] > .12)
    m.save(os.path.join(OUTC, f'SM_{name}.mbin')); print(name, sum(len(t) for t in m.t), flush=True)
def bigwheel(b, x, y, r=.52, w=.30, dual=False):
    for k in ((0,) if not dual else (-.17, .17)):
        Y = y + k; pts = [(r * .60, -w * .44), (r * .80, -w * .5), (r * .96, -w * .46), (r, -w * .30), (r, w * .30), (r * .96, w * .46), (r * .80, w * .5), (r * .60, w * .44)]; seg = 32; a = np.linspace(0, 2 * np.pi, seg + 1); P = np.array(pts); d = np.gradient(P, axis=0); N = np.c_[d[:, 1], -d[:, 0]]; N /= np.linalg.norm(N, axis=1, keepdims=True); V, NN = [], []
        for (rr, yy), (nr, ny) in zip(P, N): V.append(np.c_[x + rr * np.cos(a), np.full(seg + 1, Y + yy), r + rr * np.sin(a)]); NN.append(np.c_[nr * np.cos(a), np.full(seg + 1, ny), nr * np.sin(a)])
        V, NN = np.concatenate(V), np.concatenate(NN); i, j = np.meshgrid(np.arange(len(P) - 1), np.arange(seg), indexing='ij'); q = (i * (seg + 1) + j).ravel(); T = np.r_[np.c_[q, q + 1, q + seg + 2], np.c_[q, q + seg + 2, q + seg + 1]]; f = (np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]) * NN[T[:, 0]]).sum(1) < 0; T[f] = T[f][:, ::-1]; b.m.add(V, T, 'CarTire', n=NN); s = 1 if y > 0 else -1; b.tube([(x, Y - w * .30, r), (x, Y + w * .30, r)], r * .60, 'MetalRust', 24); b.tube([(x, Y, r), (x, Y + s * w * .42, r)], r * .20, 'MetalRust', 14)
def cab(b, x, col='CabBlue', interior=True):
    """cab-over tractor, nose at x"""
    W_ = 1.24; X0 = x - 2.15; pr = [(x - .06, .55), (x + .02, 1.0), (x + .0, 1.65), (x - .10, 1.72), (x - .34, 2.78), (x - .62, 3.02), (X0, 3.10)]                       # windscreen between points 3 and 4
    for s in (-1, 1):
        side = [(X0, .95), (x - .1, .95), *pr[1:], ]; w0, w1, z0, z1 = x - 1.18, x - .22, 1.72, 2.68
        P = lambda u, z, d=0: (u, s * (W_ + d - .05 * max(0, z - 1.7)), z); F = lambda q, sl, uv=None: b.q(*(q if s < 0 else q[::-1]), sl, uv)
        F([P(X0, .95), P(x - .02, .95), P(x, 1.65), P(X0, 1.65)], col); F([P(X0, 1.65), P(x, 1.65), P(x - .10, z0), P(X0, z0)], col); F([P(X0, z0), P(w0, z0), P(w0, z1), P(X0, z1)], col); F([P(w1 + .02, z0), P(x - .10, z0), P(x - .335, z1), P(w1 - .20, z1)], col); F([P(X0, z1), P(x - .335, z1), P(x - .62, 3.02), P(X0, 3.10)], col); F([P(w0, z0), P(w1 + .02, z0), P(w1 - .20, z1), P(w0, z1)], 'CarGlass')
        for a, c in ((P(w0, z0, .01), P(w0, z1, .01)), (P(w0, z1, .01), P(w1 - .20, z1, .01)), (P(w1 - .20, z1, .01), P(w1 + .02, z0, .01)), (P(w0, z0, .01), P(w1 + .02, z0, .01)), (P(w0 - .03, .98, .006), P(w0 - .03, z1, .006)), (P(w0, .98, .006), P(x - .16, .98, .006))): b.tube([a, c], .013, 'CarTrim', 6)
        b.box(w0 + .05, min(s * (W_ + .03), s * W_), 1.42, w0 + .22, max(s * (W_ + .03), s * W_), 1.47, 'CarTrim'); b.box(X0 + .7, min(s * .8, s * W_), .45, x - .5, max(s * .8, s * W_), .55, 'CarTrim'); b.box(X0 + .7, min(s * .8, s * (W_ - .05)), .78, x - .5, max(s * .8, s * (W_ - .05)), .84, 'CarTrim')
        b.tube([(x - .12, s * W_, 2.5), (x + .12, s * (W_ + .24), 2.55), (x + .12, s * (W_ + .26), 1.75), (x - .05, s * W_, 1.70)], .016, 'CarTrim', 6); b.box(x + .05, min(s * (W_ + .13), s * (W_ + .37)), 1.92, x + .13, max(s * (W_ + .13), s * (W_ + .37)), 2.42, 'CarTrim'); b.q(*[(x + .048, s * (W_ + .25) + dy, z) for dy, z in ((.10, 1.95), (-.10, 1.95), (-.10, 2.39), (.10, 2.39))], 'CarChrome')
    for (x0, z0), (x1, z1), sl in zip(pr[:-1], pr[1:], (col, col, 'CarTrim', 'CarGlass', col, col)): f = lambda z: W_ - .05 * max(0, z - 1.7); b.q((x0, -f(z0), z0), (x0, f(z0), z0), (x1, f(z1), z1), (x1, -f(z1), z1), sl)
    for s in (-1, 1): b.tube([(x - .10, s * (W_ - .02), 1.70), (x - .335, s * (W_ - .07), 2.79)], .036, 'CarTrim', 8)
    b.tube([(x - .10, -W_, 1.72), (x - .10, W_, 1.72)], .026, 'CarTrim', 8); b.tube([(x - .34, -W_ + .05, 2.78), (x - .34, W_ - .05, 2.78)], .026, 'CarTrim', 8); [b.tube([(x - .085, y, 1.75), (x - .20, y + .52, 2.24)], .008, 'CarTrim', 5) for y in (-.95, .05)]
    b.q((X0, -W_, .95), (X0, -W_, 3.1), (X0, W_, 3.1), (X0, W_, .95), col); b.box(x - .10, -W_, .42, x + .10, W_, .95, 'CarTrim'); b.box(x + .0, -.62, 1.08, x + .035, .62, 1.52, 'CarTrim'); [b.box(x + .03, -.60, z, x + .045, .60, z + .025, 'CarChrome') for z in (1.13, 1.22, 1.31, 1.40, 1.48)]
    for s in (-1, 1): b.box(x + .08, min(s * .72, s * 1.14), .58, x + .115, max(s * .72, s * 1.14), .84, 'HeadLight'); b.box(x + .09, min(s * 1.15, s * 1.23), .60, x + .11, max(s * 1.15, s * 1.23), .82, 'TailLight')
    b.box(x - .42, -1.1, 2.98, x - .1, 1.1, 3.02, 'CarTrim')
    if interior:
        b.box(X0 + .02, -W_ + .04, .98, x - .05, W_ - .04, 1.02, 'CarInterior'); b.box(x - .72, -W_ + .06, 1.02, x - .16, W_ - .06, 1.62, 'CarInterior'); b.box(x - .80, -1.0, 1.44, x - .66, 1.0, 1.66, 'CarInterior'); b.q((x - .805, .85, 1.48), (x - .805, .25, 1.48), (x - .805, .25, 1.63), (x - .805, .85, 1.63), 'LcdOrange')
        for s in (-1, 1): b.box(X0 + .72, s * .62 - .28, 1.02, X0 + 1.22, s * .62 + .28, 1.42, 'CarInterior'); b.box(X0 + .58, s * .62 - .27, 1.36, X0 + .76, s * .62 + .27, 2.12, 'CarInterior'); b.box(X0 + .60, s * .62 - .15, 2.12, X0 + .72, s * .62 + .15, 2.34, 'CarInterior')
        t = np.linspace(0, 2 * np.pi, 25); c = np.array([x - 1.02, .62, 1.62]); u, v = np.array([0, 1, 0.]), np.array([.62, 0, .78]); b.tube([tuple(c + u * math.cos(q) * .23 + v * math.sin(q) * .23) for q in t], .017, 'CarInterior', 8, cap=False); [b.tube([tuple(c), tuple(c + u * math.cos(q) * .22 + v * math.sin(q) * .22)], .014, 'CarInterior', 6) for q in (.2, 2.94, 4.71)]; b.tube([tuple(c), (x - .7, .62, 1.45)], .03, 'CarInterior', 8)
        b.cbox((x - .74, -.08, 1.66), (.17, .19, .06), 'Plastic'); b.box(x - .83, -.15, 1.672, x - .824, -.02, 1.708, 'LcdOrange'); b.sphere((x - .45, .1, 1.72), .035, 'PaintRed', 10, 7); b.box(X0 + .03, -W_ + .06, 1.35, X0 + .55, W_ - .06, 1.5, 'Sheet')
        b.box(x - .55, -.05, 2.74, x - .52, .05, 2.80, 'CarTrim'); b.tube([(x - .53, 0, 2.72), (x - .53, 0, 2.52)], .003, 'HairTie', 4); b.cbox((x - .53, 0, 2.42), (.012, .07, .10), 'PaintRed')
def truck():
    b = B(); cab(b, 3.6); [b.box(-6.2, s * .42 - .06, .72, 2.4, s * .42 + .06, .98, 'MetalDark') for s in (-1, 1)]
    for x, d in ((2.35, False), (-3.2, True), (-4.55, True)): [bigwheel(b, x, s * (1.02 if not d else .98), dual=d) for s in (-1, 1)]
    b.box(-6.4, -1.28, 1.05, 1.25, 1.28, 1.18, 'MetalRust'); n = 24
    for s in (-1, 1): 
        for k in range(n): x0, x1 = -6.4 + 7.65 * k / n, -6.4 + 7.65 * (k + 1) / n; d = .04 if k % 2 else 0; b.q(*([(x0, s * (1.24 + d), 1.18), (x1, s * (1.24 + d), 1.18), (x1, s * (1.24 + d), 2.0), (x0, s * (1.24 + d), 2.0)][::-s]), 'CabBlue')
    b.box(1.20, -1.28, 1.18, 1.28, 1.28, 2.25, 'CabBlue'); b.box(-6.44, -1.28, 1.18, -6.36, 1.28, 2.0, 'CabBlue')
    ys = np.linspace(-1.31, 1.31, 13); xs = np.linspace(-6.45, 1.18, 22); Z = lambda x, y: 2.86 - .34 * (abs(y) / 1.31) ** 2.2 + .10 * math.sin(x * 1.9 + y) + .05 * math.sin(x * 5.1 - y * 2)       # tarpaulin
    G = [[(x, y, Z(x, y)) for y in ys] for x in xs]; V = np.array(G).reshape(-1, 3); i, j = np.meshgrid(np.arange(21), np.arange(12), indexing='ij'); a = (i * 13 + j).ravel(); T = np.r_[np.c_[a, a + 13, a + 14], np.c_[a, a + 14, a + 1]]; N = np.zeros_like(V); f = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); [np.add.at(N, T[:, k], f) for k in range(3)]; N /= np.linalg.norm(N, axis=1, keepdims=True); b.m.add(V, T, 'Tarp', n=N, uv=V[:, :2])
    for s in (-1, 1): [b.q(*([(xs[k], s * 1.31, 1.75), (xs[k + 1], s * 1.31, 1.75), (xs[k + 1], s * 1.31, Z(xs[k + 1], s * 1.31)), (xs[k], s * 1.31, Z(xs[k], s * 1.31))][::-s]), 'Tarp') for k in range(21)]
    b.q((-6.45, 1.31, 1.75), (-6.45, -1.31, 1.75), (-6.45, -1.31, 2.5), (-6.45, 1.31, 2.5), 'Tarp'); b.tube([(-2.2, -1.1, .75), (-.9, -1.1, .75)], .32, 'MetalRust', 20); b.box(-.4, .72, .42, 1.0, 1.22, .95, 'PaintRed'); [b.box(-6.46, s * .9 - .2, .8, -6.42, s * .9 + .2, .95, 'TailLight') for s in (-1, 1)]; b.save('cars', 'Truck')
def tanker():
    b = B(); cab(b, 6.3, 'AcWhite', False); [b.box(-6.2, s * .42 - .06, .72, 5.0, s * .42 + .06, .98, 'MetalDark') for s in (-1, 1)]
    for x, d in ((5.1, False), (2.6, True), (-3.4, True), (-4.7, True), (-5.9, True)): [bigwheel(b, x, s * (1.02 if not d else .98), dual=d) for s in (-1, 1)]
    P = [(-6.9 + .0, .2), (-6.88, .75), (-6.7, 1.08), (-6.4, 1.2), (3.0, 1.2), (3.3, 1.08), (3.48, .75), (3.5, .2)]; b.tube([(x, 0, 2.15) for x, _ in P], [r for _, r in P], 'TankSteel', 36); [b.tube([(x - .04, 0, 2.15), (x + .04, 0, 2.15)], 1.225, 'MetalRust', 36) for x in (-5.6, -3.2, -.8, 1.6)]; b.box(-6.3, -.35, 3.34, 3.0, .35, 3.38, 'MetalRust'); [b.cyl((x, 0, 3.36), .3, .3, .16, 'MetalRust', 16) for x in (-4.4, -1.8, .8)]; b.box(-5.5, 1.19, 1.95, 1.6, 1.215, 2.35, 'PaintRed'); b.box(-5.5, -1.215, 1.95, 1.6, -1.19, 2.35, 'PaintRed'); b.save('cars', 'Tanker')
def army():
    b = B(); cab(b, 3.6, 'ArmyGreen', False); [b.box(-4.6, s * .42 - .06, .72, 2.4, s * .42 + .06, .98, 'MetalDark') for s in (-1, 1)]
    for x, d in ((2.35, False), (-1.8, True), (-3.15, True)): [bigwheel(b, x, s * (1.05 if not d else .98), .58, .34, dual=d) for s in (-1, 1)]
    b.box(-4.8, -1.28, 1.2, 1.25, 1.28, 1.34, 'ArmyGreen'); [b.box(-4.8, s * 1.26 - .04, 1.34, 1.25, s * 1.26 + .04, 2.0, 'ArmyGreen') for s in (-1, 1)]; [b.box(-4.6, s * 1.02 - .2, 1.72, 1.1, s * 1.02 + .2, 1.77, 'WoodDark') for s in (-1, 1)]; b.box(1.17, -1.28, 1.34, 1.25, 1.28, 3.0, 'ArmyGreen')
    A = np.linspace(0, np.pi, 13); pts = [(-1.29 * math.copysign(abs(math.cos(a)) ** .5, math.cos(a)), 2.0 + 1.25 * abs(math.sin(a)) ** .6) for a in A]
    for (y0, z0), (y1, z1) in zip(pts[:-1], pts[1:]): b.q((-4.8, y0, z0), (1.25, y0, z0), (1.25, y1, z1), (-4.8, y1, z1), 'Canvas'); b.q((-4.8, y1, z1 - .02), (1.25, y1, z1 - .02), (1.25, y0, z0 - .02), (-4.8, y0, z0 - .02), 'Canvas')
    b.save('cars', 'ArmyTruck')
def bus():
    b = B(); L, W_, H = 11.6, 1.25, 3.25; S_ = 'BusPaint'
    for s in (-1, 1):
        F = lambda x0, z0, x1, z1, sl, d=0: b.q(*([(x0, s * (W_ + d), z0), (x1, s * (W_ + d), z0), (x1, s * (W_ + d), z1), (x0, s * (W_ + d), z1)][::(1 if s < 0 else -1)]), sl); F(-L / 2, .45, L / 2, 1.45, S_); F(-L / 2, 2.6, L / 2, H, S_)
        for k in range(7): x = -L / 2 + .25 + k * 1.60; F(x, 1.45, x + 1.5, 2.6, 'CarGlass' if (k * 7 + s) % 5 else 'BlackV'); F(x - .12, 1.45, x, 2.6, 'CarTrim')
    b.q((-L / 2, W_, .45), (-L / 2, -W_, .45), (-L / 2, -W_, H), (-L / 2, W_, H), S_); b.q((L / 2, -W_, .45), (L / 2, W_, .45), (L / 2, W_, 1.35), (L / 2, -W_, 1.35), S_); b.q((L / 2, -W_, 1.35), (L / 2, W_, 1.35), (L / 2 - .15, W_, 2.75), (L / 2 - .15, -W_, 2.75), 'CarGlass'); b.q((L / 2 - .15, -W_, 2.75), (L / 2 - .15, W_, 2.75), (L / 2 - .3, W_, H), (L / 2 - .3, -W_, H), S_); b.q((-L / 2, -W_, H), (L / 2 - .3, -W_, H), (L / 2 - .3, W_, H), (-L / 2, W_, H), S_); b.box(-2, -.8, H, 1, .8, H + .25, 'AcWhite'); b.box(-L / 2, -W_ + .05, .3, L / 2 - .05, W_ - .05, .47, 'CarTrim'); [b.box(L / 2 - .02, min(s * .75, s * 1.12), .72, L / 2 + .03, max(s * .75, s * 1.12), .98, 'HeadLight') for s in (-1, 1)]
    for x, d in ((3.7, False), (-3.3, True)): [bigwheel(b, x, s * (1.05 if not d else .98), .5, .28, dual=d) for s in (-1, 1)]
    b.save('cars', 'Bus')
def clutter():
    b = B(); b.cyl((0, 0, 0), .29, .29, .88, 'BarrelRed', 28); [b.tube([(.296 * math.cos(t), .296 * math.sin(t), z) for t in np.linspace(0, 2 * np.pi, 29)], .012, 'BarrelRed', 6, cap=False) for z in (.02, .30, .58, .87)]; b.cyl((.15, 0, .88), .03, .03, .015, 'MetalDark', 10); b.save('props', 'Barrel')
    b = B(); b.box(-.85, -.45, .12, .85, .45, .24, 'MetalDark'); b.box(-.80, -.40, .24, .12, .40, 1.05, 'GenYellow'); b.box(.15, -.34, .24, .80, .34, .86, 'MetalDark'); [b.box(.16 + k * .055, -.36, .30, .185 + k * .055, .36, .82, 'MetalRust') for k in range(11)]; b.tube([(.3, .2, .86), (.3, .2, 1.45), (.45, .2, 1.55)], .035, 'MetalRust', 10); b.box(-.81, -.25, .6, -.80, .25, .95, 'BlackV'); [b.box(-.83, y, .7, -.80, y + .06, .76, c) for y, c in ((-.2, 'LedRed'), (-.05, 'LedGreen'))]; [b.tube([(x, y, 0), (x, y, .14)], .05, 'Rubber', 10) for x in (-.7, .7) for y in (-.35, .35)]; b.tube([(.82, 0, .55), (.90, 0, .55)], .10, 'MetalDark', 16); b.save('props', 'Generator')
    b = B(); b.tube([(0, 0, -.6), (0, 0, 4.6), (0, 0, 9.2)], [.16, .14, .11], 'Concrete', 14); b.box(-1.1, -.05, 8.5, 1.1, .05, 8.62, 'MetalRust'); b.box(-.7, -.05, 7.7, .7, .05, 7.8, 'MetalRust'); [b.cyl((x, 0, z), .035, .05, .16, 'Porcelain', 10) for x, z in ((-1, 8.62), (0, 9.2), (1, 8.62), (-.6, 7.8), (.6, 7.8))]; b.save('props', 'Pole')
    b = B(); b.tube([(0, 0, -.6), (0, 0, 4.6), (0, 0, 9.2)], [.16, .14, .11], 'Concrete', 14); b.box(-1.1, -.05, 8.5, 1.1, .05, 8.62, 'MetalRust'); [b.cyl((x, 0, z), .035, .05, .16, 'Porcelain', 10) for x, z in ((-1, 8.62), (0, 9.2), (1, 8.62))]; horn(b, (0, 0, 6.2), 90); horn(b, (0, 0, 6.2), -90); b.cbox((0, -.24, 3.0), (.42, .22, .6), 'AcWhite'); b.save('props', 'PoleHorn')
    b = B(); b.tube([(0, 0, -.4), (0, 0, 5.6), (.2, 0, 6.2), (.9, 0, 6.5), (1.7, 0, 6.5)], [.07, .055, .05, .04, .04], 'MetalRust', 10); b.box(1.3, -.12, 6.42, 2.0, .12, 6.52, 'AcWhite'); b.box(1.36, -.09, 6.40, 1.94, .09, 6.43, 'LampGlass'); b.save('props', 'StreetLamp')
    b = B(); p = [(0, .0), (.09, .06), (.0, .13), (.0, .19), (.09, .26), (0, .32)]
    for (d0, z0), (d1, z1) in zip(p[:-1], p[1:]): b.q((-2, .10 + d0 * -1, .42 + z0), (2, .10 - d0, .42 + z0), (2, .10 - d1, .42 + z1), (-2, .10 - d1, .42 + z1), 'Galv'); b.q((2, .105 - d0, .42 + z0), (-2, .105 - d0, .42 + z0), (-2, .105 - d1, .42 + z1), (2, .105 - d1, .42 + z1), 'Galv')
    [b.cbox((x, .20, -.5), (.12, .10, 1.24), 'Galv') for x in (-1.95, 0)]; b.save('props', 'Guard')
    b = B(); [b.tube([(x, 0, -.4), (x, 0, 3.6)], .05, 'Galv', 10) for x in (-1.3, 1.3)]; b.box(-1.9, -.03, 1.9, 1.9, .03, 3.7, 'SignBlue'); b.q((-1.88, -.034, 1.92), (1.88, -.034, 1.92), (1.88, -.034, 3.68), (-1.88, -.034, 3.68), 'RoadSign', [(0, 0), (1, 0), (1, 1), (0, 1)]); b.save('props', 'RoadSign')
    b = B(); b.box(-.21, -.09, -.2, .21, .09, .62, 'Concrete'); b.cyl((0, 0, .62), .21, .21, .001, 'Concrete', 12); b.save('props', 'KmStone')
    b = B(); [b.box(-1.0, y - .045, z, 1.0, y + .045, z + .24, 'BarrierPaint') for y, z in ((0, .48), (0, .86))]; [b.tube([(x, y, 0), (x, 0, 1.12)], .02, 'MetalRust', 6) for x in (-.8, .8) for y in (-.3, .3)]; b.save('props', 'Barrier')
    b = B(); b.cyl((0, 0, 0), .20, .20, .02, 'Rubber', 16); b.cyl((0, 0, .02), .15, .03, .68, 'ConeOrange', 20); b.save('props', 'Cone')
    r = np.random.default_rng(2); b = B()
    for i in range(3):
        n = 7 - i
        for k in range(n):
            x = (k - (n - 1) / 2) * .50 + r.normal() * .02; z = i * .16; g = [(np.sign(math.cos(t)) * abs(math.cos(t)) ** .55 * .27, np.sign(math.sin(t)) * abs(math.sin(t)) ** .7 * .16) for t in np.linspace(0, 2 * np.pi, 15)[:-1]]
            for z0, z1, s0, s1 in ((0, .035, .75, 1), (.035, .12, 1, 1), (.12, .165, 1, .72)): [b.q((x + g[q][0] * s0, g[q][1] * s0, z + z0), (x + g[(q + 1) % 14][0] * s0, g[(q + 1) % 14][1] * s0, z + z0), (x + g[(q + 1) % 14][0] * s1, g[(q + 1) % 14][1] * s1, z + z1), (x + g[q][0] * s1, g[q][1] * s1, z + z1), 'Sandbag') for q in range(14)]
            ngon(b, [(x + a * .72, c * .72) for a, c in g], z + .165, 'Sandbag')
    b.save('props', 'Sandbags')
    b = B(); [b.tube([(x, y, 0), (x, y, 2.2)], .02, 'MetalRust', 6) for x in (-1.1, 1.1) for y in (-.8, .8)]; b.box(-1.1, -.6, .75, 1.1, .6, .80, 'WoodDark'); [b.box(x, y, .8, x + .42, y + .3, .8 + h, 'Crate') for x, y, h in ((-1.0, -.5, .2), (-.5, -.5, .26), (.1, -.45, .18), (.6, -.5, .24), (-.9, .1, .2), (.2, .15, .22))]
    P = [(-1.4, -1.1, 2.15), (1.4, -1.1, 2.15), (1.4, 1.1, 2.15), (-1.4, 1.1, 2.15)]; c = (0, 0, 2.75); [(b.tri(P[k], P[(k + 1) % 4], c, 'TarpStripe'), b.tri(P[(k + 1) % 4], P[k], c, 'TarpStripe')) for k in range(4)]; b.save('props', 'Stall')
    b = B(); 
    for k in range(14): x, y = r.normal() * .5, r.normal() * .35; b.sphere((x, y, .16 + .10 * (k % 3)), r.uniform(.17, .28), 'TrashBag', 12, 8, None, .8, .16, r)
    [b.cbox((r.normal() * .7, r.normal() * .5, 0), (r.uniform(.2, .45), r.uniform(.2, .35), r.uniform(.1, .3)), 'Cardboard', r.uniform(0, 90)) for _ in range(5)]; b.save('props', 'Trash')
    b = B(); b.box(-.25, -.17, 0, .25, .17, .30, 'Crate', 't'); b.box(-.23, -.15, .02, .23, .15, .24, 'Crate'); [b.cyl((x, y, .06), .033, .033, .23, 'BottleGlass', 10) for x in (-.16, -.05, .06, .17) for y in (-.09, .01, .1)]; b.save('props', 'BottleCrate')
    b = B(); prof = [(.03, .0), (.10, .015), (.17, .07), (.195, .15), (.17, .23), (.10, .285), (.03, .30)]; b.lathe((0, 0, -.30), prof, 'Lantern', 20); b.cyl((0, 0, -.30), .06, .06, .02, 'GoldPaint', 12); b.cyl((0, 0, 0), .06, .06, .02, 'GoldPaint', 12); b.tube([(0, 0, 0), (0, 0, .16)], .004, 'MetalDark', 4); [b.tube([(.02 * math.cos(q), .02 * math.sin(q), -.30), (.024 * math.cos(q), .024 * math.sin(q), -.52)], .003, 'GoldPaint', 4) for q in np.linspace(0, 6.28, 9)[:-1]]; b.save('props', 'Lantern')
    b = B(); t = np.linspace(-1, 1, 21); b.tube([(5.6 * u, 0, -.75 * (1 - u * u)) for u in t], .010, 'MetalDark', 5); b.save('props', 'LanternWire')
    b = B(); t = np.linspace(0, 1, 25); [b.tube([(x, 28 * u, z - 1.15 * 4 * u * (1 - u)) for u in t], .012, 'MetalDark', 5, cap=False) for x, z in ((-1, 8.8), (0, 9.36), (1, 8.8), (-.6, 7.96), (.6, 7.96))]; b.save('props', 'Wires')
    b = B();                                                                        # scooter
    for x in (-.62, .62): [b.tube([(x + .22 * math.cos(q), 0, .24 + .22 * math.sin(q)) for q in np.linspace(0, 2 * np.pi, 21)], .042, 'Rubber', 8, cap=False)]; b.tube([(x, -.03, .24), (x, .03, .24)], .12, 'Alu', 14)
    b.tube([(.62, 0, .24), (.46, 0, .82), (.42, 0, 1.0)], .025, 'MetalDark', 8); b.tube([(.42, -.32, 1.02), (.42, .32, 1.02)], .014, 'MetalDark', 8); b.box(-.28, -.15, .26, .36, .15, .33, 'ScooterPaint'); b.box(.34, -.19, .30, .42, .19, .92, 'ScooterPaint'); b.box(-.78, -.14, .42, -.14, .14, .70, 'ScooterPaint'); b.box(-.80, -.15, .70, -.10, .15, .80, 'Rubber'); b.box(.44, -.08, .84, .50, .08, .96, 'HeadLight'); b.box(-.92, -.16, .82, -.58, .16, 1.08, 'BlackV'); b.save('props', 'Scooter')
    b = B(); b.box(-.32, -.20, 0, .32, .20, .20, 'AmmoGreen'); b.box(-.33, -.21, .20, .33, .21, .23, 'AmmoGreen'); b.box(-.05, -.215, .14, .05, -.20, .24, 'MetalDark'); b.save('props', 'AmmoCrate')
    for n, s, sz in (('Ammo9', 'AmmoCard', (.115, .062, .034)), ('Shells', 'ShellCard', (.10, .062, .062)), ('Bandage', 'BandageBox', (.13, .085, .05)), ('Candy', 'CandyBag', (.15, .20, .045)), ('MedBox', 'AcWhite', (.11, .06, .04))): b = B(); b.cbox((0, 0, 0), sz, s); b.save('props', n)
    b = B(); b.tube([(0, 0, .02), (.09, 0, .02), (.10, 0, .02), (.155, 0, .02)], [.0125, .0125, .019, .020], 'GunBlack', 18); b.tube([(.155, 0, .02), (.157, 0, .02)], .017, 'LampGlass', 18); b.save('props', 'Flashlight')
    b = B(); b.box(-.12, -.004, 0, .12, .004, .16, 'WoodDark'); [b.tube([(x, -.012, .11), (x, -.014, .055)], .005, 'Brass', 6) for x in (-.07, 0, .06)]; b.save('props', 'Keys')
    b = B(); b.box(-.21, -.297 / 2, 0, .0, .297 / 2, .012, 'Clipboard'); b.box(-.19, -.13, .012, -.02, .125, .014, 'PaperB'); b.save('props', 'Clipboard')
    for n, s, w, h in (('PaperA', 'PaperA', .21, .297), ('PaperPhoto', 'PhotoP', .17, .125), ('PaperDraw', 'DrawP', .30, .22)): b = B(); b.q((-w / 2, -h / 2, .004), (w / 2, -h / 2, .004), (w / 2, h / 2, .006), (-w / 2, h / 2, .002), s, [(0, 0), (1, 0), (1, 1), (0, 1)]); b.save('props', n)
    b = B(); b.tube([(-.95, 0, .02), (.95, 0, .02)], .035, 'MetalRust', 8); b.save('props', 'PipeA')
    b = B(); 
    for k in range(46): b.cbox((r.normal() * 1.1, r.normal() * .8, -.03), (r.uniform(.1, .5), r.uniform(.1, .4), r.uniform(.06, .28)), r.choice(['Brick', 'Concrete']), r.uniform(0, 180))
    b.save('props', 'Rubble')
    b = B(); b.q((0, -.5, 0), (0, .5, 0), (0, .5, 1), (0, -.5, 1), 'Flat', [(0, 0), (1, 0), (1, 1), (0, 1)]); b.d = {}; b.q((0, .5, -.5), (0, -.5, -.5), (0, -.5, .5), (0, .5, .5), 'FX', [(0, 0), (1, 0), (1, 1), (0, 1)]); b.save('fx', 'FXQuad')
    b = B(); b.box(-.5, -.5, 0, .5, .5, 1, 'Flat'); b.save('fx', 'Cube')
if __name__ == '__main__':
    truck(); tanker(); army(); bus(); clutter()
    car('CarSedan', 'Sedan', 0, 1); car('CarSedanX', 'Sedan', 1.1, 2, (0, 3), .5); car('CarPolice', 'Police', 0, 3); car('CarPoliceX', 'Police', .7, 4, (1,), .4); car('CarVan', 'Van', .5, 5, (), .35); car('CarSuv', 'Suv', 0, 6, (2,), .3, .6); car('CarSuvX', 'Suv', 1.2, 7, (0, 1), .6); car('CarHatch', 'Hatch', .9, 8, (1,), .5); car('CarPickup', 'Pickup', .3, 9, (), .2)
