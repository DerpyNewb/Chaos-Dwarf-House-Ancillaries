# Rituals and rites in WH3

Everything settled about `rituals_tables`, the rites panel and the campaign-bar rites button,
consolidated out of thirteen dated handoffs and confirmed against the vanilla tables. Where a fact
was measured in game rather than read out of a table, it says so.

**The worked example** is the Chaos Dwarf **Hell-Forge commissions**: four `STANDARD_RITUAL`
rites priced in two pooled resources that fire dilemmas granting house ancillaries. Generator:
`tools/gen_commission_dilemmas.py`. Packed by `tools/import_house_ancillaries.py` into
`derpy_chd_house_ancillaries.pack`. Nothing in this doc is theoretical — it all ships.

Rituals are also how **Tower of Zharr seats** work; that build has its own doc,
[`TOWER_OF_ZHARR_CUSTOM_SEATS.md`](TOWER_OF_ZHARR_CUSTOM_SEATS.md), and the two overlap only
in the tables below. The Hell-Forge unit caps are a third ritual family —
[`HELLFORGE_UNIT_CAPS.md`](HELLFORGE_UNIT_CAPS.md).

Vanilla counts in this doc come from `.skilltree_cache/*.json` via
`tools/read_vanilla_cache.py`, readable **with RPFM closed**. The table counts were re-read on
2026-11-23 from the cache as refreshed on 2026-11-03.

---

## 1. The tables

Vanilla ships **1,473 rituals** across **186 categories** (read off `db.pack` with
`tools/read_vanilla_db.py` 2026-11-23; 1,470 across 187 under 9.0 on 2026-10-09; 8.x had 1,326
across 184).

| Table | Ver. used | What it is |
|---|---|---|
| `rituals_tables` | **4** | the rite itself — cast, cooldown, category, icon, price pointer |
| `campaign_group_rituals_tables` | 1 | **which factions can see it.** Not optional — see §3 |
| `ritual_payloads_tables` | 0 | what completing it does; 1,497 rows, about one per ritual |
| `ritual_payload_*_tables` | 0 | the payload's parts: `_ancillaries`, `_basic_components`, `_trigger_dilemmas` |
| `ritual_payload_effect_bundles_tables` | **2** | 9.0 bumped it from 1, adding `scale_effects_by_ritual_uses`; an old fragment needs `update_table` |
| `resource_costs_tables` | 0 | a price record; `treasury_cost` is the gold half |
| `resource_cost_pooled_resource_junctions_tables` | 1 | the pooled-resource half, **N rows per price** |
| `ritual_categories_tables` | — | vanilla only; `group`, `refund_on_cancel`, `trigger_events` |
| `effect_bonus_value_ritual_junctions_tables` | — | only for rites whose price is modified by effects (ToZ seats) |

**Use vanilla's version, not `max(schema)`.** The schema also carries `rituals` v15 and
`dilemmas` v5; v5 of `dilemmas` is *missing* `override_icon` and `is_large_dilemma`. Same trap
as `ancillaries_tables` v0 vs v18.

`rituals_tables` v4 columns, in order:

```
key · cast_time · completion_payload · cooldown_time · category · slave_cost ·
global_cooldown_time · start_payload · icon · failure_cooldown_time · required_resources ·
expended_resources · target · target_expended_resources · target_required_resources ·
target_cooldown · target_category_cooldown · effects_while_performing · custom_cost_id ·
on_trigger_vo_event · flags · self_payload · percentage_cost_increase_per_use · sort_order ·
influence_cost · max_times_cost_can_increase
```

If a rite fires a dilemma, add the dilemma set —
[`HANDOFF_20260826_ANCILLARY_DILEMMAS.md`](sessions/HANDOFF_20260826_ANCILLARY_DILEMMAS.md) §"The
dilemma tables" has the schemas; `dilemmas` v3, `cdir_events_dilemma_choice_details` v4.

---

## 2. `STANDARD_RITUAL` brings its own button and panel — for free

This is the single most useful fact here. `hud_campaign.twui.xml` gates the campaign-bar rites
button on

```
CanPerformRituals
  && IsScriptLockActive("hide_rituals_button") == false
  && UnlockableRitualList.Filter(RitualContext.Category == "STANDARD_RITUAL").Size > 0
```

and `rituals_panel.twui.xml` lists exactly `RitualList("STANDARD_RITUAL")`.

So **a `STANDARD_RITUAL` rite registered to a campaign group a faction belongs to gives that
faction CA's rites button and CA's rites panel with no `.twui.xml` at all.** For a race with no
vanilla rites (Chaos Dwarfs), the button simply appears.

It also **dodges the Hell-Forge category ceiling** — only one modded Hell-Forge upgrades
category can exist across a load order ([`HELLFORGE_UNIT_CAPS.md`](HELLFORGE_UNIT_CAPS.md) §10),
and `STANDARD_RITUAL` has no such limit.

The cost: the panel is **shared**. Any other mod adding a `STANDARD_RITUAL` rite to the same
group appears alongside yours, and a mod that sets the `hide_rituals_button` script lock hides
all of it.

The `STANDARD_RITUAL` category row, verbatim:

```
id=STANDARD_RITUAL  trigger_events=False  needs_tracking=False  refund_on_cancel=True
active_cooldown_can_be_increased=False  group=""  sort_order=0
```

**`trigger_events=False` does not gate the script events.** Only 33 of 214 categories set it
and `STANDARD_RITUAL` is not one — yet `RitualCompletedEvent` demonstrably fires for the
commissions. `needs_tracking` is set on exactly three categories, all `cast_time 0`, so it is
not about cast time either.

---

## 3. Registration — the silent-disable trap

**A ritual with no `campaign_group_rituals` row is present-but-disabled forever.** It renders,
it prices, the click does nothing, and there is no error anywhere. Probe it with
`faction:rituals():ritual_status(key)` against a known-good vanilla control.

For Chaos Dwarfs the group is CA's `wh3_dlc23_feature_chaos_dwarfs`, bound by
`campaign_group_member_criteria_cultures` to culture `wh3_dlc23_chd_chaos_dwarfs` — **culture,
not faction**, so every CHD faction (CA's and the mod's `cr_chd_*` houses) is already a member
and no membership table is needed.

Row shape: `campaign_group · ritual · unlock_mission · unlock_turn · initially_unlocked`.

There are **two independent "off" flags** and they are easy to confuse:

| Flag | Set by | Reads back as |
|---|---|---|
| `disabled` | absence of a `campaign_group_rituals` row, and other DB gaps | `ritual_status():disabled()` |
| `script_locked` | `cm:lock_ritual` | `ritual_status():script_locked()` |

A seat reading `disabled = false` can still silently refuse the click because it is
script-locked, and vice versa.

---

## 4. Pricing

`rituals.expended_resources` points at a `resource_costs` row. Gold lives on that row
(`treasury_cost`); every pooled resource is a **junction row** pointing back at it.

**One `resource_costs` row takes as many junction rows as you like** — 254 vanilla price
records already carry more than one. A two-resource price is one `resource_costs` row and two
`resource_cost_pooled_resource_junctions` rows. No id gymnastics.

```
amount · pooled_resource_factor · resource_cost · context · ui_resource_transaction_pooled_resource
  -100   wh3_dlc23_chd_armaments_hellforge   derpy_chd_commission_lesser_cost   absolute   default
```

Four traps, each of which has cost a build:

**a. `pooled_resource_factor` here is a `pooled_resource_factor_junctions.unique_id`, not a
`pooled_resource_factors.key`.** `wh3_dlc23_chd_armaments_hellforge` is the *junction*;
`wh3_dlc23_chd_hellforge` is the *factor* it wraps. The Lua side
(`payload_builder:faction_pooled_resource_transaction`) takes the **factor** instead. Same
concept, two names, and neither errors on the other.

**b. Check `minimum`/`maximum` on the junction.** A max of 0 is spend-only and clamps any
refund through it to nothing, silently; a min of 0 is gain-only and clamps a cost.

**c. Resource scope must be FACTION.** A `FACTION_PROVINCE` pool reads "insufficient funds"
forever on a ritual and the cost tooltip falls back to a placeholder. For Chaos Dwarfs:

| FACTION (usable) | FACTION_PROVINCE (not usable) |
|---|---|
| `wh3_dlc23_chd_armaments`, `wh3_dlc23_chd_raw_materials`, `wh3_dlc23_chd_conclave_influence`, `wh3_dlc23_chd_labour_global_temp` | `wh3_dlc23_chd_labour`, `wh3_dlc23_chd_workload`, `wh3_dlc23_chd_efficiency` |

