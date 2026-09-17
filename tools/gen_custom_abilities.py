"""Generate 30 custom battle abilities for the house ancillaries - 5 per item slot.

    py tools/gen_custom_abilities.py        # writes TSVs to Modding Files/source/custom_abilities/
    py tools/import_house_ancillaries.py    # packs them alongside the 430 ancillary rows

WHY THESE EXIST
The Unique rung of every item grants a clickable ability. That used to be a vanilla artefact's
signature power ('Ability: "The Graven Sceptre"'), then a bound lore spell - but Chaos Dwarfs
only cast Hashut, Fire, Death and Metal, which left a 12-spell pool for 86 Unique items and put
Lore of Tzeentch on Dawi Zharr followers. These are ours: named for what the ITEM is, one pool
of five per slot, so a weapon's power reads like a weapon's power.

THE CHAIN - see docs/CUSTOM_ABILITIES.md for how it was traced. Seven tables per ability:
    unit_abilities                                        the record
    unit_special_abilities                                battle behaviour (71 columns)
    special_ability_phases                                the buff phase
    special_ability_to_special_ability_phase_junctions    ability -> phase
    special_ability_phase_stat_effects                    what it changes
    effects                                               the effect the ancillary points at
    effect_bonus_value_unit_ability_junctions             effect -> ability, bonus_value_id="enable"
  plus loc: unit_abilities_onscreen_name_* / _tooltip_text_* / effects_description_*

The two wide tables are CLONED from wh3_dlc23_item_abilities_armour_of_gazrakh rather than
authored column by column - guessing at 71 columns is how you put a value in the wrong one.
Reading that row corrected two of my own guesses: the ability-display field is `audio`, and the
autoresolve behaviour is `autoresolver_usage`, not `behaviour`.

Icons are vanilla files under ui/battle ui/ability_icons/ - 2,399 exist, 101 of them Chaos
Dwarf. Nothing new is drawn, so there is no .png and no texconv pass here.
"""
import io
import os
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "Modding Files", "source", "custom_abilities")
FRAG = "derpy_chd_house_anc_abilities"

PREFIX = "derpy_chd_abil_"
EFFECT_PREFIX = "derpy_chd_effect_ability_enable_"

# Cloned from wh3_dlc23_item_abilities_armour_of_gazrakh. Only the fields listed in
# unit_special_abilities() below are overridden; everything else is vanilla's value.
# EXACT columns and EXACT vanilla values of wh3_dlc23_item_abilities_armour_of_gazrakh.
# Every column is present with a real value: an empty string is NOT valid for the numeric
# columns and import_tsv rejects the row (it failed on field 4, effect_range). Only the
# fields in unit_special_abilities() below are overridden.
USA_HEADER = [
    "key", "active_time", "recharge_time", "num_uses", "effect_range", "affect_self",
    "num_effected_friendly_units", "num_effected_enemy_units", "update_targets_every_frame",
    "initial_recharge", "activated_projectile", "target_friends", "target_enemies",
    "target_ground", "target_intercept_range", "always_affect_self", "only_affect_target",
    "wind_up_time", "passive", "unique_id", "bombardment", "spawned_unit", "wind_up_stance",
    "mana_cost", "min_range", "targetting_aoe", "passive_aoe", "active_aoe",
    "activation_effect", "vortex", "miscast_chance", "miscast_explosion", "ai_usage", "audio",
    "special_ability_display", "voiceover_state", "additional_melee_cp",
    "additional_missile_cp", "parent_ability", "spawn_type", "spawn_proxy_vfx",
    "target_ground_under_allies", "target_ground_under_enemies", "miscast_global_bonus",
    "target_self", "composite_scene_group_on_wind_up", "composite_scene_group_on_active",
    "wind_down_stance", "use_loop_stance", "update_phase_by_ability_duration",
    "spawn_is_transformation", "spawn_is_decoy", "only_affect_owned_units", "formation",
    "behaviour", "current_mana_moves_to_reserve", "spawn_shares_health_and_fatigue",
    "affect_siege_equipment", "shared_recharge_time", "intensity_based_activation",
    "autoresolver_usage", "autoresolver_targets", "display_stops_when_display_expires",
    "autoresolve_cp_multiplier", "ability_available_ui_event",
    "can_be_copied_to_transformation_unit", "audio_switch_casting_override",
    "audio_switch_ui_override", "ai_usage_template_group", "audio_vo_actor_override",
    "mom_vortex_key"]
