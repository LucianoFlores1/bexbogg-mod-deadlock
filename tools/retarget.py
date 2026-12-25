"""Lleva las animaciones de Bex & Bogg (Dota 2) al esqueleto que usa Viscous, con las proporciones de Bex.
Donde Dota no tiene el movimiento (agachado, de costado, tirolesa) quedan las piernas o el cuerpo del juego, apoyados con IK."""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bex_map import *; import datamodel as dm
IN = 39.3701; ONE = np.array([0, 0, 0, 1.]); IDLE, CALM = 'bex_idle_aggressive', 'bex_idle'; G = A_+'/../clips_glb/'
LEG = ('pelvis', 'leg', 'ankle', 'ball'); FIX = {'leg_l_iktarget': 'leg_L_IKtarget', 'leg_r_iktarget': 'leg_R_IKtarget'}; CAN = {n.lower(): n for n in GB}; CAN.update({k.lower(): CAN.get(k.lower(), k) for k in FOLLOW}); FOL = {k.lower(): v for k, v in FOLLOW.items()}
WPN = set(BOG.values())|{'muzzle', 'muzzle_flash', 'muzzle_fx', 'lock_top'}; BO_ = {v: k for k, v in BOG.items()}
def ease(w): w = np.clip(w, 0, 1); return w*w*(3-2*w)
def rep(v, n): return np.repeat(np.asarray(v, float)[None], n, 0)
def mix(a, b, w):
    w = np.broadcast_to(np.asarray(w, float), (len(a['pel']),)); return {k: slerp(a[k], b[k], w) if a[k].shape[-1] == 4 else a[k]*(1-w[:, None])+b[k]*w[:, None] for k in a}
def pose(anim, t):
    """giros globales del cuerpo + Bogg en el marco de la mano: c_ caldero (giro global), h_ su lugar respecto de la mano, p_/q_ piezas respecto del caldero"""
    t = np.asarray(t, float); P, Q = src.fk(*src.sample(anim, t)); i = src.idx; n = len(t); de = lambda o: norm(qmul(Q[:, i[o]], qinv(SB[o][1]))); o = {b: qmul(de(b), GB[b][1]) for b in BODY if b in GB}
    dc = de('cauldron_2'); ic = qinv(dc); c0 = P[:, i['cauldron_2']]; o['c_q'] = dc; o['h_p'] = (c0-P[:, i[HAND]])*KB
    for b, t_ in BOG.items():
        if b != 'cauldron_2': o['q_'+t_] = norm(qmul(ic, de(b))); o['p_'+t_] = qrot(ic, (P[:, i[b]]-c0)*KB)
    o['q_lock_top'] = rep(ONE, n); o['p_lock_top'] = rep(np.array([0, 1., 0])*KB, n); dh = o['q_front_grip']; m = o['p_front_grip']+qrot(dh, rep((MOUTH-sb['bog_head'])*KB, n))
    for x in ('muzzle', 'muzzle_flash', 'muzzle_fx'): o['q_'+x] = rep(ONE, n); o['p_'+x] = m
    h = P[:, i['pelvis']].copy(); D = src.dur(anim)
    if D > .05:
        e = src.fk(*src.sample(anim, [0, D-1e-4]))[0][:, i['pelvis']]; v = (e[1]-e[0])*[1, 0, 1]
        if np.linalg.norm(v) > 1.5: h -= v*(t/D)[:, None]
    o['pel'] = (h-sb['pelvis'])*K*[.6, 1, .6]; return o
def ik(H, T_, kn, L1, L2):
    """rodilla: del lado que marca kn"""
    d = T_-H; r = np.linalg.norm(d, axis=1); rc = np.clip(r, abs(L1-L2)+1e-3, (L1+L2)*.9995); u = d/np.maximum(r, 1e-6)[:, None]; a = (L1**2-L2**2+rc**2)/(2*rc); hgt = np.sqrt(np.maximum(L1**2-a**2, 0)); w = kn-H; w = w-u*(w*u).sum(1, keepdims=True); w /= np.maximum(np.linalg.norm(w, axis=1, keepdims=True), 1e-6); return H+u*a[:, None]+w*hgt[:, None], H+u*rc[:, None]
def qbt(u, v):
    u = u/np.linalg.norm(u, axis=1, keepdims=True); v = v/np.linalg.norm(v, axis=1, keepdims=True); return norm(np.concatenate([np.cross(u, v), 1+(u*v).sum(1, keepdims=True)], 1))