**d. `rituals.slave_cost` is CA's generic slaves pool** — a Dark Elf / Norsca / Vampire Coast
mechanic. It is not reachable from any Chaos Dwarf resource. It reads as a CHD price because
Chaos Dwarfs obviously *use* slaves; flavour agreeing with a mechanic is not the mechanic
existing. Setting it charges another race's resource and shows a price against a pool the
player has no bar for.

**`ui_resource_transaction_pooled_resource` is not a UI slot selector.** 70 vanilla
`resource_costs` pair a `default` row with a `secondary` one (Khorne soul initiatives), and the
string `secondary` appears in **no** pooled-resource expression anywhere in `ui3.pack`. It does
not pick which price the card draws — see §7.

**`can_afford_resource_cost(<resource_costs key>)` answers ONE boolean for the whole row.** It
never says *which* resource is short, so on a two-resource price it cannot drive a per-slot red
state — painting both slots from it reddens Raw Materials on a card the player holds three times
the Raw Materials for. The per-resource read is
`faction:pooled_resource_manager():resource(<pooled_resource key>):value()`, compared against the
price the generator already wrote.

---

## 5. Timing, and the one-in-flight rule

**Every one of the 52 vanilla `STANDARD_RITUAL` rows is `cast_time = 0`.** The only non-zero
cast times in the entire game are `WORLDROOTS_HEALING` (10 rows), `MOTHERLAND_RITUAL` (8),
`GREAT_GAME_1/2/4` (2/2/2), `WAAAGH_RITUAL` (1) and `BLACK_ARK_TELEPORT` (1) — none of them
drawn by the rites panel. So a cast time on a rite is off CA's beaten path, and §7 is the
price of that.

### One ritual in flight per faction — measured, not inferred

**A faction can hold exactly one ritual with a cast time at a time. Performing a second
silently kills the first, with no event, no refund message and no UI hint.**

The panel XML reads as though rituals are concurrent — `CanPerformRitual` and `IsActive` are
per-ritual, and `ritual_categories.group` (the shared-cooldown grouping) is empty for
`STANDARD_RITUAL`. That inference was wrong. Observed with four commissions (cast 2/3/4/5) all
performed on turn 1 by one faction:

- all four raised `RitualStartedEvent` — every Perform was accepted;
- only the **last-started** one ever completed;
- the next one due raised no `RitualCompletedEvent` at all;
- at turn 4, `faction:rituals():active_rituals():num_items()` was **0**, with 5,000 Armaments in
  the bank, so nothing was refused for cost.

**A second Perform *replaces* the first — settled.** `RitualCancelledEvent` for the old rite and
`RitualStartedEvent` for the new one land in the **same tick**, and the new cast restarts from
zero:

```
<365.5s>  wh3_dlc23_chd_zhatan CANCELLED derpy_chd_commission_lesser
<365.5s>  wh3_dlc23_chd_zhatan started  derpy_chd_commission_lesser - 2 turns, due turn 14
```

So the click is not eaten in silence after all: it is a cancel the player never sees, and the
cancel *does* raise an event to hang a self-heal on. `STANDARD_RITUAL` carries
`refund_on_cancel = true`, so the killed rites' cost *should* come back — unverified.

### The two ways to live with it

1. **`cast_time 0` + `cooldown_time`** — what all 52 vanilla rows do. Nothing below applies.
   (The commissions themselves moved the per-tier wait off `cast_time` to `cooldown_time` on
   2026-08-30 (see the correction at the end of Ceiling 3), but they still run a nonzero
   `cast_time`, never 0, specifically to keep raising `RitualStartedEvent` for this locking
   rule to hang on: lesser 1, greater 1, master 2, grand 1. The Grand was 3 until
   2026-10-15, when it was cut to 1 to shrink the window a cancel can land in; see "What does
   not displace a commission" below. `cast_time 0` rituals raise only `RitualCompletedEvent`
   and never enter this problem at all.)
2. **Lock all of them** while one runs — siblings *and* the rite in flight — so the panel
   refuses the click instead of eating it. That is what the commissions do, and it costs a
   reason line on every card, which §7 ceiling 4 writes back.

Locking, done right:

```lua
-- cm:lock_ritual(faction, key)              takes a faction INTERFACE, no duration
-- cm:unlock_ritual(faction, key, duration)  takes one; 0 means indefinitely
```

- On `RitualStartedEvent`, lock **all of them, the one just started included** — the new rite may not
  be in `active_rituals()` yet when the event fires, so drive it from the event's own key.
  Sparing the running rite so its card would not read as locked leaves **its own Perform button
  lit**, and a second click on a running commission is the exact input that kills it (above).
  Its card says what is happening in text instead (§7, ceiling 4).
- **Locking a ritual already under way does not cancel it.** CA's own eltharion pre-claim idiom
  performs a ritual and re-locks it in the same callback, and it still completes.
- On `RitualCancelledEvent`, a **blanket unlock is wrong**: if the cancel is the engine dropping
  rite A because rite B was just started, B is still in flight. Re-derive instead — lock
  everything except whatever `active_rituals()` reports. Idempotent, and right in both cases.
- Add the same re-derive on `FactionTurnStart`. A lock left behind by a rite that died without
  an event shuts that faction out permanently and a player cannot clear one.
- Guard the accessor: `faction:rituals()` returns a **null interface** for factions with no
  ritual manager (rogue armies, intervention factions), and a WH3 null interface carries **only
  `is_null_interface()`** — every other method is nil on it. `r:ritual_status(k)` on one is
  `attempt to call method 'ritual_status' (a nil value)`, about one dispatch per turn pass out
  of ~335 factions, and **an erroring listener condition takes the listener out for that
  dispatch**, so the self-heal silently never runs.

### What does not displace a commission (measured 2026-10-15 in 2,027 script logs)

The rule above is about a second ritual with a cast time. Two things that look like they
should break it do not:

- CA's Tower of Zharr performs a ritual on the player every few turns. The t2 sorcery and
  t2 military seats `cm:perform_ritual` a random Hell-Forge unit cap each (every 4 turns per seat,
  `wh3_dlc23_campaign_chd_tower_of_zharr.lua:329-360`). In `script_log_150926_1745.txt` that fired
  at turn 58 start while a Grand (cast 3) started on turn 56 was in flight, and the Grand still
  delivered at turn 59. `cast_time 0` rituals complete on the spot and never become the ritual
  in flight. (`zzz_derpy_guilds.lua` near line 4236 still carries a comment saying the opposite;
  it is wrong, and was written from this document before the measurement.)
- A Tower seat claim, a vault dilemma and both cooldown techs (Grand cooldown 3, equal to its
  then cast of 3) overlapped that same Grand without cancelling it.

Every commission that reached its due turn in those logs delivered its dilemma; the only
`CANCELLED` line ever logged is the 2026-08-27 double-perform. Players reported the Grand
"cancelled twice" on 2026-10-12 with no logs, and no cause was found. No commission has been
performed in any log since 2026-09-17, before patch 9.0 and the 2026-10-09 patch. The `CANCELLED`
log line now carries the turn number. The Grand was cut from cast 3 to 1 as a hedge, not a fix.

### The dilemma queue, and how one lost dilemma used to end it

Completions go into `QUEUE[faction name]`, saved with the game, and `offer()` puts up only the
head; `DilemmaChoiceMadeEvent` on a commission key or the binding drops the head and offers the
next. `push()` offers a rite only when it lands at the head, so before 2026-10-15 one dilemma
that never drew, or whose answer never reached the drain, shut every later commission out for the
rest of the campaign and logged nothing. A header comment promised the queue "stalls until the
next completion"; it never recovered at all.

`reoffer_stale_head` now runs on the human player's `FactionTurnStart`. `LAUNCHED[faction]`
(saved) records the turn the head went up. A head left from an earlier turn is offered once
more; if that one is not answered either it is dropped, so a drain that is never reached costs
one repeat dilemma and not one a turn. A `binding` head with nothing in `PENDING` is dropped, and
a save wedged by the old script (no `LAUNCHED` entry) is unstuck the same way. It assumes a
pending dilemma blocks End Turn, which is why "left from an earlier turn" means "lost". If that
is ever shown false, a pending dilemma could be offered a second time.

