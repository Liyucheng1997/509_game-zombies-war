"""Outfits. Run: python dress.py Name... -> Art/chars/<Name>.pkl (sculpt + solved garments)."""
import pickle; from cast import *; from wear import *
hold = lambda z, w=.05: (lambda v: ss(z - w, z, v[:, 2]))
shoulders = lambda v: .9 * ss(1.44, 1.50, v[:, 2]) * (np.abs(v[:, 0]) < .19) + .25 * bell(v[:, 2], 1.40, .06) * (np.abs(v[:, 0]) < .10)
def pants(s, waist=1.05, ankle=.075, e0=.012, e1=.030, **k): return cut(s, 'Pants', legs(s, waist, ankle), lambda v, a: e0 + (e1 - e0) * ss(.95, .25, v[:, 2]), hold(waist - .015, .03), kind=k.pop('kind', 'cotton'), shrink=k.pop('shrink', -.07), **k)
def shirt(s, sleeve=1.88, waist=.93, ease=.016, cuff=True, **k):
    armparam(s); a = s.armt; f = lambda v: np.zeros(len(v))
    return cut(s, k.pop('slot', 'Shirt'), top(s, sleeve, waist, k.pop('neck', .078), k.pop('neckz', 1.505), k.pop('vneck', .04), k.pop('open_', 0.)), lambda v, t: k0(v, t, ease, sleeve, cuff), shoulders, kind=k.pop('kind', 'cotton'), shrink=k.pop('shrink', -.06), **k)
def k0(v, t, e, sl, cuff): ax = np.abs(v[:, 0]); r = e + .012 * bell(v[:, 2], 1.10, .14) * (ax < .25) + .006 * ss(.3, 1.2, t) * (ax > .22); return np.where((ax > .3) & cuff, r * (1 - .55 * ss(sl - .16, sl - .02, t)), r)
def collar(s, slot='Shirt', h=.036, open_=.35):
    """placeholder; the turned collar is lofted from the solved neckline by loft()"""
    g = Garment(); g.slot, g.collar, g.simmed, g.h, g.open_ = slot, True, True, h, open_; return g
def loft(s, c, g):
    """collar band that starts on the neckline of garment g, climbs the neck and folds over"""
    b = g.v[border(g.t)]; b = b[(b[:, 2] > 1.44) & (np.abs(b[:, 0]) < .15)]; n = 64; ce = np.array([0, .016]); th = np.linspace(c.open_, 2 * np.pi - c.open_, n); an = np.arctan2(b[:, 0], -(b[:, 1] - ce[1])); near = lambda t, w: np.exp(-(np.angle(np.exp(1j * (an - t))) / w) ** 2)
    base = np.array([(b * near(t, .09)[:, None]).sum(0) / near(t, .09).sum() for t in th]); d = np.stack([np.sin(th), -np.cos(th), np.zeros(n)], 1); nk = s.V[(s.V[:, 2] > 1.53) & (s.V[:, 2] < 1.60)]; q = nk[:, :2] - ce; ang = np.arctan2(q[:, 0], -q[:, 1]); rad = np.array([np.percentile(np.hypot(*q.T)[np.abs(np.angle(np.exp(1j * (ang - t)))) < .2], 80) for t in th])
    br = np.hypot(base[:, 0], base[:, 1] - ce[1]); tr = np.maximum(np.minimum(rad + .014, br + .004), .058); f = .55 + .45 * ss(c.open_, c.open_ + .8, np.minimum(th, 2 * np.pi - th)); R = []
    for u, o, up in ((0, -.001, -.004), (.35, .001, .35), (.75, .001, .78), (1, .000, 1.0), (1, .005, 1.03), (.9, .011, .95), (.55, .017, .55), (.2, .022, .16), (.1, .023, .02), (.12, .019, .03)): rr = br * (1 - u) + tr * u + o; R.append(np.c_[d[:, 0] * rr, ce[1] + d[:, 1] * rr, base[:, 2] + c.h * f * up])
    m = len(R); R = np.concatenate(R); i, j = np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing='ij'); a = (j * n + i).ravel(); c.t = np.r_[np.c_[a, a + n + 1, a + 1], np.c_[a, a + n, a + n + 1]]; c.v = R; N = normals(R, c.t); k = slice(6 * n, 8 * n); c.t = c.t if (N[k][:, :2] * (R[k][:, :2] - ce)).sum() > 0 else c.t[:, ::-1]
    U = np.stack([np.tile(np.linspace(.02, .30, n), m), np.repeat(np.linspace(.950, .99, m), n)], 1); c.uv = U[c.t]; _, k = cKDTree(g.v).query(np.tile(base, (m, 1))); c.w = g.w[k]; c.head, c.hem, c.tears, c.tear, c.seed = np.zeros(len(c.t), bool), .002, (), 0, 1
