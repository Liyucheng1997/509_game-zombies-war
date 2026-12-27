"""Game-ready people for the browser: simplified LODs, creases of the solved cloth and the painted pores baked into normal maps, one atlas for body and clothes.
python chars.py Name... -> Art/web/<Name>.bin + textures"""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'chars'))
import json, subprocess, cv2; from export import *; from bake import relief
WEB = ROOT + '/Art/web'; os.makedirs(WEB, exist_ok=True); TEX = ROOT + '/Art/tex/'
CAP = dict(Head=(9500, 2600, 700), Body=(3600, 1000, 260), Shoe=(900, 260, 80), Pants=(4200, 1100, 260), Eye=(260, 90, 40), Teeth=(1300, 260, 40)); DEF = (6200, 1500, 340)
def split(v, t, uv, nn):
    """unique (vertex, uv) pairs"""
    key = np.c_[t.reshape(-1), np.round(uv.reshape(-1, 2) * 16384).astype(np.int64)]; u, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); return u[:, 0], uv.reshape(-1, 2)[first], nn.reshape(-1, 3)[first], inv.ravel().reshape(-1, 3)
def simplify(parts, name):
    f = f'{WEB}/{name}_s'; b = [struct.pack('<i', len(parts))]
    for v, n, uv, ex, lock, idx, tg in parts: at = np.c_[n, uv, ex].astype('<f4'); w = np.r_[np.full(3, .5), np.full(2, 1.2), np.full(ex.shape[1], .8)].astype('<f4'); b += [struct.pack('<iiii', len(v), len(idx), at.shape[1], len(tg)), np.array(tg, '<u4').tobytes(), v.astype('<f4').tobytes(), at.tobytes(), w.tobytes(), lock.astype('<u4').tobytes(), idx.astype('<u4').tobytes()]
    open(f + 'i.bin', 'wb').write(b''.join(b)); r = subprocess.run(['node', ROOT + '/Tools/web/simplify.mjs', f + 'i.bin', f + 'o.bin'], capture_output=True, text=True, cwd=ROOT); 
    if r.returncode: raise SystemExit(r.stderr[-1500:])
    d = open(f + 'o.bin', 'rb').read(); o = 0; R_ = []
    for _ in parts:
        nl = struct.unpack_from('<i', d, o)[0]; o += 4; L = []
        for _ in range(nl): k = struct.unpack_from('<i', d, o)[0]; o += 4; L.append(np.frombuffer(d, '<u4', k, o).reshape(-1, 3).astype(int)); o += k * 4
        R_.append(L)
    os.remove(f + 'i.bin'); os.remove(f + 'o.bin'); return R_
def tangent(P, U, N, idx):
    """per vertex tangent + sign, the same way the shader derives it"""
    a, b, c = P[idx[:, 0]], P[idx[:, 1]], P[idx[:, 2]]; ua, ub, uc = U[idx[:, 0]], U[idx[:, 1]], U[idx[:, 2]]; e1, e2 = b - a, c - a; d1, d2 = ub - ua, uc - ua; r = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]; r = np.where(np.abs(r) < 1e-12, 1e-12, r)[:, None]; tg = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) / r; bt = (e2 * d1[:, 0:1] - e1 * d2[:, 0:1]) / r; T_, B_ = np.zeros_like(P), np.zeros_like(P)
    for k in range(3): np.add.at(T_, idx[:, k], tg / (np.linalg.norm(tg, axis=1, keepdims=True) + 1e-9)); np.add.at(B_, idx[:, k], bt / (np.linalg.norm(bt, axis=1, keepdims=True) + 1e-9))
    T_ -= N * (T_ * N).sum(1, keepdims=True); T_ /= np.linalg.norm(T_, axis=1, keepdims=True) + 1e-9; s = np.sign((np.cross(N, T_) * B_).sum(1)); s[s == 0] = 1; return np.c_[T_, s]
