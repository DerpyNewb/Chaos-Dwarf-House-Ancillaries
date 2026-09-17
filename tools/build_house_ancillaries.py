"""Build importable TSVs for the per-house ancillaries designed in gen_house_ancillaries.py.

    py tools/build_house_ancillaries.py

Writes to Modding Files/source/house_ancillaries/ (source/ is never packed - these are TSVs,
and TSVs are not pack content; RPFM imports them into binary DB fragments).

The rows are split into THREE content fragments plus one shared fragment, so followers,
banners and items can be enabled, edited or dropped independently:

    derpy_chd_house_anc_followers   70 rows  (14 attributions x 5)
    derpy_chd_house_anc_banners     70 rows
    derpy_chd_house_anc_items      290 rows  (weapon + armour + talisman + enchanted_item,
                                              70 each, plus 10 arcane items)
    derpy_chd_house_anc_sets         -       faction_sets + faction_set_items, shared

Each content fragment gets four files:
    db/ancillary_info_tables/<frag>        the parent row - MUST import before ancillaries
    db/ancillaries_tables/<frag>           the item
    db/ancillary_to_effects_tables/<frag>  what it does
    text/db/<frag>.loc                     name + flavour

Gating copies vanilla: one faction_set per house, named in ancillaries.faction_set and bound
through faction_set_items. Vanilla does the same with anc_set_exclusive_chaos_dwarfs (94 rows).
Ours binds the **subculture** wh3_dlc23_sc_chd_chaos_dwarfs rather than a faction key, so the
items exist in every campaign - see the comment on the fsi rows below for why.

A note on the banners: the three lower rungs are ordinary general/banner ancillaries whose
effects are army-scoped (general_to_force_own) and show in the ancillary panel. The top two
(STANDARD_RUNGS in gen_house_ancillaries.py) are real assignable magic standards - they fill
provided_banner and carry NO ancillary_to_effects rows at all, so the panel shows only their
flavour text. Their power lives in banners_tables -> effect_bundles -> the effects junction,
and lands on the unit the banner is handed to. Vanilla does exactly this: 201 of its 206
banner ancillaries have no ancillary_to_effects either.
"""
import io
import os
import zlib

import gen_house_ancillaries as gen

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "Modding Files", "source", "house_ancillaries")

CHD_SUBCULTURE = "wh3_dlc23_sc_chd_chaos_dwarfs"   # every CHD faction shares it

FRAG = "derpy_chd_house_anc_"
SETS_FRAG = FRAG + "sets"
# design slot -> content fragment
FRAG_OF = {"follower": FRAG + "followers", "banner": FRAG + "banners",
           "weapon": FRAG + "items", "armour": FRAG + "items",
           # talismans, enchanted items and arcane items are worn gear like weapon/armour,
           # so they ride the same fragment rather than earning three more of everything.
           "talisman": FRAG + "items", "enchanted_item": FRAG + "items",
           "arcane_item": FRAG + "items"}

# Column order and version are taken from real exported tables, not from max(schema
# version) - for ancillaries_tables WH3 uses v0, and v18 is the trap. See
# Modding Files/templates/ancillary/README.md.
COLUMNS = {
    "ancillary_info_tables": (0, ["ancillary"]),
    "ancillaries_tables": (0, [
        "key", "type", "applies_to", "transferrable", "unique_to_world", "unique_to_faction",
        "precedence", "start_date", "end_date", "avatar_skill", "avatar_special_ability",
        "legendary_item", "mp_exclusive", "is_wife_ancillary", "category", "min_starting_age",
        "max_starting_age", "min_expiry_age", "max_expiry_age", "immortal",
        "provided_bodyguard_unit", "provided_banner", "uniqueness_score",
        "turns_before_swap_allowed", "subcategory", "randomly_dropped", "can_be_stolen",
        "can_be_destroyed", "faction_set"]),
    "ancillary_to_effects_tables": (0, ["ancillary", "effect", "effect_scope", "value"]),
    "faction_sets_tables": (0, ["key"]),
    "faction_set_items_tables": (1, ["id", "culture", "faction", "remove", "set", "subculture"]),
    # the assignable-magic-standard chain
    "banners_tables": (1, ["banner", "effect_bundle"]),
    "banners_permitted_unit_sets_tables": (0, ["banner", "unit_set"]),
    "effect_bundles_tables": (4, [
        "key", "localised_description", "localised_title", "bundle_target", "priority",
        "ui_icon", "is_global_effect", "show_in_3d_space", "owner_only"]),
    "effect_bundles_to_effects_junctions_tables": (3, [
        "effect_bundle_key", "effect_key", "effect_scope", "value", "advancement_stage"]),
}

