"""Generate docs/CHD_HOUSE_ANCILLARY_IDEAS.xlsx - design ideas for per-house ancillaries.

Per-house ancillaries for the ten Chaos Dwarf houses in
!aa_derpy_hashut_legendary_lords.pack AND for CA's own four legendary lords (Astragoth,
Drazhoath, Zhatan, Ghorth) - five each of follower, banner, weapon, armour, talisman and
enchanted item, on a Common -> Unique rarity ladder, plus ten arcane items split two each
across five of the fourteen. 430 in total, 86 of them Unique.

NOT design-only any more: these ship in derpy_chd_house_ancillaries.pack, published to the
Steam Workshop 2026-08-28 as id 3791479740. The Workshop folder is the live copy - editing
Modpacks/ or data/ changes nothing in game.

The ladder changes in KIND, not just magnitude: Common/Uncommon are stat lines,
Rare adds a battle attribute, the second Rare adds a passive ability or a contact
effect on the wielder's attacks, and Unique adds a clickable item ability.

    py tools/gen_house_ancillaries.py

This file is the source of truth - .xlsx is binary and cannot be edited as text, so edit
the ideas here and re-run.

All 55 effect keys, 13 ancillary_types icon keys and 3 effect scopes below were verified to
exist on 2026-08-25, against the live game data via the WH3 Mod Manager (15,064 effects).
Re-check after a game patch - keys are unvalidated strings and a dead one fails silently
forever:

    node tools/wh3mm_cdp.mjs "(async()=>{const c=(await window.api.getAncillariesCatalog([])).catalog;
      const all=new Set(c.effects.map(e=>e.key)); return JSON.stringify([...KEYS].filter(k=>!all.has(k)))})()"

Keys whose polarity is not obvious are listed in SIGN_RISK and flagged in the Notes column -
verify each against a vanilla row before shipping. Snakebeard's "Master Artificer" skill
once ADDED recruit turns through exactly that mistake (SKILL_TREE_AUDIT_20260821.md).

House themes follow the mod's own Tower of Zharr tier-5 districts:
  Bloodline - Khorakk, Baal, Fists of Hashut, Horns of Hashut
  Thrall    - Slaves of the Black Dwarf, Uzkulak, Black Kraken
  Forge     - Bzaark, Snakebeard's Artificers, Azeros
  Vanilla   - Astragoth Ironhand, Drazhoath the Ashen, Zhatan the Black (CA's own)

Table wiring for any of these: Modding Files/templates/ancillary/README.md
"""
import os
import re

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from anc_effect_scopes import SCOPE as VANILLA_SCOPE

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs", "CHD_HOUSE_ANCILLARY_IDEAS.xlsx")

SELF = "character_to_character_own"      # the lord only
ARMY = "general_to_force_own"            # the lord's army
FACT = "character_to_faction_unseen"     # factionwide, prints nothing itself

# uniqueness_score bands come from ancillary_uniqueness_groupings_tables, which is the
# authority - NOT the field description on ancillaries_tables. That note claims "30 for
# Uncommon", and 30 falls in no band at all:
#
#     common     35-50    grey C8C8C8   fusable
#     uncommon   80-100   370D2D        fusable
#     rare       130-150  blue 202BC1   fusable
#     crafted    199      808000        not fusable
#     unique     200      purple 831C9F not fusable   (ui_state "legendary")
#
# An out-of-band score gets no rarity grouping. Every value below sits inside a band.
# Each rung changes in KIND, not just size. Vanilla ancillaries are 52% ability-granting
# (600 of the 1,150 effects they use) and only 11% plain stats - a ladder of pure stat
# numbers is not what an ancillary looks like in this game.
#
# (label, uniqueness_score, multiplier, n stat effects, extra kind, transferrable, swap)
RARITY = [
    ("Common",   35,  0.5, 1, None,        True,  0),
    ("Uncommon", 90,  0.7, 2, None,        True,  0),
    ("Rare",     130, 1.0, 2, "attribute", True,  0),
    ("Rare",     145, 1.2, 3, "special",   True,  0),
    # transferrable + swap 0: vanilla uses turns_before_swap_allowed = 0 in 698 of 703
    # rows sampled - only 5 use -1, and -1 is what locked a Unique onto a lord with no
    # way to take it off again. Uniques stay non-lootable (can_be_stolen/destroyed and
    # randomly_dropped are still false in build_house_ancillaries), which is the
    # acquisition gate; being unable to UNEQUIP one was never the intent.
    ("Unique",   200, 1.5, 3, "active",    True,  0),
]

# effect key -> prose template. Keeps the Effect column honest: it is rendered from the
# same (key, value) pairs that go in the sheet, so the words can never drift from the rows.
LABEL = {
    "wh_main_effect_character_stat_weapon_strength":        "+{v} weapon strength",
    "wh_main_effect_character_stat_melee_attack":           "+{v} melee attack",
    "wh_main_effect_character_stat_melee_defence":          "+{v} melee defence",
    "wh_main_effect_character_stat_bonus_vs_infantry":      "+{v} bonus vs infantry",
    "wh_main_effect_character_stat_bonus_vs_large":         "+{v} bonus vs large",
    "wh_main_effect_character_stat_ap_damage":              "+{v} armour-piercing damage",
    "wh_main_effect_character_stat_armour":                 "+{v} armour",
    "wh_main_effect_character_stat_ward_save":              "+{v}% ward save",
    "wh_main_effect_character_stat_physical_resistance":    "+{v}% physical resistance",
    "wh_main_effect_character_stat_magic_resistance":       "+{v}% magic resistance",
    "wh_main_effect_character_stat_speed":                  "+{v}% speed",
    "wh_main_effect_character_stat_leadership":             "+{v} leadership",
    "wh_main_effect_character_stat_aura_leadership_effect": "+{v} leadership aura",
    "wh_main_effect_character_stat_leadership_aura_size":   "+{v}% leadership aura size",
    "wh_main_effect_character_stat_missile_damage":         "+{v} missile damage",
    "wh_main_effect_character_stat_ammunition":             "+{v}% ammunition",
    "wh_main_effect_character_stat_reload_time_reduction":  "+{v}% reload speed",
    "wh_main_effect_character_stat_miscast":                "{v} miscast chance",
    "wh_main_effect_character_stat_ap_missile_damage":      "+{v} armour-piercing missile damage",
    "wh3_main_effect_winds_of_magic_character":             "+{v} winds of magic",
    "wh2_main_effect_character_stat_enable_flaming_attacks": "attacks become flaming",
    "wh_main_effect_attribute_enable_immune_to_psychology": "immune to psychology",
    "wh_main_effect_attribute_enable_unbreakable":          "unbreakable",
    "wh_main_effect_force_stat_melee_attack":               "+{v} army melee attack",
    "wh_main_effect_force_stat_melee_defence":              "+{v} army melee defence",
    "wh_main_effect_force_stat_armour":                     "+{v} army armour",
    "wh_main_effect_force_stat_ward_save":                  "+{v}% army ward save",
    "wh_main_effect_force_stat_physical_resistance":        "+{v}% army physical resistance",
    "wh_main_effect_force_stat_magic_resistance":           "+{v}% army magic resistance",
    "wh_main_effect_force_stat_charge_bonus_pct":           "+{v}% army charge bonus",
    "wh_main_effect_force_stat_speed_cavalry":              "+{v}% cavalry speed",
    "wh_main_effect_force_stat_missile_damage":             "+{v} army missile damage",
    "wh_main_effect_force_stat_vigour_loss_reduction":      "army loses vigour {v}% slower",
    "wh_main_effect_force_stat_leadership_enemy_unit":      "{v} enemy leadership",
    "wh3_main_effect_force_stat_miscast_enemy":             "+{v} enemy miscast chance",
    "wh_main_effect_force_all_campaign_replenishment_rate": "+{v}% replenishment",
    "wh_main_effect_force_all_campaign_movement_range":     "+{v}% campaign movement",
    "wh_main_effect_force_all_campaign_raid_income":        "+{v}% raiding income",
    "wh_main_effect_force_all_campaign_sacking_income":     "+{v}% sacking income",
    "wh_main_effect_force_all_campaign_loot_income":        "+{v}% post-battle loot",
    "wh_main_effect_force_all_campaign_upkeep":             "{v}% army upkeep",
    "wh_main_effect_force_army_campaign_recruitment_points": "+{v} recruitment points",
    "wh_main_effect_economy_gdp_mod_all":                   "+{v}% income from all sources",
    "wh_main_effect_public_order_global":                   "+{v} public order factionwide",
    "wh_main_effect_technology_research_rate_mod":          "+{v}% research rate",
    "wh_main_effect_agent_action_success_chance":           "+{v}% agent action success",
    "wh3_dlc23_effect_pooled_resource_conclave_influence_mod_all_sources":
                                                           "+{v} Conclave Influence per turn",
    "wh3_dlc23_pooled_resource_chd_labour_per_turn":        "+{v} Labour per turn",
    "wh3_dlc23_pooled_resource_chd_armaments_modifier":     "+{v} Armaments per turn",
    "wh3_dlc23_effect_force_chd_campaign_post_battle_labour": "+{v}% Labour after battle",
    "wh3_dlc23_effect_agent_recruitment_xp_chd_daemonsmith_sorcerer":
                                                           "+{v} Daemonsmith recruit rank",
    "wh3_dlc23_chd_effect_xp_gain_rate_chd_warriors":       "+{v}% Chaos Dwarf Warrior experience",
    "wh3_dlc23_chd_effect_xp_gain_rate_infernal_guard":     "+{v}% Infernal Guard experience",
    "wh3_dlc23_chd_effect_xp_gain_rate_bull_centaurs":      "+{v}% Bull Centaur experience",
    "wh3_dlc23_chd_effect_xp_gain_rate_kdaai":              "+{v}% K'daai experience",
    "wh3_dlc23_chd_effect_xp_gain_rate_hobgoblins":         "+{v}% Hobgoblin experience",
    "wh3_dlc23_chd_effect_reduced_recruit_cost_bull_centaurs":
                                                           "Bull Centaurs cost {v}% less to recruit",
    "wh3_dlc23_chd_effect_reduced_recruit_cost_kdaai":      "K'daai cost {v}% less to recruit",
    "wh3_dlc23_chd_effect_reduced_recruit_cost_infernal_guard":
                                                           "Infernal Guard cost {v}% less to recruit",
    "wh3_dlc23_chd_effect_reduced_recruit_cost_artillery_warmachines":
                                                           "Artillery costs {v}% less to recruit",
    "wh3_dlc23_effect_upkeep_chd_artillery_warmachines":    "{v}% artillery upkeep",
    "wh3_dlc23_effect_replenishment_rate_hobgoblins":       "+{v}% Hobgoblin replenishment",
    "wh3_dlc23_effect_physical_resistance_hobgoblins":      "+{v}% Hobgoblin physical resistance",
    "wh3_dlc23_faction_political_diplomacy_mod_astragoth":  "+{v} diplomacy with Astragoth",
    "wh3_dlc23_faction_political_diplomacy_mod_drazhoath":  "+{v} diplomacy with Drazhoath",
    "wh3_dlc23_faction_political_diplomacy_mod_zhatan":     "+{v} diplomacy with Zhatan",
    "wh3_dlc23_effect_upkeep_chd_all_monster":              "{v}% monster upkeep",
    "wh3_dlc23_effect_chd_lord_effect_missile_strength_missile_warmachines_zhatan":
                                                           "+{v}% war machine missile strength",
}

# Ability / attribute / status effects, by slot. EVERY key here was verified to sit on a
# vanilla *Chaos Dwarf* ancillary (db.pack ancillary_to_effects_tables), which is the only
# proof that matters - an ability bound to another race silently does nothing. Houses are
# dealt from these pools by index, so neighbouring houses do not get the same item ability.
#
#   attribute -> a permanent battle attribute (fear, vanguard, perfect vigour ...)
#   special   -> a passive ability, or a contact/status effect on the wielder's attacks
#   active    -> a clickable item ability, the reason a Unique is worth chasing
# Extra-kind pools for the Rare/Rare/Unique rungs. Two rules, both learned the hard way.
#
# 1. GENERICALLY NAMED only. 23 of the original 50 keys granted an ability named after a
#    specific vanilla artefact, so a derpy Unique announced 'Ability: "The Graven Sceptre"'.
#
# 2. Bound spells come from the FOUR LORES CHAOS DWARVES ACTUALLY CAST - Hashut, Fire,
#    Death and Metal. Fixing rule 1 by picking any generically-named spell put Lore of
#    Tzeentch (Infernal Gateway), Heavens (Chain Lightning), Slaanesh (Word of Pain), Life
#    (Earth Blood, Dwellers Below) and Dark Elf (Whip of Misery) spells on Dawi Zharr
#    followers, which reads just as wrong as rule 1 did.
#
#    WH3 exposes no lore column this can be read from - there is no magic_spells or
#    spell_lores table, and only three bound spells carry a dlc23 key (Hell Hammer and
#    Burning Wrath, which are Hashut, plus Shield of Thorns which is Lore of Life and is
#    NOT used here). So the twelve below are assigned by Warhammer canon, and every key was
#    confirmed present in the live effect table on 2026-08-25:
#      Hashut  Hell Hammer, Burning Wrath
#      Fire    Fireball, Flame Storm, Burning Head, Cascading Fire Cloak
#      Death   Spirit Leech, Wind of Death, The Fate of Bjuna, The Purple Sun of Xereus
#      Metal   Transmutation of Lead, Gehenna's Golden Hounds
#
# It did not used to be. 23 of the 50 keys granted an ability named after a specific vanilla
# artefact, so a derpy Unique announced 'Ability: "The Graven Sceptre"' - handing the player
# someone else's relic under our own item's name. Verified 2026-08-25 by reading each key's
# localised name out of the live effect table: anything reading Ability: "<An Artefact>" is
# banned here. Bound lore spells are fine - a spell belongs to a lore, not to an item, so
# "this blade casts Hell Hammer" reads correctly.
ABILITY = {
    "weapon": {
        "attribute": ["wh_main_effect_attribute_enable_causes_fear",
                      "wh3_main_effect_attribute_wallbreaker",
                      "wh_main_effect_attribute_enable_vanguard_deployment"],
        "special":   ["wh2_dlc10_effect_character_stat_enable_sundering_attacks",
                      "wh3_dlc20_effect_enables_warpflame_attacks",
                      "wh_main_effect_character_stat_enable_magic_attacks",
                      "wh3_dlc26_effect_contact_phase_inevitable_end"],
        "active":    ["derpy_chd_effect_ability_enable_ruinous_edge",
                      "derpy_chd_effect_ability_enable_tithe_of_blood",
                      "derpy_chd_effect_ability_enable_slag_temper",
                      "derpy_chd_effect_ability_enable_oathbreakers_due",
                      "derpy_chd_effect_ability_enable_rendering_stroke"],
    },
    "armour": {
        "attribute": ["wh_main_effect_attribute_enable_expert_charge_defence",
                      "wh2_dlc10_effect_attribute_enable_perfect_vigour",
                      "wh_main_effect_attribute_enable_causes_fear"],
        "special":   ["wh3_main_effect_battle_barrier_health_add",
                      "wh_main_effect_attribute_enable_unbreakable",
                      "wh_main_effect_attribute_enable_immune_to_psychology"],
        "active":    ["derpy_chd_effect_ability_enable_anvil_stance",
                      "derpy_chd_effect_ability_enable_slagskin",
                      "derpy_chd_effect_ability_enable_unyielding_guard",
                      "derpy_chd_effect_ability_enable_blackshard_set",
                      "derpy_chd_effect_ability_enable_cinder_ward"],
    },
    "banner": {
        "attribute": ["wh_main_effect_attribute_enable_vanguard_deployment",
                      "wh3_dlc23_effect_enable_attribute_immpsy_hobgoblins",
                      "wh2_dlc10_effect_attribute_enable_perfect_vigour"],
        "special":   ["wh3_main_effect_battle_barrier_health_add",
                      "wh3_dlc23_effect_settlement_walls_damage_when_sieged_scripted",
                      "wh_main_effect_attribute_enable_immune_to_psychology"],
        "active":    ["derpy_chd_effect_ability_enable_the_hosts_fury",
                      "derpy_chd_effect_ability_enable_iron_discipline",
                      "derpy_chd_effect_ability_enable_advance_unbroken",
                      "derpy_chd_effect_ability_enable_tally_of_the_fallen",
                      "derpy_chd_effect_ability_enable_smoke_of_zharr"],
    },
    "follower": {
        "attribute": ["wh2_dlc09_effect_force_army_campaign_attrition_desert_immunity",
                      "wh2_twa03_attrition_immunity_high_seas_reef_storm",
                      "wh_main_effect_attribute_enable_vanguard_deployment"],
        "special":   ["wh2_main_effect_force_army_campaign_experience_all",
                      "wh2_dlc12_effect_magic_cooldown_all_lores",
                      "wh2_main_effect_agent_action_success_chance_enemies_in_region",
                      "wh3_dlc23_effect_targeting_range_hashut"],
        "active":    ["derpy_chd_effect_ability_enable_retainers_counsel",
                      "derpy_chd_effect_ability_enable_overseers_lash",
                      "derpy_chd_effect_ability_enable_bodyguards_oath",
                      "derpy_chd_effect_ability_enable_hell_works_labour",
                      "derpy_chd_effect_ability_enable_press_ganged_zeal"],
    },
    "talisman": {
        "attribute": ["wh_main_effect_attribute_enable_immune_to_psychology",
                      "wh2_dlc10_effect_attribute_enable_perfect_vigour",
                      "wh_main_effect_attribute_enable_unbreakable"],
        "special":   ["wh3_main_effect_battle_barrier_health_add",
                      "wh_main_effect_attribute_enable_causes_fear",
                      "wh3_dlc26_effect_contact_phase_inevitable_end"],
        "active":    ["derpy_chd_effect_ability_enable_warding_sigil",
                      "derpy_chd_effect_ability_enable_stonewrought_ward",
                      "derpy_chd_effect_ability_enable_null_charm",
                      "derpy_chd_effect_ability_enable_bound_reprieve",
                      "derpy_chd_effect_ability_enable_ancestors_regard"],
    },
    "enchanted_item": {
        "attribute": ["wh_main_effect_attribute_enable_vanguard_deployment",
                      "wh2_dlc09_effect_force_army_campaign_attrition_desert_immunity",
                      "wh2_dlc10_effect_attribute_enable_perfect_vigour"],
        "special":   ["wh2_dlc12_effect_magic_cooldown_all_lores",
                      "wh3_dlc23_effect_targeting_range_hashut",
                      "wh2_main_effect_force_army_campaign_experience_all"],
        "active":    ["derpy_chd_effect_ability_enable_emberflare",
                      "derpy_chd_effect_ability_enable_arcane_surge",
                      "derpy_chd_effect_ability_enable_veilstep",
                      "derpy_chd_effect_ability_enable_binders_focus",
                      "derpy_chd_effect_ability_enable_furnace_light"],
    },
}

# Scope for keys vanilla does NOT put on an ancillary, so anc_effect_scopes.SCOPE has no
# entry. Everything else takes vanilla's own scope - see resolve_scope().
FALLBACK_SCOPE = {
    "wh3_dlc23_effect_pooled_resource_conclave_influence_mod_all_sources": FACT,
    "wh3_dlc23_pooled_resource_chd_labour_per_turn": FACT,
    "wh3_dlc23_effect_force_chd_campaign_post_battle_labour": ARMY,
    "wh3_dlc23_effect_upkeep_chd_all_monster": FACT,
    "wh3_dlc23_faction_political_diplomacy_mod_astragoth": FACT,
    "wh3_dlc23_effect_agent_recruitment_xp_chd_daemonsmith_sorcerer": FACT,
    "wh_main_effect_public_order_global": FACT,
    "wh_main_effect_technology_research_rate_mod": FACT,
    "wh_main_effect_force_stat_armour": ARMY,
}


def resolve_scope(key, default):
    """Vanilla's own scope wins. Scope is not a free choice - the wrong one is silent.

    wh_main_effect_force_stat_leadership_enemy_unit at general_to_force_own debuffs your
    OWN army; vanilla scopes it general_to_force_enemy_regionwide. Twenty-one keys were
    wrong before this lookup replaced hand-picked scopes.
    """
    return VANILLA_SCOPE.get(key) or FALLBACK_SCOPE.get(key) or default

# These carry a magnitude rather than being a simple on/off flag.
SCALED_EXTRAS = {
    "wh3_main_effect_battle_barrier_health_add": 200,
    "wh2_main_effect_force_army_campaign_experience_all": 2,
    "wh2_dlc12_effect_magic_cooldown_all_lores": -10,
    "wh2_main_effect_agent_action_success_chance_enemies_in_region": 10,
    "wh3_dlc23_effect_targeting_range_hashut": 10,
    "wh3_dlc23_effect_settlement_walls_damage_when_sieged_scripted": 10,
}