`tools/check_commission_queue.py` runs the shipped Lua under Lua 5.1 against a stubbed campaign:
normal commission, lost dilemma, same-turn completion, an old wedged save, an empty gamble. The
pre-fix script fails 6 of its 10 checks; `--selftest` cuts the recovery out and the harness must
fail. It does not prove a dilemma can be lost in the real game, only that the queue used to be
unable to recover from one.

---

## 6. Payloads, and firing a dilemma

`rituals.completion_payload` is a FK to `ritual_payloads`. **It can never be blank** — zero of
1,473 vanilla rituals leave it empty. When the payload is all script-side, use vanilla's
do-nothing record **`empty`**, which 37 vanilla rituals already use.

**A ritual payload may consist solely of a dilemma trigger.** `ritual_payload_trigger_dilemmas`
is two columns (`payload`, `dilemma`) and has 3 vanilla rows; the proof case
(`wh3_dlc24_ritual_cth_mos_balance_faction_gain_doctrine`) has rows in that table and in **no
other** `ritual_payload_*` table. `cdir_events_dilemma_option_junctions` is **not** needed for a
ritual-fired dilemma — it gates `cm:trigger_dilemma` only.

### A `DilemmaChoiceMadeEvent` listener that MATCHES a custom dilemma hard-crashes the game

Before building anything on a **custom** dilemma (`cm:create_dilemma_builder` +
`cm:launch_custom_dilemma_from_builder`), know this: arming a `DilemmaChoiceMadeEvent` listener
whose condition matches it kills the game the moment a choice is clicked.

```
0xc0000005   parameters 0x0 / 0x0   Warhammer3.exe+0x236C1CF
```

Seven crashes, byte-identical, in the Zharr Exchange's Hashut demands. The bisect: with **both**
listeners removed the click was safe; re-arming one with a handler whose body was `end` — an
**empty function** — crashed it exactly as before. It is the *match* that is fatal, not the
handler body, not the payload, not any DB column. Eliminated first, all by measurement: the
`required` flag (crashes at both values), the payload type (a pooled-resource transaction *and*
a `text_display` both crash), a dangling icon path, the pool reaching exactly 0, `ui_image`, and
calling the resolver function directly (clean).

**This is not a cosmetic failure.** A dilemma cannot be dismissed without answering it, so a
fired dilemma you cannot answer bricks the save.

The match is not fatal everywhere: the commission pack matches its own builder dilemmas and does
not crash. `zzz_derpy_chd_commission.lua` arms exactly this listener (`derpy_commission_answered`,
condition `POOLS[context:dilemma()] ~= nil or == BINDING`) and the logs show it reaching its
handler for 25 binding answers (`pushed the binding on` / `broke up`) and 27 `draining queue`
lines (an answer that left another dilemma queued) between 2026-08-28 and 2026-09-15. So whatever
crashed the Exchange's Hashut demands is not "a match on a builder dilemma" alone. Nothing has
been measured on the 9.0 / 2026-10-09 builds, where no commission has run. The Resource
Overhaul's DB-dilemma listener was seen working on 2026-10-11, which says only that
`context:dilemma()` still returns the key string.

Nothing in CA's docs hints at it and no vanilla script listens for
`DilemmaChoiceMadeEvent` on a *scripted* dilemma, so there is no precedent to copy. If you need
a player decision with script-side consequences, the working shape is:

- `cm:show_message_event` for the ask (four tables behind the index — see below),
- a deadline in `cm:set_saved_value`,
- an existing **panel button** for the answer,
- and the penalty applied at turn start if the deadline passes.

Inaction as refusal reads better than a popup anyway: you do not tell a god no, you simply fail
to pay. Full account: `docs/sessions/HANDOFF_20260905_EXCHANGE_OWNERSHIP_STATS.md` §30.

`[[wh3-dilemma-choice-listener-crashes-custom-dilemma]]`

### But if the player must *see* what a choice gives, do not use the DB route

The dilemma panel draws `template_payload_ancillary` — rarity frame, icon, item name, full
`edict_tooltip` on hover — only for payload entries the engine knows about **when the panel is
drawn**. So:

- **`random_subpayload` cannot be previewed, and from script it does nothing at all.** CA
  documents it as the engine's native weighted roll, but `cm:apply_payload` returns `false`
  for every argument shape and applies nothing — proven against a control, the *identical*
  `faction_ancillary_gain` lands immediately outside the wrapper
  (`sessions/HANDOFF_20260827_FLOW_B_BINDING.md`, addendum). Do not build on it. Roll with
  `cm:random_number` and apply the winning payload yourself; if the outcome is meant to be
  hidden, hide it with an event-feed message after the fact.
- **`ADD_ANCILLARY` / `RANDOM_ANCILLARY`** is the only DB-side random, and its grammar carries
  no category and no rarity token — all twelve vanilla uses are bare
  `RANDOM_ANCILLARY;TARGET_OWNING_FACTION`.

The previewable shape is roll-then-launch, and it is Lua:

```lua
local dilemma_builder = cm:create_dilemma_builder(dilemma_key)   -- the DB record supplies the buttons
local payload_builder = cm:create_payload()
payload_builder:faction_ancillary_gain(faction, ancillary_key)   -- faction INTERFACE, key string
dilemma_builder:add_choice_payload("FIRST", payload_builder)
payload_builder:clear()                                          -- add_choice_payload copies
cm:launch_custom_dilemma_from_builder(dilemma_builder, faction)
```

CA's own precedent: `script/campaign/main_warhammer/minor_cults/mc_peg_street_pawnshop.lua`.

**Script can never invent a choice.** `cdir_events_dilemma_choices` is a fixed **17-row engine
vocabulary** — `FIRST`…`NINTH`, `CANCEL`, `SCRIPTED_1`…`SCRIPTED_7`. Script decides what a
choice *gives*; the DB decides that it exists, and its label. Choices-per-dilemma across all
1,167 vanilla dilemmas: **2 → 736, 3 → 193, 4 → 211, 5 → 3, 7 → 3, 9 → 1**.

### A line of prose under a button: `text_display`, and the four legal `state` values

A payload entry of type `text_display` **does draw in a dilemma** — it is the way to put a
short line of explanation under a choice button, beside the item card. Two things obscured
this and both are recorded wrong elsewhere:

- CA's `campaign/payload.html` describes `text_display` as being for "the mission panel". It
  is not scoped to one panel; it renders in a dilemma.
- `HANDOFF_20260828_VAULT_PAYOUT_AND_KEY_CHECK.md` §1 concluded a `text_display` payload
  "draws nothing at all" in a dilemma preview. **That conclusion was wrong.** The cause was
  the row's `state`, not the payload type.

`campaign_payload_ui_details_tables.state` has a **fixed four-value vocabulary**, counted over
all 927 vanilla rows:

| `state` | vanilla rows |
|---|---|
| `default` | 578 |
| `positive` | 280 |
| `negative` | 59 |
| `positive_if_value_positive` | 10 |

**Anything else is ignored in silence and the row draws nothing.** The shipped value was
`"text"`, which is not one of the four; changing it to `default` made all four lines appear
with no other edit. There is no error, no log line, and RPFM does not flag it — the column is
a plain string.

Two more properties of this table, both learned the same way:

- It only **styles** a payload that already draws. It never makes one draw. Vanilla has no
  `text_display` row and no `faction_ancillary_gain` row, and both render fine without one.
- `negative` **is** legal (59 vanilla rows use it), contradicting the same handoff's §6.5.

### `cm:show_message_event`'s 6th argument is not a free number

```lua
cm:show_message_event(faction_key, title_key, primary_key, secondary_key, persistent, index)
```

`index` resolves through four tables — miss any of them and the engine logs
`show_message_event() called, showing event for faction [...]` and then **draws nothing at
all**:

```
event_feed_message_events.group    campaign_groups.id
                                   campaign_group_members (group == id)
                                   campaign_group_member_criteria_values.value  == the index
```

- **`0` is not a scripted event type.** The lowest index vanilla uses is 10; the highest is
  1960. `0` is the value most script examples appear to pass, and it renders nothing.
- `persistent` must **agree with the record's `event` column**: `scripted_persistent_event`
  pairs with `true`. CA's own wrapper prints which was used —
  `>> whitelist_event_feed_event_type() called, event_type is <event><target>`.
- Vanilla has 158 scripted event records, and **all 147 that carry an index are ungated** (no
  culture, faction or subculture criteria), so an index *can* simply be borrowed. But every
  record hardcodes an `image` (`tmb/generic`, `cst/faction`…) and there is **no `chd/`
  scripted record**, so borrowing means wearing another race's artwork.

