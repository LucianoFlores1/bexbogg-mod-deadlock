"""Convierte y compila las animaciones con nombre propio (Kelvin queda intacto). build_clips.py <F:/wr-toolchain>  (CLIPS = filtro opcional)"""
import sys, os, re, json, shutil, subprocess
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from retarget import *; from names import new, text, SKEL
HERE = os.path.dirname(os.path.abspath(__file__)); DEC = HERE+'/../assets/dec/'; REF = [c for c in json.load(open(HERE+'/../assets/graph_v1.json'))['c'] if c.endswith('vnmclip')]
def key(c): return ('v_' if '/viscous/' in c else '')+os.path.basename(c)[:-8]
PATH = {key(c): c for c in REF}
D8 = {'n': 0, 'ne': -45, 'e': -90, 'se': -135, 's': 180, 'sw': 135, 'w': 90, 'nw': 45, 'center': None}
def ax(axis, deg): h = np.radians(np.asarray(deg, float))/2; a = np.asarray(axis, float); return np.concatenate([np.sin(h)[..., None]*a, np.cos(h)[..., None]], -1)
def loop(a, cyc=1, t0=0., t1=None):
    d = (t1 or src.dur(a))-t0; return lambda ts: pose(a, t0+((ts/max(ts[-1], 1e-6)*cyc) % 1.)*d if cyc else np.full(len(ts), t0))
def seg(a, t0, t1, out=0, into=0, rest=IDLE):
    """tramo de un clip; into/out: parte del tiempo que tarda en entrar desde el reposo y en volver"""
    def f(ts):
        u = ts/max(ts[-1], 1e-6); o = pose(a, t0+(t1-t0)*u); r = pose(rest, np.zeros(len(ts)))
        if out: o = mix(o, r, ease((u-1+out)/out))
        if into: o = mix(r, o, ease(u/into))
        return o
    return f
def spin(f, w):
    def g(ts):
        o = f(ts)
        for k in list(o):
            if k == 'pel' or k[:2] in ('c_', 'h_', 'p_', 'q_'): continue
            q = w(k)
            if q is not None: o[k] = qmul(np.broadcast_to(q, (len(ts), 4)), o[k])
        return o
    return g
def heading(f, a):   # cadera y piernas hacia el avance, torso y Bogg al frente
    return spin(f, lambda k: ax([0, 1, 0], a*(1. if k.startswith(LEG) else {'spine_0': .7, 'spine_1': .4, 'spine_2': .15}.get(k, 0.))))
def lift(f, y): 
    def g(ts): o = f(ts); o['pel'] = o['pel']+np.stack([ts*0, np.interp(ts/max(ts[-1], 1e-6), *y), ts*0], 1); return o
    return g
def phase(anim, clip):
    """corre la carrera de Dota para que pise con el mismo pie y al mismo tiempo que la del juego"""
    c = Glb(G+clip+'.glb'); u = np.linspace(0, 1, 40, endpoint=False); P = c.fk(*c.sample(None, u*c.dur()))[0]; a = P[:, c.idx['ankle_L'], 2]-P[:, c.idx['ankle_R'], 2]; d = src.dur(anim); P = src.fk(*src.sample(anim, u*d))[0]; b = P[:, src.idx['ankle_L'], 2]-P[:, src.idx['ankle_R'], 2]
    return max(range(40), key=lambda s: ((a-a.mean())*(np.roll(b, -s)-b.mean())).sum())/40
def runner(anim, ph): d = src.dur(anim); return lambda ts: pose(anim, ((ts/max(ts[-1], 1e-6)+ph) % 1.)*d*(1-1e-6))
RUN, WALK = 'bex_run_aggressive', 'bex_run'; RD = .66   # segundos por ciclo (juego .57, Dota .80)
idle, calm = loop(IDLE), loop(CALM); J = {}; IDS = src.dur(IDLE); FLY = 'forcestaff_friendly'; fly = loop(FLY, 1, .55, 1.35)
for k in ('weapon_stand_idle', 'item_stand_idle'): J[k] = (idle, dict(dur=IDS))
for k in ('out_of_combat_idle', 'shopping_idle', 'item_stand_idle'): J[k] = (calm, dict(dur=IDS))
J['item_stand_idle'] = (idle, dict(dur=IDS)); J['v_ui_hero_select'] = (loop('bex_loadout'), dict(dur=src.dur('bex_loadout')))
for k in ('weapon_crouch_idle', 'item_crouch_idle'): J[k] = (idle, dict(legs=True))
J['out_of_combat_crouch_idle'] = (calm, dict(legs=True))
pw, po = phase(RUN, 'weapon_run_n'), phase(WALK, 'out_of_combat_run_n')
for x, a in D8.items():
    fwd = a is not None and abs(a) < 60
    for k, an, ph in (('weapon_run_', RUN, pw), ('item_run_', RUN, pw), ('out_of_combat_run_', WALK, po)): r = runner(an, ph); J[k+x] = (heading(r, a), dict(dur=RD)) if fwd else (r, dict(legs=True, dur=RD))
    for k in ('weapon_crouch_run_', 'item_crouch_run_'): J[k+x] = (idle, dict(legs=True))
    for k in ('skate_incombat_', 'skate_item_', 'skate_outofcombat_'):
        if k+x in PATH: J[k+x] = (idle, dict(legs=True))