_STRIP = re.compile(
    r"^(wh[0-9a-z]*_(main|dlc[0-9]+|twa[0-9]+|pro[0-9]+)_)?"
    r"(effect_)?(chd_)?(item_)?(passive_)?(ability_)?(enable[sd]?_)?"
    r"(attribute_)?(enable_)?(character_stat_)?(force_army_campaign_)?"
    r"(contact_phase_)?(effect_)?")


def pretty(key):
    """A readable ability name from an effect key - the panel names it, we only describe."""
    t = _STRIP.sub("", key)
    t = t.replace("_", " ").strip()
    return t[:1].upper() + t[1:] if t else key


# Auto-derived names that read badly get an explicit one.
EXTRA_LABEL = {
    "wh_main_effect_character_stat_enable_magic_attacks": "attacks become magical",
    "wh2_dlc10_effect_character_stat_enable_sundering_attacks": "attacks sunder armour",
    "wh3_dlc20_effect_enables_warpflame_attacks": "attacks become warpflame",
    "wh3_dlc26_effect_contact_phase_inevitable_end": "attacks apply Inevitable End",
    "wh2_main_effect_force_army_campaign_experience_all": "+{v} army experience ranks",
    "wh2_dlc12_effect_magic_cooldown_all_lores": "{v}% spell cooldown, all lores",
    "wh2_main_effect_agent_action_success_chance_enemies_in_region":
        "+{v}% enemy agent action failure in the region",
    "wh3_dlc23_effect_targeting_range_hashut": "+{v}% targeting range",
    "wh3_main_effect_battle_barrier_health_add": "+{v} barrier health",
    "wh3_main_effect_attribute_wallbreaker": "attribute: Wallbreaker",
    "wh3_dlc23_effect_settlement_walls_damage_when_sieged_scripted":
        "+{v}% wall damage when besieging",
    "wh2_dlc09_effect_force_army_campaign_attrition_desert_immunity": "immune to desert attrition",
    "wh2_twa03_attrition_immunity_high_seas_reef_storm": "immune to sea attrition",
    "wh3_dlc23_effect_enable_attribute_immpsy_hobgoblins": "attribute: Hobgoblins immune to psychology",
    "wh_main_effect_attribute_enable_causes_fear": "attribute: Causes Fear",
    "wh_main_effect_attribute_enable_vanguard_deployment": "attribute: Vanguard Deployment",
    "wh_main_effect_attribute_enable_expert_charge_defence": "attribute: Expert Charge Defence",
    "wh2_dlc10_effect_attribute_enable_perfect_vigour": "attribute: Perfect Vigour",
    "wh3_dlc23_item_passive_talisman_of_obsidian": "passive ability: Talisman of Obsidian",
    "wh3_dlc23_item_passive_enable_life_bane_blade": "passive ability: Life Bane Blade",
}


# Display name for each bound spell, so the Effect column reads the way the game does
# rather than a prettified key ("Bound word of pain 1use", "Bonecrusher bound"). Taken from
# each effect's own localised name in the live effect table.
BOUND_SPELL = {
    # our own abilities - tools/gen_custom_abilities.py
    "derpy_chd_effect_ability_enable_ruinous_edge": "Ruinous Edge",
    "derpy_chd_effect_ability_enable_tithe_of_blood": "Tithe of Blood",
    "derpy_chd_effect_ability_enable_slag_temper": "Slag-Temper",
    "derpy_chd_effect_ability_enable_oathbreakers_due": "Oathbreaker's Due",
    "derpy_chd_effect_ability_enable_rendering_stroke": "Rendering Stroke",
    "derpy_chd_effect_ability_enable_anvil_stance": "Anvil Stance",
    "derpy_chd_effect_ability_enable_slagskin": "Slagskin",
    "derpy_chd_effect_ability_enable_unyielding_guard": "Unyielding Guard",
    "derpy_chd_effect_ability_enable_blackshard_set": "Blackshard Set",
    "derpy_chd_effect_ability_enable_cinder_ward": "Cinder-Ward",
    "derpy_chd_effect_ability_enable_the_hosts_fury": "The Host's Fury",
    "derpy_chd_effect_ability_enable_iron_discipline": "Iron Discipline",
    "derpy_chd_effect_ability_enable_advance_unbroken": "Advance Unbroken",
    "derpy_chd_effect_ability_enable_tally_of_the_fallen": "Tally of the Fallen",
    "derpy_chd_effect_ability_enable_smoke_of_zharr": "Smoke of Zharr",
    "derpy_chd_effect_ability_enable_retainers_counsel": "Retainer's Counsel",
    "derpy_chd_effect_ability_enable_overseers_lash": "Overseer's Lash",
    "derpy_chd_effect_ability_enable_bodyguards_oath": "Bodyguard's Oath",
    "derpy_chd_effect_ability_enable_hell_works_labour": "Hell-Works Labour",
    "derpy_chd_effect_ability_enable_press_ganged_zeal": "Press-Ganged Zeal",
    "derpy_chd_effect_ability_enable_warding_sigil": "Warding Sigil",
    "derpy_chd_effect_ability_enable_stonewrought_ward": "Stonewrought Ward",
    "derpy_chd_effect_ability_enable_null_charm": "Null Charm",
    "derpy_chd_effect_ability_enable_bound_reprieve": "Bound Reprieve",
    "derpy_chd_effect_ability_enable_ancestors_regard": "Ancestor's Regard",
    "derpy_chd_effect_ability_enable_emberflare": "Emberflare",
    "derpy_chd_effect_ability_enable_arcane_surge": "Arcane Surge",
    "derpy_chd_effect_ability_enable_veilstep": "Veilstep",
    "derpy_chd_effect_ability_enable_binders_focus": "Binder's Focus",
    "derpy_chd_effect_ability_enable_furnace_light": "Furnace-Light",

    "wh3_dlc23_item_ability_enable_spell_hell_hammer": "Hell Hammer",
    "wh3_dlc23_item_ability_enable_spell_burning_wrath": "Burning Wrath",
    "wh3_main_effect_ability_enable_bound_transmutation_of_lead": "Transmutation of Lead",
    "wh2_dlc10_effect_ability_enable_bound_assault_of_stone": "Assault of Stone",
    "wh3_dlc26_effect_ability_enable_bonecrusher_bound": "Bonecrusher",
    "wh3_main_effect_ability_enable_bound_spirit_leech": "Spirit Leech",
    "wh3_dlc20_effect_ability_enable_bound_lesser_doombolt": "Lesser Doombolt",
    "wh3_main_effect_ability_enable_bound_cascading_fire_cloak": "Cascading Fire Cloak",
    "wh3_main_effect_ability_enable_bound_earth_blood": "Earth Blood",
    "wh3_main_effect_ability_enable_bound_wall_of_wind_and_fire": "Wall of Wind & Fire",
    "wh3_main_effect_ability_enable_bound_siegebreaker_2": "Siegebreaker",
    "wh3_dlc20_effect_ability_enable_bound_flame_storm": "Flame Storm",
    "wh3_dlc25_effect_ability_enable_magma_storm": "Magma Storm",
    "wh3_dlc25_effect_ability_enable_bound_ashes_and_dust": "Ashes & Dust",
    "wh3_dlc25_effect_ability_enable_bound_burning_head": "Burning Head",
    "wh3_dlc20_effect_ability_enable_bound_infernal_gateway": "Infernal Gateway",
    "wh3_dlc27_effect_ability_enable_bound_word_of_pain_1use": "Word of Pain",
    "wh3_main_effect_ability_enable_bound_enfeebling_foe": "Enfeebling Foe",
    "wh2_dlc15_effect_magic_heavens_enable_bound_chain_lightning": "Chain Lightning",
    "wh2_dlc15_effect_ability_enable_bound_wind_of_death": "Wind of Death",
    "wh3_dlc27_effect_ability_enable_soul_stealer": "Soul Stealer",
    "wh3_dlc20_effect_ability_enable_bound_slicing_shards": "Slicing Shards",
    "wh3_dlc20_effect_ability_enable_bound_stream_of_corruption": "Stream of Corruption",
    "wh3_dlc20_effect_ability_enable_bound_penumbral_pendulum": "The Penumbral Pendulum",
    "wh3_dlc27_effect_ability_enable_bound_the_withering": "The Withering",
    "wh_main_effect_ability_enable_bound_fireball": "Fireball",
    "wh2_dlc16_effect_ability_enable_bound_dwellers_below": "The Dwellers Below",
    "wh_dlc06_effect_ability_enable_bound_vindictive_glare": "Vindictive Glare",
    "wh2_main_effect_ability_enable_bound_whip_of_agony": "Whip of Misery",
    "wh3_main_effect_ability_enable_fire_breath": "Fire Breath",
    "wh_main_effect_ability_enable_the_hunger": "The Hunger",
    "wh3_dlc23_effect_ability_enable_stone_mantle": "Stone Mantle",
    "wh3_main_effect_ability_enable_bound_the_fate_of_bjuna": "The Fate of Bjuna",
    "wh2_dlc11_effect_ability_enable_bound_purple_sun_of_xereus": "The Purple Sun of Xereus",
    "wh3_dlc20_effect_ability_enable_bound_gehennas_golden_hounds": "Gehenna's Golden Hounds",
}


def extra_label(key, v=1):
    if key in EXTRA_LABEL:
        t = EXTRA_LABEL[key]
        return t.format(v=(f"+{v}" if v > 0 and t.startswith("{v}") else v)) if "{v}" in t else t
    if "passive_ability_enable" in key or "item_passive" in key:
        return f"passive ability: {pretty(key)}"
    if key in BOUND_SPELL:
        return f"ACTIVE ability: {BOUND_SPELL[key]}"
    if "ability_enable" in key or "item_ability" in key:
        return f"ACTIVE ability: {pretty(key)}"
    if "attribute" in key:
        return f"attribute: {pretty(key)}"
    if "_attacks" in key or "contact_phase" in key:
        return f"attacks apply {pretty(key)}"
    if "attrition_immunity" in key or "immunity" in key:
        return f"immune to {pretty(key)}"
    return pretty(key)


# Keys whose polarity is not obvious from the name. Surfaced in the Notes column.
SIGN_RISK = {
    "wh_main_effect_character_stat_miscast",
    "wh_main_effect_force_all_campaign_upkeep",
    "wh3_dlc23_effect_upkeep_chd_artillery_warmachines",
    "wh3_dlc23_chd_effect_reduced_recruit_cost_bull_centaurs",
    "wh3_dlc23_chd_effect_reduced_recruit_cost_kdaai",
    "wh3_dlc23_chd_effect_reduced_recruit_cost_infernal_guard",
    "wh3_dlc23_chd_effect_reduced_recruit_cost_artillery_warmachines",
    "wh3_dlc23_effect_upkeep_chd_all_monster",
}
FLAGS = {  # enable-style effects: value is always 1, never scaled
    "wh2_main_effect_character_stat_enable_flaming_attacks",
    "wh_main_effect_attribute_enable_immune_to_psychology",
    "wh_main_effect_attribute_enable_unbreakable",
}

# Per-house banner art. Every banner used to share one ancillary_types key, so all 65 drew
# the same Dwarf-Hide Banner icon. These are vanilla ancillary_types keys - no new rows and
# no new .png needed, the type key IS the icon. Five distinct icons per house, ordered so
# the two assignable standards (rungs 3-4, see STANDARD_RUNGS) get the strongest art, and
# the six real Chaos Dwarf banner icons land on the houses they belong to:
#   oath_of_contempt -> Khorakk (oaths)      hobgoblin_standard -> Slaves
#   banner_of_the_khanate -> Uzkulak         hellbound_standard -> Bzaark (daemonbinding)
#   eye_of_hashut -> Astragoth (prophet)     standard_of_zharr -> Zhatan (the Tower)
# The rest are Chaos, Dwarf and forge banners. A few plain rung-0 pennants repeat across
# distant houses; within a house all five always differ.
BANNER_ICONS = {
    "House of Khorakk": [
        "wh_main_anc_magic_standard_gleaming_pennant",
        "wh3_dlc26_golgfag_contract_anc_banner_undying_will",
        "wh_dlc03_anc_magic_standard_banner_of_outrage",
        "wh3_main_anc_magic_standard_skull_totem",
        "wh3_dlc23_anc_banner_chd_oath_of_contempt"],
    "House of Baal": [
        "wh_main_anc_magic_standard_banner_of_lost_holds",
        "wh3_main_anc_magic_standard_revered_banner_of_the_ancestors",
        "wh_main_anc_magic_standard_banner_of_the_barrows",
        "wh2_main_anc_magic_standard_the_blood_banner",
        "wh3_main_anc_magic_standard_icon_of_sorcery"],
    "Fists of Hashut": [
        "wh3_main_anc_magic_standard_ragbanner",
        "wh3_dlc26_golgfag_contract_anc_banner_martial_prowess",
        "wh_main_anc_magic_standard_banner_of_rage",
        "wh3_main_anc_magic_standard_cannibal_totem",
        "wh_main_anc_magic_standard_banner_of_eternal_flame"],
    "Horns of Hashut": [
        "wh_main_anc_magic_standard_banner_of_swiftness",
        "wh3_dlc26_golgfag_contract_anc_banner_glorious_charge",
        "wh_dlc03_anc_magic_standard_the_beast_banner",
        "wh3_main_anc_magic_standard_trophy_of_killers",
        "wh3_main_anc_magic_standard_bull_standard"],
    "Slaves of the Black Dwarf": [
        "wh2_main_anc_magic_standard_dwarf_hide_banner",
        "wh3_dlc26_golgfag_contract_anc_banner_bulwark_of_the_gate",
        "wh_dlc03_anc_magic_standard_manbane_standard",
        "wh3_dlc23_anc_banner_chd_hobgoblin_standard",
        "wh_main_anc_magic_standard_steel_standard"],
    "Labourfleet of Uzkulak": [
        "wh_main_anc_magic_standard_rangers_standard",
        "wh_main_anc_magic_standard_war_banner",
        "wh3_dlc26_golgfag_contract_anc_banner_runes_of_protection",
        "wh3_dlc23_anc_banner_chd_banner_of_the_khanate",
        "wh2_main_anc_magic_standard_storm_banner"],
    "Black Kraken Armada": [
        "wh2_main_anc_magic_standard_battle_banner",
        "wh3_main_anc_magic_standard_lifetaker_banner",
        "wh_main_anc_magic_standard_wailing_banner",
        "wh_main_anc_magic_standard_the_screaming_banner",
        "wh3_main_anc_magic_standard_great_icon_of_despair"],
    "House of Bzaark": [
        "wh_main_anc_magic_standard_blasted_standard",
        "wh2_dlc17_anc_banner_banner_of_unholy_exultation",
        "wh3_main_anc_magic_standard_great_standard_of_sundering",
        "wh3_main_anc_magic_standard_icon_of_endless_war",
        "wh3_dlc23_anc_banner_chd_hellbound_standard"],
    "Snakebeard's Artificers": [
        "wh3_dlc26_golgfag_contract_anc_banner_black_powder_aplenty",
        "wh_dlc03_anc_magic_standard_totem_of_rust",
        "wh_main_anc_magic_standard_razor_standard",
        "wh3_dlc26_golgfag_contract_anc_banner_hellforge_blades",
        "wh3_dlc25_anc_banner_rune_of_the_furnace"],
    "House of Azeros": [
        "wh_main_anc_magic_standard_gleaming_pennant",
        "wh3_main_anc_magic_standard_banner_of_praag",
        "wh3_main_anc_magic_standard_standard_of_chaos_glory",
        "wh_dlc03_anc_magic_standard_totem_of_rust",
        "wh3_main_anc_magic_standard_banner_of_hellfire"],
    "Astragoth Ironhand": [
        "wh_main_anc_magic_standard_rangers_standard",
        "wh_main_anc_magic_standard_standard_of_discipline",
        "wh2_main_anc_magic_standard_dread_banner",
        "wh3_main_anc_magic_standard_icon_of_sorcery",
        "wh3_dlc23_anc_banner_chd_eye_of_hashut"],
    "Drazhoath the Ashen": [
        "wh2_main_anc_magic_standard_battle_banner",
        "wh_main_anc_magic_standard_war_banner",
        "wh3_main_anc_magic_standard_icon_of_endless_war",
        "wh_main_anc_magic_standard_banner_of_eternal_flame",
        "wh3_main_anc_magic_standard_banner_of_unholy_victory"],
    "Zhatan the Black": [
        "wh2_main_anc_magic_standard_dwarf_hide_banner",
        "wh_main_anc_magic_standard_steel_standard",
        "wh2_dlc11_anc_magic_standard_bloodied_banner_of_slayers",
        "wh3_dlc23_anc_banner_chd_standard_of_zharr",
        "wh3_main_anc_magic_standard_blood_feasters_banner"],
    # All six real Chaos Dwarf banner icons were already spoken for by the thirteen above,
    # so Ghorth reuses vanilla art the way the rung-0 pennants already do. Two of the five
    # are also Astragoth's, which is the right pair to share - both hold Conclave seats.
    "Ghorth the Cruel": [
        "wh3_main_anc_magic_standard_ragbanner",
        "wh_main_anc_magic_standard_wailing_banner",
        "wh2_main_anc_magic_standard_dread_banner",
        "wh3_main_anc_magic_standard_great_icon_of_despair",
        "wh3_main_anc_magic_standard_icon_of_sorcery"],
}

# The in-game description, shown above the effect list. FLAVOUR only - the panel renders the
# effects itself. One line per item, all 430 distinct: the old scheme was a per-house-per-slot
# sentence plus one of five rarity clauses, so every fifty-second item read identically.
#
# Voice follows CA's own Chaos Dwarf ancillary text - dry, cruel, concrete, usually a
# sardonic second sentence ("Hashut sees all. Never forget."). Rung-4 items and anything
# bearing a lord's name nod to that lord's own loc in !aa_derpy_hashut_legendary_lords.pack.
# House -> lord comes from the Tower of Zharr seat table in that pack, NOT from the house
# name: Khorakk's lord is Urzkhal, and the Fists' is Balur.
# Attribution prefixed to every description, so an item's owning house is readable at a
# glance in a list of 430. Full sentences rather than f"From the {house}." because the
# article varies - "From Snakebeard's Artificers", and CA's own faction names already carry
# their "The". Each string is the faction's factions_screen_name as the player sees it:
# the ten mod houses from derpy_chd_ll_factions.loc, the three CA lords from vanilla
# (wh3_dlc23_chd_astragoth is "Disciples of Hashut", not anything with "Astragoth" in it).
# Colour for the "From the ..." attribution, by Tower of Zharr district, so the four
# groups read apart at a glance. [[col:name]]...[[/col]] takes a NAME from a fixed palette -
# there is no hex form anywhere in vanilla's 4,530 uses, so a house's own
# factions_tables.primary_colour_hex cannot be used here. These four are the best-attested
# names in vanilla loc (red 1649, yellow 1549, green 854, magic 140).
#
# UNVERIFIED IN GAME: no vanilla ancillary puts a tag inside ancillaries_colour_text. The
# same card renders ancillary_uniqueness_groupings_onscreen_name, which IS colour-tagged by
# CA, so the renderer parses tags - but this field has no precedent. If it does not, the
# panel prints the tag literally; delete this dict's use in build() to revert.
DISTRICT_COL = {
    "Bloodline": "red",       # blood, lineage, oaths
    "Thrall":    "green",     # hobgoblin slave-stock
    "Forge":     "yellow",    # molten metal
    "Vanilla":   "magic",     # CA's own lords
}

HOUSE_OF = {
    "House of Khorakk":          "From the House of Khorakk.",
    "House of Baal":             "From the House of Baal.",
    "Fists of Hashut":           "From the Fists of Hashut.",
    "Horns of Hashut":           "From the Horns of Hashut.",
    "Slaves of the Black Dwarf": "From the Slaves of the Black Dwarf.",
    "Labourfleet of Uzkulak":    "From the Labourfleet of Uzkulak.",
    "Black Kraken Armada":       "From the Black Kraken Armada.",
    "House of Bzaark":           "From the House of Bzaark.",
    "Snakebeard's Artificers":   "From Snakebeard's Artificers.",
    "House of Azeros":           "From the House of Azeros.",
    "Astragoth Ironhand":        "From the Disciples of Hashut.",
    "Drazhoath the Ashen":       "From the Legion of Azgorh.",
    "Zhatan the Black":          "From the Warhost of Zharr.",
    # Read out of vanilla text/db/factions__.loc, not guessed - his factions_screen_name.
    # (His attack string says "Overlords of Zharrduk"; the other thirteen use the former.)
    "Ghorth the Cruel":          "From the Servants of the Conclave.",
}