USA_DEFAULT = {
    "key": "wh3_dlc23_item_abilities_armour_of_gazrakh",
    "active_time": "48.0000",
    "recharge_time": "120.0000",
    "num_uses": "-1",
    "effect_range": "0.0000",
    "affect_self": "true",
    "num_effected_friendly_units": "0",
    "num_effected_enemy_units": "0",
    "update_targets_every_frame": "false",
    "initial_recharge": "0.0000",
    "activated_projectile": "",
    "target_friends": "false",
    "target_enemies": "false",
    "target_ground": "false",
    "target_intercept_range": "0.0000",
    "always_affect_self": "true",
    "only_affect_target": "false",
    "wind_up_time": "0.0000",
    "passive": "false",
    "unique_id": "1304491779",
    "bombardment": "",
    "spawned_unit": "",
    "wind_up_stance": "",
    "mana_cost": "0.0000",
    "min_range": "0.0000",
    "targetting_aoe": "wh_abilities_generic_buff",
    "passive_aoe": "",
    "active_aoe": "",
    "activation_effect": "",
    "vortex": "",
    "miscast_chance": "0.0000",
    "miscast_explosion": "",
    "ai_usage": "augment_melee_self",
    "audio": "wh3_main_ability_modular",
    "special_ability_display": "",
    "voiceover_state": "vo_battle_special_ability_generic_response",
    "additional_melee_cp": "100.0000",
    "additional_missile_cp": "100.0000",
    "parent_ability": "",
    "spawn_type": "",
    "spawn_proxy_vfx": "",
    "target_ground_under_allies": "false",
    "target_ground_under_enemies": "false",
    "miscast_global_bonus": "true",
    "target_self": "false",
    "composite_scene_group_on_wind_up": "",
    "composite_scene_group_on_active": "",
    "wind_down_stance": "",
    "use_loop_stance": "false",
    "update_phase_by_ability_duration": "false",
    "spawn_is_transformation": "false",
    "spawn_is_decoy": "false",
    "only_affect_owned_units": "false",
    "formation": "",
    "behaviour": "",
    "current_mana_moves_to_reserve": "false",
    "spawn_shares_health_and_fatigue": "false",
    "affect_siege_equipment": "true",
    "shared_recharge_time": "-1.0000",
    "intensity_based_activation": "false",
    "autoresolver_usage": "buff_self",
    "autoresolver_targets": "1",
    "display_stops_when_display_expires": "false",
    "autoresolve_cp_multiplier": "1.0000",
    "ability_available_ui_event": "",
    "can_be_copied_to_transformation_unit": "true",
    "audio_switch_casting_override": "",
    "audio_switch_ui_override": "",
    "ai_usage_template_group": "",
    "audio_vo_actor_override": "",
    "mom_vortex_key": "",
}

# Same, for the phase. Hand-writing this column list got requested_stance, damage_amount,
# imbue_contact and five others wrong - the real table is not the filtered view.
PHASE_HEADER = [
    "id", "duration", "effect_type", "requested_stance", "cant_move", "freeze_fatigue",
    "fatigue_change_ratio", "inspiration_aura_range_mod", "ability_recharge_change",
    "hp_change_frequency", "damage_amount", "max_damaged_entities", "resurrect",
    "mana_regen_mod", "mana_max_depletion_mod", "imbue_magical", "imbue_ignition",
    "imbue_contact", "phase_display", "phase_audio", "is_hidden_in_ui", "affects_allies",
    "affects_enemies", "replenish_ammo", "composite_scene_group", "spreading",
    "freeze_recharge", "heal_amount", "barrier_heal_amount", "remove_magical", "execute_ratio"]
PHASE_DEFAULT = {
    "id": "wh3_dlc23_item_abilities_armour_of_gazrakh",
    "duration": "48.0000",
    "effect_type": "positive",
    "requested_stance": "",
    "cant_move": "false",
    "freeze_fatigue": "false",
    "fatigue_change_ratio": "0.0000",
    "inspiration_aura_range_mod": "0.0000",
    "ability_recharge_change": "0.0000",
    "hp_change_frequency": "0.0000",
    "damage_amount": "0",
    "max_damaged_entities": "-1",
    "resurrect": "false",
    "mana_regen_mod": "0.0000",
    "mana_max_depletion_mod": "0.0000",
    "imbue_magical": "false",
    "imbue_ignition": "0",
    "imbue_contact": "",
    "phase_display": "wh_main_generic_buff_defence",
    "phase_audio": "",
    "is_hidden_in_ui": "false",
    "affects_allies": "true",
    "affects_enemies": "true",
    "replenish_ammo": "0.0000",
    "composite_scene_group": "",
    "spreading": "",
    "freeze_recharge": "false",
    "heal_amount": "0.0000",
    "barrier_heal_amount": "0.0000",
    "remove_magical": "false",
    "execute_ratio": "0.0000",
}

