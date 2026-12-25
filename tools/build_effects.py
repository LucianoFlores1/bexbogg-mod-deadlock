"""Efectos: los de Viscous con los colores de Bex, mas el tentaculo del golpe, el bicho de la primera, el charco con tentaculos y los que tiran de la bola.
Trae de Dota los estallidos de Bex. build_effects.py <F:/wr-toolchain> [solo los que coincidan]"""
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
    walk(r, f); r.pop('m_Notes', None); [o.pop('m_nHSVShiftControlPoint', None) for o in r.get('m_Renderers', [])];   # tinte por punto de control que Deadlock no manda
    DONE[key] = r; return OUT+key+'.vpcf'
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
TEN, BLO = 'models/bexbogg/tendrils.vmdl', 'models/bexbogg/bloblet.vmdl'; YAW = ini(12, R(0, 360)); flat = ['1.0', '1.0', '0.0']; NEW = {}
# tentaculos que asoman un momento donde estalla (la primera de Bex los deja clavados en el piso)
def sprout(n, life, cp, spread, r0, r1, t=0): return system(n, burst(n, t), [ini(1, R(life*.85, life*1.1)), sphere(cp, fRadiusMax=CP(1 if cp == 0 else 2, spread), vecDistanceBias=flat), YAW, ini(3, R(r0, r1))], [op('C_OP_Decay'), op('C_OP_SetFloat', InputValue=CV('PARTICLE_AGE_NORMALIZED', (0, 0), (.14, 1.12), (.22, 1), (.78, 1), (1, 0)), nSetMethod=SM)], TEN)
NEW['bex_horrors_sprout'] = sprout(5, 1.3, 0, .62, .75, 1.15, .06); NEW['bex_horrors_sprout_small'] = sprout(2, .7, 0, .3, .45, .65)
# charco: tentaculos chicos que quedan retorciendose mientras dura
NEW['bex_puddle_tendrils'] = system(6, burst(6), [ini(1, L(1)), sphere(0, fRadiusMin=CP(1, .25), fRadiusMax=CP(1, .82), vecDistanceBias=flat), YAW, ini(3, R(.42, .72))], [op('C_OP_InterpolateRadius', flEndTime=L(.35), flStartScale=L(0)), op('C_OP_LerpEndCapScalar', nFieldOutput='3', flOutput=L(0), flLerpTime=L(.4), nOpEndCapState=EC), op('C_OP_EndCapTimedDecay', flDecayTime=L(.4))], TEN)
# bicho en vuelo
NEW['bex_horror_projectile'] = system(1, burst(1), [ini(1, L(1)), sphere(0), ini(3, L(1.55))], [op('C_OP_PositionLock', TransformInput=cpt(0), bLockRot='true'), op('C_OP_RemapTransformOrientationToRotations', TransformInput=cpt(0), bUseQuat='true', bWriteNormal='true'), op('C_OP_InterpolateRadius', flEndTime=L(.12), flStartScale=L(.3)), op('C_OP_Decay', nOpEndCapState=EC)], BLO, orientz=False)
# tentaculos de la bola, como la Masa Aullante de Dota: salen disparados hacia donde dobla, se clavan en el piso (quedan quietos en el mundo), tiran mientras la bola llega y se sueltan
CABLE = 'models/bexbogg/bx_cable_____________________________.vmat'; SIDE = [-60, 120, -140, 60, 5]; NT = len(SIDE); LAG = .15; TURN = 6.; AGE = {'m_nType': '"PF_TYPE_COLLECTION_AGE"', 'm_nMapType': '"PF_MAP_TYPE_MULT"', 'm_flMultFactor': '1.0'}
def fld(v, c): return {**v, 'm_nVectorComponent': str(c)}
def cpv(n, *k): return {'m_nType': '"PVEC_TYPE_CP_VALUE"', 'm_nControlPoint': str(n), 'm_vCPValueScale': [str(float(x)) for x in (k*3 if len(k) == 1 else k or (1, 1, 1))]}
def comps(*v): return {'m_nType': '"PVEC_TYPE_FLOAT_COMPONENTS"', **{'m_FloatComponent'+a: x if isinstance(x, dict) else L(x) for a, x in zip('XYZ', v)}}
def attr(n): return {'m_nType': '"PVEC_TYPE_PARTICLE_VECTOR"', 'm_nVectorAttribute': str(n), 'm_vVectorAttributeScale': ['1.0', '1.0', '1.0']}
def vex(e, out, a, b, **k): return op('C_OP_SetControlPointToVectorExpression', nExpression=f'"VECTOR_EXPRESSION_{e}"', nOutputCP=str(out), vInput1=a, vInput2=b, **k)
def sex(e, out, c, a, b): return op('C_OP_SetControlPointFieldToScalarExpression', nExpression=f'"SCALAR_EXPRESSION_{e}"', nOutputCP=str(out), nOutVectorField=str(c), flInput1=a, flInput2=b)
FIRST = CV('COLLECTION_AGE', (0, 1), (.03, 1), (.04, 0), (1, 0))   # el primer instante no hay pasado: se copia tal cual
# cerebro. 12 = reloj (paso, hora, cuanto se acerca el rastro); 30 y 31 = donde estaba la bola hace un momento; de ahi sale hacia donde dobla (34) y el punto donde clavar (36); 13 = cuantos por segundo
BRAIN = [op('C_OP_RemapSpeedtoCP', nOutControlPointNumber='6', flInputMin='100.0', flInputMax='900.0'), sex('SUBTRACT', 12, 0, AGE, fld(CP(12, 1), 1)), sex('INPUT_1', 12, 1, AGE, L(1)), sex('MAX', 12, 2, CPR(12, 0, LAG, 0, 1), FIRST),
         vex('LERP', 30, cpv(30), cpv(1), flLerp=fld(CP(12, 1), 2)), vex('LERP', 31, cpv(31), cpv(30), flLerp=fld(CP(12, 1), 2)), vex('SUBTRACT', 32, cpv(1), cpv(30)), vex('SUBTRACT', 33, cpv(30), cpv(31)),
         vex('SUBTRACT', 34, cpv(32, 1+TURN, 1+TURN, 0), cpv(33, TURN, TURN, 0), bNormalizedOutput='true'), vex('MUL', 35, cpv(34), comps(*[CPR(6, 0, 1, 170, 460)]*3)), vex('ADD', 36, cpv(1), cpv(35)), sex('MUL', 13, 0, CPR(6, 0, 1, 1.02, 1.78), CPR(3, .06, .14, 0, 1))]