DESC = {
    "House of Khorakk": dict(
        follower=[
            "He does not fight. He writes down who owes what, and the House sends someone else to collect.",
            "Keeps the ledger of sworn words. An oath he has not witnessed does not count, and one he has is never forgotten.",
            "The mask is not for fear. It is so the condemned cannot tell which of his creditors is holding the axe.",
            "Every hold in the Dark Lands owes Khorakk something. He is the one who remembers exactly how much.",
            "Urzkhal's chains hold slaves. This one is held by an oath, which the Chainlord considers the stronger of the two."],
        banner=[
            "A strip of hide with notches cut into it. Each notch was a Dawi Zharr who died still owing the House money.",
            "Two names, stitched facing each other. Neither party may lower it until the debt between them is settled.",
            "Carried in front of the army marching to punish the oathbreaker, so that he can see it coming for some time.",
            "The skulls are rotated seasonally. There is never a shortage, and an empty post is taken as an admission of weakness.",
            "Raised only when the House itself takes the field. The iron crown atop it has never been worn by anyone still living."],
        weapon=[
            "Issued to collectors working the lower terraces. Persuasion first, obviously, but the cleaver saves a great deal of talking.",
            "The head is cast from the melted-down oath-rings of those who broke them. It is heavier every year.",
            "Each skull on the chain was a debtor. Striking with them makes a sound the Dawi Zharr find reassuring.",
            "The House does not forgive. It merely schedules. This is what arrives when the appointment comes due.",
            "Hashut's horns cap the haft. Urzkhal borrowed it once, returned it promptly, and has never asked again."],
        armour=[
            "Cured in furnace runoff. It stinks, it is stiff, and it has kept more collectors alive than any oath ever did.",
            "Every plate is stamped with an account still open. The wearer is not permitted to have it polished.",
            "Beaten into the shape of Hashut's own head, so the last thing a defaulter sees is the face of the creditor's god.",
            "Worn by seven masters of the House in turn. The dents from the first four were deliberately left in.",
            "The full regalia of Khorakk, worn once a generation. Whoever puts it on is thereafter the debt, not the collector."]),

    "House of Baal": dict(
        follower=[
            "Records births, deaths, and which of the two was more useful to the House.",
            "He can recite nine generations without pausing. He is not permitted to write any of it down.",
            "Runs the ceremonies that keep the ancestors quiet. They are not, strictly speaking, dead enough to stay that way.",
            "Hears what the elders would rather not say aloud, and reminds them of it at useful moments.",
            "Speaks only in the cadence of the House's founder. Gargath finds the effect useful when binding something that argues back."],
        banner=[
            "A name, a date, and the mark of who begat whom. Baal considers this sufficient decoration.",
            "Nine strips of hide, one per generation. A tenth is added when the ninth is proven beyond dispute.",
            "Nine death-masks in miniature, hung in order of seniority. They are said to argue on windy days.",
            "The oldest cloth in the Bloodline quarter, and the only one never taken. It goes to whichever unit is least likely to lose it.",
            "Bears the sigil of the first father of Baal. Gargath raises it when he wants the daemons to understand who is speaking."],
        weapon=[
            "Used for cutting names into stone. It works on other materials, though the House prefers not to discuss which.",
            "Scored with the full binding-rite of the House. Reading it aloud is discouraged while holding it.",
            "Volcanic glass, kept sharp by never being cleaned. What has dried on it is part of the edge now.",
            "Allegedly a tooth of the House's founder, set into a hilt. Nobody in Baal has been foolish enough to have it examined.",
            "The blade the first father carried, and the last thing nine generations of rivals ever saw. Gargath keeps it sheathed, which everyone finds worse."],
        armour=[
            "Woven from ash-choked fibre. Cheap, fireproof, and the colour hides most of what happens during a rite.",
            "Each scale bears an ancestor's mark. Losing one is a matter for the House, not for the armourer.",
            "Grown, not forged, in the rite-pits beneath the House. It is warm when nobody is wearing it.",
            "Nine layers, one per generation, each stitched by the one before. The innermost has not been unwrapped in two hundred years.",
            "The founder's own harness. It has outlasted every descendant who claimed to deserve it, and expects to outlast this one."]),

    "Fists of Hashut": dict(
        follower=[
            "Carries the altar's ash to the front and back again. It is a holy duty, which is how they justify not paying him.",
            "Whips himself before battle so the enemy understands what he is prepared to do to them.",
            "Keeps the coals lit. Should they go out, tradition says he goes into the altar to relight them.",
            "The first to the wall and the last to notice he is on fire. Balur promotes on exactly this basis.",
            "Screams the litanies that hold Balur's Legion together. He has not spoken quietly in forty years."],
        banner=[
            "Strips of cloth dragged through the altar's ashes. They leave a grey smear on everything they touch, the enemy included.",
            "Blessed at the Black Altar and never washed. The stains are the blessing.",
            "Torn a dozen times, restitched each time by whoever carried it and lived.",
            "The Fists do not feed the altar. The altar feeds on them, and this cloth marks whose turn it is.",
            "Cut from the altar's own drape. Balur's will fortifies whoever stands beneath it, and standing beneath it is not optional."],
        weapon=[
            "A heated iron, more useful for marking the faithful than for killing the faithless. It manages both.",
            "Cut from trees that grew in the altar's shadow. The wood burns without being lit.",
            "It does not draw blood so much as accept it. The wielder is expected to keep the offerings regular.",
            "A gauntlet of altar-iron. What it grips does not stop burning until the Fists say so.",
            "The relic the House takes its name from. It has been carried by eleven zealots and buried with none of them."],
        armour=[
            "Rags soaked in altar-ash. It smoulders quietly, which the wearer is told to consider an honour.",
            "They tighten during battle. The armourers insist this is intentional.",
            "Barbed inwards. The Fists hold that pain the enemy did not inflict is pain that cannot be taken away.",
            "Beaten out on the Black Altar itself, so it carries the altar's heat into the fight.",
            "Balur wore it at the walls and did not come off them. The plate remembers, and so does everyone who watched."]),

    "Horns of Hashut": dict(
        follower=[
            "Prods the Bull Centaurs into line. He is well aware this is a temporary arrangement.",
            "Knows every beast in the herd by the sound of its hooves, which is the only warning most of them give.",
            "Oversees the rendering pits. The herd's fallen are not wasted, and the herd approves.",
            "Decides when the charge goes in. He has never once been asked to decide when it stops.",
            "The eldest calf of Vraznak's own herd. Its ferocity is inherited, and the Horned One takes the credit anyway."],
        banner=[
            "A scrap of hide on a goad. It tells the herd which way to run, which is most of the job.",
            "Weighted at the base so it stays upright through a charge. Everything else does not.",
            "Carried at the point of the wedge. It has been through more shield walls than the bearer has.",
            "Capped with the horns of the herd's greatest bull. Vraznak's beasts follow it without being told twice.",
            "Hashut's own beast, rendered in iron and hide. When it moves the herd moves, and Vraznak merely points."],
        weapon=[
            "For steering beasts. It works on Hobgoblins, and the Horns see no reason to own two tools.",
            "Swung from the back of a charge. The maul is honestly the lesser part of the impact.",
            "Set against a charge rather than carried into one. The Horns rarely have cause to use it that way.",
            "Tipped with a bull's horn rather than steel, because the herd fights harder when it recognises the weapon.",
            "Taken from the beast Vraznak broke first. He has never named it, and the herd has never needed him to."],
        armour=[
            "Cheap plate over thick hide. It stops nothing well and everything a little.",
            "Horned, heavy, and worn low. Peripheral vision is not a concern to something that only charges forwards.",
            "Reforged from worn hoof-shoes. The herd finds this appropriate and the quartermaster finds it cheap.",
            "Plates cut from the pit's leavings. The Horns hold that a beast serves the herd twice.",
            "Barding for the firstborn, not the rider. Vraznak's mastery makes it ferocious; the armour only keeps it alive long enough."]),

    "Slaves of the Black Dwarf": dict(
        follower=[
            "Counts the chains, not the slaves. Chains are worth replacing.",
            "Runs one shaft and everything in it. Production is up; he does not say by what method.",
            "Promoted for keeping a column moving through a rockfall. The column was smaller afterwards, but it moved.",
            "Sets the marching pace for the whole host. It has not been reduced in his lifetime.",
            "Speaks the orders his master no longer bothers to. The stone in that throat has made brevity a virtue."],
        banner=[
            "Planted at the head of a labour column so the overseers know which one to shout at.",
            "The column has a front. Nobody has reported finding the back.",
            "Iron links stitched into the cloth. It is heavy on purpose, and the bearer is not relieved.",
            "The day's quota, raised where the Hobgoblins can read it. They are given the numbers before the tools.",
            "Grey as its master, and about as yielding. Those who stand behind it learn to take a blow the way granite does."],
        weapon=[
            "Standard issue. It is replaced far more often than the overseers are.",
            "A length of slave-chain with something heavy on the end. The symbolism is not accidental.",
            "Named for what it does to shackles. It is never used to free anyone.",
            "Notched once per hundred taken alive. The rod has been replaced four times; the count has not been reset.",
            "The lash their master used before his hand set. It still hangs where he left it, and the columns still move faster when it is carried."],
        armour=[
            "Made from broken slave-chain. The Slaves waste nothing, least of all irony.",
            "Reinforced at the back, because the danger is rarely in front.",
            "Blackened by shaft-smoke and never cleaned. It marks rank more reliably than any badge.",
            "Every plate was once a manacle. The wearer is invited to consider which side of it he is on.",
            "Grey stone-dust worked into the steel, in imitation of a lord who is slowly becoming the mountain."]),

    "Labourfleet of Uzkulak": dict(
        follower=[
            "Counts what comes off the ships. Cargo and labour are the same column in his ledger.",
            "Walks the length of the convoy so that the convoy keeps walking.",
            "Owns the quay from the waterline to the warehouse doors. Nothing crosses either without his mark.",
            "Knows what every hold in Uzkulak is carrying, and what it is really carrying.",
            "Abnagg's own sailing-master. He has never lost a hull, and loses labour at a rate the ledgers call acceptable."],
        banner=[
            "Flown at the head of a column so the rear can see where the front got to.",
            "Uzkulak does not raid a coast. It arrives on it, unloads, and stays.",
            "Raised over a full hold. Empty ones do not get a banner.",
            "Carried by the Hobgoblin gangs, who understand it to mean the dockmaster is watching from somewhere.",
            "The whole fleet's colours, salt-rotted and never replaced. Abnagg holds that a new flag would imply the old one failed."],
        weapon=[
            "For hauling cargo. It hauls other things adequately.",
            "A pig of ballast iron with a handle driven through it. The Labourfleet builds down to a price.",
            "Meant for whatever comes up the slipway at night. It has never come back unused.",
            "Two blades on a length of chain, thrown low. It was designed to take masts down and adapted downward from there.",
            "It parted a Norscan cable in one swing and put the ship onto the rocks with all aboard. Abnagg had the cable brought back."],
        armour=[
            "White with salt after a single crossing. Scraping it is a punishment detail.",
            "Made to be worn for a fortnight without removal, because it usually is.",
            "Sealed at the joints against the water in the lower docks. The water is not the worst thing down there.",
            "Forged from iron pulled off the seabed. It rusts in a pattern the Fleet reads as a blessing.",
            "Abnagg's harness from the year the Fleet took the whole coast. It has been under water twice and lost neither time."]),

    "Black Kraken Armada": dict(
        follower=[
            "Reads the charts, and more usefully knows which of them are lies.",
            "Was taken off a Bretonnian merchantman. He has stopped complaining, mostly.",
            "Decides what is worth carrying home. His decisions are final and occasionally thrown overboard.",
            "Charts the water nobody sounds twice. What he has drawn there is not shown to the crews.",
            "Runs the lead hull of the Abyssal Fleet. Tordrek gives him a coast and expects it back in pieces."],
        banner=[
            "Run up as the boats go in. It means the same thing in every port on the Dark Lands coast.",
            "The Armada's mark, tarred against the spray. It has been recovered from three wrecks and looks it.",
            "The names of hulls lost with all hands. There is no room left on the cloth.",
            "Cut from a rival's mast after the Armada put the rival under. Flown upside down, which is not an accident.",
            "Black on black, visible only when it moves. Tordrek raises it when a coast is not to be raided so much as emptied."],
        weapon=[
            "For fish, in principle.",
            "Short, heavy, and no use at all beyond arm's length. Nothing on a deck is beyond arm's length.",
            "Set with a tooth from something the Armada dragged up and would rather not discuss.",
            "Cured tentacle, still faintly moving. The Armada's armourers do not handle it barehanded.",
            "Taken from the beast the Armada is named for, after it took four hulls. Tordrek considers the exchange favourable."],
        armour=[
            "Salvaged off the seabed with the previous owner still in it. He was removed.",
            "The growth is left on. It turns a blade about as well as an extra plate and costs nothing.",
            "Treated with kraken ink. In poor light the wearer is a shape and not much more.",
            "Scaled from something caught below the sounding line. It is cold to the touch in any weather.",
            "The full harness of the Armada's admiral, black and unpolished. Tordrek has worn it into water no other Dawi Zharr will enter."]),

    "House of Bzaark": dict(
        follower=[
            "Writes the binding-formulae in ash, so a mistake can be swept away before anyone reads it aloud.",
            "Fetches tools. It resents this enormously, which is rather the point of the binding.",
            "Can hold a minor daemon in a cage for a full watch. Bzaark considers this entry-level.",
            "Opens the veil and, more importantly, closes it. The House pays for the second part.",
            "A greater thing than the House should be able to hold. Bzaark's tome holds it anyway, and he checks the chain daily."],
        banner=[
            "A rag that was somewhere else for a moment. It has not hung correctly since.",
            "The cloth is a little transparent from certain angles. The House maintains that this is decorative.",
            "Ash from a failed binding, sewn into the weave. On still days it can be heard.",
            "The post a lesser daemon was pinned to for a century. Whatever it learned there soaked into the wood, and the engines beneath it run hot.",
            "Bzaark's own colours, marked with the sigils that keep his engines obedient. It is furious, and inscribed to stay that way."],
        weapon=[
            "A binding that failed halfway. The blade works; the House recommends not looking into the crack.",
            "For cutting sigils into iron while the iron is occupied. Precision matters more than force.",
            "It grows hotter the longer it is held. The House issues gloves and no guarantees.",
            "Something is in the head of it, and it wants out through whatever is in front.",
            "Forged half in this world. The other half is still where Bzaark found it, and it cuts from there."],
        armour=[
            "Woven of binding-ash. It smells of a rite that went badly and it cost nothing.",
            "Flayed from a bound thing that failed its purpose. It failed usefully.",
            "Runed inside and out. The inner runes are the ones that matter, and the wearer cannot check them.",
            "Blows land slightly to one side of where they were aimed. The House has never explained this and has never had to.",
            "A daemon worked into the plate rather than into an engine. Bzaark's finest binding, and the only one he wears."]),

    "Snakebeard's Artificers": dict(
        follower=[
            "Carries powder to the guns. Longevity is not part of the trade.",
            "Rifles bores by hand and refuses to explain how. Thymbrin permits the secrecy because the results hold up.",
            "Guards the plans. He has memorised them, which the House regards as a security problem.",
            "Signs off on every barrel that leaves the workshop. Nothing leaves that he has not signed.",
            "Trained to Thymbrin's own tolerances: every shot lands where it was aimed, or the work is done again."],
        banner=[
            "Hung over the bench. It has more oil on it than dye.",
            "The House sigil, stamped rather than sewn. Thymbrin finds embroidery imprecise.",
            "Given to the crew with the tightest grouping that season. It is competed for viciously.",
            "Raised over the battery. Beneath it the guns fire on a count, and Thymbrin's crews do not miss the count.",
            "The House colours, calibrated to a finger's width. Every gun beneath it is held to the same tolerance."],
        weapon=[
            "Fires reliably four times out of five. The workshop is aware of the fifth.",
            "Sighted in personally before issue. The Artificers do not believe in sighting in afterwards.",
            "Bored true and proofed twice. It costs what four ordinary ones cost and is worth six.",
            "Adjustable to a hair at three hundred paces. Thymbrin's perfectionism made it; his standards issue it to almost nobody.",
            "The one gun Thymbrin has never found fault with. He has tried, at length, and in writing."],
        armour=[
            "Leather and pockets. It stops sparks, which is most of what the workshop throws.",
            "Clockwork in the joints. It whirs, and the wearer stops noticing inside a week.",
            "Braced to absorb a hand-cannon's recoil. It absorbs other things adequately.",
            "A frame worn over the plate, taking the weight so the hands stay steady. The hands are the expensive part.",
            "Thymbrin's own harness, adjusted five hundred times and never once declared finished."]),

    "House of Azeros": dict(
        follower=[
            "Works the bellows until he cannot, and is then replaced without ceremony.",
            "Has survived long enough to be taught something. The House considers this an investment.",
            "Keeps the First Forge's coals at temperature. They have not gone out in living memory and he intends to keep it so.",
            "Runs the oldest fire in the House, and decides what is worth putting into it.",
            "Shapes fire the way others shape iron. Azeros keeps him because his elite come out cheaper to arm and quicker to field."],
        banner=[
            "Scorched at the edges on purpose. The House holds that an unburnt banner has not been anywhere.",
            "Raised when the forges are lit for war. The glow over Azeros can be seen from the Plain of Zharr.",
            "Carries a thread from the First Forge's original fire. It has been rewoven eleven times around that thread.",
            "Grey ash falls from it constantly and never runs out. Nobody in the House will say where it is stored.",
            "The oldest colours in the House, hung above the oldest fire. Azeros' tyranny is measured by what comes out from under it."],
        weapon=[
            "A short blade kept in the coals until issue. It cools slowly and cuts warm.",
            "Quenched in ash rather than water. The edge is worse and the burn is far better.",
            "Shaped in flame without a hammer touching it. The House will not say how, and the Flamewrights will not either.",
            "Glass drawn from the forge's throat, still glowing at the core. It shatters eventually. So does what it meets.",
            "Lit from the House's original fire and never permitted to go out. Azeros has carried it since the day he took the forge."],
        armour=[
            "Spun from forge-fibre. It will not burn, which is the only claim the House makes for it.",
            "Rings of forge-glass over cloth. It looks fragile and is spitefully not.",
            "Warm to the touch even in a Dark Lands winter. The wearer is never cold and rarely comfortable.",
            "It glows brighter as the fight goes on. The House regards being visible as an acceptable price for being terrifying.",
            "Beaten out on the House's founding anvil. Azeros wears it and the forges work harder, which he considers the entire point."]),

    "Astragoth Ironhand": dict(
        follower=[
            "Records the Conclave's rulings. He is not permitted to record the arguments.",
            "Tends the temple fires and the Sorcerer-Prophets who watch them. The fires are the less demanding of the two.",
            "Carries what the Prophet's hands no longer can, and says nothing about it, ever.",
            "Speaks the ruling once it is made. The Conclave finds this preferable to speaking themselves.",
            "Chosen by the eldest Sorcerer-Prophet alive. The honour is understood to be a sentence as much as a promotion."],
        banner=[
            "Marks a delegation. It confers no authority whatsoever and is treated as though it does.",
            "Inscribed in a script four Prophets old. Three of the four would have disputed the transcription.",
            "Grey and stiff as the ones who march under it. It does not furl.",
            "Raised over the Conclave's own guard. Hashut's word is said to carry further beneath it.",
            "Astragoth's colours, older than most holds in the Dark Lands. He has outlasted everyone who said they would fall."],
        weapon=[
            "For gesturing at things that need burning. It is surprisingly effective at closer ranges.",
            "A shepherd's crook, for a flock that would happily eat the shepherd.",
            "Named for the hand, not for the metal. The distinction stopped mattering some centuries ago.",
            "Every band of stone on the haft is a century Astragoth did not die. There is very little haft left.",
            "The eldest Sorcerer-Prophet says a thing and iron obliges. He says very few things now, and none of them twice."],
        armour=[
            "The dust settles into the weave and sets. Replacing them is easier than cleaning them.",
            "Worn by those who wish to imitate the Prophet. Some of them succeed, which is the risk.",
            "Plate shaped for a body that has begun to set. There is a fitting; there is not a refitting.",
            "Heavy as masonry and about as flexible. The wearer moves slowly and is not required to move faster.",
            "Astragoth's own harness, half armour and half scaffolding. Hashut's curse holds him upright; the plate merely agrees."]),

    "Drazhoath the Ashen": dict(
        follower=[
            "Sweeps the Black Fortress. There is always more ash, and there is always more sweeping.",
            "Feeds the Fortress forges. He has been told what happens if they cool, and he believes it.",
            "Keeps the fire-daemons inside their iron. The post is filled rather more often than the Legion advertises.",
            "Holds Azgorh while Drazhoath is in the field, which is most of the time.",
            "Works flame the way the Hellsmiths work metal. The Ashen Lord keeps him within shouting distance of the K'daai."],
        banner=[
            "Issued by the hundred to the Legion of Azgorh. Grey, and quickly greyer.",
            "The Fortress's own mark. Carried out of it far more often than back into it.",
            "Singed through in places and never repaired. The Legion holds that the holes are the record.",
            "Flown from the saddle of Drazhoath's own Bale Taurus. Where it passes, the ground sparks beneath the hooves.",
            "Drazhoath's colours, grey with the ash of everything the Legion has already burned. It is never washed and never needs to be."],
        weapon=[
            "Cut from a tree the Legion burned. It has been dry for a very long time.",
            "The head glows without fuel. The Hellsmiths stopped asking why.",
            "Channels the Fortress's own fire. It is heavier when hot, which is always.",
            "Forged in Azgorh's deepest hearth and quenched in nothing at all. It cooled on its own schedule.",
            "The Ashen Lord does not raise his voice. He raises this, and the Legion of Azgorh brings fire and ruin down upon the foe."],
        armour=[
            "Grey cloth over grey plate. Practical, in a fortress where everything is grey.",
            "Scales that hold the forge's heat for a full day's march.",
            "Beaten out in Azgorh with a bound flame in the coals. It is warm, and it does not dent.",
            "Worn by whoever holds the Black Fortress. It has had six owners; two of them handed it over.",
            "Drazhoath's own harness, ash-blackened and cool to the touch only from the outside."]),

    "Zhatan the Black": dict(
        follower=[
            "Beats the Infernal Guard's step. He has never been asked to beat a retreat and would not know how.",
            "Holds the line, and the men holding the line. Both by the throat, where required.",
            "Issues blackshard plate and accounts for every piece. The dead are expected to return theirs.",
            "Answers for the Tower of Zharr's lower gates. He has answered for them for ninety years.",
            "Hand-picked from the Infernal Guard, which was already hand-picked. Discipline is a trade, and Zhatan employs its practitioners."],
        banner=[
            "Carried at the end of the line, so that the line can find its end.",
            "Black cloth, blackshard fittings. The Guard is not interested in being seen from far away.",
            "Every plate on the staff came off a Guardsman who did not come back. There are a great many plates.",
            "The Tower's own sigil, taken into the field. Those who stand behind it find their will unshakeable, even at the end.",
            "The Guard does not break. Zhatan raises this anyway, so the enemy knows the formality has been observed."],
        weapon=[
            "Standard issue to sergeants. Recovered and reissued, indefinitely.",
            "Blackshard is poor steel and superb at being heavy. The Guard leans on the second quality.",
            "Swung on a count, in a line, alongside nine hundred others. Individually it is unremarkable.",
            "For Guardsmen who fail the standard. It has been used on the Guard more often than on anyone else.",
            "Issued to the Infernal Guard, and taken back from the dead ones. Zhatan has never had to issue this one twice."],
        armour=[
            "Cheap, black, and everywhere. The Guard is armoured in quantity first.",
            "Fitted to no one in particular, which is the point. Any Guardsman can wear any harness.",
            "Marked for the Tower garrison. Wearing it outside Zharr-Naggrund is a statement.",
            "Kept to a standard the rest of Zharr-Naggrund cannot meet, and Zhatan reminds them of it.",
            "The full blackshard harness of Zhatan's own. The Guard does not break, and neither, so far, has this."]),

    # Ghorth arrived as an arcane-item attribution only (HANDOFF_20260826_ARCANE_ITEMS.md)
    # and is now a full fourteenth set. He is CA's wh3_dlc23_chd_conclave, not one of the
    # Tower of Zharr houses, so he takes district "Vanilla" like the other three CA lords.
    # Unlike the thirteen above, his talisman and enchanted_item lines live here rather
    # than in EXTRA - EXTRA exists only to keep the original 260 literals untouched.
    "Ghorth the Cruel": dict(
        follower=[
            "Stands outside the chamber and decides who is expected. Nobody has ever been expected who did not first speak to him.",
            "Counts the hands, then counts them again if the first number was wrong. It is always the first number that was wrong.",
            "Can quote a ruling from four centuries back that settles today's argument. He is never asked whether it is the only one.",
            "Knows what every Sorcerer-Prophet would rather not have said. He is paid to keep knowing it, and paid rather well.",
            "Ghorth does not need him to speak. He needs him seen, in the gallery, taking notes nobody is permitted to read."],
        banner=[
            "Hung on the door of whoever has been called to answer. Attendance is not, strictly speaking, compulsory.",
            "Raised when the Conclave sits and lowered when it rises. It has been raised for eleven years.",
            "Carried behind the delegation sent to secure a vote. The delegation is armed, and the vote is secured.",
            "Read before the host marches. The omens have never once advised against it, which is taken as proof of the method.",
            "Every seal of the Conclave in one column, all agreeing. Three of the sealholders have been dead a while and agree still."],
        weapon=[
            "For tapping the floor when a speaker has run long. It is iron-shod, and speakers rarely run long twice.",
            "Struck once to close a session. Anything said afterwards is not on the record, and neither is anyone who says it.",
            "Held aloft while the verdict is read out. It has never yet been raised over an acquittal.",
            "The sixth decree is not written down anywhere. Every Sorcerer-Prophet knows it, and none of them will say it aloud.",
            "Ghorth reads the charge, the evidence and the sentence in one breath. He has never yet needed a second."],
        armour=[
            "Heavy, black, and cut so the wearer cannot be told from the rest of the chamber. That is the entire design brief.",
            "Every ruling the wearer has won, stitched inside where only he can read them. The outside is deliberately plain.",
            "Lined with what other Sorcerer-Prophets have confessed. Ghorth has it re-lined whenever the Conclave grows nervous.",
            "Worn only by whoever holds the high seat. It has been re-fitted twice in nine centuries and never re-tailored.",
            "The seat is not furniture. It is the argument that no vote has ever gone against him, worn where the chamber can see."],
        talisman=[
            "Handed in at the door and returned on leaving. Those not returned are investigated at some length.",
            "Lets one prophet vote in another's name. Ghorth holds nine of them and has never once said whose.",
            "Sealed shut around something written. Opening it is a capital matter, so nobody knows whether anything is inside.",
            "The high seat's own protection, renewed at every session. It has outlasted four attempts to sit in it uninvited.",
            "The Conclave cannot sit without quorum, and quorum cannot break while this is worn. It has not been off in eleven years."],
        enchanted_item=[
            "The wax never sets hard enough to be permanent. The Conclave has never asked why, and Ghorth has never explained.",
            "Who owes what, to whom, and since when. Nothing in it is money, which is precisely what makes it dangerous.",
            "Held to a wall it returns whatever was said on the other side. It is small enough to be a ring, and is worn as one.",
            "Motions the Conclave voted to seal rather than hear. They are all still in there, and they are all still valid.",
            "Every silence Ghorth has bought, and the price. The last column is blank, because none of them has been paid for yet."]),
}