# THE EIGHT SHAPES. Every entry is the field delta from the Gazrakh self-buff base, read
# off a real vanilla donor row (docs/ABILITIES.md SS3) rather than authored. `junction` is
# the PHASE routing (self, friends, enemies) and is a DIFFERENT column from the identically
# named ones on unit_special_abilities, which aim the cast - for an area augment the two
# hold opposite values. Getting that backwards is why every banner was still a self-buff.
SHAPES = {
    # donor: wh3_dlc23_item_abilities_armour_of_gazrakh
    "augment": dict(
        type="wh_type_augment", polarity="positive", phases=True,
        ai_usage="augment_melee_self", junction=("true", "false", "false"), usa={}),

    # donor: wh3_dlc23_item_abilities_morgrims_eye
    "area_of_augments": dict(
        type="wh_type_area_of_augments", polarity="positive", phases=True,
        ai_usage="augment_melee_area", junction=("true", "true", "false"),
        usa=dict(effect_range="35.0000", num_effected_friendly_units="-1",
                 always_affect_self="false", passive_aoe="wh_abilities_generic_buff",
                 active_aoe="wh_abilities_generic_buff",
                 autoresolver_usage="buff_unit", autoresolver_targets="3")),

    # donor: wh2_dlc09_item_abilities_enkhils_kanopi (no dlc23 example exists)
    "area_of_ward_save": dict(
        type="wh_type_area_of_ward_save", polarity="positive", phases=True,
        ai_usage="augment_defense_melee_area", junction=("true", "true", "false"),
        usa=dict(effect_range="35.0000", num_effected_friendly_units="-1",
                 always_affect_self="false", passive_aoe="wh_abilities_generic_buff",
                 autoresolver_usage="buff_unit", autoresolver_targets="3")),

    # donor: wh3_dlc23_item_abilities_the_vial_of_hashut - clicked onto ONE enemy
    "hex": dict(
        type="wh_type_hex", polarity="negative", phases=True,
        ai_usage="hex_melee", junction=("false", "false", "true"),
        usa=dict(affect_self="false", always_affect_self="false", target_enemies="true",
                 num_effected_enemy_units="1", target_intercept_range="50.0000",
                 only_affect_target="true", miscast_global_bonus="false",
                 targetting_aoe="wh_abilities_generic_debuff_no_ring",
                 passive_aoe="wh_abilities_generic_debuff",
                 autoresolver_usage="debuff_unit")),

    # donor: wh3_dlc23_weapon_abilities_dark_mace - centred on the wielder, no click target
    "area_of_hexes": dict(
        type="wh_type_area_of_hexes", polarity="negative", phases=True,
        ai_usage="hex_melee_area", junction=("false", "false", "true"),
        usa=dict(effect_range="35.0000", num_effected_enemy_units="-1",
                 update_targets_every_frame="true", always_affect_self="false",
                 targetting_aoe="wh_abilities_generic_debuff",
                 active_aoe="wh_abilities_generic_debuff",
                 autoresolver_usage="debuff_unit")),

    # donor: wh3_dlc23_item_abilities_daemon_flask_of_ashak. The damage is the VORTEX
    # record's, not the phase's - we reuse CA's rather than authoring a new one.
    "vortex": dict(
        type="wh_type_vortex", polarity="positive", phases=True,
        ai_usage="aoe_centred_on_self", junction=("true", "false", "false"),
        usa=dict(num_uses="1", num_effected_enemy_units="-1",
                 targetting_aoe="wh_abilities_generic_vortex",
                 passive_aoe="wh_abilities_generic_vortex",
                 vortex="wh3_dlc23_item_abilities_daemon_flask_of_ashak",
                 additional_melee_cp="200.0000", additional_missile_cp="0.0000",
                 autoresolver_usage="damage_aoe")),

    # donor: wh3_dlc23_item_abilities_ancestral_vengeance. Reuses CA's summoned unit.
    "summon_unit": dict(
        type="wh_type_summon_unit", polarity="positive", phases=True,
        ai_usage="threatened", junction=("true", "false", "false"),
        usa=dict(num_uses="2", affect_self="false", always_affect_self="false",
                 target_ground="true", target_intercept_range="30.0000",
                 wind_up_time="5.0000", spawn_type="unit_position_offset",
                 spawned_unit="wh3_dlc23_chd_inf_hobgoblin_cutthroats_summoned",
                 spawn_proxy_vfx="wh_main_targeting_pre_spawn_group_ui_central",
                 targetting_aoe="wh_abilities_generic_spawn",
                 passive_aoe="wh_abilities_generic_spawn",
                 autoresolver_usage="default")),

    # donor: wh3_dlc23_army_abilities_doom_of_hashut. phases=False - CA's row has NO phase
    # junction at all, because the damage is entirely the bombardment record's.
    "bombardment": dict(
        type="wh_type_bombardment", polarity="negative", phases=False,
        ai_usage="aoe_bombardment", junction=("false", "false", "true"),
        usa=dict(num_uses="1", affect_self="false", always_affect_self="false",
                 target_enemies="true", target_ground="true",
                 target_intercept_range="-1.0000", wind_up_time="5.0000",
                 bombardment="wh3_dlc23_army_abilities_doom_of_hashut",
                 targetting_aoe="wh_army_abilities_generic_bombardment",
                 passive_aoe="wh_army_abilities_generic_bombardment",
                 additional_melee_cp="65.0000", additional_missile_cp="135.0000",
                 autoresolver_usage="damage_aoe", autoresolver_targets="5")),
}

# phase_display keys, split by polarity. ONLY values already proven in a shipping derpy
# pack - a phase_display CA does not define fails silently like every other key here.
NEG_DISPLAY = {
    "curse":  "wh3_dlc23_hashut_curse_of_hashut",
    "fire":   "wh3_dlc23_hashut_killing_fire",
    "net":    "wh3_dlc24_generic_net_debuff",
    "leech":  "wh_main_spell_death_spirit_leech",
}

# special_ability_phase_attribute_effects.attribute. Restricted to the five keys
# !aa_derpy_hashut_legendary_lords already ships and the game accepts. docs/CUSTOM_ABILITIES.md
# lists ~14 candidates; they are NOT verified against this table's enum, so they stay out.
ATTRS = {"encourages", "stalk", "fatigue_immune", "immune_to_psychology", "contempt"}

ROMAN = ["i", "ii", "iii", "iv"]

