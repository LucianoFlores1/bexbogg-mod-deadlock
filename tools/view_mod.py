"""Prueba de punta a punta: modelo compilado (glb exportado) con clips compilados (glb exportados).
blender -b --factory-startup --python view_mod.py -- salida.png modelo.glb carpeta_clips clip:u|- ...  (MESH=body,gun ; CAM, D, Y, HT, COLS)"""
import sys, os, glob; H_ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H_); import numpy as np
from glbmesh import *; from view import grid
a = sys.argv[sys.argv.index('--')+1:]; E = os.environ; w = Glb(a[1]); MS = E.get('MESH', 'body,gun').split(','); TX = {'bcau': 'caul'}
pr = [p for p in parts(w) if p[0].split('.')[-1] in MS]; B = w.bind(); up = {w.names[c]: w.names[p] for c, p in w.par.items()}
def tex(m): k = m.replace('bx_', '').strip('_'); return H_+f'/../assets/tex/{k}_c.png' if os.path.exists(H_+f'/../assets/tex/{k}_c.png') else (.5, .5, .5)
def pose(q):
    if q == '-': return [(P, N, U, F, tex(m)) for _, m, P, N, U, j, W, F in pr]
    c, u = q.rsplit(':', 1); k = Glb(f'{a[2]}/{c}.glb'); an = k.g['animations'][0]['name']; PP, QQ = k.fk(*k.sample(an, [k.dur(an)*float(u)])); M = {}; r0 = PP[0, k.idx['root_motion']]*[1, 0, 1]; ix = {n.lower(): i for n, i in k.idx.items()}   # el motor no distingue mayusculas
    def get(n):
        if n in M: return M[n]
        if n.lower() in ix: r = (PP[0, ix[n.lower()]]-r0, qmul(QQ[0, ix[n.lower()]], qinv(B[n][1])))
        elif up.get(n) in B: p, q_ = get(up[n]); r = (p+qrot(q_, B[n][0]-B[up[n]][0]), q_)
        else: r = (B[n][0], np.array([0, 0, 0, 1.]))
        M[n] = r; return r
    o = []
    for _, m, P, N, U, j, W, F in pr:
        V = np.zeros_like(P)
        for i in range(4):
            for b in np.unique(j[:, i]):
                s = (j[:, i] == b) & (W[:, i] > 0)
                if s.any(): p, q_ = get(w.names[b]); V[s] += W[s, i, None]*(p+qrot(q_, P[s]-B[w.names[b]][0]))
        o.append((V, N, U, F, tex(m)))
    return o
grid(a[0], [pose(q) for q in a[3:]], E.get('CAM', 'tresd'), float(E.get('D', 3.6)), float(E.get('Y', 1.1)), float(E.get('HT', 2.4)), cols=int(E.get('COLS', 6)))