RAT = (gb['leg_upper_L'][1]-gb['ankle_L'][1])/(vb['leg_upper_L'][1]-vb['ankle_L'][1]); DA = gb['ankle_L'][1]-vb['ankle_L'][1]
LOC = {}
for i_, n_ in enumerate(vis.names):
    if n_ in GB and i_ in vis.par and vis.names[vis.par[i_]] in GB: p_ = vis.names[vis.par[i_]]; LOC[n_] = qrot(qinv(GB[p_][1]), gb[n_]-gb[p_])
GRIP = np.radians(60)   # cuanto puede doblarse la muneca respecto del reposo
def run(clip, body, bogg=None, legs=False, dur=None, spine=.45):
    """body(ts): pose de Dota o None (cuerpo del juego); bogg(ts): de donde sale Bogg si el cuerpo es del juego; legs: cadera y piernas del juego"""
    c = Glb(clip); D = c.dur() if dur is None else dur; n = max(int(round(D*30))+1, 1); ts = np.linspace(0, D, n); T, R = c.sample(None, ts*(c.dur()/D if D else 0)); Pp, Q = c.fk(T, R); ci = {(x or '').lower(): i for i, x in enumerate(c.names)}; b = body(ts) if body else None; g = b if b is not None else bogg(ts); nl = b is None or legs
    PN, QN = Pp.copy(), Q.copy(); rm = ci['root_motion']; pl = ci['pelvis']; RM = Pp[:, rm]
    for i in c.order:
        nm = CAN.get((c.names[i] or '').lower()); p = c.par.get(i)
        if p is None or i == rm: continue
        lt = LOC.get(nm) if nm not in (None, 'pelvis') and nm not in WPN and (nm or '').lower() not in FOL else None
        PN[:, i] = PN[:, p]+qrot(QN[:, p], rep(lt, n) if lt is not None else T[:, i]); leg = (nm or '').startswith(LEG)
        if i == pl:
            if nl: h = Pp[:, i]-RM; PN[:, i] = RM+np.stack([h[:, 0], gb['ankle_L'][1]+(h[:, 1]-vb['ankle_L'][1])*RAT, h[:, 2]], 1)
            else: PN[:, i] = RM+gb['pelvis']+b['pel']; QN[:, i] = b['pelvis']
        elif b is not None and nm in b and not (legs and leg): QN[:, i] = slerp(QN[:, p], b[nm], spine) if legs and nm == 'spine_0' else b[nm]
        elif b is not None and nm in GB and not leg: QN[:, i] = qmul(QN[:, p], R[:, i])
        else: QN[:, i] = Q[:, i] if nm in GB else qmul(QN[:, p], R[:, i])
    if nl:   # pies donde los pone el juego
        for s in 'lr':
            a, k, f, bl = (ci[f'{x}_{s}'] for x in ('leg_upper', 'leg_lower', 'ankle', 'ball')); S = s.upper(); Lg = gb['ankle_L'][1]; tg = Pp[:, f]+[0, DA, 0]; L1, L2 = np.linalg.norm(gb['leg_lower_'+S]-gb['leg_upper_'+S]), np.linalg.norm(gb['ankle_'+S]-gb['leg_lower_'+S]); K_, A_n = ik(PN[:, a], tg, PN[:, a]+(Pp[:, k]-Pp[:, a]), L1, L2)
            QN[:, a] = qmul(qbt(PN[:, k]-PN[:, a], K_-PN[:, a]), QN[:, a]); PN[:, k] = K_; v2 = PN[:, k]+qrot(QN[:, k], rep(LOC['ankle_'+S], n)); QN[:, k] = qmul(qbt(v2-PN[:, k], A_n-K_), QN[:, k]); PN[:, f] = A_n; PN[:, bl] = PN[:, f]+qrot(QN[:, f], rep(LOC['ball_'+S], n))
    else:    # Dota: si un pie quedara bajo el piso, sube todo
        lo = np.min([PN[:, ci[j], 1]-m for j, m in (('ball_l', gb['ball_L'][1]-.005), ('ball_r', gb['ball_L'][1]-.005), ('ankle_l', .05), ('ankle_r', .05))], 0)-RM[:, 1]; dy = np.maximum(0, -lo)
        for i in c.order:
            j = i
            while j is not None and j != pl: j = c.par.get(j)
            if j is not None: PN[:, i, 1] += dy
    h = ci['hand_r']; w = ci['weapon_bone_r']
    if b is None:   # cuerpo del juego: el caldero cuelga derecho de la mano y Bogg mira hacia adelante, apenas hacia el pecho
        s3 = ci['spine_3']; f = qrot(qmul(QN[:, s3], qinv(GB['spine_3'][1])), rep([0, 0, 1.], n)); y = np.clip(np.arctan2(f[:, 0], f[:, 2])*.2, -.3, .3); dc = qmul(np.stack([y*0, np.sin(y), y*0, np.cos(y)], 1), g['c_q']); hp = qrot(dc, rep(-HANDLE*KB, n))
        # la mano agarra el asa como en reposo (la del juego sostenia otra arma y quedaba al reves: al mezclar clips la muneca daba media vuelta)
        fa = ci['arm_lower_r']; rl = norm(qmul(qinv(g['arm_lower_R']), g['hand_R'])); lc = norm(qmul(qinv(QN[:, fa]), qmul(qmul(dc, qinv(g['c_q'])), g['hand_R']))); an = 2*np.arccos(np.clip(np.abs((lc*rl).sum(1)), 0, 1)); QN[:, h] = qmul(QN[:, fa], slerp(rl, lc, np.minimum(1, GRIP/np.maximum(an, 1e-6))))
        for i in c.order:
            j = c.par.get(i); nm = CAN.get((c.names[i] or '').lower())
            while j is not None and j != h: j = c.par.get(j)
            if j is None or i == w or nm in WPN: continue
            q = c.par[i]; pn = CAN.get((c.names[q] or '').lower()); PN[:, i] = PN[:, q]+qrot(QN[:, q], rep(LOC[nm], n) if nm in LOC else T[:, i]); QN[:, i] = qmul(QN[:, q], norm(qmul(qinv(g[pn]), g[nm])) if nm in g and pn in g else R[:, i])
    else: dc, hp = g['c_q'], g['h_p']
    wp = PN[:, h]+hp; low = np.min([(wp+qrot(dc, rep([x*KB, 0, z*KB], n)))[:, 1] for x, z in ((.6, 0), (-.6, 0), (0, .6), (0, -.6))], 0)-RM[:, 1]
    if D < 3 or b is None: wp[:, 1] += np.maximum(0, .02-low)
    PN[:, w] = wp; QN[:, w] = qmul(dc, GB['weapon_bone_R'][1])
    for i, x in enumerate(c.names):
        nm = CAN.get((x or '').lower())
        if nm in WPN and nm != 'weapon_bone_R': PN[:, i] = wp+qrot(dc, g['p_'+nm])+(qrot(dc, rep([0, 0, .03], n)) if nm in ('muzzle_flash', 'muzzle_fx') else 0); QN[:, i] = qmul(qmul(dc, g['q_'+nm]), GB[nm][1]) if nm in GB else qmul(dc, WQ)
        elif (x or '').lower() in FOL and i != rm: a = ci[FOL[x.lower()].lower()]; PN[:, i] = PN[:, a]; QN[:, i] = qmul(qmul(QN[:, a], qinv(Q[:, a])), Q[:, i]) if 'leg' not in x.lower() else Q[:, i]
    TN, RN = T.copy(), R.copy()
    for i in c.order:
        p = c.par.get(i)
        if p is None: continue
        iq = qinv(QN[:, p]); TN[:, i] = qrot(iq, PN[:, i]-PN[:, p]); RN[:, i] = norm(qmul(iq, QN[:, i]))
    return c, ts, TN, RN, PN, QN