def rdt(p, s): a = cv2.imread(p, cv2.IMREAD_COLOR); a = cv2.resize(a, (s, s), interpolation=cv2.INTER_AREA) if a.shape[0] != s else a; return a[..., ::-1].astype('f4') / 255
def bakeN(hv, ht, huv, hn, lP, lU, lN, lT, lidx, painted, size, k=1.):
    """geometry normal of the dense mesh expressed in the light mesh's tangent frame, then the painted relief on top; OpenGL green"""
    A, m1 = bake(huv, {'n': hn}, size); L, m2 = bake(lU[lidx], {'n': lN[lidx], 't': lT[lidx]}, size); n = A['n'] / (np.linalg.norm(A['n'], axis=2, keepdims=True) + 1e-9); N = L['n'] / (np.linalg.norm(L['n'], axis=2, keepdims=True) + 1e-9); T_ = L['t'][..., :3]; T_ = T_ - N * (T_ * N).sum(2, keepdims=True); T_ /= np.linalg.norm(T_, axis=2, keepdims=True) + 1e-9; B_ = np.cross(N, T_) * np.sign(L['t'][..., 3:4]); ts = np.stack([(n * T_).sum(2), (n * B_).sum(2), np.clip((n * N).sum(2), .15, 1)], -1); ts[~(m1 & m2)] = [0, 0, 1]
    p = painted * 2 - 1; p[..., 1] *= -1; o = np.stack([ts[..., 0] / ts[..., 2] + p[..., 0] / np.maximum(p[..., 2], .2) * k, ts[..., 1] / ts[..., 2] + p[..., 1] / np.maximum(p[..., 2], .2) * k, np.ones((size, size))], -1); o /= np.linalg.norm(o, axis=2, keepdims=True); return o * .5 + .5, m2
def dil(a, m, it=10):
    """bleed colours over the seams"""
    a = a.astype('f4').copy(); m = m.astype('f4')
    for _ in range(it): b = cv2.blur(a * m[..., None], (3, 3)); w = cv2.blur(m, (3, 3)); g = (m < .5) & (w > 1e-3); a[g] = (b[g] / w[g][:, None]); m = np.where(g, 1, m)
    return a
