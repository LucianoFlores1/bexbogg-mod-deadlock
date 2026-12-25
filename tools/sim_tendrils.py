"""Ensayo de los tentaculos de la bola sin abrir el juego: ejecuta las operaciones de los efectos (los .vpcf descompilados) sobre una bola que rueda, dobla y frena.
sim_tendrils.py <carpeta con los .vpcf> <cuadros por segundo> [salida.json]"""
import sys, os, json, math, random, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from build_effects import parse
F, FPS = sys.argv[1], float(sys.argv[2]); R = {n[:-5]: parse(open(f'{F}/{n}', encoding='utf8').read()) for n in os.listdir(F)}; rnd = random.Random(3)
q = lambda s: s.strip('"') if isinstance(s, str) else s; dt = 1/FPS; n_ = lambda o, k, d: float(o.get(k, d))
def curve(c, x):
    P = [(float(p['x']), float(p['y'])) for p in c['m_spline']]; return float(np.interp(x, *zip(*P)))
def pf(v, S, p=None, i=0, N=1):
    if not isinstance(v, dict): return float(v)
    t = q(v.get('m_nType', 'PF_TYPE_LITERAL'))[8:]; m = q(v.get('m_nMapType', 'PF_MAP_TYPE_DIRECT'))[12:]
    if t == 'LITERAL': return n_(v, 'm_flLiteralValue', 0)
    if t == 'RANDOM_UNIFORM': return rnd.uniform(n_(v, 'm_flRandomMin', 0), n_(v, 'm_flRandomMax', 1))
    x = {'COLLECTION_AGE': lambda: S.age, 'CONTROL_POINT_COMPONENT': lambda: S.cp(int(v['m_nControlPoint']))[int(v.get('m_nVectorComponent', 0))], 'PARTICLE_AGE_NORMALIZED': lambda: min(1, p['age']/p['life']), 'PARTICLE_NUMBER_NORMALIZED': lambda: i/max(1, N-1)}[t]()
    if m == 'MULT': return x*n_(v, 'm_flMultFactor', 1)
    if m == 'REMAP': a, b, c, d = [n_(v, 'm_fl'+k, e) for k, e in (('Input0', 0), ('Input1', 1), ('Output0', 0), ('Output1', 1))]; return c+(d-c)*min(1, max(0, (x-a)/(b-a)))
    return curve(v['m_Curve'], x) if m == 'CURVE' else x
def pv(v, S, p=None, i=0, N=1):
    t = q(v.get('m_nType', 'PVEC_TYPE_LITERAL'))[10:]
    if t == 'LITERAL': return np.array([float(x) for x in v['m_vLiteralValue']])
    if t == 'CP_VALUE': return S.cp(int(v['m_nControlPoint']))*[float(x) for x in v['m_vCPValueScale']]
    if t == 'FLOAT_COMPONENTS': return np.array([pf(v['m_FloatComponent'+a], S, p, i, N) for a in 'XYZ'])
    if t == 'PARTICLE_VECTOR': return p[int(v['m_nVectorAttribute'])].copy()
    raise ValueError(t)
