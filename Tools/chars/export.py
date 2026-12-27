"""Adds hair, eyes and teeth and writes Art/skin/<Name>.mbsk for the importer (positions in cm, y flipped; corner normals and UVs; a Jaw morph)."""
from look import *; from sculpt import *
OUT = ROOT + '/Art/skin'; HD = np.zeros(NB); HD[BI['head']] = 1
def scalp(s):
    V = s.V; x, y, z = np.abs(V[:, 0]), V[:, 1], V[:, 2]; line = np.interp(y, [-.12, -.085, -.055, -.03, .0, .02, .05, .10], [1.795, 1.79, 1.772, 1.748, 1.748, 1.708, 1.665, 1.652]) + .012 * (y < -.06) * np.clip((x - .035) / .03, 0, 1); ear = (x > .066) & (z < 1.752) & (y > -.02) & (y < .036); return (z > line) & ~ear & (z > 1.63) & (s.M_v == 0)
def hair(s, n, length, wd, style, seed, bald=0.):
    """alpha cards rooted on the scalp, combed by gravity and pushed out of the head"""
    r = np.random.default_rng(seed); V, N = s.V, s.N; m = scalp(s); T = s.T[m[s.T].all(1)]; A = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1); idx = r.choice(len(T), n, p=A / A.sum()); bc = r.dirichlet((1, 1, 1), n); P = np.einsum('nk,nkd->nd', bc, V[T[idx]]); Q = np.einsum('nk,nkd->nd', bc, N[T[idx]]); Q /= np.linalg.norm(Q, axis=1, keepdims=True)
    keep = fbm(P * 34, 3, seed) > bald; P, Q = P[keep], Q[keep]; n = len(P); crown = np.array([.010, .045, 1.842]); tr = cKDTree(V[V[:, 2] > 1.30]); BV, BN = V[V[:, 2] > 1.30], N[V[:, 2] > 1.30]; away = P - crown; away -= Q * (away * Q).sum(1, keepdims=True); away /= np.linalg.norm(away, axis=1, keepdims=True) + 1e-6
    L = length * r.uniform(.55, 1.25, n); k = 9 if length > .1 else 4
    if style == 'long': side = np.sign(P[:, 0] + r.normal(size=n) * .008); d = np.c_[side * .45, .30 - .55 * (P[:, 1] < -.05), np.full(n, -.45)] + Q * .10; g = 1.15
    else: d = away * .8 + Q * .35 + r.normal(size=(n, 3)) * .18; g = .12
    clump = np.floor(fbm(P * 45, 2, seed + 2) * 14); jit = np.random.default_rng(5).normal(size=(40, 3)) * .10; d = d + jit[clump.astype(int) % 40]; d /= np.linalg.norm(d, axis=1, keepdims=True); pts = [P - Q * .001]; p = P.copy(); lay = .0025 + r.random(n) * .009 * (1.0 if style == 'long' else .6)
    for j in range(k):
        d = d + [0, 0, -g] + r.normal(size=(n, 3)) * .05; d /= np.linalg.norm(d, axis=1, keepdims=True); p = p + d * (L / k)[:, None]; _, h = tr.query(p); o = ((p - BV[h]) * BN[h]).sum(1); near = np.linalg.norm(p - BV[h], axis=1) < .05; push = np.clip(lay * (.4 if j == 0 else 1) - o, 0, .03) * near; p = p + BN[h] * push[:, None]; pts.append(p.copy())
    pts = np.stack(pts, 1); tan = np.gradient(pts, axis=1); _, h = tr.query(pts.reshape(-1, 3)); up = BN[h].reshape(pts.shape); side = np.cross(tan, up); side /= np.linalg.norm(side, axis=2, keepdims=True) + 1e-9; w = wd * r.uniform(.7, 1.3, n)[:, None, None] * (1 - .35 * np.linspace(0, 1, k + 1))[None, :, None]; tilt = r.normal(size=(n, 1, 1)) * .5; side = side + up * tilt; Va = np.stack([pts - side * w, pts + side * w], 2).reshape(-1, 3); col = r.integers(0, 4, n); u0 = col / 4.; vv = np.linspace(1, 0, k + 1); U = np.stack([np.repeat(np.stack([u0, u0 + .25], 1)[:, None], k + 1, 1), np.repeat(np.repeat(vv[None, :, None], n, 0), 2, 2)], -1).reshape(-1, 2); st = 2 * (k + 1); b = (np.arange(n)[:, None] * st + np.arange(k)[None] * 2).ravel(); t = np.r_[np.c_[b, b + 1, b + 3], np.c_[b, b + 3, b + 2]]; Nn = (up + .0).reshape(-1, 3); Nn = np.repeat(Nn[:, None], 2, 1).reshape(-1, 3); Nn /= np.linalg.norm(Nn, axis=1, keepdims=True)
    _, near = tr.query(Va); ids = np.where(V[:, 2] > 1.30)[0][near]; W = s.W[ids].copy(); high = ss(1.50, 1.58, Va[:, 2])[:, None]; W = W * (1 - high) + HD * high; c = np.c_[np.repeat(r.uniform(.6, 1, n), st), np.tile(np.repeat(np.linspace(0, 1, k + 1), 2), n), np.zeros(n * st)]; return Va, t, U, Nn, W, c