def webp(a, p, q=88): Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype('u1')).save(p, 'WEBP', quality=q, method=5)
def run(n, tex=True, alts=('A', 'B'), hair_scale=.62):
    P, s = parts(n); idx = {}; PR = []; meta = []
    for slot, v, t, uv, nn, w, c, d in P:
        kind = slot.split('_')[-1] if '_' in slot else slot
        if kind == 'Hair' or n == 'Hero' and kind not in ('Body', 'Jacket'): continue
        ids, U, N, ix = split(v, t, uv, nn[t]); e = np.r_[ix[:, [0, 1]], ix[:, [1, 2]], ix[:, [2, 0]]]; tg = CAP.get(kind, DEF); tg = [min(x, len(ix)) for x in tg]
        ex = w[ids]; top = np.argsort(-ex.sum(0))[:6]; jw = (np.linalg.norm(d[ids], axis=1) / .03 if d is not None else np.zeros(len(ids))); lock = np.zeros(len(ids)); PR.append((v[ids], N, U, np.c_[ex[:, top], jw * 1.5], lock, ix, tg)); meta.append((slot, kind, ids, v, t, uv, nn, w, c, d, U, N))
    simp = simplify(PR, n); H = dict(parts=[]); buf = bytearray()
    def put(a, ty): 
        while len(buf) % 4: buf.append(0)
        o = len(buf); buf.extend(np.ascontiguousarray(a).astype(ty).tobytes()); return o
    clothes = [k for _, k, *_ in meta if k not in ('Head', 'Eye', 'Teeth')]; clothes = list(dict.fromkeys(clothes)); g = 2; cells = {}; order = sorted(clothes, key=lambda k: k in ('Shoe', 'Body')); 
    # atlas: up to three garments get a quarter each, skin and shoes share the last quarter
    big = [k for k in order if k not in ('Shoe', 'Body')]; small = [k for k in order if k in ('Shoe', 'Body')]
    for i, k in enumerate(big[:3]): cells[k] = (i % 2 * .5, i // 2 * .5, .5)
    if len(big) < 3: free = [(i % 2 * .5, i // 2 * .5) for i in range(len(big), 4)]; [cells.__setitem__(k, (*free[j], .5)) for j, k in enumerate(small)]
    else: cells['Body'] = (.5, .5, .5) if 'Shoe' not in small else (.5, .5, .25); cells.setdefault('Shoe', (.75, .75, .25)); cells['Body'] = (.5, .5, .5) if 'Shoe' not in small else cells['Body']
    if len(big) >= 3 and 'Shoe' in small: cells['Body'] = (.5, .5, .375); cells['Shoe'] = (.875, .875, .125)
    SZ = 2048; at = {a: np.zeros((SZ, SZ, 4), 'f4') for a in alts}; aN = np.full((SZ, SZ, 3), .5, 'f4'); aN[..., 2] = 1; H['cells'] = cells; mir = 1e-3
    for (slot, kind, ids, v, t, uv, nn, w, c, d, U, N), L in zip(meta, simp):
        used = np.unique(np.concatenate([x.ravel() for x in L])); mp = -np.ones(len(ids), int); mp[used] = np.arange(len(used)); L = [mp[x] for x in L]; pv = v[ids][used]; U2, N2 = U[used], N[used]; N2 = normals(pv, L[0]) if False else N2; T4 = tangent(pv, U2, N2, L[0]); have = np.zeros(len(pv), bool); have[np.unique(L[0])] = True
        for x in L[1:]: tx = tangent(pv, U2, N2, x); u_ = np.setdiff1d(np.unique(x), np.where(have)[0]); T4[u_] = tx[u_]; have[u_] = True
        bad = np.linalg.norm(T4[:, :3], axis=1) < .5; ax = np.where(np.abs(N2[:, :1]) < .8, [[1., 0, 0]], [[0, 1., 0]]); fb = np.cross(N2, ax); fb /= np.linalg.norm(fb, axis=1, keepdims=True) + 1e-9; T4[bad, :3] = fb[bad]
        W = w[ids][used]; o = np.argsort(-W, 1)[:, :4]; ww = np.take_along_axis(W, o, 1); ww = ww / ww.sum(1, keepdims=True); q = np.round(ww * 255).astype(int); q[:, 0] += 255 - q.sum(1)
        jw = np.zeros(len(used)) if d is None else np.clip((np.linalg.norm(d[ids][used], axis=1) / (np.linalg.norm(rotx(pv, s_jaw(), math.radians(17)) - pv, axis=1) + 1e-6)), 0, 1); mat = 0 if kind == 'Head' else 2 if kind == 'Eye' else 3 if kind == 'Teeth' else 1; UU = U2.copy()
        if mat == 1:
            cx, cy, sz = cells[kind]; pad = .004; UU = np.c_[cx + (pad + U2[:, 0] * (1 - 2 * pad)) * sz, 1 - (cy + (pad + (1 - U2[:, 1]) * (1 - 2 * pad)) * sz)]
            if tex:
                px = int(sz * SZ); 
                pN = rdt(TEX + f'T_{n}_{kind}' + ('' if kind == 'Body' else 'A') + '_N.png', px); im, m = bakeN(v, t, uv, nn[t], pv, U2, N2, T4, L[0], pN, px, .22); cid = (int(cy * SZ), int(cx * SZ)); ins = lambda a, tgt, c0: tgt.__setitem__((slice(cid[0], cid[0] + px), slice(cid[1], cid[1] + px), slice(0, c0)), a); prev = aN[cid[0]:cid[0] + px, cid[1]:cid[1] + px]; im = dil(im, m); im = np.where((np.abs(prev - [.5, .5, 1]).sum(2) > .01)[..., None] & ~m[..., None], prev, im); ins(im, aN, 3)
                for a in alts:
                    base = TEX + f'T_{n}_{kind}' + ('' if kind == 'Body' else a if os.path.exists(TEX + f'T_{n}_{kind}{a}_D.png') else 'A'); D_ = rdt(base + '_D.png', px); M_ = rdt(base + '_M.png', px); D_ = np.clip(D_ * [1.28, 1.25, 1.25], 0, 1) if n == 'Hero' and kind == 'Body' else D_; z = np.dstack([D_ * (.55 + .45 * M_[..., :1]), M_[..., 1]]); ins(z, at[a], 4)
        elif mat == 0 and tex: D_ = rdt(TEX + f'T_{n}_Head_D.png', 2048); M_ = rdt(TEX + f'T_{n}_Head_M.png', 2048); im, m = bakeN(v, t, uv, nn[t], pv, U2, N2, T4, L[0], rdt(TEX + f'T_{n}_Head_N.png', 1024), 1024, .30); webp(np.dstack([D_ * (.6 + .4 * M_[..., :1]), M_[..., 1]]), f'{WEB}/{n}_head_D.webp', 86); webp(dil(im, m), f'{WEB}/{n}_head_N.webp', 90)
        r = pv; lo, hi = r.min(0), r.max(0); H['parts'].append(dict(mat=mat, kind=kind, n=len(used), lo=lo.tolist(), hi=hi.tolist(), p=put((r - lo) / np.maximum(hi - lo, 1e-6) * 65535 + .5, '<u2'), nrm=put(np.round(N2 * 127), 'i1'), tan=put(np.round(T4 * 127), 'i1'), uv=put(np.clip(UU, 0, 1) * 65535 + .5, '<u2'), si=put(o, 'u1'), sw=put(q, 'u1'), c=put(np.c_[jw, np.clip(c[ids][used], 0, 1)] * 255 + .5, 'u1'), idx=[[put(x, '<u2'), int(x.size)] for x in L]))
    if n in STYLE and STYLE[n][1]:
        st, cnt, ln, wd, bald = STYLE[n]; k0 = np.random.default_rng(1); v, t, uv, nn, w, c = hair(s, int(cnt * hair_scale), ln, wd / math.sqrt(hair_scale), st, len(n) * 7 + 3, bald); steps = v.shape[0]
        lo, hi = v.min(0), v.max(0); o = np.argsort(-w, 1)[:, :4]; ww = np.take_along_axis(w, o, 1); ww = ww / ww.sum(1, keepdims=True); q = np.round(ww * 255).astype(int); q[:, 0] += 255 - q.sum(1); nq = len(t); per = (np.where(t[:, 0] == 0)[0].size and 0) or 0; H['parts'].append(dict(mat=4, kind='Hair', n=len(v), lo=lo.tolist(), hi=hi.tolist(), p=put((v - lo) / (hi - lo) * 65535 + .5, '<u2'), nrm=put(np.round(nn * 127), 'i1'), uv=put(np.clip(uv, 0, 1) * 65535 + .5, '<u2'), si=put(o, 'u1'), sw=put(q, 'u1'), c=put(np.c_[np.zeros(len(v)), c] * 255 + .5, 'u1'), idx=[[put(t, '<u2' if len(v) < 65536 else '<u4'), int(t.size)]] + [[put(t[np.isin((np.arange(len(t)) * 0 + t[:, 0]) // (2 * card(st, ln)), np.arange(0, 99999, 3))], '<u2'), 0]]))
        a, b = H['parts'][-1]['idx']; b[1] = int(np.isin(t[:, 0] // (2 * card(st, ln)), np.arange(0, 99999, 3)).sum() * 3)
    J = {b: s.J[b].tolist() for b in MANNY if b in s.J}; H['joints'] = [J.get(b, [0, 0, 0]) for b in MANNY]; H['bones'] = MANNY; H['jaw'] = s_jaw().tolist()
    if tex:
        for a in alts:
            if a == 'A' or os.path.exists(f'{ROOT}/Art/paint/{n}_body{a}.png'): webp(at[a], f'{WEB}/{n}_body{a}_D.webp', 86)
        webp(aN, f'{WEB}/{n}_body_N.webp', 90)
    json.dump(H, open(f'{WEB}/{n}.json', 'w')); open(f'{WEB}/{n}.bin', 'wb').write(buf); print(n, len(buf) // 1024, 'KB', [(p['kind'], [i[1] // 3 for i in p['idx']]) for p in H['parts']], flush=True)
_J = None
def s_jaw():
    global _J
    if _J is None: _J = load().JF['FACIAL_C_Jaw']
    return _J
def card(st, ln): return (9 if ln > .1 else 4) + 1
if __name__ == '__main__': [run(n, 'notex' not in sys.argv) for n in sys.argv[1:] if n != 'notex']