# The mechanic of each ability, kept OUT of ABILITIES so that block stays purely
# descriptive (name / flavour / icon / numbers) and every shape is visible in one place.
#   shape     which SHAPES entry
#   display   override the phase_display (required for a negative phase)
#   stats     override the stat effects (required for a negative phase - see below)
#   attrs     grant battle attributes for the phase's duration
#   stages    split into N escalating phases, order=1..N, each dur/N long
#   second    a SECOND phase, simultaneous (order=1) when it targets someone other than
#             the main phase's target, and staged (order=2) when it targets the same
#             thing - two rows with the same order AND the same targeting are a duplicate
#             combined key. The buff-with-a-cost
#             idiom: 38 vanilla abilities do exactly this.
#
# SIGN TRAP: effect_type="negative" does NOT flip the sign. A debuff needs an explicitly
# negative `add` value (or a sub-1.0 `mult`) - checked against our own shipping rows,
# e.g. derpy_gordak_3_active_debuff carries stat_melee_defence -25.
SHAPE_OF = {
    # -- weapon: the blow lands on THEM ------------------------------------------------
    "ruinous_edge": dict(shape="area_of_hexes", display=NEG_DISPLAY["net"],
                         stats=[("stat_melee_defence", -18, "add"),
                                ("stat_armour", -12, "add")]),
    "tithe_of_blood": dict(shape="hex", display=NEG_DISPLAY["leech"],
                           stats=[("stat_melee_attack", -16, "add"),
                                  ("stat_morale", -14, "add")],
                           second=dict(polarity="positive", target=("true", "false", "false"),
                                       display="wh_main_generic_buff_attack",
                                       stats=[("stat_melee_damage_base", 16, "add")])),
    "slag_temper": dict(shape="augment", stages=3),
    "oathbreakers_due": dict(shape="hex", display=NEG_DISPLAY["curse"],
                             stats=[("stat_melee_defence", -20, "add"),
                                    ("stat_armour", -15, "add")]),
    "rendering_stroke": dict(shape="area_of_hexes", display=NEG_DISPLAY["fire"],
                             stats=[("stat_armour", -20, "add"),
                                    ("stat_resistance_physical", -10, "add")]),

    # -- armour: genuinely a self-buff, so vary it with ATTRIBUTES not shape ------------
    "anvil_stance": dict(shape="augment", attrs=["immune_to_psychology"]),
    "slagskin": dict(shape="augment", attrs=["fatigue_immune"]),
    "unyielding_guard": dict(shape="augment", attrs=["contempt"]),
    "blackshard_set": dict(shape="augment", stages=3),
    "cinder_ward": dict(shape="area_of_ward_save"),

    # -- banner: a standard buffs the line, not the man holding it ----------------------
    "the_hosts_fury": dict(shape="area_of_augments"),
    "iron_discipline": dict(shape="area_of_augments", attrs=["encourages"]),
    "advance_unbroken": dict(shape="area_of_augments", stages=3),
    "tally_of_the_fallen": dict(shape="area_of_augments",
                                second=dict(polarity="negative",
                                            target=("true", "false", "false"),
                                            display=NEG_DISPLAY["leech"],
                                            stats=[("stat_melee_defence", -10, "add")])),
    "smoke_of_zharr": dict(shape="area_of_augments"),

    # -- follower: he steadies the line, drives it, or brings friends -------------------
    "retainers_counsel": dict(shape="area_of_augments"),
    "overseers_lash": dict(shape="augment", stages=3),
    "bodyguards_oath": dict(shape="augment", attrs=["immune_to_psychology"]),
    "hell_works_labour": dict(shape="augment"),
    "press_ganged_zeal": dict(shape="summon_unit"),

    # -- talisman: protective, and at the top an aura ----------------------------------
    "warding_sigil": dict(shape="augment"),
    "stonewrought_ward": dict(shape="area_of_ward_save"),
    "null_charm": dict(shape="hex", display=NEG_DISPLAY["net"],
                       stats=[("scalar_spell_mastery", -25, "add")]),
    "bound_reprieve": dict(shape="augment",
                           second=dict(polarity="negative",
                                       target=("true", "false", "false"),
                                       display=NEG_DISPLAY["leech"],
                                       stats=[("stat_morale", -12, "add")])),
    "ancestors_regard": dict(shape="area_of_augments", attrs=["encourages"]),

    # -- enchanted item: thrown, placed, or worn --------------------------------------
    "emberflare": dict(shape="vortex"),
    "arcane_surge": dict(shape="augment",
                         stats=[("scalar_spell_mastery", 20, "add")],
                         second=dict(polarity="negative",
                                     target=("true", "false", "false"),
                                     display=NEG_DISPLAY["curse"],
                                     stats=[("scalar_miscast_chance", 15, "add")])),
    "veilstep": dict(shape="augment", attrs=["stalk"]),
    "binders_focus": dict(shape="augment"),
    "furnace_light": dict(shape="bombardment"),
}


# (table, version, columns)
TABLES = [
    ("unit_abilities_tables", 17,
     ["key", "requires_effect_enabling", "icon_name", "overpower_option", "type", "video",
      "uniqueness", "is_unit_upgrade", "is_hidden_in_ui", "source_type",
      "superseded_abilities_set", "is_hidden_in_ui_for_enemy"]),
    ("unit_special_abilities_tables", 74, USA_HEADER),
    ("special_ability_phases_tables", 44, PHASE_HEADER),
    ("special_ability_to_special_ability_phase_junctions_tables", 2,
     ["order", "special_ability", "target_self", "target_friends", "target_enemies", "phase"]),
    ("special_ability_phase_stat_effects_tables", 3, ["phase", "stat", "value", "how"]),
    ("special_ability_phase_attribute_effects_tables", 1,
     ["attribute", "phase", "attribute_type"]),
    ("effects_tables", 0,
     ["effect", "icon", "priority", "icon_negative", "category", "is_positive_value_good"]),
    ("effect_bonus_value_unit_ability_junctions_tables", 0,
     ["effect", "bonus_value_id", "unit_ability"]),
]