def outfit(n, s):
    armparam(s)
    if n == 'Clerk': return [pants(s, tear=.8), shirt(s, tears=(((.10, -.12, 1.18), (.05, .08, .05)),), tear=.5), collar(s), shoes(s)]
    if n == 'Worker': return [pants(s, e0=.018, e1=.036, kind='canvas', tear=1.0), shirt(s, .3, .98, .008, slot='Vest', neck=.10, neckz=1.46), shirt(s, 1.92, .92, .026, open_=.05, kind='canvas', slot='Jacket', tear=.6, tears=(((-.07, -.10, 1.38), (.055, .1, .05)),)), collar(s, 'Jacket', open_=.7, h=.045), shoes(s, .15)]
    if n == 'Auntie': return [pants(s, 1.06, .12, .018, .040, tear=.4), shirt(s, .85, .90, .018, cuff=False, vneck=.06, tears=(((-.06, -.05, 1.50), (.05, .06, .035)),)), shoes(s)]
    if n == 'Nurse': return [pants(s, 1.06, .09, .012, .030, tear=.3), tube(s, 'Coat', 1.085, .66, .018, .05, tear=.6), shirt(s, .80, 1.05, .015, cuff=False, vneck=.07, slot='Coat'), shoes(s)]
    if n == 'Bare': return [pants(s, 1.03, .20, .013, .030, kind='denim', shrink=-.05, tear=2.0, tears=(((.09, -.10, .55), (.05, .08, .06)), ((-.10, -.1, .78), (.04, .08, .03)))), ]
    if n == 'Father': return [pants(s, e0=.014, e1=.030), shirt(s, 1.90, 1.02, .016, vneck=.03, tears=(((.055, -.03, 1.53), (.04, .05, .03)),)), collar(s, open_=.28), shoes(s, .12)]
    if n == 'Butcher': return [pants(s, 1.02, .08, .012, .030, tear=.3), shirt(s, .62, .90, .014, cuff=False, vneck=.02), shoes(s, .14)]
    if n == 'Xiaoman': return [pants(s, 1.04, .10, .008, .018), tube(s, 'Coat', 1.13, .58, .050, .07), shirt(s, 1.93, 1.09, .050, neck=.074, neckz=1.53, vneck=.0, slot='Coat', cuff=False), hood(s), shoes(s, .20)]
    if n == 'Soldier': return [pants(s, 1.05, .16, .018, .034, kind='canvas'), shirt(s, 1.92, .94, .024, neck=.074, neckz=1.52, vneck=.0, kind='canvas', slot='Jacket'), collar(s, 'Jacket', open_=.4, h=.045), shoes(s, .24)]
    if n == 'Hero': return [shirt(s, 1.90, 1.0, .024, neck=.080, kind='canvas', slot='Jacket')]
    if n == 'Girl': return [pants(s, 1.04, .085, .006, .012, kind='denim', shrink=-.03, tears=(((.09, -.1, .52), (.035, .08, .025)),)), shirt(s, 1.90, .92, .024, vneck=.0, neck=.086, tear=.3, tears=(((-.12, -.08, 1.22), (.05, .07, .045)),), slot='Hoodie'), shoes(s)]
