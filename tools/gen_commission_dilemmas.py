# -*- coding: utf-8 -*-
"""Flow A of HANDOFF_20260826_ANCILLARY_DILEMMAS.md - "The Commission".

    py tools/gen_commission_dilemmas.py       # writes the TSVs + the campaign Lua
    py tools/import_house_ancillaries.py      # packs them with the 430 ancillaries

Four rites ("Commission a Work", one per non-Unique rarity rung) cost Armaments, run two
to five turns, and on completion fire a dilemma offering seven slots. The chosen slot
decides WHAT KIND of item; the roll decides WHICH one, out of that house-ancillary pool
minus what the faction already owns.

Everything the panel and the dilemma need is DB - there is no Lua at all up to the choice
being made. The Lua exists only for the roll, because the engine's DB-side random
(`ADD_ANCILLARY` with value `RANDOM_ANCILLARY`) takes no category or rarity token - all
twelve vanilla uses are bare - so it would hand out any eligible ancillary in the game and
make the slot choice a lie.

Why the *rites* panel and not the Hell-Forge:
    ui/campaign ui/hud_campaign.twui.xml gates the rites button on
        CanPerformRituals && IsScriptLockActive("hide_rituals_button") == false
        && UnlockableRitualList.Filter(RitualContext.Category == "STANDARD_RITUAL").Size > 0
    and ui/campaign ui/rituals_panel.twui.xml lists exactly RitualList("STANDARD_RITUAL").
    So a STANDARD_RITUAL ritual registered to a campaign group the faction belongs to
    brings its own button and its own panel, with no .twui.xml override and none of the
    "only one modded Hell-Forge category can exist" ceiling (HELLFORGE_UNIT_CAPS.md 10).

campaign_group wh3_dlc23_feature_chaos_dwarfs is bound by
campaign_group_member_criteria_cultures to culture wh3_dlc23_chd_chaos_dwarfs (ACTOR), so
every Chaos Dwarf faction - CA's and the mod's cr_chd_* houses alike - is already a member.
No membership tables needed.

Table versions are read off vanilla, not off max(schema): rituals v4, dilemmas v3.
"""
import collections
import io
import os

import gen_house_ancillaries as gen

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "Modding Files", "source", "house_ancillaries")
LUA = os.path.join(ROOT, "Modding Files", "pack", "script", "campaign", "mod",
                   "zzz_derpy_chd_commission.lua")

FRAG = "derpy_chd_house_anc_commission"
GROUP = "wh3_dlc23_feature_chaos_dwarfs"      # culture-bound, covers every CHD faction
# Armaments, NOT Labour. wh3_dlc23_chd_labour is scope=FACTION_PROVINCE, and all 52
# pooled resources any vanilla ritual charges are scope=FACTION - zero rituals charge a
# province-scoped pool. A Labour-priced rite reads "insufficient funds" forever however
# much Labour you hold, and its cost tooltip falls back to the placeholder resource.
COST_FACTOR = "wh3_dlc23_chd_armaments_hellforge"   # spend-only: min -2^31, max 0
COST_NAME = "Armaments"

# Raw Materials, alongside Armaments. wh3_dlc23_chd_raw_materials is scope=FACTION, the
# same constraint that ruled Labour out above (FACTION_PROVINCE). Its spend-only junction
# is wh3_dlc23_chd_raw_materials_consumed - factor wh3_dlc23_chd_consumed, min -2^31 and
# max 0, exactly the shape of the armaments _hellforge one. 244 vanilla resource_costs
# already carry more than one junction row, so a two-resource price needs no tricks: one
# resource_costs row, two junctions pointing at it. Vanilla Chaos Dwarf buildings price
# raw materials at roughly 3x their armaments cost, so these do too.
RAW_FACTOR = "wh3_dlc23_chd_raw_materials_consumed"
RAW_RESOURCE = "wh3_dlc23_chd_raw_materials"    # scope FACTION, checked in vanilla
RAW_NAME = "Raw Materials"
RAW_COST = {"lesser": 300, "greater": 600, "master": 1000, "grand": 1500}

# COLUMN ORDER IN THE RITES PANEL IS NOT rituals_tables.sort_order - AND IS NOW UNSET.
# ui/campaign ui/rituals_panel.twui.xml sorts context_rituals_list with
#     UnlockableRitualList("STANDARD_RITUAL")
#         .Sort(-RitualContext.ResourceTransactionContext.AbsoluteTreasuryChange
#               + RitualContext.SlaveCost, true)
# so the only two levers are gold cost and slave cost; sort_order is ignored (47 of the 50
# vanilla STANDARD_RITUAL rows leave it 0), and pooled resources - Armaments and Raw
# Materials alike - never touch AbsoluteTreasuryChange.
# slave_cost used to hold 0/4/10/20 here purely to force the left-to-right escalation.
# It is gone, deliberately: rituals_tables.slave_cost drives CA's generic slaves pool,
# a Dark Elf / Norsca / Vampire Coast mechanic that Chaos Dwarfs do not use, so it was
# charging the wrong race's resource to buy a column order. With all four back at 0 the
# four rites tie and the panel draws them in arbitrary order again.
# There is no honest way back. The sort is ASCENDING on -AbsoluteTreasuryChange, so a gold
# price sorts the EXPENSIVE rite FIRST - for lesser -> grand to read left to right the
# cheapest commission would have to carry the largest gold cost. Live with the shuffle.

Tier = collections.namedtuple(
    "Tier", "sfx title rungs cost turns grade icon rite_text forge_line")

# Uniques (rung 4) are deliberately absent - they stay seat-only, flow D.
# One rite per rung: the rites panel is four columns wide, so four fills the row exactly.
# Vanilla Hell-Forge ritual armament costs run 100-500; these sit inside that.
# Cast turns are STAGGERED on purpose. Four rites performed on the same turn used to
# complete on the same turn, and the campaign director issued only ONE of the four
# dilemmas - the other three rites burned their Armaments for nothing. Distinct cast
# times mean a batch performed together can never land together.
#
# rite_text is the panel blurb and forge_line opens the dilemma. Both are written per
# tier rather than from one template: four columns of identical prose read as a bug, and
# the escalation from "fitted in between quotas" to "the Tower is warned about the
# smoke" is the only thing telling the player these rites differ in more than price.
#
# rite_text carries no numbers, but it DOES close on what the piece will carry. The panel
# draws the Armaments price and the turn count in its own header row directly above this
# text and greys the siblings out on its own, so repeating any of that just crowds the box
# - but it draws NOTHING about the OUTPUT, and CA's rarity bands put rungs 2 and 3 in the
# same blue (130-150), so the Daemonsmiths and the Great Furnace are indistinguishable on
# screen without it. 500 Armaments and 5 turns has to be visibly buying something.
#
# It goes FIRST, not last. Shipped once as a closing sentence and the panel still read as
# four identical cards: every card opened on flavour, so the eye scanning the row met the
# same italic prose four times and the differentiator sat in the last line where nobody
# compared it. Payoff first, flavour after.
#
# Plain text, because this field supports nothing else. Measured against vanilla via RPFM
# on local_en.pack: of the 1,430 rows in text/db/rituals__.loc, ZERO use a [[col:]] tag
# and ZERO carry an escaped newline (104 use {{tr:}}). The only two tagged rows a
# search for rituals_description_ turns up live in effect_bundles__.loc, and they merely
# reference a ritual description before adding their own green sentence - a different
# field. With no precedent, an unparsed tag prints literally on the card, so neither
# is worth the risk.
#
# It names the RARITY and stops. It went out once in the card's own voice ("three virtues
# cut deeper than any anvil cuts, and a spite bound inside"), then once as an inventory of
# what the piece carries ("two bonuses, and a battle attribute") - and neither belongs
# here. The rarity word is the one term that ties this card to the COLOUR the item will
# draw, and the effects are already itemised on the item card the dilemma puts in front of
# the player, where they are the actual rolled values rather than a promise. Repeating
# them here only risks the two going out of step. Flavour keeps one short sentence.
#
# Rungs 2 and 3 are BOTH "Rare" because CA's band is 130-150 and both sit in it. Rung 3 is
# marked "the finest Rare piece the forge can make" rather than given a rarity of its own -
# that is what separates the Daemonsmiths from the Great Furnace on screen, since the two
# produce items of identical colour and nothing else on the panel distinguishes them.
# Change RARITY and these lines become a lie - they are the only place the ladder is
# stated to the player. Keep them under ~200 characters; 191 is the longest seen to
# render in the card without clipping.
# THE ONE IMAGE THIS PACK SHIPS. CA has no Hashut-named art anywhere in the ui packs -
# a grep across all of them returns nothing - so this is the Tower of Zharr's own
# top-tier ornament, ui/skins/default/dlc23_tower_of_zharr/top_tier_bull_head.png
# (1099x834), which IS the Hashut bull skull the tower is crowned with. It replaced
# category_skull, whose crowned gold skull read as generic loot.
#
# It is SHIPPED rather than pointed at because it needs reshaping. The rites panel's
# icon component is 310x310 and its <imagemetrics> width/height match the state
# exactly, so the image is STRETCHED to a square - a 1099x834 landscape head arrives
# 32%% too tall. Padded onto a transparent square first, then down to 512, which is
# still above the 310 slot so nothing is upscaled.
# dilemmas_tables.ui_image - the looping video behind the panel. A bare name resolves to
# movies/eventpics/<player culture>/<name>.ca_vp8, and every one of these dilemmas is gated
# on the CHD culture, so all four land in movies/eventpics/chd/ (21 files there). Values are
# what CA itself uses the pic for, read out of vanilla incidents_tables:
#   hell_forge   - "Hell-Forge items unlocked". The commissions ARE the forge.
#   zharr_boon   - every Tower of Zharr reward grant, including its ancillary awards.
#   zharr_temple - the ToZ feature unlock and all three "seat claimed" incidents; flow D
#                  fires on exactly that.
# land_victory is unused by any vanilla CHD dilemma but is the battle-won pic in the same
# folder, which is when flow C fires.
COMMISSION_PIC = "hell_forge"
BINDING_PIC = "zharr_boon"
VAULT_PIC = "zharr_temple"
SPOILS_PIC = "land_victory"

BULL_ICON = r"ui\skins\default\derpy_chd_commission\rite_great_furnace.png"

TIERS = [
    Tier("lesser", "Order the Slag-Forges", [0], 100, 2, "Common",
         "cog",
         "A Common piece. The slag-forges never cool, so a small order is fitted in "
         "between the day's quotas.",
         "The slag has been raked back and the quota-work shoved aside."),
    Tier("greater", "Order the Black Anvils", [1], 200, 3, "Uncommon",
         "locked_door_star",
         "An Uncommon piece. A full shift on the black anvils is cleared and given over "
         "to your work alone.",
         "The black anvils have rung all shift, and the shift is over."),
    Tier("master", "Order the Daemonsmiths", [2], 350, 4, "Rare",
         "locked_door_star_face",
         "A Rare piece. A Daemonsmith is taken off his own work for it, and will not be "
         "pleased.",
         "The Daemonsmith has finished, and has not spoken since."),
    Tier("grand", "Wake the Great Furnace", [3], 500, 5, "the finest Rare",
         BULL_ICON,
         "The finest Rare piece the forge can make. The Great Furnace is banked up, and "
         "the Tower of Zharr is warned to expect the smoke.",
         "The Great Furnace has been let down to embers for the first time in a year."),
]

# WHERE THE WAIT LIVES, AND WHY IT MOVED.
# Tier.turns used to be rituals_tables.cast_time with cooldown_time 0. It is now
# cooldown_time, and every rite casts in CAST_TURNS.
#
# The reason is that cast time cannot be modified by anything.
# effect_bonus_value_ritual_junctions is the ONLY table that lets an effect reach into a
# ritual, and its entire vocabulary across 932 vanilla rows is ten bonus_value_ids -
# percentage_cost_mod 388, enable 191, percentage_cost_post_mod 125, cooldown_mod 95,
# disable 86, ritual_percentage_cost_mod_targeted 18, influence_percentage_cost_mod 17,
# disable_ritual_targeting 7, effect_bundle_duration_mod 3, enable_ritual_targeting 2.
# None of them touches cast_time, and effect_bundle_duration_mod is the lifetime of the
# bundle a ritual GRANTS, not the cast. CA never needed one: every vanilla STANDARD_RITUAL
# row is cast_time 0, and their idiom for a better rite is a second ritual row swapped in
# with enable/disable (wh3_main_ritual_belakor_gg_1 vs _upgraded).
#
# cooldown_mod, by contrast, is exactly this, done by CA from the tech tree:
# wh3_main_tech_kho_1_2 and wh3_main_tech_kho_5_8 each carry
# wh3_dlc26_effect_cooldown_mod_ritual_skull_throne at faction_to_faction_own_unseen,
# value -2.0. A flat TURN COUNT, not a percentage, and the two stack.
#
# The delivery wait, per tier, keyed by Tier.sfx. Deliberately SHORTER than the tier's
# cooldown_time (2/3/4/5): the cast is when the pieces arrive, the cooldown is when the
# forge will take another order, and they run CONCURRENTLY - CA's own CCO property is
# called CooldownUponActivation, so the cooldown clock starts when the rite is performed,
# not when it completes. Set them equal and the cooldown expires exactly as the rite
# delivers, which makes the whole cooldown - and the technology reduction on it - invisible.
# Keeping cast below cooldown is what leaves Industrial Revolution and Labour Organisation
# something to shorten.
#
# THE COST OF A NON-ZERO CAST, which is real and was measured at 0 for one build:
# a rite that is mid-cast is in flight, so the engine's one-ritual-in-flight rule applies
# again - performing a second commission silently kills the first, with no event and no UI
# hint (HANDOFF_20260826_COMMISSION_QUEUE.md 3). That is what set_locked, RUNNING_TEXT,
# commission_in_flight() and the turns_display banner are all for, and all four go live
# again with this constant. At 0 they were unreachable and the four rites ran independently.
#
# The cast itself can NEVER be shortened - effect_bonus_value_ritual_junctions has ten
# bonus_value_ids over 932 vanilla rows and not one of them reaches cast_time. Only the
# cooldown half is reducible, which is the other reason to keep the cast small.
#
# Grand cast cut 3 -> 1 (2026-10-15) after cancel reports with no known cause; see HANDOFF_20261015.
# Keep every cast below its cooldown so the technology cut stays visible.
CAST_TURNS = {"lesser": 1, "greater": 1, "master": 2, "grand": 1}

COOLDOWN_EFFECT = "derpy_chd_commission_cooldown_mod"
# A bare filename under ui/campaign ui/effect_bundles/ in ui.pack; the pack ships no image.
# CA picks a THEMATIC icon for these, not a generic clock - khorne_skull_throne.png on the
# Skull Throne cooldown, devotees.png on the Slaanesh cult cost - so this is the Hell-Forge.
# priority 1 is what all four vanilla precedents use.
COOLDOWN_ICON = "chd_hellforge.png"
# %+n IS THE VALUE, and without it the tech tooltip draws the sentence and no number.
# 7,374 of the 15,064 vanilla effects_description_ rows carry it and every one of the five
# ritual cost/cooldown precedents does - "Cooldown: %+n turns for individual Skull Throne
# rituals", "Rite cost: %+n%", "Unit capacity cost: %+n% for all units". A percentage takes
# a trailing literal % as well. Read out of text/db/effects__.loc in local_en.pack.
COOLDOWN_TEXT = "Cooldown: %+n turns for Hell-Forge commissions"
# LATE game, deliberately: technology_nodes.indent is the row and 9 is the BOTTOM of the
# industry lane, 0 the top. Industrial Revolution sits at indent 3 and Labour Organisation
# at indent 0, the top row, so one lands mid-tree and one caps it. Both read as "the works
# run faster", which is what a shorter forge wait is.
# the bottom row, and they were researched before the player had commissioned anything.
# technology_effects_junction is keyed (technology, effect) with ZERO duplicate pairs in
# 3,734 vanilla rows, so hanging our effect on a CA technology is a pure add, never an
# override of CA's row. -1 each, so the grand commission goes 5 -> 3 fully teched.
COOLDOWN_TECHS = [("wh3_dlc23_tech_chd_industry_15", -1.0),   # Industrial Revolution, indent 3
                  ("wh3_dlc23_tech_chd_industry_23", -1.0)]   # Labour Organisation,   indent 0

COST_EFFECT = "derpy_chd_commission_cost_mod"
# The resource the price is in, which is CA's own choice on the one CHD cost mod that had
# to name a pooled resource (chd_conclave_influence.png on the Tower of Zharr seat cost).
COST_ICON = "chd_armaments.png"
COST_TEXT = "Hell-Forge commission cost: %+n%"
# percentage_cost_mod is the 388-row workhorse of effect_bonus_value_ritual_junctions and
# it DOES reach a pooled-resource price: CA prices the CHD Hell-Forge unit-cap rituals in
# Armaments and discounts them with wh3_dlc23_chd_ritual_unit_cap_cost_mod_all, and prices
# the Tower of Zharr seats in Conclave Influence and discounts those with
# wh3_dlc23_effect_technology_chd_conclave_influence_spent_slot_claimed_mod - both
# percentage_cost_mod, neither one gold. The tech shape is CA's too:
# wh3_main_tech_sla_1_3 -> wh3_main_effect_sla_create_cult_ritual_cost_mod at
# faction_to_faction_own_unseen, value -25.0, a PERCENTAGE and negative for cheaper.
# LATE game, same reasoning as COOLDOWN_TECHS, and paired one rung each the same way:
# Industrial Security at indent 3 and Unilateral Agreements at indent 0, the top row. Both
# read as "what the works consume costs you less". The commissions are priced in Armaments AND Raw Materials: -15 each,
# -30% fully teched.
COST_TECHS = [("wh3_dlc23_tech_chd_industry_16", -15.0),   # Industrial Security,   indent 3
              ("wh3_dlc23_tech_chd_industry_24", -15.0)]   # Unilateral Agreements, indent 0

# CA's own Hell-Forge panel art, pointed at in place - the pack ships NO image of its own.
# The rites panel stretches rituals_tables.icon into a ~200px slot, and the placeholder
# this replaced (region_action_gift_zhar.png) is **40x40**, which is exactly why it
# arrived as a blur. These four are 342x342, 406x504, 212x293 and 155x227, all from
# ui2.pack (NOT ui.pack - that has ui/campaign ui but no ui/skins at all), and they read
# as an escalation on their own: bronze cog, iron star, gilded horned mask, crowned gold
# skull. Hand-drawn replacements were tried first and looked worse than the placeholder.
ICON_DIR = r"ui\skins\default\dlc23_chd_hell_forge"

# choice_key -> slot. FIRST..SEVENTH are vanilla cdir_events_dilemma_choices rows, so the
# mod adds none. Vanilla ships one 9-choice and three 7-choice dilemmas, so seven renders.
SLOTS = [
    ("FIRST",   "weapon",         "A weapon",
     "Let the smiths beat out something that kills."),
    ("SECOND",  "armour",         "A suit of armour",
     "Plate, and enough of it that the wearer's opinion stops mattering."),
    ("THIRD",   "talisman",       "A talisman",
     "A small thing, bound tight, worn close."),
    ("FOURTH",  "enchanted_item", "An enchanted item",
     "Something with a use, and a price for using it."),
    ("FIFTH",   "arcane_item",    "A casting item",
     "For the Sorcerer-Prophets. They will complain about it regardless."),
    ("SIXTH",   "banner",         "A standard",
     "Cloth, iron and a name. Slaves march better under a name."),
    ("SEVENTH", "follower",       "A retainer",
     "Not forged. Selected, which takes longer and costs more."),
]