E_ = {'ADD': lambda a, b: a+b, 'SUBTRACT': lambda a, b: a-b, 'MUL': lambda a, b: a*b, 'MAX': np.maximum, 'CROSSPRODUCT': np.cross, 'INPUT_1': lambda a, b: a}
class Sys:
    def __init__(s, name, up=None): s.r = R[name]; s.name = name; s.C = {}; s.up = up; s.age = 0; s.P = []; s.acc = 0; s.ev = []; s.once = False; s.kids = [Sys(n, s) for n in (os.path.basename(q(c['m_ChildRef'])[9:].strip('"'))[:-5] for c in s.r.get('m_Children', [])) if n in R]
    def cp(s, n): return s.C[n] if n in s.C else s.up.cp(n) if s.up else np.zeros(3)
    def step(s, spd):
        cur = lambda o: q(o['_class'])
        for o in s.r.get('m_PreEmissionOperators', []):
            c = cur(o)
            if c == 'C_OP_RemapSpeedtoCP': v = np.zeros(3); a, b = n_(o, 'm_flInputMin', 0), n_(o, 'm_flInputMax', 1); v[0] = min(1, max(0, (spd-a)/(b-a))); s.C[int(o['m_nOutControlPointNumber'])] = v
            elif c == 'C_OP_SetControlPointFieldToScalarExpression': k = int(o['m_nOutputCP']); v = s.cp(k).copy(); v[int(o.get('m_nOutVectorField', 0))] = E_[q(o.get('m_nExpression', 'SCALAR_EXPRESSION_ADD'))[18:]](pf(o['m_flInput1'], s), pf(o['m_flInput2'], s)); s.C[k] = v
            elif c == 'C_OP_SetControlPointToVectorExpression':
                a, b = pv(o['m_vInput1'], s), pv(o['m_vInput2'], s); e = q(o.get('m_nExpression', 'VECTOR_EXPRESSION_ADD'))[18:]; v = a+(b-a)*pf(o['m_flLerp'], s) if e == 'LERP' else E_[e](a, b)
                if o.get('m_bNormalizedOutput') == 'true': v = v/max(1e-6, np.linalg.norm(v))
                s.C[int(o['m_nOutputCP'])] = v
            elif c == 'C_OP_DistanceBetweenCPsToCP': d = np.linalg.norm(s.cp(int(o.get('m_nStartCP', 0)))-s.cp(int(o.get('m_nEndCP', 1)))); a, b = n_(o, 'm_flInputMin', 0), n_(o, 'm_flInputMax', 128); s.C[int(o['m_nOutputCP'])] = np.array([min(1, max(0, (d-a)/(b-a))), 0, 0])
            else: raise ValueError(c)
        born = 0
        for o in s.r['m_Emitters']:
            if 'm_nEventType' in o and 'USER_1' in o['m_nEventType']: s.ev += [s.cp(20).copy()]*len(s.up.fired); continue
            if cur(o) == 'C_OP_InstantaneousEmitter': born += 0 if s.once else int(pf(o['m_nParticlesToEmit'], s)); s.once = True
            elif s.age >= pf(o['m_flStartTime'], s):
                s.acc += pf(o['m_flEmitRate'], s)*dt; k = int(s.acc); s.acc -= k; born += min(k, int(s.r['m_nMaxParticles'])-len(s.P))
        s.fired = []
        if s.name.endswith('_pull'): s.age += dt; return
        for _ in range(born):
            p = {'age': 0., 0: np.zeros(3), 17: np.zeros(3), 'life': 1., 'r': 1., 'ev': False}; i = len(s.P); N = max(born, 1)
            for o in s.r['m_Initializers']:
                c = cur(o)
                if c == 'C_INIT_InitFloat': k = int(o.get('m_nOutputField', 3)); v = pf(o['m_InputValue'], s, p, i, N); p.update({'life': v} if k == 1 else {'r': v} if k == 3 else {})
                elif c == 'C_INIT_CreateWithinSphereTransform': a = rnd.uniform(0, 2*math.pi); z = pf(o.get('m_fRadiusMax', 0), s)*rnd.random()**.5; p[0] = s.cp(int(o['m_TransformInput']['m_nControlPoint']))+[z*math.cos(a), z*math.sin(a), 0]
                elif c == 'C_INIT_PositionOffset': p[0] = p[0]+pv(o['m_OffsetMin'], s)
                elif c == 'C_INIT_PositionPlaceOnGround': assert p[0][2] <= 420; p[0][2] = pf(o['m_flOffset'], s)
                elif c == 'C_INIT_InitVec': p[int(o['m_nOutputField'])] = pv(o['m_InputValue'], s, p)
                else: raise ValueError(c)
            p['r0'] = p['r']; s.P.append(p)
        ops = [o for o in s.r['m_Operators']]
        if any(cur(o) == 'C_OP_Decay' for o in ops): s.P = [p for p in s.P if p['age'] < p['life']]
        for i, p in enumerate(s.P):
            for o in ops:
                c = cur(o); N = len(s.P)
                if c == 'C_OP_SetVec':
                    assert int(o.get('m_nOutputField', 6)) == 0; v = pv(o['m_InputValue'], s, p, i, N)
                    if 'ADD_TO_CURRENT' in o.get('m_nSetMethod', ''): p[0] = p[0]+v
                    else: l = pf(o['m_Lerp'], s, p, i, N) if 'm_Lerp' in o else 1; p[0] = p[0]+(v-p[0])*l
                elif c == 'C_OP_SetFloat': p['r'] = p['r0']*pf(o['m_InputValue'], s, p, i, N)
                elif c == 'C_OP_SetChildControlPoints': s.pub = (int(o['m_nFirstControlPoint']), p[0].copy())
                elif c == 'C_OP_SetUserEvent':
                    v = pf(o['m_flInput'], s, p)
                    if v >= pf(o['m_flRisingEdge'], s) and not p['ev']: p['ev'] = True; s.fired.append(p[0].copy())
                elif c == 'C_OP_PositionLock': p[0] = s.cp(1).copy()
        for k in s.kids:
            k.C.pop(20, None)
            if s.P and hasattr(s, 'pub'): k.C[s.pub[0]] = s.pub[1]
            k.step(spd)
        s.snap = [(p[0].copy(), p['r'], p['age']/p['life']) for p in s.P]
        for p in s.P: p['age'] += dt
        s.age += dt
