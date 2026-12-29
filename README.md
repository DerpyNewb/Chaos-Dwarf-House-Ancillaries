# Chaos Dwarf House Ancillaries

430 pieces of equipment for the Chaos Dwarf houses of *Total War: WARHAMMER III*, and four
campaign routes that earn them. Built in the game's own extension surface - DB tables, Lua 5.1
and CA's `.twui.xml` UI layer - with no engine access, no decompiler and no official API beyond
CA's published script reference. It ships in-game as `derpy_chd_house_ancillaries`.

Vanilla hands out ancillaries by a post-battle dice roll and little else. This mod gives each
house its own treasury and four ways to open it:

- **Commission a Work.** Four rites on the game's own rites panel - Order the Slag-Forges, the
  Black Anvils, the Daemonsmiths, and Wake the Great Furnace. Pay in Armaments, wait, and the
  forge lays out seven pieces for you to take one. A better piece than you paid for is possible.
- **The binding.** A gamble. Push the ritual further for a better piece, or walk away with less
  than you started with.
- **Spoils.** Beat a lord of one of the fourteen attributed houses and take something he was
  carrying. Certain against a legendary lord, even money against a generic one.
- **The vault.** Claim a seat on the Tower of Zharr and the annexed house opens its vault. This
  is the only route to the 86 Unique pieces, and where a house has nothing left to give, it pays
  in gold instead.

The ladder changes in *kind*, not just in size. A Rare piece adds a battle attribute; the second
Rare adds a passive or a contact effect on the wielder's attacks; a Unique carries a clickable
battle ability. **60% of the 430 carry a non-stat effect**, including **30 custom battle
abilities** written for this mod rather than borrowed from vanilla.

Design reasoning: **[docs/ANCILLARY_ACQUISITION_DESIGN.md](docs/ANCILLARY_ACQUISITION_DESIGN.md)**.

---

## What's here

| | |
|---|---:|
| Python generators and checks (`tools/`) | 9,192 lines |
| Campaign + settings Lua (`Modding Files/pack/script/`) | 3,587 lines |
| UI layouts (`.twui.xml`) | 987 lines |
| Generated DB tables | 30 tables, 2,636 rows |
| Generated localisation | 1,350 strings |
| Documentation | 84 KB |

Everything under `Modding Files/` is **generated** - the TSVs, the three `.twui.xml` files, the
campaign script and the settings Lua are all outputs, committed so the repo is readable without
running anything.

## Nothing here is hand-authored

430 items across seven equipment slots, times the tables each one touches, is not a spreadsheet
you maintain by hand. One generator owns the item ideas as editable Python text, and everything
else falls out of it:

```
tools/gen_house_ancillaries.py      the 430 items, their houses, slots and ladder position
tools/build_house_ancillaries.py    turns them into the ancillary, banner and effect tables
tools/gen_custom_abilities.py       the 30 custom battle abilities - 7 tables each
tools/gen_commission_dilemmas.py    all four flows: rites, dilemmas, spoils, vault, and the campaign Lua
tools/gen_anc_debug_script.py       MCT settings and a debug script - a grant-all switch and 14 per-house toggles
tools/import_house_ancillaries.py   pushes the generated files into a .pack via RPFM
```

So the committed artefacts can be checked against their source:

```
py tools/gen_commission_dilemmas.py    # rewrites the tables and the campaign Lua in place
git diff                               # empty, or the generator and the repo disagree
```

## Testing a mod that has no test framework

Campaign Lua runs inside a closed game. There is no test runner, no assertion library, and a
runtime error inside a listener is dropped silently with no log line. So the checks run outside
the game:

```
py tools/check_commission_queue.py
py tools/check_commission_queue.py --selftest
py tools/check_lua_api.py "Modding Files/pack/script/campaign/mod/zzz_derpy_chd_commission.lua"
py tools/check_lua_undeclared.py
```

`check_commission_queue.py` runs the shipped commission Lua under Lua 5.1 against a stubbed
campaign and reads back what it launched: a normal commission, a dilemma that never drew (offered
again once at the next turn start, then dropped), a save from before that recovery existed, and a
completion on the same turn the head went up. `--selftest` cuts the recovery out and requires the
check to fail. It needs `lua.exe` 5.1 and proves the queue logic, not that the game behaves the
same way.