# The eighth button: take no item, get half the Armaments back. The choice list lays
# out 2 per row, so seven leaves a hole beside "A retainer" and this fills it.
# The refund must ride a factor whose junction allows a POSITIVE amount. The rite's own
# wh3_dlc23_chd_armaments_hellforge is min -2^31 / max 0 - spend-only - so a refund
# through it clamps to nothing. wh3_dlc23_chd_armaments_events is min -2^31 / max +2^31.
# And the Lua call takes the pooled_resource_factors key ("events"), NOT the junction's
# unique_id: CA's own shape in wh3_campaign_caravans_core.lua (caravan_escort) and
# wh2_dlc11_treasure_maps.lua ("cst_infamy", "missions", 150, false).
REFUND_CHOICE = "EIGHTH"          # a real cdir_events_dilemma_choices row, like FIRST..NINTH

# FLOW D - THE VAULT (the Unique payoff).
# Take a house and its vault opens: one dilemma, one Unique per slot, pick ONE. This is the
# only route to the 86 Uniques - commissions and spoils both draw from non-Uniques only.
#
# THE SHAPE IS FLOW A'S, DELIBERATELY. Every house has exactly one Unique per slot (verified:
# 6 slots x 12 houses + 7 for Baal and Ghorth = 86), so the vault is offer() with a fixed pool
# instead of a random draw and no refund button. Same SLOTS list, same choice keys, same
# unowned(), same faction_ancillary_gain. Nothing new was needed for it.
#
# TWO TRIGGERS, BECAUSE THERE ARE FOURTEEN HOUSES AND TEN SEATS.
#   ten houses   RitualCompletedEvent on derpy_ritual_chd_toz_annex_<suffix>
#   CA's four    FactionJoinsConfederation
# The seat claim is NOT reducible to the confederation event: zz_derpy_toz_annex.lua only
# calls force_confederation when the house is live AND is not the claiming faction itself, so
# claiming a dead house's seat (Black Dwarf and Abnagg do not exist outside IEE) or your own
# raises no confederation at all. Going the other way, restricting the confederation listener
# to the four CA factions is what keeps the ten from firing twice - no guard needed.
#
# ponytail: pick ONE of six. The other five are reachable only in another campaign. The design
# wanted a follow-up dilemma gated on Conclave Influence for the rest; add that when there is a
# repeatable trigger worth hanging it on - a seat is claimed once, so there is none today.
# ONE DILEMMA KEY PER HOUSE, NOT ONE FOR ALL FOURTEEN. Title, body and every choice label
# are DB loc rows keyed by the dilemma key, and CAMPAIGN_DILEMMA_BUILDER_SCRIPT_INTERFACE
# has no text setter (is_null_interface, possible_choices, add_choice_payload,
# remove_choice_payload, add_target, remove_target) - so a single key made thirteen
# different vaults read as the same dilemma thirteen times. Claiming seats in a row issues
# them back to back and the engine loses NOTHING (script_log_300826_1307.txt: 13 opens, 13
# DilemmaIssuedEvents, 13 choice clicks, one issuing the instant the last was answered) -
# but with identical words on every one it reads as one stuck panel, and the player cannot
# tell whose vault they are looting.
VAULT = "derpy_chd_vault"          # key PREFIX; vault_keys() appends the house
VAULT_TITLE = "The Vault of %s"    # 42 chars at the longest; 207 of CA's 1,127 exceed that
VAULT_BODY = (
    "You hold %s now, and the room at the bottom of it. Six pieces on six hooks, "
    "each one the best thing their line ever made and none of them meant to leave. "
    "Take one. The rest can stay where their makers left them.")
# A BARE HOOK PAYS MATERIALS, IT DOES NOT PRINT A SENTENCE. The first build gave the empty
# slot campaign_payload_ui_details "derpy_chd_vault_empty" through payload_builder:text_display,
# and it drew NOTHING - twelve of the fourteen houses hung no arcane item, so "Their casting
# item" was a live button with an empty payload list under it (seen in game, and the log shows
# six offers and no seventh). "state" is a fixed engine vocabulary, and the row is gone.
# A pooled-resource transaction is a payload the panel definitely previews - flow A's refund
# button is nothing else. Priced for WHEN IT FIRES, not for what the slot is worth: a seat
# claim costs 300 Conclave Influence and confederation takes a war, so nobody sees this
# dilemma early. 1500/3000 is three grand commissions' worth of stock - still the clear
# booby prize beside a Unique, which is the point, but not an insult at turn 90.
# The factor must be one whose junction ALLOWS A GAIN for BOTH resources; only two do, and
# wh3_dlc23_chd_tower_of_zharr_effects is the one that is also true (the vault opens off a
# seat claim). Its junctions are wh3_dlc23_chd_{armaments,raw_materials}_gained_toz, both
# min 0 / max 2^31. The armaments "events" factor used by the refund has NO raw materials
# junction at all, and _consumed / _hellforge are spend-only and clamp a gain to zero.
VAULT_FACTOR = "wh3_dlc23_chd_tower_of_zharr_effects"
VAULT_EMPTY_ARM = 1500
VAULT_EMPTY_RAW = 3000
VAULT_CHOICES = [
    ("FIRST",   "weapon",         "Their weapon",
     "The one they were still arguing about how to make."),
    ("SECOND",  "armour",         "Their armour",
     "Worn by whoever the house needed to survive that year."),
    ("THIRD",   "talisman",       "Their talisman",
     "Small, and kept where nobody had to be told about it."),
    ("FOURTH",  "enchanted_item", "Their enchanted work",
     "It does what the house needed done. Ask them what it cost later."),
    ("FIFTH",   "arcane_item",    "Their casting item",
     "Barely any house ever hung one of these. Most of these hooks are bare, and a bare "
     "hook is worth its weight in stock."),
    ("SIXTH",   "banner",         "Their standard",
     "Carried at the front of everything they ever won."),
    ("SEVENTH", "follower",       "Their retainer",
     "He came with the vault. He does not think of it as a change of employer."),
]

# ritual suffix -> the house it seats. MUST match ANNEX_SEATS in
# Modding Files/pack/script/campaign/cr_combi_expanded/mod/zz_derpy_toz_annex.lua - the
# suffixes are not derivable from the faction keys (fists, black_dwarf, snakebeard...).
# The assert in vault_pool() fails loudly if a house is added, renamed or dropped.
ANNEX_RITUAL = "derpy_ritual_chd_toz_annex_"
ANNEX_SEATS = {
    "khorakk":      "cr_chd_house_of_khorakk",
    "baal":         "cr_chd_house_of_baal",
    "fists":        "cr_chd_fists_of_hashut",
    "horns":        "cr_chd_horns_of_hashut",
    "black_dwarf":  "cr_chd_slaves_of_the_black_dwarf",
    "uzkulak":      "cr_chd_warfleet_of_uzkulak",
    "black_kraken": "cr_chd_black_kraken_armada",
    "bzaark":       "cr_chd_house_of_bzaark",
    "snakebeard":   "cr_chd_snakebeards_artificers",
    "azeros":       "cr_chd_house_of_azeros",
}
# CA's four lords have no Tower of Zharr seat, so confederation stands in for the claim.
VAULT_CONFED = [
    "wh3_dlc23_chd_astragoth",          # Astragoth Ironhand
    "wh3_dlc23_chd_legion_of_azgorh",   # Drazhoath the Ashen
    "wh3_dlc23_chd_zhatan",             # Zhatan the Black
    "wh3_dlc23_chd_conclave",           # Ghorth the Cruel
]

# FLOW C - SPOILS OF WAR (the trophy).
# Beat the lord of one of the fourteen attributed houses and take a piece of their work off
# the field. The only flow that hands an item to a CHARACTER rather than the faction pool,
# and the only one not driven by a rite.
#
# WHY THE LOSER'S OWN INVENTORY IS NOT CHECKED.
# The design called for "loser held a lootable item". Nothing ever grants these items to an
# AI house - commissions are player-driven - so that gate would make the flow fire never.
# What is looted is a piece of THAT HOUSE'S WORK, which is the fiction anyway, chosen from
# the house's non-Uniques the winner does not already own.
#
# UNIQUES ARE NOT REACHABLE HERE, BY CONSTRUCTION. The pool below is built from
# rarity != "Unique", so the 86 seat-only pieces cannot be looted no matter what
# can_be_stolen says - that column governs the ENGINE's own loot behaviour and a script
# grant does not consult it.
SPOILS = "derpy_chd_spoils"
SPOILS_TITLE = "Spoils of the Field"
SPOILS_BODY = (
    "The field is yours, and so is what is lying on it. One piece is worth carrying off - "
    "house work, properly marked, and its owner is in no position to argue the point. "
    "Your Daemonsmiths will want it. So will the Tower.")
SPOILS_CHOICES = [
    ("FIRST", "Keep it",
     "It stays with the lord who won it. Let the house it came from hear about that."),
    ("SECOND", "Strip it for metal",
     "Break the marks off first. Good iron is good iron whoever signed it."),
    ("THIRD", "Send it to the Tower",
     "A gift to the Conclave, with your name on the docket and theirs on the piece."),
]
# Per cent, rolled once per battle side, picked off the beaten commander: a legendary lord
# is a named piece of that house's story and always leaves something behind, a generic one
# is a coin flip. character_details():is_unique() is the legendary test - agent_subtypes marks CA's
# named lords unique and every generic lord not.
SPOILS_CHANCE = 50            # generic lord
SPOILS_CHANCE_LEGENDARY = 100 # character_details():is_unique() - Zhatan, Astragoth, Drazhoath, Ghorth, ...
SPOILS_ARMAMENTS = 150        # choice SECOND
SPOILS_INFLUENCE = 40         # choice THIRD - a seat claim costs 300
# min 0 / max 2^31 - gain-only, which is what a reward wants. Read out of vanilla
# pooled_resource_factor_junctions: the FACTOR key here happens to equal the junction's
# unique_id, which is not true of the armaments ones (junction wh3_dlc23_chd_armaments_events
# wraps the bare factor "events").
INFLUENCE_RESOURCE = "wh3_dlc23_chd_conclave_influence"
INFLUENCE_FACTOR = "wh3_dlc23_chd_conclave_influence_gained_events"

# FLOW B - THE BOTCHED BINDING (the gamble).
# Fires after a slot choice on the TOP rite only, and only when an item was actually
# offered for that slot. Three buttons: keep it, gamble it, or break it up.
#
# WHY THIS IS A SECOND DILEMMA AND NOT THREE MORE BUTTONS ON THE COMMISSION.
# The choice vocabulary is a fixed 17-row engine table and a commission already spends
# eight of it (seven slots plus the refund). Three more per slot is 21 buttons on one
# panel. A follow-up dilemma keeps both at a sane width and costs one extra record.
#
# THE FOUR OUTCOMES.
# It began as a coin-flip - a second piece, or 250 Armaments gone - and the stake was
# wrong: 250 Armaments is nothing next to a finest-Rare piece, so the "loss" never bit and
# the button was close to free. Now the piece ITSELF is the stake, and it can go four ways:
#
#     UNIQUE     the piece becomes a Unique of the same slot        the piece is replaced
#     DOUBLE     a second piece off the same shelf                  the piece is kept
#     DOWNGRADE  the piece becomes an Uncommon of the same slot     the piece is replaced
#     RUIN       the piece is gone and nothing replaces it          the piece is destroyed
#
# The split keeps the original 60/40 - 5 + 55 good, 30 + 10 bad - so the odds the player
# already had are unchanged and only the texture is new. No Armaments change hands on any
# arm any more: losing the piece IS the penalty, and charging on top of it double-dips.
#
# All four candidates are picked when the gamble is QUEUED, not when it resolves, so they
# survive the save/reload a pending dilemma can sit across, and so a slot with nothing free
# at a rung is known before the roll rather than after (see the degrade rules in the drain).
#
# Uniques were "seat-only by design" when this was written. They are not: the upgrade roll
# already grants one at 0.1%% per slot, so flow D's vault is where a Unique is CHOSEN, not
# the only place one can appear.
BINDING = "derpy_chd_commission_binding"
BINDING_RITE = "derpy_chd_commission_grand"      # the only rite that opens the gamble
BINDING_TITLE = "The Binding Is Not Yet Set"
BINDING_BODY = (
    "The piece is out of the mould and still bright, and a Daemonsmith is standing over it "
    "with his hands behind his back. There is a window - brief - in which something further "
    "could be bound into the metal.")
BINDING_CHOICES = [
    ("FIRST", "Let it cool",
     "Take the piece as commissioned. It is what you asked for, and it is finished."),
    ("SECOND", "Push for a Second Piece",
     "The safer push. He has done this before, and it usually holds."),
    ("THIRD", "Push for Greater",
     "The greedy push. He has done this twice and will not say what happened the "
     "second time."),
    ("FOURTH", "Back to the furnace",
     "Break it down for what can be reclaimed. Some of the Armaments come back. "
     "The shift does not."),
]
# Per cent, rolled in Lua after the button is pressed. Ordered best to worst; the Lua
# tests cumulative thresholds in this order. KEPT carries no share - it is the fallback
# for a rung that has nothing free in the taken piece's slot, and is reachable only late.
#
# ponytail: these four numbers are the whole balance of the gamble. 5/55/30/10 preserves
# the 60/40 the coin-flip already had. Raise RUIN and the button stops being pressed.
BINDING_OUTCOMES = [
    # outcome, loc key, title, primary, secondary, good?. The odds live in BINDING_ARMS
    # below,
    # because since the split the same outcome pays different odds on different buttons.
    #
    # EVERY ARM THAT REPLACES THE PIECE SAYS SO IN THE PRIMARY LINE. cm:show_message_event
    # takes loc KEYS, so no line can name the item - the feed message is the player's only
    # notice that the commissioned piece was consumed, and UNIQUE shipped reading as a pure
    # gain. Three of the five take the piece: UNIQUE, DOWNGRADE and RUIN.
    #
    # PRIMARY IS THE SUBTITLE, SECONDARY THE BODY (2026-10-10). The panel draws primary in
    # the large font under the title and secondary in the boxed panel below it; CA's own
    # rows keep primary to a few words. Ours had the body in the large font.
    ("UNIQUE", "derpy_chd_binding_unique",
     "The Binding Takes",
     "Your Piece Is Spent on a Unique",
     "The binding went deeper than the Daemonsmith intended. The piece you commissioned "
     "went into it and did not come back out. What lies on the anvil in its place is one "
     "of a kind, and he already regrets showing you it could be done.", True),
    ("DOUBLE", "derpy_chd_binding_win",
     "The Binding Holds",
     "You Keep Both Pieces",
     "The binding took. The second piece came off the anvil while the first was still "
     "glowing, and both are yours. The forge-masters are not saying how, and you are not "
     "asking.", True),
    ("DOWNGRADE", "derpy_chd_binding_down",
     "The Binding Slips",
     "A Lesser Piece Replaces Yours",
     "The metal took the change badly. The piece you commissioned is gone, and what the "
     "Daemonsmith salvaged off the anvil is a lesser piece than the one you ordered. The "
     "order will not be amended.", False),
    ("RUIN", "derpy_chd_binding_ruin",
     "The Binding Turns Inward",
     "Your Piece Is Destroyed",
     "The binding went into the metal and kept going, and when it stopped there was "
     "nothing left to put on the rack. The piece is gone, along with the shift's work.",
     False),
    ("KEPT", "derpy_chd_binding_slip",
     "The Binding Will Not Take",
     "Your Piece Is Unchanged",
     "The Daemonsmith works at it until the glow dies, then puts his tools down without "
     "a word. The piece is exactly as it was.", False),
]

# THE TWO PUSHES. One button covering all four outcomes made the good ones indivisible -
# a player who wanted the Unique had to accept the Double, and the 5%% that made it worth
# wanting was invisible. Split, each button is a stake the player chose: the same piece
# risked either way, but SECOND is the safer bet for the smaller prize and THIRD the
# greedy one. SECOND is exactly the original coin-flip's 60/40.
#
# ponytail: these six numbers ARE the balance of the gamble, and nothing else is. The
# under-button text is GENERATED from them, so a change here cannot leave the UI lying.
BINDING_ARMS = [
    # choice, lead, the rest of the under-button line, [(outcome, per cent) best to worst]
    ("SECOND", "Double it.", "A second piece off the same shelf, if it holds.",
     [("DOUBLE", 60), ("DOWNGRADE", 30), ("RUIN", 10)]),
    ("THIRD", "Strengthen it.", "One of a kind, if it takes.",
     [("UNIQUE", 25), ("DOWNGRADE", 45), ("RUIN", 30)]),
]
_MSG = set(o[0] for o in BINDING_OUTCOMES)
for _ck, _lead, _win, _odds in BINDING_ARMS:
    assert sum(p for _, p in _odds) == 100, (_ck, "arm odds must total 100")
    assert all(o in _MSG for o, _ in _odds), (_ck, "arm names an outcome with no message")

# The SECOND button's payload entry. It used to be a random_subpayload; that call is INERT
# from script (see the Lua comment at offer_binding) so the button now carries a plain text
# display and the roll happens in the drain.
# THE ODDS ARE NOT PRINTED ANYWHERE.
# They were briefly in three places at once - body, label and the line under the button -
# which reads as three different facts until you notice it is one. Cut to none: a binding
# is a gamble, and the two pushes are told apart by what they are FOR, not by a number.
# BINDING_ARMS stays the only place the balance lives; it is just no longer quoted.
BINDING_BODY += (" Either push can leave you with a lesser piece, or with nothing at all.")

# THE EVENT FEED RECORD. show_message_event's LAST argument is not a free number: CA's
# doc has it looked up from event_feed_message_events -> campaign_groups ->
# campaign_group_member_criteria_values, and the shipped 0 is not a scripted event type at
# all - the lowest vanilla one is 10. The engine logged the call and drew NOTHING, which is
# exactly what was reported. All 147 vanilla scripted groups are ungated (no culture,
# faction or subculture criteria), so an index could have been borrowed - but every one of
# them carries another race's artwork, and there is no chd/ scripted record in vanilla.
#
# Two of our own, then: a good one and a bad one, four rows each across four tables. The
# `event` value has to agree with the `persistent` argument - scripted_persistent_event
# means passing true, which is right anyway: losing a commissioned piece belongs in the
# event history. Indices are far above vanilla's 1960 ceiling to stay clear of other mods.
BINDING_FEED = [
    # key, index, image, icon, sound - image/icon/sound values all taken from vanilla rows
    # override_icon is a BARE FILENAME resolved against ui/campaign ui/message_icons/,
    # so ours ship there. All 18 vanilla icons are generic (rite / ritual / military /
    # city / agent, each in a positive-negative pair) and none of them is a forge; these
    # are the Tower's bull skull at CA's own 74x74, the bad one cooled and dimmed.
    ("derpy_chd_event_feed_binding_good", 7301, "chd/civilisation_up",
     "derpy_chd_binding_good.png", "UI_CAM_POPUP_Message_Event_Positive"),
    ("derpy_chd_event_feed_binding_bad", 7302, "chd/civilisation_down",
     "derpy_chd_binding_bad.png", "UI_CAM_POPUP_Message_Event_Negative"),
]
BINDING_IDX = dict((o[0], BINDING_FEED[0 if o[5] else 1][1]) for o in BINDING_OUTCOMES)

