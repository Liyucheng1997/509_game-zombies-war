"""Cuts garments out of the body surface (so they inherit its UVs and weights) and hands them to Blender's cloth solver."""
from sculpt import *; import subprocess, sys
TMP = os.path.join(ROOT, 'Art/cloth')
def armparam(s):
    V, J = s.V, s.J; r = {}
    for k in 'lr': a, e, h = J[f'upperarm_{k}'], J[f'lowerarm_{k}'], J[f'hand_{k}']; u = (e - a) / np.linalg.norm(e - a); w = (h - e) / np.linalg.norm(h - e); p = (V - a) @ u / np.linalg.norm(e - a); q = (V - e) @ w / np.linalg.norm(h - e); r[k] = np.where(p < 1, p, 1 + np.clip(q, 0, 9))
    s.armt = np.where(V[:, 0] > 0, r['l'], r['r']); s.armw = s.W[:, [i for i, b in enumerate(MANNY) if any(k in b for k in ('upperarm', 'lowerarm', 'hand', 'thumb', 'index', 'middle', 'ring', 'pinky'))]].sum(1)
def top(s, sleeve, waist, neck=.078, neckz=1.50, vneck=0., open_=0.):
    x, y, z = s.V.T; ar = s.armw > .45; axis = np.hypot(x * .92, y - .015); vv = np.clip(1 - np.abs(x) / .055, 0, 1) * (y < 0); m = (z > waist) & (z < 1.60) & ((axis > neck) | (z < neckz - vneck * vv)) & (~ar | (s.armt < sleeve)) & ~(ar & (z < waist + .02) & (s.armt > sleeve))
    if open_: m &= ~((np.abs(x) < open_ * (.4 + 1.2 * np.clip(z - 1.0, 0, .5))) & (y < 0) & (z < 1.56))
    return m
def legs(s, waist, ankle): z = s.V[:, 2]; return (z < waist) & (z > ankle) & (s.armw < .35)
class Garment: pass
def cut(s, slot, mask, ease, pin, tear=0., tears=(), shrink=-.05, hem=.006, layer=0, sag=0., kind='cotton'):
    """ease: metres off the skin; pin: callable(V)->0..1 how firmly it is held"""
    if 'armt' not in s.__dict__: armparam(s)
    f = mask[s.T].all(1) & (s.M == 1) if slot != 'Shoe' else mask[s.T].all(1); 
    if slot != 'Shoe': f = mask[s.T].all(1)
    lab = sp.csgraph.connected_components(adjraw(s.T[f], len(s.V)), directed=False)[1]; big = np.bincount(lab[s.T[f][:, 0]], minlength=lab.max() + 1); keep = big[lab[s.T[f][:, 0]]] > 300; idx = np.where(f)[0][keep]; t = s.T[idx]; u, i = np.unique(t, return_inverse=True); g = Garment(); g.slot, g.src, g.t, g.uv, g.head = slot, u, i.reshape(-1, 3), s.UV[idx], s.M[idx] == 0
    v0, n0 = s.V[u], s.N[u]; L = adj(g.t, len(u)); e = ease(v0, s.armt[u]) if callable(ease) else np.full(len(u), float(ease)); v = v0 + n0 * e[:, None]; v = smooth(v, L, 25, .8); d = ((v - v0) * n0).sum(1); v += n0 * np.clip(e * .7 - d, 0, None)[:, None]; b = np.zeros(len(u), bool); b[border(g.t)] = True
    e2 = np.r_[g.t[:, [0, 1]], g.t[:, [1, 2]], g.t[:, [2, 0]]]; B = e2[b[e2].all(1)]; A = sp.coo_matrix((np.ones(len(B) * 2), (np.r_[B[:, 0], B[:, 1]], np.r_[B[:, 1], B[:, 0]])), (len(u),) * 2).tocsr(); dg = np.maximum(np.asarray(A.sum(1)).ravel(), 1); A = sp.diags(1 / dg) @ A
    for _ in range(40): v[b] += ((A @ v)[b] - v[b]) * .5
    v = smooth(v, L, 3, .6 * ~b); g.v, g.w, g.pin, g.shrink, g.layer, g.sag, g.kind, g.hem = v, s.W[u], np.clip(pin(v0), 0, 1), shrink, layer, sag, kind, hem; g.gore = s.gore[u] * .0; g.tears = tears; g.tear = tear; g.seed = s.seed; return g
