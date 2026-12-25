"""Efectos: los de Viscous con los colores de Bex, mas el tentaculo del golpe, el bicho de la primera, el charco con tentaculos y los brazos que tiran de la bola.
Trae de Dota los estallidos de Bex. build_effects.py <F:/wr-toolchain>"""
import sys, os, re, glob, json, colorsys, subprocess; from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); FX = HERE+'/../assets/fx'; DL = FX+'/deadlock/'; V_ = 'particles/abilities/viscous/'; W_ = 'particles/weapon_fx/viscous/'; ME = 'particles/abilities/melee/viscous/'; OUT = 'particles/bexbogg/'; SCALE = .5
HEAD = '<!-- kv3 encoding:text:version{e21c7f3c-8a33-41c5-9977-a76d3a32aa0d} format:%s -->\n'; F65 = 'vpcf65:version{48e806a9-c210-4cd8-811a-38b5ef63b195}'
TOK = re.compile(r'\s+|//[^\n]*|<!--.*?-->|(resource:"[^"]*"|"(?:[^"\\]|\\.)*"|[\[\]{}=,]|[^\s\[\]{}=,]+)', re.S)
def parse(t):
    T = [m.group(1) for m in TOK.finditer(t) if m.group(1)]; i = 0
    def val():
        nonlocal i; c = T[i]; i += 1
        if c == '{':
            d = {}
            while T[i] != '}':
                k = T[i]; assert T[i+1] == '=', T[i:i+4]; i += 2; d[k] = val()
                if T[i] == ',': i += 1
            i += 1; return d
        if c == '[':
            l = []
            while T[i] != ']':
                l.append(val())
                if T[i] == ',': i += 1
            i += 1; return l
        return c
    return val()
def text(v, n=0):
    p = '\t'*n
    if isinstance(v, dict): return '{\n'+''.join(f'{p}\t{k} = {text(b, n+1)}\n' for k, b in v.items())+p+'}'
    if isinstance(v, list): return '[ '+', '.join(v)+' ]' if all(isinstance(x, str) for x in v) else '[\n'+''.join(f'{p}\t{text(b, n+1)},\n' for b in v)+p+']'
    return v
def walk(v, f):
    if isinstance(v, dict):
        for k in list(v): v[k] = f(k, v[k], v); walk(v[k], f)
    elif isinstance(v, list): [walk(x, f) for x in v]
num = lambda s: isinstance(s, str) and re.fullmatch(r'-?\d+(\.\d+)?(e-?\d+)?', s) is not None
def mul(v, k): return [mul(x, k) for x in v] if isinstance(v, list) else {a: mul(b, k) if a in ('m_flLiteralValue', 'm_flRandomMin', 'm_flRandomMax', 'm_flOutput0', 'm_flOutput1', 'm_vLiteralValue') else b for a, b in v.items()} if isinstance(v, dict) else f'{float(v)*k:.6g}' if num(v) else v
DLL = set(json.load(open(FX+'/ops.json')))   # operaciones que conoce Deadlock
def bad(x): return isinstance(x, dict) and re.match(r'"C_(OP|INIT)_', x.get('_class', '')) and x['_class'].strip('"') not in DLL
LOST = set()
def tone(r, g, b):
    """verde de Viscous -> lima de Bogg; lo oscuro tira a verde azulado, como su carne"""
    h, s, v = colorsys.rgb_to_hsv(r/255, g/255, b/255); d = h*360
    if s < .15 or not 75 <= d <= 190: return r, g, b
    h = 76+(d-75)*.12 if v > .42 else 135+(d-75)*.15; q = colorsys.hsv_to_rgb(h/360, min(1, s*1.02), min(1, v*1.08)); return tuple(round(c*255) for c in q)
def recolor(k, v, o):
    if 'olor' in k and isinstance(v, list) and len(v) in (3, 4) and all(num(x) and '.' not in x for x in v): return [str(c) for c in tone(*map(int, v[:3]))]+v[3:]
    return v