Schema versions, for the four rows a new message needs:
`campaign_groups` v0 `(id)`; `campaign_group_members` v1 `(group, id, priority)`;
`campaign_group_member_criteria_values` v0 `(member, value)`;
`event_feed_message_events` v1 (13 fields).

`cm:show_message_event` takes loc **keys**, not strings, so **no message line can ever name the
item it is about**. Anything the player must be told about a specific item has to be true of
every item the message can fire for.

**`primary_key` is the short subtitle in large type; `secondary_key` is the body in the box.**
Four of our mods had them the other way round until 2026-10-10 (`sessions/PATCH_NOTES_20261010_EVENT_TEXT.md`);
each generator now refuses a subtitle over 36 characters, a subtitle ending in a full stop, or an
empty box.

### Event-feed icons are circular badges, and they live in `ui.pack`

`event_feed_message_events.override_icon` is a **bare filename**, resolved against
**`ui/campaign ui/message_icons/`** — which is in **`ui.pack`**, not `ui2.pack`/`ui3.pack`
(those hold `ui/skins/**`). 70 files are there; the records use 18.

CA's are **74×74**, and every one of them is the same shape: **a circular badge with a metal
ring** — gold for positive and neutral, dark red for negative — with the art running edge to
edge inside the disc. A square silhouette on a transparent background reads as a foreign
object in the feed, which is exactly how the first two shipped.

Extracting them to look at is unreliable: pack index entries are
`<u32 size><u8 flag><path>NUL`, but the size is the **stored** size and the pack may be Lz4 or
Zstd, so matching PNG blobs (signature → `IEND`) by index size lands about 40% of the time.
RPFM MCP `extract_packed_files` on a `GameFiles` folder path returned
`files_extracted_success` with an **empty list**. (Superseded: each stored block is a `u32`
length then a zstd frame, so `tools/read_pack_index.py`'s `read()` plus that unwrap decodes all
70 icons offline, checked 2026-11-23; `tools/export_exchange_icons.py` records the route. RPFM
5.3 renamed `extract_packed_files` to `extract_files`.)

### `dilemmas_tables.ui_image` is a per-culture video, and a bare name is not a fallback

The looping video behind a dilemma panel is `movies/eventpics/<name>.ca_vp8`, in
**`data/movies_ev.pack`** (693 files on 2026-11-23, all uncompressed, so `tools/read_pack_index.py` lists
them with RPFM closed). A `ui_image` written **bare** resolves against the **viewing player's
culture folder** — every one of CA's 42 Chaos Dwarf dilemmas writes `faction`, `politics`,
`convoy_good`, `zharr_boon` and so on, and each of those files exists **only** under
`movies/eventpics/chd/`. A value written **with a folder** (`sla/army_morale_up`,
`all/ai_enters_tzeentch_realm`, `story_panels/sty_pan_belakor_win`) is an exact path, which is
what CA uses when the dilemma can be seen by more than one culture.

So a culture-gated modded dilemma should write the bare name: the whole `chd/` folder is
available to it, 21 files, and nothing has to be shipped.

Vanilla never uses two of the twenty-one on a dilemma, and both are the obvious picks for a
Chaos Dwarf mod — `incidents_tables` is where their meaning is recorded:

| video | what CA fires it on |
|---|---|
| `hell_forge` | `wh3_dlc23_incident_hellforge_items_unlocked` |
| `zharr_temple` | the Tower of Zharr feature unlock, and all three `..._toz_seat_claimed_...` |
| `zharr_boon` | every ToZ **reward** — the three ancillary grants, the 11 unit-cap grants, the tier unlocks |

`all/story_panels/chd_*` (the six Drill and four Petrification panels) are also Chaos Dwarf
art, but they are 14–42 MB narrative cinematics and **every** vanilla row that uses a story
panel also sets `is_large_dilemma`/`is_large_incident` — a different panel layout. The
`chd/` event pics are ~750–810 KB each and are the right shape for a repeating dilemma.

---

---

## 7. The rites panel — five ceilings, and how to lift them without an override

`ui/campaign ui/rituals_panel.twui.xml`, 150KB. **`.twui.xml` is plain text inside `ui3.pack`**,
so a raw byte grep finds any of this with RPFM closed: find the component id, walk back to the
nearest `<?xml` and forward to the next one, and that span is the file. (`ui/skins/**` — the
PNGs — is in **`ui2.pack`**; `ui.pack` has no `ui/skins` at all. `local_en.pack` is Zstd and is
*not* greppable, but `tools/read_vanilla_loc.py` decodes it with RPFM closed.)

Structure: a `<hierarchy>` GUID tree plus a flat `<components>` block. **A component needs an
entry in BOTH, bound by the same `this=` GUID** — miss the hierarchy node and it is valid,
well-formed and never drawn. Names are not unique (`icon`, `portrait`, `button_txt`, `dy_type`
are each defined several times); the GUID is the identity, format 8-4-4-16.

What the panel draws:

| Component | Bound to |
|---|---|
| `dy_title` / `dy_description` | `RitualContext.DisplayName` / `.Description` |
| `dy_gold_cost` · `dy_slaves_cost` · `dy_pooled_resource_cost` | the three cost slots |
| `dy_treasury` · `total_slaves` · `dy_pooled_resource` | the header totals |
| `cooldown_display` | `CooldownUponActivation` — a static number, not a counter |
| `turns_display` | `RitualContext.CompletionPayloadContext.EffectBundleAndDurationPairList.FirstContext.Second` |
| `active` (smoke) | `IsActive` |
| `tx_active` | a literal string, "This ritual is currently active." |
| `button_perform` | inactive on `CanPerformRitual`; click is `Do(Perform, ClosePanel("rituals_panel"))` |
| `dy_unlock_requirements` | **`InvalidRitualReason`** |

### Ceiling 1 — the sort expression has no pooled-resource term

```
UnlockableRitualList("STANDARD_RITUAL")
    .Sort(-RitualContext.ResourceTransactionContext.AbsoluteTreasuryChange
          + RitualContext.SlaveCost, true)
```

Ascending, on gold and slaves only, and the gold term is **negated** so a dearer gold rite sorts
*first*. Pooled resources never touch `AbsoluteTreasuryChange`, so a set of pooled-resource-priced
rites all tie at 0 and draw in arbitrary order.

**`sort_order` is not dead — it was only unmentioned.** `RitualContext.SortOrder` is a live CCO
property that 15 vanilla ritual lists sort on. Chain it on:

```
    .Sort(-…AbsoluteTreasuryChange + …SlaveCost, true).Sort(RitualContext.SortOrder, true)
```

Last call is the primary key, CA's own key survives as the tie-break, and since **49 of the 52
vanilla `STANDARD_RITUAL` rows leave `sort_order` 0** every other race degenerates to exactly
CA's old order. Chained sorts are CA's own idiom, which also means the sort is *assumed* stable —
unverified on another race's panel.

### Ceiling 2 — one pooled resource per card, one in the header

`dy_pooled_resource_cost`, its child `icon`, and the header's `dy_pooled_resource` all read
**`PooledResourceTransactionList.FirstContext`**. So a rite with two pooled costs draws **one
price, one icon, one header total**, and which one is whatever order the engine holds the
junction rows in — four rites from the same generator did not agree with each other. Zero of the
52 vanilla `STANDARD_RITUAL` rows carry more than one pooled cost, so CA never had to care.

No DB column reaches this (§4). A second visible price needs a second widget, and **neither
host container positions it for you** — `cost` and `info_holder` have no `component_type` and
no `sizetocontent`. They are plain containers whose children sit at absolute `offset`, and CA
overflows both deliberately:

| Host | Declared | Child | Offset | Size | Drawn when |
|---|---|---|---|---|---|
| `cost` | 158x21 | `dy_gold_cost` | 0,0 | 78x29 | `AbsoluteTreasuryChange > 0` |
| | | `dy_slaves_cost` | 78,0 | 78x29 | `SlaveCost > 0` |
| | | `dy_pooled_resource_cost` | 78,0 | 80x29 | `PooledResourceTransactionList.IsEmpty == false` |
| `info_holder` | 217x34 | `total_food` | 0,0 | 78x34 | always |
| | | `total_slaves` | 0,0 | 78x34 | any rite has a slave cost |
| | | `dy_treasury` | 93,0 | 115x34 | any rite has a gold cost |
| | | `dy_pooled_resource` | **223,0** | 80x29 | `IsValidContext` |