def adjraw(t, n): e = np.r_[t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]; return sp.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n))
def tube(s, slot, z0, z1, r, flare, n=110, m=44, open_front=False, **k):
    """skirt: rings that start on the body and widen"""
    th = np.linspace(0, 2 * np.pi, n + 1); V = s.V; body = s.armw < .35 if 'armw' in s.__dict__ else np.ones(len(V), bool); P, U = [], []
    for j in range(m + 1):
        z = z0 + (z1 - z0) * j / m; q = V[body & (np.abs(V[:, 2] - max(z, .80)) < .02)]; a = np.arctan2(q[:, 0], -q[:, 1]); d = np.hypot(q[:, 0], q[:, 1]); R = np.array([(d * (np.abs(np.angle(np.exp(1j * (a - t)))) < .22)).max() for t in th]); R = np.convolve(np.r_[R[-6:-1], R, R[1:6]], np.ones(11) / 11, 'valid'); R = R + r + flare * (j / m)
        for t, x in zip(th, R): P.append([x * math.sin(t), -x * math.cos(t), z]); U.append([.02 + .96 * t / (2 * np.pi), .02 + .96 * (1 - j / m)])
    P, U = np.array(P), np.array(U); k0 = n + 1; i, j = np.meshgrid(np.arange(n), np.arange(m), indexing='ij'); a = (j * k0 + i).ravel(); T = np.r_[np.c_[a, a + k0, a + k0 + 1], np.c_[a, a + k0 + 1, a + 1]]; g = Garment(); wm = np.arange(len(P)); wm[np.arange(m + 1) * k0 + n] = np.arange(m + 1) * k0; g.slot, g.t, g.uv = slot, wm[T], U[T]; g.v = P; _, near = cKDTree(V).query(P); g.w = s.W[near].copy(); g.src = near; low = ss(z0 - .1, z0 - .35, P[:, 2]); mid = ss(.10, 0, np.abs(P[:, 0]));
    for a_, b_ in (('thigh_l', 'thigh_r'), ('calf_l', 'calf_r')): m_ = (g.w[:, BI[a_]] + g.w[:, BI[b_]]) / 2; f = (.5 * mid)[:, None]; g.w[:, [BI[a_], BI[b_]]] = g.w[:, [BI[a_], BI[b_]]] * (1 - f) + m_[:, None] * f
    g.pin = ss(z0 - .05, z0 - .01, P[:, 2]); g.shrink, g.layer, g.sag, g.kind, g.hem, g.tears, g.tear, g.seed, g.head = k.get('shrink', -.02), 0, 0, 'cotton', .005, k.get('tears', ()), k.get('tear', 0), s.seed, np.zeros(len(g.t), bool); return g
