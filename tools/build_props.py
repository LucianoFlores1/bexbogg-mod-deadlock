"""Tentaculo del cetro (golpe), tentaculos finos, los que arrastran la bola, la Masa Aullante que rueda, bicho de la primera habilidad y cubo carnoso. Compila los modelos.
build_props.py <F:/wr-toolchain>   (con --solo-pose guarda las poses para mirarlas: assets/poses.npz)"""
import sys, os, re, subprocess, shutil, numpy as np; from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); from rig import *; import dmxgen as dg; from ball import limpia
A = HERE+'/../assets'; z = limpia(np.load(A+'/props.npz')); MT = lambda k: (lambda s: s+'_'*(52-len(s)))('models/heroes_staging/viscous/materials/bx_'+k); rng = np.random.default_rng(7); POSES = {}
t_ = Glb(A+'/glb/bex_tentacle.glb'); TB = z['tend_bones'].tolist(); B0 = t_.bind(); KT = .5; UP = np.array([0, 1., 0]); N0 = len(TB)
p0 = np.array([B0[n][0]*KT for n in TB]); q0 = np.array([B0[n][1] for n in TB]); LT = z['tend_P'][:, 1].max(); PARB = {n: next((TB[j] for j in range(N0) if TB[j] == t_.names[t_.par.get(t_.idx[n], -1)]), None) for n in TB}
def clip(w, names, a, t, K): P, Q = w.fk(*w.sample(a, np.atleast_1d(t))); i = [w.idx[n] for n in names]; return P[:, i]*K, Q[:, i]
_p, _ = clip(t_, TB, next(a['name'] for a in t_.g['animations'] if 'whip' in a['name']), [1.0], KT); IN_ = (_p[0, -1]-_p[0, 0])*[1, 0, 1]; IN_ /= np.linalg.norm(IN_)   # lado de las puas: hacia donde golpea
print('tentaculo', N0, 'huesos, largo', round(LT, 2), 'puas hacia', IN_.round(2), 'clips', [a['name'] for a in t_.g['animations']]); nm = lambda s: next(a['name'] for a in t_.g['animations'] if s in a['name'])
def yaw(a): return np.array([0, np.sin(a/2), 0, np.cos(a/2)])
def rot(ax, a): ax = np.asarray(ax, float); ax = ax/np.linalg.norm(ax); return np.r_[ax*np.sin(a/2), np.cos(a/2)]
class Rg:
    """huesos de un tentaculo: nombres, reposo, padre, lado interno, largo y malla"""
    def __init__(s, names, p, q, par, inn, L, key, mat): s.n, s.p, s.q, s.par, s.inn, s.L, s.key, s.mat = names, p, q, par, inn, L, key, mat
TH = z['thin_bones'].tolist(); BIG = Rg(TB, p0, q0, PARB, IN_, LT, 'tend', 'tend'); THIN = Rg(TH, np.array([[0, i/len(TH), 0] for i in range(len(TH))]), np.tile([0, 0, 0, 1.], (len(TH), 1)), {n: TH[i-1] if i else None for i, n in enumerate(TH)}, np.array([1., 0, 0]), 1., 'thin', 'ball')
class Many:
    """varios tentaculos en un solo modelo; cada uno con ancho w y alto h propios"""
    def __init__(s): s.bones = {'root': (None, np.zeros(3), np.array([0, 0, 0, 1.]))}; s.parts = []; s.PW = {}; s.QW = {}
    def add(s, tag, w, h, P, Q, g=BIG):
        S = np.array([w, h, w]); nn = [f'{tag}_{i}' for i in range(len(g.n))]; k = g.key
        for i, n in enumerate(g.n): s.bones[nn[i]] = (f'{tag}_{g.n.index(g.par[n])}' if g.par[n] else 'root', g.p[i]*S, g.q[i]); s.PW[nn[i]] = P[:, i]; s.QW[nn[i]] = Q[:, i]
        N = z[k+'_N']/S; N /= np.linalg.norm(N, axis=1, keepdims=True); s.parts.append((MT(g.mat), z[k+'_P']*S, N, z[k+'_T'], z[k+'_U'], nn, z[k+'_J'], z[k+'_W'], z[k+'_F']))
    def write(s, path, name, ts, fps):
        n = len(ts); s.PW['root'] = np.zeros((n, 3)); s.QW['root'] = np.tile([0, 0, 0, 1.], (n, 1)); b = os.path.basename(path); print(b, *dg.mesh(path+'_mesh.dmx', b, s.bones, s.parts), len(s.bones), 'huesos'); dg.anim(path+'_anim.dmx', s.bones, ts, s.PW, s.QW, fps); POSES[b] = (s, ts)
