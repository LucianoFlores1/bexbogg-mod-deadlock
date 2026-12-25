"""Bex & Bogg (espejados: Bogg en la derecha) -> esqueleto de Viscous. Los huesos se llevan a las proporciones de Bex, asi la malla no se deforma.
Bogg en su caldero ocupa el lugar del arma y es mas chico que en Dota para no tapar la mira."""
import os, re, numpy as np
from rig import *
A_ = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'glb'); K, KB = .5, .37   # metros por unidad de Dota: Bex y Bogg
def mname(n): return n if n is None else re.sub(r'_([LR])(?=_|$)', lambda m: '_'+('R' if m.group(1) == 'L' else 'L'), n)
mp = lambda p: np.asarray(p)*np.array([-1, 1, 1.])
mq = lambda q: np.asarray(q)*np.array([1, -1, -1, 1.])
class MGlb(Glb):
    """glb reflejado en X con los nombres izquierda/derecha cambiados"""
    def __init__(s, p):
        super().__init__(p); s.raw = list(s.names); s.names = [mname(n) for n in s.names]; s.idx = {}
        for i, x in enumerate(s.names): s.idx.setdefault(x, i)
    def bind(s): return {k: (mp(v[0]), mq(v[1])) for k, v in super().bind().items()}
    def sample(s, name, ts): T, R = super().sample(name, ts); return mp(T), mq(R)
src = MGlb(A_+'/bex_base.glb'); vis = Glb(A_+'/viscous.glb'); SB, VB = src.bind(), vis.bind(); VB = {k: v for k, v in VB.items() if k}
sb = {k: v[0] for k, v in SB.items()}; vb = {k: v[0] for k, v in VB.items()}
def mat(q): return np.stack([qrot(q, e) for e in np.eye(3)], 1)
def base(f, up): f = f/np.linalg.norm(f); x = np.cross(up, f); x /= np.linalg.norm(x); return np.stack([x, np.cross(f, x), f], 1)
def warp(p): return np.asarray(p, float)*K
HAND, HANDLE = 'hand_R', np.array([0, 1.806, -.02]); BO = warp(sb[HAND])-HANDLE*KB   # donde queda el caldero en el reposo: colgado de la mano
def warpb(p): return np.asarray(p, float)*KB+BO
# hueso de Bex -> hueso del juego. Los de Bogg usan las piezas moviles del arma: el esqueleto ya las trae y todas cuelgan de weapon_bone_R
BOG = {'cauldron_2': 'weapon_bone_R', 'cauldron_0': 'hose_end_connect', 'bog': 'hose_9_connect', 'bog_spine_0': 'barrel_upper', 'bog_spine_1': 'rack_slider', 'bog_neck_0': 'hose_8_connect', 'bog_head': 'front_grip', 'bog_jaw_0': 'lock_bottom'}
BODY = ['pelvis', 'spine_0', 'spine_1', 'spine_2', 'spine_3', 'neck_0', 'head']+[f'{b}_{s}' for s in 'LR' for b in ('clavicle', 'arm_upper', 'arm_lower', 'hand', 'leg_upper', 'leg_lower', 'ankle', 'ball')]+[f'finger_{f}_{i}_{s}' for s in 'LR' for f in ('thumb', 'index', 'middle', 'ring', 'pinky') for i in range(3)]
TURN = {}   # giro del hueso de reposo de Viscous al de Bex (brazos y piernas apuntan distinto)
for s in 'LR':
    c = lambda n: sb[n+'_'+s]; t = lambda n: vb[n+'_'+s]
    for a, b in (('arm_upper', 'arm_lower'), ('arm_lower', 'hand'), ('leg_upper', 'leg_lower'), ('leg_lower', 'ankle')): TURN[f'{a}_{s}'] = qbetween(t(b)-t(a), c(b)-c(a))
    H = base((c('finger_index_0')+c('finger_ring_0'))/2-c('hand'), c('finger_index_0')-c('finger_ring_0'))@base((t('finger_index_0')+t('finger_ring_0'))/2-t('hand'), t('finger_index_0')-t('finger_ring_0')).T; TURN[f'hand_{s}'] = m2q(H)
    for f in ('thumb', 'index', 'middle', 'ring', 'pinky'):
        for i in range(3):
            n = f'finger_{f}_{i}'; TURN[f'{n}_{s}'] = TURN[f'hand_{s}'] if i == 2 else qmul(qbetween(H@(t(f'finger_{f}_{i+1}')-t(n)), c(f'finger_{f}_{i+1}')-c(n)), TURN[f'hand_{s}'])
GB = {}    # reposo nuevo: hueso del juego -> (posicion, giro)
for n, (p, q) in VB.items():
    if n in BODY: GB[n] = (warp(sb[n]), norm(qmul(TURN[n], q)) if n in TURN else q)
for s in 'LR':
    for f in ('index', 'middle', 'ring', 'pinky'):
        n = f'finger_{f}_meta_{s}'
        if n in VB: GB[n] = (warp(sb[f'hand_{s}']*.7+sb[f'finger_{f}_0_{s}']*.3), norm(qmul(TURN[f'hand_{s}'], VB[n][1])))