quiet = system(1, burst(1), [ini(1, L(1)), sphere(1)], [op('C_OP_PositionLock', TransformInput=cpt(1), bLockRot='true'), op('C_OP_EndCapTimedDecay', flDecayTime=L(.12))], '', pre=BRAIN); quiet.pop('m_Renderers'); quiet['m_Children'] = [{'m_ChildRef': f'resource:"{OUT}bex_ball_tendril_{i}.vpcf"'} for i in range(NT)]; NEW['bex_ball_tendrils'] = quiet
AN = 'PARTICLE_AGE_NORMALIZED'; HIT = .24; OFF = .80
for i in range(NT):
    t = system(1, [op('C_OP_ContinuousEmitter', flEmitRate=CP(13, 1), flStartTime=L(.25+.18*i), nOpEndCapState='"PARTICLE_ENDCAP_ENDCAP_OFF"')],
        [ini(1, CPR(6, 0, 1, .85, .485)), sphere(38, fRadiusMax=L(45), vecDistanceBias=flat), op('C_INIT_PositionOffset', OffsetMin=lit(0, 0, 110), OffsetMax=lit(0, 0, 110)), op('C_INIT_PositionPlaceOnGround', flOffset=L(1), flMaxTraceLength=L(420), CollisionGroupName='"DEBRIS"', bSetNormal='true', nTraceMissBehavior='"PARTICLE_TRACE_MISS_BEHAVIOR_KILL"'), op('C_INIT_InitVec', InputValue=attr(0), nOutputField='17'), ini(3, R(.30, .40)), YAW],
        [op('C_OP_Decay'), op('C_OP_SetVec', InputValue=attr(17), nOutputField='0'), op('C_OP_SetVec', InputValue=cpv(1), nOutputField='0', Lerp=CV(AN, (0, 1), (.06, .86), (.14, .38), (.20, .08), (HIT, 0), (OFF, 0), (.87, .22), (.94, .72), (1, 1))),
         op('C_OP_SetVec', InputValue=comps(0, 0, CV(AN, (0, 0), (.07, 48), (.13, 62), (.19, 40), (HIT, 0), (OFF, 0), (.88, 34), (.95, 20), (1, 0))), nOutputField='0', nSetMethod='"PARTICLE_SET_ADD_TO_CURRENT_VALUE"'),
         op('C_OP_SetFloat', InputValue=CV(AN, (0, 0), (.20, 0), (.27, 1.3), (.34, 1), (OFF, 1), (.88, 0), (1, 0)), nSetMethod=SM), op('C_OP_SetChildControlPoints', nFirstControlPoint='20', nNumControlPoints='1'),
         op('C_OP_SetUserEvent', flInput=CV(AN, (0, 0), (HIT, 1), (1, 1)), flRisingEdge=L(.9), nRisingEventType='"PARTICLE_EVENT_TYPE_MASK_USER_1"'), op('C_OP_EndCapTimedDecay', flDecayTime=L(.12))], TEN, pre=[vex('INPUT_1', 20, cpv(1), cpv(1)), vex('CROSSPRODUCT', 37, lit(0, 0, SIDE[i]), cpv(34)), vex('ADD', 38, cpv(36), cpv(37))])
    t['m_Children'] = [{'m_ChildRef': f'resource:"{OUT}{n}.vpcf"'} for n in ('bex_ball_tendril_cord', 'bex_howling_mass_tendril_target_ground_bits_pull', 'bex_howling_mass_tendril_target_puddle_pull')]; NEW[f'bex_ball_tendril_{i}'] = t
