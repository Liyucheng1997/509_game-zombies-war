import pickle; from preview import *; import sys; import wear, dress
sys.modules['__main__'].Garment = wear.Garment
PAL = dict(Pants=(.12, .13, .17), Shirt=(.55, .6, .66), Vest=(.7, .7, .68), Jacket=(.2, .28, .38), Coat=(.75, .78, .8), Hoodie=(.45, .14, .14), Shoe=(.06, .05, .05))
def dressed(n):
    s, gs = pickle.load(open(f'{ROOT}/Art/chars/{n}.pkl', 'rb')); from wear import packuv; packuv(gs); V, T, C = assemble(s); V, T, C = [V], [T], [C]; k = len(V[0])
    for g in gs: V.append(g.v); T.append(g.t + k); C.append(np.ones((len(g.v), 3)) * PAL[g.slot]); k += len(g.v)
    return s, gs, np.concatenate(V), np.concatenate(T), np.concatenate(C)
if __name__ == '__main__':
    R = []
    for n in sys.argv[2:]: s, gs, V, T, C = dressed(n); R.append(np.concatenate([view(V, T, a, (520, 900), 460, (0, 0, .92), C) for a in (0, 40, 180)] + [view(V, T, 0, (520, 900), 1200, (0, 0, 1.45), C)], 1))
    Image.fromarray(np.concatenate(R, 0)).save(sys.argv[1])