def curve(pts, inner, g=THIN):
    """huesos sobre una curva (n, k, 3) por largo de arco; inner (n, 3): hacia donde mira el lado interno"""
    n, k, _ = pts.shape; nb = len(g.n); P = np.zeros((n, nb, 3)); Q = np.zeros((n, nb, 4)); u0 = (g.p[:, 1]-g.p[0, 1])/(g.L-g.p[0, 1]); X0 = np.stack([g.inn, UP, np.cross(g.inn, UP)], 1)
    for f in range(n):
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts[f], axis=0), axis=1))]; d /= d[-1]; at = lambda u: np.stack([np.interp(u, d, pts[f][:, c]) for c in range(3)], -1); P[f] = at(u0); tg = at(np.clip(u0+.05, 0, 1))-at(np.clip(u0-.02, 0, 1)); tg /= np.linalg.norm(tg, axis=1, keepdims=True)
        for i in range(nb): a = inner[f]-tg[i]*(inner[f]@tg[i]); a /= max(np.linalg.norm(a), 1e-6); Q[f, i] = qmul(m2q(np.stack([a, tg[i], np.cross(a, tg[i])], 1)@X0.T), g.q[i])
    return P, Q
def bez(*c): u = np.linspace(0, 1, 40)[None, :, None]; a, b, c_, d = [np.asarray(x)[:, None, :] for x in c]; return a*(1-u)**3+3*b*u*(1-u)**2+3*c_*u**2*(1-u)+d*u**3
def place(P, Q, w, h, off, y, tilt=None):
    """lleva una pose de Dota a su lugar: ancho/alto, giro y (opcional) inclinacion"""
    P = P*h; q = yaw(y); q = qmul(tilt, q) if tilt is not None else q; return qrot(q, P)+off, qmul(q, Q)
os.makedirs(A+'/props', exist_ok=True); OUT = A+'/props/'
# ---- golpe: un solo tentaculo, el del cetro. Revienta la tierra hacia arriba, se tira atras y cae de un latigazo; despues se hunde
T = 1.4; FPS = 30; ts = np.arange(int(round(T*FPS))+1)/FPS; M = Many(); H = .85
def seq(a, ks, vs): return clip(t_, TB, nm(a), np.interp(ts, ks, vs), KT)
P, Q = seq('spawn', [0, .20, .40], [.52, 1.0, 1.12]); P2, Q2 = seq('whip', [.26, .40, .50, .72, 1.05, 1.4], [.10, .20, .36, .50, .80, 1.0]); k = np.clip((ts-.26)/.12, 0, 1); k = k*k*(3-2*k); Q2 = np.where((Q*Q2).sum(-1, keepdims=True) < 0, -Q2, Q2); P = P*(1-k)[:, None, None]+P2*k[:, None, None]; Q = norm(Q*(1-k)[:, None, None]+Q2*k[:, None, None])
P, Q = place(P, Q, H, H, 0, 0); P[:, :, 1] += (np.interp(ts, [0, .10, .16, .90, 1.36], [-.45, .03, 0, 0, -1.05])*LT*H)[:, None]; M.add('t0', H, H, P, Q)
M.write(OUT+'viscous_puddle_punch_model', 'viscous_puddle_punch', ts, FPS)
# ---- tentaculos finos y lisos que se retuercen (donde estalla la primera, charco): radio 1 m, vuelta perfecta
T = 2.4; ts = np.arange(int(T*24)+1)/24; M = Many()
for i in range(8):
    a = i*2.399+.4; r = .38+.55*((i*.618) % 1); L = .60+.35*((i*.37) % 1); ph = i*1.7; d = np.array([np.sin(a), 0, np.cos(a)]); sd = np.cross(UP, d); b = np.tile(d*r, (len(ts), 1)); w1, w2 = [np.sin(2*np.pi*ts/T*k+ph*j)[:, None] for k, j in ((1, 1), (2, 1.3))]
    M.add(f't{i}', L*.85, L, *curve(bez(b-UP*.06, b+UP*L*.4, b+UP*L*.75+d*(.10+.12*w1)+sd*.14*w2, b+UP*L*(.92+.06*w2)+d*(-.10+.28*w1)+sd*.30*w2), d+.0*w1), THIN)
