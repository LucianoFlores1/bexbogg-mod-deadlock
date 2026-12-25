"""Tentaculo del cetro (golpe), tentaculos chicos, brazos que arrastran la bola, bicho de la primera habilidad y cubo carnoso. Compila los modelos.
build_props.py <F:/wr-toolchain>   (con --solo-pose guarda las poses para mirarlas: assets/poses.npz)"""
import sys, os, re, subprocess, shutil, numpy as np; from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); from rig import *; import dmxgen as dg
A = HERE+'/../assets'; z = np.load(A+'/props.npz'); MT = lambda k: (lambda s: s+'_'*(52-len(s)))('models/heroes_staging/viscous/materials/bx_'+k); rng = np.random.default_rng(7); POSES = {}
t_ = Glb(A+'/glb/bex_tentacle.glb'); TB = z['tend_bones'].tolist(); B0 = t_.bind(); KT = .5; UP = np.array([0, 1., 0]); N0 = len(TB)
p0 = np.array([B0[n][0]*KT for n in TB]); q0 = np.array([B0[n][1] for n in TB]); LT = z['tend_P'][:, 1].max(); PARB = {n: next((TB[j] for j in range(N0) if TB[j] == t_.names[t_.par.get(t_.idx[n], -1)]), None) for n in TB}
def clip(w, names, a, t, K): P, Q = w.fk(*w.sample(a, np.atleast_1d(t))); i = [w.idx[n] for n in names]; return P[:, i]*K, Q[:, i]
_p, _ = clip(t_, TB, next(a['name'] for a in t_.g['animations'] if 'whip' in a['name']), [1.0], KT); IN_ = (_p[0, -1]-_p[0, 0])*[1, 0, 1]; IN_ /= np.linalg.norm(IN_)   # lado de las puas: hacia donde golpea
print('tentaculo', N0, 'huesos, largo', round(LT, 2), 'puas hacia', IN_.round(2), 'clips', [a['name'] for a in t_.g['animations']]); nm = lambda s: next(a['name'] for a in t_.g['animations'] if s in a['name'])
def yaw(a): return np.array([0, np.sin(a/2), 0, np.cos(a/2)])
def rot(ax, a): ax = np.asarray(ax, float); ax = ax/np.linalg.norm(ax); return np.r_[ax*np.sin(a/2), np.cos(a/2)]
class Many:
    """varios tentaculos en un solo modelo; cada uno con ancho w y alto h propios"""
    def __init__(s): s.bones = {'root': (None, np.zeros(3), np.array([0, 0, 0, 1.]))}; s.parts = []; s.PW = {}; s.QW = {}
    def add(s, tag, w, h, P, Q, k='tend_lo'):
        S = np.array([w, h, w]); nn = [f'{tag}_{i}' for i in range(N0)]
        for i, n in enumerate(TB): s.bones[nn[i]] = (f'{tag}_{TB.index(PARB[n])}' if PARB[n] else 'root', p0[i]*S, q0[i]); s.PW[nn[i]] = P[:, i]; s.QW[nn[i]] = Q[:, i]
        N = z[k+'_N']/S; N /= np.linalg.norm(N, axis=1, keepdims=True); s.parts.append((MT('tend'), z[k+'_P']*S, N, z[k+'_T'], z[k+'_U'], nn, z[k+'_J'], z[k+'_W'], z[k+'_F']))
    def write(s, path, name, ts, fps):
        n = len(ts); s.PW['root'] = np.zeros((n, 3)); s.QW['root'] = np.tile([0, 0, 0, 1.], (n, 1)); b = os.path.basename(path); print(b, *dg.mesh(path+'_mesh.dmx', b, s.bones, s.parts), len(s.bones), 'huesos'); dg.anim(path+'_anim.dmx', s.bones, ts, s.PW, s.QW, fps); POSES[b] = (s, ts)
def curve(pts, inner):
    """huesos sobre una curva (n, k, 3) por largo de arco; inner (n, 3): hacia donde miran las puas"""
    n, k, _ = pts.shape; P = np.zeros((n, N0, 3)); Q = np.zeros((n, N0, 4)); u0 = (p0[:, 1]-p0[0, 1])/(LT-p0[0, 1]); X0 = np.stack([IN_, UP, np.cross(IN_, UP)], 1)
    for f in range(n):
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts[f], axis=0), axis=1))]; d /= d[-1]; g = lambda u: np.stack([np.interp(u, d, pts[f][:, c]) for c in range(3)], -1); P[f] = g(u0); tg = g(np.clip(u0+.05, 0, 1))-g(np.clip(u0-.02, 0, 1)); tg /= np.linalg.norm(tg, axis=1, keepdims=True)
        for i in range(N0): a = inner[f]-tg[i]*(inner[f]@tg[i]); a /= max(np.linalg.norm(a), 1e-6); Q[f, i] = qmul(m2q(np.stack([a, tg[i], np.cross(a, tg[i])], 1)@X0.T), q0[i])
    return P, Q