def hood(s, slot='Coat'):
    """rain hood: the back of the skull and neck, pushed out and smoothed, open around the face"""
    V = s.V; m = (V[:, 2] > 1.50) & (V[:, 2] < 1.90) & ((V[:, 1] > -.072 + .5 * np.clip(1.64 - V[:, 2], 0, .1)) | (V[:, 2] > 1.80)) & (np.abs(V[:, 0]) < .13) & (np.arange(len(V)) < len(V)); m[np.unique(s.T[s.M == 1])] = False; f = m[s.T].all(1); lab = sp.csgraph.connected_components(adjraw(s.T[f], len(V)), directed=False)[1]; cc = np.bincount(lab[s.T[f][:, 0]], minlength=lab.max() + 1); idx = np.where(f)[0][lab[s.T[f][:, 0]] == cc.argmax()]; u, i = np.unique(s.T[idx], return_inverse=True); g = Garment(); g.slot, g.t = slot, i.reshape(-1, 3); v0 = V[u]; c = np.array([0, .012, 1.72]); d = v0 - c; d /= np.linalg.norm(d, axis=1, keepdims=True); R_ = np.array([.106, .128, .146]); v = c + d * (1 / np.sqrt(((d / R_) ** 2).sum(1)))[:, None]; low = ss(1.66, 1.56, v0[:, 2]); v = v * (1 - low[:, None]) + (v0 + normals(v0, g.t) * .035) * low[:, None]; L = adj(g.t, len(u)); v = smooth(v, L, 60, .8); n = normals(v, g.t); v += n * (.0035 * np.sin(v[:, 2] * 130 + v[:, 1] * 60) * (fbm(v * 14, 2, 3) - .2))[:, None]; b_ = np.zeros(len(u), bool); b_[border(g.t)] = True; top_ = ss(1.70, 1.80, v[:, 2]); v[:, 1] -= .030 * top_ * ss(-.02, -.09, v[:, 1]); v[b_] += n[b_] * .005
    g.v, g.uv = v, s.UV[idx] * [.42, .30] + [.55, .02]; g.w = s.W[u]; g.simmed, g.collar, g.placed, g.head, g.hem, g.tears, g.tear, g.seed = True, True, True, np.zeros(len(g.t), bool), .004, (), 0, 1; return g
def build(n, reuse=False):
    s = make(n); gs = solve(n, s, outfit(n, s), reuse=reuse)
    for i, g in enumerate(gs):
        if getattr(g, 'collar', 0) and not getattr(g, 'placed', 0): loft(s, g, gs[i - 1])
    
    for g in gs: rip(g, s) if not getattr(g, 'collar', 0) else 0
    hide(s, gs); os.makedirs(ROOT + '/Art/chars', exist_ok=True); s.b = None; pickle.dump((s, gs), open(f'{ROOT}/Art/chars/{n}.pkl', 'wb')); print(n, [(g.slot, len(g.t)) for g in gs], flush=True)
def refit(n):
    """shoes and hidden skin again, keeping the solved cloth"""
    s, gs = pickle.load(open(f'{ROOT}/Art/chars/{n}.pkl', 'rb')); s.L = adj(s.T, len(s.V)); gs = [shoes(s, dict(Worker=.15, Father=.12, Butcher=.14).get(n, .105)) if g.slot == 'Shoe' else g for g in gs]; hide(s, gs); pickle.dump((s, gs), open(f'{ROOT}/Art/chars/{n}.pkl', 'wb')); print(n, 'skin left', int((~s.cut).sum()), flush=True)
if __name__ == '__main__': [build(n, True) for n in sys.argv[2:]] if sys.argv[1] == 'refit' else [build(n) for n in sys.argv[1:]]