# 5 per slot. `stats` are keys from special_ability_phase_stat_effects.stat - the 30 values
# vanilla actually uses; anything else fails silently. `how` is add or mult only.
A = dict  # brevity
ABILITIES = {
    "weapon": [
        A(key="ruinous_edge", name="Ruinous Edge",
          tip="The edge does not dull so much as decide. For a while, nothing it meets keeps its shape.",
          icon="wh3_dlc23_weapon_abilities_dark_mace", ai="augment_melee_self",
          display="wh_main_generic_buff_attack", dur=32, rech=90,
          stats=[("stat_melee_damage_base", 25, "add"), ("stat_melee_damage_ap", 20, "add")]),
        A(key="tithe_of_blood", name="Tithe of Blood",
          tip="The House collects. What is owed is taken out of whoever is standing closest.",
          icon="wh3_dlc23_weapon_abilities_dagger_of_malice", ai="augment_melee_self",
          display="wh_main_generic_buff_attack", dur=30, rech=100,
          stats=[("stat_melee_attack", 20, "add"), ("stat_melee_damage_ap", 18, "add")]),
        A(key="slag_temper", name="Slag-Temper",
          tip="Heat left in from the forge and never let out. The metal remembers the furnace and behaves accordingly.",
          icon="wh3_dlc23_weapon_passive_the_obsidian_axe", ai="augment_melee_self",
          display="wh_main_generic_buff_attack", dur=35, rech=95,
          stats=[("stat_melee_damage_base", 20, "add"), ("stat_bonus_vs_large", 14, "add")]),
        A(key="oathbreakers_due", name="Oathbreaker's Due",
          tip="Sworn on, then broken. The weapon has an opinion about that and expresses it at length.",
          icon="wh3_dlc23_weapon_abilities_silver_dagger", ai="augment_melee_self",
          display="wh_main_generic_buff_attack", dur=28, rech=85,
          stats=[("stat_melee_attack", 24, "add"), ("stat_charge_bonus", 18, "add")]),
        A(key="rendering_stroke", name="Rendering Stroke",
          tip="Not aimed at the armour. Aimed at the seam, and through it.",
          icon="wh3_dlc23_character_abilities_sword_dance", ai="augment_melee_self",
          display="wh_main_generic_buff_attack", dur=30, rech=95,
          stats=[("stat_melee_damage_ap", 26, "add"), ("stat_melee_attack", 12, "add")]),
    ],
    "armour": [
        A(key="anvil_stance", name="Anvil Stance",
          tip="The Dawi Zharr do not dodge. They let it land and let the plate answer.",
          icon="wh3_dlc23_army_abilities_armour_of_contempt", ai="augment_melee_self",
          display="wh_main_generic_buff_defence", dur=40, rech=110,
          stats=[("stat_armour", 30, "add"), ("stat_melee_defence", 14, "add")]),
        A(key="slagskin", name="Slagskin",
          tip="Furnace runoff, cured onto the plate. It stinks, it never chips, and it has outlived four wearers.",
          icon="wh3_dlc23_item_passive_stone_mantle", ai="augment_melee_self",
          display="wh_main_generic_buff_defence", dur=38, rech=105,
          stats=[("stat_resistance_physical", 18, "add"), ("stat_armour", 18, "add")]),
        A(key="unyielding_guard", name="Unyielding Guard",
          tip="The line does not step back. The plate is only there to make that survivable.",
          icon="wh3_dlc23_unit_passive_undying_will", ai="augment_melee_self",
          display="wh_main_generic_buff_defence", dur=45, rech=120,
          stats=[("stat_melee_defence", 24, "add"), ("stat_morale", 20, "add")]),
        A(key="blackshard_set", name="Blackshard Set",
          tip="Poor steel, superbly heavy. Whatever hits it stops rather than passes.",
          icon="wh3_dlc23_unit_passive_hellbound", ai="augment_melee_self",
          display="wh_main_generic_buff_defence", dur=36, rech=100,
          stats=[("stat_armour", 26, "add"), ("stat_resistance_missile", 15, "add")]),
        A(key="cinder_ward", name="Cinder-Ward",
          tip="Ash worked through the joints. Fire arrives and finds the wearer uninterested.",
          icon="wh3_dlc23_item_passive_mask_of_the_furnace", ai="augment_melee_self",
          display="wh_main_generic_ward_save_all", dur=34, rech=105,
          stats=[("stat_resistance_flame", 30, "add"), ("stat_resistance_all", 12, "add")]),
    ],
    "banner": [
        A(key="the_hosts_fury", name="The Host's Fury",
          tip="Raised, and the line remembers what it came here to do.",
          icon="wh3_dlc23_army_abilities_wrath_of_zharr", ai="augment_melee_area",
          display="wh_main_generic_buff_attack_banner", dur=40, rech=120,
          stats=[("stat_melee_attack", 16, "add"), ("stat_morale", 18, "add")]),
        A(key="iron_discipline", name="Iron Discipline",
          tip="Nobody under this banner has been given permission to break.",
          icon="wh3_dlc23_unit_passive_oath_of_contempt", ai="augment_melee_area",
          display="wh_main_generic_buff_defence", dur=45, rech=125,
          stats=[("stat_morale", 26, "add"), ("stat_melee_defence", 12, "add")]),
        A(key="advance_unbroken", name="Advance Unbroken",
          tip="It goes forward at the same pace whatever is in front of it. So does everyone behind it.",
          icon="wh3_dlc23_unit_passive_standard_of_zharr", ai="augment_melee_area",
          display="wh_main_generic_buff_attack_banner", dur=38, rech=115,
          stats=[("stat_charge_bonus", 22, "add"), ("scalar_speed", 12, "add")]),
        A(key="tally_of_the_fallen", name="Tally of the Fallen",
          tip="Every notch was somebody who did not come back. The living are expected to notice.",
          icon="wh3_dlc23_army_abilities_doom_of_hashut", ai="augment_melee_area",
          display="wh_main_generic_buff_attack_banner", dur=36, rech=120,
          stats=[("stat_melee_damage_base", 14, "add"), ("stat_morale", 16, "add")]),
        A(key="smoke_of_zharr", name="Smoke of Zharr",
          tip="The furnace smoke follows the banner. Aiming into it is a matter of guesswork.",
          icon="wh3_dlc23_unit_abilities_sulfur_cloud", ai="augment_melee_area",
          display="wh_main_generic_buff_defence", dur=40, rech=125,
          stats=[("stat_resistance_missile", 20, "add"), ("stat_missile_block_chance", 15, "add")]),
    ],
    "follower": [
        A(key="retainers_counsel", name="Retainer's Counsel",
          tip="He says the useful thing at the useful moment, which is rarer than courage and better paid.",
          icon="wh3_dlc23_character_passive_malign_authority", ai="augment_melee_self",
          display="wh_main_generic_buff_attack", dur=34, rech=100,
          stats=[("stat_melee_attack", 18, "add"), ("stat_morale", 15, "add")]),
        A(key="overseers_lash", name="Overseer's Lash",
          tip="Encouragement, of the only kind the House has ever budgeted for.",
          icon="wh3_dlc23_lord_abilities_sadistic_snare", ai="augment_melee_self",
          display="wh_main_generic_buff_attack", dur=32, rech=95,
          stats=[("stat_melee_attack", 22, "add"), ("scalar_speed", 10, "add")]),
        A(key="bodyguards_oath", name="Bodyguard's Oath",
          tip="He steps in front. That is the whole of the arrangement and he has never renegotiated it.",
          icon="wh3_dlc23_item_passive_hellshard_amulet", ai="augment_melee_self",
          display="wh_main_generic_buff_defence", dur=38, rech=110,
          stats=[("stat_armour", 20, "add"), ("stat_resistance_all", 10, "add")]),
        A(key="hell_works_labour", name="Hell-Works Labour",
          tip="Somebody has already done the heavy part, badly paid and out of sight, and the lord reaps it.",
          icon="wh3_dlc23_character_passive_infernal_engineer", ai="augment_melee_self",
          display="wh_main_generic_buff_attack", dur=35, rech=105,
          stats=[("stat_reloading", 20, "add"), ("stat_accuracy", 12, "add")]),
        A(key="press_ganged_zeal", name="Press-Ganged Zeal",
          tip="They fight because the alternative has been explained to them in detail.",
          icon="wh3_dlc23_unit_passive_hellish_frenzy", ai="augment_melee_self",
          display="wh_main_generic_buff_attack", dur=30, rech=95,
          stats=[("stat_melee_damage_base", 18, "add"), ("stat_charge_bonus", 16, "add")]),
    ],
    "talisman": [
        A(key="warding_sigil", name="Warding Sigil",
          tip="Cut small, worn close, and checked far more often than the wearer admits.",
          icon="wh3_dlc23_item_passive_talisman_of_obsidian", ai="augment_melee_self",
          display="wh_main_generic_ward_save_all", dur=36, rech=110,
          stats=[("stat_resistance_all", 20, "add")]),
        A(key="stonewrought_ward", name="Stonewrought Ward",
          tip="Whatever lands is taken by the stone first. The stone has taken a great deal.",
          icon="wh3_dlc23_item_passive_stone_mantle", ai="augment_melee_self",
          display="wh_main_generic_ward_save_all", dur=34, rech=105,
          stats=[("stat_resistance_physical", 22, "add"), ("stat_armour", 12, "add")]),
        A(key="null_charm", name="Null Charm",
          tip="Sorcery arrives, finds nothing to grip, and goes elsewhere. The wearer does not thank it.",
          icon="wh3_dlc23_unit_passive_sorcerous_miasma", ai="augment_melee_self",
          display="wh_main_generic_ward_save_all", dur=36, rech=110,
          stats=[("stat_resistance_magic", 25, "add")]),
        A(key="bound_reprieve", name="Bound Reprieve",
          tip="Something in it is paying the wound instead of you. It is not doing so willingly.",
          icon="wh3_dlc23_item_passive_daemonspite_crucible", ai="augment_melee_self",
          display="wh_main_generic_ward_save_all", dur=30, rech=120,
          stats=[("stat_resistance_all", 15, "add"), ("stat_damage_reflection", 12, "add")]),
        A(key="ancestors_regard", name="Ancestor's Regard",
          tip="Nine generations are watching. Dying now would be discourteous.",
          icon="wh3_dlc23_unit_passive_revel_in_fear", ai="augment_melee_self",
          display="wh_main_generic_ward_save_all", dur=38, rech=115,
          stats=[("stat_resistance_all", 14, "add"), ("stat_morale", 22, "add")]),
    ],
    "enchanted_item": [
        A(key="emberflare", name="Emberflare",
          tip="It goes up without warning and the wielder has learned to look away first.",
          icon="wh3_dlc23_unit_passive_blazing_body", ai="augment_melee_self",
          display="wh_main_generic_buff_attack", dur=30, rech=100,
          stats=[("stat_melee_damage_base", 20, "add"), ("stat_weakness_flame", 15, "add")]),
        A(key="arcane_surge", name="Arcane Surge",
          tip="The winds come easier for a moment, and cost more afterwards.",
          icon="wh3_dlc23_item_abilities_dweomer_leach_orb", ai="augment_melee_self",
          display="wh_main_generic_buff_attack", dur=34, rech=115,
          stats=[("scalar_spell_mastery", 20, "add"), ("scalar_miscast_chance", -20, "add")]),
        A(key="veilstep", name="Veilstep",
          tip="A stride that is briefly somewhere else. The House does not recommend counting on the return.",
          icon="wh3_dlc23_lord_abilities_flame_and_shadow", ai="augment_melee_self",
          display="wh_main_generic_buff_defence", dur=28, rech=100,
          stats=[("scalar_speed", 20, "add"), ("stat_melee_defence", 16, "add")]),
        A(key="binders_focus", name="Binder's Focus",
          tip="Concentration, held by something that would rather he lost it.",
          icon="wh3_dlc23_character_passive_lesser_hunger", ai="augment_melee_self",
          display="wh_main_generic_buff_attack", dur=32, rech=105,
          stats=[("stat_accuracy", 20, "add"), ("stat_reloading", 15, "add")]),
        A(key="furnace_light", name="Furnace-Light",
          tip="It throws a red light that nothing in the Dark Lands mistakes for a friendly one.",
          icon="wh3_dlc23_item_abilities_ever_burning_light_grungni", ai="augment_melee_self",
          display="wh_main_generic_buff_attack_banner", dur=36, rech=115,
          stats=[("stat_morale", 20, "add"), ("stat_melee_attack", 12, "add")]),
    ],
}