# ---- efectos de Dota
LEN = re.compile(r'm_flConstantRadius$|m_fRadius(Min|Max)$|m_flRadius(Min|Max)$|m_vecOutput(Min|Max)$|m_LocalCoordinateSystemSpeed(Min|Max)$|m_fSpeed(Min|Max)$|m_flInitialSpeed(Min|Max)$|m_Gravity$|m_(Max|Min)Force$|m_Offset(Min|Max)$|m_flRange$|m_flMaxLength$|m_flMinLength$|m_flTextureVWorldSize$|m_vecVelocity\w*|m_fForceAmount$|m_cubeWidth$|m_cutoffRadius$|m_renderRadius$|m_flMaxVelocity$')
BLOB = 'materials/particle/blobs/viscous_blob_transluscent.vmat'; DONE = {}; HD45 = {}
def port(name, cp, scale, tag, skip=()):
    key = name+tag
    if key in DONE: return OUT+key+'.vpcf'
    DONE[key] = None; s = open(f'{FX}/dota/{name}.vpcf', encoding='utf8').read().replace('materials/particles/light_flare/light_glow_01.vtex', 'materials/particle/particle_glow_08.vtex'); r = parse(s); HD45[key] = re.search(r'format:(\S+) -->', s).group(1)
    for k in ('m_controlPointConfigurations', 'm_NamedValueLocals', 'm_bEnableNamedValues', 'm_NamedValueDomain'): r.pop(k, None)
    def keep(x):
        if bad(x): LOST.add(x['_class']); return False
        if not isinstance(x, dict): return True
        if x.get('_class') == '"C_OP_RenderCables"': return False   # el material es de Dota; las sogas hacen lo mismo
        c = x.get('m_ChildRef', ''); n = os.path.basename(c.split('"')[1])[:-5] if '"' in c else ''
        return not n or (os.path.exists(f'{FX}/dota/{n}.vpcf') and n not in skip)
    def f(k, v, o):
        if isinstance(v, list): v = [x for x in v if keep(x)]
        if k == 'm_ChildRef': return 'resource:"%s"' % port(os.path.basename(v.split('"')[1])[:-5], cp, scale, tag, skip)
        if k == 'm_nVectorComponent' and num(o.get('m_nControlPoint', '')) and o.get('m_nType') == '"PF_TYPE_CONTROL_POINT_COMPONENT"' and int(o['m_nControlPoint']) in RAD: return '0'
        if re.search(r'ControlPoint|CP', k) and num(v) and int(float(v)) in cp and 'Snapshot' not in k: return str(cp[int(float(v))])
        if LEN.match(k): return mul(v, scale)
        if k == 'm_InputValue' and o.get('_class') == '"C_INIT_InitFloat"' and o.get('m_nOutputField', '3') == '3' and o.get('m_nSetMethod', '') == '' and not (isinstance(v, dict) and 'CONTROL_POINT' in v.get('m_nType', '')): return mul(v, scale)
        if isinstance(v, str) and v.startswith('resource:') and '/bex/' in v and v.endswith('.vmat"'): return f'resource:"{BLOB}"'
        return v
    RAD = {2, *[b for a, b in cp.items() if a == 2]}
    if 'm_PreEmissionOperators' in r: r['m_PreEmissionOperators'] = [x for x in r['m_PreEmissionOperators'] if keep(x)]
    walk(r, f); r.pop('m_Notes', None); DONE[key] = r; return OUT+key+'.vpcf'
# ---- piezas propias
def L(x): return {'m_nType': '"PF_TYPE_LITERAL"', 'm_nMapType': '"PF_MAP_TYPE_DIRECT"', 'm_flLiteralValue': str(float(x))}
def R(a, b): return {'m_nType': '"PF_TYPE_RANDOM_UNIFORM"', 'm_nMapType': '"PF_MAP_TYPE_DIRECT"', 'm_flRandomMin': str(float(a)), 'm_flRandomMax': str(float(b)), 'm_nRandomMode': '"PF_RANDOM_MODE_CONSTANT"'}
def CP(n, m): return {'m_nType': '"PF_TYPE_CONTROL_POINT_COMPONENT"', 'm_nMapType': '"PF_MAP_TYPE_MULT"', 'm_nControlPoint': str(n), 'm_nVectorComponent': '0', 'm_flMultFactor': str(float(m))}
def CPR(n, a, b, c, d): return {'m_nType': '"PF_TYPE_CONTROL_POINT_COMPONENT"', 'm_nMapType': '"PF_MAP_TYPE_REMAP"', 'm_nControlPoint': str(n), 'm_nVectorComponent': '0', 'm_nInputMode': '"PF_INPUT_MODE_CLAMPED"', 'm_flInput0': str(a), 'm_flInput1': str(b), 'm_flOutput0': str(c), 'm_flOutput1': str(d)}
def CV(src, *p):
    sl = [(p[i+1][1]-p[i][1])/max(p[i+1][0]-p[i][0], 1e-6) for i in range(len(p)-1)]
    return {'m_nType': f'"PF_TYPE_{src}"', 'm_nMapType': '"PF_MAP_TYPE_CURVE"', 'm_nInputMode': '"PF_INPUT_MODE_CLAMPED"', 'm_Curve': {'m_spline': [{'x': str(float(x)), 'y': str(float(y)), 'm_flSlopeIncoming': f'{sl[max(i-1, 0)]:.5f}', 'm_flSlopeOutgoing': f'{sl[min(i, len(sl)-1)]:.5f}'} for i, (x, y) in enumerate(p)], 'm_tangents': [{'m_nIncomingTangent': '"CURVE_TANGENT_LINEAR"', 'm_nOutgoingTangent': '"CURVE_TANGENT_LINEAR"'} for _ in p], 'm_vDomainMins': [str(float(p[0][0])), str(float(min(y for _, y in p)))], 'm_vDomainMaxs': [str(float(p[-1][0])), str(float(max(y for _, y in p)))]}}