STYLE = dict(Clerk=('short', 1500, .032, .0045, .28), Worker=('short', 1200, .020, .004, .30), Auntie=('long', 620, .16, .006, .25), Nurse=('long', 800, .27, .006, .22), Bare=('long', 90, .10, .003, .50), Father=('short', 1700, .026, .0045, .2), Butcher=('short', 1100, .030, .0045, .34), Girl=('long', 950, .34, .006, .2), Soldier=('short', 1500, .012, .0035, .3))
def parts(n):
    s, gs = pickle.load(open(f'{ROOT}/Art/chars/{n}.pkl', 'rb')); from wear import packuv; packuv(gs); b = load(); s.M_v = np.zeros(len(s.V), int); s.M_v[np.unique(s.T[s.M == 1])] = 1; P = []; N = normals(s.V, s.T); jp = b.JF['FACIAL_C_Jaw']; op = lambda v, w: rotx(v, jp, math.radians(17)) * w[:, None] + v * (1 - w[:, None]) - v
    ao = np.clip(1 - np.clip(((s.L @ s.V - s.V) * N).sum(1), 0, None) * 350, .5, 1) if hasattr(s, 'L') else np.ones(len(s.V))
    for slot, k in ((n + '_Head', 0), (n + '_Body', 1)): f = (s.M == k) & ~s.cut; P.append((slot, s.V, s.T[f], s.UV[f], N, s.W, np.c_[s.gore, ao, np.zeros(len(ao))], op(s.V, s.jaw)))
    for g in gs: P.append((f'{n}_{g.slot}', g.v, g.t, g.uv, normals(g.v, g.t), g.w, np.zeros((len(g.v), 3)), None))
    for k, sd in (('eyel', 1), ('eyer', -1)): v, t, uv, w = s.parts[k][:4]; P.append(('Eye', v, t, uv, normals(v, t), np.tile(HD, (len(v), 1)), np.zeros((len(v), 3)), None))
    v, t, uv, w = s.parts['teeth'][:4]; u, i = np.unique(np.round(v, 5), axis=0, return_inverse=True); i = i.ravel(); lab = sp.csgraph.connected_components(adjraw(i[t], len(u)), directed=False)[1][i]; size = np.bincount(lab); ext = np.array([np.ptp(v[lab == c], axis=0).max() for c in range(len(size))]); tooth = (ext[lab] < .016).astype(float); P.append(('Teeth', v, t, uv, normals(v, t), np.tile(HD, (len(v), 1)), np.c_[tooth, np.zeros((len(v), 2))], op(v, w)))
    if n not in STYLE: return P, s
    st, cnt, ln, wd, bald = STYLE[n]; v, t, uv, nn, w, c = hair(s, cnt, ln, wd, st, len(n) * 7 + 3, bald); P.append(('Hair', v, t, uv[t], nn, w, c, None)); return P, s
from wear import adjraw
def write(n, P, rename=None, name=None):
    os.makedirs(OUT, exist_ok=True); slots = []; V, T, U, NN, W, C, M, D = [], [], [], [], [], [], [], []; k = 0
    for slot, v, t, uv, nn, w, c, d in P:
        use = np.unique(t); mp = -np.ones(len(v), int); mp[use] = np.arange(len(use)); slots.append(slot) if slot not in slots else 0; V.append(v[use]); T.append(mp[t] + k); U.append(uv); NN.append(nn[t]); W.append(w[use]); C.append(c[use]); D.append(d[use] if d is not None else np.zeros((len(use), 3))); M.append(np.full(len(t), slots.index(slot))); k += len(use)
    V, T, U, NN, W, C, D, M = (np.concatenate(a) for a in (V, T, U, NN, W, C, D, M)); o = np.argsort(-W, 1)[:, :4]; ww = np.take_along_axis(W, o, 1); ww /= ww.sum(1, keepdims=True) + 1e-9; F = np.array([100, -100, 100.])
    with open(f'{OUT}/{name or n}.mbsk', 'wb') as f:
        f.write(b'MBK2' + struct.pack('<iiii', len(V), len(T), len(slots), NB)); wr = lambda a, t: f.write(np.ascontiguousarray(a).astype(t).tobytes()); st = lambda x: f.write(struct.pack('<i', len(x.encode())) + x.encode()); [st(x) for x in slots + MANNY]
        wr(V * F, '<f4'); wr((np.c_[np.clip(C, 0, 1), np.ones(len(C))] * 255 + .5), 'u1'); wr(o, '<i4'); wr(ww, '<f4'); wr(T, '<i4'); wr(M, '<i4'); wr(NN * [1, -1, 1], '<f4'); wr(np.stack([U[..., 0], 1 - U[..., 1]], -1), '<f4'); f.write(struct.pack('<i', 1)); st('Jaw'); wr(D * F, '<f4')
    print(n, len(V), len(T), slots, flush=True)
if __name__ == '__main__':
    for n in sys.argv[1:]: write(n, parts(n)[0])
