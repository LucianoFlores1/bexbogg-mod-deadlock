"""Malla de Bex & Bogg con sus pesos originales sobre los huesos del juego; nivel lejano reducido.
blender -b --factory-startup --python refit_mesh.py -- <salida.npz>"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np; from meshout import emit; from bex_map import *; from glbmesh import parts
OUT = sys.argv[sys.argv.index('--')+1]; TAG = {'bex_head': 'head', 'bex_body': 'body', 'bex_hat_and_hair': 'hair', 'bex_body_lwr': 'lowr', 'bogg_cauldron': 'caul', 'bogg': 'bogg'}
names = sorted(set(MAP.values())); ni = {n: i for i, n in enumerate(names)}; out = {}; G = {}
for _, m, P, N, U, j, W, F in parts(src):
    if m not in TAG: continue
    P, N = mp(P), mp(N); D = np.zeros((len(P), len(names))); bog = m.startswith('bogg')
    for c in range(4):
        for b in np.unique(j[:, c]):
            q = (j[:, c] == b) & (W[:, c] > 0)
            if q.any(): t = target(src.names[b]); np.add.at(D, (np.nonzero(q)[0], ni[t]), W[q, c])
    if m == 'bogg':
        P0 = P.copy(); P = np.zeros_like(P0)
        for c in range(4):
            for b in np.unique(j[:, c]): q = (j[:, c] == b) & (W[:, c] > 0); f = DROOP.get(src.names[b], lambda v: v); P[q] += W[q, c, None]*f(P0[q])
        a = np.cross(P0[F[:, 1]]-P0[F[:, 0]], P0[F[:, 2]]-P0[F[:, 0]]); e = np.cross(P[F[:, 1]]-P[F[:, 0]], P[F[:, 2]]-P[F[:, 0]]); mv = np.linalg.norm(P-P0, axis=1) > 1e-3; n0, n1 = np.zeros_like(P), np.zeros_like(P)
        for k in range(3): np.add.at(n1, F[:, k], e)
        n1 /= np.maximum(np.linalg.norm(n1, axis=1, keepdims=True), 1e-9); sg = np.sign((np.cross(P0[F[:, 1]]-P0[F[:, 0]], P0[F[:, 2]]-P0[F[:, 0]])*N[F[:, 0]]).sum()); N[mv] = n1[mv]*sg
    V = (warpb if bog else warp)(P)
    for t in names:   # la falda acompana a la pierna de su lado
        k = next((v for a, v in LEGMIX.items() if t.startswith(a)), 0)
        if k and t[-2:] in ('_l', '_r'): w = D[:, ni[t]].copy(); D[:, ni[t]] = w*(1-k); D[:, ni['leg_upper_'+t[-1].upper()]] += w*k
    G.setdefault(TAG[m], []).append((V, N, U, D, F[:, ::-1]))
bpy.ops.wm.read_factory_settings(use_empty=True)
for tag, L in G.items():
    off = 0; A = [[] for _ in range(5)]
    for V, N, U, D, F in L:
        for a, x in zip(A, (V, N, U, D, F+off)): a.append(x)
        off += len(V)
    A = [np.vstack(a) for a in A]; emit(out, names, tag, *A, 1.); emit(out, names, tag, *A, .35)
np.savez(OUT, names=np.array(names), **out)
