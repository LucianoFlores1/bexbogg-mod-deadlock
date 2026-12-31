"""La bola de carne de Dota trae cuatro tentaculos fijos (bt_a..bt_d). Aca se sacan: se corta cada uno en su base y el hueco se cierra con la misma carne.
Los que se agarran al piso son aparte: los hace build_effects.py.
La bola es rigida, con un solo hueso: el juego la mueve sin animaciones, asi que un hueso con fisica propia queda clavado en el mundo
y estira la malla en un cono mientras la bola se va."""
import numpy as np
def sin_tentaculos(z, k):
    """malla `k` (ball / ball_lo) de props.npz sin los tentaculos; devuelve {'_P': ..., '_N': ..., ...}"""
    P, N, T, U, F, J, W = (z[k+x].copy() for x in ('_P', '_N', '_T', '_U', '_F', '_J', '_W')); B = z['ball_bones'].astype(str); C = np.array([0, 1.305, 0]); key = np.unique(np.round(P, 4), axis=0, return_inverse=True)[1].ravel(); drop = np.zeros(len(F), bool)
    for l in 'abcd':
        tb = np.array([b.startswith(f'bt_{l}_') for b in B]); w = (W*tb[J]).sum(1); wk = np.zeros(key.max()+1); np.maximum.at(wk, key, w); A = wk[key] > .02
        nA = A[F].sum(1); drop |= nA == 3; mix = (nA > 0) & (nA < 3); ring = np.unique(F[mix][~A[F[mix]]]); c = np.mean(np.unique(np.round(P[ring], 4), axis=0), 0); d = (c-C)/np.linalg.norm(c-C); R = np.linalg.norm(P[ring]-c, axis=1)
        P[A] = c+d*R.mean()*.18; N[A] = d; t = T[A][:, :3]; t = t-d*(t@d)[:, None]; T[A, :3] = t/np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-6); print(k, 'tentaculo', l, 'corte de radio', R.min().round(3), R.max().round(3), 'a', np.linalg.norm(c-C).round(2), 'del centro;', int((nA == 3).sum()), 'caras fuera,', int(mix.sum()), 'de tapa')
    J = np.where(np.array([b.startswith('bt_') for b in B])[J], int(np.nonzero(B == 'inflated_center')[0][0]), J); F = F[~drop]; vi = np.unique(F); rm = np.zeros(len(P), F.dtype); rm[vi] = np.arange(len(vi)); return {'_P': P[vi], '_N': N[vi], '_T': T[vi], '_U': U[vi], '_J': J[vi], '_W': W[vi], '_F': rm[F]}
def limpia(z):
    """copia de props.npz (dict) con las dos bolas ya sin tentaculos y todo pegado a inflated_center"""
    o = {a: z[a] for a in z.files}
    for k in ('ball', 'ball_lo'): o.update({k+a: v for a, v in sin_tentaculos(z, k).items()})
    for k in ('ball', 'ball_lo', 'bcau', 'bcau_lo'): n = len(o[k+'_P']); o[k+'_J'] = np.zeros((n, 4), int); o[k+'_W'] = np.tile([1., 0, 0, 0], (n, 1))
    o['ball_bones'] = np.array(['inflated_center']); o.update({k: z[k][:0] for k in ('pos_n', 'pos_v', 'par_n', 'tip_n', 'tip_v')}); return o
