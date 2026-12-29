# Building a custom battle ability (WH3)

Traced end to end against `wh3_dlc23_item_abilities_armour_of_gazrakh` on 2026-08-25, with the
RPFM dependency cache built. **There is no tutorial for this** — `docs/MODDING_WIKI.md` has no
abilities entry and neither does the `tww3-modding` plugin, so this file is the reference.

The completeness list below was not guessed from tracing one row outward (which shows what *is*
wired, never what is *missing* — root `CLAUDE.md`). It was taken by extracting **all 69
ability-related vanilla tables** and grepping for one real item ability's key. Exactly eight
tables mention it. That grep is the check to re-run if a patch changes anything:

```python
# extract every ability-ish table from GameFiles, then:
grep -rl "wh3_dlc23_item_abilities_armour_of_gazrakh" <dir>
```

## The eight tables

An ability granted by an ancillary needs six required tables plus the effect that turns it on.

| # | Table | Holds |
|---|---|---|
| 1 | `unit_abilities_tables` | the ability record — icon, type, source_type |
| 2 | `unit_special_abilities_tables` | the battle behaviour — recharge, duration, targeting, AI |
| 3 | `special_ability_phases_tables` | the phase: how long, positive/negative, display |
| 4 | `special_ability_to_special_ability_phase_junctions_tables` | ability → phase, and who it targets |
| 5 | `special_ability_phase_stat_effects_tables` | what the phase actually changes |
| 6 | `effect_bonus_value_unit_ability_junctions_tables` | **effect → ability, `bonus_value_id = "enable"`** |
| 7 | `effects_tables` | the effect key the ancillary points at |
| — | `text/db/*.loc` | two keys, below |

Optional, and only where the mechanic needs them:

| Table | When |
|---|---|
| `special_ability_phase_attribute_effects_tables` | granting an attribute instead of a stat |
| `special_ability_intensity_settings_tables` | the ability scales with something (Gazrakh scales on `damage_taken`) |
| `unit_abilities_to_additional_ui_effects_juncs_tables` | an extra explanatory line in the tooltip |
| `special_ability_to_invalid_usage_flags_tables` + `special_ability_to_auto_deactivate_flags_tables` | melee-only: `out_of_melee` in both, as Kharkadon's capstone aura ships it (`tools/gen_new_house_lords.py`) |

## The enable link is the whole trick

`bonus_value_id` is an enum, and `"enable"` is the value that turns an ability on:

```
effect_bonus_value_unit_ability_junctions_tables
  wh3_dlc23_effect_ability_enable_armour_of_gazrakh | enable | wh3_dlc23_item_abilities_armour_of_gazrakh
```

Vanilla usage across 4,707 rows: `enable` 2106, `recharge_mod` 1049, `cost_mod` 506,
`enable_overchage` 395, `miscast_percentage_mod` 156, `disable` 114, `uses_mod` 94. In 9.0
(read 2026-10-09 with `tools/read_vanilla_db.py`) it is 5,608 rows and fifteen values: `enable`
2298, `recharge_mod` 1524, `cost_mod` 550, `enable_overchage` 408, `miscast_percentage_mod` 161,
`uses_mod` 141, `disable` 136, then eight smaller `*_mod`s and `disable_overchage` 3.

`unit_abilities_tables.requires_effect_enabling` is a **different** thing. The *spell*
`wh3_dlc23_spell_hashut_hell_hammer` sets it `true`; the *item ability* sets it `false` and is
still gated, because the gate is the junction above. Do not set it true on an item ability.

## The rows, from the real example

```
unit_abilities_tables
  key=<ability>  requires_effect_enabling=false  icon_name=<icon>  type=wh_type_augment
  uniqueness=wh_main_anc_group_unique  is_unit_upgrade=true  source_type=active

unit_special_abilities_tables            (71 columns at v74; the ones that matter)
  key=<ability>  active_time=48  recharge_time=120  num_uses=-1
  affect_self=true  always_affect_self=true  passive=false
  targetting_aoe=wh_abilities_generic_buff  ai_usage=augment_melee_self
  special_ability_display=wh3_main_ability_modular  behaviour=buff_self
  voiceover_state=vo_battle_special_ability_generic_response
  additional_melee_cp=100  additional_missile_cp=100  unique_id=<int>

special_ability_phases_tables
  id=<phase>  duration=48  effect_type=positive  max_damaged_entities=-1
  phase_display=wh_main_generic_buff_defence  affects_allies=true  affects_enemies=true

special_ability_to_special_ability_phase_junctions_tables
  order=1  special_ability=<ability>  target_self=true  target_friends=false
  target_enemies=false  phase=<phase>

special_ability_phase_stat_effects_tables
  phase=<phase>  stat=stat_resistance_all  value=30  how=add

effects_tables
  effect=<effect>  icon=general_ability.png  priority=310
  icon_negative=general_ability.png  category=battle  is_positive_value_good=true
```