def op(c, **k): return {'_class': f'"{c}"', **{('m_'+a): b for a, b in k.items()}}
def cpt(n): return {'m_nType': '"PT_TYPE_CONTROL_POINT"', 'm_nControlPoint': str(n)}
ini = lambda f, v, **k: op('C_INIT_InitFloat', InputValue=v, nOutputField=str(f), **k); SM = '"PARTICLE_SET_SCALE_INITIAL_VALUE"'; EC = '"PARTICLE_ENDCAP_ENDCAP_ON"'
def lit(*v): return {'m_nType': '"PVEC_TYPE_LITERAL"', 'm_vLiteralValue': [str(float(x)) for x in v]}
def system(n, emit, init, ops, model, orientz=True, pre=(), maxp=None, **rk):
    return {'_class': '"CParticleSystemDefinition"', 'm_nBehaviorVersion': '12', 'm_nMaxParticles': str(maxp or n), 'm_bShouldHitboxesFallbackToRenderBounds': 'false', 'm_flConstantRadius': '1.0', **({'m_PreEmissionOperators': list(pre)} if pre else {}), 'm_Emitters': emit, 'm_Initializers': init, 'm_Operators': ops,
            'm_Renderers': [op('C_OP_RenderModels', ModelList=[{'m_model': f'resource:"{model}"'}], **({'bOrientZ': 'true'} if orientz else {}), bAnimated='true', bForceLoopingAnimation='true', modelInput={}, bAcceptsDecals='false', **rk)]}
