"""Quick software previews so that every sculpting step can be looked at without starting an engine."""
from human import *; from raster import *; from PIL import Image
def project(V, yaw, size, scale, c):
    a = math.radians(yaw); p = V - c; x = p[:, 0] * math.cos(a) + p[:, 1] * math.sin(a); d = -p[:, 0] * math.sin(a) + p[:, 1] * math.cos(a); return np.stack([size[0] / 2 + x * scale, size[1] / 2 - p[:, 2] * scale], -1), d
def view(V, T, yaw=0, size=(600, 700), scale=2300, c=(0, -.02, 1.71), col=None, N=None, light=(.4, -.7, .6)):
    P, d = project(V, yaw, size, scale, np.array(c)); tri, b, z = zbuffer(P[T], d[T], size); N = normals(V, T) if N is None else N; q = np.maximum(tri, 0); nn = np.einsum('hwk,hwkd->hwd', b, N[T][q]); nn /= np.linalg.norm(nn, axis=2, keepdims=True) + 1e-9; l = np.array(light); l = l / np.linalg.norm(l); sh = np.repeat((np.clip(nn @ l, 0, 1) * .8 + .15)[..., None], 3, 2)
    if col is not None: sh = sh * np.einsum('hwk,hwkd->hwd', b, col[T][q])
    sh[tri < 0] = .02; return (np.clip(sh, 0, 1) ** .45 * 255).astype('u1')
def sheet(ims, path): Image.fromarray(np.concatenate(ims, 1)).save(path)