# la carne entre la bola (1) y la punta (20): curva de tres puntos, con el del medio (22) levantado, abierto hacia su lado y siempre un poco atrasado, para que latiguee al salir y se enderece al tirar; larga se afina, corta engorda
NP = 12; ff = [i/(NP-1) for i in range(NP)]; NN = 'PARTICLE_NUMBER_NORMALIZED'
cord = system(NP, burst(NP), [ini(1, L(1)), sphere(1), ini(3, CV(NN, (0, 10.5), (.2, 8), (.45, 5.2), (.75, 4.6), (.92, 6.6), (1, 4.2)))],
    [op('C_OP_SetVec', InputValue=cpv(1), nOutputField='0'), op('C_OP_SetVec', InputValue=cpv(22), nOutputField='0', Lerp=CV(NN, *[(f, 2*f/(1+f)) for f in ff])), op('C_OP_SetVec', InputValue=cpv(20), nOutputField='0', Lerp=CV(NN, *[(f, f*f) for f in ff])),
     op('C_OP_SetFloat', InputValue=CPR(25, 0, 1, 1.3, .8), nSetMethod=SM), op('C_OP_EndCapTimedDecay', flDecayTime=L(.12))], '',
    pre=[sex('MAX', 23, 0, CPR(12, 0, .06, 0, 1), FIRST), vex('SUBTRACT', 24, cpv(20), cpv(1)), vex('LERP', 21, cpv(21), cpv(24), flLerp=CP(23, 1)), op('C_OP_DistanceBetweenCPsToCP', nStartCP='1', nEndCP='20', nOutputCP='25', flInputMin='60.0', flInputMax='400.0'),
         vex('MUL', 27, cpv(37, .28), comps(*[CP(25, 1)]*3)), vex('ADD', 28, cpv(21, .5), cpv(27)), vex('ADD', 29, cpv(28), comps(0, 0, CP(25, 62))), vex('ADD', 22, cpv(1), cpv(29))])