for k in ('turn_left', 'turn_right', 'turn_crouch_left', 'turn_crouch_right'): J[k] = (loop(IDLE, 0), dict(legs=True))
CB, TS, EG, AT, AB, SH = 'cast_bloblet_cannon', 'cast_tentacle_spawn', 'cast_engulf_self', 'bex_attack', 'bex_attack_alt_b', '@shriek_fwd'
def jumpup(ts): return mix(pose(AT, .12+0*ts), fly(ts), ease(ts/ts[-1]/.45))
J.update({'throw': (seg(CB, .20, .80, .35, .12), {}), 'cast_start': (seg(CB, 0, .5, 0, .2), {}), 'cast_end': (seg(CB, .5, 1.25, .5), {}), 'cast_loop': (seg(CB, .5, .5), {}),
  'cast_channeling_start': (seg(SH, .2, .2, 0, 1.), {}), 'cast_channeling_loop': (loop(SH), dict(dur=1.33)), 'cast_channeling_end': (seg(SH, .2, .2, 1.), {}),
  'v_ability_puddle_punch': (seg(TS, .08, .92, .3, .1), {}), 'v_ability_goo_ball_intro': (lambda ts: seg('cast_blob_start', 0, .30, 0, .15)(ts), {}),
  'reload_idle': (seg('bex_idle_rare_feed', 1.2, 5.0, .15, .15), {}), 'reload_quick_idle': (loop(IDLE, 0), {}),
  'melee_start': (seg(AT, 0, .34, 0, .3), {}), 'melee_dash': (seg(AT, .34, .46), {}), 'melee_hit': (seg(AT, .46, 1.2, .45), {}), 'melee_quick_1': (seg(AB, .16, 1.1, .4, .15), {}),
  'melee_in_air_start': (seg(AT, 0, .34, 0, .3), {}), 'melee_in_air_dash': (seg(AT, .34, .46), {}), 'melee_in_air_hit': (seg(AT, .46, 1.2, .45), {}),
  'parry': (seg(EG, .10, .85, .35, .12), {}), 'parry_success': (seg('teleport_end_aggressive', .35, 1.05, .4), {}),
  'jump_ground': (lift(jumpup, ([0, .15, .5, 1], [-.12, .04, .12, .08])), {}), 'in_air_loop_apex': (lift(fly, ([0, 1], [.08, .08])), {}), 'in_air_down': (lift(loop('flail'), ([0, 1], [-.2, -.2])), {}), 'lift_loop': (loop('flail'), {}),
  'dash_ground': (seg(FLY, .1, 1.5, .45, .08), {}), **{f'dash_air_{d}': (fly, {}) for d in ('forward', 'left', 'right', 'back')},
  'slide_start': (seg(FLY, .15, .55, 0, .3), {}), 'slide_loop': (fly, dict(dur=.8)), 'slide_getup': (seg(FLY, 1.35, 1.35, 1.), {}),
  'knockdown_small': (seg('disabled', 0, .8, .4, .15), {}), 'knockdown_medium_loop': (seg('disabled', .5, .5), {}), 'knockdown_medium_intro': (seg('disabled', 0, 1.1, 0, .2), {}),
  'zipline_attached_loop': (fly, {}), 'zipline_tethered_reeling_loop': (fly, {}), 'zipline_tethered_reeling_loop_above': (fly, {}), 'zipline_attached_start': (seg(FLY, .1, 1.35, 0, .25), {})})