burst = lambda n, t=0: [op('C_OP_InstantaneousEmitter', nParticlesToEmit=L(n), **({'flStartTime': L(t)} if t else {}))]
sphere = lambda cp=0, **k: op('C_INIT_CreateWithinSphereTransform', TransformInput=cpt(cp), **k)
TEN, ARM, BLO = 'models/bexbogg/tendrils.vmdl', 'models/bexbogg/arms.vmdl', 'models/bexbogg/bloblet.vmdl'; YAW = ini(12, R(0, 360)); flat = ['1.0', '1.0', '0.0']; NEW = {}
# tentaculos que asoman un momento donde estalla (la primera de Bex los deja clavados en el piso)
def sprout(n, life, cp, spread, r0, r1, t=0): return system(n, burst(n, t), [ini(1, R(life*.85, life*1.1)), sphere(cp, fRadiusMax=CP(1 if cp == 0 else 2, spread), vecDistanceBias=flat), YAW, ini(3, R(r0, r1))], [op('C_OP_Decay'), op('C_OP_SetFloat', InputValue=CV('PARTICLE_AGE_NORMALIZED', (0, 0), (.14, 1.12), (.22, 1), (.78, 1), (1, 0)), nSetMethod=SM)], TEN)
NEW['bex_horrors_sprout'] = sprout(5, 1.3, 0, .62, .75, 1.15, .06); NEW['bex_horrors_sprout_small'] = sprout(2, .7, 0, .3, .45, .65)
# charco: tentaculos chicos que quedan retorciendose mientras dura
NEW['bex_puddle_tendrils'] = system(6, burst(6), [ini(1, L(1)), sphere(0, fRadiusMin=CP(1, .25), fRadiusMax=CP(1, .82), vecDistanceBias=flat), YAW, ini(3, R(.42, .72))], [op('C_OP_InterpolateRadius', flEndTime=L(.35), flStartScale=L(0)), op('C_OP_LerpEndCapScalar', nFieldOutput='3', flOutput=L(0), flLerpTime=L(.4), nOpEndCapState=EC), op('C_OP_EndCapTimedDecay', flDecayTime=L(.4))], TEN)
# aviso del golpe
NEW['bex_punch_telegraph_tendrils'] = system(3, burst(3), [ini(1, L(.78)), sphere(0, fRadiusMax=CP(2, .5), vecDistanceBias=flat), op('C_INIT_NormalAlignToCP', transformInput=cpt(1)), YAW, ini(3, CP(2, .0066))], [op('C_OP_Decay'), op('C_OP_SetFloat', InputValue=CV('PARTICLE_AGE_NORMALIZED', (0, 0), (.45, .75), (.9, 1.1), (1, 0)), nSetMethod=SM)], TEN)
# bicho en vuelo
NEW['bex_horror_projectile'] = system(1, burst(1), [ini(1, L(1)), sphere(0), ini(3, L(1.55))], [op('C_OP_PositionLock', TransformInput=cpt(0), bLockRot='true'), op('C_OP_RemapTransformOrientationToRotations', TransformInput=cpt(0), bUseQuat='true', bWriteNormal='true'), op('C_OP_InterpolateRadius', flEndTime=L(.12), flStartScale=L(.3)), op('C_OP_Decay', nOpEndCapState=EC)], BLO, orientz=False)
# brazos de la bola: miran hacia donde rueda; quieta se encogen, rapida se estiran y tiran
NEW['bex_ball_arms'] = system(1, burst(1), [ini(1, L(1)), sphere(1), ini(3, L(1))], [op('C_OP_PositionLock', TransformInput=cpt(1), bLockRot='true'), op('C_OP_RemapTransformOrientationToRotations', TransformInput=cpt(5), bUseQuat='true', bWriteNormal='true'), op('C_OP_SetFloat', InputValue=CPR(3, .05, .7, .62, 1.0), nOutputField='3'), op('C_OP_EndCapTimedDecay', flDecayTime=L(.1))], ARM, orientz=False, pre=[op('C_OP_SetControlPointOrientationToCPVelocity', nCPInput='1', nCPOutput='5')])
def load(p): s = open(DL+p, encoding='utf8').read().replace('materials/particles/light_flare/light_glow_01.vtex', 'materials/particle/particle_glow_08.vtex'); r = parse(s); walk(r, recolor); return r, re.search(r'format:(\S+) -->', s).group(1)
def child(r, *paths): r.setdefault('m_Children', []).extend({'m_ChildRef': f'resource:"{p}"'} for p in paths)
def drop(r, *names): r['m_Children'] = [c for c in r['m_Children'] if not any(c['m_ChildRef'].endswith(f'/{n}.vpcf"') for n in names)]
ROOTS = [V_+x for x in 'goo_grenade_explode goo_grenade_skip viscous_ball_ground_impact viscous_ball_hero_impact viscous_ball_wall_impact viscous_bowling_ball_air_jump viscous_bowling_direction viscous_bowling_explode viscous_bowling_trail viscous_bowling_transform_start viscous_goo_puddle viscous_portal_cast viscous_portal_punch_preview viscous_projectile viscous_puddle_punch_directional viscous_puddle_punch_telegraph viscous_punch_debuff viscous_restorative_goo_end viscous_restorative_goo_healing viscous_restorative_goo_start viscous_slow_debuff viscous_sticky_grenade_debuff viscous_sticky_grenade_projectile viscous_symbiosis_buff viscous_symbiosis_pickup'.split()]+[W_+x for x in 'viscous_muzzle_flash viscous_projectile_alt viscous_projectile_alt_firing viscous_projectile_alt_impact viscous_tracer_impact_basic viscous_chargeup_firing'.split()]+[ME+x for x in 'viscous_melee_heavy_activate_charge viscous_melee_impact_heavy viscous_melee_swing_heavy'.split()]
def build():
    par = {}; todo = [x+'.vpcf' for x in ROOTS]
    while todo:
        p = todo.pop()
        if p in par: continue
        r, hd = load(p); n = os.path.basename(p)[:-5]
        if n == 'viscous_puddle_punch_directional_model_alembic':   # el puno pasa a ser el tentaculo del cetro
            for x in r['m_Initializers']:
                if x['_class'] == '"C_INIT_InitFloat"' and x.get('m_nOutputField') == '1': x['m_InputValue'] = L(1.2)
                if x['_class'] == '"C_INIT_InitFloat"' and 'm_nOutputField' not in x: x['m_InputValue'] = CP(2, 1/157.48)
            r['m_Operators'] = [op('C_OP_Decay'), op('C_OP_SetFloat', InputValue=CV('PARTICLE_AGE_NORMALIZED', (0, 0), (1, 36)), nOutputField='18')]; m = r['m_Renderers'][0]; [m.pop(k, None) for k in ('m_vecComponentScale', 'm_hOverrideMaterial', 'm_vecColorScale', 'm_bDisableShadows')]
        if n == 'viscous_puddle_punch_directional': child(r, port('bex_cosmic_horrors_impact_bits', {}, SCALE, '_punch'))
        if n == 'viscous_puddle_punch_telegraph': child(r, OUT+'bex_punch_telegraph_tendrils.vpcf')
        if n == 'goo_grenade_explode': child(r, port('bex_cosmic_horrors_impact', {2: 1}, SCALE, '_q'), OUT+'bex_horrors_sprout.vpcf')
        if n == 'goo_grenade_skip': child(r, port('bex_cosmic_horrors_impact_bits', {2: 1}, SCALE, '_q'), OUT+'bex_horrors_sprout_small.vpcf')
        if n == 'viscous_goo_puddle': child(r, OUT+'bex_puddle_tendrils.vpcf')
        if n == 'viscous_sticky_grenade_projectile': drop(r, 'viscous_sticky_grenade_projectile_blob', 'viscous_sticky_grenade_projectile_twist_02'); child(r, OUT+'bex_horror_projectile.vpcf', port('bex_cosmic_horrors_projectile_blobs', {3: 0}, SCALE, '_fly'))
        if n == 'viscous_bowling_trail': child(r, OUT+'bex_ball_arms.vpcf')
        if n in ('viscous_bowling_explode', 'viscous_bowling_transform_start'): child(r, port('bex_rollingmass_destroy_ground_blobs', {}, SCALE, ''))
        if n == 'viscous_melee_heavy_activate_charge': drop(r, 'viscous_melee_heavy_activate_charge_anvil_model')   # el martillo es el propio Bogg
        par[p] = HEAD % hd+text(r); todo += [c['m_ChildRef'].split('"')[1] for c in r.get('m_Children', []) if isinstance(c, dict) and os.path.exists(DL+c['m_ChildRef'].split('"')[1])]
    par.update({OUT+k+'.vpcf': HEAD % F65+text(v) for k, v in NEW.items()}); par.update({OUT+k+'.vpcf': HEAD % HD45[k]+text(v) for k, v in DONE.items()}); return par