cord['m_Renderers'] = [op('C_OP_RenderCables', hMaterial=f'resource:"{CABLE}"', nTextureRepetitionMode='"TEXTURE_REPETITION_PATH"', flTextureRepeatsPerSegment=L(4), bDrawCableCaps='true', nMinTesselation='2')]; NEW['bex_ball_tendril_cord'] = cord
def splashes():
    """las gotas y el charquito de Dota donde se clava la punta"""
    a, b = [port('bex_howling_mass_tendril_target_'+n, {1: 20, 3: 20}, SCALE, '_pull', ('bex_cosmic_horrors_impact_bits_puddle', 'bex_cosmic_horrors_impact_bits_secondary', 'bex_cosmic_horrors_impact_bits_trail', 'bex_cosmic_horrors_impact_bits_flare')) for n in ('ground_bits', 'puddle')]
    b_, p_ = [DONE[os.path.basename(x)[:-5]] for x in (a, b)]; b_['m_ConstantColor'] = ['150', '190', '60', '255']; b_['m_nMaxParticles'] = '16'; b_['m_Emitters'][0]['m_nParticlesToEmit'] = L(7); b_['m_Initializers'] = [x for x in b_['m_Initializers'] if x['_class'] not in ('"C_INIT_InitVec"', '"C_INIT_VelocityRandom"')]+[op('C_INIT_VelocityRandom', LocalCoordinateSystemSpeedMin=lit(0, 0, 120), LocalCoordinateSystemSpeedMax=lit(0, 0, 340))]
    for x in p_['m_Initializers']: [x.pop(k) for k in list(x) if k.startswith('m_LocalCoordinateSystemSpeed')]
def load(p): s = open(DL+p, encoding='utf8').read().replace('materials/particles/light_flare/light_glow_01.vtex', 'materials/particle/particle_glow_08.vtex'); r = parse(s); walk(r, recolor); return r, re.search(r'format:(\S+) -->', s).group(1)
def child(r, *paths): r.setdefault('m_Children', []).extend({'m_ChildRef': f'resource:"{p}"'} for p in paths)
def drop(r, *names): r['m_Children'] = [c for c in r['m_Children'] if not any(c['m_ChildRef'].endswith(f'/{n}.vpcf"') for n in names)]
ROOTS = [V_+x for x in 'goo_grenade_explode goo_grenade_skip viscous_ball_ground_impact viscous_ball_hero_impact viscous_ball_wall_impact viscous_bowling_ball_air_jump viscous_bowling_direction viscous_bowling_explode viscous_bowling_trail viscous_bowling_transform_start viscous_goo_puddle viscous_portal_cast viscous_portal_punch_preview viscous_projectile viscous_puddle_punch_directional viscous_puddle_punch_telegraph viscous_punch_debuff viscous_restorative_goo_end viscous_restorative_goo_healing viscous_restorative_goo_start viscous_slow_debuff viscous_sticky_grenade_debuff viscous_sticky_grenade_projectile viscous_symbiosis_buff viscous_symbiosis_pickup'.split()]+[W_+x for x in 'viscous_muzzle_flash viscous_projectile_alt viscous_projectile_alt_firing viscous_projectile_alt_impact viscous_tracer_impact_basic viscous_chargeup_firing'.split()]+[ME+x for x in 'viscous_melee_heavy_activate_charge viscous_melee_impact_heavy viscous_melee_swing_heavy'.split()]
GROUND = {'soil': .3, 'debris': .3, 'dust': .25}   # la tierra que revienta el tentaculo del cetro al salir: cuanto dura cada una (en Dota las corta el efecto padre)
def build():
    par = {}; todo = [x+'.vpcf' for x in ROOTS]
    while todo:
        p = todo.pop()
        if p in par: continue
        r, hd = load(p); n = os.path.basename(p)[:-5]
        if n == 'viscous_puddle_punch_directional_model_alembic':   # el puno pasa a ser el tentaculo del cetro
            for x in r['m_Initializers']:
                if x['_class'] == '"C_INIT_InitFloat"' and x.get('m_nOutputField') == '1': x['m_InputValue'] = L(1.4)
                if x['_class'] == '"C_INIT_InitFloat"' and 'm_nOutputField' not in x: x['m_InputValue'] = CP(2, 1/157.48)
            r['m_Operators'] = [op('C_OP_Decay'), op('C_OP_SetFloat', InputValue=CV('PARTICLE_AGE_NORMALIZED', (0, 0), (1, 42)), nOutputField='18')]; m = r['m_Renderers'][0]; [m.pop(k, None) for k in ('m_vecComponentScale', 'm_hOverrideMaterial', 'm_vecColorScale', 'm_bDisableShadows')]
        if n == 'viscous_puddle_punch_directional': child(r, port('bex_cosmic_horrors_impact_bits', {}, SCALE, '_punch'), *[port('tendril_spawn_'+x, {3: 0}, SCALE, '_punch', ('tendril_spawn_soil_b',)) for x in GROUND]); [e.update(m_flEmissionDuration=L(d)) for x, d in GROUND.items() for e in DONE[f'tendril_spawn_{x}_punch']['m_Emitters']]; [DONE[f'tendril_spawn_{x}_punch'].pop(k, None) for x in GROUND for k in ('m_hSnapshot', 'm_nSnapshotControlPoint')]
        if n == 'goo_grenade_explode': child(r, port('bex_cosmic_horrors_impact', {2: 1}, SCALE, '_q'), OUT+'bex_horrors_sprout.vpcf')
        if n == 'goo_grenade_skip': child(r, port('bex_cosmic_horrors_impact_bits', {2: 1}, SCALE, '_q'), OUT+'bex_horrors_sprout_small.vpcf')
        if n == 'viscous_goo_puddle': child(r, OUT+'bex_puddle_tendrils.vpcf')
        if n == 'viscous_sticky_grenade_projectile': drop(r, 'viscous_sticky_grenade_projectile_blob', 'viscous_sticky_grenade_projectile_twist_02'); child(r, OUT+'bex_horror_projectile.vpcf', port('bex_cosmic_horrors_projectile_blobs', {3: 0}, SCALE, '_fly'))
        if n == 'viscous_bowling_trail': splashes(); child(r, OUT+'bex_ball_tendrils.vpcf')
        if n in ('viscous_bowling_explode', 'viscous_bowling_transform_start'): child(r, port('bex_rollingmass_destroy_ground_blobs', {}, SCALE, ''))
        if n == 'viscous_melee_heavy_activate_charge': drop(r, 'viscous_melee_heavy_activate_charge_anvil_model')   # el martillo es el propio Bogg
        par[p] = HEAD % hd+text(r); todo += [c['m_ChildRef'].split('"')[1] for c in r.get('m_Children', []) if isinstance(c, dict) and os.path.exists(DL+c['m_ChildRef'].split('"')[1])]
    par.update({OUT+k+'.vpcf': HEAD % F65+text(v) for k, v in NEW.items()}); par.update({OUT+k+'.vpcf': HEAD % HD45[k]+text(v) for k, v in DONE.items()}); return par
