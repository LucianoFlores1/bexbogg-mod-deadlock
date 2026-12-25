"""Escribe las mallas de Bex, Bogg y la bola, y viscous.vmdl con el esqueleto en las proporciones de Bex; compila.
build_model.py <F:/wr-toolchain>"""
import sys, os, re, subprocess, shutil, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); from bex_map import *; import dmxgen as dg
tool = sys.argv[1]; A = HERE+'/../assets'; REL = 'models/heroes_staging/viscous'; SRC = f'{A}/src_dl/{REL}'; AD = f'{tool}/content/dota_addons/bx_deadlock_build/{REL}'; z = np.load(A+'/refit.npz'); zp = np.load(A+'/props.npz'); names = z['names'].tolist(); IN = dg.IN
v = open(SRC+'/viscous.vmdl', encoding='utf8').read(); mt = lambda k: (lambda s: s+'_'*(52-len(s)))(REL+'/materials/bx_'+k)
def block(v, i):   # limites { ... } del bloque que contiene la posicion i
    a = v.rindex('{', 0, i); n = 0; k = a
    while True:
        n += (v[k] == '{')-(v[k] == '}'); k += 1
        if n == 0: return a, k
def cut(v, marker, keep=False):
    a, k = block(v, v.index(marker)); return v[:a]+v[k:].lstrip(',') if v[k] == ',' else v[:a]+v[k:]
# ---- jerarquia: la del juego mas los huesos nuevos
sk = v[v.index('_class = "Skeleton"'):v.index('_class = "PhysicsShapeList"')]; par = {}; st = []; order = []; old = {}
for m in re.finditer(r'name = "([^"]+)"\s+origin = \[([^\]]+)\]\s+angles = \[([^\]]+)\]|([{}])', sk):
    if m.group(4) == '{': st.append(None)
    elif m.group(4) == '}': st and st.pop()
    else: n = m.group(1); par[n] = next((x for x in reversed(st[:-1]) if x), None); st[-1] = n; order.append(n); old[n] = np.array([float(x) for x in m.group(2).split(',')])
bones = {n: (par[n], *GB[n]) for n in order}
for n in ('hose_8_connect', 'hose_9_connect'):
    if n not in bones: bones[n] = ('weapon_bone_R', *GB[n])
P = dict(NEW); PA = dict(PAR); TI = dict(ENDS); d_ = lambda a, b: dict(zip(zp[a].tolist(), zp[b])); P.update(d_('pos_n', 'pos_v')); PA.update({k: str(x) for k, x in d_('pos_n', 'par_n').items()}); TI.update(d_('tip_n', 'tip_v')); CH = {p: c for c, p in PA.items() if p in P}; LEN = {}
def add(n):
    if n in bones: return
    if PA[n] not in bones: add(PA[n])
    e = P[CH[n]] if n in CH else TI.get(n, P[n]); f = e-P[n]; L = np.linalg.norm(f)
    if L < .01: f = P[n]-GB[PA[n]][0] if PA[n] in GB else P[n]-P[PA[n]]; L = .12
    f = f/np.linalg.norm(f); u = np.array([1., 0, 0]) if abs(f[0]) < .9 else np.array([0, 0, 1.]); s = np.cross(u, f); s /= np.linalg.norm(s); bones[n] = (PA[n], P[n], norm(m2q(np.stack([f, s, np.cross(f, s)], 1)))); LEN[n] = L*IN
for n in P: add(n)
LO = dg.locals_(bones)
def ang(q): m = mat(q); return np.degrees([np.arcsin(np.clip(-m[2, 0], -1, 1)), np.arctan2(m[1, 0], m[0, 0]), np.arctan2(m[2, 1], m[2, 2])])
def tree(p): return '\n'.join('{ _class = "Bone" name = "%s" origin = [ %f, %f, %f ] angles = [ %f, %f, %f ] do_not_discard = true %s },' % (n, *LO[n][0], *ang(LO[n][1]), 'children = [\n'+tree(n)+'\n]' if any(b[0] == n for b in bones.values()) else '') for n in bones if bones[n][0] == p)
# ---- mallas
os.makedirs(AD, exist_ok=True)
for x in os.listdir(SRC):
    if x.endswith('.dmx') and not os.path.exists(AD+'/'+x): shutil.copy(SRC+'/'+x, AD+'/'+x)
def pt(k, lo='', npz=z, nm=names, m=None): return (mt(m or k), *(npz[k+lo+x] for x in ('_P', '_N', '_T', '_U')), nm, npz[k+lo+'_J'], npz[k+lo+'_W'], npz[k+lo+'_F'])
bb = zp['ball_bones'].tolist(); FILES = dict(re.findall(r'name = "(\w+)"\s+filename = "models/heroes_staging/viscous/(\w+\.dmx)"', v[:v.index('"BodyGroupList"')])); print(FILES)
for i, lo in enumerate(('', '', '_lo')):
    s = f'_lod{i}' if i else ''
    for nm, L in (('body', [pt(k, lo) for k in ('head', 'body', 'hair', 'lowr')]), ('gun', [pt(k, lo) for k in ('caul', 'bogg')]), ('inflated', [pt('ball', lo, zp, bb), pt('bcau', lo, zp, bb, 'caul')])): print(nm+s, *dg.mesh(AD+'/'+FILES[nm+s], nm, bones, L))