def bez(*c): u = np.linspace(0, 1, 40)[None, :, None]; a, b, c_, d = [np.asarray(x)[:, None, :] for x in c]; return a*(1-u)**3+3*b*u*(1-u)**2+3*c_*u**2*(1-u)+d*u**3
def place(P, Q, w, h, off, y, tilt=None):
    """lleva una pose de Dota a su lugar: ancho/alto, giro y (opcional) inclinacion"""
    P = P*h; q = yaw(y); q = qmul(tilt, q) if tilt is not None else q; return qrot(q, P)+off, qmul(q, Q)
os.makedirs(A+'/props', exist_ok=True); OUT = A+'/props/'
# ---- golpe: sale del charco como un latigo, se enrosca y vuelve a hundirse
T = 1.2; FPS = 30; ts = np.arange(int(T*FPS)+1)/FPS; M = Many()
def life(t0, w0=.35, w1=.95):
    t = np.clip(ts-t0, 0, None); a = np.interp(t, [0, .13, .3, .62], [.38, .78, 1.02, 1.45]); P, Q = clip(t_, TB, nm('spawn'), a, KT); P2, Q2 = clip(t_, TB, nm('whip'), np.interp(t, [.28, .62], [w0, w1]), KT); k = np.clip((t-.28)/.12, 0, 1); k = k*k*(3-2*k); Q2 = np.where((Q*Q2).sum(-1, keepdims=True) < 0, -Q2, Q2); k = k*(w1 > .6); return P*(1-k)[:, None, None]+P2*k[:, None, None], norm(Q*(1-k)[:, None, None]+Q2*k[:, None, None]), np.interp(t, [0, .1, .13, .72, 1.05], [-1.02, .06, 0, 0, -1.08])
P, Q, sink = life(0., .15, .50); P, Q = place(P, Q, 1.75, 1.08, 0, 0); P[:, :, 1] += (sink*LT*1.08)[:, None]; M.add('t0', 1.75, 1.08, P, Q, 'tend')
for i in range(6):
    a = i*2*np.pi/6+.35; r = 1.75+.35*(i % 2); s = .50+.1*(i % 3); P, Q, sink = life(.02+.035*(i % 4)); d = np.array([np.sin(a), 0, np.cos(a)]); P, Q = place(P, Q, 1.5*s, s, d*r, a-np.arctan2(IN_[0], IN_[2]), rot(np.cross(UP, d), np.radians(20))); P[:, :, 1] += (sink*LT*s)[:, None]; M.add(f't{i+1}', 1.5*s, s, P, Q)
M.write(OUT+'viscous_puddle_punch_model', 'viscous_puddle_punch', ts, FPS)
# ---- tentaculos chicos que se retuercen (aviso del golpe, charco): radio 1 m, vuelta perfecta
T = 2.4; ts = np.arange(int(T*24)+1)/24; M = Many()
for i in range(8):
    a = i*2.399+.4; r = .38+.55*((i*.618) % 1); L = .55+.3*((i*.37) % 1); ph = i*1.7; d = np.array([np.sin(a), 0, np.cos(a)]); sd = np.cross(UP, d); b = np.tile(d*r, (len(ts), 1)); w1, w2 = [np.sin(2*np.pi*ts/T*k+ph*j)[:, None] for k, j in ((1, 1), (2, 1.3))]
    M.add(f't{i}', 1.3*L/LT*1.45, L/LT, *curve(bez(b-UP*.06, b+UP*L*.4, b+UP*L*.75+d*(.10+.12*w1)+sd*.14*w2, b+UP*L*(.92+.06*w2)+d*(-.10+.28*w1)+sd*.30*w2), d+.0*w1))
