# How house ancillaries are earned — design options

Written 2026-08-25, after `derpy_chd_house_ancillaries.pack` was built and deployed; counts
refreshed to the 430-item build.

**All four flows below are now built and deployed** — A commissions
(`HANDOFF_20260826_COMMISSION_BUILD.md`), B the binding gamble
(`HANDOFF_20260827_FLOW_B_BINDING.md`), C battle spoils
(`HANDOFF_20260827_FLOW_C_SPOILS.md`), D the house vault
(`HANDOFF_20260827_FLOW_D_VAULT.md`). Every one of the 430 items has a route, and
`ancillaries.randomly_dropped` is **`false` on all 430**: it had been `true` on the 344
non-Uniques, and the engine's post-battle roll was handing them out for free past every flow
(`HANDOFF_20260828_PANEL_CLOCK_AND_DROP_LEAK.md` §2). Read this doc for *why* each flow is
shaped the way it is; read the handoffs for what shipped. The latest change to flow A is
`HANDOFF_20261015_COMMISSION_QUEUE_RECOVERY.md`: a lost dilemma no longer wedges the saved
queue (a stale head is re-offered once, then dropped; `tools/check_commission_queue.py`), and the
Grand casts in 1 turn, not 3. Player-reported cancels are still unexplained.

Every mechanism below was checked against vanilla `db.pack` and CA's own scripting docs.

## The finding: the Dwarfs already have this economy

Two vanilla tables carry it, and both are dominated by Dwarf rows:

| Table | Vanilla rows | What it does |
|---|---|---|
| `ritual_payload_ancillaries_tables` | **274** | a ritual completes → a *named* ancillary is granted. Nearly every row is `wh2_dlc10_dwf_ritual_*` or `wh2_dlc17_dwf_ritual_*` — the Dwarf forge and rune crafting. |
| `ancillary_salvage_resources_tables` | 50 | break an item down → a resource group, chosen by `category` + `min_uniqueness_score` + `campaign_group`. Dwarfs have their own set, `wh2_dlc10_dwf_scrap_*`. |

So "spend resources, get a specific item; scrap the ones you don't want" is not something that
has to be invented. It is a shipped, CA-supported loop, and it already belongs to the race the
Chaos Dwarfs are a variant of. The Chaos Dwarf version writes itself: **the Hell-Forge takes
commissions.**

The rarity bands even reserve a slot for it — `wh_main_anc_group_crafted` at
`uniqueness_score = 199`, one below Unique, and flagged `fusable = false`. Vanilla marks
forge-made items as their own tier.

## The full menu (all verified)

**DB routes**

| Table | Grants on |
|---|---|
| `ritual_payload_ancillaries_tables` | a ritual completing |
| `character_skill_level_to_ancillaries_junctions_tables` | taking a skill — HLL already uses this for its lords' gear (16 lords on 2026-11-23) |
| `technology_nodes_to_ancillaries_junctions_tables` | researching a technology |
| `character_ancillary_quest_ui_details_tables` | a lord reaching a `rank`, optionally `instant`, optionally a quest battle |
| `start_pos_character_ancillaries_tables` | campaign start |
| `ancillaries.randomly_dropped` | random event payloads |
| `ancillary_salvage_resources_tables` | *removal* — the sink, not a source |

**Lua routes** (`cm:`, signatures from `episodic_scripting.html`)

```lua
cm:add_ancillary_to_faction(faction, ancillary_key, suppress_event_feed)
-- into the faction POOL, for any eligible character to equip

cm:force_add_ancillary(character, ancillary_key, force_equip, suppress_event_feed)
-- straight onto a character; force_equip bypasses cooldowns AND pre-conditions

cm:force_remove_ancillary_from_faction(...)
cm:reassign_ancillaries_to_character_of_same_faction(...)
cm:set_non_scripted_ancillaries_disabled(true)   -- curate the whole economy
```

## Recommended: a rarity ladder, one route per tier

> **The salvage sink is dropped — decided 2026-09-17.** It was never built: `ancillary_salvage_resources_tables` has never been in any version of the pack. It is not coming. The 344 non-Uniques already ship `can_be_destroyed = true`, so a player can bin one through the game's own UI; what they do not get is resources back, and that is the whole of what was lost. The menu row above stays because it is a true statement about vanilla, not a plan.