def shoes(s, high=.105):
    if 'armt' not in s.__dict__: armparam(s)
    m = s.V[:, 2] < high; f = m[s.T].all(1); idx = np.where(f)[0]; u, i = np.unique(s.T[idx], return_inverse=True); g = Garment(); g.slot, g.src, g.t, g.uv = 'Shoe', u, i.reshape(-1, 3), s.UV[idx]; v0, n0 = s.V[u], s.N[u]; L = adj(g.t, len(u)); sole = ss(.03, .012, v0[:, 2]); v = smooth(v0, L, 26, .8)
    for k in (1, -1):                                                            # one shoe at a time: replace the toes by a clean rounded last
        q = v0[:, 0] * k > 0; c = np.array([np.median(v0[q & (v0[:, 1] > -.06), 0]), 0, 0]); yy = v0[q, 1]; y0, y1 = yy.min(), yy.max(); bins = np.linspace(y0, y1, 26); zz = v0[q, 2]; xx = v0[q, 0]; top = np.array([zz[np.abs(yy - y_) < .012].max() if (np.abs(yy - y_) < .012).any() else .02 for y_ in bins]); lo_ = np.array([xx[(np.abs(yy - y_) < .012)].min() if (np.abs(yy - y_) < .012).any() else np.nan for y_ in bins]); hi_ = np.array([xx[(np.abs(yy - y_) < .012)].max() if (np.abs(yy - y_) < .012).any() else np.nan for y_ in bins]); ker = np.ones(5) / 5; f_ = lambda a: np.convolve(np.r_[[a[0]] * 2, np.where(np.isnan(a), np.nanmean(a), a), [a[-1]] * 2], ker, 'valid'); top, lo_, hi_ = f_(top), f_(lo_), f_(hi_); t = ss(-.075, -.115, v0[q, 1]); mid = np.interp(yy, bins, (lo_ + hi_) / 2); hw = np.interp(yy, bins, (hi_ - lo_) / 2); h = np.interp(yy, bins, top) + .004; round_ = np.sqrt(np.clip(1 - ((np.clip(y0 + .035 - yy, 0, .035)) / .037) ** 2, .05, 1)); hw = hw * round_ + .001; dx = (v0[q, 0] - mid); r_ = np.clip(np.abs(dx) / np.maximum(hw, 1e-3), 0, 1); zt = .008 + (h - .008) * np.sqrt(np.clip(1 - r_ ** 3.2, 0, 1)); w = np.where(v0[q, 2] > .5 * h, 1., 0.); vt = np.stack([mid + np.sign(dx) * np.minimum(np.abs(dx), hw), yy, np.where(n0[q, 2] > -.35, np.maximum(v0[q, 2] * .15 + zt * .85, .004), .0)], 1); v[q] = v[q] * (1 - t[:, None]) + vt * t[:, None]
    v = smooth(v, L, 14, .7); n = normals(v, g.t); v = v + n * (.0105 * (1 - .55 * ss(.06, .10, v0[:, 2])))[:, None]; v = smooth(v, L, 5, .5); n = normals(v, g.t)
    v[:, 2] = np.where(v[:, 2] < .016, -.004, v[:, 2]); rim = ss(.030, .012, v[:, 2]) * np.clip(1 - np.abs(n[:, 2]) * 1.4, 0, 1); v[:, :2] += n[:, :2] * (rim * .0055)[:, None]
    g.v, g.w, g.simmed = v, s.W[u], True; g.head = np.zeros(len(g.t), bool); g.hem = .004; g.tears, g.tear, g.seed = (), 0, s.seed; return g
def solve(name, s, gs, frames=30, reuse=False):
    """runs all garments of one person through the solver, inner layers first"""
    os.makedirs(TMP, exist_ok=True); f = f'{TMP}/{name}'; L = s.L; col = smooth(s.V, L, 2, .4); d = dict(body_v=col, body_t=s.T, n=len(gs), frames=frames)
    for i, g in enumerate(gs):
        if getattr(g, 'simmed', False): d[f'skip{i}'] = 1; continue
        d.update({f'v{i}': g.v, f't{i}': g.t, f'uv{i}': g.uv, f'p{i}': g.pin, f'w{i}': np.argsort(-g.w, 1)[:, :4], f'ww{i}': -np.sort(-g.w, 1)[:, :4], f's{i}': g.shrink, f'h{i}': g.hem, f'k{i}': g.kind, f'sag{i}': g.sag})
    if not (reuse and os.path.exists(f + '_out.npz')):
      np.savez(f + '_in.npz', **d); r = subprocess.run([os.environ.get('BLENDER_EXE', 'D:/Blender/blender.exe'), '-b', '--factory-startup', '--python-exit-code', '1', '-P', os.path.join(ROOT, 'Tools/blender/cloth.py'), '--', f + '_in.npz', f + '_out.npz'], capture_output=True, text=True, encoding='utf8', errors='replace')
      if r.returncode: print(r.stdout[-3000:], r.stderr[-2000:]); raise SystemExit(1)
    o = np.load(f + '_out.npz')
    for i, g in enumerate(gs):
        if f'v{i}' not in o.files: continue
        g.v, g.t, g.uv = o[f'v{i}'], o[f't{i}'], o[f'uv{i}']; W = np.zeros((len(g.v), NB)); _, k = cKDTree(d[f'v{i}']).query(o[f'r{i}']); g.w = g.w[k] if len(g.w) != len(g.v) or True else g.w; g.w = smooth(g.w, adj(g.t, len(g.v)), 4, .8); g.src = None
    return gs
