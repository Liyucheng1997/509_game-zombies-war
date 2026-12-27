"""Small vectorised software rasteriser: used for UV baking and for the depth images that steer the painting model."""
import numpy as np
def fragments(P, size, chunk=4_000_000):
    """P: (n,3,2) triangle corners in pixels. Yields tri index, x, y, barycentrics for every covered pixel centre."""
    W, H = size; lo = np.floor(P.min(1) - .5).astype(int); hi = np.ceil(P.max(1) + .5).astype(int); lo = np.maximum(lo, 0); hi = np.minimum(hi, [W, H]); ext = np.maximum(hi - lo, 0).max(1)
    a, b, c = P[:, 0], P[:, 1], P[:, 2]; D = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (b[:, 1] - a[:, 1]); ok = (np.abs(D) > 1e-9) & (ext > 0)
    prev = 0
    for s in (4, 8, 16, 32, 64, 128, 256, 512, 1024, 4096):
        ids = np.where(ok & (ext > prev) & (ext <= s))[0]; prev = s; k = max(1, chunk // (s * s))
        for q in range(0, len(ids), k):
            i = ids[q:q + k]; gx, gy = np.meshgrid(np.arange(s), np.arange(s)); X = lo[i, 0][:, None] + gx.ravel(); Y = lo[i, 1][:, None] + gy.ravel(); px, py = X + .5, Y + .5
            v = ((px - a[i, 0:1]) * (c[i, 1:2] - a[i, 1:2]) - (c[i, 0:1] - a[i, 0:1]) * (py - a[i, 1:2])) / D[i][:, None]; w = ((b[i, 0:1] - a[i, 0:1]) * (py - a[i, 1:2]) - (px - a[i, 0:1]) * (b[i, 1:2] - a[i, 1:2])) / D[i][:, None]; u = 1 - v - w
            m = (u >= -1e-4) & (v >= -1e-4) & (w >= -1e-4) & (X < W) & (Y < H); r, cc = np.nonzero(m); yield i[r], X[r, cc], Y[r, cc], np.stack([u[r, cc], v[r, cc], w[r, cc]], 1)
def zbuffer(P, Z, size):
    """nearest (smallest Z) triangle per pixel -> tri index image (-1 empty), barycentrics, depth"""
    W, H = size; best = np.full(W * H, np.inf); tri = np.full(W * H, -1); bar = np.zeros((W * H, 3))
    for i, x, y, b in fragments(P, size):
        if not len(i): continue
        z = (Z[i] * b).sum(1); k = y * W + x; o = np.lexsort((z, k)); k, z, i, b = k[o], z[o], i[o], b[o]; f = np.r_[True, k[1:] != k[:-1]]; k, z, i, b = k[f], z[f], i[f], b[f]; m = z < best[k]; best[k[m]] = z[m]; tri[k[m]] = i[m]; bar[k[m]] = b[m]
    return tri.reshape(H, W), bar.reshape(H, W, 3), best.reshape(H, W)
def bake(uvc, attrs, size):
    """uvc (n,3,2) in 0..1, v up. attrs: dict name -> (n,3,k) corner values. Returns dict of images plus mask."""
    P = np.stack([uvc[..., 0] * size, (1 - uvc[..., 1]) * size], -1); out = {k: np.zeros((size * size, a.shape[2])) for k, a in attrs.items()}; mask = np.zeros(size * size, bool)
    for i, x, y, b in fragments(P, (size, size)):
        k = y * size + x; mask[k] = True
        for n, a in attrs.items(): out[n][k] = np.einsum('nk,nkd->nd', b, a[i])
    return {k: v.reshape(size, size, -1) for k, v in out.items()}, mask.reshape(size, size)