M.write(OUT+'tendrils', 'idle', ts, 24)
# ---- bicho: gira en el aire
bl = Glb(A+'/glb/bloblet_01.glb'); bb = z['blob_bones'].tolist(); BB = bl.bind(); KB = .30; an = next(a['name'] for a in bl.g['animations'] if 'projectile_spin_a' in a['name']); D = bl.dur(an); ts = np.linspace(0, D, int(round(D*30))+1); P, Q = clip(bl, bb, an, ts, KB); nb = {n: (next((m for m in bb if m == bl.names[bl.par.get(bl.idx[n], -1)]), None), BB[n][0]*KB, BB[n][1]) for n in bb}; pt = lambda k, m: (MT(m), *(z[k+x] for x in ('_P', '_N', '_T', '_U')), z[{'tend': 'tend_bones', 'blob': 'blob_bones', 'thin': 'thin_bones', 'ball': 'ball_bones', 'bcau': 'ball_bones'}[k.replace('_lo', '')]].tolist(), z[k+'_J'], z[k+'_W'], z[k+'_F'])
print('bicho', *dg.mesh(OUT+'bloblet_mesh.dmx', 'bloblet', nb, [pt('blob', 'blob')]), an, round(D, 2)); dg.anim(OUT+'bloblet_anim.dmx', nb, ts, {n: P[:, i] for i, n in enumerate(bb)}, {n: Q[:, i] for i, n in enumerate(bb)})
# ---- cubo: la misma carne de la bola, llevada a cubo redondeado, del tamano del original (2.3 x 2.14 m, apoyado en el piso)
keep = ~np.isin(z['ball_bones'][z['ball_J'][:, 0]].astype(str), [b for b in z['ball_bones'] if b.startswith('bt_')]); F = z['ball_F'][keep[z['ball_F']].all(1)]; C = np.array([0, 1.305, 0]); V = z['ball_P']-C; r = np.linalg.norm(V, axis=1, keepdims=True); m = (np.abs(V/r)**7).sum(1, keepdims=True)**(-1/7); bump = np.clip(r/1.4, .8, 1.05); V = V/r*m*bump*np.array([1.12, 1.04, 1.12]); V[:, 1] += 1.05; fn = np.cross(V[F[:, 1]]-V[F[:, 0]], V[F[:, 2]]-V[F[:, 0]]); Nn = np.zeros_like(V); [np.add.at(Nn, F[:, i], fn) for i in range(3)]
key = np.unique(np.round(V, 4), axis=0, return_inverse=True)[1].ravel(); G_ = np.zeros((key.max()+1, 3)); np.add.at(G_, key, Nn); Nn = G_[key]; Nn /= np.maximum(np.linalg.norm(Nn, axis=1, keepdims=True), 1e-9); Tn = z['ball_T'].copy(); Tn[:, :3] -= Nn*(Tn[:, :3]*Nn).sum(1, keepdims=True); Tn[:, :3] /= np.maximum(np.linalg.norm(Tn[:, :3], axis=1, keepdims=True), 1e-9); one = {'root': (None, np.zeros(3), np.array([0, 0, 0, 1.]))}; vi = np.unique(F); rm = np.zeros(len(V), int); rm[vi] = range(len(vi)); V, Nn, Tn, F = V[vi], Nn[vi], Tn[vi], rm[F]; CU = (MT('ball'), V, Nn, Tn, z['ball_U'][vi], ['root'], np.zeros((len(V), 4), int), np.tile([1., 0, 0, 0], (len(V), 1)), F)
print('cubo', *dg.mesh(OUT+'cube_mesh.dmx', 'cube', one, [CU]), V[F.ravel()].min(0).round(2), V[F.ravel()].max(0).round(2))
# ---- la Masa Aullante que rueda: el juego la dibuja con un modelo aparte (entidad citadel_viscous_ball), centrado en el origen
bn = z['ball_bones'].tolist(); DD = lambda a, b: dict(zip(z[a].tolist(), z[b])); bp, tp, pp = DD('pos_n', 'pos_v'), DD('tip_n', 'tip_v'), DD('par_n' if False else 'pos_n', 'par_n'); CC = np.array([0, 1.305, 0]); BA = {'inflated_center': (None, np.zeros(3), np.array([0, 0, 0, 1.]))}; LB = {}; kid = {str(v): k for k, v in pp.items()}
for n_ in bn[1:]:
    e = bp[kid[n_]] if n_ in kid else tp[n_]; f = e-bp[n_]; LB[n_] = np.linalg.norm(f)*39.3701; f = f/np.linalg.norm(f); u = np.array([1., 0, 0]) if abs(f[0]) < .9 else np.array([0, 0, 1.]); sd = np.cross(u, f); sd /= np.linalg.norm(sd); BA[n_] = (str(pp[n_]), bp[n_]-CC, norm(m2q(np.stack([f, sd, np.cross(f, sd)], 1))))