# Icons must be REAL art, and no rune iconography. Three of CA's own Chaos Dwarf ability
# icons are the 1143-byte magenta missing-texture placeholder and shipped here before this
# was checked: item_passive_armour_of_gazrakh, unit_passive_dampening_miasma and
# weapon_passive_the_obsidian_blade. File size is the tell - real icons are 3-9 KB. To
# re-check after a patch, extract ui/battle ui/ability_icons/*dlc23* and:
#     find <dir> -name '*.png' -size -1200c
PLACEHOLDER_ICONS = {
    "wh3_dlc23_item_passive_armour_of_gazrakh",
    "wh3_dlc23_unit_passive_dampening_miasma",
    "wh3_dlc23_weapon_passive_the_obsidian_blade",
}


def unique_id(key):
    """Deterministic, well clear of CA's values (theirs run to ~2^31)."""
    return 1900000000 + (zlib.crc32(key.encode()) % 90000000)


def akey(a):
    return PREFIX + a["key"]


def ekey(a):
    return EFFECT_PREFIX + a["key"]


def add_phase(rows, pid, duration, polarity, display, stats):
    """One phase row plus its stat effects."""
    ph = dict(PHASE_DEFAULT)
    ph.update(id=pid, duration="%.4f" % duration, effect_type=polarity,
              phase_display=display)
    rows["special_ability_phases_tables"].append([ph.get(c, "") for c in PHASE_HEADER])
    for stat, val, how in stats:
        rows["special_ability_phase_stat_effects_tables"].append(
            [pid, stat, "%.4f" % val, how])


