import sys; from views import *; from preview import assemble; from cast import *
b = load()
for n in sys.argv[1:]:
    s = make(n, b); V, T, C = assemble(s); D, E, F = canvas(V, T, HEAD, (768, 1024), 3050, (0, -.015, 1.700)); os.makedirs(ROOT + '/Art/paint', exist_ok=True); Image.fromarray(np.stack([D] * 3, -1)).save(f'{ROOT}/Art/paint/{n}_head_depth.png'); Image.fromarray(np.stack([E] * 3, -1)).save(f'{ROOT}/Art/paint/{n}_head_edge.png'); print(n)