`active_time` on the ability and `duration` on the phase are separate fields and vanilla keeps
them equal. `num_uses = -1` means unlimited (recharge-gated).

## Loc — two keys

```
unit_abilities_onscreen_name_<ability>     the name in battle          (1,457 vanilla rows)
unit_abilities_tooltip_text_<ability>      the description             (1,457 vanilla rows)
```

`special_ability_phases_onscreen_name_<phase>` exists but vanilla leaves it **empty** on this
example, so it is not required.

Write the tooltip text as lore. The engine already prints the stat, target, range, duration and
cooldown lines under it, and a paragraph restating them was rejected on sight in game
(`docs/sessions/HANDOFF_20261006_KHARKADON_ITEMS.md`).

Separately, `effects_description_<effect>` is what the **ancillary panel** prints — that is the
`Ability: "…"` line, and it is a different key from the ability's own name. See
[[wh3-ancillary-colour-vs-explanation-text]] for the panel's other loc traps.

## Icons: check the FILE, and then check it is not a placeholder

**Three of CA's own Chaos Dwarf ability icons are the magenta missing-texture placeholder.**
All three shipped in this mod before it was noticed, because the check made was "does the type
key exist" and then "does a file exist" — neither of which says the art is real.

```
wh3_dlc23_item_passive_armour_of_gazrakh
wh3_dlc23_unit_passive_dampening_miasma
wh3_dlc23_weapon_passive_the_obsidian_blade
```

**File size is the tell.** Real icons are 3–9 KB; the placeholder is exactly **1,143 bytes**.
Of the 101 Chaos Dwarf ability icons, exactly those three are placeholders and 98 are usable.
Re-run after any patch:

```bash
# extract ui/battle ui/ability_icons/*dlc23* from GameFiles, then:
find <dir> -name '*.png' -size -1200c
```

`gen_custom_abilities.py` asserts against that set, and also forbids rune art (a house style
rule, not an engine one).

Note that the sizes also split by kind: passive-style icons cluster at ~3.2 KB and active ones
at ~8–9 KB, so a 3 KB icon is normal and not a warning sign.

## Icons cost nothing

`unit_abilities_tables.icon_name` is a bare filename resolving to
`ui/battle ui/ability_icons/<icon_name>.png`. Vanilla ships **2,399** of them, **101** of those
Chaos Dwarf (`wh3_dlc23_*`), so a custom ability can reuse CA art and needs no new `.png` and no
`texconv` pass. Point `icon_name` at an existing file; do not add one unless the art is genuinely
new.

## Shapes — raised 2026-08-26, see `docs/ABILITIES.md`

**Superseded.** All 30 in `gen_custom_abilities.py` used to be the same shape, cloned from one
vanilla row. They are now spread across **eight** shapes with staged and simultaneous
multi-phase idioms and attribute grants — `docs/ABILITIES.md` carries the donors, the per-shape
field deltas, the two targeting layers and the sign trap. The template they all started from:

```
unit_abilities.type            wh_type_augment
unit_abilities.source_type     active
unit_special_abilities         affect_self=true, always_affect_self=true, effect_range=0
                               targetting_aoe=wh_abilities_generic_buff
                               ai_usage=augment_melee_self, autoresolver_usage=buff_self
phase junction                 target_self=true, target_friends=false, target_enemies=false
phase                          effect_type=positive
```

That is one of **thirty** shapes vanilla uses, not eight — the full distribution is in
`docs/ABILITIES.md` §2. The top of it:

| type | rows | what it is |
|---|---|---|
| `wh_type_augment` | 715 | self/single-target buff — **all we built until 2026-08-26** |
| `wh_type_area_of_augments` | 437 | buff everyone nearby |
| `wh_type_area_of_hexes` | 244 | debuff an area of enemies |
| `wh_type_hex` | 176 | debuff one enemy |
| `wh_type_direct_damage` | 155 | damage |
| `wh_type_vortex` | 134 | needs a `vortex` record |
| `wh_type_bombardment` | 124 | needs a `bombardment` record |
| `wh_type_summon_unit` | 121 | needs `spawned_unit`, `behaviour=summon` |

### The delta for an area augment