# house -> (faction key, district, follower art type, per-slot effect pools).
# Each pool is [(key, scope, base value)] - the rarity ladder takes the first N and scales.
# Slot 1 is the slot's staple stat, slots 2-3 are the house's own flavour.
HOUSES = {
    "House of Khorakk": dict(
        faction="cr_chd_house_of_khorakk", district="Bloodline",
        art="wh3_dlc23_anc_follower_infernal_deathmask",
        weapon=[("wh_main_effect_character_stat_weapon_strength", SELF, 20),
                ("wh_main_effect_character_stat_bonus_vs_infantry", SELF, 10),
                ("wh_main_effect_character_stat_melee_attack", SELF, 8)],
        armour=[("wh_main_effect_character_stat_armour", SELF, 15),
                ("wh_main_effect_character_stat_physical_resistance", SELF, 10),
                ("wh_main_effect_character_stat_ward_save", SELF, 8)],
        banner=[("wh_main_effect_force_stat_leadership_enemy_unit", ARMY, -6),
                ("wh_main_effect_force_stat_melee_attack", ARMY, 6),
                ("wh_main_effect_character_stat_leadership_aura_size", SELF, 15)],
        follower=[("wh3_dlc23_effect_pooled_resource_conclave_influence_mod_all_sources", FACT, 8),
                  ("wh3_dlc23_chd_effect_xp_gain_rate_chd_warriors", ARMY, 12),
                  ("wh_main_effect_public_order_global", FACT, 3)],
        names=dict(
            weapon=["Tithe-Taker's Cleaver", "Oathbreaker's Maul", "Skull-Chained Gauntlets",
                    "Khorakk's Reckoning", "The Bull-Crowned Axe"],
            armour=["Slaghide Jerkin", "Ledger-Plate of Debts", "Warmask of the Bull",
                    "Bloodline Cuirass", "The Last Accounting"],
            banner=["Tally of the Fallen", "Standard of the Bound Oath", "Banner of Broken Oaths",
                    "Skullpost of Khorakk", "The Crown Standard"],
            follower=["Debt-Scribe", "Oath-Warden", "Deathmask Executioner",
                      "Master of the Tithe", "Khorakk's Bloodsworn"])),

    "House of Baal": dict(
        faction="cr_chd_house_of_baal", district="Bloodline",
        art="wh3_dlc23_anc_follower_dark_prophet",
        weapon=[("wh_main_effect_character_stat_weapon_strength", SELF, 20),
                ("wh2_main_effect_character_stat_enable_flaming_attacks", SELF, 1),
                ("wh_main_effect_character_stat_ap_damage", SELF, 10)],
        armour=[("wh_main_effect_character_stat_armour", SELF, 15),
                ("wh_main_effect_character_stat_magic_resistance", SELF, 15),
                ("wh_main_effect_character_stat_ward_save", SELF, 8)],
        banner=[("wh_main_effect_character_stat_leadership", ARMY, 6),
                ("wh_main_effect_force_stat_magic_resistance", ARMY, 8),
                ("wh3_main_effect_force_stat_miscast_enemy", ARMY, 10)],
        follower=[("wh3_dlc23_effect_pooled_resource_conclave_influence_mod_all_sources", FACT, 8),
                  ("wh3_dlc23_effect_agent_recruitment_xp_chd_daemonsmith_sorcerer", FACT, 4),
                  ("wh3_main_effect_winds_of_magic_character", SELF, 8)],
        names=dict(
            weapon=["Ancestor's Chisel", "Rite-Scored Hammer", "Obsidian Bloodblade",
                    "Fang of the First Father", "Baal's Progenitor Blade"],
            armour=["Ash-Weave Robes", "Scale of the Elder Line", "Progenitor's Carapace",
                    "Mantle of Nine Fathers", "The Founder's Skin"],
            banner=["Lineage Marker", "Standard of the Elder Line", "Banner of Nine Ancestors",
                    "Blood-Register Standard", "The Progenitor Standard"],
            follower=["Lineage Scribe", "Keeper of the Bloodline", "Rite-Master of Baal",
                      "Ancestral Confessor", "The First Father's Voice"])),

    "Fists of Hashut": dict(
        faction="cr_chd_fists_of_hashut", district="Bloodline",
        art="wh3_dlc23_anc_follower_devoted_of_hashut",
        weapon=[("wh_main_effect_character_stat_weapon_strength", SELF, 20),
                ("wh_main_effect_character_stat_melee_attack", SELF, 10),
                ("wh2_main_effect_character_stat_enable_flaming_attacks", SELF, 1)],
        armour=[("wh_main_effect_character_stat_armour", SELF, 15),
                ("wh_main_effect_character_stat_ward_save", SELF, 10),
                ("wh_main_effect_attribute_enable_immune_to_psychology", SELF, 1)],
        banner=[("wh_main_effect_character_stat_leadership", ARMY, 8),
                ("wh_main_effect_force_stat_vigour_loss_reduction", ARMY, 15),
                ("wh_main_effect_force_stat_melee_attack", ARMY, 6)],
        follower=[("wh3_dlc23_chd_effect_xp_gain_rate_infernal_guard", ARMY, 12),
                  ("wh3_dlc23_chd_effect_reduced_recruit_cost_infernal_guard", FACT, 10),
                  ("wh_main_effect_public_order_global", FACT, 3)],
        names=dict(
            weapon=["Zealot's Brand", "Ashwood Flail", "Hungering Blade",
                    "Fist of the Black Altar", "The Burning Fist"],
            armour=["Cinder-Wrap", "Hungering Bracers", "Flagellant's Harness",
                    "Altar-Forged Plate", "The Ashen Martyr"],
            banner=["Ash-Streamer", "Altar Pennant", "Standard of Unbroken Fury",
                    "Banner of the Hungering", "The Black Altar Standard"],
            follower=["Ash-Bearer", "Altar Flagellant", "Censer-Keeper",
                      "Zealot Prime", "Voice of the Black Altar"])),

    "Horns of Hashut": dict(
        faction="cr_chd_horns_of_hashut", district="Bloodline",
        art="wh3_dlc23_anc_follower_castellan_drillmaster",
        weapon=[("wh_main_effect_character_stat_weapon_strength", SELF, 20),
                ("wh_main_effect_character_stat_bonus_vs_large", SELF, 12),
                ("wh_main_effect_character_stat_ap_damage", SELF, 10)],
        armour=[("wh_main_effect_character_stat_armour", SELF, 15),
                ("wh_main_effect_character_stat_speed", SELF, 10),
                ("wh_main_effect_character_stat_physical_resistance", SELF, 10)],
        banner=[("wh_main_effect_force_stat_charge_bonus_pct", ARMY, 10),
                ("wh_main_effect_force_stat_speed_cavalry", ARMY, 8),
                ("wh_main_effect_character_stat_leadership", ARMY, 6)],
        follower=[("wh3_dlc23_chd_effect_xp_gain_rate_bull_centaurs", ARMY, 12),
                  ("wh3_dlc23_chd_effect_reduced_recruit_cost_bull_centaurs", FACT, 10),
                  ("wh_main_effect_force_all_campaign_movement_range", ARMY, 10)],
        names=dict(
            weapon=["Goad of the Herd", "Trampling Maul", "Goring Lance",
                    "Horn-Tipped Glaive", "The Great Bull's Horn"],
            armour=["Hide Barding", "Taurine Warhelm", "Hoof-Iron Plate",
                    "Renderplate", "Herdfather's Barding"],
            banner=["Herd Pennant", "Standard of the Thundering Hooves",
                    "Banner of the Goring Charge", "Horn-Standard of the Herd",
                    "The Great Bull Standard"],
            follower=["Herd-Goad", "Bull Centaur Herdmaster", "Renderlord",
                      "Master of the Stampede", "Firstborn of the Great Bull"])),

    "Slaves of the Black Dwarf": dict(
        faction="cr_chd_slaves_of_the_black_dwarf", district="Thrall",
        art="wh3_dlc23_anc_follower_hobgoblin_scout",
        weapon=[("wh_main_effect_character_stat_weapon_strength", SELF, 18),
                ("wh_main_effect_character_stat_melee_attack", SELF, 8),
                ("wh_main_effect_character_stat_bonus_vs_infantry", SELF, 10)],
        armour=[("wh_main_effect_character_stat_armour", SELF, 16),
                ("wh_main_effect_character_stat_physical_resistance", SELF, 10),
                ("wh_main_effect_character_stat_melee_defence", SELF, 10)],
        banner=[("wh_main_effect_force_all_campaign_replenishment_rate", ARMY, 10),
                ("wh_main_effect_character_stat_leadership", ARMY, 6),
                ("wh3_dlc23_effect_replenishment_rate_hobgoblins", ARMY, 12)],
        follower=[("wh3_dlc23_pooled_resource_chd_labour_per_turn", FACT, 100),
                  ("wh3_dlc23_effect_force_chd_campaign_post_battle_labour", ARMY, 15),
                  ("wh_main_effect_force_all_campaign_upkeep", ARMY, -5)],
        names=dict(
            weapon=["Overseer's Lash", "Chain-Flail", "Shackle-Breaker Maul",
                    "The Tally Rod", "Black Dwarf's Scourge"],
            armour=["Chain-Shard Mail", "Overseer's Harness", "Pitmaster Plate",
                    "Manacle-Forged Cuirass", "The Granite Shell"],
            banner=["Column Marker", "Standard of the Endless Column",
                    "Banner of the Chained Host", "Tally-Standard",
                    "The Black Dwarf's Standard"],
            follower=["Chain-Tallyman", "Pit Overseer", "Slave-Driver Prime",
                      "Master of the Column", "The Black Dwarf's Voice"])),

    "Labourfleet of Uzkulak": dict(
        faction="cr_chd_warfleet_of_uzkulak", district="Thrall",
        art="wh3_dlc23_anc_follower_convoy_enforcer",
        weapon=[("wh_main_effect_character_stat_weapon_strength", SELF, 18),
                ("wh_main_effect_character_stat_bonus_vs_large", SELF, 10),
                ("wh_main_effect_character_stat_melee_attack", SELF, 8)],
        armour=[("wh_main_effect_character_stat_armour", SELF, 15),
                ("wh_main_effect_character_stat_magic_resistance", SELF, 10),
                ("wh_main_effect_character_stat_ward_save", SELF, 8)],
        banner=[("wh_main_effect_force_all_campaign_movement_range", ARMY, 10),
                ("wh_main_effect_character_stat_leadership", ARMY, 6),
                ("wh_main_effect_force_all_campaign_replenishment_rate", ARMY, 10)],
        follower=[("wh3_dlc23_pooled_resource_chd_labour_per_turn", FACT, 100),
                  ("wh_main_effect_economy_gdp_mod_all", FACT, 6),
                  ("wh_main_effect_force_army_campaign_recruitment_points", ARMY, 1)],
        names=dict(
            weapon=["Dock-Hook", "Ballast Maul", "Harpoon of the Deep Docks",
                    "Chain-Shot Cleaver", "Uzkulak's Anchor-Breaker"],
            armour=["Salt-Rimed Plate", "Convoy Guard Harness", "Deep Dock Cuirass",
                    "Tide-Iron Harness", "Deepwater Regalia"],
            banner=["Convoy Pennant", "Standard of the Iron Tide", "Banner of the Laden Hold",
                    "Dockmaster's Standard", "The Labourfleet Standard"],
            follower=["Manifest Clerk", "Convoy Enforcer", "Dock Overseer",
                      "Master of Manifests", "Admiral of the Labourfleet"])),

    "Black Kraken Armada": dict(
        faction="cr_chd_black_kraken_armada", district="Thrall",
        art="wh3_dlc23_anc_follower_khanate_assassin",
        weapon=[("wh_main_effect_character_stat_weapon_strength", SELF, 20),
                ("wh_main_effect_character_stat_bonus_vs_large", SELF, 12),
                ("wh_main_effect_character_stat_ap_damage", SELF, 10)],
        armour=[("wh_main_effect_character_stat_armour", SELF, 14),
                ("wh_main_effect_character_stat_ward_save", SELF, 10),
                ("wh_main_effect_character_stat_magic_resistance", SELF, 12)],
        banner=[("wh_main_effect_force_stat_leadership_enemy_unit", ARMY, -6),
                ("wh_main_effect_character_stat_leadership", ARMY, 6),
                ("wh_main_effect_force_all_campaign_movement_range", ARMY, 10)],
        follower=[("wh_main_effect_force_all_campaign_raid_income", ARMY, 15),
                  ("wh_main_effect_force_all_campaign_sacking_income", ARMY, 20),
                  ("wh_main_effect_force_all_campaign_loot_income", ARMY, 15)],
        names=dict(
            weapon=["Gutting Hook", "Boarding Cleaver", "Kraken-Tooth Cleaver",
                    "Tentacle-Coil Whip", "The Black Kraken's Beak"],
            armour=["Drowned Man's Plate", "Barnacle Cuirass", "Ink-Slick Harness",
                    "Abyssal Scale", "The Kraken's Shell"],
            banner=["Raider's Pennant", "Black Kraken Standard", "Banner of the Drowned Host",
                    "Sunken Flag of Uzkulak", "The Kraken Standard"],
            follower=["Chart-Reader", "Press-Ganged Bosun", "Raid Quartermaster",
                      "Master of the Deep Charts", "Tordrek's Reaver-Captain"])),

    "House of Bzaark": dict(
        faction="cr_chd_house_of_bzaark", district="Forge",
        art="wh3_dlc23_anc_follower_k'daai_hellsmith",
        weapon=[("wh_main_effect_character_stat_weapon_strength", SELF, 20),
                ("wh2_main_effect_character_stat_enable_flaming_attacks", SELF, 1),
                ("wh3_main_effect_winds_of_magic_character", SELF, 8)],
        armour=[("wh_main_effect_character_stat_armour", SELF, 14),
                ("wh_main_effect_character_stat_magic_resistance", SELF, 12),
                ("wh_main_effect_character_stat_ward_save", SELF, 10)],
        banner=[("wh3_main_effect_force_stat_miscast_enemy", ARMY, 10),
                ("wh_main_effect_force_stat_magic_resistance", ARMY, 8),
                ("wh_main_effect_character_stat_leadership", ARMY, 6)],
        follower=[("wh3_dlc23_chd_effect_xp_gain_rate_kdaai", ARMY, 12),
                  ("wh3_dlc23_chd_effect_reduced_recruit_cost_kdaai", FACT, 10),
                  ("wh_main_effect_character_stat_miscast", SELF, 8)],
        names=dict(
            weapon=["Cracked Hellblade", "Binding Chisel", "Unstable Hellblade",
                    "Daemon-Bound Maul", "Bzaark's Riven Blade"],
            armour=["Ashcloth Mantle", "Daemonhide Mantle", "Binding-Rune Plate",
                    "Riven Veil Cuirass", "Daemonshell"],
            banner=["Veil-Tatter", "Standard of the Riven Veil", "Banner of Screaming Ash",
                    "Binding-Post Standard", "The Daemonbinder's Standard"],
            follower=["Ash-Scribe", "Bound Daemon Attendant", "Binding Adept",
                      "Master of the Riven Veil", "Bzaark's Chained Daemon"])),

    "Snakebeard's Artificers": dict(
        faction="cr_chd_snakebeards_artificers", district="Forge",
        art="wh3_dlc23_anc_follower_infernal_engineer",
        weapon=[("wh_main_effect_character_stat_missile_damage", SELF, 12),
                ("wh_main_effect_character_stat_ammunition", SELF, 10),
                ("wh_main_effect_character_stat_reload_time_reduction", SELF, 10)],
        armour=[("wh_main_effect_character_stat_armour", SELF, 16),
                ("wh_main_effect_character_stat_physical_resistance", SELF, 10),
                ("wh_main_effect_character_stat_melee_defence", SELF, 10)],
        banner=[("wh_main_effect_force_stat_missile_damage", ARMY, 10),
                ("wh_main_effect_character_stat_leadership", ARMY, 6),
                ("wh_main_effect_force_stat_armour", ARMY, 8)],
        follower=[("wh_main_effect_technology_research_rate_mod", FACT, 10),
                  ("wh3_dlc23_effect_upkeep_chd_artillery_warmachines", FACT, -8),
                  ("wh3_dlc23_chd_effect_reduced_recruit_cost_artillery_warmachines", FACT, 10)],
        names=dict(
            weapon=["Gearwork Pistol", "Calibrated Hand-Cannon", "Precision Hand-Cannon",
                    "Micrometer Rifle", "Snakebeard's Masterpiece"],
            armour=["Toolwright Apron", "Gearwork Carapace", "Piston-Braced Plate",
                    "Artificer's Exoframe", "The Master's Rig"],
            banner=["Workshop Pennant", "Standard of Cog and Flame", "Banner of the Steady Hand",
                    "Gunnery Standard", "The Artificer's Standard"],
            follower=["Powder Monkey", "Master Gunsmith", "Blueprint Keeper",
                      "Chief Artificer", "Snakebeard's Apprentice"])),

    "House of Azeros": dict(
        faction="cr_chd_house_of_azeros", district="Forge",
        art="wh3_dlc23_anc_follower_artificer",
        weapon=[("wh_main_effect_character_stat_weapon_strength", SELF, 18),
                ("wh2_main_effect_character_stat_enable_flaming_attacks", SELF, 1),
                ("wh3_main_effect_winds_of_magic_character", SELF, 10)],
        armour=[("wh_main_effect_character_stat_armour", SELF, 13),
                ("wh_main_effect_character_stat_ward_save", SELF, 12),
                ("wh_main_effect_character_stat_magic_resistance", SELF, 12)],
        banner=[("wh_main_effect_character_stat_leadership", ARMY, 6),
                ("wh_main_effect_force_stat_melee_attack", ARMY, 6),
                ("wh_main_effect_force_stat_ward_save", ARMY, 6)],
        follower=[("wh3_dlc23_pooled_resource_chd_armaments_modifier", FACT, 4),
                  ("wh_main_effect_technology_research_rate_mod", FACT, 10),
                  ("wh3_dlc23_effect_agent_recruitment_xp_chd_daemonsmith_sorcerer", FACT, 4)],
        names=dict(
            weapon=["Ember Athame", "Cinderbrand", "Flamewrought Athame",
                    "Emberglass Scythe", "Azeros' Firstflame"],
            armour=["Cinder-Silk Robes", "Ashglass Mail", "Emberplate",
                    "Kindled Carapace", "Firstflame Regalia"],
            banner=["Ember Pennant", "Standard of the Kindled Sky", "Banner of the Firstflame",
                    "Ashfall Standard", "The First Forge Standard"],
            follower=["Bellows-Thrall", "Forge-Thrall Apprentice", "Ember Adept",
                      "Master of the First Forge", "Azeros' Flamewright"])),

    # --- CA's own three Chaos Dwarf legendary lords. They are not part of the mod's
    # tier-5 Tower of Zharr districts, so they carry district "Vanilla". Faction keys
    # verified against db.pack's factions_tables on 2026-08-25.
    "Astragoth Ironhand": dict(
        faction="wh3_dlc23_chd_astragoth", district="Vanilla",
        art="wh3_dlc23_anc_follower_dark_prophet",
        weapon=[("wh_main_effect_character_stat_weapon_strength", SELF, 18),
                ("wh3_main_effect_winds_of_magic_character", SELF, 10),
                ("wh_main_effect_character_stat_ap_damage", SELF, 10)],
        armour=[("wh_main_effect_character_stat_armour", SELF, 16),
                ("wh_main_effect_character_stat_physical_resistance", SELF, 12),
                ("wh_main_effect_character_stat_ward_save", SELF, 10)],
        banner=[("wh_main_effect_character_stat_leadership", ARMY, 6),
                ("wh_main_effect_force_stat_magic_resistance", ARMY, 8),
                ("wh3_main_effect_force_stat_miscast_enemy", ARMY, 10)],
        follower=[("wh3_dlc23_effect_pooled_resource_conclave_influence_mod_all_sources", FACT, 8),
                  ("wh3_dlc23_effect_agent_recruitment_xp_chd_daemonsmith_sorcerer", FACT, 4),
                  ("wh3_dlc23_faction_political_diplomacy_mod_astragoth", FACT, 20)],
        names=dict(
            weapon=["Prophet's Rod", "Rune-Etched Crozier", "Hammer of the Ironhand",
                    "Sceptre of Petrified Years", "Astragoth's Word Made Iron"],
            armour=["Stonecrust Robes", "Petrifying Vestments", "Ironhand Carapace",
                    "Mantle of the Ossified", "The Weight of Ages"],
            banner=["Conclave Pennant", "Standard of the Ancient Word",
                    "Banner of the Ossified Host", "Prophet's Standard",
                    "The Ironhand Standard"],
            follower=["Conclave Clerk", "Temple Adept", "Prophet's Attendant",
                      "Voice of the Conclave", "Astragoth's Chosen Acolyte"])),

    "Drazhoath the Ashen": dict(
        faction="wh3_dlc23_chd_legion_of_azgorh", district="Vanilla",
        art="wh3_dlc23_anc_follower_k'daai_hellsmith",
        weapon=[("wh_main_effect_character_stat_weapon_strength", SELF, 20),
                ("wh2_main_effect_character_stat_enable_flaming_attacks", SELF, 1),
                ("wh3_main_effect_winds_of_magic_character", SELF, 10)],
        armour=[("wh_main_effect_character_stat_armour", SELF, 14),
                ("wh_main_effect_character_stat_ward_save", SELF, 12),
                ("wh_main_effect_character_stat_magic_resistance", SELF, 12)],
        banner=[("wh_main_effect_force_stat_missile_damage", ARMY, 10),
                ("wh_main_effect_character_stat_leadership", ARMY, 6),
                ("wh_main_effect_force_stat_ward_save", ARMY, 6)],
        follower=[("wh3_dlc23_chd_effect_xp_gain_rate_kdaai", ARMY, 12),
                  ("wh3_dlc23_chd_effect_reduced_recruit_cost_kdaai", FACT, 10),
                  ("wh3_dlc23_effect_upkeep_chd_all_monster", FACT, -8)],
        names=dict(
            weapon=["Ashwood Rod", "Cinderbrand Stave", "Hellfire Sceptre",
                    "Blade of the Black Fortress", "Drazhoath's Ashen Wrath"],
            armour=["Ashcloak", "Cinder-Scale Mail", "Hellforged Plate",
                    "Mantle of Azgorh", "The Ashen Shroud"],
            banner=["Legion Pennant", "Standard of Azgorh", "Banner of the Hellfire Legion",
                    "Cinderbreath Standard", "The Ashen Standard"],
            follower=["Ash-Acolyte", "Hellsmith Attendant", "K'daai Binder",
                      "Master of the Black Fortress", "Drazhoath's Firewright"])),

    "Zhatan the Black": dict(
        faction="wh3_dlc23_chd_zhatan", district="Vanilla",
        art="wh3_dlc23_anc_follower_infernal_musician",
        weapon=[("wh_main_effect_character_stat_weapon_strength", SELF, 20),
                ("wh_main_effect_character_stat_bonus_vs_infantry", SELF, 10),
                ("wh_main_effect_character_stat_melee_attack", SELF, 8)],
        armour=[("wh_main_effect_character_stat_armour", SELF, 18),
                ("wh_main_effect_character_stat_physical_resistance", SELF, 12),
                ("wh_main_effect_character_stat_melee_defence", SELF, 10)],
        banner=[("wh_main_effect_character_stat_leadership", ARMY, 8),
                ("wh_main_effect_force_stat_armour", ARMY, 8),
                ("wh_main_effect_force_stat_missile_damage", ARMY, 10)],
        follower=[("wh3_dlc23_chd_effect_xp_gain_rate_infernal_guard", ARMY, 12),
                  ("wh3_dlc23_chd_effect_reduced_recruit_cost_infernal_guard", FACT, 10),
                  ("wh3_dlc23_effect_chd_lord_effect_missile_strength_missile_warmachines_zhatan",
                   ARMY, 10)],
        names=dict(
            weapon=["Guard Sergeant's Axe", "Blackshard Maul", "Hammer of the Infernal Guard",
                    "Executioner's Greataxe", "Zhatan's Blacksteel"],
            armour=["Blackshard Mail", "Infernal Guard Harness", "Tower Warden Plate",
                    "Blacksteel Cuirass", "Zhatan's Bulwark"],
            banner=["Guard Pennant", "Standard of the Infernal Guard",
                    "Banner of the Blackshard Host", "Tower Standard of Zharr",
                    "Zhatan's Black Standard"],
            follower=["Guard Drummer", "Infernal Guard Sergeant", "Blackshard Quartermaster",
                      "Warden of the Tower", "Zhatan's Chosen Guard"])),

    # The fourteenth set. No weapon/armour/talisman/enchanted_item pools here: POOLS below
    # overwrites those four for every house anyway, and writing them twice for a new house
    # would only be dead literals. faction/district/art are what build() reads from here.
    #
    # NOTE none of his names may begin with "Conclave": key_for() strips the faction stem,
    # which for wh3_dlc23_chd_conclave is "conclave". Astragoth already carries a Conclave
    # Clerk, a Conclave Pennant and The Conclave Record, so the collision was worth avoiding
    # on readability grounds too.
    "Ghorth the Cruel": dict(
        faction="wh3_dlc23_chd_conclave", district="Vanilla",
        art="wh3_dlc23_anc_follower_sorcerer_priest",
        banner=[("wh_main_effect_force_stat_leadership_enemy_unit", ARMY, -8),
                ("wh_main_effect_character_stat_leadership", ARMY, 6),
                ("wh3_main_effect_force_stat_miscast_enemy", ARMY, 10)],
        follower=[("wh_main_effect_agent_action_success_chance", FACT, 12),
                  ("wh3_dlc23_effect_agent_recruitment_xp_chd_daemonsmith_sorcerer", FACT, 4),
                  ("wh_main_effect_public_order_global", FACT, 3)],
        names=dict(
            weapon=["Usher's Rod", "Gavel of Adjournment", "Sentencing Sceptre",
                    "Rod of the Sixth Decree", "Ghorth's Final Reading"],
            armour=["Session Robes", "Vestments of Precedent", "Mantle of Held Secrets",
                    "Regalia of the High Seat", "The Unassailable Seat"],
            banner=["Summons Pennant", "Standard of the Long Session",
                    "Banner of Compelled Consent", "Auspex Standard",
                    "The Standard Unanimous"],
            follower=["Door-Warden", "Vote-Counter", "Keeper of Precedent",
                      "Master of Whispers", "Ghorth's Hooded Confidant"],
            talisman=["Attendance Token", "Seal of Proxy", "Charm of the Kept Secret",
                      "Ward of the High Seat", "The Unbroken Quorum"],
            enchanted_item=["Wax-Pot of the Chamber", "Register of Favours",
                            "Ear-Glass of the Long Hall", "Casket of Sealed Motions",
                            "The Ledger of Owed Silence"])),
}