B = Sys('bex_ball_tendrils'); pos = np.array([0., 0, 52]); th = 0.; v = 0.; out = []; T = 7.
for f in range(int(T*FPS)):
    t = f*dt; want = 450 if t < 1.6 else 800 if t < 4.6 else 0; v += max(-900*dt, min(600*dt, want-v)); w = math.radians(110) if 2.4 < t < 3.3 else -math.radians(110) if 3.6 < t < 4.4 else 0; th += w*dt; pos = pos+np.array([math.cos(th), math.sin(th), 0])*v*dt; B.C[1] = pos.copy(); B.C[3] = np.array([min(1, max(0, (v-10)/390)), 0, 0]); B.step(v)
    out.append({'t': t, 'ball': pos.tolist(), 'th': th, 'w': w, 'v': v, 'aim': B.C[36].tolist(), 'cords': [[[*p[0].tolist(), p['r']] for p in k.kids[0].P] for k in B.kids], 'claw': [[*k.snap[0][0].tolist(), *k.snap[0][1:]] if k.snap else None for k in B.kids], 'hits': [e.tolist() for k in B.kids for e in k.kids[1].ev]})
hold = {}; vis = []; back = []; mx = 0; ang = []
for a in out:
    b = np.array(a['ball']); tips = [c for c in a['claw'] if c and .25 < c[4] < .79]; vis.append((a['t'], len(tips)))
    for c in a['cords']: L = np.linalg.norm(np.array(c)[:, :3]-b, axis=1); mx = max(mx, L.max())
    if a['w'] and a['v'] > 300: d = np.array(a['aim'])-b; ang.append((math.degrees(math.atan2(d[1], d[0])-a['th'])+180) % 360-180)
    for c in tips: back.append((np.array(c[:2])-b[:2])@[math.cos(a['th']), math.sin(a['th'])])
for k in range(len(B.kids)):   # clavado de verdad: la punta no se mueve mientras tira
    g = {}
    for a in out:
        c = a['claw'][k]
        if c and .25 < c[4] < .79: g.setdefault(tuple(np.round(c[:2], 3)), []).append(a['t'])
    hold[k] = [round(max(x)-min(x), 2) for x in g.values()]
mv = [n for t, n in vis if .9 < t < 4.6]; stop = [n for t, n in vis if t > 6.7]
print(f'{FPS:.0f} fps: clavados a la vez {min(mv)}-{max(mv)} (media {np.mean(mv):.1f}); clavadas {[len(h) for h in hold.values()]} segundos {min(map(min, hold.values()))}-{max(map(max, hold.values()))}; largo maximo {mx:.0f}; adelante/atras de la bola {min(back):.0f}..{max(back):.0f}; angulo hacia la curva {min(ang):.0f}..{max(ang):.0f}; golpes {len(out[-1]["hits"])}; quieta {max(stop)}; largo quieta {max(np.linalg.norm(np.array(c)[:, :3]-out[-1]["ball"], axis=1).max() for c in out[-1]["cords"]):.0f}')
if len(sys.argv) > 3: json.dump(out, open(sys.argv[3], 'w'))