Each tier uses a different system, so nothing competes and every tier feels different.

| Tier | Route | Cost | New tables |
|---|---|---|---|
| **Common** (35) | battle loot + random drops | — | none, already configured |
| **Uncommon** (90) | Hell-Forge commission — a cheap ritual | Labour | rituals + `ritual_payload_ancillaries` |
| **Rare** (130/145) | Hell-Forge commission — an expensive ritual | Labour + Armaments | same set |
| **Unique** (200) | claiming that house's **Tower of Zharr seat** | a seat | `ritual_payload_ancillaries` on the seat's payload, or Lua on `RitualCompletedEvent` |

As built, nothing drops at random: `randomly_dropped` is false on all 430 (see the top). Battle
loot comes from flow C's spoils, which draw from all 344 non-Uniques, not only the Commons.

Why this shape:

- **The Uniques land on the Tower of Zharr**, which is already the mod's centrepiece and
  already grants things through ritual payloads (`ritual_payloads_tables/derpy_chd_toz_annex`).
  Claiming House Khorakk's seat handing you Khorakk's four signature items is a reward the
  player already understands the price of. The listener work is done — the mod already reacts
  to `RitualCompletedEvent`, which is the only event custom ToZ seats raise.
- **The middle tiers reuse the Hell-Forge fiction** and the two pooled resources the mod
  already runs on. It is the Dwarf forge with the serial numbers filed off, which is exactly
  what a Chaos Dwarf forge should be.
- **Commons stay random**, so there is always background churn.

## The wrinkle worth knowing before building

> **Superseded 2026-08-25.** Gating moved from a faction key to the subculture
> `wh3_dlc23_sc_chd_chaos_dwarfs`, so every Chaos Dwarf faction can already hold every item
> and the hard gate below no longer bites. The trophy mechanic it motivates is still worth
> building for flavour — it is just no longer *required* for access. See
> `docs/sessions/HANDOFF_20260825_ANCILLARY_ACQUISITION.md`.

`faction_set` was a **hard gate**. Each of the 400 items is bound to exactly one set, and while
that set named a house's faction a House of Khorakk player could only ever roll Khorakk's
items. That is correct for crafting — you commission from your own forge — but it meant
**there was no DB route to acquiring another house's gear.**

That was not a problem; it is the best mechanic in the design:

> **Take it off the body.** Beat a rival house's lord and their item is yours.

`cm:force_add_ancillary(character, key, true, false)` bypasses pre-conditions, `faction_set`
included. The items already ship with `can_be_stolen = true` on everything below Unique, and
`false` on the Uniques — so a house's signature gear can never be looted, only earned at its
Tower seat, while its lesser gear circulates through conquest. That split already exists in
the data; it just needs the listener.

It also gives the ten houses a reason to be interesting to a player who is not one of them.

## Cheaper alternatives, if the ritual set is too much work

- **Technology unlocks** — `technology_nodes_to_ancillaries_junctions_tables`, one row per
  item, no rituals, no Lua. Weakest fiction, smallest build.
- **Lord rank** — `character_ancillary_quest_ui_details_tables` (`agent_subtype`, `rank`).
  Good for the legendary lords, useless for the houses, since it keys on a lord not a faction.
- **Pure Lua** — one listener, `cm:add_ancillary_to_faction` on whatever trigger you like.
  Fastest to prototype, and the only route that can ignore `faction_set`.

## Do not

- Do not set a `uniqueness_score` outside a band in
  `ancillary_uniqueness_groupings_tables` — see `Modding Files/templates/ancillary/README.md`.
  If crafted items get their own tier, **199** is the value, not "somewhere near 200".
- Do not gate acquisition on `is_new_game()`. Recruitment-style locks that only run on a new
  campaign silently do nothing on an existing save — the same trap recorded for building
  recruitment.
- Do not assume a ritual raises `RitualStartedEvent`. Custom Tower of Zharr seats raise
  **only** `RitualCompletedEvent`.