# Talisman and enchanted-item slots, added after the original four. Kept in one block
# rather than folded into HOUSES/DESC so the 260-item literals above stay untouched; the
# merge loop at the bottom of this block writes them in, so build() sees six identical
# slots and needs no special case.
#
# Pools use only keys that already have a LABEL entry, so the Effect prose still renders
# from the same (key, value) pairs that go into the rows.
#   talisman       - protection: ward save first, then the house's own defensive flavour
#   enchanted_item - utility: campaign and magic, never a raw melee stat
EXTRA = {
    "House of Khorakk": dict(
        talisman=[("wh_main_effect_character_stat_ward_save", SELF, 12),
                  ("wh_main_effect_character_stat_leadership", SELF, 8),
                  ("wh_main_effect_character_stat_physical_resistance", SELF, 8)],
        enchanted_item=[("wh_main_effect_economy_gdp_mod_all", FACT, 5),
                        ("wh_main_effect_public_order_global", FACT, 3),
                        ("wh_main_effect_agent_action_success_chance", FACT, 10)],
        talisman_names=["Debt-Token", "Creditor's Seal", "Oathstone",
                        "Bull-Bone Fetish", "The Unpayable Sum"],
        enchanted_names=["Counting-Stone", "Ledger-Lantern", "Collector's Glass",
                         "Ironbound Ledger", "The Debt Eternal"],
        talisman_desc=[
            "A clay chit stamped with a sum. Carried as proof that somebody, somewhere, still owes.",
            "Pressed into wax to close an account. The House does not accept a signature.",
            "Sworn on, then worn. Breaking the oath is said to crack the stone first.",
            "Bone from a bull that gored three collectors before it was put down. Khorakk kept the horn and the grudge.",
            "The debt nobody has ever settled. It is worn, not stored, because the House does not trust a vault with it."],
        enchanted_desc=[
            "Clicks once per coin counted. It has not stopped clicking in eleven years.",
            "Burns without oil for exactly as long as an audit takes. Nobody has found the trick.",
            "Hold it up and a debtor's hidden wealth shows as a smear on the glass. Deeply resented.",
            "Bound in the hide of the first oathbreaker the House ever collected from. He is listed inside.",
            "Every account the House has ever opened, and not one of them closed. It is getting heavier."]),

    "House of Baal": dict(
        talisman=[("wh_main_effect_character_stat_ward_save", SELF, 12),
                  ("wh_main_effect_character_stat_magic_resistance", SELF, 15),
                  ("wh3_main_effect_winds_of_magic_character", SELF, 6)],
        enchanted_item=[("wh3_main_effect_winds_of_magic_character", SELF, 8),
                        ("wh3_dlc23_effect_pooled_resource_conclave_influence_mod_all_sources", FACT, 8),
                        ("wh_main_effect_character_stat_miscast", SELF, -10)],
        talisman_names=["Ancestor-Bead", "Rite-Warded Torc", "Charm of Nine Names",
                        "Progenitor's Knucklebone", "The First Father's Ward"],
        enchanted_names=["Rite-Candle", "Lineage Glass", "Censer of the Elder Line",
                         "Ninefold Reliquary", "The Progenitor's Voice"],
        talisman_desc=[
            "One bead per ancestor, worn at the throat. Losing one is a matter the House investigates.",
            "Warded at every rite the wearer has attended, which for most of Baal is a great many.",
            "Nine names cut so small they need a glass to read. Reading them aloud is another matter.",
            "A finger-bone of the founder, allegedly. Baal has never permitted the question to be asked twice.",
            "The ward the first father wore. Nine generations have been buried in worse and stayed buried."],
        enchanted_desc=[
            "Burns down to nothing over one full rite, and is never short.",
            "Shows the wearer's own face, aged by nine generations. The House finds this instructive.",
            "The smoke keeps the ancestors attentive. It is lit before anything important is said.",
            "Nine compartments, eight of them full. The ninth is for whoever proves worthy of it.",
            "The founder's voice, kept. It answers, and Baal is careful about what it is asked."]),

    "Fists of Hashut": dict(
        talisman=[("wh_main_effect_character_stat_ward_save", SELF, 12),
                  ("wh_main_effect_character_stat_leadership", SELF, 8),
                  ("wh_main_effect_attribute_enable_immune_to_psychology", SELF, 1)],
        enchanted_item=[("wh_main_effect_force_all_campaign_replenishment_rate", ARMY, 10),
                        ("wh_main_effect_public_order_global", FACT, 3),
                        ("wh_main_effect_force_stat_vigour_loss_reduction", ARMY, 10)],
        talisman_names=["Cinder-Bead", "Altar-Ash Vial", "Brand of the Faithful",
                        "Hungering Reliquary", "The Unquenched Coal"],
        enchanted_names=["Litany-Roll", "Coal-Censer", "Ashen Reliquary",
                         "Book of Unbroken Fury", "The Altar's Ember"],
        talisman_desc=[
            "Ash pressed into a bead and strung on wire. It is warm, and the Fists prefer it that way.",
            "A thimble of altar-ash. Taken internally, in extremity, by those who do not expect to return.",
            "The mark of the faithful, worn rather than burned in. A concession, and resented as one.",
            "It is not full and never will be. The Fists consider a satisfied relic a dead one.",
            "A coal from the Black Altar that has not gone out in two hundred years. It is carried bare-handed."],
        enchanted_desc=[
            "The day's litanies on a strip of hide. Losing it does not excuse anyone from reciting them.",
            "Swung at the head of the column. The smoke is foul and the Fists march faster in it.",
            "Holds the ash of everyone the House has fed to the altar. It is nearly full.",
            "Every act of the House's fury, written down. It is read aloud before a siege, at length.",
            "A living ember of the Black Altar itself. What it touches burns, and the Fists count that a blessing."]),

    "Horns of Hashut": dict(
        talisman=[("wh_main_effect_character_stat_ward_save", SELF, 12),
                  ("wh_main_effect_character_stat_physical_resistance", SELF, 10),
                  ("wh_main_effect_character_stat_speed", SELF, 8)],
        enchanted_item=[("wh_main_effect_force_all_campaign_movement_range", ARMY, 10),
                        ("wh_main_effect_force_stat_charge_bonus_pct", ARMY, 8),
                        ("wh_main_effect_force_stat_speed_cavalry", ARMY, 8)],
        talisman_names=["Hoof-Charm", "Herd-Bell", "Taurine Fetish",
                        "Firstborn's Horn-Tip", "The Great Bull's Token"],
        enchanted_names=["Drover's Whistle", "Stampede Horn", "Goad-Rune Casket",
                         "Reins of the Thundering Herd", "The Herd-Caller"],
        talisman_desc=[
            "A shoe from a beast that survived a charge. Worn by riders who intend to do the same.",
            "Rung once before a charge. The herd does not need telling twice, and never has.",
            "Carved in the shape of a bull mid-goring. The Horns do not make subtle jewellery.",
            "The tip of the firstborn's horn, snapped in a wall. The wall came down; the horn is kept.",
            "Hashut's own mark, in bone. Vraznak wore it before the herd would follow him at all."],
        enchanted_desc=[
            "One note and the herd stops eating and starts moving.",
            "Heard from the far side of a valley. Everything with hooves in between starts running.",
            "Holds the goad-runes that keep the Bull Centaurs in the line for the first thirty seconds.",
            "Not fitted to any beast. The herd follows whoever is holding them, which is the point.",
            "It does not call the herd so much as inform it. The distinction matters when it is used wrongly."]),

    "Slaves of the Black Dwarf": dict(
        talisman=[("wh_main_effect_character_stat_ward_save", SELF, 12),
                  ("wh_main_effect_character_stat_armour", SELF, 10),
                  ("wh_main_effect_attribute_enable_unbreakable", SELF, 1)],
        enchanted_item=[("wh3_dlc23_pooled_resource_chd_labour_per_turn", FACT, 8),
                        ("wh_main_effect_force_all_campaign_sacking_income", ARMY, 15),
                        ("wh_main_effect_public_order_global", FACT, 3)],
        talisman_names=["Chain-Link Charm", "Overseer's Seal", "Stone-Dust Phial",
                        "Manacle of the First Column", "The Black Dwarf's Weight"],
        enchanted_names=["Quota-Slate", "Column Bell", "Shackle-Key Ring",
                         "Ledger of the Endless Column", "The Grey Reckoning"],
        talisman_desc=[
            "One link, filed off a chain that held for forty years. It is worn as a reminder to the wearer.",
            "Stamped on the day's tally. An unstamped tally is not a tally, it is an accusation.",
            "Dust from their master's own hand, before it set. It is not for sale at any price.",
            "The first manacle the House ever forged. It has never been opened.",
            "Stone, cut to the weight of a Hobgoblin's day of labour. Carried to keep the arithmetic honest."],
        enchanted_desc=[
            "The day's quota, and the shortfall, in the same hand. The second column is always longer.",
            "Rung at the shaft-head. The column has learned to move before it stops ringing.",
            "Every key to every shackle in the House. It is heavy, and it is never lent.",
            "Where the column came from, and how much of it is left. The two numbers rarely match.",
            "Their master's own count, kept in grey stone. It has not been wrong yet."]),

    "Labourfleet of Uzkulak": dict(
        talisman=[("wh_main_effect_character_stat_ward_save", SELF, 12),
                  ("wh_main_effect_character_stat_physical_resistance", SELF, 10),
                  ("wh_main_effect_character_stat_leadership", SELF, 6)],
        enchanted_item=[("wh_main_effect_force_all_campaign_raid_income", ARMY, 15),
                        ("wh3_dlc23_pooled_resource_chd_labour_per_turn", FACT, 8),
                        ("wh_main_effect_force_all_campaign_movement_range", ARMY, 8)],
        talisman_names=["Salt-Charm", "Bosun's Token", "Deep Dock Amulet",
                        "Anchor-Iron Fetish", "The Tide's Indulgence"],
        enchanted_names=["Manifest-Case", "Dock Lantern", "Tide-Glass",
                         "Uzkulak's Standing Orders", "The Iron Tide's Ledger"],
        talisman_desc=[
            "Salt crusted around a nail from a hull that came home. The Fleet is superstitious about which hull.",
            "Handed to a bosun on his first crossing and taken back on his last. Most are returned early.",
            "Worn against whatever is under the lower docks. Whether it works is not testable twice.",
            "Cast from an anchor that held through the storm of the black year. The rest of the fleet did not.",
            "The Fleet does not pray to the sea. It pays it, and this is the receipt."],
        enchanted_desc=[
            "Holds the manifest and, in a false bottom, the real one.",
            "Burns green in fog. Every hull in Uzkulak knows what green means and closes up.",
            "Shows the tide four hours ahead. Abnagg has taken three coastlines on that four hours.",
            "The Labourfleet's orders, unchanged in sixty years, because they have not needed changing.",
            "What the Fleet has carried, and what it has carried away. The second ledger is the longer."]),

    "Black Kraken Armada": dict(
        talisman=[("wh_main_effect_character_stat_ward_save", SELF, 12),
                  ("wh_main_effect_character_stat_magic_resistance", SELF, 10),
                  ("wh_main_effect_character_stat_melee_defence", SELF, 8)],
        enchanted_item=[("wh_main_effect_force_all_campaign_loot_income", ARMY, 20),
                        ("wh_main_effect_force_all_campaign_raid_income", ARMY, 15),
                        ("wh_main_effect_force_stat_missile_damage", ARMY, 6)],
        talisman_names=["Drowned Coin", "Barnacle Charm", "Ink-Sac Phial",
                        "Kraken-Tooth Fetish", "The Abyssal Warrant"],
        enchanted_names=["Reaver's Compass", "Sounding-Line Reel", "Storm-Glass",
                         "The Deep Charts", "The Kraken's Summons"],
        talisman_desc=[
            "Taken off a drowned man and never spent. The Armada holds that spending it ends the luck.",
            "Growth scraped from a hull that came back when it should not have.",
            "One drop blinds a man for an hour. The Armada carries it for exactly that hour.",
            "A tooth from the beast, set in salvaged silver. It is cold, and it does not warm.",
            "Signed by nothing with a hand. The Armada does not explain it and does not sail without it."],
        enchanted_desc=[
            "Points at the nearest thing worth taking rather than at north. Tordrek prefers it.",
            "Runs out at four hundred fathoms without finding bottom. It has been re-spooled twice.",
            "Clouds an hour before the weather does. The crews trust it more than the sky.",
            "Every sounding the Armada has ever taken, including the ones it does not discuss.",
            "Sounded once, off the shelf. What answered took four hulls, and Tordrek has never sounded it since."]),

    "House of Bzaark": dict(
        talisman=[("wh_main_effect_character_stat_ward_save", SELF, 12),
                  ("wh_main_effect_character_stat_magic_resistance", SELF, 15),
                  ("wh_main_effect_character_stat_miscast", SELF, -10)],
        enchanted_item=[("wh3_main_effect_winds_of_magic_character", SELF, 8),
                        ("wh_main_effect_technology_research_rate_mod", FACT, 8),
                        ("wh3_dlc23_pooled_resource_chd_armaments_modifier", FACT, 5)],
        talisman_names=["Binding-Bead", "Warding Sigil", "Veil-Iron Charm",
                        "Daemon's Tooth Amulet", "The Unbroken Circle"],
        enchanted_names=["Cage-Lantern", "Sigil Compass", "Ash-Glass Retort",
                         "Bzaark's Working Tome", "The Riven Aperture"],
        talisman_desc=[
            "A bead of cooled binding-slag. It hums when something is paying attention.",
            "The ward every apprentice cuts first, and the one that keeps most of them alive.",
            "Iron that has been through the veil and come back. It is a slightly wrong colour.",
            "Pulled from something that objected. The objection is still faintly audible.",
            "The circle Bzaark has never had to redraw. He checks it daily anyway."],
        enchanted_desc=[
            "There is a light in it. The House is confident the light cannot get out.",
            "The needle points at the nearest thinning of the veil, which is rarely where anyone wants to go.",
            "Distils failed bindings back into workable ash. Nothing in the House is wasted, least of all mistakes.",
            "The workings, in Bzaark's own hand, with the failures left in and annotated.",
            "A hole he opened and did not close, kept in a box. He says it is under control."]),

    "Snakebeard's Artificers": dict(
        talisman=[("wh_main_effect_character_stat_ward_save", SELF, 12),
                  ("wh_main_effect_character_stat_physical_resistance", SELF, 10),
                  ("wh_main_effect_character_stat_reload_time_reduction", SELF, 10)],
        enchanted_item=[("wh_main_effect_technology_research_rate_mod", FACT, 10),
                        ("wh3_dlc23_pooled_resource_chd_armaments_modifier", FACT, 5),
                        ("wh_main_effect_character_stat_ammunition", SELF, 10)],
        talisman_names=["Proof-Mark Token", "Gunsmith's Charm", "Tolerance Gauge",
                        "Misfire Ward", "The Perfect Bore"],
        enchanted_names=["Ranging Slide-Rule", "Blueprint Tube", "Powder-Scale",
                         "Snakebeard's Tolerances", "The Master Gauge"],
        talisman_desc=[
            "Struck on every barrel that passed proof. Worn by whoever struck it.",
            "A spent ball that did not burst the barrel. Thymbrin considers luck a data point.",
            "Two pins at a fixed gap. If the work fits between them it is wrong.",
            "Worn at the belt by every crew. Thymbrin holds that a ward is cheaper than a hand.",
            "A section of barrel bored true to a hair, and kept as the standard. Everything is measured against it."],
        enchanted_desc=[
            "Gives the elevation for any range in the time it takes to say the range.",
            "Sealed against damp. Its contents have never been outside the workshop.",
            "Weighs a charge to the grain. Thymbrin regards eyeballing it as a form of sabotage.",
            "The tolerances every Artificer works to, in his own hand, revised five hundred times.",
            "The master against which every other gauge in the House is checked. It is checked against nothing."]),

    "House of Azeros": dict(
        talisman=[("wh_main_effect_character_stat_ward_save", SELF, 12),
                  ("wh_main_effect_character_stat_physical_resistance", SELF, 10),
                  ("wh_main_effect_character_stat_armour", SELF, 10)],
        enchanted_item=[("wh3_dlc23_pooled_resource_chd_armaments_modifier", FACT, 5),
                        ("wh_main_effect_force_all_campaign_upkeep", ARMY, -8),
                        ("wh_main_effect_technology_research_rate_mod", FACT, 8)],
        talisman_names=["Ember-Bead", "Forge-Ward", "Slag-Glass Charm",
                        "Firstflame Cinder", "The Undying Coal"],
        enchanted_names=["Bellows-Whistle", "Quench-Phial", "Temper Glass",
                         "The First Forge Ledger", "Azeros' Own Tongs"],
        talisman_desc=[
            "A bead drawn from the forge's lip. It has never once gone cold.",
            "The ward smiths cut before lighting. Azeros permits no fire without it.",
            "Slag drawn into glass. It looks like a jewel and cost nothing at all.",
            "A cinder of the House's original fire. There are eleven, and this is one.",
            "It cannot be put out. The House has tried, twice, on the orders of a master who no longer holds the forge."],
        enchanted_desc=[
            "Sounds when the coals drop below working heat. It has sounded four times in a century.",
            "Quenches a blade at exactly the right moment, whatever the smith thinks.",
            "Read the colour through it and the temper is right. The Flamewrights say this is cheating.",
            "Everything the First Forge has made, and who it was made for. Some entries are struck through.",
            "The tongs Azeros learned on. He still uses them, and no one else is permitted to."]),

    "Astragoth Ironhand": dict(
        talisman=[("wh_main_effect_character_stat_ward_save", SELF, 12),
                  ("wh_main_effect_character_stat_magic_resistance", SELF, 15),
                  ("wh3_main_effect_winds_of_magic_character", SELF, 8)],
        enchanted_item=[("wh3_dlc23_effect_pooled_resource_conclave_influence_mod_all_sources", FACT, 8),
                        ("wh3_main_effect_winds_of_magic_character", SELF, 8),
                        ("wh3_dlc23_faction_political_diplomacy_mod_astragoth", FACT, 20)],
        talisman_names=["Temple Bead", "Conclave Seal", "Stone-Ward Amulet",
                        "Petrified Knuckle", "The Ironhand's Ward"],
        enchanted_names=["Ruling-Scroll", "Temple Censer", "Ossified Glass",
                         "The Conclave Record", "Astragoth's Own Seal"],
        talisman_desc=[
            "Issued to every acolyte. Most never receive a second thing from the temple.",
            "Closes a Conclave ruling. Forging one has been tried once, and answered once.",
            "Worn against the curse rather than in imitation of it. The distinction is doctrinal and fiercely held.",
            "A finger the Prophet lost to the stone. The temple keeps every one of them.",
            "What has kept the eldest Sorcerer-Prophet upright for longer than most holds have stood."],
        enchanted_desc=[
            "One ruling per scroll. There is no provision for amendment.",
            "Swung through the temple twice daily, whether or not anyone is in it.",
            "Grey glass that shows how much of a body has already turned. Nobody looks twice.",
            "Every ruling the Conclave has made. The early volumes are read only by the Prophet.",
            "Astragoth's mark. Nothing bearing it has been refused in three hundred years."]),

    "Drazhoath the Ashen": dict(
        talisman=[("wh_main_effect_character_stat_ward_save", SELF, 12),
                  ("wh_main_effect_character_stat_magic_resistance", SELF, 12),
                  ("wh3_main_effect_winds_of_magic_character", SELF, 8)],
        enchanted_item=[("wh3_main_effect_winds_of_magic_character", SELF, 8),
                        ("wh3_dlc23_effect_upkeep_chd_artillery_warmachines", FACT, -10),
                        ("wh3_dlc23_faction_political_diplomacy_mod_drazhoath", FACT, 20)],
        talisman_names=["Ash-Bead", "Hellsmith's Ward", "K'daai Binding Ring",
                        "Cinder of the Black Fortress", "The Ashen Ward"],
        enchanted_names=["Furnace Whistle", "Ash-Glass", "Binding Brazier",
                         "The Azgorh Muster-Roll", "Drazhoath's Signet"],
        talisman_desc=[
            "Ash of the Black Fortress, pressed and strung. Everyone in Azgorh has one, and nobody bought it.",
            "Cut by the Hellsmiths before they light anything. It is not optional.",
            "Holds one K'daai. The Binder wears it, and the Binder does not sleep well.",
            "A cinder from the Fortress hearth, which has not gone out since it was lit.",
            "What the Ashen Lord wears under the plate. It has been struck twice and neither showed."],
        enchanted_desc=[
            "Sounds through the whole Fortress when a furnace runs cold. It is a very rare sound.",
            "Grey glass. Look through it at a K'daai and you see what is actually in there.",
            "Keeps the fire-daemons attentive between battles. It is never allowed to gutter.",
            "Every gun and every crew in the Legion of Azgorh, and what became of both.",
            "Drazhoath's mark, pressed in hot wax that never quite cools."]),

    "Zhatan the Black": dict(
        talisman=[("wh_main_effect_character_stat_ward_save", SELF, 12),
                  ("wh_main_effect_character_stat_armour", SELF, 12),
                  ("wh_main_effect_character_stat_leadership", SELF, 8)],
        enchanted_item=[("wh_main_effect_force_all_campaign_upkeep", ARMY, -8),
                        ("wh_main_effect_public_order_global", FACT, 3),
                        ("wh_main_effect_force_army_campaign_recruitment_points", ARMY, 2)],
        talisman_names=["Guard Token", "Blackshard Charm", "Tower Ward",
                        "Oath-Plate of the Guard", "The Unbroken Line"],
        enchanted_names=["Muster-Slate", "Guard Whistle", "Blackshard Assay",
                         "The Infernal Guard Roll", "Zhatan's Warrant"],
        talisman_desc=[
            "Issued with the plate. Handed back with the plate, by whoever carries the body.",
            "A blackshard offcut on a thong. Worth nothing and never sold.",
            "Worn by the Tower garrison. Outside Zharr-Naggrund it marks a man as somebody's problem.",
            "The oath, stamped into a plate rather than spoken. The Guard trusts metal further than air.",
            "Nine hundred names, in order of the line they held. None of them broke it."],
        enchanted_desc=[
            "The Guard's strength, updated after every engagement. It is rarely revised upward.",
            "Three notes: hold, advance, and the one nobody has heard.",
            "Tests a blackshard billet in the time it takes to look at it. Failures go back to the pit.",
            "Every Guardsman, when he joined, and how he left. Most entries end the same way.",
            "Zhatan's own warrant. It is not argued with, and has not been for ninety years."]),
}

