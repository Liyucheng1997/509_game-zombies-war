"""Turns the neutral base into individuals: sex, build, bone structure, then death (hollow cheeks, sunken eyes, tendons, torn flesh)."""
from human import *
def off(V, N, c, r, d, mirror=True, dirn=None):
    """push skin around point c by d metres with radius r (anisotropic r allowed)"""
    r = np.broadcast_to(np.asarray(r, float), (3,)); w = 0
    for sx in ((1, -1) if mirror else (1,)): w = np.maximum(w, np.exp(-(((V - np.array(c) * [sx, 1, 1]) / r) ** 2).sum(1)))
    return (N if dirn is None else np.asarray(dirn, float)) * (d * w)[:, None]
def seg(V, a, b, r):
    a, b = np.array(a, float), np.array(b, float); u = b - a; t = np.clip(((V - a) @ u) / (u @ u), 0, 1); return np.exp(-(np.linalg.norm(V - a - t[:, None] * u, axis=1) / r) ** 2), t
class Sculpt:
    def __init__(s, base, male=True, heavy=0., gaunt=1., seed=0, age=.3, height=1., kid=False):
        s.b = base; s.V = base.V.copy(); s.T, s.UV, s.M, s.W, s.jaw = base.T, base.UV, base.M, base.W, base.jaw; s.L = adj(s.T, len(s.V)); s.rng = np.random.default_rng(seed); s.seed = seed; s.J = base.J; s.parts = {k: [a.copy() if i == 0 else a for i, a in enumerate(v)] for k, v in base.parts.items()}; s.male = male; s.gore = np.zeros(len(s.V)); s.cut = np.zeros(len(s.T), bool); s.p = dict(heavy=heavy, gaunt=gaunt, age=age)
        if male: s.masculine()
        if kid: s.child()
        s.identity(); s.build(heavy, gaunt); s.death(gaunt, age); s.N = normals(s.V, s.T)
    def masculine(s):
        V = s.V; x, y, z = V[:, 0].copy(), V[:, 1].copy(), V[:, 2].copy(); torso = np.abs(x) < .21; ax = np.abs(x)
        w = bell(z, 1.36, .10) * (y < -.02) * torso; V[:] = smooth(V, s.L, 160, np.clip(w * 1.3, 0, 1)); V[:, 1] -= .012 * bell(z, 1.42, .07) * (y < -.05) * torso; ax = np.abs(V[:, 0])
        V[:, 0] *= 1 + .085 * bell(z, 1.49, .11) * ss(.05, .16, ax) + .10 * bell(z, 1.17, .10) * (ax < .24) - .055 * bell(z, .98, .10) * (ax < .26); V[:, 1] *= 1 + .06 * bell(z, 1.38, .15) * torso
        nk = bell(z, 1.575, .05) * (ax < .09); V[:, 0] *= 1 + .13 * nk; V[:, 1] += (V[:, 1] - .01) * .10 * nk; n = normals(V, s.T); V += n * (.006 * ss(.17, .27, ax) * ss(.95, 1.05, z))[:, None]; V += n * (.004 * ss(.92, .80, z) * ss(.34, .28, ax))[:, None]
        h = ss(1.60, 1.63, z); V[:, 0] *= 1 + h * (.085 * bell(z, 1.655, .022) + .03 * bell(z, 1.70, .03)); V[:, 1] -= h * (.007 * bell(z, 1.628, .014) * (y < -.07) * bell(x, 0, .025) + .0045 * bell(z, 1.752, .010) * (y < -.08) * (ax < .05)); V[:, 2] -= .006 * bell(z, 1.628, .02) * (y < -.05) * h; nose = bell(x, 0, .014) * bell(z, 1.70, .018) * (y < -.10); V[:, 1] -= .003 * nose; V[:, 0] *= 1 + .14 * nose
    def child(s):
        """a nine-year-old: straight flat trunk, narrow shoulders, slim limbs, short round face"""
        V = s.V; x, y, z = V[:, 0].copy(), V[:, 1].copy(), V[:, 2].copy(); ax = np.abs(x); torso = ss(.24, .19, ax); w = np.clip(bell(z, 1.36, .13) * (y < .02) * torso * 1.6, 0, 1); V[:] = smooth(V, s.L, 420, w); V[:, 1] += .030 * bell(z, 1.33, .09) * ss(.0, -.05, y) * torso
        V[:, 0] *= 1 + (.16 * bell(z, 1.17, .11) - .16 * bell(z, .96, .12)) * ss(.30, .24, ax) - .05 * bell(z, 1.47, .08); V[:, 1] = np.where((z < 1.12) & (z > .78) & (ax < .24), V[:, 1] * (1 - .20 * bell(z, .95, .12)), V[:, 1]); n = normals(V, s.T); V -= n * (.007 * ss(.86, .70, z) * ss(.05, .15, z))[:, None]; V[:] = smooth(V, s.L, 8, .4 * ss(1.5, 1.4, z) * ss(.12, .2, z))
        h = ss(1.60, 1.645, z); V[:, 2] += h * (.010 * bell(z, 1.625, .022)); f = (V[:, 1] < -.05) * h; V[:, 0] *= 1 + h * (.045 * bell(z, 1.685, .022) - .02 * bell(z, 1.635, .015)); V[:, 1] += f * (.0075 * bell(V[:, 0], 0, .013) * bell(z, 1.700, .020) + .004 * bell(z, 1.640, .014)); V[:, 2] += f * .0040 * bell(V[:, 0], 0, .018) * bell(z, 1.692, .012); V += off(V, normals(V, s.T), (.044, -.088, 1.678), (.020, .03, .020), .0042)
    def identity(s):
        r = s.rng; V = s.V; x, y, z = V[:, 0], V[:, 1], V[:, 2]; h = ss(1.60, 1.64, z); f = (y < -.05) * h; g = lambda a: float(np.clip(r.normal(), -1.7, 1.7)) * a
        V[:, 0] *= 1 + h * (g(.030) * bell(z, 1.655, .02) + g(.030) * bell(z, 1.69, .02) + g(.022)); V[:, 1] -= f * (g(.0040) * bell(x, 0, .012) * bell(z, 1.695, .018) + g(.0040) * bell(z, 1.63, .012) + g(.003) * bell(z, 1.752, .012) + g(.0025) * bell(x, 0, .025) * bell(z, 1.655, .010)); V[:, 2] += f * (g(.0045) * bell(z, 1.625, .02) + g(.003) * bell(z, 1.695, .012) * bell(x, 0, .02)); V[:, 0] += h * g(.0035) * bell(z, 1.64, .03)
    def build(s, heavy, gaunt):
        V = s.V; n = normals(V, s.T); x, y, z = V[:, 0], V[:, 1], V[:, 2]; ax = np.abs(x); arm = ss(.35, .75, s.W[:, [i for i, b in enumerate(MANNY) if any(k in b for k in ('arm', 'hand', 'thumb', 'index', 'middle', 'ring', 'pinky'))]].sum(1)); tr = smooth((1 - arm)[:, None], s.L, 12)[:, 0]
        if heavy > 0:
            V += n * (heavy * (.078 * bell(z, 1.13, .15) * tr * ss(.06, -.06, y) + .030 * bell(z, 1.12, .2) * tr + .022 * bell(z, 1.38, .1) * tr + .020 * bell(z, .85, .2) * tr + .013 * ss(.80, .60, z) * ss(.10, .22, z) + .012 * arm * ss(.95, 1.05, z) * ss(.50, .40, ax) + .015 * bell(z, 1.60, .03) + .010 * bell(z, 1.655, .03) * h_(z)))[:, None]; V[:] = smooth(V, s.L, 10, .5 * heavy * ss(1.62, 1.55, z) * ss(.15, .25, z) * ss(.5, .42, ax))
        else:
            k = -heavy + .35 * gaunt; V -= n * (k * (.010 * bell(z, 1.10, .12) * tr + .007 * arm * (s.W[:, [BI[a + b] for a in ('hand',) for b in ('_l', '_r')]].sum(1) < .3) * ss(.44, .40, ax) + .010 * bell(z, .8, .25) * tr))[:, None]
            rib = np.sin((z + ax * .55) * 2 * np.pi / .034) * bell(z, 1.27, .09) * tr * ss(.02, .07, ax) * (ax < .16); V += n * (rib * .0028 * k)[:, None]; V += off(V, n, (.09, -.09, 1.475), (.07, .05, .010), .007 * k)
    def death(s, g, age):
        V = s.V; n = normals(V, s.T); a = lambda c, r, d, **k: off(V, n, c, r, d * g, **k)
        D = a((.044, -.078, 1.668), (.017, .035, .020), -.0085) + a((.064, -.055, 1.752), (.018, .035, .022), -.0062) + a((.052, -.082, 1.703), (.017, .03, .008), .0030) + a((.032, -.10, 1.7125), (.017, .03, .0055), -.0042) + a((.018, -.10, 1.735), (.008, .02, .010), -.0032) + a((.045, -.095, 1.7365), (.012, .02, .006), -.0025) + a((.030, -.10, 1.752), (.026, .03, .006), .0022) + a((0, -.11, 1.700), (.008, .02, .014), -.0012, mirror=False)
        D += a((0, -.09, 1.608), (.03, .03, .012), -.006, mirror=False) + a((.026, -.105, 1.676), (.005, .02, .014), -.0030)
        V += D; z = V[:, 2]; front = V[:, 1] < -.05
        for sx in (1, -1):                                                       # neck cords, wind pipe, collar bones
            w, t = seg(V, (sx * .060, .010, 1.640), (sx * .014, -.052, 1.492), .0085); V += n * (w * .0065 * g * np.sin(np.pi * np.clip(t, .05, .95)))[:, None]; w, t = seg(V, (sx * .034, -.035, 1.585), (sx * .034, -.030, 1.515), .013); V -= n * (w * .0055 * g)[:, None]
        w, t = seg(V, (0, -.075, 1.590), (0, -.055, 1.50), .012); V += n * (w * .0035 * g * (1 + .35 * np.sin(z * 900)))[:, None]
        # age and drying: fine folds around eyes, mouth and forehead, then general unevenness
        x = V[:, 0]; ax = np.abs(x); h = (z > 1.60) & (V[:, 1] < -.02); wr = np.sin((z + .004 * np.sin(x * 90)) * 2 * np.pi / .0075) * bell(z, 1.785, .022) * (ax < .05) * .0007 + np.sin(np.hypot(ax - .032, (z - 1.728)) * 2 * np.pi / .0042) * np.exp(-((np.hypot(ax - .032, (z - 1.728)) - .021) / .006) ** 2) * .0005 + np.sin((ax * .9 + (z - 1.66) * .35) * 2 * np.pi / .006) * bell(ax, .034, .010) * bell(z, 1.655, .022) * .0007
        V += n * (wr * h * (.4 + age) * g)[:, None]; f = fbm(V * 55, 4, s.seed) - .5; f2 = fbm(V * 190, 3, s.seed + 5) - .5; lids = np.clip(np.hypot((ax - .032) / 1.6, z - 1.7295) / .011 - .5, 0, 1) if True else 1; V += n * ((f * .0035 + f2 * .0012) * g * (z > 1.45) * lids)[:, None]
        for k in ('eyel', 'eyer', 'edge'): s.parts[k][0] += [0, .0014 * g, -.0004 * g]
        s.V = V
    # expression -------------------------------------------------------
    def mouth(s, snarl=.6, side=0.):
        """retract the lips; side<0 pulls the right corner more"""
        V = s.V; x, y, z = V[:, 0], V[:, 1], V[:, 2]; f = (y < -.075) * (np.abs(x) < .045); up = f * bell(z, 1.6615, .0065) * (1 - s.jaw) * bell(x, 0, .026) * (1 + side * np.sign(x) * ss(0, .02, np.abs(x)) * .6); lo = f * bell(z, 1.6495, .0065) * s.jaw * bell(x, 0, .026); V[:, 2] += (.0062 * up - .0045 * lo) * snarl; V[:, 1] += .0022 * (up + lo) * snarl
        cor = f * bell(np.abs(x), .026, .010) * bell(z, 1.655, .010); V[:, 0] += np.sign(x) * cor * .0045 * snarl; V += off(V, normals(V, s.T), (.020, -.105, 1.686), (.007, .02, .010), .0020 * snarl); s.N = normals(V, s.T)
    def rotjaw(s, V, w, deg):
        a = w[:, None]; return V * (1 - a) + rotx(V, s.b.JF['FACIAL_C_Jaw'], math.radians(deg)) * a
    def openjaw(s, deg):
        s.V = s.rotjaw(s.V, s.jaw, deg)
        for k in ('teeth', 'saliva'): s.parts[k][0] = s.rotjaw(s.parts[k][0], s.parts[k][3], deg)
        s.N = normals(s.V, s.T)
    # wounds -----------------------------------------------------------
    def wound(s, c, r, depth=.008, ragged=.55, hole=False, rim=.0025):
        """a bite or tear: crater with a swollen rim; hole=True removes the flesh"""
        V = s.V; r = np.broadcast_to(np.asarray(r, float), (3,)); q = np.sqrt((((V - np.array(c)) / r) ** 2).sum(1)); q = q + (fbm(V * 130, 4, s.seed + 31) - .5) * ragged * 2; n = normals(V, s.T); w = 1 - ss(.55, 1.0, q); V += n * (-depth * w * (.7 + .8 * fbm(V * 210, 3, s.seed + 9)) + rim * np.exp(-((q - 1.1) / .16) ** 2))[:, None]; s.gore = np.maximum(s.gore, np.clip(1.25 - q * .95, 0, 1) if not hole else np.clip(1.6 - q, 0, 1))
        if hole: s.cut |= (q[s.T] < .92).all(1)
        s.N = normals(V, s.T)
def h_(z): return ss(1.60, 1.63, z)