WQ = VB['weapon_bone_R'][1]
for o, t in BOG.items(): GB[t] = (warpb(sb[o]), VB.get(t, VB['weapon_bone_R'])[1])
MOUTH = np.array([0, 1.70, .98])   # boca de Bogg: de ahi salen los disparos
_k = Glb(A_+'/../clips_glb/weapon_stand_idle.glb'); _P, _Q = _k.fk(*_k.sample(None, [0.])); MZ = {n: _Q[0, _k.idx[n]] for n in ('muzzle', 'muzzle_flash', 'muzzle_fx')}   # el arma apunta al frente en ese clip
for n, z in (('muzzle', 0), ('muzzle_flash', .03), ('muzzle_fx', .04)): GB[n] = (warpb(MOUTH)+[0, 0, z], MZ[n])
GB['lock_top'] = (warpb([0, 1.0, 0]), VB['lock_top'][1])
FOLLOW = {'arm_L_IKTARGET': 'hand_L', 'arm_R_IKTARGET': 'hand_R', 'leg_L_IKtarget': 'ankle_L', 'leg_R_IKtarget': 'ankle_R', 'weapon_bone_ik_target': 'hand_L', 'leg_L_IKTARGET': 'ankle_L', 'leg_R_IKTARGET': 'ankle_R', 'weapon_bone_IK_target': 'hand_L', 'weapon_bone_R_ik_target': 'hand_R', 'weaponHand_L': 'hand_L', 'weaponHand_R': 'hand_R'}
for n, (p, q) in VB.items():
    if n in GB: continue
    GB[n] = (GB[FOLLOW[n]][0]+(p-vb[FOLLOW[n]] if 'leg' in n else 0), q) if n in FOLLOW else (p, q)
gb = {k: v[0] for k, v in GB.items()}
# malla: hueso de Bex -> (hueso del juego, peso)... Los que no estan aca heredan del padre
MAP = {n: n for n in BODY}; MAP.update(BOG); NEW = {}; PAR = {}
def chain(ids, parent, bog=False):
    """huesos nuevos con fisica; ids: huesos de Bex de cada tramo"""
    for i, n in enumerate(ids): t = n.lower(); MAP[n] = t; NEW[t] = (warpb if bog else warp)(sb[n]); PAR[t] = parent if i == 0 else ids[i-1].lower()
for s in 'LR':
    for k in ('Outer', 'Inner'): chain([f'tentacle{k}_{i}_{s}' for i in (0, 2, 4)], 'barrel_upper', True)
    for k in ('sideSkirt', 'backSkirt', 'frontSkirt'): chain([f'{k}_{i}_{s}' for i in (1, 2)], 'pelvis')
    chain([f'frontFlap_{i}_{s}' for i in (1, 2)], 'spine_0')
chain(['backSkirt_1', 'backSkirt_2'], 'pelvis'); chain(['frontFlap_1', 'frontFlap_2'], 'pelvis'); chain(['hair_3', 'hair_4', 'hair_5', 'hair_6'], 'head'); chain(['brimStripB_0'], 'head')
SL = 'L'   # la manga larga queda en el brazo libre
for k in ('sleaveFront', 'sleaveBack'): chain([f'{k}_{i}_{SL}' for i in (1, 2)], f'arm_lower_{SL}')
_par = {src.names[c]: src.names[p] for c, p in src.par.items()}
def target(n):
    while n not in MAP: n = _par[n]
    return MAP[n]
ENDS = {}
for t in NEW:
    if t in PAR.values(): continue
    o = next(k for k, v in MAP.items() if v == t); e = re.sub(r'_\d(?=_[LR]$|$)', '_end', o); e = e if e in sb else 'hair_end' if o.startswith('hair') else o; ENDS[t] = (warpb if t.startswith('tentacle') else warp)(sb[e])
LEGMIX = {'frontskirt': .5, 'sideskirt': .3, 'frontflap': .25, 'backskirt': .2}   # cuanto acompana la falda a la pierna
# los tentaculos de Bogg descansan caidos, como en la espera de Dota (en su reposo estan estirados)
_p, _q = src.fk(*src.sample('bex_idle_aggressive', [0.])); _d = lambda n: (_p[0, src.idx[n]], norm(qmul(_q[0, src.idx[n]], qinv(SB[n][1])))); DROOP = {}; _b0, _bq = _d('bog_spine_0')
for n in src.names:
    if n and n.startswith('tentacle') and n in sb: p, q = _d(n); r = norm(qmul(qinv(_bq), q)); DROOP[n] = (lambda r, o, c: lambda v: c+qrot(r, np.asarray(v, float)-o))(r, sb[n], sb['bog_spine_0']+qrot(qinv(_bq), p-_b0))
for d_ in (NEW, ENDS):
    for t in d_:
        if t.startswith('tentacle'): o = next(n for n in DROOP if n.lower() == (t if d_ is NEW else re.sub(r'_\d_', '_end_', t))); d_[t] = warpb(DROOP[o](sb[o]))
def isbog(n): return n.startswith(('cauldron', 'bog', 'tentacle'))
