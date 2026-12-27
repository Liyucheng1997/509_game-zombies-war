"""The anatomical base: joins the engine's body and head templates, keeps their UVs, and gives named regions and a jaw.
Space: metres, z up, facing -y, feet on z=0. Only arrays derived at build time; nothing here is redistributed."""
import numpy as np, os, struct, math
import scipy.sparse as sp
from scipy.spatial import cKDTree
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_f = 'metacarpal 01 02 03'.split()
MANNY = ['root', 'pelvis', 'spine_01', 'spine_02', 'spine_03', 'spine_04', 'spine_05', 'neck_01', 'neck_02', 'head'] + [b + s for s in ('_l', '_r') for b in
        ['clavicle', 'upperarm', 'lowerarm', 'hand', 'thigh', 'calf', 'foot', 'ball', 'upperarm_twist_01', 'upperarm_twist_02', 'lowerarm_twist_01', 'lowerarm_twist_02', 'thigh_twist_01', 'thigh_twist_02', 'calf_twist_01', 'calf_twist_02',
         'thumb_01', 'thumb_02', 'thumb_03'] + [f'{a}_{k}' for a in ('index', 'middle', 'ring', 'pinky') for k in _f]]
BI = {b: i for i, b in enumerate(MANNY)}; NB = len(MANNY); SC, TZ, LIFT = .8461224, .10313, .1219
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def bell(x, c, w): return np.exp(-((x - c) / w) ** 2)
def normals(v, t):
    f = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]); n = np.zeros_like(v)
    for k in range(3): np.add.at(n, t[:, k], f)
    return n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12)
def adj(t, n):
    e = np.r_[t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]; A = sp.coo_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (n, n)).tocsr(); A.data[:] = 1; d = np.asarray(A.sum(1)).ravel(); d[d == 0] = 1; return sp.diags(1 / d) @ A
def smooth(v, L, it, w=1.0, lam=.6):
    w = np.broadcast_to(np.asarray(w, float), (len(v),))[:, None] * lam
    for _ in range(it): v = v + (L @ v - v) * w
    return v
def border(t):
    e = np.sort(np.r_[t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]], axis=1); u, c = np.unique(e, axis=0, return_counts=True); return np.unique(u[c == 1])
def weld(v, t):
    u, i, inv = np.unique(np.round(v, 5), axis=0, return_index=True, return_inverse=True); t = inv.ravel()[t]; ok = (t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2]); return u, t, i, ok
def noise3(p, seed=0):
    """value noise at 3d points, 0..1"""
    p = np.asarray(p, float); i = np.floor(p).astype(np.int64); f = p - i; f = f * f * (3 - 2 * f); r = 0
    def h(a): n = (a[..., 0] * 374761393 + a[..., 1] * 668265263 + a[..., 2] * 2147483647 + seed * 1274126177) & 0xffffffff; n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff; return ((n ^ (n >> 16)) & 0xffff) / 65535.
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1): r = r + h(i + [a, b, c]) * (f[..., 0] if a else 1 - f[..., 0]) * (f[..., 1] if b else 1 - f[..., 1]) * (f[..., 2] if c else 1 - f[..., 2])
    return r
def fbm(p, oct=5, seed=0, gain=.5):
    s = a = 0; g = 1.
    for o in range(oct): s = s + noise3(np.asarray(p) * 2 ** o + o * 17.3, seed + o) * g; a += g; g *= gain
    return s / a
def reduce(d, sel):
    par = dict(zip(d['bones'], d['par'])); m = []
    for n in d['names']:
        b = str(n)
        while b and b not in BI: b = str(par.get(b, ''))
        m.append(BI.get(b, BI['head']))
    m = np.array(m); W = np.zeros((len(sel), NB))
    for k in range(8): np.add.at(W, (np.arange(len(sel)), m[d['I'][sel, k]]), d['W'][sel, k])
    return W / (W.sum(1, keepdims=True) + 1e-9)
def facew(f, sel, fn):
    """vertex weight from a per-bone value: fn(name, head position)"""
    hd = {str(b): h for b, h in zip(f['bones'], f['head'])}; q = np.array([fn(str(n), hd.get(str(n), np.zeros(3)) + [0, 0, LIFT]) for n in f['names']]); return (q[f['I'][sel]] * f['W'][sel]).sum(1)
