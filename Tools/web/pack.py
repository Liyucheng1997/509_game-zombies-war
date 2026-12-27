"""Collects everything the browser needs into dist/a/*.js. python pack.py [tiles] [ui] [chars] [world] [audio]"""
import sys, os, base64, json, glob, numpy as np, cv2
from PIL import Image
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); W = R + '/Art/web/'; T = R + '/Art/tex/'; A = R + '/public/a/'; os.makedirs(A, exist_ok=True); os.makedirs(W + 'tiles', exist_ok=True)
sys.path.insert(0, R + '/Tools/world')
def pack(name, files):
    s = '__PK(' + json.dumps(name) + ',{' + ','.join(json.dumps(k) + ':"' + base64.b64encode(open(p, 'rb').read()).decode() + '"' for k, p in files.items()) + '});'; open(A + name + '.js', 'w').write(s); print('%-10s %3d files %6.1f MB' % (name, len(files), len(s) / 1e6), flush=True)
def rd(p, s): im = Image.open(p); im = im.convert('RGBA' if im.mode == 'RGBA' else 'RGB').resize(s if isinstance(s, tuple) else (s, s), Image.LANCZOS); return np.asarray(im).astype('f4') / 255
def wp(a, p, q=86): Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype('u1')).save(p, 'WEBP', quality=q, method=5, exact=True)
SRC = dict(Print0=0, WoodOld='WoodFloor', MetalRust='Rust', Wood='Wood', Tarp='Fabric'); EXTRA = ['Asphalt', 'Yard', 'Mud', 'Litter', 'Moss', 'Rock']
def layers():
    from gen_world_names import LAYERS; return LAYERS + EXTRA