BINDING_IDX_LUA = "".join(
    "\t%s = %d,\n" % (o, i) for o, i in sorted(BINDING_IDX.items()))

BINDING_RISK = "derpy_chd_binding_risk"          # SECOND, the safer push
BINDING_GREAT = "derpy_chd_binding_great"        # THIRD, the greedy one
BINDING_RISK_ICON = "ui/skins/default/icon_alert_message.png"
def _cumulative(odds):
    """[(outcome, pct)] -> [(outcome, running total)], which is what the Lua walks."""
    run = 0
    out = []
    for o, p in odds:
        run += p
        out.append((o, run))
    assert out[-1][1] == 100, out
    return out


BINDING_ARM_PAY = {"SECOND": BINDING_RISK, "THIRD": BINDING_GREAT}
# The line under each push says what it is FOR. The odds are on the label above it.
BINDING_ARM_TEXT = dict(
    (ck, "%s %s" % (lead, rest)) for ck, lead, rest, _odds in BINDING_ARMS)

# The outcome goes on the event feed: the roll happens after the panel has closed, so
# without it the player presses a button and sees nothing at all - which is exactly what
# was reported. cm:show_message_event takes loc KEYS, so no line can name the item. The
# five messages live in BINDING_OUTCOMES above, beside the odds they belong to.
BINDING_KEPT = "derpy_chd_binding_kept"
BINDING_KEPT_TEXT = "Cool it. You keep exactly what you ordered."
BINDING_KEPT_ICON = "ui/skins/default/icon_check.png"

# The THIRD button drew only its Armaments number, so it was the one choice with no line
# under it. Same icon as KEPT deliberately: check = the outcome is known before you press,
# alert = it is not. The refund total renders itself, so this must not repeat it.
BINDING_MELT = "derpy_chd_binding_melt"
BINDING_MELT_TEXT = "Melt it down. The piece is gone for good."
BINDING_MELT_ICON = BINDING_KEPT_ICON

REFUND_LABEL = "Douse the crucibles"
REFUND_BLURB = ("Break the moulds, rack the metal, and tell the forge-masters nothing was "
                "ever ordered. Half the Armaments come back. The slaves do not.")
ARM_RESOURCE = "wh3_dlc23_chd_armaments"
ARM_GAIN_FACTOR = "events"

# What the panel renders per choice, read off ui/campaign ui/dilemma.twui.xml:
#   choice_button          -> LocalisedChoiceLabel     the button text
#   choice_button tooltip  -> LocalisedChoiceTitle     the hover flavour (line 1381)
#   payload_list           -> CcoCampaignEventDilemma.PayloadOfChoice(ChoiceKey).Entries
#     -> template_payload_ancillary   when the entry is an ancillary: its rarity frame,
#        icon and NAME, with the full ui/campaign ui/edict_tooltip on hover
#     -> template_payload_entry       otherwise: an icon and a line of text
#
# So the item can be previewed only if the engine already knows WHICH item that choice
# grants when the panel is drawn. That is why the roll happens at ritual completion and
# not at DilemmaChoiceMadeEvent: the seven items are rolled first, then attached with
# payload_builder:faction_ancillary_gain(faction, key) and the panel draws the cards.
# CA's own vanilla precedent for exactly this is
# script/campaign/main_warhammer/minor_cults/mc_peg_street_pawnshop.lua, which offers
# runtime-chosen ancillaries as dilemma choices the same way.
#
# The consequence: the DB no longer fires the dilemma. rituals.completion_payload points
# at vanilla's do-nothing payload record "empty" (26 vanilla rituals use it, all of them
# script-driven), and the Lua listens for RitualCompletedEvent instead.
EMPTY_PAYLOAD = "empty"

# The one text_display line still needed: a slot whose pool this faction has exhausted.
# Everything else the player needs is on the ancillary card itself.
EXHAUSTED = "derpy_chd_commission_exhausted"
EXHAUSTED_TEXT = ("Your houses have already produced every piece of this kind at this "
                  "quality. Choose another.")
EXHAUSTED_ICON = "ui/skins/default/icon_alert_message.png"


def dilemma_body(tier):
    return (tier.forge_line + " The forge-masters have been paid and the slaves are "
            "already dead at the crucibles. Seven pieces lie cooling on the anvils, one "
            "of every kind, each of " + tier.grade + " quality and none of them made "
            "twice. Hashut permits you one.")


# VANILLA ANCILLARIES IN THE COMMISSION POOLS
# The 430 house pieces were the whole pool, which capped a rite's slot at 14 candidates
# (2 for arcane). Vanilla adds 117 more, and they are picked by CA's own statements
# rather than by taste:
#
#   faction_set        the gate, and it is CULTURE-keyed. A Chaos Dwarf faction passes
#                      `all`, `anc_set_exclusive_chaos_dwarfs`, `chaos_dwarfs`,
#                      `all_except_khorne_dwarfs` (which removes wh_main_dwf_dwarfs, a
#                      DIFFERENT culture), `has_ranged_character` and
#                      `NotFavouredCorruptionKhorne`. It does NOT pass
#                      anc_set_multi_kislev_norsca_bretonnia_chaos_dwarfs_empire_...
#                      despite the name - its eight rows list wh_main_dwf_dwarfs, the
#                      ordinary Dwarfs. Read the rows, never the set name.
#   randomly_dropped   CA's own "this may be found at random". It is what keeps the
#                      legendary quest items out: of the 181 eligible pieces scoring
#                      199-200 (Glyph of Potec, Armour of Dawn, Storm Daemon, the
#                      Widowmaker) NOT ONE is randomly_dropped. No hand-written
#                      blocklist is needed and none should be added.
#   uniqueness_score   CA's own rarity ladder, mapped onto our five rungs below.
#   category           `mount` is dropped - 362 of the 721 eligible rows are mounts and
#                      a forge does not produce a horse. Vanilla has no `banner` or
#                      `follower` category: both live under `general`, and the two are
#                      told apart by `provided_banner` being set. All 17 eligible
#                      `general` rows turn out to be banners, so the follower slot gets
#                      no vanilla additions at all.
#
# Rung 4 is deliberately NOT drawn from vanilla. Uniques stay the mod's own, so the
# Tower of Zharr vault remains the only place one is chosen.
VANILLA_CULTURE = "wh3_dlc23_chd_chaos_dwarfs"
VANILLA_SKIP_CATEGORIES = {"mount"}
# uniqueness_score -> rung. These are CA's OWN ranges out of
# ancillary_uniqueness_groupings_tables, which is what decides the COLOUR the card draws:
# common 35-50 grey, uncommon 80-100 dark red, rare 130-150 BLUE, crafted 199, unique 200.
# Cutting anywhere else ships a grey item as an Uncommon and a dark-red one as a Rare -
# which is exactly what (39, 79, 129, 198) did, one whole band low on 74 of the 117.
# The rare band splits 130-140 / 141-150 to mirror our own two Rare rungs (130 and 145).
# The gaps (0-34, 51-79, 101-129, 152-198) match NO grouping row, so an item scoring
# there has no rarity colour at all: rung_of returns None and it is dropped.
VANILLA_BANDS = [(35, 50, 0), (80, 100, 1), (130, 140, 2), (141, 150, 3)]


def vanilla_pool():
    """{rung: {slot: [ancillary keys]}} - vanilla pieces a CHD faction may be handed."""
    try:
        import read_vanilla_cache as rvc
        anc, _ = rvc.load("ancillaries")
        items, fields = rvc.load("faction_set_items")
        # faction_set says who may OWN an item, not who may WEAR it. Seven vanilla items drop at
        # random and are still locked to one agent subtype; none is CHD-eligible today, so this
        # changes nothing yet - it is here so a patch cannot slip one in (2026-09-24, the victory
        # trophies shipped five of Zhatan's and Gorduz's items this way).
        locked = {r["ancillary"] for r in rvc.load("ancillaries_included_agent_subtypes")[0]}
    except Exception as exc:                       # noqa: BLE001 - the message is the point
        raise SystemExit(
            "cannot read the vanilla ancillary tables from .skilltree_cache: %s\n"
            "Re-cache them with:  py tools/fetch_vanilla_tables.py ancillaries "
            "faction_set_items\n"
            "(the cache is deliberately deleted after a game patch, and this pool must "
            "be re-derived when it is)" % exc)

    sets = collections.defaultdict(list)
    for r in items:
        sets[r["set"]].append(r)

    def row_hits(r):
        if r["faction"]:
            return False                # no vanilla set names an individual CHD faction
        if r["culture"]:
            return r["culture"] == VANILLA_CULTURE
        if r["subculture"]:
            return r["subculture"] == VANILLA_CULTURE
        return True                     # a wholly empty row means everyone

    def eligible(set_name):
        rows = sets.get(set_name)
        if not rows:
            return False                # a set with no items reaches nobody
        if any(row_hits(r) for r in rows if r["remove"]):
            return False
        includes = [r for r in rows if not r["remove"]]
        return any(row_hits(r) for r in includes) if includes else True

    ok = {n for n in {r["faction_set"] for r in anc} if eligible(n)}

    def rung_of(score):
        for lo, hi, rung in VANILLA_BANDS:
            if lo <= score <= hi:
                return rung
        return None                 # no grouping row, so no rarity colour - not offerable

    def slot_of(r):
        if r["category"] == "general":
            return "banner" if r["provided_banner"] else "follower"
        return r["category"]

    slots = {sl for _, sl, _, _ in SLOTS}
    out = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in anc:
        if r["faction_set"] not in ok or r["category"] in VANILLA_SKIP_CATEGORIES:
            continue
        if not r["randomly_dropped"] or r["key"] in locked:
            continue
        rung, slot = rung_of(r["uniqueness_score"]), slot_of(r)
        if rung is None or slot not in slots:
            continue
        out[rung][slot].append(r["key"])
    for rung in out:
        for slot in out[rung]:
            out[rung][slot].sort()      # stable output, so a rebuild diffs cleanly
    # Every rung populated, or CA has moved its bands and the pool has gone lopsided
    # without anyone noticing - the failure this file already shipped once.
    assert set(out) == {0, 1, 2, 3}, "vanilla rungs present: %s" % sorted(out)
    assert out, "vanilla pool came out empty - the eligibility rules stopped matching"
    return {k: dict(v) for k, v in out.items()}


# THE UPGRADE ROLL
# Per cent. Rolled once per SLOT, so one commission can show an upgrade in one button
# and its own rung in the other six.
#
# UP_ONE is the one to watch. The failure it must avoid is the cheap rite becoming the
# efficient way to buy the dear item, and the thresholds for that are high: Slag-Forges
# (100 Armaments, 2 turns) only beats Black Anvils (200, 3) as a source of Uncommons
# above 50%% on Armaments and 67%% on turns. What 30%% DOES cost is the tier above it -
# clearing the Common rung takes ~125 orders and hands over ~37 of the 86 Uncommons on
# the way, cutting the Black Anvils' job nearly in half. 10-15%% gives the same surprise
# for a fifth of that dilution; the number is here, on one line, to be changed.
#
# UP_UNIQUE is FLAT across all four rites on purpose. Scale it with the rung and the
# Daemonsmiths reach ~0.9 Uniques per rung cleared, which is a route - and the vault
# stops being the only place a Unique is chosen. At a flat 0.1%% a whole 344-commission
# playthrough expects 0.34 of them: most campaigns see none.
UP_ONE_PCT = 30.0
UP_TWO_PCT = 1.0
UP_UNIQUE_PCT = 0.1
# ...as thresholds out of 1000, because cm:random_number deals in integers and 0.1%%
# does not survive a /100 roll.
T_UNIQUE = round(UP_UNIQUE_PCT * 10)
T_TWO = T_UNIQUE + round(UP_TWO_PCT * 10)
T_ONE = T_TWO + round(UP_ONE_PCT * 10)
assert 0 < T_UNIQUE < T_TWO < T_ONE <= 1000, (T_UNIQUE, T_TWO, T_ONE)
assert (T_UNIQUE, T_TWO - T_UNIQUE, T_ONE - T_TWO) == (
    round(UP_UNIQUE_PCT * 10), round(UP_TWO_PCT * 10), round(UP_ONE_PCT * 10)), (
    "the /1000 thresholds no longer match the stated percentages")


def rows_for(rungs):
    """{slot: [ancillary keys]} for these rarity rungs, in build() order."""
    out = {}
    for r in gen.build():
        if r["rung"] in rungs:
            out.setdefault(r["slot"], []).append(r["akey"])
    return out