def spit(ts):
    """disparo: Bogg abre la boca, escupe y retrocede (se suma a cualquier movimiento)"""
    o = pose(IDLE, 0*ts); u = ts; k = np.interp(u, [0, .05, .11, .24, .6], [0, 1, .75, .12, 0]); r = np.interp(u, [0, .06, .14, .32, .6], [0, 1, .6, .1, 0]); X_ = lambda q, a: qmul(ax([1, 0, 0], a), o[q])
    o['q_front_grip'] = X_('q_front_grip', -22*k); d = ax([1, 0, 0], 46*k); piv = o['p_front_grip']; o['q_lock_bottom'] = qmul(d, o['q_lock_bottom']); o['p_lock_bottom'] = piv+qrot(d, o['p_lock_bottom']-piv); o['p_barrel_upper'] = o['p_barrel_upper']-np.stack([0*r, .01*r, .05*r], 1); o['p_rack_slider'] = o['p_rack_slider']-np.stack([0*r, 0*r, .04*r], 1); return o
ADD = {'shoot_idle': spit, 'shoot_slide': spit}
# correr, deslizarse, saltar, impulsarse, tirolesa y caidas: el movimiento original de Viscous, con las proporciones de Bex
ORIG = re.compile(r'run_|slide|skate|dash_|jump|in_air|zipline|lift_loop|knockdown'); [J.pop(k) for k in list(J) if ORIG.search(k) and not k.startswith('melee')]
def full(k): return 'm_additiveType' not in open(DEC+PATH[k], encoding='utf8').read()
def convert(k):
    if k in ADD: return run(G+k+'.glb', ADD[k])
    if k in J: b, kw = J[k]; return run(G+k+'.glb', b, None, **kw)
    return run(G+k+'.glb', None, idle)
def scale_events(doc, s): return doc if abs(s-1) < 1e-3 else re.sub(r'(m_fl(?:StartTime|Duration) = )([\d.]+)', lambda m: f'{m.group(1)}{round(float(m.group(2))*s, 3)}', doc)
def job(a):
    k, C = a; doc = open(DEC+PATH[k], encoding='utf8').read(); f = re.search(r'm_sourceFilename = "([^"]+)"', doc).group(1); c, ts, TN, RN, PN, QN = convert(k); assert np.isfinite(TN).all() and np.isfinite(RN).all(), k
    o = 'models/heroes_staging/bexbgg_v2/dmx/'+k+'.dmx'; write_dmx(DEC+f, f'{C}/{o}', c, ts, TN, RN); d0 = Glb(G+k+'.glb').dur(); doc = scale_events(doc, ts[-1]/d0 if d0 else 1).replace(f, '@@'); os.makedirs(os.path.dirname(f'{C}/{new(PATH[k])}'), exist_ok=True); open(f'{C}/{new(PATH[k])}', 'w', encoding='utf8').write(text(doc).replace('@@', o)); return k
if __name__ == '__main__':
    tool = sys.argv[1]; C = tool+'/content/dota_addons/bx_deadlock_build'; rc = tool+'/game/bin/win64/resourcecompiler.exe'; flt = os.environ.get('CLIPS', ''); todo = sorted(k for k in PATH if (k in ADD or full(k)) and re.search(flt, k)); print('sin clip en el juego:', [k for k in J if k not in PATH])
    for d in ('bexbgg_v2/dmx', 'kelvin_v2/maya', 'viscous/clips'): os.makedirs(f'{C}/models/heroes_staging/{d}', exist_ok=True)
    os.makedirs(tool+'/game/dota_addons/bx_deadlock_build', exist_ok=True); H = 'models/heroes_staging/'; shutil.copy(DEC+H+'kelvin_v2/dmx/mesh/kelvin_skel.dmx', f'{C}/{H}bexbgg_v2/dmx/skel.dmx'); sk = open(DEC+H+'kelvin_v2/maya/kelvin.vnmskel', encoding='utf8').read().replace(H+'kelvin_v2/dmx/mesh/kelvin_skel.dmx', H+'bexbgg_v2/dmx/skel.dmx'); open(f'{C}/{SKEL}', 'w', encoding='utf8').write(sk)
    with ProcessPoolExecutor(5) as ex: ok = list(ex.map(job, [(k, C) for k in todo]))
    print(len(ok), 'convertidos,', sum(k in J or k in ADD for k in ok), 'de Dota', flush=True)
    def comp(p): r = subprocess.run([rc, '-f', '-i', os.path.normpath(p)], capture_output=True, text=True, errors='replace'); return p, bool(re.search(r'[1-9]\d* compiled, 0 failed', r.stdout)), r.stdout[-700:]
    res = [comp(f'{C}/{new(PATH[ok[0]])}')]
    with ThreadPoolExecutor(5) as ex: res += list(ex.map(lambda k: comp(f'{C}/{new(PATH[k])}'), ok[1:]))
    res = [r if r[1] else comp(r[0]) for r in res]
    for p, o, l in res:
        if not o: print('FALLO', p, l)
    print(sum(o for _, o, _ in res), 'de', len(todo), 'compilados')