# Field values every vanilla banner bundle uses: bundle_target=character (243/243),
# priority 1, is_global_effect true, show_in_3d_space false, owner_only true, and
# public_order.png as the icon (190 of 243).
BUNDLE_DEFAULTS = ("character", 1, "public_order.png", "true", "false", "true")
ADVANCEMENT = "start_turn_completed"




def meta(table, frag):
    ver, cols = COLUMNS[table]
    return "\t".join(cols), f"#{table};{ver};db/{table}/{frag}"


def write(path, header, metaline, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    body = "\n".join("\t".join(str(c) for c in r) for r in rows)
    io.open(path, "w", encoding="utf-8", newline="\n").write(
        header + "\n" + metaline + "\n" + (body + "\n" if body else ""))
    return len(rows)


def set_key(faction):
    return "derpy_anc_set_" + faction.replace("cr_chd_", "").replace("wh3_dlc23_chd_", "")


def set_id(key):
    """Deterministic I64 id, in a band well clear of CA's own values."""
    return 770000000 + (zlib.crc32(key.encode()) % 90000000)


def main():
    rows = gen.build()
    buckets = {}
    for r in rows:
        buckets.setdefault(FRAG_OF[r["slot"]], []).append(r)

    written = []
    for frag, items in sorted(buckets.items()):
        info, anc, eff, loc = [], [], [], []
        banners, permitted, bundles, bundle_eff = [], [], [], []
        for r in items:
            unique = r["rarity"] == "Unique"
            info.append([r["akey"]])
            anc.append([
                r["akey"], r["anc_type"], ".",
                str(r["transferrable"]).lower(), "false", "false",
                1, 0, 9999, "", "",
                # legendary_item: false. Vanilla leaves it 0 on every row sampled, and it
                # is the other flag that can pin an item in place.
                "false", "false", "false",
                r["category"], 16, 30, 30, 50, "true",
                "", (r["akey"] if r.get("standard") else ""),   # bodyguard, provided_banner
                r["score"], r["swap"], r["subcategory"],
                # randomly_dropped: FALSE on everything. It was true on the 344 non-Uniques
                # back when the engine's post-battle loot roll WAS their acquisition route.
                # Flows A-D now cover all 430, and a free drop bypasses every one of them -
                # measured 2026-08-28, a legendary lord died and handed over a Common with no
                # house attribution, no 25% roll and no dilemma. That is flow C's whole job.
                "false",                     # randomly_dropped
                str(not unique).lower(),     # can_be_stolen
                str(not unique).lower(),     # can_be_destroyed
                set_key(r["faction"]),
            ])
            if r.get("standard"):
                # 201 of vanilla's 206 banner ancillaries carry no ancillary_to_effects at
                # all - the carrying unit gets everything, through the bundle.
                st = r["standard"]
                banners.append([r["akey"], r["akey"]])
                permitted.append([r["akey"], st["unit_set"]])
                bundles.append([r["akey"], r["description"], r["name"],
                                *BUNDLE_DEFAULTS[:1], BUNDLE_DEFAULTS[1],
                                *BUNDLE_DEFAULTS[2:]])
                for ekey, scope, val in r["effects"]:
                    bundle_eff.append([r["akey"], ekey, scope, f"{float(val):.4f}",
                                       ADVANCEMENT])
                # The bundle's own loc. effect_bundles.localised_title/description are loc
                # SOURCE columns, not display text - without these keys the in-battle banner
                # tooltip has no name. Convention taken from HLL's own
                # effect_bundles_localised_title_derpy_abnagg_lord_trait.
                loc.append([f"effect_bundles_localised_title_{r['akey']}", r["name"], "false"])
                loc.append([f"effect_bundles_localised_description_{r['akey']}",
                            r["description"], "false"])
            else:
                for ekey, scope, val in r["effects"]:
                    eff.append([r["akey"], ekey, scope, f"{float(val):.4f}"])
            loc.append([f"ancillaries_onscreen_name_{r['akey']}", r["name"], "false"])
            # colour_text, NOT explanation_text. Of 400 vanilla ancillaries sampled
            # 2026-08-25, 367 fill ancillaries_colour_text and ZERO fill
            # ancillaries_explanation_text - the panel renders the former. RPFM's
            # generate_missing_loc_data derives the same key from the schema.
            loc.append([f"ancillaries_colour_text_{r['akey']}",
                        r["description"], "false"])

        for table, data in (("ancillary_info_tables", info), ("ancillaries_tables", anc),
                            ("ancillary_to_effects_tables", eff),
                            ("banners_tables", banners),
                            ("banners_permitted_unit_sets_tables", permitted),
                            ("effect_bundles_tables", bundles),
                            ("effect_bundles_to_effects_junctions_tables", bundle_eff)):
            if not data and table not in ("ancillary_info_tables", "ancillaries_tables",
                                          "ancillary_to_effects_tables"):
                continue        # only the banner fragment carries the standard chain
            h, m = meta(table, frag)
            n = write(os.path.join(OUT, f"{table}__{frag}.tsv"), h, m, data)
            written.append((f"{table}/{frag}", n))
        n = write(os.path.join(OUT, f"loc__{frag}.tsv"), "key\ttext\ttooltip",
                  f"#Loc;1;text/db/{frag}.loc", loc)
        written.append((f"text/db/{frag}.loc", n))

    # shared: one faction_set per house, bound to that house's faction
    factions = []
    for r in rows:
        if r["faction"] not in [f for f, _ in factions]:
            factions.append((r["faction"], r["house"]))
    fs = [[set_key(f)] for f, _ in factions]
    # Bound by SUBCULTURE, not faction. The cr_chd_* houses do not exist in Immortal
    # Empires - there the mod's only lord (Ghorth) leads vanilla wh3_dlc23_chd_conclave -
    # so a faction-keyed set would leave 304 of the 430 items unobtainable in IE. Every
    # Chaos Dwarf faction, modded or vanilla, shares this one subculture, so this works
    # identically in IE, IEE, Old World and Darklands, and leaves the pack with no
    # reference to any HLL key.
    #
    # The 13 per-house sets are kept even though they now resolve the same way: re-gating
    # one house later is a one-row edit here, rather than re-keying 20 ancillaries.
    fsi = [[set_id(set_key(f)), "", "", "false", set_key(f), CHD_SUBCULTURE]
           for f, _ in factions]
    assert len({r[0] for r in fsi}) == len(fsi), "faction_set_items id collision"
    for table, data in (("faction_sets_tables", fs), ("faction_set_items_tables", fsi)):
        h, m = meta(table, SETS_FRAG)
        n = write(os.path.join(OUT, f"{table}__{SETS_FRAG}.tsv"), h, m, data)
        written.append((f"{table}/{SETS_FRAG}", n))

    print(f"{OUT}")
    for name, n in written:
        print(f"  {n:5d}  {name}")
    total = sum(n for name, n in written if "ancillaries_tables" in name)
    print(f"\n  {total} ancillaries in {len(buckets)} fragments, "
          f"{len(factions)} faction sets")
    assert total == len(rows), (total, len(rows))


if __name__ == "__main__":
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    main()