M.write(OUT+'tendrils', 'idle', ts, 24)
# ---- brazos de la bola: se adelantan, clavan la punta en el piso y tiran hacia atras. Apoyo de 2.8 m en .26 s = 11 m/s, la velocidad de la bola
T = .5; n = 16; ts = np.arange(n)/(n-1)*T; M = Many(); C = np.array([0, 1.305, 0])
for i in range(6):
    s = -1 if i % 2 else 1; k = i//2; x = s*(.55+.42*k); u = (ts/T+[0, .5, .33, .83, .67, .17][i]) % 1; st = u < .52; v = u/.52; w = (u-.52)/.48; w = w*w*(3-2*w); z1, z0 = 3.0-.25*k, .35-.1*k
    zt = np.where(st, z1+(z0-z1)*v, z0+(z1-z0)*w); yt = np.where(st, .03, .03+1.25*np.sin(np.pi*np.clip(w, 0, 1))); xt = x*1.25+s*np.where(st, .1*v, .1+.35*np.sin(np.pi*np.clip(w, 0, 1))-.1*w); tip = np.stack([xt, yt, zt], 1); d = np.array([s*(.35+.28*k), .55-.2*k, .85]); d /= np.linalg.norm(d); R = np.tile(C+d*1.18, (n, 1)); L = np.linalg.norm(tip-R, axis=1, keepdims=True); c1 = R+d*(.55+.25*L)+UP*.25; c2 = tip+UP*(.55+.25*np.where(st, 1, .2)[:, None])-np.array([0, 0, .15]); H = 2.6/LT
    M.add(f'a{i}', H*1.35, H, *curve(bez(R, c1, c2, tip), np.tile([0, -1., -.6], (n, 1))))
M.write(OUT+'arms', 'pull', ts, 30)
# ---- bicho: gira en el aire
bl = Glb(A+'/glb/bloblet_01.glb'); bb = z['blob_bones'].tolist(); BB = bl.bind(); KB = .30; an = next(a['name'] for a in bl.g['animations'] if 'projectile_spin_a' in a['name']); D = bl.dur(an); ts = np.linspace(0, D, int(round(D*30))+1); P, Q = clip(bl, bb, an, ts, KB); nb = {n: (next((m for m in bb if m == bl.names[bl.par.get(bl.idx[n], -1)]), None), BB[n][0]*KB, BB[n][1]) for n in bb}; pt = lambda k, m: (MT(m), *(z[k+x] for x in ('_P', '_N', '_T', '_U')), z[{'tend': 'tend_bones', 'blob': 'blob_bones', 'ball': 'ball_bones', 'bcau': 'ball_bones'}[k.replace('_lo', '')]].tolist(), z[k+'_J'], z[k+'_W'], z[k+'_F'])
print('bicho', *dg.mesh(OUT+'bloblet_mesh.dmx', 'bloblet', nb, [pt('blob', 'blob')]), an, round(D, 2)); dg.anim(OUT+'bloblet_anim.dmx', nb, ts, {n: P[:, i] for i, n in enumerate(bb)}, {n: Q[:, i] for i, n in enumerate(bb)})
# ---- cubo: la misma carne de la bola, llevada a cubo redondeado, del tamano del original (2.3 x 2.14 m, apoyado en el piso)
keep = ~np.isin(z['ball_bones'][z['ball_J'][:, 0]].astype(str), [b for b in z['ball_bones'] if b.startswith('bs_') or b.startswith('bt_')]); F = z['ball_F'][keep[z['ball_F']].all(1)]; V = z['ball_P']-C; r = np.linalg.norm(V, axis=1, keepdims=True); m = (np.abs(V/r)**7).sum(1, keepdims=True)**(-1/7); bump = np.clip(r/1.4, .8, 1.05); V = V/r*m*bump*np.array([1.12, 1.04, 1.12]); V[:, 1] += 1.05; fn = np.cross(V[F[:, 1]]-V[F[:, 0]], V[F[:, 2]]-V[F[:, 0]]); Nn = np.zeros_like(V); [np.add.at(Nn, F[:, i], fn) for i in range(3)]
key = np.unique(np.round(V, 4), axis=0, return_inverse=True)[1].ravel(); G_ = np.zeros((key.max()+1, 3)); np.add.at(G_, key, Nn); Nn = G_[key]; Nn /= np.maximum(np.linalg.norm(Nn, axis=1, keepdims=True), 1e-9); Tn = z['ball_T'].copy(); Tn[:, :3] -= Nn*(Tn[:, :3]*Nn).sum(1, keepdims=True); Tn[:, :3] /= np.maximum(np.linalg.norm(Tn[:, :3], axis=1, keepdims=True), 1e-9); one = {'root': (None, np.zeros(3), np.array([0, 0, 0, 1.]))}; vi = np.unique(F); rm = np.zeros(len(V), int); rm[vi] = range(len(vi)); V, Nn, Tn, F = V[vi], Nn[vi], Tn[vi], rm[F]; CU = (MT('ball'), V, Nn, Tn, z['ball_U'][vi], ['root'], np.zeros((len(V), 4), int), np.tile([1., 0, 0, 0], (len(V), 1)), F)
print('cubo', *dg.mesh(OUT+'cube_mesh.dmx', 'cube', one, [CU]), V[F.ravel()].min(0).round(2), V[F.ravel()].max(0).round(2))
# ---- compila
AD = sys.argv[1]+'/content/dota_addons/bx_deadlock_build/models/'; HD = '<!-- kv3 encoding:text:version{e21c7f3c-8a33-41c5-9977-a76d3a32aa0d} format:modeldoc28:version{fb63b6ca-f435-4aa0-a2c7-c66ddc651dca} -->\n'
def vm(rel, name, seq, loop): return HD+'{ rootNode = { _class = "RootNode" children = [ { _class = "BoneMarkupList" children = [ ] bone_cull_type = "None" }, { _class = "RenderMeshList" children = [ { _class = "RenderMeshFile" name = "%s" filename = "models/%s_mesh.dmx" } ] }, { _class = "AnimationList" children = [ { _class = "AnimFile" name = "%s" source_filename = "models/%s_anim.dmx" fade_in_time = 0.0 fade_out_time = 0.0 looping = %s delta = false worldSpace = false hidden = false } ] } ] } }' % (name, rel, seq, rel, loop)
L = [('abilities/viscous_puddle_punch_model', 'viscous_puddle_punch', 'false'), ('bexbogg/tendrils', 'idle', 'true'), ('bexbogg/arms', 'pull', 'true'), ('bexbogg/bloblet', 'spin', 'true')]; J = []
for r, q, lo in L:
    b = os.path.basename(r); os.makedirs(os.path.dirname(AD+r), exist_ok=True); [shutil.copy(OUT+b+x, AD+r+x) for x in ('_mesh.dmx', '_anim.dmx')]; open(AD+r+'.vmdl', 'w').write(vm(r, b, q, lo)); J.append(AD+r+'.vmdl')
