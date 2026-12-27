"""The valley: one continuous route from the truck on the mountain road to the radio mast. x east, y along the route, metres.
Everything else (buildings, props, enemies) asks this file for heights."""
import numpy as np
Y = [-140, 0, 165, 176, 236, 246, 310, 440, 452, 492, 506, 552, 560, 606, 640, 780]
def tab(v): return lambda y: np.interp(y, Y, v)
E = tab([-2, 0, 3.3, 3.3, 3.3, 3.3, 3.3, 5.0, 5.0, 5.0, 5.6, 17.6, 18, 18, 17, 9])          # level of the route
WL = tab([8, 8, 8, 64, 64, 46, 46, 46, 26, 26, 7, 8, 27, 27, 16, 10]); WR = tab([7, 7, 7, 8, 12, 46, 46, 46, 26, 26, 6, 8, 25, 25, 14, 10])
SL = tab([.8, .8, .8, .65, .6, .30, .30, .34, .3, .3, .75, .35, -.45, -.5, -.4, .2]); SR = tab([-.75, -.75, -.7, -.6, -.4, .18, .18, .2, .2, .2, -.55, -.55, -.62, -.62, -.5, -.4])
def cx(y):
    y = np.asarray(y, float); a = 9 * np.sin(y / 46.0) * np.clip((y + 20) / 60, 0, 1) * np.clip((176 - y) / 40, 0, 1); s = 4.2 * np.sin((y - 312) / 40.7) * np.clip((y - 312) / 12, 0, 1) * np.clip((442 - y) / 14, 0, 1); h = 11 * np.sin((y - 494) / 46 * 2 * np.pi * .75) * np.clip((y - 494) / 10, 0, 1) * np.clip((536 - y) / 12, 0, 1); return a + s + h
def dirv(y): d = (cx(np.asarray(y) + .5) - cx(np.asarray(y) - .5)); n = np.sqrt(1 + d * d); return d / n, 1 / n
def h2(i, j, s=0): n = (np.asarray(i, np.int64) * 374761393 + np.asarray(j, np.int64) * 668265263 + s * 1274126177) & 0xffffffff; n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff; return ((n ^ (n >> 16)) & 0xffff) / 65535.
def vn(x, y, s=0): i, j = np.floor(x), np.floor(y); f, g = x - i, y - j; f, g = f * f * (3 - 2 * f), g * g * (3 - 2 * g); i, j = i.astype(np.int64), j.astype(np.int64); return (h2(i, j, s) * (1 - f) + h2(i + 1, j, s) * f) * (1 - g) + (h2(i, j + 1, s) * (1 - f) + h2(i + 1, j + 1, s) * f) * g
def fbm(x, y, o=5, s=0): r = a = 0; g = 1.; x, y = np.asarray(x, float), np.asarray(y, float); return sum((vn(x * 2 ** k + k * 13.7, y * 2 ** k + k * 7.1, s + k) * .5 ** k for k in range(o))) / sum(.5 ** k for k in range(o))
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
RIVER_Y = 466.
def height(x, y):
    """terrain without roads"""
    x, y = np.asarray(x, float), np.asarray(y, float); c = cx(y); d = x - c; base = E(y); l, r = np.maximum(-d - WL(y), 0), np.maximum(d - WR(y), 0); n = fbm(x / 34, y / 34, 5, 3) - .5; n2 = fbm(x / 7, y / 7, 4, 9) - .5; amp = np.clip((l + r) / 14, 0, 1)
    z = base + SL(y) * l * (1 - .0045 * np.minimum(l, 90)) + SR(y) * np.minimum(r, 26) + n * 15 * amp * np.clip((l + r) / 45, .15, 1) + n2 * 2.4 * amp
    far = np.maximum(r - 62, 0); z = z + (far * .62 * (1 - .003 * np.minimum(far, 120)) + n * far * .22) * (SR(y) < 0) ; z = z + np.maximum(r - 26, 0) * (SR(y) > 0) * .22; z = z + (n2 * .22 + .02) * (1 - amp)
    rv = np.abs(y - RIVER_Y + 5 * np.sin(x / 26)); z = np.minimum(z, z * ss(11.5, 17, rv) + (-4.6 + n2) * (1 - ss(11.5, 17, rv))); return z
def flat(x, y):
    """areas that buildings and yards have levelled"""
    z = height(x, y); y = np.asarray(y, float); x = np.asarray(x, float); d = np.abs(x - cx(y)); w = np.where(y < 172, 5.6, np.where(y < 240, 6.5, np.where(y < 312, 5, np.where(y < 444, 7.0, 4.6)))); river = np.abs(y - RIVER_Y) < 17; k = 1 - ss(w, w + 2.2, d); z = z * (1 - k * ~river) + (E(y) - .16) * k * ~river
    for x0, y0, x1, y1, lv in PADS: q = np.maximum(np.maximum(x0 - x, x - x1), np.maximum(y0 - y, y - y1)); k = 1 - ss(0, 2.6, q); z = z * (1 - k) + (lv - .16) * k
    return z
PADS = [(-60, 174, -4, 238, 3.3), (-24, 240, 24, 312, 3.3), (-26, 556, 25, 608, 18)]