def write(path, cols, metaline, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    body = "\n".join("\t".join(str(c) for c in r) for r in rows)
    io.open(path, "w", encoding="utf-8", newline="\n").write(
        "\t".join(cols) + "\n" + metaline + "\n" + (body + "\n" if body else ""))
    return len(rows)


# (table, version, columns) in import order
TABLES = [
    ("resource_costs_tables", 0, [
        "id", "treasury_cost", "expenditure_type", "income_type",
        "expenditure_type_when_regular", "income_type_when_regular"]),
    ("resource_cost_pooled_resource_junctions_tables", 1, [
        "amount", "pooled_resource_factor", "resource_cost", "context",
        "ui_resource_transaction_pooled_resource"]),
    ("dilemmas_tables", 3, [
        "generate", "key", "localised_description", "localised_title", "ui_image",
        "prioritized", "event_category", "sound_popup_override", "sound_click_override",
        "override_icon", "is_large_dilemma"]),
    ("cdir_events_dilemma_choice_details_tables", 4, [
        "choice_key", "dilemma_key", "audio_event_hover", "audio_choice_vo"]),
    ("rituals_tables", 4, [
        "key", "cast_time", "completion_payload", "cooldown_time", "category",
        "slave_cost", "global_cooldown_time", "start_payload", "icon",
        "failure_cooldown_time", "required_resources", "expended_resources", "target",
        "target_expended_resources", "target_required_resources", "target_cooldown",
        "target_category_cooldown", "effects_while_performing", "custom_cost_id",
        "on_trigger_vo_event", "flags", "self_payload",
        "percentage_cost_increase_per_use", "sort_order", "influence_cost",
        "max_times_cost_can_increase"]),
    ("campaign_group_rituals_tables", 1, [
        "campaign_group", "ritual", "unlock_mission", "unlock_turn", "initially_unlocked"]),
    ("campaign_payload_ui_details_tables", 2, ["component", "icon", "state", "sort_order"]),
    ("campaign_groups_tables", 0, ["id"]),
    ("campaign_group_members_tables", 1, ["group", "id", "priority"]),
    ("campaign_group_member_criteria_values_tables", 0, ["member", "value"]),
    ("event_feed_message_events_tables", 1,
     ["event", "flavour_text", "group", "image", "secondary_detail", "target", "layout",
      "layout_data", "sound_event", "context_located", "override_icon", "instant_open",
      "ignore_instant_open_filters"]),
    # The commission cooldown, shortened from the tech tree. See COOLDOWN_EFFECT.
    ("effects_tables", 0,
     ["effect", "icon", "priority", "icon_negative", "category", "is_positive_value_good"]),
    ("effect_bonus_value_ritual_junctions_tables", 0,
     ["bonus_value_id", "effect", "ritual"]),
    ("technology_effects_junction_tables", 0,
     ["technology", "effect", "effect_scope", "value"]),
]


def main():
    data = {t: [] for t, _, _ in TABLES}
    loc = []
    pools = []
    vanilla = vanilla_pool()

    for order, tier in enumerate(TIERS):
        sfx, title, rungs = tier.sfx, tier.title, tier.rungs
        cost_amt, turns = tier.cost, tier.turns
        refund = cost_amt // 2
        body = dilemma_body(tier)
        rk = "derpy_chd_commission_" + sfx        # ritual == payload == dilemma key
        cost = rk + "_cost"

        data["resource_costs_tables"].append(
            [cost, 0, "RITUAL", "RITUAL", "ARMY_UPKEEP", "BACKGROUND_INCOME"])
        data["resource_cost_pooled_resource_junctions_tables"].append(
            [-cost_amt, COST_FACTOR, cost, "absolute", "default"])
        # Two junction rows against the one resource_costs row: Armaments and Raw Materials.
        data["resource_cost_pooled_resource_junctions_tables"].append(
            [-RAW_COST[sfx], RAW_FACTOR, cost, "absolute", "default"])

        # generate MUST stay false or the campaign director rolls the dilemma unprompted.
        data["dilemmas_tables"].append([
            "false", rk, body, title, COMMISSION_PIC, "false", "Event",
            "UI_CAM_EVENT_Dilemma", "", "", "false"])
        loc.append(["dilemmas_localised_title_" + rk, title, "false"])
        loc.append(["dilemmas_localised_description_" + rk, body, "false"])

        for choice, slot, label, blurb in SLOTS:
            data["cdir_events_dilemma_choice_details_tables"].append([choice, rk, "", ""])
            # No payload rows here: every choice's payload is built at runtime so it can
            # name the item. See the comment block at the top.
            # No separator between dilemma key and choice key - that is CA's own shape,
            # read out of local_en.pack (cdir_events_dilemma_choice_details__.loc).
            loc.append(["cdir_events_dilemma_choice_details_localised_choice_label_"
                        + rk + choice, label, "false"])
            loc.append(["cdir_events_dilemma_choice_details_localised_choice_title_"
                        + rk + choice, blurb, "false"])

        # No payload row here either - the refund is built at runtime so the panel can
        # draw the "+N Armaments" entry under the button, same as the item cards.
        data["cdir_events_dilemma_choice_details_tables"].append([REFUND_CHOICE, rk, "", ""])
        loc.append(["cdir_events_dilemma_choice_details_localised_choice_label_"
                    + rk + REFUND_CHOICE, REFUND_LABEL, "false"])
        loc.append(["cdir_events_dilemma_choice_details_localised_choice_title_"
                    + rk + REFUND_CHOICE, REFUND_BLURB, "false"])

        # expended_resources is where a ritual's price lives - the Tower of Zharr seats
        # pay their conclave influence through exactly this column.
        # slave_cost is 0: it drives CA's generic slaves pool, which is not a Chaos Dwarf
        # resource. The price is the two pooled-resource junctions above. sort_order is
        # still written, but the panel ignores it - see the RAW_COST block.
        data["rituals_tables"].append([
            # cast_time is the delivery wait (CAST_TURNS), cooldown_time the reorder
            # wait (Tier.turns). Both are per-tier and the cast is the shorter of the two -
            # see CAST_TURNS for why they must not be equal.
            rk, CAST_TURNS[tier.sfx], EMPTY_PAYLOAD, turns, "STANDARD_RITUAL", 0, 0, "",
            tier.icon if "\\" in tier.icon else ICON_DIR + "\\" + tier.icon + ".png", 0,
            "", cost, "", "", "", 0, 0, "", "", "", "default", "", 0.0, order, 0,
            2147483647])
        # A ritual absent from campaign_group_rituals is present-but-disabled forever
        # (TOWER_OF_ZHARR_CUSTOM_SEATS.md 2). These are the acquisition route, so they
        # are open from turn one.
        data["campaign_group_rituals_tables"].append([GROUP, rk, "", 0, "true"])
        # One junction row PER RITE - cooldown_mod binds an effect to a single ritual, so
        # four rites need four rows off the one effect. CA's skull throne effect carries
        # ten of them.
        data["effect_bonus_value_ritual_junctions_tables"].append(
            ["cooldown_mod", COOLDOWN_EFFECT, rk])
        data["effect_bonus_value_ritual_junctions_tables"].append(
            ["percentage_cost_mod", COST_EFFECT, rk])

        loc.append(["rituals_display_name_" + rk, title, "false"])
        loc.append(["rituals_description_" + rk,
                    tier.rite_text, "false"])

        by_slot = rows_for(rungs)
        # Vanilla pieces of this rite's own rung, on top of the house ones. Merged here
        # rather than in rows_for() so the reachability asserts below can still tell the
        # 344 apart from the 117 and prove neither set lost anything.
        for slot, keys in vanilla.get(rungs[0], {}).items():
            by_slot.setdefault(slot, []).extend(keys)
        missing = [sl for _, sl, _, _ in SLOTS if not by_slot.get(sl)]
        assert not missing, (rk, "no items for slot(s) %s" % missing)
        pools.append((rk, by_slot, refund))

    # THE COOLDOWN EFFECT, ONCE. is_positive_value_good false: the value is negative and
    # a shorter cooldown is the good outcome, which is how all 95 vanilla cooldown_mod
    # effects are set.
    data["effects_tables"].append(
        [COOLDOWN_EFFECT, COOLDOWN_ICON, 1, COOLDOWN_ICON, "campaign", "false"])
    loc.append(["effects_description_" + COOLDOWN_EFFECT, COOLDOWN_TEXT, "false"])
    for tech, value in COOLDOWN_TECHS:
        data["technology_effects_junction_tables"].append(
            [tech, COOLDOWN_EFFECT, "faction_to_faction_own_unseen", value])

    # AND THE COST EFFECT, ONCE. Same shape, same is_positive_value_good reasoning: the
    # value is a negative percentage and cheaper is the good outcome.
    data["effects_tables"].append(
        [COST_EFFECT, COST_ICON, 1, COST_ICON, "campaign", "false"])
    loc.append(["effects_description_" + COST_EFFECT, COST_TEXT, "false"])
    for tech, value in COST_TECHS:
        data["technology_effects_junction_tables"].append(
            [tech, COST_EFFECT, "faction_to_faction_own_unseen", value])

    # The two event-feed records show_message_event's index resolves against. group == id
    # on the member row is vanilla's own shape for every one of these.
    for key, index, image, icon, sound in BINDING_FEED:
        data["campaign_groups_tables"].append([key])
        data["campaign_group_members_tables"].append([key, key, 0])
        data["campaign_group_member_criteria_values_tables"].append([key, index])
        data["event_feed_message_events_tables"].append([
            "scripted_persistent_event", "wh_event_feed_string_all_null", key, image,
            "wh_event_feed_string_scripted_event_secondary_detail",
            "event_feed_target_faction", "standard", "event_feed_none", sound,
            "event_feed_none", icon, "true", "false"])

    data["campaign_payload_ui_details_tables"].append(
        [EXHAUSTED, EXHAUSTED_ICON, "negative", 0])
    loc.append(["campaign_payload_ui_details_description_" + EXHAUSTED,
                EXHAUSTED_TEXT, "false"])

    # Flow B. One dilemma record, three choice rows, one payload-text record. Every payload
    # is built at runtime - the win has to name an item rolled per faction, and the gamble
    # branch has to stay UNPREVIEWED, which is the one thing only random_subpayload does.
    data["dilemmas_tables"].append([
        "false", BINDING, BINDING_BODY, BINDING_TITLE, BINDING_PIC, "false", "Event",
        "UI_CAM_EVENT_Dilemma", "", "", "false"])
    loc.append(["dilemmas_localised_title_" + BINDING, BINDING_TITLE, "false"])
    loc.append(["dilemmas_localised_description_" + BINDING, BINDING_BODY, "false"])
    for choice, label, blurb in BINDING_CHOICES:
        data["cdir_events_dilemma_choice_details_tables"].append([choice, BINDING, "", ""])
        loc.append(["cdir_events_dilemma_choice_details_localised_choice_label_"
                    + BINDING + choice, label, "false"])
        loc.append(["cdir_events_dilemma_choice_details_localised_choice_title_"
                    + BINDING + choice, blurb, "false"])
    # Flow D. ONE DILEMMA RECORD PER HOUSE - see the comment block on VAULT. Seven choice
    # rows each, the same seven slots flow A uses, so the panel lays out identically. No
    # eighth button: there is nothing to refund.
    for vk, hname in vault_keys().values():
        title = VAULT_TITLE % hname
        # The name sits mid-clause, so it needs no capital and no verb agreeing with it -
        # eight of the fourteen are plural ("the Fists of Hashut", "Snakebeard's Artificers").
        body = VAULT_BODY % hname
        data["dilemmas_tables"].append([
            "false", vk, body, title, VAULT_PIC, "false", "Event",
            "UI_CAM_EVENT_Dilemma", "", "", "false"])
        loc.append(["dilemmas_localised_title_" + vk, title, "false"])
        loc.append(["dilemmas_localised_description_" + vk, body, "false"])
        for choice, _slot, label, blurb in VAULT_CHOICES:
            data["cdir_events_dilemma_choice_details_tables"].append([choice, vk, "", ""])
            loc.append(["cdir_events_dilemma_choice_details_localised_choice_label_"
                        + vk + choice, label, "false"])
            loc.append(["cdir_events_dilemma_choice_details_localised_choice_title_"
                        + vk + choice, blurb, "false"])
    # Flow C. One dilemma record, three choice rows. Payloads built at runtime: the item is
    # rolled per battle, so only the script can name it.
    data["dilemmas_tables"].append([
        "false", SPOILS, SPOILS_BODY, SPOILS_TITLE, SPOILS_PIC, "false", "Event",
        "UI_CAM_EVENT_Dilemma", "", "", "false"])
    loc.append(["dilemmas_localised_title_" + SPOILS, SPOILS_TITLE, "false"])
    loc.append(["dilemmas_localised_description_" + SPOILS, SPOILS_BODY, "false"])
    for choice, label, blurb in SPOILS_CHOICES:
        data["cdir_events_dilemma_choice_details_tables"].append([choice, SPOILS, "", ""])
        loc.append(["cdir_events_dilemma_choice_details_localised_choice_label_"
                    + SPOILS + choice, label, "false"])
        loc.append(["cdir_events_dilemma_choice_details_localised_choice_title_"
                    + SPOILS + choice, blurb, "false"])

    data["campaign_payload_ui_details_tables"].append(
        [BINDING_KEPT, BINDING_KEPT_ICON, "default", 0])
    loc.append(["campaign_payload_ui_details_description_" + BINDING_KEPT,
                BINDING_KEPT_TEXT, "false"])
    for ck, _lead, _win, _odds in BINDING_ARMS:
        data["campaign_payload_ui_details_tables"].append(
            [BINDING_ARM_PAY[ck], BINDING_RISK_ICON, "default", 0])
        loc.append(["campaign_payload_ui_details_description_" + BINDING_ARM_PAY[ck],
                    BINDING_ARM_TEXT[ck], "false"])
    data["campaign_payload_ui_details_tables"].append(
        [BINDING_MELT, BINDING_MELT_ICON, "default", 0])
    loc.append(["campaign_payload_ui_details_description_" + BINDING_MELT,
                BINDING_MELT_TEXT, "false"])
    for _, key, title, primary, secondary, _good in BINDING_OUTCOMES:
        # One line of large type, as CA's own primaries are; the sentences go in secondary.
        assert len(primary) <= 36 and not primary.endswith("."), "subtitle: " + key
        assert secondary, "a blank secondary draws an empty plate: " + key
        loc.append([key + "_title", title, "false"])
        loc.append([key + "_primary", primary, "false"])
        loc.append([key + "_secondary", secondary, "false"])

    # The whole point of flow A is that every non-Unique item can be reached: each of the
    # 344 must land in exactly one tier's pool, under its own slot. A slot dropped from
    # SLOTS or a rung dropped from TIERS silently strands items otherwise.
    reachable = [k for _, b, _ in pools for s in b for k in b[s]]
    expected = [r["akey"] for r in gen.build() if r["rarity"] != "Unique"]
    vanilla_keys = {k for by in vanilla.values() for ks in by.values() for k in ks}
    assert len(reachable) == len(set(reachable)), "an item is in two commission pools"
    assert set(expected) <= set(reachable), (
        "unreachable: %s" % sorted(set(expected) - set(reachable))[:5])
    # Exactly the house 344 plus the vanilla 117 and nothing else - so a slot dropped
    # from SLOTS, a rung dropped from TIERS, or an eligibility rule that quietly stops
    # matching all still fail here rather than shipping a thinner pool in silence.
    assert set(reachable) - set(expected) == vanilla_keys, (
        "vanilla mismatch: %s"
        % sorted(set(reachable) - set(expected) ^ vanilla_keys)[:5])

    written = []
    for table, ver, cols in TABLES:
        n = write(os.path.join(OUT, "%s__%s.tsv" % (table, FRAG)), cols,
                  "#%s;%d;db/%s/%s" % (table, ver, table, FRAG), data[table])
        written.append(("%s/%s" % (table, FRAG), n))
    n = write(os.path.join(OUT, "loc__%s.tsv" % FRAG), ["key", "text", "tooltip"],
              "#Loc;1;text/db/%s.loc" % FRAG, loc)
    written.append(("text/db/%s.loc" % FRAG, n))

    write_lua(pools)
    written.append((os.path.relpath(LUA, ROOT),
                    sum(len(v) for _, b, _ in pools for v in b.values())))

    print(OUT)
    for name, count in written:
        print("  %5d  %s" % (count, name))


LUA_HEAD = '''-- GENERATED by tools/gen_commission_dilemmas.py - do not edit by hand.
--
-- Flow A, the roll half. The rite, its price, the dilemma record and its seven button
-- labels are DB; this file rolls the seven items and builds the dilemma that offers them.
--
-- grep the script log for: derpy_commission
--
-- WHY THE ROLL IS HERE AND NOT ON DilemmaChoiceMadeEvent.
-- The dilemma panel draws an ancillary CARD under a choice button - name, rarity frame
-- and the full item tooltip - whenever that choice's payload is an ancillary gain
-- (ui/campaign ui/dilemma.twui.xml, template_payload_ancillary). It can only do that if
-- the item is already decided when the panel opens. So the rite completes, seven items
-- are rolled - one per slot - and each is attached to its choice before the dilemma is
-- launched. The player sees exactly what each button hands over.
--
-- CA does the same thing in
-- script/campaign/main_warhammer/minor_cults/mc_peg_street_pawnshop.lua.
--
-- The payload also DOES the granting, so there is no add_ancillary_to_faction here.
--
-- The eighth choice grants no item: it hands back half the rite's Armaments through
-- faction_pooled_resource_transaction, and the panel draws that as a "+N" entry
-- under the button the same way it draws the item cards.

local POOLS = {
'''

LUA_TAIL = '''}

-- ordered { choice_key, slot }. FIRST..NINTH are fixed engine rows in
-- cdir_events_dilemma_choices; only their labels are ours.
local SLOTS = {
%(slots)s}

-- ritual key -> Armaments handed back by the eighth choice (half the rite's price).
local REFUNDS = {
%(refunds)s}

-- THE UPGRADE ROLL. A rite can produce a piece above the rung you paid for. Rolled once
-- per SLOT before the item is drawn, so one commission can show an upgrade in one button
-- and its own rung in the other six.
--
-- Because the item is drawn BEFORE the dilemma launches - which is the whole reason the
-- cards preview at all - an upgrade is VISIBLE on the button, named and iconned. It is a
-- surprise, never a hidden roll, and needs no reveal built for it.
--
-- Thresholds are out of 1000: cm:random_number deals in integers and 0.1%% does not
-- survive a /100 roll. r <= UP_UNIQUE is the Unique band, then UP_TWO, then UP_ONE.
local UP_UNIQUE = %(up_unique)d
local UP_TWO = %(up_two)d
local UP_ONE = %(up_one)d
local TOP_RUNG = 3          -- rung 4 is Unique; only UP_UNIQUE reaches it

-- rite <-> the rarity rung it is priced for.
local RITE_RUNG = {
%(rite_rung)s}
local RUNG_RITE = {
%(rung_rite)s}

-- Rung 4 by slot. Flow D's vault holds the same 86 keyed by HOUSE, because a seat claim
-- knows whose vault opened; the upgrade roll knows only a slot.
local UNIQUES = {
%(uniques)s}

-- FLOW C. Attributed faction -> that house's non-Unique pieces. The same 344 keys as POOLS
-- regrouped by house instead of by rarity rung, because a battle knows who it beat and not
-- what rung the loot should be. Uniques are absent by construction, so the 86 seat-only
-- pieces can never be looted.
local SPOILS_POOL = {
%(spoils_pool)s}

-- ritual key -> { Armaments, Raw Materials }, the two resource_cost_pooled_resource_junctions
-- rows this same generator writes. Baked rather than read from the CCO system: the card's
-- price widget is created at runtime and so inherits no context, SetContextObject needs a
-- context id, and a CcoCampaignRitual id cannot be constructed - a scan of all 660 installed
-- packs finds not one mod that builds one, so there is no attested form to copy. These
-- numbers are DB constants; nothing changes them at runtime.
local PRICE = {
%(prices)s}

-- The tech list COST_TECHS writes, so the panel can show the DISCOUNTED price. The engine
-- takes percentage_cost_mod off the real cost and the baked PRICE above does not know it,
-- so a fully teched card would read 100 while the treasury lost 70 - the same lie the
-- cooldown had. Fixed differently, because a ritual has no live cost CCO we can index:
-- CA's own slot binds PooledResourceTransactionList.FirstContext and shows ONE of our two.
-- Recomputed from researched technologies instead, off the same generator constant that
-- writes the technology_effects_junction rows, so the two cannot drift.
local COST_TECHS = {
%(cost_techs)s}

local function cost_mult(faction)
\tlocal pct = 0
\tfor _, t in ipairs(COST_TECHS) do
\t\tif faction:has_technology(t[1]) then
\t\t\tpct = pct + t[2]
\t\tend
\tend
\treturn 1 + pct / 100
end

-- ritual key -> the tier's wait in turns, the same rituals_tables.cooldown_time this
-- generator writes.
local WAIT = {
%(casts)s}

-- ritual key -> rituals_tables.cast_time, the DELIVERY wait. Nothing in the game can
-- shorten it, so unlike WAIT this one is safe to bake.
local CAST = {
%(cast_turns)s}

-- The tech list COOLDOWN_TECHS writes, for the same reason COST_TECHS exists above.
-- MEASURED 2026-08-30, with every industry technology researched: the card still drew the
-- base 2/3/4/5, so CooldownUponActivation is the DB number and does NOT carry the
-- technology reduction - the comment that used to sit here asserted the opposite and was
-- an assumption, never a measurement. Recomputed off the same generator constant that
-- writes the technology_effects_junction rows. wait_turns() still prefers a live read that
-- is LOWER than base, so if the property ever does go live the card follows it instead of
-- subtracting the reduction twice.
local COOLDOWN_TECHS = {
%(cooldown_techs)s}

-- Refreshed once per panel pass, not per card.
local cooldown_cut = 0

local function refresh_cooldown_cut(faction)
\tcooldown_cut = 0
\tfor _, t in ipairs(COOLDOWN_TECHS) do
\t\tif faction:has_technology(t[1]) then
\t\t\tcooldown_cut = cooldown_cut + t[2]
\t\tend
\tend
end

local REFUND_CHOICE = "%(refund_choice)s"
local ARM_RESOURCE = "%(arm_resource)s"
local RAW_RESOURCE = "%(raw_resource)s"
-- A pooled_resource_factors key, NOT a pooled_resource_factor_junctions unique_id, and it
-- must be one whose junction allows a positive amount - the rite's own hellforge factor is
-- min -2^31 / max 0 and would clamp the refund to nothing.
local ARM_FACTOR = "%(arm_factor)s"

local EXHAUSTED = "%(exhausted)s"

-- THE QUEUE.
-- Rites run concurrently (CanPerformRitual and IsActive are per-ritual, STANDARD_RITUAL has
-- no category group), so two started a turn apart can complete on the same turn. Launching a
-- second builder dilemma while the first is still on screen loses it - and with it the
-- Armaments that rite was paid. So completions go into a per-faction queue and are offered
-- one at a time, drained on DilemmaChoiceMadeEvent. CA chains dilemmas the same way in
-- script/campaign/main_warhammer/minor_cults/mc_peg_street_pawnshop.lua.
--
-- Keyed by faction NAME, not by the local player: cm:set_saved_value is part of the
-- synchronised game state, so anything derived from cm:get_local_faction_name() desyncs.
local QUEUE_SAVE = "derpy_commission_queue"
local QUEUE = {}       -- faction name -> { ritual_key, ... }; [1] is the one on screen

-- faction name -> { turn = when its queue head last went up, again = re-offered once }.
-- A dilemma is assumed to block End Turn, so a head from an earlier turn was lost, not pending.
local LAUNCH_SAVE = "derpy_commission_launched"
local LAUNCHED = {}

local function note_launch(faction, again)
\tLAUNCHED[faction:name()] = { turn = cm:model():turn_number(), again = again }
\tcm:set_saved_value(LAUNCH_SAVE, LAUNCHED)
end

local function log(msg)
\tout("XXX derpy_commission "..tostring(msg).." XXX")
end

-- WHO GETS THE COMMISSIONS.
-- The rites hang off campaign_group wh3_dlc23_feature_chaos_dwarfs, which
-- campaign_group_member_criteria_cultures binds to culture wh3_dlc23_chd_chaos_dwarfs
-- (ACTOR). So "is this faction that culture" IS "is this faction in the group that holds
-- the rites" - no runtime probe, no list of faction keys, and any Chaos Dwarf faction
-- another mod adds is covered for free.
--
-- What stood here before was ritual_status(RITES[1]):is_null_interface(), and it let EVERY
-- faction in the game through: a ritual a faction has no access to still hands back a REAL
-- status object - "not yours" is the `disabled` bit INSIDE it, not a null interface. Every
-- race's campaign-bar rites button came up renamed "Hell-Forge Commissions", and the
-- self-heal ran its lock pass over every faction in the campaign, every turn.
local CULTURE = "wh3_dlc23_chd_chaos_dwarfs"

local function has_commissions(faction)
\treturn faction
\t\tand not faction:is_null_interface()
\t\tand faction:culture() == CULTURE
end

-- faction:ancillary_exists(key) is "does this exist in the faction ANYWHERE" - pool or
-- equipped - which is exactly "already commissioned". No saved value needed.
local function unowned(faction, keys)
\tlocal free = {}
\tfor i = 1, #keys do
\t\tif not faction:ancillary_exists(keys[i]) then
\t\t\tfree[#free + 1] = keys[i]
\t\tend
\tend
\treturn free
end

-- ONE COMMISSION AT A TIME.
-- Observed 2026-08-26: four commissions performed on the same turn all raised
-- RitualStartedEvent, but only the LAST-started one ever completed and the faction held
-- zero active rituals two turns later. The engine keeps one ritual in flight per faction
-- and the rites panel gives no hint of it (CanPerformRitual and IsActive are per-ritual,
-- STANDARD_RITUAL has no category group), so a second click silently killed the first rite.
-- Lock the siblings while one runs, and the panel refuses the click instead of eating it.
local RITES = {}
for rk in pairs(POOLS) do
\tRITES[#RITES + 1] = rk
end
table.sort(RITES)          -- pairs() order is undefined; sorting keeps the logs comparable

-- cm:lock_ritual(faction, key) takes a faction INTERFACE and no duration;
-- cm:unlock_ritual(faction, key, duration) takes one, and 0 means indefinitely.
--
-- ALL FOUR, INCLUDING THE ONE THAT IS RUNNING. This used to spare the in-flight rite so its
-- card would not read as locked, which left its Place Commission button lit and clickable -
-- and a second click on a running commission is the exact input that silently kills it (see
-- the ONE COMMISSION AT A TIME note above). The card now says what is happening in its own
-- text instead, from reason_entry.
--
-- Locking a ritual that is already under way does NOT cancel it: CA's own eltharion
-- pre-claim idiom performs a ritual and re-locks it in the same callback, and the ritual
-- still completes.
local function set_locked(faction, locked)
\tfor i = 1, #RITES do
\t\tif locked then
\t\t\tcm:lock_ritual(faction, RITES[i])
\t\telse
\t\t\tcm:unlock_ritual(faction, RITES[i], 0)
\t\tend
\tend
end

local function commission_in_flight(faction)
\tlocal list = faction:rituals():active_rituals()
\tfor i = 0, list:num_items() - 1 do
\t\tlocal rk = list:item_at(i):ritual_key()
\t\tif POOLS[rk] then
\t\t\treturn rk
\t\tend
\tend
\treturn nil
end

-- Idempotent: lock everything but whatever is actually running, or unlock the lot if
-- nothing is. Safe to call from any of the three ritual events and from turn start.
local function resync_locks(faction)
\tlocal active = commission_in_flight(faction)
\tset_locked(faction, active ~= nil)
end

-- Roll the seven items and put the dilemma on screen. Called at queue-head time, not at
-- ritual completion, so a queued rite rolls against what the faction owns when its own
-- dilemma opens - the item just taken from the rite in front of it is already excluded.

-- FLOW B - THE BOTCHED BINDING.
-- After a slot choice on the top rite, the Daemonsmith offers to bind further. Keep the
-- piece, gamble it, or break it up.
--
-- WHY THE ROLL IS IN LUA AND THE OUTCOME IS NOT PREVIEWED.
-- Every other roll in this mod happens before the dilemma launches, because the panel draws
-- an item card under each choice and a player picking a slot must see what they are picking.
-- The gamble is the exact inverse: a previewed outcome is a spoiled bet.
--
-- This was built on random_subpayload, which CA documents on the payload builder as "add a
-- weighted set of subpayload which will be randomly selected from when the payload is
-- applied", parameters "lua table {{weight, CAMPAIGN_PAYLOAD_BUILDER_SCRIPT_INTERFACE}}".
-- IT DOES NOT WORK FROM SCRIPT. Measured 2026-08-27 against a live campaign: it returns
-- **false** for every argument shape tried - {{w, builder}} pairs, a single pair, named
-- weight/payload keys, weight-as-table-key, a flat list - and applies nothing. The control
-- is decisive: the identical faction_ancillary_gain call applied through cm:apply_payload
-- lands the item immediately; wrapped in a 100-weight random_subpayload it does nothing.
-- No error, no log line - the player presses the button and nothing happens.
--
-- So the roll is a plain cm:random_number in the drain, AFTER the choice event. Secrecy is
-- unaffected: the panel had nothing to draw for this button either way. What it costs is
-- that the outcome needs its own feedback, which is what BINDING_MSG is for.
local BINDING = "%(binding)s"                -- the gamble dilemma
local BINDING_RITE = "%(binding_rite)s"      -- the only rite that opens it
local BINDING_KEPT = "%(binding_kept)s"
local BINDING_RISK = "%(binding_risk)s"
local BINDING_GREAT = "%(binding_great)s"
local BINDING_MELT = "%(binding_melt)s"
-- Outcome -> the event-feed message key. KEPT is the fallback when the taken piece's slot
-- has nothing free at the rung an outcome needs; it is not rolled for.
local BINDING_MSG = {
%(binding_msg)s}
-- Outcome -> the event_feed_message_events index. NOT a free number and NOT 0: it is the
-- campaign_group_member_criteria_values value for one of our two feed records, and an
-- index with no record behind it makes show_message_event log the call and draw nothing.
local BINDING_IDX = {
%(binding_idx)s}
-- Choice button -> its outcome ladder, CUMULATIVE out of 100 and walked in order until
-- the roll fits. Two pushes, two ladders: SECOND is the safer bet, THIRD the greedy one.
-- Generated from BINDING_ARMS, which also generates the odds printed on the buttons, so
-- what the player is told and what is rolled cannot drift apart.
local BINDING_ARMS = {
%(binding_arms)s}
local BINDING_SAVE = "derpy_commission_binding"

-- faction name -> { the item just granted, the item a win would add }. Persisted: a
-- dilemma survives a save/reload (measured - a rite started in one session completed in
-- another), so the gamble it opens has to as well.
local PENDING = {}
-- faction name -> { choice_key -> item key }, filled by offer() for the top rite only, so
-- the drain can tell WHICH piece was taken and whether one was taken at all. Read once and
-- cleared; a refund press leaves no entry and so opens no gamble.
local OFFERED_BY_CHOICE = {}

local function save_binding()
\tcm:set_saved_value(BINDING_SAVE, PENDING)
end

-- A second piece off the same shelf: any slot of the top rite's pools the faction does not
-- already own, minus the one just granted. Excluded explicitly rather than trusting
-- ancillary_exists - the flow A payload may not have applied yet when this runs.
local function pick_second(faction, exclude)
\tlocal pool = POOLS[BINDING_RITE] or {}
\tlocal free = {}
\tfor i = 1, #SLOTS do
\t\tlocal avail = unowned(faction, pool[SLOTS[i][2]] or {})
\t\tfor j = 1, #avail do
\t\t\tif avail[j] ~= exclude then
\t\t\t\tfree[#free + 1] = avail[j]
\t\t\tend
\t\tend
\tend
\tif #free == 0 then
\t\treturn nil
\tend
\treturn free[cm:random_number(#free)]
end

-- Which slot a commission choice button belongs to. The gamble replaces the taken piece
-- with one of the SAME kind, so an upgrade reads as that piece bettered rather than as an
-- unrelated item arriving.
local function slot_of_choice(ck)
\tfor i = 1, #SLOTS do
\t\tif SLOTS[i][1] == ck then
\t\t\treturn SLOTS[i][2]
\t\tend
\tend
end

-- One free item of `slot` out of a by-slot table, never `exclude`. nil when the faction
-- already owns every piece at that rung in that slot - the caller degrades rather than
-- granting nothing and calling it an outcome.
local function pick_slot(faction, by_slot, slot, exclude)
\tlocal free = unowned(faction, (by_slot or {})[slot] or {})
\tlocal out = {}
\tfor i = 1, #free do
\t\tif free[i] ~= exclude then
\t\t\tout[#out + 1] = free[i]
\t\tend
\tend
\tif #out == 0 then
\t\treturn nil
\tend
\treturn out[cm:random_number(#out)]
end

local function offer_binding(faction)
\tlocal p = PENDING[faction:name()]
\tif not p then
\t\treturn
\tend
\tlocal dilemma_builder = cm:create_dilemma_builder(BINDING)
\tlocal payload_builder = cm:create_payload()

\t-- Keep it. The item is already granted by the commission's own payload, so this button
\t-- gives nothing; it still needs A payload or the panel has no entry to draw under it.
\tpayload_builder:text_display(BINDING_KEPT)
\tdilemma_builder:add_choice_payload("FIRST", payload_builder)
\tpayload_builder:clear()

\t-- The two pushes. A text display, not a payload: the roll is in the drain because
\t-- random_subpayload is inert from script (see the header). Each button still needs
\t-- AN entry or the panel draws a blank under it.
\tpayload_builder:text_display(BINDING_RISK)
\tdilemma_builder:add_choice_payload("SECOND", payload_builder)
\tpayload_builder:clear()

\tpayload_builder:text_display(BINDING_GREAT)
\tdilemma_builder:add_choice_payload("THIRD", payload_builder)
\tpayload_builder:clear()

\t-- Break it up. The Armaments are a payload so they preview; taking the item back is a
\t-- cm: call in the drain, because the payload builder's ancillary_loss is CHARACTER-only
\t-- and these pieces live in the faction pool.
\tpayload_builder:text_display(BINDING_MELT)
\tpayload_builder:faction_pooled_resource_transaction(
\t\tARM_RESOURCE, ARM_FACTOR, math.floor(REFUNDS[BINDING_RITE] / 2), false)
\tdilemma_builder:add_choice_payload("FOURTH", payload_builder)
\tpayload_builder:clear()

\tlog(faction:name().." offers the binding on "..tostring(p[1])
\t\t.." - a win adds "..tostring(p[2]))
\tcm:launch_custom_dilemma_from_builder(dilemma_builder, faction)
end

-- Which rung this slot actually draws from. offer() drops back to `base` if the upgraded
-- rung has nothing left in that slot, so a lucky roll can never produce an empty button -
-- the good outcome must never read worse than the ordinary one.
local function roll_rung(base)
\tlocal r = cm:random_number(1000)
\tif r <= UP_UNIQUE then
\t\treturn 4
\telseif r <= UP_TWO then
\t\treturn math.min(base + 2, TOP_RUNG)
\telseif r <= UP_ONE then
\t\treturn math.min(base + 1, TOP_RUNG)
\tend
\treturn base
end

local function offer(faction, rk)
\tnote_launch(faction, false)
\tif rk == BINDING then
\t\treturn offer_binding(faction)
\tend
\tlocal pool = POOLS[rk]
\t-- ritual key == dilemma key, so the record already carries the eight buttons.
\tlocal dilemma_builder = cm:create_dilemma_builder(rk)
\tlocal payload_builder = cm:create_payload()
\tlocal offered = 0

\tfor i = 1, #SLOTS do
\t\tlocal choice, slot = SLOTS[i][1], SLOTS[i][2]
\t\tlocal base = RITE_RUNG[rk] or 0
\t\tlocal rung = roll_rung(base)
\t\tlocal from = (rung == 4) and UNIQUES or (POOLS[RUNG_RITE[rung]] or {})
\t\tlocal free = unowned(faction, from[slot] or {})
\t\tif #free == 0 and rung ~= base then
\t\t\t-- nothing left at the upgraded rung in this slot: fall back rather
\t\t\t-- than draw a blank, or the lucky roll reads as the exhausted one.
\t\t\trung = base
\t\t\tfree = unowned(faction, pool[slot] or {})
\t\tend
\t\tif #free > 0 then
\t\t\t-- cm:random_number is the MP-safe RNG; min defaults to 1.
\t\t\tlocal key = free[cm:random_number(#free)]
\t\t\tpayload_builder:faction_ancillary_gain(faction, key)
\t\t\toffered = offered + 1
\t\t\tif rk == BINDING_RITE then
\t\t\t\t-- flow B has to know WHICH piece was taken
\t\t\t\tlocal by = OFFERED_BY_CHOICE[faction:name()] or {}
\t\t\t\tby[choice] = key
\t\t\t\tOFFERED_BY_CHOICE[faction:name()] = by
\t\t\tend
\t\t\tlog(faction:name().." offers "..key.." ("..slot
\t\t\t\t..(rung ~= base and (" UPGRADE rung "..rung) or "")..")")
\t\telse
\t\t\t-- No fallback to another slot: the card the player is looking at must be
\t\t\t-- the item they get, so an exhausted slot has to say so instead of lying.
\t\t\tpayload_builder:text_display(EXHAUSTED)
\t\tend
\t\t-- add_choice_payload copies, so one builder is reused - CA's own idiom.
\t\tdilemma_builder:add_choice_payload(choice, payload_builder)
\t\tpayload_builder:clear()
\tend

\t-- The eighth button: no item, half the Armaments back.
\tpayload_builder:faction_pooled_resource_transaction(
\t\tARM_RESOURCE, ARM_FACTOR, REFUNDS[rk], false)
\tdilemma_builder:add_choice_payload(REFUND_CHOICE, payload_builder)
\tpayload_builder:clear()

\tif offered == 0 then
\t\tlog(faction:name().." owns every item at this tier already - "..rk)
\tend
\tcm:launch_custom_dilemma_from_builder(dilemma_builder, faction)
end

local function save_queue()
\tcm:set_saved_value(QUEUE_SAVE, QUEUE)
end

local function push(faction, rk)
\tlocal fname = faction:name()
\tlocal q = QUEUE[fname]
\tif not q then
\t\tq = {}
\t\tQUEUE[fname] = q
\tend
\tq[#q + 1] = rk
\tsave_queue()
\tif #q == 1 then
\t\toffer(faction, rk)
\telse
\t\tlog(fname.." queued "..rk.." behind "..tostring(q[1]).." ("..#q.." waiting)")
\tend
end

cm:add_first_tick_callback(
\tfunction()
\t\tQUEUE = cm:get_saved_value(QUEUE_SAVE) or {}
\t\tLAUNCHED = cm:get_saved_value(LAUNCH_SAVE) or {}
\t\tPENDING = cm:get_saved_value(BINDING_SAVE) or {}
\tend
)

-- Diagnostic only. The rites panel draws no cast countdown of its own (all 50 vanilla
-- STANDARD_RITUAL rows are cast_time 0, so CA never needed one), which is what the
-- turns-remaining banner below is for; this line makes "did all four rites actually
-- start?" answerable from the script log.
core:add_listener(
\t"derpy_commission_started",
\t"RitualStartedEvent",
\tfunction(context)
\t\treturn POOLS[context:ritual():ritual_key()] ~= nil
\tend,
\tfunction(context)
\t\tlocal rk = context:ritual():ritual_key()
\t\tlocal cast = context:ritual():cast_time()
\t\tlocal faction = context:performing_faction()
\t\tlog(faction:name().." started "..rk.." - "..tostring(cast)
\t\t\t.." turns, due turn "..tostring(cm:model():turn_number() + cast))
\t\t-- Not resync_locks: the new rite may not be in active_rituals() yet at the moment
\t\t-- this fires, and that would read as "nothing running" and unlock everything.
\t\tset_locked(faction, true)
\tend,
\ttrue
)

core:add_listener(
\t"derpy_commission_ritual",
\t"RitualCompletedEvent",
\tfunction(context)
\t\treturn POOLS[context:ritual():ritual_key()] ~= nil
\tend,
\tfunction(context)
\t\tlocal rk = context:ritual():ritual_key()
\t\tlocal faction = context:performing_faction()
\t\tif not faction or faction:is_null_interface() then
\t\t\tlog("ABORT "..tostring(rk).." - no performing faction")
\t\t\treturn
\t\tend
\t\tif context:succeeded() == false then
\t\t\tlog(faction:name().." completed "..rk.." but succeeded() is false")
\t\tend
\t\tresync_locks(faction)
\t\tpush(faction, rk)
\tend,
\ttrue
)

-- Self-heal. A lock left behind by a rite that died without firing an event would shut
-- the faction out of commissions for the rest of the campaign, and there is no way for a
-- player to clear one. has_commissions() is the gate, and it does two jobs: it skips every
-- non-CHD faction, and it covers the faction with NO ritual manager at all (rogue armies,
-- intervention factions), whose bare null interface carries ONLY is_null_interface - any
-- other call on it is "attempt to call method (a nil value)", one BIG FAT SCRIPT ERROR per
-- turn pass, which took the self-heal down with it. Observed 6 errors / 2004 dispatches.
-- Re-offer a head left from an earlier turn once, then drop it. A save from before LAUNCHED
-- has no entry and gets the same single repeat.
local function reoffer_stale_head(faction)
\tlocal fname = faction:name()
\tlocal q = QUEUE[fname]
\tlocal seen = LAUNCHED[fname]
\tif not q or not q[1] or (seen and seen.turn == cm:model():turn_number()) then
\t\treturn
\tend
\tif (q[1] == BINDING and not PENDING[fname]) or (seen and seen.again) then
\t\tlog(fname.." drops "..q[1].." - it was already offered twice or has nothing to offer")
\t\ttable.remove(q, 1)
\t\tsave_queue()
\t\tif q[1] then
\t\t\toffer(faction, q[1])
\t\tend
\t\treturn
\tend
\tlog(fname.." re-offers "..q[1].." - still queued from turn "
\t\t..tostring(seen and seen.turn).." (waiting: "..#q..")")
\toffer(faction, q[1])
\tnote_launch(faction, true)
end

core:add_listener(
\t"derpy_commission_unstick",
\t"FactionTurnStart",
\tfunction(context)
\t\treturn has_commissions(context:faction())
\tend,
\tfunction(context)
\t\tlocal faction = context:faction()
\t\tresync_locks(faction)
\t\tif faction:is_human() then
\t\t\treoffer_stale_head(faction)
\t\tend
\tend,
\ttrue
)

-- Instrumentation. Four commissions performed on turn 1 produced four RitualStartedEvents,
-- but only the LAST-started one ever completed and the faction had zero active rituals by
-- turn 4 - so three of them died somewhere with no trace. Without this listener there is no
-- way to tell a cancellation from a swallowed completion. STANDARD_RITUAL carries
-- refund_on_cancel = true, so a cancelled rite should hand its Armaments back; this is also
-- how to check whether it actually does.
core:add_listener(
\t"derpy_commission_cancelled",
\t"RitualCancelledEvent",
\tfunction(context)
\t\treturn POOLS[context:ritual():ritual_key()] ~= nil
\tend,
\tfunction(context)
\t\tlocal faction = context:performing_faction()
\t\tlocal who = (faction and not faction:is_null_interface()) and faction:name() or "?"
\t\tlog(who.." CANCELLED "..context:ritual():ritual_key().." on turn "
\t\t\t..tostring(cm:model():turn_number()))
\t\t-- resync, NOT a blanket unlock: if this cancel is the engine dropping rite A
\t\t-- because rite B was just started, B is still in flight and must stay unlocked
\t\t-- while the rest stay locked.
\t\tif faction and not faction:is_null_interface() then
\t\t\tresync_locks(faction)
\t\tend
\tend,
\ttrue
)

-- Drain. The head is always the dilemma on screen because that is the only one ever
-- launched, so a mismatch means the engine reordered something - log it and drop the head
-- anyway rather than let the queue wedge and swallow every later commission.
-- A dilemma lost outright is recovered at turn start by reoffer_stale_head above.
core:add_listener(
\t"derpy_commission_answered",
\t"DilemmaChoiceMadeEvent",
\tfunction(context)
\t\treturn POOLS[context:dilemma()] ~= nil
\t\t\tor context:dilemma() == BINDING
\tend,
\tfunction(context)
\t\tlocal dk = context:dilemma()
\t\tlocal faction = context:faction()
\t\tif not faction or faction:is_null_interface() then
\t\t\treturn
\t\tend
\t\tlocal q = QUEUE[faction:name()]
\t\tif not q or #q == 0 then
\t\t\treturn
\t\tend
\t\tif q[1] ~= dk then
\t\t\tlog("queue head is "..tostring(q[1]).." but "..dk.." was answered")
\t\tend
\t\ttable.remove(q, 1)
\t\tlocal fname = faction:name()

\t\tif dk == BINDING then
\t\t\t-- Both live buttons need the script now. SECOND rolls here because
\t\t\t-- random_subpayload is inert; THIRD removes here because the payload
\t\t\t-- builder's ancillary_loss is CHARACTER-only and these sit in the pool.
\t\t\tlocal p = PENDING[fname]
\t\t\tPENDING[fname] = nil
\t\t\tsave_binding()
\t\t\tlocal ck = context:choice_key()
\t\t\tlocal arm = BINDING_ARMS[ck]
\t\t\tif p and arm then
\t\t\t\t-- THE ROLL. cm:random_number(100) is the MP-safe RNG, 1..100 inclusive.
\t\t\t\t-- p = { taken, second, unique, uncommon }, all four chosen when the gamble
\t\t\t\t-- was queued so they survive a save/reload. Which ladder is walked is the
\t\t\t\t-- only difference between the two push buttons.
\t\t\t\tlocal r = cm:random_number(100)
\t\t\t\tlocal outcome = arm[#arm][1]
\t\t\t\tfor i = 1, #arm do
\t\t\t\t\tif r <= arm[i][2] then
\t\t\t\t\t\toutcome = arm[i][1]
\t\t\t\t\t\tbreak
\t\t\t\t\tend
\t\t\t\tend
\t\t\t\t-- A rung with nothing free in this slot cannot be delivered. Degrade to the
\t\t\t\t-- nearest outcome that CAN be, rather than rolling a result and then
\t\t\t\t-- silently doing nothing: the upgrade falls back to the second piece, and
\t\t\t\t-- a downgrade with no lesser piece to hand leaves what the player has.
\t\t\t\tif outcome == "UNIQUE" and not p[3] then
\t\t\t\t\toutcome = "DOUBLE"
\t\t\t\tend
\t\t\t\tif outcome == "DOWNGRADE" and not p[4] then
\t\t\t\t\toutcome = "KEPT"
\t\t\t\tend
\t\t\t\t
\t\t\t\t-- Every arm that replaces the piece takes it back FIRST. The payload
\t\t\t\t-- builder's ancillary_loss is CHARACTER-only, so a faction-pool item comes
\t\t\t\t-- back through cm:force_remove_ancillary_from_faction and nothing else.
\t\t\t\tlocal drop = (outcome == "UNIQUE" or outcome == "DOWNGRADE"
\t\t\t\t\t\t  or outcome == "RUIN")
\t\t\t\tlocal gain = (outcome == "UNIQUE" and p[3])
\t\t\t\t\t\tor (outcome == "DOUBLE" and p[2])
\t\t\t\t\t\tor (outcome == "DOWNGRADE" and p[4]) or nil
\t\t\t\tif drop then
\t\t\t\t\tcm:force_remove_ancillary_from_faction(faction, p[1])
\t\t\t\tend
\t\t\t\tif gain then
\t\t\t\t\t-- cm:apply_payload is the pairing proved working on 2026-08-27 - the
\t\t\t\t\t-- same builder call the dilemma uses, applied directly. Skipped
\t\t\t\t\t-- entirely on RUIN: an empty payload has nothing to apply.
\t\t\t\t\tlocal pay = cm:create_payload()
\t\t\t\t\tpay:faction_ancillary_gain(faction, gain)
\t\t\t\t\tcm:apply_payload(pay, faction)
\t\t\t\tend
\t\t\t\tlocal msg = BINDING_MSG[outcome]
\t\t\t\tcm:show_message_event(fname, msg.."_title", msg.."_primary",
\t\t\t\t\t-- true, not false: our records are scripted_persistent_event, and
\t\t\t\t\t-- the flag has to agree with the record or nothing draws.
\t\t\t\t\tmsg.."_secondary", true, BINDING_IDX[outcome])
\t\t\t\tlog(fname.." pushed the binding on "..tostring(p[1]).." - "..outcome
\t\t\t\t\t..(drop and " (lost the piece)" or "")
\t\t\t\t\t..(gain and ", gained "..tostring(gain) or ""))
\t\t\telseif p and ck == "FOURTH" then
\t\t\t\tcm:force_remove_ancillary_from_faction(faction, p[1])
\t\t\t\tlog(fname.." broke up "..tostring(p[1]).." for Armaments")
\t\t\tend
\t\telseif dk == BINDING_RITE then
\t\t\t-- Flow B opens here. No entry for this button means the refund was pressed
\t\t\t-- or the slot was exhausted - either way there is no piece to gamble.
\t\t\tlocal by = OFFERED_BY_CHOICE[fname]
\t\t\tOFFERED_BY_CHOICE[fname] = nil
\t\t\tlocal taken = by and by[context:choice_key()]
\t\t\tif taken then
\t\t\t\tlocal second = pick_second(faction, taken)
\t\t\t\tif second then
\t\t\t\t\t-- Same slot as the taken piece, so an upgrade or a spoil reads as THAT
\t\t\t\t\t-- piece changed rather than an unrelated item turning up.
\t\t\t\t\tlocal slot = slot_of_choice(context:choice_key())
\t\t\t\t\tPENDING[fname] = { taken, second,
\t\t\t\t\t\tpick_slot(faction, UNIQUES, slot, taken),
\t\t\t\t\t\tpick_slot(faction, POOLS[RUNG_RITE[1]], slot, taken) }
\t\t\t\t\tsave_binding()
\t\t\t\t\t-- Front of the queue, not the back: the gamble is about the piece
\t\t\t\t\t-- just made and reads as nonsense after an unrelated commission.
\t\t\t\t\ttable.insert(q, 1, BINDING)
\t\t\t\telse
\t\t\t\t\tlog(fname.." takes "..taken.." with nothing left to bind against")
\t\t\t\tend
\t\t\tend
\t\tend

\t\tsave_queue()
\t\tif q[1] then
\t\t\tlog(faction:name().." draining queue - next is "..q[1])
\t\t\toffer(faction, q[1])
\t\tend
\tend,
\ttrue
)

-- FLOW C - SPOILS OF WAR.
-- Win a battle against one of the fourteen attributed houses and a piece of their work is
-- on the field. Keep it on the lord who won it, strip it for Armaments, or send it to the
-- Conclave for influence - which is what feeds Tower of Zharr seat claims, so this is the
-- one flow that pays into another.
local SPOILS = "%(spoils)s"
local SPOILS_CHANCE = %(spoils_chance)d
local SPOILS_CHANCE_LEGENDARY = %(spoils_chance_legendary)d
local SPOILS_ARMAMENTS = %(spoils_armaments)d
local SPOILS_INFLUENCE = %(spoils_influence)d
local INFLUENCE_RESOURCE = "%(influence_resource)s"
-- Gain-only (min 0 / max 2^31), read out of vanilla pooled_resource_factor_junctions. Note
-- this is the FACTOR key and for conclave influence it happens to equal the junction's
-- unique_id - not true of armaments, where the junction wh3_dlc23_chd_armaments_events
-- wraps the bare factor "events". Passing a junction id where a factor is wanted does not
-- error, it just does nothing.
local INFLUENCE_FACTOR = "%(influence_factor)s"

-- Which side lost, and only when the winner is one of the two PRIMARIES. That doubles as
-- the de-duplicator: CharacterCompletedBattle fires for every character in the battle, so a
-- player fielding two lords would otherwise roll twice for the same fight.
local function beaten_by(winner, pb)
\tif not pb or pb:is_null_interface() then
\t\treturn nil
\tend
\tif not pb:has_attacker() or not pb:has_defender() then
\t\treturn nil            -- a garrison with no character, an ambush with one side empty
\tend
\tlocal a, d = pb:attacker(), pb:defender()
\tif a:is_null_interface() or d:is_null_interface() then
\t\treturn nil
\tend
\tlocal cqi = winner:command_queue_index()
\tif a:command_queue_index() == cqi then
\t\treturn d
\telseif d:command_queue_index() == cqi then
\t\treturn a
\tend
\treturn nil
end

local function spoils_offer(character, item)
\tlocal dilemma_builder = cm:create_dilemma_builder(SPOILS)
\tlocal payload_builder = cm:create_payload()

\t-- Onto the lord who won it, not into the faction pool - the one place this mod uses
\t-- character_ancillary_gain. replace_equipped false: never silently bin something the
\t-- player chose to put on that lord. It previews as the item card either way.
\tpayload_builder:character_ancillary_gain(character, item, false)
\tdilemma_builder:add_choice_payload("FIRST", payload_builder)
\tpayload_builder:clear()

\tpayload_builder:faction_pooled_resource_transaction(
\t\tARM_RESOURCE, ARM_FACTOR, SPOILS_ARMAMENTS, false)
\tdilemma_builder:add_choice_payload("SECOND", payload_builder)
\tpayload_builder:clear()

\tpayload_builder:faction_pooled_resource_transaction(
\t\tINFLUENCE_RESOURCE, INFLUENCE_FACTOR, SPOILS_INFLUENCE, false)
\tdilemma_builder:add_choice_payload("THIRD", payload_builder)
\tpayload_builder:clear()

\tcm:launch_custom_dilemma_from_builder(dilemma_builder, character:faction())
end

core:add_listener(
\t"derpy_commission_spoils",
\t"CharacterCompletedBattle",
\tfunction(context)
\t\t-- ONLY the null check. Every other gate moved into the handler on 2026-08-30,
\t\t-- because an erroring CONDITION is dropped for the whole dispatch WITH NO LOG LINE:
\t\t-- a condition that throws and a battle that never happened read identically. The
\t\t-- Zhatan fight in script_log_300826_0856 was won - CA granted
\t\t-- wh3_dlc23_trait_defeated_zhatan to the winning lord in the same tick - and this
\t\t-- listener wrote nothing at all, with no error anywhere in the log.
\t\tlocal c = context:character()
\t\treturn c ~= nil and not c:is_null_interface()
\tend,
\tfunction(context)
\t\tlocal winner = context:character()
\t\tlocal f = winner:faction()
\t\tif not f or f:is_null_interface() then
\t\t\tlog("handler reached with a null faction")
\t\t\treturn
\t\tend
\t\tif f:name() ~= cm:get_local_faction_name(true) then
\t\t\treturn          -- an AI battle somewhere on the map. The only silent exit left.
\t\tend
\t\t-- PAST HERE EVERY EXIT LOGS.
\t\tif not has_commissions(f) then
\t\t\tlog(f:name().." finished a battle but has no commissions - no spoils")
\t\t\treturn
\t\tend
\t\tif not winner:won_battle() then
\t\t\tlog(f:name().." lost a battle - no spoils")
\t\t\treturn
\t\tend
\t\tlocal loser = beaten_by(winner, context:pending_battle())
\t\tif not loser then
\t\t\tlog(f:name().." won a battle with no opposing primary character - no spoils")
\t\t\treturn
\t\tend
\t\tlocal house = loser:faction():name()
\t\tlocal pool = SPOILS_POOL[house]
\t\tif not pool then
\t\t\tlog(f:name().." beat "..house..", not one of the attributed houses")
\t\t\treturn
\t\tend
\t\t-- is_unique() is on CHARACTER_DETAILS_SCRIPT_INTERFACE, NOT on the character.
\t\t-- Calling it on the character throws, and a handler that throws between two
\t\t-- log() calls is exactly as silent as a listener that never fired.
\t\tlocal details = loser:character_details()
\t\tlocal chance = (details and not details:is_null_interface() and details:is_unique())
\t\t\tand SPOILS_CHANCE_LEGENDARY or SPOILS_CHANCE
\t\tlocal roll = cm:random_number(100)
\t\tlog(f:name().." beat "..loser:character_subtype_key().." of "..house
\t\t\t.." - spoils roll "..roll.."/"..chance)
\t\tif roll > chance then
\t\t\treturn
\t\tend
\t\t-- unowned() is faction-wide (ancillary_exists), so a piece already sitting in the
\t\t-- pool or on another lord is never offered twice.
\t\tlocal free = unowned(winner:faction(), pool)
\t\tif #free == 0 then
\t\t\tlog(f:name().." beat "..house.." and owns all of its work already")
\t\t\treturn
\t\tend
\t\tlocal item = free[cm:random_number(#free)]
\t\tlog(f:name().." loots "..item.." from "..house)
\t\tspoils_offer(winner, item)
\tend,
\ttrue
)

-- FLOW D - THE VAULT.
-- The only route to the 86 Uniques. Take a house - claim its Tower of Zharr seat, or
-- confederate one of CA's four lords, who have no seat - and its vault opens: one Unique per
-- slot, pick one. Shape is offer()'s, with a fixed pool and no refund button.
-- House faction -> ITS OWN dilemma key. One per house, because the title, the body and the
-- seven button labels all live in DB loc rows keyed by the dilemma key and the builder has
-- no text setter. With one shared key, claiming several seats in a row put up N dilemmas
-- with identical words and the player read it as one panel that would not close.
local VAULT_KEY = {
%(vault_key)s}
local ANNEX_RITUAL = "%(annex_ritual)s"
-- A bare hook pays materials. Gain-allowed for BOTH resources, which rules out the refund's
-- "events" factor (no raw materials junction) and both spend-only ones.
local VAULT_FACTOR = "%(vault_factor)s"
local VAULT_EMPTY_ARM = %(vault_empty_arm)d
local VAULT_EMPTY_RAW = %(vault_empty_raw)d

-- faction -> slot -> its one Unique. Generated; asserts in vault_pool() guard the fourteen.
local VAULT_POOL = {
%(vault_pool)s}

-- annex ritual key -> the house it seats. Ten entries; CA's four lords are not here because
-- they have no seat.
local VAULT_BY_RITUAL = {
%(vault_by_ritual)s}

-- the four with no seat, reached by confederation instead. Restricted to these four on
-- purpose: a seat claim confederates too, and this is what stops it firing the vault twice.
local VAULT_BY_CONFED = {
%(vault_by_confed)s}

local function open_vault(faction, house)
	local pool = VAULT_POOL[house]
	local vkey = VAULT_KEY[house]
	if not pool or not vkey then
		return
	end
	local dilemma_builder = cm:create_dilemma_builder(vkey)
	local payload_builder = cm:create_payload()
	local offered = 0

	for i = 1, #SLOTS do
		local choice, slot = SLOTS[i][1], SLOTS[i][2]
		-- unowned() takes a list; the vault holds at most one per slot.
		local key = pool[slot]
		if key and #unowned(faction, { key }) > 0 then
			payload_builder:faction_ancillary_gain(faction, key)
			offered = offered + 1
			log(faction:name().." vault offers "..key.." ("..slot..")")
		else
			-- The house never hung one (only Baal and Ghorth have an arcane item), or it is
			-- already yours. Pay stock instead: a text_display payload draws nothing at all,
			-- which left the button live with an empty list under it.
			payload_builder:faction_pooled_resource_transaction(
				ARM_RESOURCE, VAULT_FACTOR, VAULT_EMPTY_ARM, false)
			payload_builder:faction_pooled_resource_transaction(
				RAW_RESOURCE, VAULT_FACTOR, VAULT_EMPTY_RAW, false)
			log(faction:name().." vault hook bare ("..slot..") - pays "
				..VAULT_EMPTY_ARM.."/"..VAULT_EMPTY_RAW)
		end
		dilemma_builder:add_choice_payload(choice, payload_builder)
		payload_builder:clear()
	end

	if offered == 0 then
		log(faction:name().." opened "..house.."'s vault and owns all of it already")
		return
	end
	cm:launch_custom_dilemma_from_builder(dilemma_builder, faction)
end

-- NEVER FIRES FOR YOUR OWN HOUSE'S SEAT. zz_derpy_toz_annex.lua's preclaim_own_seat() calls
-- cm:perform_ritual on the seat matching the player's faction during first tick of a NEW GAME
-- - purely to un-gate the tier's look, and it re-locks the ritual straight after. That raises
-- a real RitualCompletedEvent, so without the house ~= faction guard below, every house player
-- was handed their own vault on turn 1. The guard is the right rule anyway: you do not loot
-- the house you already are.
-- Player only, like flows A and C. An AI faction absorbing another would otherwise be sent a
-- dilemma it answers off-screen - untested, and nobody asked for armed AI houses.
-- The ten seats. Custom Tower of Zharr seats raise ONLY RitualCompletedEvent - never Started.
core:add_listener(
	"derpy_commission_vault_seat",
	"RitualCompletedEvent",
	function(context)
		-- Kept to reads that cannot throw. An erroring CONDITION takes the listener out for
		-- the whole dispatch, and every ritual in the game passes through here.
		local r = context:ritual()
		local f = context:performing_faction()
		return r and not r:is_null_interface()
			and VAULT_BY_RITUAL[r:ritual_key()] ~= nil
			and f and not f:is_null_interface()
			and VAULT_BY_RITUAL[r:ritual_key()] ~= f:name()
			and f:name() == cm:get_local_faction_name(true)
	end,
	function(context)
		local faction = context:performing_faction()
		if not faction or faction:is_null_interface() then
			return
		end
		open_vault(faction, VAULT_BY_RITUAL[context:ritual():ritual_key()])
	end,
	true
)

-- CA's four. context:faction() is the one absorbed, context:confederation() the owner.
core:add_listener(
	"derpy_commission_vault_confed",
	"FactionJoinsConfederation",
	function(context)
		local f = context:faction()
		local owner = context:confederation()
		return f and not f:is_null_interface() and VAULT_BY_CONFED[f:name()] ~= nil
			and owner and not owner:is_null_interface()
			and owner:name() == cm:get_local_faction_name(true)
	end,
	function(context)
		local owner = context:confederation()
		if not owner or owner:is_null_interface() then
			return
		end
		open_vault(owner, context:faction():name())
	end,
	true
)

-- THE PANEL PASS.
-- CA's ui/campaign ui/rituals_panel.twui.xml is NOT overridden. It was for two days, and a
-- whole-file override is a collision with any other mod that ships the same file plus a
-- re-merge after every patch that touches the panel. Everything that override did is done
-- from here instead, out of three files of our own (rite_costs, rite_totals, rite_fire)
-- created into the panel at runtime.
-- Precedent for the idiom: SCM's rhox_* panels, parent:CreateComponent(name, path).
--
-- Four things CA's panel cannot do, and what replaces each:
--
--  1. ONE POOLED PRICE PER CARD. dy_pooled_resource_cost binds
--     PooledResourceTransactionList.FirstContext and nothing in the 150KB reads a second
--     transaction, so a rite priced in Armaments AND Raw Materials shows one of them - and
--     WHICH one is engine row order, which is why the four commissions did not even agree
--     with each other. Hide it, create derpy_chd_rite_costs.twui.xml in its place: two
--     slots, cheap then dear. Sort(AbsoluteValue) comes out DEAREST-first, measured, so the
--     cheap cost is LastContext and the dear one FirstContext.
--  2. ONE RESOURCE IN THE HEADER, same FirstContext, taken off the first rite with any
--     pooled cost. Hide dy_pooled_resource, create derpy_chd_rite_totals.twui.xml.
--  3. NO SORT KEY A POOLED-RESOURCE RITE HAS. CA sorts the list on
--     -AbsoluteTreasuryChange + SlaveCost; ours cost 0 gold and 0 slaves, so all four tie.
--     uicomponent:Adopt takes an INSERTION INDEX, so re-adopting the cards in tier order IS
--     the sort - no expression needed.
--  4. NO REASON ON A SCRIPT-LOCKED RITE. dy_unlock_requirements draws InvalidRitualReason,
--     and the header "This rite cannot be performed:" is INSIDE that string, so a rite
--     blocked by cm:lock_ritual - the one case CA has no reason text for - renders as a
--     dangling colon. Three cards did that the whole time a commission ran.
--
-- Also the turns banner: every vanilla STANDARD_RITUAL row is cast_time 0, so CA never drew
-- a countdown, and `turns_display` is permanently hidden on these cards - its gate is
-- RitualContext.CompletionPayloadContext.EffectBundleAndDurationPairList.IsEmpty == false and
-- our completion payload is vanilla's do-nothing `empty` record. So it is free: borrow it.
--
-- DISPLAY ONLY. A UI listener runs per client; touching game state here would desync.
local PANEL = "rituals_panel"
local COSTS = "derpy_chd_rite_costs"
-- Slot order in derpy_chd_rite_costs.twui.xml: cost_cheap is Armaments, cost_dear is Raw
-- Materials. Same order as PRICE[rk], and Raw Materials is ~3x on every tier so the
-- naming stays honest.
local COST_RESOURCE = { ARM_RESOURCE, RAW_RESOURCE }
local TOTALS = "derpy_chd_rite_totals"
local COSTS_FILE = "ui/campaign ui/derpy_chd_rite_costs.twui.xml"
local TOTALS_FILE = "ui/campaign ui/derpy_chd_rite_totals.twui.xml"
-- THE PANEL'S OWN WORDING.
-- Everything the rites panel says about itself is CA's, and every string is GLOBAL: the
-- title and the button are {{tr:rites_header}} / {{tr:perform_rite_button}} out of
-- ui_text_replacements, and the running-card banner is a component text label. Overriding
-- any of them in our .loc would rename the Rites panel for Dark Elves, Lizardmen, Skaven,
-- Khorne and everyone else who has one. Writing them here does not - this pass only ever
-- runs for a local faction that actually has the commissions.
--
-- ponytail: SetStateText writes the CURRENT state only, so a component that later switches
-- state reverts to CA's text. Of the three that matters for exactly one - button_txt flips
-- between `active` and `inactive` on affordability - and the pass re-runs on every panel
-- open. Not worth a per-state loop; if it ever shows, set it from a StateChanged listener.
-- ponytail: ~19 characters is the ceiling. tx_header is allowhorizontalresize="false", so
-- the title plate cannot be widened, and its inner dark area is ~253px against ~11.6px per
-- character at la_gioconda_uppercase 18 - "Hell-Forge Commissions" clipped its last letter
-- on the right bevel. The full name still appears in full on the campaign-bar tooltip.
local HEADER_TEXT = "Forge Commissions"
local PERFORM_TEXT = "Place Commission"
local ACTIVE_TEXT = "This commission is under way."
local LOCK_TEXT = "Commission not placed: the forge is already at work."
local RUNNING_TEXT = "The forge is working on this order. Nothing else can be commissioned "
\t.. "until it is done."
-- CA's line here is "Performing this rite will instantly grant the above reward." For every
-- vanilla rite that is true - completion_payload fires on the spot. Ours is vanilla's
-- do-nothing `empty` record and the piece arrives through a dilemma when the cast finishes,
-- so the sentence was wrong on all four cards. %%d is the tier's cast time.
-- It first shipped as "The cost is paid now. In %%d turns...", which reads as a
-- statement of fact on a card the player has NOT clicked yet - the cost has not been
-- paid, and will not be until Place Commission. This slot is the AVAILABLE state, so
-- every word in it must describe what a click WILL do, never what has happened.
--
-- It then said "you name the kind of piece", which is WRONG about the mechanic: the
-- player names nothing up front. The cast finishes, a dilemma offers a piece of EVERY
-- kind at once - weapon, armour, talisman, enchanted item, arcane item, banner,
-- follower - and exactly one is kept. Nowhere else in the UI says so, and a player who
-- expects to choose a slot before paying has no way to learn otherwise until the
-- dilemma lands turns later. "may exceed the order" is the upgrade roll; it is true on
-- all four cards (the 0.1%% Unique band is uncapped) so the line stays uniform.
--
-- ponytail: ~86 characters is the proven ceiling. This box wraps to two lines at about
-- 45 characters each and does not grow - RUNNING_TEXT is 86 and renders complete, so
-- anything at or under that is safe and a third line is untested. Keep it short.
--
-- %%d is the cast: turns until the pieces arrive. The cooldown is drawn in the card's clock.
local READY_TEXT = "Ready in %%d turn(s). Seven pieces are laid out - you take one."

-- Tier order, which is neither alphabetical (that is RITES) nor anything the panel can
-- derive - rituals_tables.sort_order is dead in this list.
local ORDER = {
%(order)s}

-- common.get_context_value returns NO values (not nil) when the expression does not
-- resolve, so tonumber(common.get_context_value(...)) dies with "bad argument #1 to
-- 'tonumber' (value expected)". Assigning through a local collapses that to a nil.
local function ritual_ctx(cco, expr)
\tlocal v = common.get_context_value("CcoCampaignRitual", cco, expr)
\treturn v
end

-- The rite's cooldown as the ENGINE has it, tech reductions included. CooldownUponActivation
-- is what CA's own cooldown_display binds to on every card in this panel, so it is attested
-- and live. WAIT[rk] is the DB constant and only stands in when the read does not resolve.
local function wait_turns(cco, rk)
\tlocal base = WAIT[rk] or 0
\tlocal live = tonumber(ritual_ctx(cco, "CooldownUponActivation"))
\tif live and live > 0 and live < base then
\t\treturn live
\tend
\treturn math.max(1, base + cooldown_cut)
end

-- THE CARD'S CLOCK IS OURS, NOT CA'S.
-- CA's `cooldown_display` sits at card x 232 - a slot that clears a vanilla card's
-- gold+slaves cost block, which ours does not have, so it floated in the middle with
-- nothing between it and the prices. It cannot be moved. Measured 2026-08-28, twice, with
-- no error and the panel pass reporting ok both times:
--
--   SetDockingPoint(1) + SetDockOffset(240, 46)  -> no movement
--   MoveTo(x + w - 78, y + 46), geometry read fine -> no movement
--
-- The panel re-docks a card's children after our pass, so any position written onto a
-- component CA declared is thrown away the same frame. Position()/Dimensions() are safe
-- to READ here, incidentally - the pcall never fired and no crash followed, so the
-- getter family that kills this panel really is just GetTooltipText/GetImagePath.
--
-- So: hide CA's clock and draw the number in derpy_chd_rite_costs.twui.xml's third slot,
-- a component we created, which the layout does not manage and which SetStateText has
-- stuck to since the two price slots shipped. It sits at 274 inside `cost` (card x 287)
-- and ends at 367, flush with the 13px right margin CA gives turns_display.
local TURNS_SLOT = "cost_turns"
local function countdown_entry(entry, cco)
\tlocal banner = find_uicomponent(entry, "turns_display")
\tif not banner then
\t\treturn
\tend
\tlocal left = tonumber(ritual_ctx(cco, "RemainingCastTime"))
\t-- CA's turns_display ends at the same 367 our turns slot does, so whichever of them has
\t-- something to say hides the other. While a commission runs the turns REMAINING is the
\t-- useful number; the total cast is in that card's own text. Runs after costs_entry,
\t-- which unconditionally shows the slot.
\tlocal clock = find_uicomponent(entry, TURNS_SLOT)
\tif left and left > 0 then
\t\tbanner:SetStateText(tostring(left))
\t\tbanner:SetVisible(true)
\t\tif clock and is_uicomponent(clock) then
\t\t\tclock:SetVisible(false)
\t\tend
\telse
\t\tbanner:SetVisible(false)
\tend
end

-- CA's slot is HIDDEN, not written into: its ContextTextLabel re-renders on
-- CampaignTreasuryChanged and PooledResourceTransaction, so a Lua-written value on CA's own
-- widget would be thrown away on the next re-render. Ours carries NO context callbacks, which
-- is what makes SetStateText stick.
-- Returns a short status word so one line in the log says what the whole pass did. This
-- shipped once with nothing to say and cost a launch: the cards drew NO price at all, which
-- looks identical whether the container was missing, CreateComponent produced nothing, or the
-- component was created and then hidden by its own gate.
-- cco(type, id) is a bare global, not a cm:/core:/common. member, so tools/check_lua_api.py
-- cannot verify it and nothing here has called it before. If it is missing, an unguarded call
-- takes refresh_panel down with it - including the card reorder, which is known to work. This
-- turns that into a status word in the log instead.
local function set_context(uic, cco_type, id)
\tlocal ok = pcall(function()
\t\tuic:SetContextObject(cco(cco_type, id))
\tend)
\treturn ok
end

local function costs_entry(entry, rk, mgr, cco, mult)
\tlocal price = PRICE[rk]
\tif not price then
\t\treturn "not-ours"
\tend
\tif mult and mult ~= 1 then
\t\tprice = { math.floor(price[1] * mult + 0.5), math.floor(price[2] * mult + 0.5) }
\tend
\tlocal cost = find_uicomponent(entry, "cost")
\tif not cost or not is_uicomponent(cost) then
\t\treturn "no-cost-container"
\tend
\t-- CA's own slot draws PooledResourceTransactionList.FirstContext and nothing else, so on a
\t-- two-resource price it shows one of the two and which one is engine row order. Hide it.
\tlocal ca = find_uicomponent(cost, "dy_pooled_resource_cost")
\tif ca and is_uicomponent(ca) then
\t\tca:SetVisible(false)
\tend
\tlocal ours = find_uicomponent(cost, COSTS)
\tif not ours then
\t\tcost:CreateComponent(COSTS, COSTS_FILE)
\t\tours = find_uicomponent(cost, COSTS)
\tend
\tif not ours or not is_uicomponent(ours) then
\t\treturn "create-failed"
\tend
\tours:SetVisible(true)
\t-- Left slot Armaments, right slot Raw Materials, both static in the .twui.xml - the file
\t-- carries no context callbacks at all now, so there is nothing live to overwrite these.
\tlocal slots = {}
\tfor i, name in ipairs({ "cost_cheap", "cost_dear" }) do
\t\tlocal slot = find_uicomponent(ours, name)
\t\tif slot and is_uicomponent(slot) then
\t\t\tslot:SetVisible(true)
\t\t\tslot:SetStateText(tostring(price[i]))
\t\t\tslots[#slots + 1] = slot
\t\tend
\tend
\tif #slots < 2 then
\t\treturn "slots-missing-" .. #slots
\tend
\t-- The cooldown, in the third slot. CA's own clock carries the same number and would
\t-- need no script at all, but it is nailed to card x 232 - see TURNS_SLOT above for the
\t-- two measured attempts to move it - so it floats in the middle of a card that has no
\t-- gold+slaves block to sit beside. Hidden, and the number redrawn at 274.
\tlocal ca_clock = find_uicomponent(entry, "cooldown_display")
\tif ca_clock and is_uicomponent(ca_clock) then
\t\tca_clock:SetVisible(false)
\tend
\tlocal wait = wait_turns(cco, rk)
\tlocal turns = find_uicomponent(ours, TURNS_SLOT)
\tif turns and is_uicomponent(turns) and wait then
\t\tturns:SetStateText(tostring(wait))
\t\tturns:SetVisible(true)
\tend
\t-- The one thing the CCO bindings gave for free that a baked number does not: a price the
\t-- faction cannot pay turns red. PER RESOURCE, not per rite - can_afford_resource_cost
\t-- answers ONE boolean for the whole resource_costs row, so painting both slots from it
\t-- reddened Raw Materials on a card the player had 3,341 Raw Materials for and was short
\t-- only on Armaments. mgr:resource(key):value() is the per-resource read; both keys are
\t-- scope FACTION, so the faction's own manager holds them.
\t--
\t-- Set on BOTH branches. These cards are recycled by the panel between opens, so a slot
\t-- left in "red" from a poorer turn stays red until something writes "standard" over it.
\tif mgr then
\t\tfor i, slot in ipairs(slots) do
\t\t\tlocal ok, have = pcall(function()
\t\t\t\treturn mgr:resource(COST_RESOURCE[i]):value()
\t\t\tend)
\t\t\tslot:SetState((ok and have and have < price[i]) and "red" or "standard")
\t\tend
\tend
\t-- `cost` carries its own gate, IsContextValid(ResourceTransactionContext) || SlavesCost > 0.
\t-- If the engine hides the container, ours is invisible inside it no matter what we do.
\tif not cost:Visible() then
\t\treturn "host-hidden"
\tend
\treturn "ok"
end

-- The two card strings that say "rite"/"ritual". Both are plain writes on a component the
-- engine shows or hides on its own, so neither needs a gate of its own - a hidden banner
-- with our text in it is still hidden.
local function wording_entry(entry)
\tlocal go = find_uicomponent(entry, "button_perform", "button_txt")
\tif go and is_uicomponent(go) then
\t\tgo:SetStateText(PERFORM_TEXT)
\tend
\tlocal running = find_uicomponent(entry, "tx_active")
\tif running and is_uicomponent(running) then
\t\trunning:SetStateText(ACTIVE_TEXT)
\tend
end

-- script_locked() is its own bit, independent of disabled() and of affordability, so this
-- writes on exactly the case CA has no string for and on no other rite, ours or anyone's.
local function reason_entry(entry, rituals, rk, active, cco)
\tlocal why = find_uicomponent(entry, "dy_unlock_requirements")
\tif not why or not is_uicomponent(why) then
\t\treturn
\tend
\t-- The running one first: every commission is script_locked while one is in flight, so
\t-- the lock branch would otherwise claim the forge is busy with someone else's order.
\tif rk == active then
\t\twhy:SetStateText(RUNNING_TEXT)
\telseif rituals:ritual_status(rk):script_locked() then
\t\twhy:SetStateText(LOCK_TEXT)
\telseif rituals:ritual_status(rk):available() then
\t\twhy:SetStateText(string.format(READY_TEXT, CAST[rk] or 0))
\tend
\t-- Everything else - short of Armaments, short of Raw Materials, still on cooldown - is
\t-- CA's own red reason, which is true and carries live numbers the engine rebuilds on
\t-- CampaignTreasuryChanged and PooledResourceTransaction. Left alone.
end

-- FIRE ON THE CARDS.
-- CA ships a working particle system in this very panel - smoke_particle_emitter, a
-- ParticleEmitter callback with a userproperties block, and a template_particle child
-- carrying a Particle callback, the brighten_t0 shader and a three-frame particle_move
-- animation. derpy_chd_rite_fire.twui.xml is that pair cloned twice, over the card's
-- 310x310 `image` slot: `embers`, a slow warm drift every card carries, and `forge`, a hot
-- dense one only the commission in flight gets.
--
-- This is the one runtime-created widget that needs NO SetContextObject: ParticleEmitter
-- and Particle take no context_object_id at all, so there is no context to inherit and
-- nothing to propagate. The header needed the revival trick because its chain starts at
-- CcoCampaignFaction; this has no chain.
--
-- ponytail: spread / spawn_interval / total_particles and the rise distances are
-- eyeballed, not derived - CA's own numbers are sized for a 31x28 tick and this is a
-- 310x310 icon. They are the knobs; retune in the .twui.xml, not here.
local FIRE = "derpy_chd_rite_fire"
local FIRE_FILE = "ui/campaign ui/derpy_chd_rite_fire.twui.xml"

-- Returns a status word for the pass log. The clock taught this the hard way: a UI change
-- that silently does nothing looks exactly like one that never ran, and two builds were
-- spent before the log could tell them apart.
local function fire_entry(entry, rk, active)
\tlocal ours = find_uicomponent(entry, FIRE)
\tif not ours then
\t\tentry:CreateComponent(FIRE, FIRE_FILE)
\t\tours = find_uicomponent(entry, FIRE)
\tend
\tif not ours or not is_uicomponent(ours) then
\t\treturn "create-failed"
\tend
\tours:SetVisible(true)
\tlocal embers = find_uicomponent(ours, "embers")
\tif embers and is_uicomponent(embers) then
\t\tembers:SetVisible(true)
\tend
\t-- Set on BOTH branches. The panel recycles these cards between opens, so a card that
\t-- held the running commission last time keeps its plume until something clears it -
\t-- the same trap the red price state has.
\tlocal forge = find_uicomponent(ours, "forge")
\tif not forge or not is_uicomponent(forge) then
\t\treturn "no-forge"
\tend
\tforge:SetVisible(rk == active)
\treturn (rk == active) and "forge" or "embers"
end

local function header_totals(faction)
\tlocal info = find_uicomponent(core:get_ui_root(), PANEL, "panel_frame", "info_holder")
\tif not info or not is_uicomponent(info) then
\t\treturn "no-info-holder"
\tend
\tlocal ca = find_uicomponent(info, "dy_pooled_resource")
\tif ca and is_uicomponent(ca) then
\t\tca:SetVisible(false)
\tend
\tlocal ours = find_uicomponent(info, TOTALS)
\tif not ours then
\t\tinfo:CreateComponent(TOTALS, TOTALS_FILE)
\t\tours = find_uicomponent(info, TOTALS)
\tend
\tif not ours or not is_uicomponent(ours) then
\t\treturn "create-failed"
\tend
\tours:SetVisible(true)
\t-- Same missing context as the cards, one CCO type up: the header's chain starts at
\t-- CcoCampaignFaction (find the first rite with a pooled cost, then that resource's bank),
	-- so the context to set is the faction, whose context id is its command queue index -
	-- the RAW number, matching !!!awd_vanilla_plus_expanded.pack's identical call. (A
	-- faction KEY also works here - fusion_wizard and @xou_emp pass one - but this
	-- panel's own context ids are CQI-based: CcoCampaignRitual504derpy_chd_commission_grand.)
\tif not set_context(ours, "CcoCampaignFaction",
\t\t\t\t faction:command_queue_index()) then
\t\treturn "no-context"
\tend
\treturn "ok"
end

-- Adopt moves a child and takes an insertion index, so re-adopting our cards in tier order
-- IS the sort. pcall'd: a list rebuilt between the find and the adopt errors here, and the
-- rest of the pass is worth more than the column order.
local function reorder(list, cards)
\tlocal slot = 0
\tfor i = 1, #ORDER do
\t\tlocal card = cards[ORDER[i]]
\t\tif card and is_uicomponent(card) then
\t\t\tlist:Adopt(card:Address(), slot)
\t\t\tslot = slot + 1
\t\tend
\tend
end

local function refresh_panel()
\tlocal faction = cm:get_local_faction(true)
\tif not has_commissions(faction) then
\t\treturn                          -- every other race's rites panel is left alone
\tend
\tlocal list = find_uicomponent(core:get_ui_root(), PANEL, "panel_frame", "context_rituals_list")
\tif not list or not is_uicomponent(list) then
\t\tlog("rites panel open but context_rituals_list was not found")
\t\treturn
\tend
\t-- The panel title, once per open. `header` is a bare container, so the text sits on
\t-- tx_header inside it.
\tlocal title = find_uicomponent(core:get_ui_root(), PANEL, "panel_frame", "header",
\t\t"tx_header")
\tif title and is_uicomponent(title) then
\t\ttitle:SetStateText(HEADER_TEXT)
\tend
\tlocal rituals = faction:rituals()
\tlocal active = commission_in_flight(faction)
\t-- Read once for the whole pass, not per card. Used only for the red
\t-- "cannot afford" state on the prices.
\tlocal mgr = faction:pooled_resource_manager()
\tlocal mult = cost_mult(faction)
\trefresh_cooldown_cut(faction)
\tlocal cards = {}
\tlocal seen = {}
\tlocal fires = {}
\tfor i = 0, list:ChildCount() - 1 do
\t\tlocal entry = UIComponent(list:Find(i))
\t\t-- GetContextObjectId("CcoCampaignRitual") comes back EMPTY on these list children -
\t\t-- but their component name is the CCO type concatenated with the context id, and a
\t\t-- ritual's context id is <faction cqi><ritual key>. Read off the live panel:
\t\t--     CcoCampaignRitual504derpy_chd_commission_grand
\t\t-- So the name carries both halves, and the hidden `template_ritual` prototype, which
\t\t-- matches neither pattern, falls out for free.
\t\tlocal id = entry:Id()
\t\tlocal cco = string.match(id, "^CcoCampaignRitual(.+)$")
\t\tlocal rk = string.match(id, "^CcoCampaignRitual%%d+(.+)$")
\t\tif cco and rk and POOLS[rk] then
\t\t\tcards[rk] = entry
\t\t\tseen[#seen + 1] = costs_entry(entry, rk, mgr, cco, mult)
\t\t\tcountdown_entry(entry, cco)   -- after costs_entry: it hides the slot it just filled
\t\t\treason_entry(entry, rituals, rk, active, cco)
\t\t\tfires[#fires + 1] = fire_entry(entry, rk, active)
\t\t\twording_entry(entry)
\t\tend
\tend
\tlog("panel pass - "..#seen.." cards, costs ["..table.concat(seen, " ").."], fire ["
\t\t..table.concat(fires, " ").."], header "..tostring(header_totals(faction))
\t\t.." - techs: cost x"..tostring(mult)..", cooldown "..tostring(cooldown_cut))
\tlocal ok, err = pcall(reorder, list, cards)
\tif not ok then
\t\tlog("card reorder skipped: "..tostring(err))
\tend
end

core:add_listener(
\t"derpy_commission_panel",
\t"PanelOpenedCampaign",
\tfunction(context)
\t\treturn context.string == PANEL
\tend,
\tfunction()
\t\t-- The list is filled from its context a frame after the panel opens.
\t\tcm:callback(refresh_panel, 0.1, "derpy_commission_panel_pass")
\t\tcm:callback(refresh_panel, 0.5, "derpy_commission_panel_pass_late")
\tend,
\ttrue
)

-- THE CAMPAIGN-BAR RITES BUTTON.
-- The button that opens this panel is `button_rituals` on hud_campaign, and for a Chaos
-- Dwarf player it is now the way in to the commissions. Its tooltip is a component-level
-- localised_text entry, "{{tr:rites_button}}||{{tr:rites_button_tooltip}}", where || splits
-- the bold title from the body.
--
-- WHY THIS APPENDS INSTEAD OF RENAMING.
-- Both loc keys are GLOBAL - Tomb Kings, Lizardmen, Skaven, Dark Elves, High Elves and
-- Vampire Coast all share this button - so overriding them in our .loc would follow those
-- players around their own campaigns; there is no faction or culture scoping on a {{tr:}}
-- lookup. Setting it at runtime fixes that, but a "Hell-Forge Commissions" RENAME would
-- still be a lie the moment any other mod adds a STANDARD_RITUAL rite to Chaos Dwarfs -
-- the button is shared and the listener cannot see who else put a rite in the panel.
-- Appending a line is true either way, keeps whatever another mod appended before us, and
-- needs no detection at all.
--
-- Shipping a hud_campaign.twui.xml override was the third option and is rejected for the
-- usual reason: a copy of a large vanilla UI file that collides with every other UI mod
-- and rots on the next patch to the campaign HUD, for two attributes of real change.
--
-- DISPLAY ONLY. A UI listener runs per client; touching game state here would desync.
local BUTTON = "button_rituals"
-- The tooltip TITLE is replaced, not kept. The keys behind {{tr:rites_button}} are
-- global - every race with a STANDARD_RITUAL rite shares them - so overriding them in
-- a .loc would follow other players around their own campaigns. Writing the title at
-- runtime does not: this listener only ever fires for the local faction, and only when
-- that faction can actually see the commissions. The residual risk is the one the
-- earlier "append, do not rename" call was protecting against - another mod adding its
-- own STANDARD_RITUAL rite to Chaos Dwarfs, which would then sit under a panel named
-- for ours. Accepted deliberately; CA's own explanation line is still kept underneath.
local BUTTON_TITLE = "Hell-Forge Commissions"
local BUTTON_LINE = "The Hell-Forge takes private commissions: Armaments and Raw "
\t.. "Materials for a piece of your houses' work."
-- {{tr:key}} resolves against ui_text_replacements, whose loc keys are prefixed like this.
-- rites_button = "Rites", rites_button_tooltip = "Perform rites to instantly gain
-- factionwide benefits." - read out of local_en.pack, not guessed.
local TR = "ui_text_replacements_localised_text_"
-- The campaign-bar glyph. button_rituals draws ui/skins/default/icon_minor_rituals.png
-- over the round-button chrome; behind it, for a Chaos Dwarf player, is the Hell-Forge's
-- order book, so it gets the Hell-Forge cog. CA's own art, already in ui2.pack, so
-- nothing ships with it. The button's image metrics stay 63x63 and the image is scaled
-- into them, which is why no resize flag is passed.
local GLYPH = "ui/skins/default/dlc23_chd_hell_forge/cog.png"

-- WHERE THIS HAS TO HANG, and what it must not call. Three builds shipped wrong.
--
-- 1. core:add_ui_created_callback on its own. UICreated fires BEFORE the world exists,
--    so the very first line threw - "get_local_faction() called before game has been
--    created", lib_campaign_manager.lua:3776 -> this file -> lib_core.lua:312 - one BIG
--    FAT SCRIPT ERROR per load and the body never ran.
--
-- 2. Calling it from inside cm:add_first_tick_callback. Same crash as 3, just earlier:
--    the script log stopped mid first-tick with no SCRIPT ERROR at all.
--
-- 3. GetTooltipText on this button. THIS was the actual fault, and moving the hook was
--    never going to fix it. 0xC0000005 READING 0x0 at Warhammer3.exe+0x236C6A3, four
--    dumps, same address - a read of a null record, not a write. GetTooltipText returns
--    "the tooltip text of the CURRENT STATE", and button_rituals carries a tooltip on
--    exactly one entry, the default one:
--        <localised_text tooltip_label="button_rituals_Tooltip_6f0045"
--                        tooltip_text="{{tr:rites_button}}||{{tr:rites_button_tooltip}}"/>
--        <localised_text state="active"   is_text_localised="false"/>
--        <localised_text state="hover"    is_text_localised="false"/>   ... and 8 more
--    Every one of its ten named states has NO tooltip_text. On a live campaign bar the
--    current state is one of those ten, so the read finds nothing to read.
--
-- So the tooltip is REBUILT here rather than appended to, and the vanilla halves come
-- from the stringtable instead of from the component. That also makes this idempotent
-- for free - it writes the same string every turn - which is why the old "Hell-Forge"
-- marker check is gone.
--
-- The hook is the local faction's TURN START: the HUD has long settled, and it re-fires
-- every turn, so the post-battle UI rebuild is covered with no UICreated hook at all.
--
-- PRECEDENT, since none of this is guessable. Across all 660 installed packs not one
-- mod scripts button_rituals: uber_brt_dukes ships a whole hud_campaign.twui.xml
-- override, and the SCM mods build their own *_ritual_button.twui.xml. GetTooltipText
-- appears in 6 packs of 660, always on a component whose current state has a tooltip -
-- dust_chd_underway_hashut does the read-append-set idiom on a button it owns. The
-- SetTooltipText form used in the wild is (text, boolean), which is what is used below.
-- PanelOpenedCampaign fires for EVERY panel in the game, and the first build of that hook
-- re-branded on all of them: 22 full-tree find_uicomponent searches plus two native writes in
-- 80 seconds of ordinary play, measured in the log. The button does not change once written,
-- so one flag turns all but the first into an early return. It is reset on the local faction's
-- turn start, so a HUD rebuilt mid-session by another mod costs at most one turn of default
-- art rather than never coming back. A save load restarts the script environment, so this
-- starts false again and the first panel opened re-brands.
local branded = false

local function brand_rites_button()
\tif branded then
\t\treturn
\tend
\t-- Only a faction that HAS the commissions gets its rites button rebranded. The button is
\t-- shared by every STANDARD_RITUAL race in the game, so a gate that lets anyone else
\t-- through rebrands Bretonnia's button too - which is exactly what shipped.
\tif not has_commissions(cm:get_local_faction(true)) then
\t\treturn
\tend

\tlocal btn = find_uicomponent(core:get_ui_root(), BUTTON)
\tif not btn then                          -- returns FALSE, not nil, when not found
\t\tlog("no " .. BUTTON .. " on the campaign bar")
\t\treturn
\tend
\t-- is_uicomponent is false for a destroyed handle, and a search during a UI rebuild
\t-- hands one back without complaint. Every line below calls a native method on btn.
\tif not is_uicomponent(btn) then
\t\tlog(BUTTON .. " found but the handle is dead - skipping this pass")
\t\treturn
\tend

\tlocal body = common.get_localised_string(TR .. "rites_button_tooltip")
\tif not body or body == "" then
\t\tbody = "Perform rites to instantly gain factionwide benefits."
\tend
\t-- || splits the bold title from the body. Second argument is the all-states flag in
\t-- the two-argument form; the three-argument form takes a stringtable key there
\t-- instead, and we have no key to hand back now that nothing is read.
\tbtn:SetTooltipText(BUTTON_TITLE .. "||" .. body .. "\\n\\n" .. BUTTON_LINE, true)

\t-- THE GLYPH, AND WHY NOTHING IS READ FIRST. SetImagePath(path, [index], [resize])
\t-- overwrites a ComponentImage, and every state that draws it picks the new art up at
\t-- once, so one write covers all ten of this button's states.
\t--
\t-- The index is NOT probed. A first build looped NumImages()/GetImagePath() to find the
\t-- vanilla glyph by path, and crashed the game on turn 1 at Warhammer3.exe+0x236C6A3
\t-- reading 0x0 - the SAME address and the same read as the GetTooltipText fault above.
\t-- The script log ends between the SetTooltipText call and the log() below it, with no
\t-- Lua error, which is what a native null read looks like from Lua. button_rituals'
\t-- override_images list has eleven entries and the eleventh is an empty string, but the
\t-- loop breaks at index 0, so it is the getter itself that is unsafe on this component,
\t-- not one bad entry. Treat every uicomponent string GETTER as unsafe here and write
\t-- only; the rule that came out of the tooltip work covers this family too.
\t--
\t-- Index 0 is CA's documented default and is the glyph: override_images leads with
\t-- ui/skins/default/icon_minor_rituals.png and the nine button_round_hud_* chrome
\t-- frames follow it. Worst case a wrong index reskins a frame - a cosmetic miss, not a
\t-- crash, because this is a write.
\tbtn:SetImagePath(GLYPH, 0)
\tbranded = true
\tlog("commission line written onto " .. BUTTON)
end

cm:add_first_tick_callback(function()
\tlocal me = cm:get_local_faction_name(true)
\tcore:add_listener(
\t\t"derpy_commission_brand",
\t\t"FactionTurnStart",
\t\tfunction(context)
\t\t\treturn context:faction():name() == me
\t\tend,
\t\tfunction()
\t\t\tbranded = false      -- re-brand once, in case the HUD was rebuilt
\t\t\tbrand_rites_button()
\t\tend,
\t\ttrue
\t)
\t-- FactionTurnStart alone means a save loaded mid-turn shows CA's default button
\t-- until the next turn rolls - which is exactly what it looked like. A panel open
\t-- is a guaranteed-live UI (UICreated is not, and neither is first tick), and it is
\t-- the one moment the player is certain to be looking at that button.
\tcore:add_listener(
\t\t"derpy_commission_brand_panel",
\t\t"PanelOpenedCampaign",
\t\ttrue,
\t\tbrand_rites_button,
\t\ttrue
\t)
end)
'''

def vault_keys():
    """Attributed faction -> (its own dilemma key, the house name the title uses).

    The suffix is the faction key minus its race prefix - unique across the fourteen, and
    asserted. The name is HOUSE_OF's collective form ("the Legion of Azgorh", not
    "Drazhoath the Ashen") because it is the HOUSE's vault; CA's four lords are reached by
    confederating them rather than by seating a house, but the loot is still the house's.
    """
    fac2house = {}
    for r in gen.build():
        fac2house.setdefault(r["faction"], r["house"])
    out = collections.OrderedDict()
    for faction in sorted(set(ANNEX_SEATS.values()) | set(VAULT_CONFED)):
        of = gen.HOUSE_OF[fac2house[faction]]           # "From the Legion of Azgorh."
        name = of[len("From "):].rstrip(".")
        sfx = faction.replace("cr_chd_", "").replace("wh3_dlc23_chd_", "")
        out[faction] = (VAULT + "_" + sfx, name)
    assert len({k for k, _ in out.values()}) == len(out), "two houses share a vault key"
    return out


def vault_key_lua():
    """VAULT_KEY table body: house faction -> its own dilemma key."""
    row = '\t["%s"] = "%s",\n'
    return "".join(row % (f, k) for f, (k, _n) in vault_keys().items())


def vault_pool():
    """Attributed faction -> slot -> its one Unique, as a Lua table body.

    Asserts the fourteen attributions are exactly the ten seated houses plus CA's four, and
    that no house hangs two Uniques on one hook. Both are silent-failure shapes otherwise: a
    renamed house drops six Uniques out of the game with no error anywhere.
    """
    by_faction = collections.OrderedDict()
    for r in gen.build():
        if r["rarity"] == "Unique":
            slots = by_faction.setdefault(r["faction"], {})
            assert r["slot"] not in slots, "two Uniques on %s/%s" % (r["faction"], r["slot"])
            slots[r["slot"]] = r["akey"]
    expected = set(ANNEX_SEATS.values()) | set(VAULT_CONFED)
    assert set(by_faction) == expected, (
        "vault attributions drifted: %s" % (set(by_faction) ^ expected))
    out = []
    for faction, slots in by_faction.items():
        out.append('\t["%s"] = {\n' % faction)
        out += ['\t\t["%s"] = "%s",\n' % (sl, k) for sl, k in sorted(slots.items())]
        out.append('\t},\n')
    return "".join(out)


def spoils_pool():
    """Attributed faction -> its non-Unique ancillary keys, as a Lua table body.

    Same 344 keys as POOLS, regrouped by house. Uniques are excluded here rather than
    filtered at runtime so they are not even present in the shipped script.
    """
    by_faction = collections.OrderedDict()
    for r in gen.build():
        if r["rarity"] != "Unique":
            by_faction.setdefault(r["faction"], []).append(r["akey"])
    out = []
    for faction, keys in by_faction.items():
        out.append('\t["%s"] = {\n' % faction)
        out += ['\t\t"%s",\n' % k for k in keys]
        out.append('\t},\n')
    return "".join(out)


def uniques_lua():
    """Rung 4 grouped by slot, for the flat 0.1% band of the upgrade roll.

    Vanilla contributes nothing here on purpose - Uniques stay the mod's own, so the
    Tower of Zharr vault is still the only place one is chosen rather than rolled.
    """
    by_slot = rows_for([4])
    out = []
    for _, slot, _, _ in SLOTS:
        out.append('\t%s = {\n' % slot)
        out += ['\t\t"%s",\n' % k for k in by_slot.get(slot, [])]
        out.append('\t},\n')
    return "".join(out)


def write_lua(pools):
    body = []
    refunds = []
    for rk, by_slot, refund in pools:
        refunds.append('\t["%s"] = %d,\n' % (rk, refund))
        body.append('\t["%s"] = {' % rk)
        for _, slot, _, _ in SLOTS:
            body.append('\t\t%s = {' % slot)
            body += ['\t\t\t"%s",' % k for k in by_slot[slot]]
            body.append('\t\t},')
        body.append('\t},')
    slots = "".join('\t{ "%s", "%s" },\n' % (c, sl) for c, sl, _, _ in SLOTS)
    os.makedirs(os.path.dirname(LUA), exist_ok=True)
    io.open(LUA, "w", encoding="utf-8", newline="\n").write(
        LUA_HEAD + "\n".join(body) + "\n"
        + LUA_TAIL % {"slots": slots, "exhausted": EXHAUSTED,
                      "vault_key": vault_key_lua(),
                      "vault_factor": VAULT_FACTOR,
                      "vault_empty_arm": VAULT_EMPTY_ARM,
                      "vault_empty_raw": VAULT_EMPTY_RAW,
                      "annex_ritual": ANNEX_RITUAL, "vault_pool": vault_pool(),
                      "vault_by_ritual": "".join(
                          '\t["%s%s"] = "%s",\n' % (ANNEX_RITUAL, sfx, fac)
                          for sfx, fac in ANNEX_SEATS.items()),
                      "vault_by_confed": "".join(
                          '\t["%s"] = "%s",\n' % (f, f) for f in VAULT_CONFED),
                      "spoils": SPOILS, "spoils_chance": SPOILS_CHANCE,
                      "spoils_chance_legendary": SPOILS_CHANCE_LEGENDARY,
                      "spoils_armaments": SPOILS_ARMAMENTS,
                      "spoils_influence": SPOILS_INFLUENCE,
                      "influence_resource": INFLUENCE_RESOURCE,
                      "influence_factor": INFLUENCE_FACTOR,
                      "spoils_pool": spoils_pool(),
                      "binding": BINDING, "binding_rite": BINDING_RITE,
                      "binding_kept": BINDING_KEPT, "binding_risk": BINDING_RISK,
                      "binding_great": BINDING_GREAT, "binding_melt": BINDING_MELT,
                      "binding_idx": BINDING_IDX_LUA,
                      "binding_arms": "".join(
                          '\t%s = { %s },\n'
                          % (ck, ", ".join('{ "%s", %d }' % (o, c)
                                           for o, c in _cumulative(odds)))
                          for ck, _l, _w, odds in BINDING_ARMS),
                      "binding_msg": "".join(
                          '\t%s = "%s",\n' % (o[0], o[1])
                          for o in BINDING_OUTCOMES),
                      "casts": "".join(
                          '\t["derpy_chd_commission_%s"] = %d,\n' % (t.sfx, t.turns)
                          for t in TIERS),
                      "cast_turns": "".join(
                          '\t["derpy_chd_commission_%s"] = %d,\n' % (t.sfx, CAST_TURNS[t.sfx])
                          for t in TIERS),
                      "cooldown_techs": "".join(
                          '\t{ "%s", %g },\n' % (t, v) for t, v in COOLDOWN_TECHS),
                      "cost_techs": "".join(
                          '\t{ "%s", %g },\n' % (t, v) for t, v in COST_TECHS),
                      "prices": "".join(
                          '\t["derpy_chd_commission_%s"] = { %d, %d },\n'
                          % (t.sfx, t.cost, RAW_COST[t.sfx]) for t in TIERS),
                      "up_unique": T_UNIQUE, "up_two": T_TWO, "up_one": T_ONE,
                      "rite_rung": "".join(
                          '\t["derpy_chd_commission_%s"] = %d,\n'
                          % (t.sfx, t.rungs[0]) for t in TIERS),
                      "rung_rite": "".join(
                          '\t[%d] = "derpy_chd_commission_%s",\n'
                          % (t.rungs[0], t.sfx) for t in TIERS),
                      "uniques": uniques_lua(),
                      "refunds": "".join(refunds), "refund_choice": REFUND_CHOICE,
                      "arm_resource": ARM_RESOURCE, "raw_resource": RAW_RESOURCE,
                      "arm_factor": ARM_GAIN_FACTOR,
                      "order": "".join('\t"derpy_chd_commission_%s",\n' % t.sfx
                                       for t in TIERS)})


if __name__ == "__main__":
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    main()