def tiles():
    import re; g = open(R + '/Tools/world/gen_world.py', encoding='utf8').read(); LAY = eval(re.search(r"^LAYERS = (\[.*?\])", g, re.M)[1]) + EXTRA; S_ = eval(re.search(r"SIGN_ORDER = (\[.*?\])", g)[1]); P_ = eval(re.search(r"POST_ORDER = (\[.*?\])", g)[1]); f = {}; Z = 1024
    for i, n in enumerate(LAY):
        d, m = W + f'tiles/{i:02d}_D.webp', W + f'tiles/{i:02d}_N.webp'
        if n.startswith('Print'):
            k = int(n[5:]); a = np.full((Z, Z, 4), .5, 'f4'); a[..., 3] = .62; nr = np.zeros((Z, Z, 3), 'f4') + [.5, .5, 1]
            for q in range(4):
                nm = S_[k * 4 + q] if k < 4 and k * 4 + q < len(S_) else P_[(k - 4) * 4 + q] if k >= 4 and (k - 4) * 4 + q < len(P_) else None; p = T + f'T_{nm}_S.png'
                if nm and os.path.exists(p):
                    if k < 4: a[q * 256:q * 256 + 256, :, :3] = rd(p, (1024, 256))[..., :3]
                    else: y, x = (q // 2) * 512, (q % 2) * 512; a[y:y + 512, x:x + 512, :3] = rd(p, 512)[..., :3]
        else:
            s = SRC.get(n, n); p = T + f'T_{s}_'; 
            if not os.path.exists(p + 'D.png'): print('tile missing', s); a = np.full((Z, Z, 4), .4, 'f4'); nr = np.zeros((Z, Z, 3), 'f4') + [.5, .5, 1]
            else: M_ = rd(p + 'M.png', Z); a = np.dstack([rd(p + 'D.png', Z)[..., :3], M_[..., 1]]); nr = np.dstack([rd(p + 'N.png', Z)[..., :2], M_[..., 0]])
        wp(a, d, 84); wp(nr, m, 86); f[f't{i:02d}D'] = d; f[f't{i:02d}N'] = m
    json.dump(dict(n=len(LAY), names=LAY), open(W + 'tiles.json', 'w')); f['tiles.json'] = W + 'tiles.json'; ks = list(f); h = len(ks) // 2; pack('tiles1', {k: f[k] for k in ks[:h]}); pack('tiles2', {k: f[k] for k in ks[h:]})
    # decal atlas 4x4, plants
    K = ['blood0', 'blood1', 'blood2', 'blood3', 'blood4', 'blood5', 'crack', 'dirt', 'leaves', 'scorch', 'hole', 'holem', 'slogan', 'wblood', 'note', 'soft']; at = np.zeros((2048, 2048, 4), 'f4')
    for i, k in enumerate(K):
        s = {'wblood': 'blood'}.get(k, k); p = T + f'T_{s}_A.png'; y, x = i // 4 * 512, i % 4 * 512
        if k == 'soft': yy, xx = np.mgrid[0:512, 0:512] / 255.5 - 1; b = np.dstack([np.ones((512, 512, 3)), np.clip(1 - np.hypot(xx, yy), 0, 1) ** 2])
        elif os.path.exists(p): b = rd(p, 496); b = np.pad(b, ((8, 8), (8, 8), (0, 0))); b[..., 3] *= .5 if k == 'dirt' else 1
        else: print('decal missing', k); continue
        at[y:y + 512, x:x + 512] = b
    wp(at, W + 'decals.webp', 86); g = {'decals': W + 'decals.webp'}; json.dump(K, open(W + 'decals.json', 'w')); g['decals.json'] = W + 'decals.json'
    from PIL import ImageFilter
    for n in ('broad', 'fir', 'fern', 'grass', 'bush'):
        p = R + f'/Art/paint/env/f_{n}.png'
        if not os.path.exists(p): print('plant missing', n); continue
        a = np.asarray(Image.open(p).convert('RGB').resize((1024, 1024), Image.LANCZOS)).astype('f4') / 255; w = a.min(2); sat = a.max(2) - w; al = np.clip((.90 - w) * 5 + sat * 3 - .15, 0, 1); al = np.where(al > .5, np.clip(al * 1.2, 0, 1), al); m = (al > .9).astype('f4'); c = a * m[..., None]; k = m.copy(); lv = c
        for _ in range(7): b1 = cv2.GaussianBlur(lv, (0, 0), 6); b2 = cv2.GaussianBlur(k, (0, 0), 6); fill = b1 / np.maximum(b2, 1e-3)[..., None]; lv = np.where(m[..., None] > 0, a, fill); k = np.clip(b2 * 8, 0, 1); k = np.maximum(k, m)
        wp(np.dstack([lv, al]), W + f'pl_{n}.webp', 84); g['pl_' + n] = W + f'pl_{n}.webp'
    p = R + '/Art/paint/env/f_bark.png'; (os.path.exists(p)) and (Image.open(p).convert('RGB').resize((512, 512)).save(W + 'pl_bark.webp', 'WEBP', quality=84), g.__setitem__('pl_bark', W + 'pl_bark.webp')); wp(rd(T + 'T_hair_A.png', 512), W + 'hair.webp', 88); g['hair'] = W + 'hair.webp'; pack('plants', g)
def world(): pack('world', {'world.json': W + 'world.json', 'world.bin': W + 'world.bin', 'lines.json': R + '/data/lines.json'})
def chars():
    import collections; all_ = [os.path.basename(p)[:-5] for p in glob.glob(W + '*.json') if os.path.exists(p[:-5] + '.bin') and 'world' not in p]
    for i, g in enumerate((('Clerk', 'Worker'), ('Auntie', 'Nurse'), ('Bare', 'Father'), ('Butcher', 'Girl'), ('Xiaoman', 'Soldier', 'Hero'))):
        f = {}
        for n in g:
            if n not in all_: print('no', n); continue
            for p in [n + '.json', n + '.bin'] + [os.path.basename(x) for x in glob.glob(W + n + '_*.webp')]: f[p.replace('.webp', '')] = W + p
        if f: pack(f'chars{i}', f)
def ui():
    f = {}
    for p in glob.glob(R + '/Art/ui/*.png'): n = os.path.basename(p)[:-4]; Image.open(p).convert('RGB').save(W + 'ui_' + n + '.webp', 'WEBP', quality=84, method=5); f['ui_' + n] = W + 'ui_' + n + '.webp'
    pack('ui', f)
def audio():
    fs = sorted(glob.glob(R + '/Art/audio/*.mp3')); f = {os.path.basename(p)[:-4]: p for p in fs}; v = {k: p for k, p in f.items() if k.startswith('VO_')}; m = {k: p for k, p in f.items() if k.startswith('Mus')}; s = {k: p for k, p in f.items() if k not in v and k not in m}; pack('sfx', s); pack('voice', v); pack('music', m)
if __name__ == '__main__': [globals()[k]() for k in (sys.argv[1:] or ['tiles', 'ui', 'chars', 'world', 'audio'])]
