import sys; from viz import *; from cast import *
def assemble(s, extra=0):
    V, T, C = [s.V], [s.T[~s.cut]], [np.c_[.62 - .25 * s.gore, .50 - .42 * s.gore, .42 - .36 * s.gore]]; n = len(s.V)
    for k, cl in (('teeth', (.62, .55, .38)), ('eyel', (.8, .8, .75)), ('eyer', (.8, .8, .75))): v, t = s.parts[k][:2]; V.append(v); T.append(t + n); C.append(np.ones((len(v), 3)) * cl); n += len(v)
    return np.concatenate(V), np.concatenate(T), np.concatenate(C)
if __name__ == '__main__':
    b = load(); rows = []
    for n in sys.argv[2:]: s = make(n, b); V, T, C = assemble(s); rows.append(np.concatenate([view(V, T, a, (440, 560), 1750, (0, -.02, 1.69), C) for a in (0, -40)] + [view(V, T, 0, (300, 560), 290, (0, 0, .92), C)], 1))
    k = 2; rows = [np.concatenate(rows[i:i + k], 1) for i in range(0, len(rows), k)]; Image.fromarray(np.concatenate(rows, 0)).save(sys.argv[1])