c = open(A+'/src_dl/models/abilities/viscous_cube.vmdl', encoding='utf8').read(); f0 = re.search(r'_class = "RenderMeshFile"\s+name = "[^"]*"\s+filename = "([^"]+)"', c).group(1); shutil.copy(OUT+'cube_mesh.dmx', AD+'abilities/viscous_cube_carne.dmx'); [shutil.copy(x, AD+'abilities/') for x in __import__('glob').glob(A+'/src_dl/models/abilities/viscous_cube*.dmx')]; open(AD+'abilities/viscous_cube.vmdl', 'w', encoding='utf8').write(c.replace(f0, 'models/abilities/viscous_cube_carne.dmx')); J.append(AD+'abilities/viscous_cube.vmdl')
def comp(f): r = subprocess.run([sys.argv[1]+'/game/bin/win64/resourcecompiler.exe', '-f', '-i', os.path.normpath(f)], capture_output=True, text=True, errors='replace').stdout; return os.path.basename(f), 'OK: 1 compiled' in r, [l[:160] for l in r.splitlines() if re.search('rror|warn|issing', l, re.I)][:4]
if os.path.isdir(sys.argv[1]):
    with ThreadPoolExecutor(5) as ex: [print(*x) for x in ex.map(comp, J)]
np.savez(A+'/poses.npz', **{f'{b}|{k}': v for b, (s, ts_) in POSES.items() for k, v in (('ts', ts_), ('n', len(s.parts)), ('F', np.vstack([x[8]+sum(len(y[1]) for y in s.parts[:i]) for i, x in enumerate(s.parts)])), ('N', np.vstack([x[2] for x in s.parts])), ('U', np.vstack([x[4] for x in s.parts])))}, **{f'{b}|V{f}': np.vstack([sum(W[:, c, None]*(qrot(np.array([qmul(s.QW[nn[j]][f], qinv(s.bones[nn[j]][2])) for j in range(N0)])[J[:, c]], Pv-np.array([s.bones[x][1] for x in nn])[J[:, c]])+np.array([s.PW[x][f] for x in nn])[J[:, c]]) for c in range(4)) for _, Pv, _, _, _, nn, J, W, _ in s.parts]) for b, (s, ts_) in POSES.items() for f in range(0, len(ts_), max(1, len(ts_)//12))})