`check_lua_api.py` indexes CA's own published script reference and flags any `cm:` / `core:` /
`common.` call CA does not document, plus `:` versus `.` separator mistakes.
`check_lua_undeclared.py` exists because an undeclared global in Lua is `nil` rather than an
error - a mistyped generator constant silently disables a whole branch, and `luac -p` passes it.

## What the game actually reports back

The mod logs what it does, and the campaign logs are the only evidence that any of it works.
Measured 2026-09-17 over 653 script logs:

- The technology discount reaches the rites panel: 19 panel refreshes read a 30% price cut and
  two turns off the cooldown, 2 read the halfway step, and 113 read no discount at all because
  neither technology was researched. An earlier session had read that last case as a bug.
- The rites panel is refreshed twice per open, at 0.1s and 0.5s. Across 85 opens the early pass
  failed to find CA's ritual list 27 times, and the late pass never failed once. The second
  refresh is load-bearing, not caution.
- Measured 2026-10-15 over 2,027 script logs: every commission that reached its due turn
  delivered its dilemma, and the only cancel ever logged was a double-perform on 2026-08-27.
  CA's own Tower of Zharr unit-cap rituals, a seat claim and both cooldown technologies all
  overlapped a Grand commission without cancelling it. No commission has been logged since
  2026-09-17, so nothing is measured on the 9.0 or 2026-10-09 builds.
- The vault route ran 61 times. The spoils route checked 163 won battles and never once met one
  of the fourteen attributed houses, so its dice roll is still unobserved.

## Notes for a reader

**Why the odd folder names.** `Modding Files/pack/...` mirrors the layout inside a built `.pack`
one-for-one, and `tools/` sits beside it because that is how the generators resolve paths. The
tree is kept as-is so the scripts here are the same files that build the live mod, not a
re-pathed copy that drifts.

**Running it locally.** The generators need Python 3, and `gen_house_ancillaries.py` needs
`openpyxl` for the design sheet. `gen_commission_dilemmas.py` reads cached vanilla DB tables out
of a gitignored `.skilltree_cache/`, populated from a local game install.
`import_house_ancillaries.py` additionally needs [RPFM](https://github.com/Frodo45127/rpfm) 5.3 or
later, since a `.pack` is a binary container that only RPFM writes. It starts RPFM's server itself. `check_commission_queue.py`
needs neither, only Lua 5.1.

**Two pieces of load-bearing weirdness.** `randomly_dropped` is `false` on all 430 items on
purpose: set it `true` and the engine's own post-battle roll hands out scripted-only pieces for
free, bypassing every flow above. And the rites panel is CA's, not ours - the mod ships three
small `.twui.xml` files and creates them at runtime rather than overriding CA's panel, so it
collides with nothing. [docs/RITUALS.md](docs/RITUALS.md) is the write-up of that panel and
everything it refuses to do.

## Layout

```
tools/
  gen_house_ancillaries.py     the 430 items - the source of truth, as editable text
  build_house_ancillaries.py   emits the ancillary / banner / effect tables
  gen_custom_abilities.py      the 30 custom battle abilities
  gen_commission_dilemmas.py   the four flows, and the campaign Lua that runs them
  gen_anc_debug_script.py      MCT settings and the debug toggles
  import_house_ancillaries.py  pushes the generated files into a .pack via RPFM
  rpfm_client.py               talks to RPFM's server (with rpfm_mcp_bridge.py, which starts it)
  check_commission_queue.py    runs the commission Lua against a stubbed campaign
  anc_effect_scopes.py         generated: 1,150 effect keys and the scope vanilla uses on each
  read_vanilla_cache.py        reads cached vanilla DB tables offline
  read_pack_index.py           lists the contents of any .pack offline
  check_lua_api.py             flags calls CA does not document
  check_lua_undeclared.py      flags globals nothing declares
Modding Files/
  pack/                        1:1 mirror of the in-pack layout (generated)
  source/house_ancillaries/    the generated DB and loc, as TSV
  source/custom_abilities/     the 30 abilities, as TSV
docs/
  ANCILLARY_ACQUISITION_DESIGN.md  why the four routes are shaped the way they are
  CUSTOM_ABILITIES.md              building a battle ability from nothing - the 8 tables
  RITUALS.md                       rites, the rites panel, and its ceilings
```

## Licence

Source is MIT - see [LICENSE](LICENSE). No Creative Assembly or Games Workshop asset is included
in this repository; where a layout names an icon by path, that path points into the player's own
game install. Warhammer and Total War belong to Games Workshop and Creative Assembly
respectively. Unofficial, unaffiliated, non-commercial fan work.
