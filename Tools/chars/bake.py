"""Projects the painted views back onto the head, body and clothes, in their own UV layouts, and derives relief and wetness maps."""
from paintjobs import *
def sample(img, x, y):
    n = len(x); w = 8192; k = (n + w - 1) // w; X = np.zeros(k * w, 'f4'); Y = np.zeros(k * w, 'f4'); X[:n], Y[:n] = x, y; out = []
    for i in range(0, k, 8192): r = cv2.remap(img, X[i * w:(i + 8192) * w].reshape(-1, w), Y[i * w:(i + 8192) * w].reshape(-1, w), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); out.append(r.reshape(-1, *r.shape[2:]))
    return np.concatenate(out)[:n]
def fill(col, w):
    """push-pull hole filling"""
    lv = [(col * w[..., None], w)]; 
    while min(lv[-1][1].shape) > 4: c, a = lv[-1]; lv.append((cv2.pyrDown(c), cv2.pyrDown(a)))
    c, a = lv[-1]; out = c / np.maximum(a, 1e-6)[..., None]
    for c, a in lv[-2::-1]: up = cv2.pyrUp(out, dstsize=(c.shape[1], c.shape[0])); k = np.clip(a, 0, 1)[..., None]; out = np.where(k > 1e-3, c / np.maximum(a, 1e-6)[..., None] * k + up * (1 - k), up)
    return out
class Shots:
    """one painted canvas with its cameras"""
    def __init__(s, path, V, T, cams, H, sheet=True):
        im = np.array(Image.open(path).convert('RGB')).astype('f4') / 255; w, h = H['cell']; im = cv2.resize(im, (w * len(cams), h), interpolation=cv2.INTER_AREA) if im.shape[:2] != (h, w * len(cams)) else im; s.v = []; s.H = H
        for k, cam in enumerate(cams):
            P, d = project(V, cam['yaw'], H['cell'], H['scale'], np.array(H['c'])); tri, b, z = zbuffer(P[T], d[T], H['cell']); m = (tri >= 0).astype('u1'); m = cv2.distanceTransform(m, cv2.DIST_L2, 5); q = im[:, k * w:(k + 1) * w]; z = np.where(tri >= 0, z, 9.)
            s.v.append((cam['yaw'], q, m, cv2.dilate(z.astype('f4'), np.ones((3, 3))) if False else z.astype('f4')))
    def gather(s, P, N, power=4, bias=None, eps=.005):
        """P,N (n,3) -> colour sum and weight"""
        acc = np.zeros((len(P), 3), 'f4'); W = np.zeros(len(P), 'f4')
        for yaw, im, dist, z in s.v:
            p, d = project(P, yaw, s.H['cell'], s.H['scale'], np.array(s.H['c'])); a = math.radians(yaw); f = N[:, 0] * math.sin(a) * 1 - N[:, 1] * math.cos(a); ok = (p[:, 0] > 1) & (p[:, 0] < im.shape[1] - 2) & (p[:, 1] > 1) & (p[:, 1] < im.shape[0] - 2); x, y = p[:, 0] - .5, p[:, 1] - .5
            zz = sample(z, x, y); dd = sample(dist, x, y); w = np.clip(f - .12, 0, 1) ** power * ok * (np.abs(d - zz) < eps + .010 * (1 - np.clip(f, 0, 1))) * np.clip((dd - 1.5) / 5, 0, 1); w = w * (bias(yaw, P) if bias else 1); c_ = sample(im, x, y)
            if getattr(s, 'key', None) is not None: w = w * np.clip((np.linalg.norm(c_ - s.key, axis=1) - .10) * 12, 0, 1) * np.where(P[:, 2] > .80, np.clip((c_[:, 0] - c_[:, 2] - .06) * 10, 0, 1), 1)          # paper background and its spill
            acc += c_ * w[:, None]; W += w
        return acc, W
