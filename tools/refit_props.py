"""Bola carnosa de la definitiva (con tentaculos chicos de mas), tentaculo del cetro y bicho de la primera habilidad.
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
G = {'ball': [], 'bcau': []}; ref = None; EX = ['02', '03', '04', '05', '07', '08', '10', '11', '14', '15', '16', '17']; S = .8
for i in EX: p = at('tent_att_'+i); d = (p-C)/np.linalg.norm(p-C); L = 1.02*S; tent('bs_'+i, [p-d*.06, p+d*L*.42, p+d*L])
ni = {n: i for i, n in enumerate(bones)}
for _, m, P, N, U, j, W, F in parts(w):
    D = np.zeros((len(P), len(bones)))
    for c in range(4):
        for b in np.unique(j[:, c]):
            q = (j[:, c] == b) & (W[:, c] > 0); n = w.names[b]; t = 'inflated_center'
            if n.startswith('tentacle_'): _, l, k, _ = n.split('_'); t = f'bt_{l.lower()}_{0 if k in ("01", "02") else 1 if k in ("03", "04") else 2}'
            np.add.at(D, (np.nonzero(q)[0], ni[t]), W[q, c])
    G['ball' if m == 'bog_ball' else 'bcau'].append((C+P*RB, N, U, D, F))
    if m == 'bog_ball':   # copia el tentaculo A en los demas puntos de enganche
        am = D[:, [ni[f'bt_a_{k}'] for k in range(3)]].sum(1) > .5; f = F[am[F].all(1)]; vi = np.unique(f); rm = np.full(len(P), -1); rm[vi] = range(len(vi)); a0, a1 = B['tentacle_A_01_JNT'], B['tentacle_A_end_JNT']; fr = frame(a1-a0); lp = (P[vi]-a0)@fr; ln = N[vi]@fr; La = np.linalg.norm(a1-a0)
        for k, i in enumerate(EX):
            p = at('tent_att_'+i); d = (p-C)/np.linalg.norm(p-C); g = frame(d); r = k*1.1; Rz = np.array([[np.cos(r), -np.sin(r), 0], [np.sin(r), np.cos(r), 0], [0, 0, 1]]); u = np.clip(lp[:, 2]/La, 0, 1); bend = np.stack([.16*u**2*np.cos(k*2.), .16*u**2*np.sin(k*2.), 0*u], 1); V = p-d*.05+((lp*[1.15, 1.15, 1]*RB*S)@Rz.T+bend)@g.T; Dn = np.zeros((len(vi), len(bones))); t = np.clip((u-.12)/.36, 0, 1); hb = np.clip(1-u/.12, 0, 1); Dn[:, ni[f'bs_{i}_1']] = t; Dn[:, ni[f'bs_{i}_0']] = (1-t)*(1-hb); Dn[:, 0] = (1-t)*hb
            G['ball'].append((V, (ln@Rz.T)@g.T, U[vi], Dn, rm[f]))
        print('RES tentaculo copiado', len(f), 'tri')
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
np.savez(OUT, ball_bones=np.array(bones), tend_bones=np.array(tb), blob_bones=np.array(bb), pos_n=np.array(list(pos)), pos_v=np.array(list(pos.values())), par_n=np.array([par[k] for k in pos]), tip_n=np.array(list(tips)), tip_v=np.array(list(tips.values())), **out)