Two things fall out of that grid. The slaves and pooled slots **share** offset 78,0 — vanilla
never has both — so a rite costing 0 gold and 0 slaves leaves 0,0 and 78,0 both free, which is
exactly where a two-slot replacement goes. And `dy_pooled_resource` sits at **223**, past
`dy_treasury`'s 93+115=208 and outside the container's own declared 217. **A header widget at
0,0 would land on the treasury — for a race that pays gold.** Chaos Dwarf commissions cost 0
gold and 0 slaves, so `total_food` / `total_slaves` (0,0) and `dy_treasury` (93,0) never draw
and the whole left half of the header is empty; the two totals ship at **0,0 and 90,0**, flush
left. CA's own 223,0 slot leaves them floating mid-header. The trade is real — another mod
adding a gold-priced `STANDARD_RITUAL` rite to Chaos Dwarfs would overlap them.

**Every one of those widgets carries a `ContextVisibilitySetter`, and a CCO-driven replacement
needs one too** (a replacement filled from Lua must carry **none** — see "As shipped"). Without it a rite with a single pooled cost draws that price *twice* — `FirstContext`
and `LastContext` are the same context on a one-element list — and a rite with none draws
empty boxes. Gate the always-present slot on `PooledResourceTransactionList.IsEmpty == false`
(CA's own) and the second on `PooledResourceTransactionList.Size > 1`.

Shipped as two files of our own, created into those two containers at runtime — see
"As shipped" below. `tools/check_rite_panel_ui.py` checks all of this with the game shut.

To make *which* resource lands *where* deterministic without hardcoding a race's key, sort the
transaction list — but **`Sort(AbsoluteValue)` comes out DEAREST-FIRST**, measured in game, not
ascending as the name suggests. `…Sort(AbsoluteValue).LastContext` is the **cheapest** and
`.FirstContext` the **dearest**. This reads backwards and is the one thing in the file worth
double-checking before editing. A one-transaction list is unaffected either way.

### Ceiling 3 — no cast countdown exists

Because every vanilla `STANDARD_RITUAL` is `cast_time 0` (§5), CA never built one. The CCO
property is there — **`CcoCampaignRitual.RemainingCastTime`**, Int, no arguments — it is simply
never read.

The free surface is **`turns_display`**: its own visibility callback keeps it hidden while the
completion payload carries no effect bundle, and a script-driven rite's payload is `empty`. So
borrow it on `PanelOpenedCampaign`. Reading which card is which needs one non-obvious fact:

> **A context-list child's component name IS the context id** — `<CCO type><context id>`, e.g.
> `CcoCampaignRitual504derpy_chd_commission_grand`, where 504 is the faction CQI. On these
> children `GetContextObjectId("CcoCampaignRitual")` returns **empty**, so the name is the only
> way in. Two `string.match`es give the context id and the ritual key, and the hidden
> `template_ritual` prototype (which matches neither) falls out for free.

**A second surface, for the pre-commit wait — which the countdown does not cover, since
`RemainingCastTime` only answers while the rite runs.** `cooldown_display`, the small clock on
each card, binds `CooldownUponActivation`, i.e. `rituals.cooldown_time`.

**Superseded 2026-08-30 — do not zero `cooldown_time` any more.** This section originally
described repurposing `cooldown_display` by setting `cooldown_time` to 0 and baking the 2/3/4/5
cast length into it as fake text, because at the time `cast_time` carried the real per-tier wait
and `cooldown_time` was unused. `HANDOFF_20260830_RITE_COOLDOWN_AND_SPOILS.md` then found **a
ritual's `cast_time` cannot be modified by any effect** — `effect_bonus_value_ritual_junctions`
has eleven `bonus_value_id`s over 1,451 vanilla rows (2026-11-23) and none of them touch cast
time — so the
commissions' 2/3/4/5-turn stagger moved from `cast_time` to `cooldown_time` instead: the cast
became short (never 0, so `RitualStartedEvent` still fires, see §5; today it is 1/1/2/1,
lesser/greater/master/grand, from `CAST_TURNS` in the generator), and `cooldown_time` carries
the real wait. `cooldown_display` no longer needs repurposing: it now
shows the genuine cooldown for free.

**The gap that replaced it: `CooldownUponActivation` is the raw `rituals_tables.cooldown_time`
and carries no effect modifier.** A new `cooldown_mod` effect on two CHD industry techs
(Industrial Revolution / Labour Organisation) shortens a commission's real wait — mirroring CA's
own `wh3_dlc23_effect_cooldown_mod_ritual_skull_throne` on two Khorne techs — but the CCO number
does not reflect it, so a card can draw 5 on a rite whose true cooldown is 3. Fixed by
recomputing the discount from `faction:has_technology()` over a list the generator emits from
the same constant that writes the `technology_effects_junction` rows, rather than trusting the
live CCO value. `HANDOFF_20260830_PANEL_TECHS_AND_CAST.md` confirmed this in a live campaign —
one panel-pass log line printed the undiscounted number, then the discounted one seven seconds
later once the tech finished researching. **Confirmed at scale 2026-09-17**: across the September
logs the panel-pass line reads `techs: cost x0.69999998807907, cooldown -2` 19 times, `x0.85 /
cooldown -1` twice, `x1 / cooldown -1` nine times, and `x1 / cooldown 0` — nothing researched — 113
times. Both halves of the recomputation reach the card, and the 2026-08-30 reading that they did
not was a campaign with neither tech researched. `0.69999998807907` for 0.7 is WH3 Lua's float32,
see `[[wh3-lua-is-single-precision-float]]`.

The price side has the identical gap for the identical reason: a `percentage_cost_mod` effect on
two other CHD industry techs (Industrial Security / Unilateral Agreements, −15% each) discounts
the Armaments/Raw-Materials price, and CA's own panel slot binds
`PooledResourceTransactionList.FirstContext` only — no indexed access to that list is attested
anywhere in `rituals_panel.twui.xml` — so the price card recomputes the same way. Open: whether
the discount reaches both resources of a two-resource price; every CA ritual it touches is
priced in exactly one.

Refresh twice (0.1s and 0.5s after the panel opens). **The second pass is not belt and braces —
the first one loses the race about one open in six.** Measured 2026-09-17 over every September
script log: 85 panel opens, 170 passes, 143 that found `context_rituals_list` and 27 that did not.
Every miss is the 0.1s pass, paired 0.4s later with a 0.5s pass that found it
(`script_log_150926_1745.txt`, 1464.7s then 1465.1s), and **not one open in 85 missed both**. So a
`rites panel open but context_rituals_list was not found` line is the early pass doing exactly what
the late pass is there to cover — not a fault to chase. **Display only** — a UI listener runs per
client, so nothing in it may touch game state.

### Ceiling 4 — `cm:lock_ritual` gives the player no reason

`dy_unlock_requirements` is one label bound to `InvalidRitualReason`, and **the header "This
rite cannot be performed:" is inside that string** — no other component in the 150KB carries it,
`tx_frame` has no text of its own, and no loc key is referenced. For a script-locked rite the
reason half comes back empty, so the card renders a dangling colon and there is nothing to hide.
CA's `locked_text` component does not cover it: its gate is the ritual-*chain* lock.

When the panel was overridden this was fixed with an expression. The shipped version is a Lua
gate (`ritual_status(key):script_locked()`, see "As shipped" below); the expression is kept
because it is the only written-down form of the condition:

```
GetIfElse(IsScriptLocked && IsActive == false
          && PlayersFaction.UnlockableRitualList("STANDARD_RITUAL").Any(RitualContext.IsActive),
          "Another rite is already under way.",
          InvalidRitualReason)
```

**`IsScriptLocked` is load-bearing, not decoration.** Without it the condition reads "any rite
of mine is running", which is true on every other race's panel too — and this label has no
visibility gate of its own, so the substitution both *overwrites* a real reason ("not enough
gold") and *paints text onto cards that vanilla left blank*. `CcoCampaignRitual.IsScriptLocked`
is CA's own, and it is the exact case CA has no string for.

Either way, keep the wording race-neutral: this panel is every `STANDARD_RITUAL` race's, and
"another rite" is true of all of them.

**The shipped Lua form is three-way, and the order is load-bearing:**

```lua
if     rk == active                    then RUNNING_TEXT   -- the one in flight
elseif status:script_locked()          then LOCK_TEXT      -- its siblings
elseif status:available() and CAST[rk] then READY_TEXT     -- performable now
end                                                        -- else CA's own red reason
```

The running rite is script-locked too (§5), so testing `script_locked()` first tells players
their own commission is blocked by someone else's. And CA's third string — *"Performing this
rite will instantly grant the above reward."* — is a lie for any rite whose payload is `empty`
and whose reward arrives through a dilemma at the end of the cast, which is why the performable
branch exists at all.

### Ceiling 5 — every word the panel says is CA's, and every one is global

Seven strings, no faction scoping anywhere:

| Component | Source | Value |
|---|---|---|
| `panel_frame > header > tx_header` | `{{tr:rites_header}}` | `Rites` |
| `button_perform > button_txt` | `{{tr:perform_rite_button}}` | `Perform Rite` |
| `action > tx_active` | component text label | `This ritual is currently active.` |
| `tx_frame > dy_unlock_requirements` | CCO `InvalidRitualReason` | dynamic |
| `cooldown_display` | CCO `CooldownUponActivation` + a literal tooltip | `Cooldown duration` |
| `cost > dy_pooled_resource_cost` | `{{tr:rite_pooled_resource_cost}}` | `base pooled resource that should in theory never appear...` |
| campaign bar `button_rituals` | `{{tr:rites_button}}` / `{{tr:rites_button_tooltip}}` | `Rites` / `Perform rites to instantly…` |

**`{{tr:key}}` resolves against `ui_text_replacements`, whose rows live in
`text/db/ui_text_replacements__.loc` inside `local_en.pack`** — PFH5, Release, **Zstd**, so a
byte grep finds nothing; read them with RPFM or with `py tools/read_vanilla_loc.py
ui_text_replacements`, which works with RPFM closed. Overriding one renames the panel for Dark Elves, Lizardmen, Skaven,
Khorne, Tomb Kings, High Elves and Vampire Coast in their own campaigns. Write them at runtime
instead, in a pass that only ever runs for the local faction (§9, the culture gate).

Three limits on doing that:

- **`SetStateText` writes the CURRENT state only.** A component that later switches state reverts
  to CA's text. Of the seven that bites exactly one — `button_txt` flips between `active` and
  `inactive` on affordability — and re-running the pass on every panel open covers it.
  `StateChanged` is the upgrade path.
- **The title plate cannot widen.** `tx_header` is `allowhorizontalresize="false"` *and*
  `allowverticalresize="false"`. Its art (`ui/skins/default/panel_title.png`, 544 wide, 9-sliced
  `margin="0,165,0,165"`) is mostly ornament: only the inner dark area, **~253px**, holds text.
  At `la_gioconda_uppercase` size 18 that is ~11.6px a character — a **~19 character** ceiling —
  and `texthbehaviour="Never split"` means overflow is silent clipping, not a wrap.
  "Hell-Forge Commissions" (22) lost its last letter; "Forge Commissions" (17) fits. Put the long
  name on the campaign-bar button's tooltip, which has no width limit.
- **CA's red reasons are rebuilt by the engine** on `CampaignTreasuryChanged` and
  `PooledResourceTransaction`, so a write over "This rite cannot be performed:" is erased.
  Changing those means a global `.loc` override or reconstructing the reason yourself.

**And check your own clones for CA's placeholders.** The two cost slots in
`derpy_chd_rite_costs.twui.xml` were cloned from `dy_pooled_resource_cost` and carried its
`componentleveltooltip` — so hovering a price read *"base pooled resource that should in theory
never appear..."*. CA never sees that string because no vanilla rite is priced in a pooled
resource. Ours are.

### As shipped: two files of our own, created at runtime — NOT an override

The four ceilings above were first lifted by overriding CA's file — seven edits in 150KB, the
rest byte-identical. **That override is retired.** A `.twui.xml` override is whole-file: it
collides with any other mod that ships the same path (last pack in load order takes all
150KB, not just the edited lines) and has to be re-extracted and re-applied after every patch
that touches the panel. Provenance for the seven edits:
[`HANDOFF_20260826_RITES_PANEL.md`](sessions/HANDOFF_20260826_RITES_PANEL.md) and
[`HANDOFF_20260826_PANEL_POLISH.md`](sessions/HANDOFF_20260826_PANEL_POLISH.md); the file itself
is kept as `rituals_panel.twui.xml.bak_override_20260827` and is not packed.

What ships instead: `ui/campaign ui/derpy_chd_rite_costs.twui.xml` and
`derpy_chd_rite_totals.twui.xml`, both mod-owned names, created into CA's live panel by
`zzz_derpy_chd_commission.lua` on `PanelOpenedCampaign`. The pack also ships a third runtime file,
`derpy_chd_rite_fire.twui.xml`, which draws the embers on the cards and lifts no ceiling.

| Ceiling | Runtime replacement |
|---|---|
| 1 sort | `uicomponent:Adopt(address, insertion_index)` — re-adopt the cards in tier order. The index argument *is* the sort; no expression needed |
| 2 one price / one total | hide CA's `dy_pooled_resource_cost` and `dy_pooled_resource` with `SetVisible(false)`, `CreateComponent` ours in their place. The **header** keeps CA's CCO bindings and is revived with `SetContextObject(cco("CcoCampaignFaction", tostring(faction:command_queue_index())))` — measured working. The **cards** carry no callbacks at all and are filled from Lua (below). Ours sit at 0,0 and 78,0 in `cost`, 0,0 and 90,0 in `info_holder` |
| 3 no countdown | borrow the hidden `turns_display` for the live countdown; `cooldown_display` shows the real `cooldown_time` (the 2/3/4/5 wait moved there 2026-08-30) recomputed against tech discounts, since the live CCO carries no effect modifier |
| 4 no reason on a script-locked rite | `SetStateText` on `dy_unlock_requirements`, three-way: running / locked / performable |
| 5 CA's global wording | `SetStateText` per string, inside the culture gate — never a `.loc` override |

Four rules this depends on, every one of them measured in game:

- **A created component inherits NO context**, and `SetContextObject(cco(type, id))` on the
  wrapper is what revives it — children then inherit from the wrapper. Proven by the header
  totals, which render off `CcoCampaignFaction` and a CQI.
- **But only for a CCO type whose id you can construct.** `cco("CcoCampaignRitual", <the id
  read off the card's own component name>)` renders nothing, and a byte scan of **all 660
  installed packs** finds not one mod that builds a `CcoCampaignRitual` — no attested form to
  copy, and no offline way to probe one. So the card prices are **baked**: they are
  `resource_cost_pooled_resource_junctions` rows `tools/gen_commission_dilemmas.py` writes
  itself, so it writes them into the Lua too and `SetStateText`s them. When you do that,
  strip **every** context callback from the file — a live `ContextTextLabel` re-renders and
  throws the written value away, and an unresolvable `ContextVisibilitySetter` can hide the
  widget outright. Icons go static: `ui/skins/default/icon_chd_armaments.png` and
  `icon_chd_raw_materials.png`, both in **`ui3.pack`**. The red "cannot afford" state is the
  one thing lost, and it comes back **per resource** from
  `faction:pooled_resource_manager():resource(<key>):value()` — never from
  `can_afford_resource_cost`, which is one boolean for the whole row (§4). Write `"standard"`
  on the affordable branch too: the panel recycles these cards between opens, so a slot left
  red from a poorer turn stays red.
- **Hide CA's widget, never write into it.** Its `ContextTextLabel` re-renders on
  `CampaignTreasuryChanged` / `PooledResourceTransaction` and throws a Lua-written value away.
  The one exception is `dy_unlock_requirements`, where a re-render just restores the vanilla
  dangling colon.
- **`root` is the canvas; the component created is root's SINGLE named child.**
  `CreateComponent(name, path)` does not instantiate `root` — it instantiates root's one
  child and gives it the name passed. Every widget nests inside that child; two siblings
  under `root` means the name the Lua asks for is not in the file and **nothing is drawn**.
  CA's `scripted_subtitles.twui.xml`, marthvariantselector's `round_medium_button_toggle` and
  SCM's `thorek_vault_progression_topbar` all have exactly this shape — which is why SCM's
  root can be 1600x900 and still work: root's size is the canvas, not the widget's. Size the
  **wrapper** to the widget, and put positions on its children.

The precedent for the whole idiom is SCM (`!scm_lccp.pack`): 34 `.twui.xml` files, every one a
name it owns, zero CA files overridden — and the one vanilla path in it,
`dlc26_ogre_war_contracts.twui.xml`, appears only as a `get_or_create_component` argument.

### CCO idioms confirmed present in this file

`GetIfElse(cond, "a", "b")` · `&&` and `||` · string literals as `&quot;…&quot;` ·
`PlayersFaction` reachable from a `CcoCampaignRitual` context ·
`UnlockableRitualList("CAT").Any(RitualContext.X)` · `.Filter(...)` · `.Sort(expr, true)`
chained · `AvailableRitualList("CAT").Size` · `StringStartsWith` / `StringContains` /
`StringSubString` · `Format("%d %s", …)`.

The panel's refresh-event vocabulary is six names and **contains no ritual event**:
`CampaignRitualLockStatusChanged`, `CampaignSlavesChanged`, `CampaignTreasuryChanged`,
`CharacterMoveEndAny`, `PooledResourceTransaction`, `SlavesTransferred`.

---

## 8. The campaign-bar button

| Thing | Value |
|---|---|
| Component id | **`button_rituals`** (18 occurrences in `ui3.pack`; none in `ui`/`ui2`) |
| Template | `round_hud_button_toggle` |
| Parent | `hud_campaign > faction_buttons_docker > button_group_management` |
| Glyph | `ui/skins/default/icon_minor_rituals.png`, 63×63 RGBA, **image index 0** |
| Tooltip | `tooltip_text="{{tr:rites_button}}||{{tr:rites_button_tooltip}}"` |

**`||` splits a WH3 tooltip into title and body.** `{{tr:key}}` resolves against
`ui_text_replacements`, loc key `ui_text_replacements_localised_text_<key>` — and overriding
that key changes the button for **every** race, so a `.loc` override is never the answer. Write
it at runtime instead; that only ever touches the local client.

### On a HUD button: write, never read

This is the rule that cost five crashed launches.

```
0xC0000005  params [0x0, 0x0]  ->  a READ of address 0
Warhammer3.exe+0x236C6A3       ->  identical across the dumps
```

**`GetTooltipText` reads the CURRENT STATE's tooltip**, and `button_rituals` carries one on
exactly one of its eleven `<localised_text>` entries — the default. On a live campaign bar the
current state is always one of the other ten, so the read finds a null record and dies with **no
Lua error first**, so no `pcall` catches it and the log simply stops.

**`GetImagePath` dies at the same address, at index 0**, so it is the *getter family* and not
one bad record. Do not probe for an image index — aim `SetImagePath(path, index)` from the
component's `<override_images>` order in `ui3.pack`. Worst case a wrong index reskins a chrome
frame: cosmetic, because it is a write.

`SetTooltipText` and `SetImagePath` are safe. Build the string from the stringtable rather than
reading the component:

```lua
local TR = "ui_text_replacements_localised_text_"
local body = common.get_localised_string(TR .. "rites_button_tooltip")
if not body or body == "" then body = "Perform rites to instantly gain factionwide benefits." end
btn:SetTooltipText(TITLE .. "||" .. body .. "\n\n" .. EXTRA_LINE, true)
btn:SetImagePath(GLYPH, 0)
```

CA documents `SetTooltipText(text, source_string, all_states)`, but the binding also takes
`(text, all_states_boolean)` — which is what 45+ call sites across the installed mods use; it
dispatches on the second argument's type. The text **must already be localised**: a `{{tr:…}}`
template passed through renders its braces.

Rebuilding rather than appending makes the function idempotent for free.

### Where to hang the listener

**`UICreated` fires before the campaign world exists** — roughly 27s before
`FirstTickAfterWorldCreated` — so a `cm:` call there is *"get_local_faction() called before game
has been created"*, once per load. **First tick is no better**: the UI is mid-rebuild and a
native call on a stale component is a hard crash. The UI is also rebuilt after every battle and
is never restored from a save.

What works: register on first tick, act on the local faction's **turn start** — **and on a
panel open too**. Turn start alone means a save loaded mid-turn shows CA's own tooltip and glyph
until the next turn rolls, which reads exactly like the branding having broken. A
`PanelOpenedCampaign` is a guaranteed-live UI where `UICreated` and first tick are not, and it
is the one moment the player is certainly looking at the button.

```lua
cm:add_first_tick_callback(function()
    local me = cm:get_local_faction_name(true)
    core:add_listener("brand", "FactionTurnStart",
        function(context) return context:faction():name() == me end, brand_button, true)
    core:add_listener("brand_panel", "PanelOpenedCampaign", true, brand_button, true)
end)
```

Plus `if not is_uicomponent(btn) then return end` before any native call — `find_uicomponent`
returns a component it never checked is alive, and it returns **`false`, not `nil`**, on failure.
It searches *all* descendants at each step, so a bare `"button_rituals"` is enough.

**Nobody else scripts this button.** Across 660 installed packs: 0 script it, 6 use
`GetTooltipText` at all (each on a component whose current state does have a tooltip), 21 use
`SetTooltipText`.

---

## 9. Script API

### The events

`RitualStartedEvent` · `RitualCompletedEvent` · `RitualCancelledEvent` ·
`RitualsCompletedAndDelayedEvent`.

Context on the first three: `context:ritual():ritual_key()`, `context:ritual():cast_time()`,
`context:performing_faction()`. `RitualCompletedEvent` adds `context:succeeded()`.

`RitualsCompletedAndDelayedEvent` is **not** a concurrency helper — it carries an
`ACTIVE_RITUAL_LIST_SCRIPT_INTERFACE` and exists for the delayed-payload categories
(`ESHIN_RITUAL_DELAYED`).

**Custom Tower of Zharr seats raise only `RitualCompletedEvent`**, never `RitualStartedEvent`.

**9.0 added three more**, all in CA's 9.0 `scripting_doc.html` and none yet used here:
`RitualAboutToStartEvent`, `RitualCooldownOverEvent` and `RitualCategoryCooldownOverEvent`,
plus `cm:apply_ritual_cooldown(faction, ritual, turns)`, `ritual_cooldown_remaining` and
`ritual:ritual_target():get_target_expended_resources()` (the cost actually paid). The cooldown
events are the natural trigger for a "rite ready" feed. CA's worked uses:
`wh3_dlc29_nag_black_pyramid.lua:450-470` (about-to-start and the cost paid) and
`wh3_dlc29_glottkin_rotborne_rituals.lua:796` (cooldown over)
(`sessions/HANDOFF_20260925_UPDATE_9_0_NEW_CAPABILITY.md` §2, which also lists
`CcoCampaignRitual.ScriptRequirements(id)`, a script-supplied lock reason in CA's own panel -
relevant to §7's ceiling 4, untested).

### Interfaces

`ACTIVE_RITUAL_SCRIPT_INTERFACE` members, complete: `ritual_key`, `ritual_chain_key`,
`is_part_of_chain`, `target_faction`, `cast_time`, `cooldown_time`, `expended_resources`,
`slave_cost`, `ritual_sites`, `ritual_category`, `ritual_target`, `characters_who_performed`.
**There is no turns-remaining member** — that is CCO-only (§7).

`RITUAL_STATUS_SCRIPT_INTERFACE` members, complete: `is_null_interface`, **`available`**,
`disabled`, `cannot_afford_resource_cost`, `unlock_mission_not_completed`, `chain_locked`,
`prior_chain_stages_incomplete`, `already_completed_in_chain`, `on_cooldown`,
`chain_locked_by_another_faction`, `reaction_constraints_not_met`, `not_enough_slaves`,
`no_available_ritual_sites`, `script_locked`, `war_declaration_required`,
`invalid_performing_characters`, `invalid_target`, `blocked_by_pending_battle`,
`blocked_by_pending_action`. **Use `available()` as the "can be performed right now" gate** —
there is no need to rebuild it out of the negatives.

`FACTION_SCRIPT_INTERFACE` has **no "list my available rituals"**. `faction:rituals()` gives
`active_rituals()` (in-flight only) and `ritual_status(key)` (one known key). Enumeration is
CCO-side only.

**`ritual_status(key)` is NOT a per-faction access probe.** A faction with no access to that
ritual at all still gets a **real** status object back — "not yours" is the `disabled` bit
*inside* it (§3), not a null interface. A gate written as
`ritual_status(key):is_null_interface()` therefore passes for **every faction in the game**;
it shipped that way and rebranded Bretonnia's rites button "Hell-Forge Commissions".
The only null interface here is `faction:rituals()` itself, on a faction with no ritual
manager (rogue armies, intervention factions) — and that one carries **only**
`is_null_interface`, so it must be checked before anything is called through it.

Gate on **culture instead**: the rites hang off a `campaign_group` whose membership criteria
are cultures (§3), so `faction:culture() == "wh3_dlc23_chd_chaos_dwarfs"` *is* "this faction is
in the group that holds the rites" — no probe, no faction-key list, and any Chaos Dwarf faction
another mod adds is covered. Every listener that touches shared UI needs it: the campaign-bar
button is one component shared by every `STANDARD_RITUAL` race.

### Argument-shape conventions CA's docs do not flag

| Takes a faction **interface** | Takes a faction **key string** | Takes a faction **CQI** |
|---|---|---|
| `lock_ritual`, `unlock_ritual`, `*_rituals_in_category` | `perform_ritual`, `force_confederation`, `faction_add_pooled_resource` | `spawn_unique_agent*` |

**`cm:perform_ritual(faction_name, key)` from `wh3_eval` silently no-ops** — it returns without
error and raises no `RitualStartedEvent`. A ritual test has to be set up by clicking Perform.

### Reading a CCO property from Lua

`common.get_context_value(object_id, context_id, function_id)` — the third argument may be an
expression. `common.call_context_command` is its write-side twin.

**It returns NO values — not nil — when the expression does not resolve.** So
`tonumber(common.get_context_value(...))` is a crash (*"bad argument #1 to 'tonumber' (value
expected)"*, Lua's message for zero arguments). Assign through a local first; that collapses "no
values" to a plain nil.

**An unset context object id reads back as `""`, not nil, and `""` is truthy in Lua.** Every
context-id guard needs `if not cco or cco == "" then`.

**One Lua runtime error inside `wh3_eval` wedges the WH3 MCP bridge for the rest of the game
session** — every later command, `ping` included, fails to parse. Only a game restart clears it,
and the bridge has no frontend half to get back in with. Budget one clean eval per idea.

---

## 10. Checklist for a new rite

1. `rituals` row — v4, category `STANDARD_RITUAL`, `completion_payload` = `empty` if the payload
   is script-side, `cast_time 0` unless you are ready for §5.
2. `campaign_group_rituals` row, or it is disabled forever with no error (§3).
3. `resource_costs` row + one `resource_cost_pooled_resource_junctions` row per resource; check
   the junction's min/max and the resource's scope (§4). Leave `slave_cost` 0.
4. `ritual_payloads` row for whatever `completion_payload` names — vanilla's `empty` needs none.
5. Loc: `rituals_display_name_<key>`, `rituals_description_<key>`.
6. Icon path **lowercase** — since 6.1 an uppercase character anywhere in a pack path crashes
   the game. The DB `icon` value and the in-pack index entry should be byte-identical.
   The panel's icon slot is **310×310 and its `<imagemetrics>` match the state exactly**, so the
   image is *stretched* square — a landscape source arrives distorted. Square-pad onto a
   transparent canvas first. (CA ships no Hashut-named UI art at all; the bull skull is
   `ui/skins/default/dlc23_tower_of_zharr/top_tier_bull_head.png`, 1099×834.)
7. If it fires a dilemma: `dilemmas` (v3, `generate = false` or the campaign director rolls it
   unprompted), `cdir_events_dilemma_choice_details` (v4, one row per choice), and the loc keys —
   `cdir_events_dilemma_choice_details_localised_choice_label_<dilemma><CHOICE>`, **no separator
   between the dilemma key and the choice key**.
8. Verify every non-FK string against vanilla. Keys fail silently forever.

---

## 11. Open

1. **Sort stability is assumed, not proven.** If CCO's `Sort` is unstable, chaining `SortOrder`
   costs every *other* race their gold ordering. Check a Tomb Kings or Dark Elf rites panel.
2. **Does `refund_on_cancel` actually pay out?** Now a one-move test: perform a second rite and
   watch the resource total across the cancel (§5).
3. **The turns-remaining countdown has never been seen drawing a number.** The component-name
   shape is confirmed live; the remaining unknown is only whether `RemainingCastTime` reads back
   through `common.get_context_value`.
4. **The perform button's label could revert on a state flip** (§7, ceiling 5). Never observed;
   left unfixed by choice.

---

## Sources

| Doc | What it adds |
|---|---|
| [`sessions/HANDOFF_20260826_ANCILLARY_DILEMMAS.md`](sessions/HANDOFF_20260826_ANCILLARY_DILEMMAS.md) | the dilemma table schemas, the four-flow design |
| [`sessions/HANDOFF_20260826_COMMISSION_BUILD.md`](sessions/HANDOFF_20260826_COMMISSION_BUILD.md) | flow A built; loc-key patterns; the preview addendum |
| [`sessions/HANDOFF_20260826_COMMISSION_REFUND.md`](sessions/HANDOFF_20260826_COMMISSION_REFUND.md) | the payload-builder factor traps; the eighth choice |
| [`sessions/HANDOFF_20260826_COMMISSION_QUEUE.md`](sessions/HANDOFF_20260826_COMMISSION_QUEUE.md) | one-in-flight, the queue, `turns_display`, the CCO traps |
| [`sessions/HANDOFF_20260826_FLOWS_BCD.md`](sessions/HANDOFF_20260826_FLOWS_BCD.md) | the null-interface fault; `random_subpayload` cannot preview |
| [`sessions/HANDOFF_20260826_COMMISSION_COSTS.md`](sessions/HANDOFF_20260826_COMMISSION_COSTS.md) | `slave_cost` is the wrong pool; what each rite rolls |
| [`sessions/HANDOFF_20260826_RITES_BUTTON.md`](sessions/HANDOFF_20260826_RITES_BUTTON.md) | `button_rituals`, the getter crashes, the 660-pack survey |
| [`sessions/HANDOFF_20260826_RITES_PANEL.md`](sessions/HANDOFF_20260826_RITES_PANEL.md) | the override — edits 1–6 |
| [`sessions/HANDOFF_20260826_PANEL_POLISH.md`](sessions/HANDOFF_20260826_PANEL_POLISH.md) | edit 7, the blank reason |
| [`sessions/HANDOFF_20260827_PANEL_MIGRATION.md`](sessions/HANDOFF_20260827_PANEL_MIGRATION.md) | the override retired; runtime-created files; the culture gate |
| [`sessions/HANDOFF_20260827_COMMISSION_PANEL_UX.md`](sessions/HANDOFF_20260827_COMMISSION_PANEL_UX.md) | the panel's wording, the title-plate ceiling, replace-on-start proven |
| [`sessions/HANDOFF_20260827_FLOW_B_BINDING.md`](sessions/HANDOFF_20260827_FLOW_B_BINDING.md) | `random_subpayload` is inert from script; `ancillary_loss` is character-only |
| [`sessions/HANDOFF_20260828_VAULT_PAYOUT_AND_KEY_CHECK.md`](sessions/HANDOFF_20260828_VAULT_PAYOUT_AND_KEY_CHECK.md) | the duplicate-key check — and read its §1 correction box, not its original §1 |
| [`sessions/HANDOFF_20260828_PANEL_CLOCK_AND_DROP_LEAK.md`](sessions/HANDOFF_20260828_PANEL_CLOCK_AND_DROP_LEAK.md) | the `state` vocabulary, `show_message_event`'s index, the feed icons |
| [`sessions/HANDOFF_20260830_RITE_COOLDOWN_AND_SPOILS.md`](sessions/HANDOFF_20260830_RITE_COOLDOWN_AND_SPOILS.md) | the 2/3/4/5 stagger moves from `cast_time` to `cooldown_time`; cast_time cannot be modified by any effect; the `cooldown_mod`/`percentage_cost_mod` tech discounts |
| [`sessions/HANDOFF_20260830_PANEL_TECHS_AND_CAST.md`](sessions/HANDOFF_20260830_PANEL_TECHS_AND_CAST.md) | the four tech effects confirmed live; `CooldownUponActivation` carries no effect modifier |
| [`sessions/HANDOFF_20261015_COMMISSION_QUEUE_RECOVERY.md`](sessions/HANDOFF_20261015_COMMISSION_QUEUE_RECOVERY.md) | the queue could not recover from a lost dilemma (fixed); the Grand cast 3 -> 1; what the logs rule out; the cancels still unexplained |
| [`TOWER_OF_ZHARR_CUSTOM_SEATS.md`](TOWER_OF_ZHARR_CUSTOM_SEATS.md) | the other ritual family — seats, tiers, the 11 tables |
| [`HELLFORGE_UNIT_CAPS.md`](HELLFORGE_UNIT_CAPS.md) | the third — `<ritual>_cost_mod`, the category ceiling |
