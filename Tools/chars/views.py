"""Depth and edge images of a character from fixed orthographic cameras, laid side by side on one canvas."""
from viz import *
import cv2
HEAD = [dict(yaw=0), dict(yaw=62), dict(yaw=-62)]
def canvas(V, T, cams, cell, scale, c, near=None):
    """returns (depth 0..255 near bright, hed-like lines, per-view fragments)"""
    N = normals(V, T); D, E, F = [], [], []
    for cam in cams:
        P, d = project(V, cam['yaw'], cell, scale, np.array(c)); tri, b, z = zbuffer(P[T], d[T], cell); m = tri >= 0; q = np.maximum(tri, 0); nn = np.einsum('hwk,hwkd->hwd', b, N[T][q]); lo, hi = z[m].min(), np.percentile(z[m], 99.5); g = np.where(m, 1 - (np.where(m, z, hi) - lo) / (hi - lo), 0); D.append(np.where(m, 60 + 195 * np.clip(g, 0, 1), 0)); zz = np.where(m, z, hi + .1)
        F.append(dict(tri=tri, bar=b, z=z, yaw=cam['yaw'])); e = np.zeros(cell[::-1])
        for ax in (0, 1): e += np.clip(np.abs(np.diff(zz, axis=ax, append=np.take(zz, [-1], ax))) / .006 - .3, 0, 1); e += np.clip(np.linalg.norm(np.diff(nn, axis=ax, append=np.take(nn, [-1], ax)), axis=2) * 3 - .25, 0, 1) * m
        E.append(cv2.GaussianBlur((np.clip(e, 0, 1) * 255).astype('f4'), (0, 0), .8))
    return np.concatenate(D, 1).astype('u1'), np.clip(np.concatenate(E, 1), 0, 255).astype('u1'), F