CY = np.array([-.5, -.5, -.5, .5])
def write_dmx(template, out, c, ts, TN, RN, check=False):
    d = dm.load(template); ch = {e.name.lower(): e for e in d.elements if e.type == 'DmeChannel'}; err = 0; miss = []
    for i, b in enumerate(c.names):
        if b in (None, 'root_motion') or i not in c.par: continue
        k = b.lower()
        if k+'_p' not in ch: miss.append(b); continue
        t, r = TN[:, i]*IN, RN[:, i]
        if c.names[c.par[i]] == 'root_motion': t, r = qrot(CY, t), qmul(CY, r)
        r = r.copy()
        for j in range(1, len(r)):
            if r[j]@r[j-1] < 0: r[j] *= -1
        if check: l = ch[k+'_p']['log']['layers'][0]['values']; err = max(err, np.abs(np.array(list(l[0]))-t[0]).max()); l = ch[k+'_o']['log']['layers'][0]['values']; err = max(err, 1-abs(np.array(list(l[0]))@r[0])); continue
        for suf, v, cls in (('_p', t, dm.Vector3), ('_o', r, dm.Quaternion)): l = ch[k+suf]['log']['layers'][0]; l['times'] = dm.make_array([dm.Time(x) for x in ts], dm.Time); l['values'] = dm.make_array([cls(x.tolist()) for x in v], cls)
    if check: return err, miss
    for e in d.elements:
        if e.type == 'DmeChannelsClip' and len(ts) > 2 and float(e.get('frameRate') or 0) < 29: e['frameRate'] = 30.   # la plantilla era una pose fija a 1 cuadro por segundo
    for e in d.elements:
        if e.type == 'DmeTimeFrame': e['duration'] = dm.Time(float(ts[-1]))
    d.write(out, 'binary', 9)