def relief(col, amt, sig=(1., 3., 8.)):
    """height from the painted detail, then a tangent space normal map (DirectX green)"""
    col = col.astype('f4'); g = (col @ np.array([.3, .59, .11], 'f4')).astype('f4'); h = sum((cv2.GaussianBlur(g, (0, 0), a * .6) - cv2.GaussianBlur(g, (0, 0), a * 2.2)) * k for a, k in zip(sig, (1., 1.1, .9))).astype('f4'); dx = cv2.Sobel(h, cv2.CV_32F, 1, 0, ksize=3); dy = cv2.Sobel(h, cv2.CV_32F, 0, 1, ksize=3); n = np.stack([-dx * amt, -dy * amt, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=2, keepdims=True); return (n * .5 + .5), h
def save(a, p): Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype('u1')).save(p, quality=95) if p.endswith('jpg') else Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype('u1')).save(p)
def delight(col, mask, s, k=.5):
    col = col.astype('f4')
    g = col @ np.array([.3, .59, .11], 'f4'); m = mask.astype('f4'); lo = cv2.GaussianBlur(g * m, (0, 0), s) / np.maximum(cv2.GaussianBlur(m, (0, 0), s), 1e-3); mean = (g * m).sum() / max(m.sum(), 1); return col * ((mean / np.maximum(lo, .03)) ** k)[..., None]
def maps(col, w, size, out, amt, blood=True):
    col = col.astype('f4')
    n, h = relief(col, amt); r, g, b = col[..., 0], col[..., 1], col[..., 2]; bl = np.clip((r - np.maximum(g, b) * 1.45) * 7, 0, 1) * np.clip((.55 - r) * 4, 0, 1) if blood else np.zeros_like(r); cav = np.clip(1 + h * 5, .3, 1); save(col, out + '_D.png'); save(n, out + '_N.png'); save(np.stack([cav, np.clip(.62 - .38 * bl + h * 1.5, .15, 1), cv2.GaussianBlur(bl.astype('f4'), (0, 0), 1.2)], -1), out + '_M.png')
def head(n, size=2048):
    s, gs, V, T, C = dressed(n); sh = Shots(f'{ROOT}/Art/paint/{n}_head.png', V, T, HEAD, HC); f = s.M == 0; A, m = bake(s.UV[f], {'p': s.V[s.T[f]], 'n': s.N[s.T[f]]}, size); q = m; P = A['p'][q]; N = A['n'][q]; N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
    acc, W = sh.gather(P, N, 5, lambda yaw, p: 1.35 if yaw == 0 else 1.); sb = Shots(f'{ROOT}/Art/paint/{n}_bodyA.png', V, T, BODY, BC); a2, W2 = sb.gather(P, N, 3, None, .008); k = np.clip(1 - W * 25, 0, 1) * (P[:, 2] < 1.60); acc += a2 * (k * .2)[:, None]; W = W + W2 * k * .2; col = np.zeros((size, size, 3), 'f4'); w = np.zeros((size, size), 'f4'); col[q] = acc / np.maximum(W, 1e-6)[:, None]; w[q] = np.clip(W * 25, 0, 1)
    # the back of the head, never painted: carry the colours around and add the same kind of mottling
    c = fill(col, w); nz = np.ones((size, size), 'f4'); nz[q] = .72 + .56 * fbm(P * 60, 5, 3); nz2 = np.ones((size, size), 'f4'); nz2[q] = .85 + .3 * fbm(P * 420, 3, 5); un = 1 - w; c = c * (1 - un[..., None] + un[..., None] * (nz * nz2)[..., None]); inner = np.zeros((size, size), 'f4'); inner[q] = ((P[:, 1] > -.098) & (P[:, 2] > 1.62) & (P[:, 2] < 1.69) & (np.abs(P[:, 0]) < .032) & (P[:, 1] < -.02) & (W < .01)); c = c * (1 - inner[..., None]) + inner[..., None] * np.array([.10, .018, .016])
    g = np.zeros((size, size), 'f4'); gA, _ = bake(s.UV[f], {'g': s.gore[s.T[f]][..., None]}, size); g = gA['g'][..., 0].astype('f4') * (1 - w * .75); c = c * (1 - g[..., None]) + g[..., None] * np.array([.20, .022, .016]) * nz[..., None]
    c = delight(c, m, 90, .35); maps(c, w, size, f'{ROOT}/Art/tex/T_{n}_Head', 9.); print(n, 'head', float(w[m].mean()), flush=True)