From `wh2_dlc09_character_abilities_stay_here_ill_get_help`, a real active area-augment —
these are the fields that differ from our self-buff template:

```
unit_special_abilities
  effect_range = 35            target_friends = true      target_ground = true
  num_effected_friendly_units = -1   (-1 = everyone in range)
  target_intercept_range = 60  passive_aoe = wh_abilities_generic_buff
  ai_usage = augment_melee_morale    autoresolver_usage = buff_unit
  autoresolver_targets = 3     num_uses = 3               (limited, not -1)

special_ability_to_special_ability_phase_junctions
  1 | <ability> | false | true  | false | <ability>            <- the buff, on friends
  1 | <ability> | true  | false | false | <ability>_miscast    <- a SECOND phase on self
```

Note the two junction rows: one ability can drive several phases with different targeting.
That is how a buff-with-a-drawback is built. We used none of it until the 2026-08-26 rework;
`tithe_of_blood` and `tally_of_the_fallen` now do (`docs/ABILITIES.md` §7).

### For a hex (debuff)

`special_ability_phases.effect_type = negative`, `target_enemies = true` on the junction,
`targetting_aoe = wh_abilities_generic_debuff`, `ai_usage = hex_melee` or `hex_melee_area`.
Vanilla's negative phases: 832 of 2,304 (9.0: 921 of 2,526, plus 14 `neutral`).

### Attributes, not just stats

`special_ability_phase_attribute_effects_tables` is `(attribute, phase, attribute_type)` where
`attribute_type` is `positive` (409 rows) or `negative` (42); 452 and 51 in 9.0, and the full
key list is in `docs/ABILITIES.md` §8. It grants a real attribute for
the phase's duration — `causes_fear`, `causes_terror`, `unbreakable`, `immune_to_psychology`,
`fatigue_immune`, `flying`, `invulnerable`, `cannot_die`, `charge_reflection`,
`devastating_flanker`, `expendable`, `force_rally`, `glorious_charge`, `can_block_missiles_360`
and more. **Corrected — we now use seven.** This was true when written (2026-08-25); the
2026-08-26 shapes rework (see the Superseded note above) added
`special_ability_phase_attribute_effects_tables` as a real shape, and the final build ships
seven of the 30 abilities as attribute grants rather than stat bumps. See `docs/ABILITIES.md`
§5 and §7 for which keys and the row count.

### Scaling and passives

- `special_ability_intensity_settings_tables` makes an ability scale with something.
  Armour of Gazrakh scales on `damage_taken`, `linear_multiplier`, max 300.
- A **passive** is `source_type=passive` plus `unit_special_abilities.passive=true`. The
  Rare tier currently takes a generic attribute effect where a real passive would read better.

## What this does not cover

- **Spells**, which are `unit_abilities` plus a projectile/vortex and have **no phase junction
  at all** — `wh3_dlc23_spell_bound_hell_hammer` has zero rows in
  `special_ability_to_special_ability_phase_junctions_tables`. A spell is a different build.
- **Passive** abilities: `source_type=passive` and `unit_special_abilities.passive=true`. The
  vanilla passive twin of the example is `wh3_dlc23_item_passive_armour_of_gazrakh`.
- Army abilities (`army_special_abilities_tables`) and agent abilities.

## Reading vanilla tables at all

**With RPFM shut**, `py tools/read_vanilla_db.py unit_abilities_tables` decodes any table out of
CA's `db.pack` (since 2026-09-24), and `tools/read_vanilla_cache.py` reads the tables already in
`.skilltree_cache`. The MCP route below works too; `rpfm_server` starts itself.

In v1, `global_search` returned zero matches for every pattern tried, including controls that
certainly exist, so it was not a usable route here (its v2 successor `run_search` has not been
retried). What works, in the RPFM 5.3+ API through `tools/rpfm_client.py`:

```python
from rpfm_client import call, ensure_game
ensure_game(deps=True)
call("extract_files", {"source": "game_files",
                       "paths": ["db/unit_abilities_tables/data__"],
                       "destination": out, "as_tsv": True})
```

`table_rows` reads the same table straight back as values, without a file on disk.

One thing bites here: **until the vanilla data is loaded, every `game_files` read returns empty
rather than erroring.** `ensure_game(deps=True)` loads it (~3 s from the on-disk cache) and
rebuilds an outdated cache (`generate_dependencies_cache`, ~85 s) the first time after an RPFM
or game update. Before 5.3 this cost every `py` invocation its own session and its own rebind;
the session is shared now, so a second run usually finds it loaded.