# Merge the two new slots into the structures build() already reads, so it stays a
# six-slot loop with no special case. DESC gains two keys per house the same way.
for _h, _e in EXTRA.items():
    HOUSES[_h]["talisman"] = _e["talisman"]
    HOUSES[_h]["enchanted_item"] = _e["enchanted_item"]
    HOUSES[_h]["names"]["talisman"] = _e["talisman_names"]
    HOUSES[_h]["names"]["enchanted_item"] = _e["enchanted_names"]
    DESC[_h]["talisman"] = _e["talisman_desc"]
    DESC[_h]["enchanted_item"] = _e["enchanted_desc"]

assert all(_k in BOUND_SPELL for _s in ABILITY.values() for _k in _s["active"]),     "an active-pool key has no BOUND_SPELL display name"


# Per-house, per-slot effect pools, rewritten 2026-08-25 so the effects match the ITEM.
#
# The old scheme gave each SLOT a staple first stat shared by every house: 13/13 talismans
# opened with ward save (x1.5 at Unique = the 18% on every single one), 13/13 armour with
# armour, 12/13 weapons with weapon strength. That was uniform to read AND it forced the
# wrong effect onto items whose names say otherwise - Snakebeard's talismans are a proof-mark,
# a tolerance gauge and a bored barrel section, and they were handing out ward save.
#
# Rule now: the pool follows the five NAMES in that house's slot, not the slot's category.
# A gunsmith's instruments give gunnery stats; a bloodline charm gives protection.
POOLS = {
    "House of Khorakk": dict(          # debts, oaths, skulls, the bull, the iron crown
        weapon=[("wh_main_effect_character_stat_weapon_strength", SELF, 20),
                ("wh_main_effect_character_stat_bonus_vs_infantry", SELF, 12),
                ("wh_main_effect_character_stat_melee_attack", SELF, 10)],
        armour=[("wh_main_effect_character_stat_armour", SELF, 16),
                ("wh_main_effect_character_stat_physical_resistance", SELF, 10),
                ("wh_main_effect_character_stat_melee_defence", SELF, 8)],
        # a debt-token, a seal, an oathstone: these bind people, they do not deflect blows
        talisman=[("wh_main_effect_character_stat_leadership", SELF, 10),
                  ("wh_main_effect_character_stat_aura_leadership_effect", SELF, 8),
                  ("wh_main_effect_character_stat_ward_save", SELF, 8)],
        enchanted_item=[("wh_main_effect_economy_gdp_mod_all", FACT, 5),
                        ("wh_main_effect_public_order_global", FACT, 3),
                        ("wh_main_effect_agent_action_success_chance", FACT, 10)]),

    "House of Baal": dict(             # ancestors, nine generations, rites, sorcery
        weapon=[("wh_main_effect_character_stat_weapon_strength", SELF, 18),
                ("wh2_main_effect_character_stat_enable_flaming_attacks", SELF, 1),
                ("wh_main_effect_character_stat_ap_damage", SELF, 12)],
        armour=[("wh_main_effect_character_stat_magic_resistance", SELF, 15),
                ("wh_main_effect_character_stat_armour", SELF, 12),
                ("wh_main_effect_character_stat_ward_save", SELF, 8)],
        # ancestor-beads and warded torcs: the founders are the protection
        talisman=[("wh_main_effect_character_stat_ward_save", SELF, 12),
                  ("wh_main_effect_character_stat_magic_resistance", SELF, 12),
                  ("wh3_main_effect_winds_of_magic_character", SELF, 6)],
        enchanted_item=[("wh3_main_effect_winds_of_magic_character", SELF, 8),
                        ("wh3_dlc23_effect_pooled_resource_conclave_influence_mod_all_sources", FACT, 8),
                        ("wh_main_effect_character_stat_miscast", SELF, -10)]),

    "Fists of Hashut": dict(           # zeal, the Black Altar, fire, hunger
        weapon=[("wh_main_effect_character_stat_melee_attack", SELF, 16),
                ("wh2_main_effect_character_stat_enable_flaming_attacks", SELF, 1),
                ("wh_main_effect_character_stat_weapon_strength", SELF, 14)],
        armour=[("wh_main_effect_character_stat_armour", SELF, 14),
                ("wh_main_effect_attribute_enable_immune_to_psychology", SELF, 1),
                ("wh_main_effect_character_stat_ward_save", SELF, 8)],
        # cinder-beads and reliquaries of a cult that does not flinch
        talisman=[("wh_main_effect_character_stat_leadership", SELF, 12),
                  ("wh_main_effect_attribute_enable_immune_to_psychology", SELF, 1),
                  ("wh_main_effect_character_stat_ward_save", SELF, 8)],
        enchanted_item=[("wh_main_effect_force_all_campaign_replenishment_rate", ARMY, 10),
                        ("wh_main_effect_force_stat_vigour_loss_reduction", ARMY, 12),
                        ("wh_main_effect_public_order_global", FACT, 3)]),

    "Horns of Hashut": dict(           # bull centaurs, the charge, the herd
        weapon=[("wh_main_effect_character_stat_bonus_vs_large", SELF, 14),
                ("wh_main_effect_character_stat_weapon_strength", SELF, 16),
                ("wh_main_effect_character_stat_ap_damage", SELF, 10)],
        armour=[("wh_main_effect_character_stat_armour", SELF, 14),
                ("wh_main_effect_character_stat_speed", SELF, 10),
                ("wh_main_effect_character_stat_physical_resistance", SELF, 8)],
        # hoof-charms, a herd-bell, a horn-tip: these move the herd
        talisman=[("wh_main_effect_character_stat_speed", SELF, 12),
                  ("wh_main_effect_force_stat_charge_bonus_pct", ARMY, 10),
                  ("wh_main_effect_character_stat_physical_resistance", SELF, 8)],
        enchanted_item=[("wh_main_effect_force_all_campaign_movement_range", ARMY, 10),
                        ("wh_main_effect_force_stat_speed_cavalry", ARMY, 10),
                        ("wh_main_effect_force_stat_charge_bonus_pct", ARMY, 8)]),

    "Slaves of the Black Dwarf": dict(  # chains, columns, stone, hobgoblin labour
        weapon=[("wh_main_effect_character_stat_melee_attack", SELF, 14),
                ("wh_main_effect_character_stat_weapon_strength", SELF, 16),
                ("wh_main_effect_character_stat_bonus_vs_infantry", SELF, 10)],
        armour=[("wh_main_effect_character_stat_armour", SELF, 18),
                ("wh_main_effect_character_stat_physical_resistance", SELF, 10),
                ("wh_main_effect_character_stat_melee_defence", SELF, 8)],
        # a chain-link, an overseer's seal, stone-dust: weight and stubbornness
        talisman=[("wh_main_effect_attribute_enable_unbreakable", SELF, 1),
                  ("wh_main_effect_character_stat_armour", SELF, 12),
                  ("wh_main_effect_character_stat_ward_save", SELF, 8)],
        enchanted_item=[("wh3_dlc23_pooled_resource_chd_labour_per_turn", FACT, 8),
                        ("wh_main_effect_force_all_campaign_sacking_income", ARMY, 15),
                        ("wh_main_effect_public_order_global", FACT, 3)]),

    "Labourfleet of Uzkulak": dict(     # docks, convoys, manifests, the iron tide
        weapon=[("wh_main_effect_character_stat_weapon_strength", SELF, 18),
                ("wh_main_effect_character_stat_bonus_vs_large", SELF, 10),
                ("wh_main_effect_character_stat_melee_attack", SELF, 10)],
        armour=[("wh_main_effect_character_stat_armour", SELF, 14),
                ("wh_main_effect_character_stat_magic_resistance", SELF, 10),
                ("wh_main_effect_character_stat_ward_save", SELF, 8)],
        # salt-charms and a bosun's token, carried against the water and the crossing
        talisman=[("wh_main_effect_character_stat_ward_save", SELF, 10),
                  ("wh_main_effect_force_stat_vigour_loss_reduction", ARMY, 12),
                  ("wh_main_effect_character_stat_leadership", SELF, 8)],
        enchanted_item=[("wh_main_effect_force_all_campaign_raid_income", ARMY, 15),
                        ("wh3_dlc23_pooled_resource_chd_labour_per_turn", FACT, 8),
                        ("wh_main_effect_force_all_campaign_movement_range", ARMY, 8)]),

    "Black Kraken Armada": dict(        # raiding, the deep, missiles, the kraken
        weapon=[("wh_main_effect_character_stat_ap_damage", SELF, 14),
                ("wh_main_effect_character_stat_weapon_strength", SELF, 16),
                ("wh_main_effect_character_stat_bonus_vs_large", SELF, 10)],
        armour=[("wh_main_effect_character_stat_armour", SELF, 12),
                ("wh_main_effect_character_stat_ward_save", SELF, 10),
                ("wh_main_effect_character_stat_magic_resistance", SELF, 10)],
        # a drowned coin, a barnacle charm, an ink-sac: sailors' luck and a hiding place
        talisman=[("wh_main_effect_character_stat_ward_save", SELF, 12),
                  ("wh_main_effect_character_stat_melee_defence", SELF, 10),
                  ("wh_main_effect_character_stat_magic_resistance", SELF, 8)],
        enchanted_item=[("wh_main_effect_force_all_campaign_loot_income", ARMY, 20),
                        ("wh_main_effect_force_all_campaign_raid_income", ARMY, 15),
                        ("wh_main_effect_force_stat_missile_damage", ARMY, 6)]),

    "House of Bzaark": dict(            # daemonbinding, the riven veil, war engines
        weapon=[("wh_main_effect_character_stat_weapon_strength", SELF, 18),
                ("wh2_main_effect_character_stat_enable_flaming_attacks", SELF, 1),
                ("wh3_main_effect_winds_of_magic_character", SELF, 8)],
        armour=[("wh_main_effect_character_stat_magic_resistance", SELF, 15),
                ("wh_main_effect_character_stat_armour", SELF, 12),
                ("wh_main_effect_character_stat_ward_save", SELF, 8)],
        # binding-beads and warding sigils: this house's charms really are wards
        talisman=[("wh_main_effect_character_stat_ward_save", SELF, 12),
                  ("wh_main_effect_character_stat_magic_resistance", SELF, 15),
                  ("wh_main_effect_character_stat_miscast", SELF, -10)],
        enchanted_item=[("wh3_main_effect_winds_of_magic_character", SELF, 8),
                        ("wh_main_effect_technology_research_rate_mod", FACT, 8),
                        ("wh3_dlc23_pooled_resource_chd_armaments_modifier", FACT, 5)]),

    "Snakebeard's Artificers": dict(    # guns, tolerances, blueprints, powder
        weapon=[("wh_main_effect_character_stat_missile_damage", SELF, 16),
                ("wh_main_effect_character_stat_ammunition", SELF, 15),
                ("wh_main_effect_character_stat_reload_time_reduction", SELF, 12)],
        armour=[("wh_main_effect_character_stat_armour", SELF, 12),
                ("wh_main_effect_character_stat_reload_time_reduction", SELF, 10),
                ("wh_main_effect_character_stat_physical_resistance", SELF, 8)],
        # THE FIX THAT STARTED THIS: a proof-mark, a tolerance gauge and a bored barrel
        # section are gunsmithing instruments. They were giving ward save.
        talisman=[("wh_main_effect_character_stat_reload_time_reduction", SELF, 12),
                  ("wh_main_effect_character_stat_ap_missile_damage", SELF, 10),
                  ("wh_main_effect_character_stat_ammunition", SELF, 10)],
        enchanted_item=[("wh_main_effect_technology_research_rate_mod", FACT, 10),
                        ("wh3_dlc23_pooled_resource_chd_armaments_modifier", FACT, 5),
                        ("wh_main_effect_character_stat_ammunition", SELF, 10)]),

    "House of Azeros": dict(            # the First Forge, embers, iron
        weapon=[("wh2_main_effect_character_stat_enable_flaming_attacks", SELF, 1),
                ("wh_main_effect_character_stat_weapon_strength", SELF, 18),
                ("wh_main_effect_character_stat_ap_damage", SELF, 12)],
        armour=[("wh_main_effect_character_stat_armour", SELF, 16),
                ("wh_main_effect_character_stat_physical_resistance", SELF, 12),
                ("wh_main_effect_character_stat_ward_save", SELF, 8)],
        # ember-beads and forge-wards, drawn straight from a fire that never goes out
        talisman=[("wh_main_effect_character_stat_physical_resistance", SELF, 12),
                  ("wh_main_effect_character_stat_armour", SELF, 12),
                  ("wh_main_effect_character_stat_ward_save", SELF, 8)],
        enchanted_item=[("wh3_dlc23_pooled_resource_chd_armaments_modifier", FACT, 5),
                        ("wh_main_effect_force_all_campaign_upkeep", ARMY, -8),
                        ("wh_main_effect_technology_research_rate_mod", FACT, 8)]),

    "Astragoth Ironhand": dict(         # the Conclave, prophecy, petrification
        weapon=[("wh3_main_effect_winds_of_magic_character", SELF, 8),
                ("wh_main_effect_character_stat_weapon_strength", SELF, 14),
                ("wh_main_effect_character_stat_ap_damage", SELF, 10)],
        armour=[("wh_main_effect_character_stat_physical_resistance", SELF, 14),
                ("wh_main_effect_character_stat_armour", SELF, 14),
                ("wh_main_effect_character_stat_speed", SELF, -6)],
        # temple beads and a petrified knuckle - the curse itself is the ward
        talisman=[("wh_main_effect_character_stat_magic_resistance", SELF, 15),
                  ("wh_main_effect_character_stat_ward_save", SELF, 10),
                  ("wh3_main_effect_winds_of_magic_character", SELF, 8)],
        enchanted_item=[("wh3_dlc23_effect_pooled_resource_conclave_influence_mod_all_sources", FACT, 8),
                        ("wh3_main_effect_winds_of_magic_character", SELF, 8),
                        ("wh3_dlc23_faction_political_diplomacy_mod_astragoth", FACT, 20)]),

    "Drazhoath the Ashen": dict(        # Azgorh, hellfire, K'daai, the Black Fortress
        weapon=[("wh2_main_effect_character_stat_enable_flaming_attacks", SELF, 1),
                ("wh3_main_effect_winds_of_magic_character", SELF, 8),
                ("wh_main_effect_character_stat_weapon_strength", SELF, 14)],
        armour=[("wh_main_effect_character_stat_armour", SELF, 14),
                ("wh_main_effect_character_stat_magic_resistance", SELF, 12),
                ("wh_main_effect_character_stat_ward_save", SELF, 8)],
        # ash-beads, a hellsmith's ward, a K'daai binding ring
        talisman=[("wh_main_effect_character_stat_magic_resistance", SELF, 12),
                  ("wh_main_effect_character_stat_ward_save", SELF, 10),
                  ("wh3_main_effect_winds_of_magic_character", SELF, 8)],
        enchanted_item=[("wh3_main_effect_winds_of_magic_character", SELF, 8),
                        ("wh3_dlc23_effect_upkeep_chd_artillery_warmachines", FACT, -10),
                        ("wh3_dlc23_faction_political_diplomacy_mod_drazhoath", FACT, 20)]),

    "Zhatan the Black": dict(           # the Infernal Guard, blackshard, the line
        weapon=[("wh_main_effect_character_stat_weapon_strength", SELF, 18),
                ("wh_main_effect_character_stat_melee_attack", SELF, 12),
                ("wh_main_effect_character_stat_ap_damage", SELF, 10)],
        armour=[("wh_main_effect_character_stat_armour", SELF, 18),
                ("wh_main_effect_character_stat_melee_defence", SELF, 12),
                ("wh_main_effect_character_stat_leadership", SELF, 8)],
        # guard tokens and oath-plates: issued kit, and the line does not break
        talisman=[("wh_main_effect_character_stat_leadership", SELF, 12),
                  ("wh_main_effect_character_stat_armour", SELF, 12),
                  ("wh_main_effect_character_stat_ward_save", SELF, 8)],
        enchanted_item=[("wh_main_effect_force_all_campaign_upkeep", ARMY, -8),
                        ("wh_main_effect_force_army_campaign_recruitment_points", ARMY, 2),
                        ("wh_main_effect_public_order_global", FACT, 3)]),

    "Ghorth the Cruel": dict(          # the Conclave, votes, decrees, auguries, whispers
        # weapon and armour also become the two magic standards (STANDARD_RUNGS), so both
        # pools stay character_stat_* - a force_stat_* key at a banner scope does nothing.
        weapon=[("wh_main_effect_character_stat_ap_damage", SELF, 14),
                ("wh3_main_effect_winds_of_magic_character", SELF, 8),
                ("wh_main_effect_character_stat_weapon_strength", SELF, 14)],
        armour=[("wh_main_effect_character_stat_ward_save", SELF, 12),
                ("wh_main_effect_character_stat_magic_resistance", SELF, 14),
                ("wh_main_effect_character_stat_armour", SELF, 10)],
        # tokens, proxies and a sealed secret: these buy deference, not deflection
        talisman=[("wh_main_effect_character_stat_aura_leadership_effect", SELF, 10),
                  ("wh_main_effect_character_stat_ward_save", SELF, 12),
                  ("wh_main_effect_character_stat_magic_resistance", SELF, 10)],
        # ledgers of favours and sealed motions: the Conclave's paperwork is the weapon
        enchanted_item=[("wh_main_effect_technology_research_rate_mod", FACT, 10),
                        ("wh3_dlc23_effect_pooled_resource_conclave_influence_mod_all_sources", FACT, 10),
                        ("wh_main_effect_agent_action_success_chance", FACT, 10)]),
}