def ctr(t): t = list(t); t[1] = t[1]-CC; return tuple(t)
for lo in ('', '_lo'): print('masa', *dg.mesh(f'{OUT}masa{lo}_mesh.dmx', 'viscous_sphere'+lo, BA, [ctr(pt('ball'+lo, 'ball')), ctr(pt('bcau'+lo, 'caul'))]))
# ---- compila
AD = sys.argv[1]+'/content/dota_addons/bx_deadlock_build/models/'; HD = '<!-- kv3 encoding:text:version{e21c7f3c-8a33-41c5-9977-a76d3a32aa0d} format:modeldoc28:version{fb63b6ca-f435-4aa0-a2c7-c66ddc651dca} -->\n'
def vm(rel, name, seq, loop): return HD+'{ rootNode = { _class = "RootNode" children = [ { _class = "BoneMarkupList" children = [ ] bone_cull_type = "None" }, { _class = "RenderMeshList" children = [ { _class = "RenderMeshFile" name = "%s" filename = "models/%s_mesh.dmx" } ] }, { _class = "AnimationList" children = [ { _class = "AnimFile" name = "%s" source_filename = "models/%s_anim.dmx" fade_in_time = 0.0 fade_out_time = 0.0 looping = %s delta = false worldSpace = false hidden = false } ] } ] } }' % (name, rel, seq, rel, loop)
L = [('abilities/viscous_puddle_punch_model', 'viscous_puddle_punch', 'false'), ('bexbogg/tendrils', 'idle', 'true'), ('bexbogg/bloblet', 'spin', 'true')]; J = []
for r, q, lo in L:
    b = os.path.basename(r); os.makedirs(os.path.dirname(AD+r), exist_ok=True); [shutil.copy(OUT+b+x, AD+r+x) for x in ('_mesh.dmx', '_anim.dmx')]; open(AD+r+'.vmdl', 'w').write(vm(r, b, q, lo)); J.append(AD+r+'.vmdl')