def body(n, tag='A', size=2048):
    s, gs, V, T, C = dressed(n); sh = Shots(f'{ROOT}/Art/paint/{n}_body{tag}.png', V, T, BODY, BC); hd = Shots(f'{ROOT}/Art/paint/{n}_head.png', V, T, HEAD, HC) if n == 'Xiaoman' else None
    if hd: sh.key = np.median(sh.v[0][1][:40, :40].reshape(-1, 3), 0)
    def put(v, t, uv, N, out, sz, skin=False):
        A, m = bake(uv, {'p': v[t], 'n': N[t]}, sz); P = A['p'][m]; Q = A['n'][m]; Q /= np.linalg.norm(Q, axis=1, keepdims=True) + 1e-9; acc, W = sh.gather(P, Q, 3, None, .008)
        if hd and not skin: a2, W2 = hd.gather(P, Q, 3, None, .008); k2 = np.clip((P[:, 2] - 1.60) / .03, 0, 1); acc = acc * (1 - k2)[:, None] + a2 * k2[:, None] * 3; W = W * (1 - k2) + W2 * k2 * 3
        col = np.zeros((sz, sz, 3), 'f4'); w = np.zeros((sz, sz), 'f4'); col[m] = acc / np.maximum(W, 1e-6)[:, None]; w[m] = np.clip(W * 12, 0, 1)
        if skin and not os.path.exists(f'{ROOT}/Art/tex/T_{n}_Head_D.png'): tone = np.array([.47, .30, .21], 'f4')
        elif skin: hc = cv2.resize(np.array(Image.open(f'{ROOT}/Art/tex/T_{n}_Head_D.png').convert('RGB')).astype('f4') / 255, (64, 64)).reshape(-1, 3); tone = np.median(hc, 0); lum = col[m] @ [.3, .59, .11]
        c = fill(col, w); un = (1 - w)[..., None]; nz = np.ones((sz, sz), 'f4'); nz[m] = .78 + .44 * fbm(P * 45, 5, 4); c = c * (1 - un) + un * c * nz[..., None]
        if skin: sk = np.zeros((sz, sz), 'f4'); sk[m] = np.clip(W * 12, 0, 1); base = np.ones((sz, sz, 3), 'f4') * tone * (nz ** 1.6)[..., None]; k = sk[..., None]; c = c * k + base * (1 - k)
        maps(c, w, sz, out, 6.); return float(w[m].mean())
    r = []
    if tag == 'A': f = s.M == 1; gr = s.gore; r.append(put(s.V, s.T[f], s.UV[f], s.N, f'{ROOT}/Art/tex/T_{n}_Body', size, True))
    slots = {}
    for g in gs: slots.setdefault(g.slot, []).append(g)
    for k, L in slots.items(): v = np.concatenate([g.v for g in L]); o = np.cumsum([0] + [len(g.v) for g in L]); t = np.concatenate([g.t + o[i] for i, g in enumerate(L)]); uv = np.concatenate([g.uv for g in L]); r.append((k, put(v, t, uv, normals(v, t), f'{ROOT}/Art/tex/T_{n}_{k}{tag}', 1024 if k == 'Shoe' else 2048)))
    print(n, tag, r, flush=True)
if __name__ == '__main__':
    os.makedirs(ROOT + '/Art/tex', exist_ok=True)
    for a in sys.argv[2:]:
        if sys.argv[1] == 'head': head(a)
        else:
            for t in 'AB':
                src = f'{ROOT}/Art/paint/{a}_body{t}.png'; mark = f'{ROOT}/Art/tex/.{a}_{t}'
                if os.path.exists(src) and not (os.path.exists(mark) and os.path.getmtime(mark) > os.path.getmtime(src)): body(a, t); open(mark, 'w').close()
