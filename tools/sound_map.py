"""Que sonido de Bex & Bogg ocupa el lugar de cada sonido de Viscous. (patron del destino, grupos en orden, ganancia extra en dB)
bex_ = ella; bogg_ = el monstruo; bexbogg_ = los dos a la vez"""
import re
V = 'vo/bex_bogg/bex_'; B = 'vo/bex_bogg/bogg_'; D = 'vo/bex_bogg/bexbogg_'; F = 'weapons/hero/bex/'
MAP = [
  # habilidades
  (r'a1_goo_ball_cast', [F+'cosmic_horrors_cast'], 0), (r'a1_gooball_impact', [F+'cosmic_horrors_impact'], -2), (r'a1_goo_ball_debuff_start', [F+'cosmic_horrors_spawn'], -3),
  (r'a2_cube_cast', [F+'engulf_victim'], 0), (r'a2_cube_end', [F+'engorge_eject'], 0),
  (r'a3_telepunch_delay', [F+'tentacle_whip04'], 0), (r'a3_telepunch_portal', [F+'tendril_cast'], 0), (r'a3_telepunch_hit', [F+'tendril_strike', F+'tendril_impact'], 1),
  (r'a4_ball_cast', [F+'howling_mass_spawn'], 0), (r'a4_ball_end', [F+'howling_mass_end'], 0), (r'a4_ball_(lp_01|slow_lp|med_lp|fast_lp|high_lp|lp_high|lp_low)$', [F+'howling_mass'], 0), (r'a4_gooball_hit', [F+'madness_attack', F+'tendril_impact'], 0), (r'a4_ball_impact_hero', [F+'tentacle_whip'], 0),
  # escupidas de Bogg
  (r'viscous_wpn_(fire_main|fire_first|last_shot)|viscous_weapon_fire', [F+'boglet_attack'], 0), (r'viscous_weapon_alt_fire', [F+'boglet_attack'], -2),
  # esfuerzo y dolor
  (r'effort_melee_big', [V+'attack_big', V+'attack_emote'], 0), (r'effort_melee_small', [V+'attack_small', V+'attack_emote'], 0), (r'effort_dash|effort_general', [V+'attack_small', V+'attack_emote'], -5), (r'pain_death', [D+'death', V+'death'], 0), (r'pain_', [V+'pain', V+'attack_pain'], 0),
  # avisos cortos
  (r'ping_thank|_thanks', [V+'thanks', V+'wheel_thanks', B+'thanks'], 0), (r'affermative|good_job|good_game|congrats', [V+'yes', V+'happy'], 0), (r'negative|nevermind|no_teamfight|ignore', [V+'no', V+'deny'], 0), (r'_missing', [V+'missing_lane'], 0), (r'(not|almost)_ready|not_ready', [V+'notyet', D+'not_ready', V+'nomana'], 0),
  (r'careful|danger|under_attack|need_|help|avatar|behind_us|_low_health|defend|check_on', [V+'underattack', V+'ally', V+'anger'], 0), (r'ping_.*(on_way|going|headed|heading|leaving|lets_go|meet|push|farm|back_soon|flank|gank|with_)', [V+'move', D+'move'], 0), (r'ping_attack|ping_see|flying|enemy_', [V+'attack', D+'attack'], 0), (r'ult_ready', [V+'spawn', D+'blob'], 0), (r'shop|purchase|buys|item|check_items', [V+'purch', V+'inthebag', V+'item'], 0), (r'dead|respawn', [V+'respawn', V+'lose'], 0), (r'can_heal|heal', [V+'regen', V+'ally'], 0), (r'/ping/', [V+'wheel_all', V+'move'], 0),
  # habilidades en voz
  (r'power1', [V+'horrors', D+'horrors'], 0), (r'use_power2_on_others', [V+'tentacle_ally'], 0), (r'power2', [V+'tentacle_self', D+'tentacle'], 0), (r'power3', [V+'tendril', D+'tendril', V+'attack'], 0), (r'(use|desperation)_power4', [D+'blob', D+'shriek', V+'blob'], 0), (r'power4', [V+'scepter', V+'shard', V+'levelup'], 0),
  # partida
  (r'unselect', [V+'nomana', V+'no'], 0), (r'viscous_select', [V+'debut', V+'spawn'], 0), (r'match_start|convo|portrait', [V+'battlebegins', V+'spawn', V+'monologue_a', V+'monologue_b', V+'monologue_d'], 0),
  (r'killed_in_lane|revenge|tower_got_denied', [V+'anger', V+'mad_kill_ally'], 0), (r'kill|streak|multikill|interrupt|parry', [V+'kill', D+'kill', B+'kill', V+'rival'], 0), (r'close_call|near_miss|unkillable|outnumbered|last_one|desperation|low_health', [V+'underattack', V+'attack_pain'], 0),
  (r'happy|big_|clutch|pick_up|see_money|rejuv', [V+'happy', V+'laugh', V+'bounty'], 0), (r'angry|hooked|grabbed|lassoed', [V+'anger', D+'mad_full'], 0), (r'sad|concerned', [V+'lose', V+'mad_kill_self'], 0), (r'use_', [V+'attack', D+'attack', V+'arcane'], 0), (r'zipline|leave_base|leaving', [V+'move', V+'respawn'], 0), (r'hunt|enemy_', [V+'attack', V+'rival'], 0), (r'ally_', [V+'ally', V+'happy'], 0), (r'^vo/', [V+'move', D+'move', V+'lasthit'], 0)]
SHORT = r'effort|/ping/|pain_small'   # aca importa que sea corto
def pick(targets, sources, dur):
    """{destino: origen} repartiendo las lineas sin repetir mientras alcancen"""
    out = {}; used = {}
    for t in sorted(targets):
        for i, (pat, groups, g) in enumerate(MAP):
            if re.search(pat, t):
                c = [s for q in groups for s in sorted(sources) if re.match(re.escape(q)+r'(_?\d+(_\d+)?)?$', s)]
                if not c: raise SystemExit(f'sin origen: {pat} {groups}')
                if re.search(SHORT, t): c = sorted(c, key=lambda s: dur[s])[:max(6, len(c)*2//3)]
                k = used.get(i, 0); used[i] = k+1; out[t] = (c[k % len(c)], g); break
    return out