def build():
    rows = {t: [] for t, _v, _c in TABLES}
    loc = []
    for slot, abils in ABILITIES.items():
        for a in abils:
            k, e = akey(a), ekey(a)
            spec = SHAPE_OF[a["key"]]
            shape = SHAPES[spec["shape"]]

            rows["unit_abilities_tables"].append(
                [k, "false", a["icon"], "", shape["type"], "",
                 "wh_main_anc_group_unique", "true", "false", "active", "", "false"])

            usa = dict(USA_DEFAULT)
            usa.update(key=k, active_time="%.4f" % a["dur"],
                       recharge_time="%.4f" % a["rech"], unique_id=str(unique_id(k)),
                       ai_usage=shape["ai_usage"])
            usa.update(shape["usa"])          # shape wins over the self-buff base
            rows["unit_special_abilities_tables"].append(
                [usa.get(c, "") for c in USA_HEADER])

            # A bombardment carries no phase at all - CA's doom_of_hashut has zero junction
            # rows, because everything it does lives in the bombardment record.
            if shape["phases"]:
                display = spec.get("display", a["display"])
                stats = spec.get("stats", a["stats"])
                stages = spec.get("stages", 1)
                tgt = shape["junction"]

                for i in range(stages):
                    pid = k if stages == 1 else "%s_%s" % (k, ROMAN[i])
                    frac = (i + 1) / float(stages)
                    add_phase(rows, pid, a["dur"] / float(stages), shape["polarity"],
                              display, [(st, v * frac, h) for st, v, h in stats])
                    # order=1..N -> the engine runs them in sequence (143 vanilla abilities)
                    rows["special_ability_to_special_ability_phase_junctions_tables"].append(
                        [i + 1, k, tgt[0], tgt[1], tgt[2], pid])

                # attributes ride the last stage, so an escalating ability grants them at
                # its peak rather than from the first second
                last_pid = k if stages == 1 else "%s_%s" % (k, ROMAN[stages - 1])
                for attr in spec.get("attrs", []):
                    rows["special_ability_phase_attribute_effects_tables"].append(
                        [attr, last_pid, "positive"])

                sec = spec.get("second")
                if sec:
                    pid = k + "_second"
                    add_phase(rows, pid, a["dur"], sec["polarity"], sec["display"],
                              sec["stats"])
                    st = sec["target"]
                    # order=1 AGAIN, not 2: simultaneous with the main phase, not a stage -
                    # BUT ONLY IF THE TARGETING DIFFERS. The junction's combined key is
                    # (order, ability, self, friends, enemies) with the phase NOT in it, so
                    # two self-only phases at order 1 are a duplicate primary key. RPFM
                    # reports it and it shipped that way in bound_reprieve and arcane_surge.
                    # Vanilla has ZERO duplicated combined keys in 2,487 rows and zero
                    # same-order same-target pairs; its own self-buff-then-self-cost shape is
                    # wh3_dlc27_recipe_mark_of_vindictiveness_ascendancy_i/ii/iii - positive
                    # at order 1, negative at order 2. Phase durations there do not sum to
                    # anything (40 then -1), so staging costs the buff no time.
                    same = (st[0], st[1], st[2]) == (tgt[0], tgt[1], tgt[2])
                    rows["special_ability_to_special_ability_phase_junctions_tables"].append(
                        [2 if same else 1, k, st[0], st[1], st[2], pid])

            rows["effects_tables"].append(
                [e, "general_ability.png", 310, "general_ability.png", "battle", "true"])
            rows["effect_bonus_value_unit_ability_junctions_tables"].append(
                [e, "enable", k])

            loc.append(["unit_abilities_onscreen_name_" + k, a["name"], "false"])
            loc.append(["unit_abilities_tooltip_text_" + k, a["tip"], "false"])
            # what the ANCILLARY panel prints - a different key from the ability's own name
            loc.append(["effects_description_" + e, 'Ability: "%s"' % a["name"], "false"])
    return rows, loc