c = open(A+'/src_dl/models/abilities/viscous_cube.vmdl', encoding='utf8').read(); f0 = re.search(r'_class = "RenderMeshFile"\s+name = "[^"]*"\s+filename = "([^"]+)"', c).group(1); shutil.copy(OUT+'cube_mesh.dmx', AD+'abilities/viscous_cube_carne.dmx'); [shutil.copy(x, AD+'abilities/') for x in __import__('glob').glob(A+'/src_dl/models/abilities/viscous_cube*.dmx')]; open(AD+'abilities/viscous_cube.vmdl', 'w', encoding='utf8').write(c.replace(f0, 'models/abilities/viscous_cube_carne.dmx')); J.append(AD+'abilities/viscous_cube.vmdl')
MD = AD+'heroes_staging/viscous/'; os.makedirs(MD, exist_ok=True); [shutil.copy(f'{OUT}masa{lo}_mesh.dmx', f'{MD}viscous_masa{lo}.dmx') for lo in ('', '_lo')]
def jg(n_): m, k_, d_, al = (60, 95, 5, 13) if n_.startswith('bj_') else (110, 60, 4.5, 34); return f'{{ _class = "JiggleBone" name = "jiggle_{n_}" jiggle_root_bone = "{n_}" jiggle_type = 1 has_yaw_constraint = true has_pitch_constraint = true has_angle_constraint = true has_base_spring = false allow_flex_length = false length = {LB[n_]:.2f} tip_mass = {m} yaw_stiffness = {k_} yaw_damping = {d_} pitch_stiffness = {k_} pitch_damping = {d_} angle_limit = {al} min_yaw = -{al} max_yaw = {al} min_pitch = -{al} max_pitch = {al} yaw_friction = 0.0 pitch_friction = 0.0 }}'
o_ = open(A+'/src_dl/viscous_inflated.vmdl', encoding='utf8').read(); i_ = o_.index('_class = "GameDataList"'); a_ = o_.rindex('{', 0, i_); q_ = 0; e_ = a_
while True:
    q_ += (o_[e_] == '{')-(o_[e_] == '}'); e_ += 1
    if q_ == 0: break
rf = lambda nm_, f_: '{ _class = "RenderMeshFile" name = "%s" filename = "models/heroes_staging/viscous/%s.dmx" }' % (nm_, f_); bm = MT('ball')+'.vmat'
open(MD+'viscous_inflated.vmdl', 'w', encoding='utf8').write(HD+'{ rootNode = { _class = "RootNode" children = [ { _class = "BoneMarkupList" children = [ ] bone_cull_type = "None" }, { _class = "RenderMeshList" children = [ '+rf('viscous_sphere', 'viscous_masa')+', '+rf('viscous_sphere_lo', 'viscous_masa_lo')+' ] }, { _class = "LODGroupList" children = [ { _class = "LODGroup" switch_threshold = 0.0 mesh_references = [ { mesh_name = "viscous_sphere" } ] }, { _class = "LODGroup" switch_threshold = 30.0 mesh_references = [ { mesh_name = "viscous_sphere_lo" } ] } ] }, { _class = "MaterialGroupList" children = [ { _class = "DefaultMaterialGroup" name = "default" remaps = [ ] }, { _class = "MaterialGroup" name = "sphere" remaps = [ { _class = "BaseMaterialRemap" from = "%s" to = "%s" } ] } ] }, ' % (bm, bm)+o_[a_:e_]+', { _class = "JiggleBoneList" children = [ '+', '.join(jg(n_) for n_ in bn[1:])+' ] } ] } }'); J.append(MD+'viscous_inflated.vmdl')
def comp(f): r = subprocess.run([sys.argv[1]+'/game/bin/win64/resourcecompiler.exe', '-f', '-i', os.path.normpath(f)], capture_output=True, text=True, errors='replace').stdout; return os.path.basename(f), 'OK: 1 compiled' in r, [l[:160] for l in r.splitlines() if re.search('rror|warn|issing', l, re.I)][:4]
if os.path.isdir(sys.argv[1]):
    with ThreadPoolExecutor(5) as ex: [print(*x) for x in ex.map(comp, J)]
np.savez(A+'/poses.npz', **{f'{b}|{k}': v for b, (s, ts_) in POSES.items() for k, v in (('ts', ts_), ('n', len(s.parts)), ('F', np.vstack([x[8]+sum(len(y[1]) for y in s.parts[:i]) for i, x in enumerate(s.parts)])), ('N', np.vstack([x[2] for x in s.parts])), ('U', np.vstack([x[4] for x in s.parts])))}, **{f'{b}|V{f}': np.vstack([sum(W[:, c, None]*(qrot(np.array([qmul(s.QW[nn[j]][f], qinv(s.bones[nn[j]][2])) for j in range(len(nn))])[J[:, c]], Pv-np.array([s.bones[x][1] for x in nn])[J[:, c]])+np.array([s.PW[x][f] for x in nn])[J[:, c]]) for c in range(4)) for _, Pv, _, _, _, nn, J, W, _ in s.parts]) for b, (s, ts_) in POSES.items() for f in range(0, len(ts_), max(1, len(ts_)//12))})