if __name__ == '__main__':
    par = build(); tool = sys.argv[1]; C = tool+'/content/dota_addons/bx_deadlock_build/'; ref = {x for v in par.values() for x in re.findall(r'resource:"([^"]+)"', v)}; dl = {l.split()[0].lower() for l in open(HERE+'/../assets/trabajo/dl.txt', errors='replace') if l.strip()}
    need = sorted(x for x in ref if x not in par and x.lower()+'_c' not in dl and 'models/bexbogg' not in x); json.dump(need, open(FX+'/traer.json', 'w')); print(len(par), 'efectos;', len(DONE), 'de Dota;', 'operaciones sin equivalente:', sorted(LOST), '\na traer:', need)
    for f, v in par.items(): os.makedirs(os.path.dirname(C+f), exist_ok=True); open(C+f, 'w', encoding='utf8').write(v)
    rc = tool+'/game/bin/win64/resourcecompiler.exe'
    def comp(f): r = subprocess.run([rc, '-f', '-i', os.path.normpath(C+f)], capture_output=True, text=True, errors='replace').stdout; return f, 'OK: 1 compiled' in r, [l[:200] for l in r.split('\n') if re.search('error|unknown|warn', l, re.I)][:3]
    with ThreadPoolExecutor(6) as ex: R_ = list(ex.map(comp, par))
    print(sum(o for _, o, _ in R_), 'de', len(R_), 'compilados'); [print(f, o, l) for f, o, l in R_ if not o or l][:15]