if __name__ == '__main__':
    par = build(); tool = sys.argv[1]; C = tool+'/content/dota_addons/bx_deadlock_build/'; ref = {x for v in par.values() for x in re.findall(r'resource:"([^"]+)"', v)}; dl = {l.split()[0].lower() for l in open(HERE+'/../assets/trabajo/dl.txt', errors='replace') if l.strip()}
    need = sorted(x for x in ref if x not in par and x.lower()+'_c' not in dl and 'models/bexbogg' not in x); json.dump(need, open(FX+'/traer.json', 'w')); print(len(par), 'efectos;', len(DONE), 'de Dota;', 'operaciones sin equivalente:', sorted(LOST), '\na traer:', need)
    for q in glob.glob(C+OUT+'*.vpcf'):   # restos de versiones anteriores
        if OUT+os.path.basename(q) not in par: [os.remove(x) for x in (q, q.replace('/content/', '/game/')+'_c') if os.path.exists(x)]
    for f, v in par.items(): os.makedirs(os.path.dirname(C+f), exist_ok=True); open(C+f, 'w', encoding='utf8').write(v)
    rc = tool+'/game/bin/win64/resourcecompiler.exe'
    def comp(f): r = subprocess.run([rc, '-f', '-i', os.path.normpath(C+f)], capture_output=True, text=True, errors='replace').stdout; return f, 'OK: 1 compiled' in r, [l[:200] for l in r.split('\n') if re.search('error|unknown|warn', l, re.I)][:3]
    with ThreadPoolExecutor(6) as ex: R_ = list(ex.map(comp, [f for f in par if len(sys.argv) < 3 or re.search(sys.argv[2], f)]))
    print(sum(o for _, o, _ in R_), 'de', len(R_), 'compilados'); [print(f, o, l) for f, o, l in R_ if not o or l][:15]