def write(path, header, meta, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    body = "\n".join("\t".join(str(c) for c in r) for r in data)
    io.open(path, "w", encoding="utf-8", newline="\n").write(
        header + "\n" + meta + "\n" + (body + "\n" if body else ""))
    return len(data)


def main():
    rows, loc = build()
    n = sum(len(v) for v in ABILITIES.values())
    assert n == 30, n
    for _v in ABILITIES.values():
        for _a in _v:
            assert _a["icon"] not in PLACEHOLDER_ICONS,                 "%s uses CA's magenta placeholder icon" % _a["key"]
            assert "rune" not in _a["icon"], "%s uses rune art" % _a["key"]
    keys = [akey(a) for v in ABILITIES.values() for a in v]
    assert len(set(keys)) == n, "duplicate ability key"
    assert len({unique_id(k) for k in keys}) == n, "unique_id collision"
    valid_stats = {
        "stat_melee_attack", "stat_morale", "stat_melee_damage_base", "stat_melee_damage_ap",
        "stat_melee_defence", "scalar_speed", "stat_armour", "stat_resistance_all",
        "stat_charge_bonus", "stat_resistance_physical", "stat_resistance_missile",
        "stat_reloading", "stat_missile_block_chance", "stat_resistance_magic",
        "stat_damage_reflection", "stat_accuracy", "scalar_spell_mastery",
        "stat_weakness_flame", "scalar_miscast_chance", "stat_bonus_vs_large",
        "stat_resistance_flame", "stat_bonus_vs_infantry"}
    # every ability must declare a shape, and every shape must be one we cloned a donor for
    assert set(SHAPE_OF) == {a["key"] for v in ABILITIES.values() for a in v},         "SHAPE_OF and ABILITIES disagree: %s" % (
            set(SHAPE_OF) ^ {a["key"] for v in ABILITIES.values() for a in v})

    def _check_stats(who, stats):
        for st, _val, how in stats:
            assert st in valid_stats, "%s: %s is not a stat vanilla uses" % (who, st)
            assert how in ("add", "mult"), how

    for v in ABILITIES.values():
        for a in v:
            spec = SHAPE_OF[a["key"]]
            shape = SHAPES[spec["shape"]]
            _check_stats(a["key"], spec.get("stats", a["stats"]))

            # a negative phase needs explicitly negative values - effect_type does NOT
            # flip the sign, so a positive number on a hex would BUFF the target
            if shape["phases"] and shape["polarity"] == "negative":
                assert "display" in spec and "stats" in spec,                     "%s: a negative shape must override display and stats" % a["key"]
                for st, val, how in spec["stats"]:
                    assert (val < 0) if how == "add" else (val < 1.0),                         "%s: %s=%s does not debuff on a negative phase" % (a["key"], st, val)

            for attr in spec.get("attrs", []):
                assert attr in ATTRS, "%s: %s is not a proven attribute key" % (a["key"], attr)

            stages = spec.get("stages", 1)
            assert 1 <= stages <= len(ROMAN), "%s: %d stages" % (a["key"], stages)
            if stages > 1:
                # stage scaling multiplies the value, which is meaningless for a multiplier
                assert all(h == "add" for _s, _v, h in spec.get("stats", a["stats"])),                     "%s: staged abilities must use add-only stats" % a["key"]
                assert "second" not in spec,                     "%s: stages and a second phase are different idioms - pick one" % a["key"]

            sec = spec.get("second")
            if sec:
                _check_stats(a["key"] + ":second", sec["stats"])
                assert shape["phases"], "%s: shape carries no phase to pair with" % a["key"]

    # the two multi-phase idioms must both actually be present
    _jn = rows["special_ability_to_special_ability_phase_junctions_tables"]
    _by = {}
    for _o, _k, _a, _b, _c, _p in _jn:
        _by.setdefault(_k, []).append(_o)
    _staged = sum(1 for o in _by.values() if len(o) > 1 and len(set(o)) > 1)
    _simul = sum(1 for o in _by.values() if len(o) > 1 and len(set(o)) == 1)
    assert _staged and _simul, "expected both staged and simultaneous abilities"

    # THE COMBINED KEY, which is every column except the phase. RPFM's DuplicatedCombinedKeys
    # is the only thing that ever caught this; the game does not complain and the second row
    # is simply not there. Cheap enough to assert on every build.
    _seen = {}
    for _o, _k, _a, _b, _c, _p in _jn:
        _ck = (_o, _k, _a, _b, _c)
        assert _ck not in _seen, "duplicated combined key %s: %s and %s" % (
            "|".join(str(x) for x in _ck), _seen[_ck], _p)
        _seen[_ck] = _p

    print(OUT)
    for table, ver, cols in TABLES:
        p = os.path.join(OUT, "%s__%s.tsv" % (table, FRAG))
        c = write(p, "\t".join(cols), "#%s;%d;db/%s/%s" % (table, ver, table, FRAG),
                  rows[table])
        print("  %5d  db/%s/%s" % (c, table, FRAG))
    c = write(os.path.join(OUT, "loc__%s.tsv" % FRAG), "key\ttext\ttooltip",
              "#Loc;1;text/db/%s.loc" % FRAG, loc)
    print("  %5d  text/db/%s.loc" % (c, FRAG))
    spread = {}
    for v in ABILITIES.values():
        for a in v:
            spread[SHAPE_OF[a["key"]]["shape"]] = spread.get(SHAPE_OF[a["key"]]["shape"], 0) + 1
    print("\n  %d abilities across %d slots, in %d shapes:" % (n, len(ABILITIES), len(spread)))
    for k in sorted(spread, key=lambda x: -spread[x]):
        print("      %-20s %2d" % (k, spread[k]))
    print("      %-20s %2d staged, %d simultaneous" % ("multi-phase:", _staged, _simul))


if __name__ == "__main__":
    main()