def jawbone(n, p):
    if 'Upper' in n and ('Lip' in n or 'Teeth' in n) and 'Tongue' not in n: return 0.
    if any(k in n for k in ('LipLower', 'LowerLip', 'TeethLower', 'Tongue', 'Chin')): return 1.
    if 'LipCorner' in n: return .5
    if 'Jaw' in n: return 1. if p[1] < -.06 else .75
    if not n.startswith('FACIAL') or 'Neck' in n or 'Adams' in n: return 0.
    return float(np.clip((1.672 - p[2]) / .05, 0, 1) * np.clip((-.005 - p[1]) / .05, 0, 1))
class Base: pass
def load():
    """V welded positions, T triangles, UV per corner, M 0 head / 1 body, W skin weights, jaw weight, separate parts"""
    c = os.path.join(ROOT, 'Art/base/joined.npz'); s = Base()
    if os.path.exists(c):
        d = np.load(c, allow_pickle=True)
        for k in d.files: setattr(s, k, d[k].item() if d[k].dtype == object else d[k])
        return s
    b = np.load(os.path.join(ROOT, 'Art/base/SKM_Body.npz')); f = np.load(os.path.join(ROOT, 'Art/base/SKM_Face.npz'))
    V, T, ix, ok = weld(b['v'], b['t']); T, ubb = T[ok], b['uv'][ok] - [1, 0]; WB = reduce(b, ix); V = (V - [0, -.000345, TZ]) / SC
    fm = f['m'] == 0; F, G, fx, ok = weld(f['v'], f['t'][fm]); G, ubf = G[ok], f['uv'][fm][ok]; WF = reduce(f, fx); jw = facew(f, fx, jawbone); used = np.unique(G); mp = -np.ones(len(F), int); mp[used] = np.arange(len(used)); F, WF, jw, G = F[used], WF[used], jw[used], mp[G]
    bb, fb = border(T), border(G); fb = fb[F[fb, 2] < 1.46]; from scipy.optimize import linear_sum_assignment; D = np.linalg.norm(V[bb][:, None] - F[fb][None], axis=2); r, cc = linear_sum_assignment(D); delta = np.zeros_like(V); delta[bb[r]] = F[fb[cc]] - V[bb[r]]; mid = {bb[r[k]]: fb[cc[k]] for k in range(len(r))}
    dd, near = cKDTree(V[bb]).query(V); V = V + delta[bb[near]] * (1 - ss(0, .10, dd))[:, None]; n0 = len(F); ren = np.arange(len(V)) + n0
    for k, v in mid.items(): ren[k] = v
    VV, WW, TT = np.r_[F, V], np.r_[WF, WB], np.r_[G, ren[T]]; s.UV = np.r_[ubf, ubb]; s.M = np.r_[np.zeros(len(G), int), np.ones(len(T), int)]; jw = np.r_[jw, np.zeros(len(V))]
    keep = np.unique(TT); mp = -np.ones(len(VV), int); mp[keep] = np.arange(len(keep)); s.V, s.W, s.T, s.jaw = VV[keep] + [0, 0, LIFT], WW[keep], mp[TT], jw[keep]; s.parts = {}
    for m, nm in ((1, 'teeth'), (2, 'saliva'), (3, 'eyel'), (4, 'eyer'), (5, 'edge'), (6, 'lash')):
        q = f['m'] == m; u, i = np.unique(f['t'][q], return_inverse=True); s.parts[nm] = (f['v'][u] + [0, 0, LIFT], i.reshape(-1, 3), f['uv'][q], facew(f, u, jawbone))
    s.J = {str(n): (h - [0, -.000345, TZ]) / SC + [0, 0, LIFT] for n, h in zip(b['bones'], b['head'])}; s.JF = {str(n): h + [0, 0, LIFT] for n, h in zip(f['bones'], f['head'])}
    np.savez(c, **{k: (np.array(v, dtype=object) if isinstance(v, dict) else v) for k, v in s.__dict__.items()}); return s
def rotx(v, piv, a):
    c, s = np.cos(a), np.sin(a); p = v - piv; return np.stack([p[..., 0], p[..., 1] * c - p[..., 2] * s, p[..., 1] * s + p[..., 2] * c], -1) + piv
