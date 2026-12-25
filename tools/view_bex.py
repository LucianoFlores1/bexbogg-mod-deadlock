"""Hoja con la malla ya convertida. blender -b --factory-startup --python view_bex.py -- salida.png clip:u ...  (u = 0..1; CAM, D, Y, HT, TAG=_lo)"""
import sys, os, glob; H_ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H_); import numpy as np
from build_clips import *; from view import grid
a = sys.argv[sys.argv.index('--')+1:]; E = os.environ; z = np.load(H_+'/../assets/refit.npz'); nm = z['names'].tolist(); PNG = {'head': 'bex_head', 'body': 'bex_body', 'hair': 'bex_hat_and_hair', 'lowr': 'bex_body_lwr', 'caul': 'cauldron', 'bogg': 'bogg'}; T = {k: next(f for f in glob.glob(H_+'/../assets/png/**/*.png', recursive=True) if os.path.basename(f).startswith(v+'_color')) for k, v in PNG.items()}; tag = E.get('TAG', '')
def posed(k, u):
    c, ts, TN, RN, PN, QN = convert(k); f = int(round(u*(len(ts)-1))); ci = {(x or '').lower(): i for i, x in enumerate(c.names)}; rm = PN[f, ci['root_motion']]*[1, 0, 1]; M = {}
    def get(n):
        if n in M: return M[n]
        if n in NEW: P, Q = get(PAR[n]); r = (P+qrot(Q, NEW[n]-gb.get(PAR[n], NEW.get(PAR[n]))), Q)   # huesos con fisica: siguen al padre
        else: i = ci[n.lower()]; r = (PN[f, i], qmul(QN[f, i], qinv(GB[n][1])))
        M[n] = r; return r
    o = []
    for g in PNG:
        P, W, Jt = (z[g+tag+x] for x in ('_P', '_W', '_J')); V = np.zeros_like(P)
        for j in np.unique(Jt):
            p, q = get(nm[j]); o0 = NEW[nm[j]] if nm[j] in NEW else gb[nm[j]]; w = (W*(Jt == j)).sum(1); m = w > 1e-4; V[m] += w[m, None]*(p+qrot(q, P[m]-o0))
        U = z[g+tag+'_U'].copy(); o.append((V-rm, z[g+tag+'_N'], U, z[g+tag+'_F'], T[g]))
    return o
if __name__ == '__main__': grid(a[0], [posed(*(lambda k, u: (k, float(u)))(*q.rsplit(':', 1))) for q in a[1:]], E.get('CAM', 'tresd'), float(E.get('D', 3.6)), float(E.get('Y', 1.1)), float(E.get('HT', 1.6)), cols=int(E.get('COLS', 6)), W=int(E.get('W', 270)), H=int(E.get('H', 300)))