# ---- vmdl
for s in ('', '_lod1', '_lod2'):
    v = cut(v, f'name = "bodyoutline{s}"'); v = re.sub(r'\s*"bodyoutline%s",' % s, '', v); v = re.sub(r'\s*\{\s*mesh_name = "bodyoutline%s"\s*\},' % s, '', v)
v = cut(v, '_class = "AnimConstraintList"')
while '_class = "ClothChain"' in v or '_class = "Softbody"' in v: v = cut(v, '_class = "Softbody"' if '_class = "Softbody"' in v else '_class = "ClothChain"')
v = v.replace('models/heroes_staging/kelvin_v2/maya/kelvin.vnmskel', 'models/heroes_staging/bexbgg_v2/maya/bexbgg.vnmskel').replace('+viscous_v1.vnmgraph', '+bexbogg_v1.vnmgraph')
a, k = block(v, v.index('_class = "Skeleton"')); v = v[:a]+'{ _class = "Skeleton" children = [\n'+tree(None)+'\n] }'+v[k:]
# articulaciones del cuerpo caido: el eje se corre lo mismo que el hueso
wo = {}
def owalk(n): return dg.world(*VB[n])
def rel(pa, c, W): p, q = W(pa); return qrot(qinv(q), W(c)[0]-p)
nw = lambda n: dg.world(*GB[n])
def jnt(m): pa, c = m.group(2), m.group(4); o = np.array([float(x) for x in m.group(6).split(',')])+rel(pa, c, nw)-rel(pa, c, owalk); return m.group(1)+pa+m.group(3)+c+m.group(5)+' %f, %f, %f ' % tuple(o)+']'
v, nj = re.subn(r'(parent_body = ")([^"]+)("\s+child_body = ")([^"]+)("\s+anchor_origin = \[)([^\]]+)\]', jnt, v)
# (masa, rigidez, freno, angulo, giro, inclinacion). Tentaculos blandos; pelo pesado; faldas que acompanan. En la bola arrastran y tiran al rodar
JIG = {'tentacleouter': (110, 70, 5.5, 34, 30, 30), 'tentacleinner': (100, 80, 6, 30, 26, 26), 'bt_': (120, 60, 4.5, 42, 38, 38), 'bs_': (95, 55, 4, 48, 42, 42), 'hair': (110, 120, 7.5, 22, 18, 20), 'brim': (70, 90, 6, 30, 26, 26), 'sleave': (110, 95, 7, 20, 16, 18), 'side': (140, 115, 8, 18, 15, 16), 'back': (140, 105, 8, 22, 17, 20), 'front': (140, 115, 8, 18, 14, 16)}
def jig(n): m, s, d, al, y, p = next(x for k, x in JIG.items() if n.startswith(k)); return f'{{ _class = "JiggleBone" name = "jiggle_{n}" jiggle_root_bone = "{n}" jiggle_type = 1 has_yaw_constraint = true has_pitch_constraint = true has_angle_constraint = true has_base_spring = false allow_flex_length = false\n length = {LEN[n]:.2f} tip_mass = {m} yaw_stiffness = {s} yaw_damping = {d} pitch_stiffness = {s} pitch_damping = {d} angle_limit = {al} min_yaw = -{y} max_yaw = {y} min_pitch = -{p} max_pitch = {p} yaw_friction = 0.0 pitch_friction = 0.0 }},'
a, _ = block(v, v.index('_class = "PhysicsShapeList"')); v = v[:a]+'{ _class = "JiggleBoneList" children = [\n'+'\n'.join(jig(n) for n in P)+'\n] },\n'+v[a:]
if os.path.exists(A+'/ambient.txt'):
    gd = ''.join('{ _class = "GenericGameData" name = "" game_class = "particle" game_keys = { name = resource:"%s" attachment_point = "%s" attachment_type = "%s" attachment_offset = null } },\n' % tuple(l.split('|')) for l in open(A+'/ambient.txt').read().split() if l); i = v.index('[', v.index('children', v.index('_class = "GameDataList"')))+1; v = v[:i]+'\n'+gd+v[i:]
open(AD+'/viscous.vmdl', 'w', encoding='utf8').write(v); print(len(bones), 'huesos,', len(P), 'con fisica,', nj, 'articulaciones')
r = subprocess.run([tool+'/game/bin/win64/resourcecompiler.exe', '-f', '-i', os.path.normpath(AD+'/viscous.vmdl')], capture_output=True, text=True, errors='replace', timeout=290).stdout
print('\n'.join(l for l in r.splitlines() if re.search('compiled,|ERROR|rror:|iggle|nknown|issing|warn', l, re.I))[:3500])