# Item icons stay on vanilla's generic types (wh_main_anc_weapon / _armour / _talisman /
# _enchanted_item). Per-house art was tried and reverted on request: those types point at
# ui/skins/default/equipment_items_*.png, which every one of vanilla's 353 weapons and
# 210 armour also uses, so the shared silhouette is the game's own convention rather than
# a missing reference. Banner and follower art stays per-item - that IS how vanilla does
# those. The real placeholders were in the ABILITY icons; see gen_custom_abilities.py.

# Fold the rewritten pools in over the originals, and give the four gear slots their own
# ancillary_types row so they stop sharing one silhouette.
for _h, _p in POOLS.items():
    for _slot, _eff in _p.items():
        HOUSES[_h][_slot] = _eff


# Which clickable ability each house's Unique carries, per slot. Explicit, because the old
# modular index ((house_index + slot*2) % 5) ignored theme entirely - it gave Khorakk's
# debt-ledger Emberflare and Snakebeard's bore gauge Stonewrought Ward, and made houses
# 1/6/11 identical to each other.
#
# A pick may cross slots: the talisman pool is all protective, and Snakebeard's talismans are
# gunsmithing instruments, so theirs takes Binder's Focus from the enchanted pool.
ABIL_PICK = {
    "House of Khorakk": dict(
        weapon="tithe_of_blood", armour="anvil_stance", banner="tally_of_the_fallen",
        follower="overseers_lash", talisman="ancestors_regard", enchanted_item="furnace_light"),
    "House of Baal": dict(
        weapon="ruinous_edge", armour="unyielding_guard", banner="iron_discipline",
        follower="retainers_counsel", talisman="ancestors_regard", enchanted_item="arcane_surge"),
    "Fists of Hashut": dict(
        weapon="slag_temper", armour="cinder_ward", banner="the_hosts_fury",
        follower="press_ganged_zeal", talisman="warding_sigil", enchanted_item="emberflare"),
    "Horns of Hashut": dict(
        weapon="rendering_stroke", armour="slagskin", banner="advance_unbroken",
        follower="overseers_lash", talisman="stonewrought_ward", enchanted_item="veilstep"),
    "Slaves of the Black Dwarf": dict(
        weapon="oathbreakers_due", armour="anvil_stance", banner="iron_discipline",
        follower="overseers_lash", talisman="stonewrought_ward", enchanted_item="furnace_light"),
    "Labourfleet of Uzkulak": dict(
        weapon="rendering_stroke", armour="blackshard_set", banner="advance_unbroken",
        follower="hell_works_labour", talisman="bound_reprieve", enchanted_item="veilstep"),
    "Black Kraken Armada": dict(
        weapon="ruinous_edge", armour="slagskin", banner="smoke_of_zharr",
        follower="press_ganged_zeal", talisman="null_charm", enchanted_item="binders_focus"),
    "House of Bzaark": dict(
        weapon="tithe_of_blood", armour="blackshard_set", banner="smoke_of_zharr",
        follower="bodyguards_oath", talisman="bound_reprieve", enchanted_item="arcane_surge"),
    "Snakebeard's Artificers": dict(
        weapon="rendering_stroke", armour="blackshard_set", banner="iron_discipline",
        follower="hell_works_labour", talisman="binders_focus", enchanted_item="hell_works_labour"),
    "House of Azeros": dict(
        weapon="slag_temper", armour="cinder_ward", banner="the_hosts_fury",
        follower="hell_works_labour", talisman="warding_sigil", enchanted_item="furnace_light"),
    "Astragoth Ironhand": dict(
        weapon="ruinous_edge", armour="unyielding_guard", banner="iron_discipline",
        follower="retainers_counsel", talisman="null_charm", enchanted_item="arcane_surge"),
    "Drazhoath the Ashen": dict(
        weapon="slag_temper", armour="cinder_ward", banner="smoke_of_zharr",
        follower="bodyguards_oath", talisman="warding_sigil", enchanted_item="emberflare"),
    "Zhatan the Black": dict(
        weapon="tithe_of_blood", armour="unyielding_guard", banner="iron_discipline",
        follower="bodyguards_oath", talisman="ancestors_regard", enchanted_item="furnace_light"),
    # None of these is Arcane Surge: that is already Ghorth's arcane Unique (The Cruel
    # Auspice), and one lord carrying the same clickable twice reads as a mistake.
    "Ghorth the Cruel": dict(
        weapon="oathbreakers_due", armour="unyielding_guard", banner="smoke_of_zharr",
        follower="retainers_counsel", talisman="null_charm", enchanted_item="binders_focus"),
}

# Import-time check: DESC and BANNER_ICONS are hand-written per house, so a renamed house key
# or a copy-pasted line would silently ship 430 items with a hole in them. These are the three
# ways that goes wrong.
assert set(DESC) == set(BANNER_ICONS) == set(HOUSE_OF) == set(HOUSES), "house keys out of step"
for _h, _d in DESC.items():
    assert set(_d) == {"weapon", "armour", "banner", "follower",
                       "talisman", "enchanted_item"}, _h
    assert all(len(_v) == len(RARITY) for _v in _d.values()), _h
    assert len(set(BANNER_ICONS[_h])) == len(RARITY), f"{_h}: repeated banner icon"
assert len({_t for _d in DESC.values() for _v in _d.values() for _t in _v}) == 420,     "duplicate description - the whole point of DESC is that no two items read alike"
# A repeated name inside one house collides on key_for() and silently drops an item.
for _h, _hd in HOUSES.items():
    assert len({_n for _v in _hd["names"].values() for _n in _v}) == 6 * len(RARITY), _h
assert max(len(HOUSE_OF[_h]) + 1 + len(_t) for _h, _d in DESC.items()
           for _v in _d.values() for _t in _v) <= 253,     "visible description longer than vanilla's longest ancillaries_colour_text (253 chars)"
assert {_v["district"] for _v in HOUSES.values()} <= set(DISTRICT_COL), "district with no colour"
assert set(POOLS) == set(HOUSES), "pool house keys out of step"
assert set(ABIL_PICK) == set(HOUSES), "ABIL_PICK house keys out of step"
for _h, _p in POOLS.items():
    assert set(_p) == {"weapon", "armour", "talisman", "enchanted_item"}, _h
    assert all(len(_v) == 3 for _v in _p.values()), _h
# the fault this pass fixed: no slot may open with the same effect for every house
for _slot in ("weapon", "armour", "talisman", "enchanted_item"):
    _first = [POOLS[_h][_slot][0][0] for _h in POOLS]
    assert len(set(_first)) > 1, f"{_slot}: all {len(POOLS)} houses still open with one effect"


# ASSIGNABLE MAGIC STANDARDS.
#
# A real banner is not just an ancillary: the ancillary's provided_banner names a
# banners_tables row, that row names an effect_bundle, and banners_permitted_unit_sets
# decides WHICH units may carry it. The player equips the ancillary on a lord, then hands
# the banner to an eligible unit in the army.
#
# 201 of vanilla's 206 banner ancillaries carry NO ancillary_to_effects rows at all - the
# power lives in the bundle, applied to the carrying unit. These mirror that.
#
# The (unit_set, effect_scope) pairs below are the ones vanilla actually uses together;
# the scope is banner-specific and must match the unit set or the bundle does nothing.
BANNER_SCOPE = {
    "all_units":                          "character_to_character_own_banner",
    "missile_units":                      "character_to_character_own_banner",
    "dlc14_all_units_excluding_characters": "character_to_character_own_banner_not_character",
    "chd_characters":                     "character_to_character_own_banner_characters",
    "wh3_dlc23_chd_hobgoblin_units":      "character_to_character_own_banner_chd_hobgoblins",
    "wh3_dlc23_chd_category_warmachines": "character_to_character_own_banner_chd_warmachines",
    "all_land_artillery":                 "character_to_character_own_banner_war_machine_excl_grudge",
}

# Two per house: a specialist standard on the units that house is about, and a general one.
# Rung 3 (Rare 145) takes the specialist, rung 4 (Unique 200) takes the general.
BANNER_UNITS = {
    "House of Khorakk":          ["chd_characters", "all_units"],
    "House of Baal":             ["chd_characters", "all_units"],
    "Fists of Hashut":           ["dlc14_all_units_excluding_characters", "all_units"],
    "Horns of Hashut":           ["dlc14_all_units_excluding_characters", "all_units"],
    "Slaves of the Black Dwarf": ["wh3_dlc23_chd_hobgoblin_units", "all_units"],
    "Labourfleet of Uzkulak":    ["wh3_dlc23_chd_hobgoblin_units", "all_units"],
    "Black Kraken Armada":       ["missile_units", "all_units"],
    "House of Bzaark":           ["wh3_dlc23_chd_category_warmachines", "all_units"],
    "Snakebeard's Artificers":   ["all_land_artillery", "wh3_dlc23_chd_category_warmachines"],
    "House of Azeros":           ["chd_characters", "all_units"],
    "Astragoth Ironhand":        ["chd_characters", "all_units"],
    "Drazhoath the Ashen":       ["wh3_dlc23_chd_category_warmachines", "all_units"],
    "Zhatan the Black":          ["dlc14_all_units_excluding_characters", "all_units"],
    "Ghorth the Cruel":          ["chd_characters", "all_units"],
}

# Which banner rungs become real standards, and which of the house's stat pools the
# carrying unit gets. Both pools are already character-scoped unit stats, which is exactly
# what a banner bundle wants - vanilla banner bundles use character_stat_* / attribute_*.
STANDARD_RUNGS = {3: ("armour", 0), 4: ("weapon", 1)}

# slot -> (ancillaries.category, ancillaries.subcategory, ancillary_types.type for the icon)
SLOTS = {
    "weapon":   ("weapon", "",         "wh_main_anc_weapon"),
    "armour":   ("armour", "",         "wh_main_anc_armour"),
    "banner":   ("general", "banner",  "wh2_main_anc_magic_standard_dwarf_hide_banner"),
    "follower": ("general", "follower", None),   # None -> the house's own art type
    # Vanilla ships only the three generic icons for these two categories (against 55 usable
    # banner icons), so there is no per-house art rotation to do here.
    "talisman": ("talisman", "", "wh_main_anc_talisman"),
    "enchanted_item": ("enchanted_item", "", "wh_main_anc_enchanted_item"),
    # The fifth equip slot. CA labels it "Casting Item" in the panel
    # (ancillaries_categories_onscreen_name_arcane_item) and ships 157 rows, five of them
    # Chaos Dwarf, so both the category and wh_main_anc_arcane_item resolve.
    "arcane_item": ("arcane_item", "", "wh_main_anc_arcane_item"),
}
# arcane_item is NOT in SLOT_ORDER: the main loop gives every house all six of these, and
# only five houses get arcane items. See ARCANE below.
SLOT_ORDER = ["follower", "banner", "weapon", "armour", "talisman", "enchanted_item"]


