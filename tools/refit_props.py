"""Bola carnosa de la definitiva con las bocas abiertas y su tentaculo fino suelto, tentaculo del cetro y bicho de la primera habilidad.
blender -b --factory-startup --python refit_props.py -- <salida.npz>"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np; from meshout import emit; from glbmesh import *
OUT = sys.argv[sys.argv.index('--')+1]; A_ = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'glb'); out = {}; bpy.ops.wm.read_factory_settings(use_empty=True)
def frame(d): d = d/np.linalg.norm(d); u = np.array([0, 1., 0]) if abs(d[1]) < .9 else np.array([1., 0, 0]); x = np.cross(u, d); x /= np.linalg.norm(x); return np.stack([x, np.cross(d, x), d], 1)
# ---- bola: radio 1.4 m, centro donde estaba la de Viscous
RB, C = .535, np.array([0, 1.305, 0]); w = Glb(A_+'/bex_ultimate.glb'); B = {k: v[0] for k, v in w.bind().items()}; bones = ['inflated_center']; pos = {}; par = {}; tips = {}
def tent(tag, pts, parent='inflated_center'):
    for i, p in enumerate(pts[:-1]): n = f'{tag}_{i}'; bones.append(n); pos[n] = p; par[n] = parent if i == 0 else f'{tag}_{i-1}'
    tips[f'{tag}_{len(pts)-2}'] = pts[-1]
at = lambda n: C+B[n]*RB
for c in 'ABCD': tent('bt_'+c.lower(), [at(f'tentacle_{c}_{i}_JNT') for i in ('01', '03', '05', 'end')])
SH = '@blob_monster_idle_shriek'; TS = 2.; PF = w.fk(*w.sample(SH, [TS]))[0][0]; ap = lambda n: C+PF[w.idx[n]]*RB   # pose con las bocas abiertas
for c in 'ABCD':
    ax = ap(f'head_{c}_end')-ap(f'head_{c}_0')
    for s_ in 'LR': n = f'bj_{c.lower()}_{s_.lower()}'; bones.append(n); pos[n] = ap(f'head_{c}_jaw_0_{s_}'); par[n] = 'inflated_center'; tips[n] = pos[n]+ax*.6
G = {'ball': [], 'bcau': []}; ni = {n: i for i, n in enumerate(bones)}; NT = 12; thin = [f'th_{i}' for i in range(NT)]
for _, m, P, N, U, j, W, F in parts(w):
    D = np.zeros((len(P), len(bones))); wt = np.zeros(len(P))
    for c in range(4):
        for b in np.unique(j[:, c]):
            q = (j[:, c] == b) & (W[:, c] > 0); n = w.names[b]; t = 'inflated_center'
            if n.startswith('tentacle_'): _, l, k, _ = n.split('_'); t = f'bt_{l.lower()}_{0 if k in ("01", "02") else 1 if k in ("03", "04") else 2}'; wt[q] += W[q, c]
            elif '_jaw_' in n: t = f'bj_{n[5].lower()}_{n[-1].lower()}'
            np.add.at(D, (np.nonzero(q)[0], ni[t]), W[q, c])
    Vp = skin(w, P, j, W, SH, TS); V = Vp*(1-wt[:, None])+P*wt[:, None]; fn = lambda X: np.cross(X[F[:, 1]]-X[F[:, 0]], X[F[:, 2]]-X[F[:, 0]]); key = np.unique(np.round(P, 4), axis=0, return_inverse=True)[1].ravel()
    def vn(X): n_ = np.zeros((key.max()+1, 3)); [np.add.at(n_, key[F[:, i]], fn(X)) for i in range(3)]; n_ = n_[key]; return n_/np.maximum(np.linalg.norm(n_, axis=1, keepdims=True), 1e-9)
    n0, n1 = vn(P), vn(V); sg = np.sign((n0*N).sum()); N1 = N+sg*(n1-n0); N1 /= np.maximum(np.linalg.norm(N1, axis=1, keepdims=True), 1e-9); G['ball' if m == 'bog_ball' else 'bcau'].append((C+V*RB, N1, U, D, F))
    if m == 'bog_ball':   # tentaculo fino: largo 1, parado en Y
        am = D[:, [ni[f'bt_a_{k}'] for k in range(3)]].sum(1) > .5; f = F[am[F].all(1)]; vi = np.unique(f); rm = np.full(len(P), -1); rm[vi] = range(len(vi)); a0, a1 = B['tentacle_A_01_JNT'], B['tentacle_A_end_JNT']; La = np.linalg.norm(a1-a0); fr = frame(a1-a0); R_ = np.stack([fr[:, 0], fr[:, 2], np.cross(fr[:, 0], fr[:, 2])], 1); lp = (P[vi]-a0)@R_/La; lp[:, 1] -= lp[:, 1].min(); lp /= lp[:, 1].max()
        ctr = np.stack([np.interp(lp[:, 1], np.linspace(0, 1, 24), [lp[np.abs(lp[:, 1]-x) < .06][:, k].mean() for x in np.linspace(0, 1, 24)]) for k in (0, 2)], 1); lp[:, [0, 2]] -= ctr   # derecho
        u = lp[:, 1]*NT; i0 = np.clip(u.astype(int), 0, NT-1); i1 = np.minimum(i0+1, NT-1); fu = np.clip(u-i0, 0, 1); Dt = np.zeros((len(vi), NT)); np.add.at(Dt, (range(len(vi)), i0), 1-fu); np.add.at(Dt, (range(len(vi)), i1), fu); emit(out, thin, 'thin', lp, N[vi]@R_, U[vi], Dt, rm[f], 1.); print('RES tentaculo fino', len(f), 'tri, radio', np.hypot(lp[:, 0], lp[:, 2]).max().round(3))
for tag, L in G.items():
    o = 0; A = [[] for _ in range(5)]
    for V, N, U, D, F in L:
        for a, x in zip(A, (V, N, U, D, F+o)): a.append(x)
        o += len(V)
    A = [np.vstack(a) for a in A]
    for r in (1., .35): emit(out, bones, tag, *A, r)
# ---- tentaculo del cetro: largo real 6.4 m
KT = .5; w = Glb(A_+'/bex_tentacle.glb'); tb = [n for n in w.names if n and n.startswith('Tentacle') and 'end' not in n]
def simple(w, tag, K, names, r=1.):
    A = [[] for _ in range(5)]; o = 0; ix = {n: i for i, n in enumerate(names)}
    for _, m, P, N, U, j, W, F in parts(w):
        D = np.zeros((len(P), len(names)))
        for c in range(4):
            for b in np.unique(j[:, c]): q = (j[:, c] == b) & (W[:, c] > 0); np.add.at(D, (np.nonzero(q)[0], ix.get(w.names[b], 0)), W[q, c])
        for a, x in zip(A, (P*K, N, U, D, F+o)): a.append(x)
        o += len(P)
    emit(out, names, tag, *[np.vstack(a) for a in A], r)
simple(w, 'tend', KT, tb); simple(w, 'tend', KT, tb, .34); w = Glb(A_+'/bloblet_01.glb'); bb = [n for n in w.names if n and n in w.bind()]; simple(w, 'blob', .30, bb)
np.savez(OUT, ball_bones=np.array(bones), thin_bones=np.array(thin), tend_bones=np.array(tb), blob_bones=np.array(bb), pos_n=np.array(list(pos)), pos_v=np.array(list(pos.values())), par_n=np.array([par[k] for k in pos]), tip_n=np.array(list(tips)), tip_v=np.array(list(tips.values())), **out)