def rip(g, s):
    """tears: ragged holes and frayed hems"""
    q = g.v; keep = np.ones(len(g.t), bool); n = fbm(q * 70, 4, g.seed + 3); n2 = fbm(q * 26, 3, g.seed + 7)
    for c, r in g.tears: d = np.sqrt((((q - np.array(c)) / np.array(r)) ** 2).sum(1)) + (n - .5) * 1.2; keep &= ~(d[g.t] < .85).any(1)
    if g.tear: b = q[border(g.t)]; b = b[b[:, 2] < q[:, 2].min() + .10] if g.slot != 'Pants' else b[b[:, 2] < .9]; dd, _ = cKDTree(b).query(q); keep &= ~((dd < (n2 - .52) * .30 * g.tear)[g.t].any(1) & (q[g.t][:, :, 2].mean(1) < 1.45))
    lab = sp.csgraph.connected_components(adjraw(g.t[keep], len(q)), directed=False)[1]; c = np.bincount(lab[g.t[keep][:, 0]], minlength=lab.max() + 1); k2 = c[lab[g.t[keep][:, 0]]] > 400; f = np.where(keep)[0][k2]; g.t, g.uv = g.t[f], g.uv[f]; return g

def hide(s, gs):
    """drop skin that no garment lets you see: faces well inside a covered area"""
    P, B = [], []
    for g in gs:
        if getattr(g, 'collar', 0): continue
        P.append(g.v); m = np.zeros(len(g.v), bool); m[border(g.t)] = True; B.append(m)
    P, B = np.concatenate(P), np.concatenate(B); d, i = cKDTree(P).query(s.V); db, _ = cKDTree(P[B]).query(s.V); lab = np.concatenate([np.full(len(g.v), g.slot == 'Shoe') for g in gs if not getattr(g, 'collar', 0)]); N = np.concatenate([normals(g.v, g.t) for g in gs if not getattr(g, 'collar', 0)]); dv = P[i] - s.V; nn = (dv * s.N).sum(1); lat = np.linalg.norm(dv - nn[:, None] * s.N, axis=1); cov = (nn > -.004) & (lat < .010) & (d < .075) & (db > .034); foot = lab[i] & (s.V[:, 2] < .085); s.cut0 = getattr(s, 'cut0', s.cut.copy()); s.cut = s.cut0 | ((cov | foot)[s.T].all(1) & ~((s.V[s.T][:, :, 2].mean(1) > 1.485)))

def packuv(gs):
    """pieces that share a slot get their own strip of the texture, wide in proportion to the cloth in them"""
    by = {}
    for g in gs: by.setdefault(g.slot, []).append(g)
    for L in by.values():
        if len(L) < 2: continue
        A = np.array([np.linalg.norm(np.cross(g.v[g.t[:, 1]] - g.v[g.t[:, 0]], g.v[g.t[:, 2]] - g.v[g.t[:, 0]]), axis=1).sum() for g in L]); w = np.maximum(A / A.sum(), .14); w /= w.sum(); x = 0.
        for g, k in zip(L, w): lo, hi = g.uv.min((0, 1)), g.uv.max((0, 1)); q = (g.uv - lo) / np.maximum(hi - lo, 1e-6); g.uv = np.stack([x + .006 + q[..., 0] * (k - .012), .008 + q[..., 1] * .984], -1); x += k
    return gs