# ARCANE ITEMS - ten, added 2026-08-26. Not a seventh slot on every house, which would be
# 65: five houses take two each, one from the lower half of the rarity ladder and one from
# the upper, so all five rungs appear exactly twice across the ten.
#
#   Slaves of the Black Dwarf   Common     + Rare 145
#   House of Baal               Uncommon   + Unique
#   Ghorth the Cruel            Rare 130   + Unique
#   Astragoth Ironhand          Common     + Rare 145
#   Drazhoath the Ashen         Uncommon   + Rare 130
#
# Ghorth leads CA's wh3_dlc23_chd_conclave. He arrived here as an arcane-only attribution
# and became a full fourteenth house afterwards, so his faction, district and attribution
# line now come out of HOUSES/HOUSE_OF like the other four - but his two arcane items still
# ship FIRST in his list; see the tail of build().
#
# Each house has one three-effect pool, exactly like POOLS - the rung takes the first N and
# scales. Every pool opens on a DIFFERENT effect (magic resistance / winds / Conclave
# influence / Daemonsmith rank / K'daai experience), which is the rule correction 5 in
# HANDOFF_20260825_ANCILLARY_EXPANSION.md put in place after 13/13 talismans opened alike.
#
# The extra key per item is explicit, not picked by index - that is correction 6, and the
# same reason ABIL_PICK exists. The two Uniques reuse existing custom abilities rather than
# adding two more to gen_custom_abilities.py: neither house already carries the one it
# gets, and a cross-slot pick is the documented idiom.
ARCANE = {
    "Slaves of the Black Dwarf": dict(   # chains, columns, stone, binding-glyphs
        pool=[("wh_main_effect_character_stat_magic_resistance", SELF, 12),
              ("wh3_dlc23_pooled_resource_chd_labour_per_turn", FACT, 8),
              ("wh_main_effect_character_stat_ward_save", SELF, 8)],
        items=[
            (0, "Chain-Glyph Charm",
             "A link cut from a slave-chain and scored with one binding rune. It will not "
             "hold a daemon. It holds a Hobgoblin very well, which is all that was asked.",
             None),
            (3, "Keystone of the Bound Column",
             "Set into the base of a column the gangs are chained to. The stone takes the "
             "strain, the slaves take the blame, and the overseer takes neither.",
             "wh3_main_effect_battle_barrier_health_add"),
        ]),

    "House of Baal": dict(               # ancestors, nine generations, rites, sorcery
        pool=[("wh3_main_effect_winds_of_magic_character", SELF, 8),
              ("wh_main_effect_character_stat_miscast", SELF, -10),
              ("wh_main_effect_character_stat_magic_resistance", SELF, 12)],
        items=[
            (1, "Rite-Beads of the Ninth Father",
             "Nine beads of ash-glass, one per generation. Told through in order they "
             "steady a casting; told out of order they steady nothing and offend everyone.",
             None),
            (4, "The Ninefold Reliquary",
             "Nine ancestors' ashes in nine nested jars. Gargath opens the outermost when "
             "he wants advice, and has never yet been rude enough to open the ninth.",
             "derpy_chd_effect_ability_enable_bound_reprieve"),
        ]),

    "Ghorth the Cruel": dict(            # the Conclave, votes, auguries, Zharr-Naggrund
        pool=[("wh3_dlc23_effect_pooled_resource_conclave_influence_mod_all_sources", FACT, 10),
              ("wh3_main_effect_winds_of_magic_character", SELF, 8),
              ("wh3_main_effect_force_stat_miscast_enemy", ARMY, 10)],
        items=[
            # NOT "Conclave Seal" or "Conclave Voting-Seal": Astragoth already carries a
            # "Conclave Seal" talisman and "The Conclave Record", and three near-identical
            # names in one list is the repetition the expansion handoff flagged.
            (2, "The Bought Vote",
             "Pressed into hot wax to register a vote. The Conclave has never counted the "
             "votes, only the seals, and Ghorth owns a great many seals.",
             "wh_main_effect_attribute_enable_immune_to_psychology"),
            (4, "The Cruel Auspice",
             "Ghorth reads the future in it and reports whichever version serves him. The "
             "Conclave stopped asking whether it lies and started asking what it costs.",
             "derpy_chd_effect_ability_enable_arcane_surge"),
        ]),

    "Astragoth Ironhand": dict(          # prophecy, the Conclave, petrification
        pool=[("wh3_dlc23_effect_agent_recruitment_xp_chd_daemonsmith_sorcerer", FACT, 4),
              ("wh3_main_effect_winds_of_magic_character", SELF, 8),
              ("wh_main_effect_character_stat_miscast", SELF, -10)],
        items=[
            (0, "Prophet's Chalk",
             "Ground from the bones of a Daemonsmith who miscast. Drawing the circle with "
             "it is a courtesy to the students, not a protection for the master.",
             None),
            (3, "Astragoth's Slate of Auguries",
             "He writes the omen, then the year, then who was told. Three centuries of "
             "slate say he has been wrong twice, and both entries have been sanded off.",
             "wh2_dlc12_effect_magic_cooldown_all_lores"),
        ]),

    "Drazhoath the Ashen": dict(         # Azgorh, hellfire, K'daai, the Black Fortress
        pool=[("wh3_dlc23_chd_effect_xp_gain_rate_kdaai", ARMY, 12),
              ("wh_main_effect_character_stat_ward_save", SELF, 10),
              ("wh2_main_effect_character_stat_enable_flaming_attacks", SELF, 1)],
        items=[
            (1, "Emberbrand Censer",
             "Swung before the K'daai are woken, so they smell the Legion before they smell "
             "meat. It has been dropped twice. Neither bearer needed burying.",
             None),
            (2, "Cinder-Cage of Azgorh",
             "A daemon of fire, kept small and kept angry. Drazhoath feeds it on the wick "
             "of a lamp and considers that generous.",
             "wh_main_effect_attribute_enable_causes_fear"),
        ]),
}


def arcane_meta(house):
    """(faction, district, attribution line) for an ARCANE house.

    All five are now ordinary houses; the .get() fallbacks stay so a future arcane-only
    attribution can be added inline again without touching build().
    """
    a = ARCANE[house]
    h = HOUSES.get(house, {})
    return (a.get("faction") or h["faction"],
            a.get("district") or h["district"],
            a.get("of") or HOUSE_OF[house])


# The same ways the per-house tables go wrong, on ten hand-written rows.
assert sum(len(_a["items"]) for _a in ARCANE.values()) == 10, "arcane items != 10"
assert sorted(_i[0] for _a in ARCANE.values() for _i in _a["items"]) == \
    [0, 0, 1, 1, 2, 2, 3, 3, 4, 4], "every rung must appear exactly twice"
assert len({_a["pool"][0][0] for _a in ARCANE.values()}) == len(ARCANE), \
    "two arcane pools open with the same effect"
assert len({_i[1] for _a in ARCANE.values() for _i in _a["items"]}) == 10, "duplicate name"
assert len({_i[2] for _a in ARCANE.values() for _i in _a["items"]}) == 10, "duplicate description"
for _h, _a in ARCANE.items():
    assert len(_a["pool"]) == 3, _h
    _of = arcane_meta(_h)[2]             # raises here, not deep inside build()
    for _rung, _name, _desc, _extra in _a["items"]:
        # an extra is required exactly where that rung of the ladder calls for one
        assert bool(_extra) == bool(RARITY[_rung][4]), "%s/%s: extra vs rung kind" % (_h, _name)
        assert len(_of) + 1 + len(_desc) <= 253, "%s/%s: description too long" % (_h, _name)



def scale(base, mult):
    """Round to a tidy game-facing number, never past zero, never below 1 in magnitude."""
    v = base * mult
    v = round(v) if abs(v) < 20 else int(round(v / 5.0)) * 5
    if v == 0:
        v = 1 if base > 0 else -1
    return v


def key_for(faction, name):
    # strip both namespaces: cr_chd_ (mod houses) and wh3_dlc23_chd_ (CA lords).
    # CA's prefix must never appear inside a derpy_ key - see Modding Files/CLAUDE.md.
    stem = faction.replace("cr_chd_", "").replace("wh3_dlc23_chd_", "")
    stem = stem.replace("house_of_", "")
    slug = "".join(c if c.isalnum() else "_" for c in name.lower())
    while "__" in slug:
        slug = slug.replace("__", "_")
    slug = slug.strip("_")
    # "Bzaark's Chained Daemon" under stem "bzaark" would give derpy_bzaark_bzaark_s_...
    # The possessive strip is a PREFIX strip, not lstrip("s_") - that is a character class,
    # so it ate the leading s of the next word too and turned "Astragoth's Slate of
    # Auguries" into derpy_astragoth_late_of_auguries. Only that one name of the 400 then in
    # the set hit
    # it, so this fix renames nothing already shipped (a rename invalidates saves).
    if slug.startswith(stem + "_"):
        rest = slug[len(stem) + 1:]
        slug = (rest[2:] if rest.startswith("s_") else rest) or slug
    return f"derpy_{stem}_{slug}"


def build():
    """-> list of dict rows, one per ancillary."""
    out = []
    for hi, (house, h) in enumerate(HOUSES.items()):
        for slot in SLOT_ORDER:
            cat, sub, icon_type = SLOTS[slot]
            for i, (label, score, mult, n, kind, transf, swap) in enumerate(RARITY):
                name = h["names"][slot][i]
                effects, bits = [], []
                for ekey, scope, base in h[slot][:n]:
                    val = 1 if ekey in FLAGS else scale(base, mult)
                    effects.append((ekey, resolve_scope(ekey, scope), val))
                    bits.append(LABEL[ekey].format(
                        v=(f"+{val}" if val > 0 and LABEL[ekey].startswith("{v}") else val)))
                standard = None
                if slot == "banner" and i in STANDARD_RUNGS:
                    pool_name, which = STANDARD_RUNGS[i]
                    unit_set = BANNER_UNITS[house][which]
                    bscope = BANNER_SCOPE[unit_set]
                    # the carrying unit gets the effects, not the lord: replace them
                    effects, bits = [], []
                    for ekey, _sc, base in h[pool_name][:3]:
                        val = 1 if ekey in FLAGS else scale(base, mult)
                        effects.append((ekey, bscope, val))
                        bits.append(LABEL[ekey].format(
                            v=(f"+{val}" if val > 0 and LABEL[ekey].startswith("{v}") else val)))
                    standard = dict(unit_set=unit_set, scope=bscope)
                    bits.append(f"carried by: {unit_set}")
                if kind and standard is None:
                    pool = ABILITY[slot][kind]
                    if kind == "active":
                        # the clickable one is chosen for the house, not by index
                        ekey = "derpy_chd_effect_ability_enable_" + ABIL_PICK[house][slot]
                    else:
                        # ...but it must not be one the house's own three already grant.
                        # ancillary_to_effects is keyed (ancillary, effect), so a repeat is a
                        # duplicated combined key: RPFM reports it, the game says nothing and
                        # silently drops the row, and the item ends up a rung short. It hit
                        # Fists of Hashut's Altar-Forged Plate, whose armour pool and the
                        # armour "special" pool both hold immune_to_psychology. Walk on to
                        # the next entry rather than reshuffling the pools - the index picked
                        # every other item's extra and those are all shipped.
                        have = {k for k, _s, _v in effects}
                        start = (hi + SLOT_ORDER.index(slot) * 2) % len(pool)
                        for _off in range(len(pool)):
                            ekey = pool[(start + _off) % len(pool)]
                            if ekey not in have:
                                break
                        else:
                            raise AssertionError(
                                "%s/%s rung %d: every %s pool entry is already on the item"
                                % (house, slot, i, kind))
                    scope = resolve_scope(ekey, SELF)
                    val = SCALED_EXTRAS.get(ekey)
                    val = scale(val, mult) if val is not None else 1
                    effects.append((ekey, scope, val))
                    bits.append(extra_label(ekey, val))
                prose = ", ".join(bits)
                notes = []
                if any(k in SIGN_RISK for k, _s, _v in effects):
                    notes.append("SIGN: check polarity against a vanilla row before shipping")
                if standard:
                    notes.append("ASSIGNABLE magic standard - provided_banner + "
                                 "banners_permitted_unit_sets; effects hit the carrying unit, "
                                 "not the lord")
                if slot == "follower":
                    notes.append(f"type {icon_type or h['art']}")
                if label == "Unique":
                    notes.append("transferrable=false, turns_before_swap_allowed=-1")
                out.append(dict(
                    house=house, name=name, prose=prose, rarity=label, score=score, rung=i,
                    description=(f'[[col:{DISTRICT_COL[h["district"]]}]]'
                                 f'{HOUSE_OF[house]}[[/col]] '
                                 f'{DESC[house][slot][i]}'),
                    standard=standard,
                    district=h["district"], slot=slot, category=cat, subcategory=sub,
                    # banners get their own art per house and rung, so the 65 no longer
                    # share one icon; followers fall back to the house art type.
                    anc_type=(BANNER_ICONS[house][i] if slot == "banner"
                              else icon_type or h["art"]),
                    faction=h["faction"],
                    akey=key_for(h["faction"], name), effects=effects,
                    transferrable=transf, swap=swap, note="; ".join(notes)))

    # The ten arcane items. Same row shape, but the house->slot->rung loop above does not
    # fit them: only five houses have any, and each has two rungs rather than all five.
    cat, sub, icon_type = SLOTS["arcane_item"]
    for house, a in ARCANE.items():
        faction, district, of = arcane_meta(house)
        for rung, name, desc, extra in a["items"]:
            label, score, mult, n, kind, transf, swap = RARITY[rung]
            effects, bits = [], []
            for ekey, scope, base in a["pool"][:n]:
                val = 1 if ekey in FLAGS else scale(base, mult)
                effects.append((ekey, resolve_scope(ekey, scope), val))
                bits.append(LABEL[ekey].format(
                    v=(f"+{val}" if val > 0 and LABEL[ekey].startswith("{v}") else val)))
            if extra:
                val = SCALED_EXTRAS.get(extra)
                val = scale(val, mult) if val is not None else 1
                effects.append((extra, resolve_scope(extra, SELF), val))
                bits.append(extra_label(extra, val))
            notes = []
            if any(k in SIGN_RISK for k, _s, _v in effects):
                notes.append("SIGN: check polarity against a vanilla row before shipping")
            out.append(dict(
                house=house, name=name, prose=", ".join(bits), rarity=label, score=score,
                rung=rung,
                description=f'[[col:{DISTRICT_COL[district]}]]{of}[[/col]] {desc}',
                standard=None, district=district, slot="arcane_item", category=cat,
                subcategory=sub, anc_type=icon_type, faction=faction,
                akey=key_for(faction, name), effects=effects,
                transferrable=transf, swap=swap, note="; ".join(notes)))

    # Ghorth's two arcane items shipped a day BEFORE his other thirty, so they have to keep
    # indices 1-2 in his list: the debug grant hands over items[done+1 .. n] off a saved
    # per-house count, and a moved index both skips items and re-grants others
    # (gen_anc_debug_script.py asserts the shape). Every other house got its arcane items
    # last, so only this one block moves.
    g = [r for r in out if r["house"] == "Ghorth the Cruel"]
    g.sort(key=lambda r: r["slot"] != "arcane_item")        # stable: arcane first
    return [r for r in out if r["house"] != "Ghorth the Cruel"] + g


HEAD = PatternFill("solid", fgColor="4A2511")
BAND = {"Bloodline": PatternFill("solid", fgColor="F5E3D0"),
        "Thrall":    PatternFill("solid", fgColor="E2E8DC"),
        "Forge":     PatternFill("solid", fgColor="F7DCD2"),
        "Vanilla":   PatternFill("solid", fgColor="EDEDED")}
RARFILL = {"Common": "FFFFFF", "Uncommon": "E6F2E6",
           "Rare": "DCE6F5", "Unique": "EADCF5"}
COLS = ["House / Lord", "Ancillary Name", "Effect", "Description", "Rarity",
        "uniqueness_score", "Slot", "District", "category", "subcategory",
        "ancillaries.type", "Faction key", "Suggested ancillary key", "Effect key", "Scope",
        "Value", "transferrable", "swap lock", "Notes"]
WIDTH = [26, 32, 54, 62, 10, 16, 10, 11, 11, 12, 42, 34, 46, 62, 32, 7, 13, 10, 52]


def main():
    rows = build()
    wb = Workbook()
    ws = wb.active
    ws.title = "House Ancillaries"
    ws.append(COLS)
    for i, w in enumerate(WIDTH, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
        c = ws.cell(row=1, column=i)
        c.font, c.fill = Font(bold=True, color="FFFFFF"), HEAD
        c.alignment = Alignment(vertical="center", wrap_text=True)
    ws.freeze_panes = "C2"

    for r in rows:
        # one row per item — effects stack inside their three cells rather than
        # spilling onto continuation rows with a blank A:M
        ws.append([r["house"], r["name"], r["prose"], r["description"], r["rarity"],
                   r["score"], r["slot"], r["district"], r["category"],
                   r["subcategory"], r["anc_type"], r["faction"], r["akey"],
                   "\n".join(e[0] for e in r["effects"]),
                   "\n".join(e[1] for e in r["effects"]),
                   "\n".join(str(e[2]) for e in r["effects"]),
                   r["transferrable"], r["swap"], r["note"]])
        for i in range(1, len(COLS) + 1):
            cell = ws.cell(row=ws.max_row, column=i)
            cell.alignment = Alignment(vertical="top",
                                       wrap_text=(i in (3, 4, 14, 15, 19)))
            if i <= 2:
                cell.fill = BAND[r["district"]]
            elif i in (5, 6):
                cell.fill = PatternFill("solid", fgColor=RARFILL[r["rarity"]])

    ws.auto_filter.ref = f"A1:{get_column_letter(len(COLS))}{ws.max_row}"

    all_slots = SLOT_ORDER + ["arcane_item"]
    all_houses = list(HOUSES) + [h for h in ARCANE if h not in HOUSES]
    ws2 = wb.create_sheet("Per house")
    ws2.append(["House / Lord", "District", "Faction key", "Total"] +
               [s.capitalize() for s in all_slots] +
               [r[0] for r in RARITY[:1]] + ["Uncommon", "Rare", "Unique"])
    for i, w in enumerate([26, 11, 34, 7, 10, 9, 9, 9, 9, 10, 10, 7, 8], 1):
        ws2.column_dimensions[get_column_letter(i)].width = w
        c = ws2.cell(row=1, column=i)
        c.font, c.fill = Font(bold=True, color="FFFFFF"), HEAD
    for house in all_houses:
        mine = [r for r in rows if r["house"] == house]
        district, faction = mine[0]["district"], mine[0]["faction"]
        ws2.append([house, district, faction, len(mine)] +
                   [sum(1 for r in mine if r["slot"] == s) for s in all_slots] +
                   [sum(1 for r in mine if r["rarity"] == lab)
                    for lab in ("Common", "Uncommon", "Rare", "Unique")])
        for i in range(1, 14):
            ws2.cell(row=ws2.max_row, column=i).fill = BAND[district]

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    wb.save(OUT)

    # --- checks: the brief was 5 per slot, 30 per house, plus the ten arcane items, and
    # no unlabelled effect key anywhere.
    n_arcane = sum(len(a["items"]) for a in ARCANE.values())
    assert len(rows) == len(SLOT_ORDER) * len(RARITY) * len(HOUSES) + n_arcane, len(rows)
    for house in HOUSES:
        mine = [r for r in rows if r["house"] == house and r["slot"] != "arcane_item"]
        assert len(mine) == len(SLOT_ORDER) * len(RARITY), f"{house}: {len(mine)}"
        for s in SLOT_ORDER:
            n = sum(1 for r in mine if r["slot"] == s)
            assert n == 5, f"{house}/{s}: {n}"
    # every key collides on key_for(), and a collision silently drops an item
    assert len({r["akey"] for r in rows}) == len(rows), "duplicate ancillary key"
    used = {k for r in rows for k, _s, _v in r["effects"]}
    extras = ({k for pool in ABILITY.values() for lst in pool.values() for k in lst}
              | {i[3] for a in ARCANE.values() for i in a["items"] if i[3]})
    missing = sorted(used - set(LABEL) - extras)
    assert not missing, f"no prose label for: {missing}"
    print(f"  {len(extras)} ability/attribute/status keys in the pools")
    print(f"{OUT}\n  {len(rows)} ancillaries, {ws.max_row - 1} effect rows, "
          f"{len(HOUSES)} houses x {len(SLOT_ORDER)} slots x {len(RARITY)} rarities "
          f"+ {n_arcane} arcane items across {len(ARCANE)} houses")
    print(f"  {len(used)} distinct effect keys")


if __name__ == "__main__":
    main()
