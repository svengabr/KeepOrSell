"""Tests for the shared item decision (Gear.lua, Classify.lua)."""
import unittest

from addon import CORE_FILES, load

WEAPON, ARMOR = 2, 4
SWORD1H, POLEARM, STAFF, WAND = 7, 6, 10, 19
CLOTH, LEATHER, MAIL, PLATE, SHIELD, IDOL = 1, 2, 3, 4, 6, 8


class GearTests(unittest.TestCase):
    def setUp(self):
        self.rt, self.ns = load(("Gear.lua",), base=False)

    def unusable(self, cls, class_id, sub, loc="INVTYPE_CHEST"):
        return self.ns.IsUnusableGear(cls, class_id, sub, loc)

    def test_druid_cant_wear_mail_or_swords(self):
        self.assertTrue(self.unusable("DRUID", ARMOR, MAIL))
        self.assertTrue(self.unusable("DRUID", WEAPON, SWORD1H, "INVTYPE_WEAPON"))
        self.assertTrue(self.unusable("DRUID", ARMOR, SHIELD, "INVTYPE_SHIELD"))

    def test_druid_can_wear_leather_staff_idol(self):
        self.assertFalse(self.unusable("DRUID", ARMOR, LEATHER))
        self.assertFalse(self.unusable("DRUID", WEAPON, STAFF, "INVTYPE_2HWEAPON"))
        self.assertFalse(self.unusable("DRUID", ARMOR, IDOL, "INVTYPE_RELIC"))

    def test_later_proficiency_counts_as_wearable(self):
        # hunters and shamans learn mail at level 40, warriors and paladins plate
        self.assertFalse(self.unusable("HUNTER", ARMOR, MAIL))
        self.assertFalse(self.unusable("SHAMAN", ARMOR, MAIL))
        self.assertFalse(self.unusable("PALADIN", ARMOR, PLATE))

    def test_everyone_wears_cloth_and_cloaks(self):
        self.assertFalse(self.unusable("WARRIOR", ARMOR, CLOTH))
        self.assertFalse(self.unusable("MAGE", ARMOR, MAIL, "INVTYPE_CLOAK"))
        self.assertFalse(self.unusable("MAGE", ARMOR, 0, "INVTYPE_FINGER"))

    def test_wand_only_for_casters(self):
        self.assertTrue(self.unusable("WARRIOR", WEAPON, WAND, "INVTYPE_RANGEDRIGHT"))
        self.assertFalse(self.unusable("PRIEST", WEAPON, WAND, "INVTYPE_RANGEDRIGHT"))

    def test_unknown_class_or_subclass_is_kept(self):
        self.assertFalse(self.unusable("DEMONHUNTER", ARMOR, MAIL))
        self.assertFalse(self.unusable("DRUID", WEAPON, 20, "INVTYPE_2HWEAPON"))  # fishing pole


class PlainGearTests(unittest.TestCase):
    def setUp(self):
        self.rt, self.ns = load(("Gear.lua",), base=False)

    def test_grey_and_white_gear(self):
        self.assertTrue(self.ns.IsPlainGear(0, ARMOR, CLOTH, "INVTYPE_CHEST"))
        self.assertTrue(self.ns.IsPlainGear(1, WEAPON, STAFF, "INVTYPE_2HWEAPON"))

    def test_green_and_better_not_plain(self):
        self.assertFalse(self.ns.IsPlainGear(2, ARMOR, CLOTH, "INVTYPE_CHEST"))
        self.assertFalse(self.ns.IsPlainGear(None, ARMOR, CLOTH, "INVTYPE_CHEST"))

    def test_shirts_tabards_fishing_poles_kept(self):
        self.assertFalse(self.ns.IsPlainGear(1, ARMOR, 0, "INVTYPE_BODY"))
        self.assertFalse(self.ns.IsPlainGear(1, ARMOR, 0, "INVTYPE_TABARD"))
        self.assertFalse(self.ns.IsPlainGear(1, WEAPON, 20, "INVTYPE_2HWEAPON"))

    def test_trinkets_rings_necks_kept(self):
        # white trinkets are quest rewards like the Argent Dawn Commission, never plain vendor gear
        self.assertFalse(self.ns.IsPlainGear(1, ARMOR, 0, "INVTYPE_TRINKET"))
        self.assertFalse(self.ns.IsPlainGear(1, ARMOR, 0, "INVTYPE_FINGER"))
        self.assertFalse(self.ns.IsPlainGear(0, ARMOR, 0, "INVTYPE_NECK"))

    def test_other_items_not_plain(self):
        self.assertFalse(self.ns.IsPlainGear(1, 0, 1, ""))

    def test_profession_tools(self):
        # Mining Pick, Skinning Knife, Blacksmith Hammer, Arclight Spanner, Runed Copper Rod
        for item_id in (2901, 7005, 5956, 6219, 6218):
            self.assertTrue(self.ns.IsProfessionTool(item_id), item_id)
        self.assertFalse(self.ns.IsProfessionTool(25))  # Worn Shortsword
        self.assertFalse(self.ns.IsProfessionTool(None))

    def test_ammo_and_quivers_need_a_bow_or_gun(self):
        for class_id in (6, 11):  # projectile, quiver
            for cls in ("MAGE", "PRIEST", "WARLOCK", "DRUID", "PALADIN", "SHAMAN"):
                self.assertTrue(self.ns.IsUnusableGear(cls, class_id, 2, "INVTYPE_AMMO"), (cls, class_id))
            for cls in ("HUNTER", "WARRIOR", "ROGUE"):
                self.assertFalse(self.ns.IsUnusableGear(cls, class_id, 2, "INVTYPE_AMMO"), (cls, class_id))
        self.assertFalse(self.ns.IsUnusableGear(None, 6, 2, "INVTYPE_AMMO"))

    def test_mana_drinks_for_classes_without_mana(self):
        self.assertTrue(self.ns.IsUselessDrink("WARRIOR", 0, "Drink", "Drink"))
        self.assertTrue(self.ns.IsUselessDrink("ROGUE", 0, "Drink", "Drink"))
        self.assertFalse(self.ns.IsUselessDrink("MAGE", 0, "Drink", "Drink"))
        self.assertFalse(self.ns.IsUselessDrink("WARRIOR", 0, "Food", "Drink"))
        self.assertFalse(self.ns.IsUselessDrink("WARRIOR", 0, "Refreshment", "Drink"))
        self.assertFalse(self.ns.IsUselessDrink("WARRIOR", 7, "Drink", "Drink"))
        self.assertFalse(self.ns.IsUselessDrink("WARRIOR", 0, None, None))

    def test_fishing_poles_are_profession_tools(self):
        # any fishing pole by subclass (weapon 2, fishing pole 20), not only listed IDs
        self.assertTrue(self.ns.IsProfessionTool(6256, 2, 20))  # Fishing Pole
        self.assertTrue(self.ns.IsProfessionTool(19022, 2, 20))  # Nat Pagle's Extreme Angler FC-5000
        self.assertFalse(self.ns.IsProfessionTool(25, 2, 7))  # Worn Shortsword

    def test_swiftthistle_is_a_rogue_item(self):
        # Thistle Tea, the rogue's energy drink, needs it
        self.assertTrue(self.ns.IsClassItem("ROGUE", 2452))
        self.assertTrue(self.ns.IsClassItem("ROGUE", 2452, True))  # not a vendor reagent
        self.assertFalse(self.ns.IsClassItem("MAGE", 2452))

    def test_class_items_belong_to_their_class(self):
        self.assertTrue(self.ns.IsClassItem("ROGUE", 5060))  # Thieves' Tools
        self.assertTrue(self.ns.IsClassItem("ROGUE", 6947))  # Instant Poison
        self.assertTrue(self.ns.IsClassItem("ROGUE", 5173))  # Deathweed
        self.assertTrue(self.ns.IsClassItem("SHAMAN", 5175))  # Earth Totem
        self.assertTrue(self.ns.IsClassItem("DRUID", 17034))  # Maple Seed
        self.assertTrue(self.ns.IsClassItem("PALADIN", 21177))  # Symbol of Kings
        self.assertTrue(self.ns.IsClassItem("MAGE", 17056))  # Light Feather
        self.assertTrue(self.ns.IsClassItem("PRIEST", 17056))
        self.assertFalse(self.ns.IsClassItem("WARRIOR", 5060))
        self.assertFalse(self.ns.IsClassItem("ROGUE", 25))
        self.assertFalse(self.ns.IsClassItem(None, 5060))
        self.assertFalse(self.ns.IsClassItem("ROGUE", None))

    def test_reagent_economy_frees_vendor_reagents(self):
        # The legacy talent "Reagent Economy" drops vendor reagents from class spells
        self.assertFalse(self.ns.IsClassItem("DRUID", 17021, True))  # Wild Berries
        self.assertFalse(self.ns.IsClassItem("MAGE", 17020, True))  # Arcane Powder
        self.assertFalse(self.ns.IsClassItem("PRIEST", 17029, True))  # Sacred Candle
        self.assertFalse(self.ns.IsClassItem("SHAMAN", 17030, True))  # Ankh
        self.assertFalse(self.ns.IsClassItem("ROGUE", 5140, True))  # Flash Powder
        # Tools, crafted and dropped items stay needed
        self.assertTrue(self.ns.IsClassItem("ROGUE", 5060, True))  # Thieves' Tools
        self.assertTrue(self.ns.IsClassItem("ROGUE", 6947, True))  # Instant Poison
        self.assertTrue(self.ns.IsClassItem("SHAMAN", 5175, True))  # Earth Totem
        self.assertTrue(self.ns.IsClassItem("WARLOCK", 6265, True))  # Soul Shard
        # Rebirth still asks for its seed with the talent (checked in game)
        self.assertTrue(self.ns.IsClassItem("DRUID", 17034, True))  # Maple Seed
        self.assertTrue(self.ns.IsClassItem("MAGE", 17056, True))  # Light Feather, Slow Fall still needs it
        self.assertFalse(self.ns.IsClassItem("MAGE", 17031, True))  # Rune of Teleportation
        self.assertTrue(self.ns.IsClassItem("DRUID", 17021, False))

    def test_reagent_economy_detected_by_spell(self):
        self.assertFalse(self.ns.HasReagentEconomy())  # no C_SpellBook
        self.rt.execute("C_SpellBook = {IsSpellKnown = function(id) return id == 1225503 end}")
        self.assertTrue(self.ns.HasReagentEconomy())
        self.rt.execute("C_SpellBook = nil")


class DecideTests(unittest.TestCase):
    def setUp(self):
        self.rt, self.ns = load()
        self.db = self.rt.eval("KeepOrSellDB")

    def decide(self, **facts):
        prices = facts.pop("prices", {})
        facts.setdefault("quest", False)
        table = self.rt.table_from(facts)
        table.prices = self.rt.table_from(prices)
        return self.ns.Decide(table, self.db)

    def kind(self, **facts):
        return self.decide(**facts).kind

    FRESH_AH = {"ah": 1000, "vendor": 100, "age": 1, "hasAge": True}
    CHEAP = {"ah": 120, "vendor": 100, "age": 1, "hasAge": True}

    def test_quest_beats_everything(self):
        self.assertEqual(self.kind(quest="open", classID=7, prices=self.FRESH_AH), "quest")
        self.assertEqual(self.kind(classID=12), "quest")

    def test_profession_reagent_kept(self):
        self.assertEqual(self.kind(classID=7, reagent=True, prices=self.CHEAP), "profession")
        self.db.profession = False
        self.assertEqual(self.kind(classID=7, reagent=True, prices=self.CHEAP), "junk")

    def test_tradegoods(self):
        self.assertEqual(self.kind(classID=7, prices=self.FRESH_AH), "ah")
        self.assertEqual(self.kind(classID=7, prices=self.CHEAP), "junk")
        self.db.scrap = False
        self.assertIsNone(self.kind(classID=7, prices=self.CHEAP))

    BOB = "{{key = 'Bob-Realm', name = 'Bob', professions = {'Tailoring'}, profession = true, class = false}}"

    def test_alt_need_goes_to_alt_group(self):
        bob = self.rt.eval(self.BOB)
        verdict = self.decide(classID=7, alts=bob, prices=self.CHEAP)
        self.assertEqual((verdict.kind, verdict.alts[1].name), ("alt", "Bob"))
        self.assertEqual(self.kind(classID=7, alts=bob, prices=self.FRESH_AH), "alt")  # beats the auction price
        self.assertEqual(self.kind(classID=7, alts=bob, bound=True, prices=self.CHEAP), "junk")
        self.db.profession = False
        self.assertEqual(self.kind(classID=7, alts=bob, prices=self.CHEAP), "alt")
        self.db.altSettings = self.rt.eval("{['Bob-Realm'] = {profession = false}}")
        self.assertEqual(self.kind(classID=7, alts=bob, prices=self.CHEAP), "junk")
        self.db.altSettings = self.rt.eval("{}")
        self.db.accountMode = False
        self.assertEqual(self.kind(classID=7, alts=bob, prices=self.CHEAP), "junk")

    def also(self, verdict):
        return [a.kind for a in verdict.also.values()] if verdict.also else []

    def test_other_reasons_listed_when_kept_anyway(self):
        bob = self.rt.eval(self.BOB)
        verdict = self.decide(classID=7, quest="open", reagent=True, alts=bob, prices=self.CHEAP)
        self.assertEqual(verdict.kind, "quest")
        self.assertEqual(self.also(verdict), ["profession", "alt"])
        self.assertEqual(verdict.also[2].alts[1].name, "Bob")
        verdict = self.decide(classID=7, reagent=True, alts=bob, prices=self.CHEAP)
        self.assertEqual((verdict.kind, self.also(verdict)), ("profession", ["alt"]))
        verdict = self.decide(classID=7, kept=True, upcoming=True, prices=self.CHEAP)
        self.assertEqual(self.also(verdict), ["profession"])

    def test_no_other_reasons_when_it_goes(self):
        bob = self.rt.eval(self.BOB)
        self.set_filter(items={2589: "junk"})
        verdict = self.decide(alts=bob, prices=self.CHEAP, **self.LINEN)
        self.assertEqual((verdict.kind, verdict.also), ("junk", None))
        verdict = self.decide(classID=7, quest="open", alts=bob, bound=True, prices=self.CHEAP)
        self.assertIsNone(verdict.also)  # bound: no mail to alts
        self.db.profession = False
        self.assertIsNone(self.decide(classID=7, quest="open", reagent=True, prices=self.CHEAP).also)

    def test_own_need_beats_alt(self):
        bob = self.rt.eval(self.BOB)
        self.assertEqual(self.kind(classID=7, reagent=True, alts=bob, prices=self.CHEAP), "profession")
        verdict = self.decide(classID=7, classItem=True, alts=bob, prices=self.CHEAP)
        self.assertEqual((verdict.kind, verdict.reason), (None, "classitem"))
        self.assertEqual(self.kind(classID=7, kept=True, alts=bob, prices=self.CHEAP), None)

    def test_new_forever_trade_good_never_junk(self):
        # KeepOrSell can't judge what Forever added: a cheap new trade good stays, a pricey one may still sell
        verdict = self.decide(classID=7, newItem=True, prices=self.CHEAP)
        self.assertEqual((verdict.kind, verdict.reason), (None, "new"))
        self.assertEqual(self.kind(classID=7, newItem=True, prices=self.FRESH_AH), "ah")

    def test_new_forever_gear_the_class_cannot_wear_is_still_junk(self):
        self.assertEqual(self.kind(classID=4, equipLoc="INVTYPE_CHEST", unusable=True, bound=True,
                                   newItem=True, prices=self.CHEAP), "junk")

    def test_new_item_runs(self):
        runs = self.rt.eval("{10, 12, 20, 20, 30, 35}")
        for item_id in (10, 11, 12, 20, 30, 33, 35):
            self.assertTrue(self.ns.IsNewItem(item_id, runs), item_id)
        for item_id in (9, 13, 19, 21, 29, 36, None):
            self.assertFalse(self.ns.IsNewItem(item_id, runs), item_id)

    def test_generated_new_items(self):
        self.assertTrue(self.ns.IsNewItem(33154))  # Sinister Squashling, a Forever pet
        self.assertFalse(self.ns.IsNewItem(2589))  # Linen Cloth

    def test_unknown_name_never_junk(self):
        self.assertIsNone(self.kind(quest=None, classID=7, prices=self.CHEAP))

    def test_tradegood_without_price_needs_price(self):
        verdict = self.decide(classID=7, prices={"vendor": 100})
        self.assertIsNone(verdict.kind)
        self.assertTrue(verdict.needsPrice)
        self.assertEqual(verdict.priceReason, "noprice")

    def test_wearable_gear_never_junk(self):
        verdict = self.decide(classID=4, equipLoc="INVTYPE_CHEST", prices=self.CHEAP)
        self.assertIsNone(verdict.kind)
        self.assertEqual(verdict.reason, "wearable")

    def test_ah_worth_follows_the_factor(self):
        # Hunter's Muzzle Loader: 10s on the AH, 9s 40c at the vendor, below factor 2 (the deposit eats the rest)
        verdict = self.decide(classID=2, equipLoc="INVTYPE_RANGED", prices={"ah": 1000, "vendor": 940, "age": 0})
        self.assertTrue(verdict.ahTrusted)
        self.assertFalse(verdict.ahWorth)
        self.assertTrue(self.decide(classID=4, equipLoc="INVTYPE_CHEST", prices=self.FRESH_AH).ahWorth)

    def test_wearable_gear_to_ah_when_tradeable_and_worth_it(self):
        self.assertEqual(self.kind(classID=4, equipLoc="INVTYPE_CHEST", prices=self.FRESH_AH), "ah")
        self.assertIsNone(self.kind(classID=4, equipLoc="INVTYPE_CHEST", bound=True, prices=self.FRESH_AH))

    def test_plain_wearable_gear(self):
        plain = {"classID": 4, "equipLoc": "INVTYPE_CHEST", "plain": True, "priceData": True}
        self.assertEqual(self.kind(prices=self.CHEAP, **plain), "junk")
        self.assertEqual(self.kind(prices={"vendor": 100}, **plain), "junk")  # nobody sells it on the AH
        self.assertEqual(self.kind(prices=self.FRESH_AH, **plain), "ah")
        self.assertEqual(self.kind(bound=True, prices=self.FRESH_AH, **plain), "junk")
        self.assertIsNone(self.kind(quest=None, prices=self.CHEAP, **plain))

    GREY_GEAR = {"classID": 4, "equipLoc": "INVTYPE_CHEST", "plain": True, "priceData": True, "quality": 0}

    def test_grey_vendor_ignores_auction_price(self):
        # absurd auction prices for greys: with the option on they go to the vendor anyway
        self.db.greyVendor = True
        verdict = self.decide(prices=self.FRESH_AH, **self.GREY_GEAR)
        self.assertEqual((verdict.kind, verdict.reason, verdict.priceReason), ("junk", "plain", "grey"))
        self.assertFalse(verdict.ahWorth)
        self.assertTrue(verdict.ahTrusted)  # the price is known, just not believed
        self.assertEqual(self.kind(classID=7, quality=0, prices=self.FRESH_AH), "junk")
        verdict = self.decide(classID=15, quality=0, prices=self.FRESH_AH)
        self.assertEqual((verdict.kind, verdict.needsPrice), (None, None))  # Scrap sells it as grey anyway

    def test_grey_vendor_off_keeps_auction_price(self):
        self.db.greyVendor = False
        self.assertEqual(self.kind(prices=self.FRESH_AH, **self.GREY_GEAR), "ah")
        self.assertEqual(self.kind(classID=15, quality=0, prices=self.FRESH_AH), "ah")

    def test_grey_vendor_only_greys_with_vendor_price(self):
        self.db.greyVendor = True
        white = dict(self.GREY_GEAR, quality=1)
        self.assertEqual(self.kind(prices=self.FRESH_AH, **white), "ah")
        self.assertEqual(self.kind(classID=15, quality=None, prices=self.FRESH_AH), "ah")
        # no vendor price: the auction house is the only way to sell it
        self.assertEqual(self.kind(classID=15, quality=0, prices={"ah": 1000, "age": 1, "hasAge": True}), "ah")

    def test_grey_vendor_without_auction_price(self):
        # nothing to ignore: a grey trade good without auction price is still cheap enough to sell
        self.db.greyVendor = True
        self.assertEqual(self.kind(classID=7, quality=0, prices={"vendor": 100}), "junk")

    def test_plain_gear_stale_price_kept(self):
        plain = {"classID": 4, "equipLoc": "INVTYPE_CHEST", "plain": True, "priceData": True}
        self.assertIsNone(self.kind(prices={"ah": 120, "vendor": 100, "age": 9, "hasAge": True}, **plain))

    def test_plain_gear_without_price_data_kept(self):
        verdict = self.decide(classID=4, equipLoc="INVTYPE_CHEST", plain=True, priceData=False,
                              prices={"vendor": 100})
        self.assertIsNone(verdict.kind)
        self.assertTrue(verdict.needsPrice)

    def test_plain_gear_switch_off(self):
        self.db.plainGear = False
        self.assertIsNone(self.kind(classID=4, equipLoc="INVTYPE_CHEST", plain=True, priceData=True,
                                    prices=self.CHEAP))

    def test_unusable_gear(self):
        gear = {"classID": 4, "equipLoc": "INVTYPE_CHEST", "unusable": True}
        self.assertEqual(self.kind(prices=self.FRESH_AH, **gear), "ah")
        self.assertEqual(self.kind(prices=self.CHEAP, **gear), "junk")
        self.assertEqual(self.kind(bound=True, prices=self.FRESH_AH, **gear), "junk")
        verdict = self.decide(prices={"vendor": 100}, **gear)
        self.assertIsNone(verdict.kind)  # tradeable without known price: keep
        self.assertTrue(verdict.needsPrice)

    def test_unusable_plain_gear_without_price_is_junk_after_ah_visit(self):
        # a druid's white mail boots: nobody sells them on the AH, like plain gear the class can wear
        boots = {"classID": 4, "equipLoc": "INVTYPE_FEET", "unusable": True, "plain": True}
        verdict = self.decide(priceData=True, prices={"vendor": 65}, **boots)
        self.assertEqual((verdict.kind, verdict.reason), ("junk", "unusable"))
        self.assertEqual(self.kind(priceData=True, prices=self.FRESH_AH, **boots), "ah")
        # never visited the AH, or a stale price: keep
        self.assertTrue(self.decide(priceData=False, prices={"vendor": 65}, **boots).needsPrice)
        self.assertTrue(self.decide(priceData=True, prices={"ah": 120, "vendor": 65, "age": 9, "hasAge": True},
                                    **boots).needsPrice)
        # the plain gear switch decides, and green gear the class can't wear still waits for a price
        self.db.plainGear = False
        self.assertTrue(self.decide(priceData=True, prices={"vendor": 65}, **boots).needsPrice)
        self.db.plainGear = True
        self.assertTrue(self.decide(priceData=True, prices={"vendor": 65}, **dict(boots, plain=False)).needsPrice)

    def test_profession_tool_never_junk(self):
        tool = {"classID": 2, "equipLoc": "INVTYPE_WEAPONMAINHAND", "tool": True, "priceData": True}
        for facts in ({"plain": True}, {"unusable": True}, {"unusable": True, "bound": True}):
            verdict = self.decide(prices=self.CHEAP, **tool, **facts)
            self.assertIsNone(verdict.kind, facts)
            self.assertEqual(verdict.reason, "tool")
        self.assertIsNone(self.kind(prices=self.FRESH_AH, plain=True, **tool))
        self.assertEqual(self.kind(quest="open", prices=self.CHEAP, **tool), "quest")

    def test_class_item_never_junk(self):
        # Thieves' Tools: QuestieDB lists them as handed out by a class quest the rogue has done
        self.db.questie = True
        done = self.rt.eval("{name = 'X', level = 15, done = true}")
        tools = {"classID": 15, "classItem": True, "questOnly": True, "bound": True, "questItemFor": done}
        verdict = self.decide(prices=self.CHEAP, **tools)
        self.assertIsNone(verdict.kind)
        self.assertEqual(verdict.reason, "classitem")
        tools["classItem"] = False
        self.assertEqual(self.kind(prices=self.CHEAP, **tools), "junk")
        # a reagent worth auctioning stays with the class that casts with it
        self.assertIsNone(self.kind(classID=5, classItem=True, prices=self.FRESH_AH))
        self.assertEqual(self.kind(classID=5, prices=self.FRESH_AH), "ah")
        # an objective in the quest log still shows it in the quest group
        self.assertEqual(self.kind(quest="open", classItem=True, questOnly=True), "quest")

    def test_class_item_of_quest_class_leaves_quest_group(self):
        # Soul Shards (issue #3): a quest item the player's class uses is no quest item while no objective in the
        # quest log needs it, even when QuestieDB knows a quest it could still do with it
        self.db.questie = True
        not_done = self.rt.eval("{name = 'X', level = 15}")
        for facts in ({"classID": 12}, {"classID": 15, "questOnly": True, "questItemFor": not_done}):
            verdict = self.decide(classItem=True, prices=self.CHEAP, **facts)
            self.assertEqual((verdict.kind, verdict.reason), (None, "classitem"), facts)
            self.assertEqual(self.kind(prices=self.CHEAP, **facts), "quest", facts)

    def test_kept_by_player_beats_every_group_but_quest(self):
        for facts in ({"classID": 7, "prices": self.CHEAP}, {"classID": 7, "prices": self.FRESH_AH},
                      {"classID": 4, "equipLoc": "INVTYPE_CHEST", "unusable": True, "bound": True},
                      {"classID": 15, "openable": True}):
            verdict = self.decide(kept=True, **facts)
            self.assertIsNone(verdict.kind, facts)
            self.assertEqual(verdict.reason, "kept")
        self.assertEqual(self.kind(kept=True, quest="open"), "quest")
        self.assertEqual(self.kind(kept=True, quest="done"), "quest")

    # Asked for on CurseForge 2026-12-14 (DigiKyu): healing potions sat in the quest group for "Liquid Stone",
    # away from the mana potions
    def test_kept_by_player_beats_quests_not_in_the_log(self):
        self.db.questie = True
        quest = self.rt.eval('{name = "Liquid Stone", level = 37}')
        for facts in ({"questie": quest}, {"learned": quest}, {"questItemFor": quest, "questOnly": True},
                      {"classID": 12, "questItemFor": quest}, {"starter": quest}):
            facts = {"classID": 0, "prices": self.FRESH_AH, **facts}
            self.assertEqual(self.kind(**facts), "quest", facts)
            verdict = self.decide(kept=True, **facts)
            self.assertEqual((verdict.kind, verdict.reason), (None, "kept"), facts)
            self.assertTrue(self.ns.IsKeepVerdict(verdict))
            self.assertEqual(self.kind(kept=True, quest="open", **facts), "quest", "accepted: back in the group")

    def test_kept_no_disenchant(self):
        self.db.disenchant = True
        de = self.rt.eval("{value = 100000, outcomes = {}}")
        self.assertIsNone(self.kind(kept=True, classID=4, equipLoc="INVTYPE_CHEST", unusable=True, disenchant=de))

    def test_equipment_set_never_sold(self):
        plain = {"classID": 4, "equipLoc": "INVTYPE_CHEST", "plain": True, "priceData": True, "prices": self.CHEAP}
        self.assertEqual(self.kind(**plain), "junk")
        verdict = self.decide(equipSet=True, **plain)
        self.assertIsNone(verdict.kind)
        self.assertEqual(verdict.reason, "equipset")
        self.assertIsNone(self.kind(equipSet=True, classID=4, equipLoc="INVTYPE_CHEST", prices=self.FRESH_AH))

    def test_unusable_gear_switch_off(self):
        self.db.gear = False
        self.assertIsNone(self.kind(classID=4, equipLoc="INVTYPE_CHEST", unusable=True, bound=True))

    def test_bound_item_not_for_ah(self):
        self.assertIsNone(self.kind(classID=0, bound=True, prices=self.FRESH_AH))

    def test_stale_price_reported_for_any_item(self):
        verdict = self.decide(classID=0, prices={"ah": 1000, "vendor": 100, "age": 9, "hasAge": True})
        self.assertIsNone(verdict.kind)
        self.assertTrue(verdict.needsPrice)

    def test_openable_goes_to_open_group(self):
        self.assertEqual(self.kind(classID=15, openable=True, prices={"vendor": 15}), "open")
        self.assertEqual(self.kind(classID=15, openable=True, prices=self.FRESH_AH), "open")

    def test_openable_quest_item_stays_quest(self):
        self.assertEqual(self.kind(classID=12, openable=True), "quest")

    def test_openable_follows_option(self):
        self.db.openable = False
        verdict = self.decide(classID=15, openable=True, prices={"vendor": 15})
        self.assertIsNone(verdict.kind)

    def test_stale_price(self):
        verdict = self.decide(classID=7, prices={"ah": 120, "vendor": 100, "age": 9, "hasAge": True})
        self.assertIsNone(verdict.kind)
        self.assertEqual(verdict.priceReason, "stale")

    # shareable filters: rules in the decision
    LINEN = {"itemID": 2589, "classID": 7, "subclassID": 5, "quality": 1}

    def set_filter(self, items=None, categories=None):
        lua = "{items = {%s}, categories = {%s}}" % (
            ", ".join('[%d] = "%s"' % (k, v) for k, v in (items or {}).items()), ", ".join(categories or []))
        self.db.filter = self.rt.eval(lua)

    def test_filter_rules_and_alts(self):
        bob = self.rt.eval(self.BOB)
        self.set_filter(items={2589: "junk"})
        self.assertEqual(self.kind(alts=bob, prices=self.CHEAP, **self.LINEN), "junk")
        self.set_filter(categories=['{class = 7, group = "junk"}'])
        self.assertEqual(self.kind(alts=bob, prices=self.CHEAP, **self.LINEN), "alt")

    def test_item_rule_junk(self):
        self.set_filter(items={2589: "junk"})
        verdict = self.decide(**self.LINEN)
        self.assertEqual((verdict.kind, verdict.reason, verdict.rule), ("junk", "filter", "item"))

    def test_no_filter_is_no_rules(self):
        for lua in ("{}", "{items = {}}", "{categories = {}}"):
            self.db.filter = self.rt.eval(lua)
            verdict = self.decide(**self.LINEN)
            self.assertIsNone(verdict.kind)
            self.assertTrue(verdict.needsPrice)

    def test_safeguards_beat_item_rules(self):
        self.set_filter(items={2589: "junk"})
        for facts in ({"classID": 12}, {"kept": True}, {"equipSet": True}, {"openable": True},
                      {"tool": True}, {"classItem": True}):
            merged = dict(self.LINEN, prices=self.CHEAP)
            merged.update(facts)
            self.assertNotEqual(self.kind(**merged), "junk", facts)

    def test_item_rule_beats_reagent(self):
        self.set_filter(items={2589: "junk"})
        self.assertEqual(self.kind(reagent=True, **self.LINEN), "junk")
        self.set_filter(categories=['{class = 7, subclass = 5, group = "junk"}'])
        self.assertEqual(self.kind(reagent=True, prices=self.CHEAP, **self.LINEN), "profession")

    def test_category_junk_needs_grey_bound_or_cheap(self):
        self.set_filter(categories=['{class = 7, group = "junk"}'])
        verdict = self.decide(prices=self.CHEAP, **self.LINEN)
        self.assertEqual((verdict.kind, verdict.reason, verdict.rule), ("junk", "filter", "category"))
        self.assertEqual(self.kind(**dict(self.LINEN, quality=0)), "junk")
        self.assertEqual(self.kind(bound=True, prices={"vendor": 100}, **self.LINEN), "junk")
        # worth auctioning: the junk rule doesn't apply
        self.assertEqual(self.kind(prices=self.FRESH_AH, **self.LINEN), "ah")

    def test_category_junk_bound_needs_low_quality_and_vendor_price(self):
        # the Hearthstone: class 15, white, bound, no vendor price
        hearthstone = {"itemID": 6948, "classID": 15, "subclassID": 0, "quality": 1, "bound": True}
        self.set_filter(categories=['{class = 15, qmin = 0, qmax = 1, group = "junk"}'])
        verdict = self.decide(**hearthstone)
        self.assertNotEqual(verdict.kind, "junk")
        self.assertNotEqual(verdict.reason, "filter")
        # a white bound item the vendor pays for may go
        verdict = self.decide(prices={"vendor": 5}, **hearthstone)
        self.assertEqual((verdict.kind, verdict.reason, verdict.rule), ("junk", "filter", "category"))
        # a grey bound item without vendor price stays too
        self.assertNotEqual(self.kind(**dict(hearthstone, quality=0)), "junk")
        # a broad rule never hands bound rare non-gear to the vendor
        self.set_filter(categories=['{class = 0, group = "junk"}'])
        rare = {"itemID": 500, "classID": 0, "subclassID": 0, "quality": 3, "bound": True}
        verdict = self.decide(prices={"vendor": 2500}, **rare)
        self.assertNotEqual(verdict.kind, "junk")
        self.assertNotEqual(verdict.reason, "filter")

    def test_bound_item_with_ah_item_rule_falls_to_category_rule(self):
        # a bound item can't be auctioned, so its "ah" item rule doesn't apply; the category rule decides next
        self.set_filter(items={2589: "ah"}, categories=['{class = 7, group = "junk"}'])
        verdict = self.decide(bound=True, prices={"vendor": 100}, **self.LINEN)
        self.assertEqual((verdict.kind, verdict.reason, verdict.rule), ("junk", "filter", "category"))
        # without a vendor price neither rule applies and the built-in logic decides
        verdict = self.decide(bound=True, **self.LINEN)
        self.assertNotEqual(verdict.kind, "junk")
        self.assertNotEqual(verdict.reason, "filter")

    def test_category_junk_waits_for_price(self):
        self.set_filter(categories=['{class = 7, group = "junk"}'])
        self.db.scrap = False  # the built-in trade goods rule stays out of it
        for prices in ({}, {"vendor": 100}, {"ah": 120, "vendor": 100, "age": 9, "hasAge": True}):
            verdict = self.decide(prices=prices, **self.LINEN)
            self.assertIsNone(verdict.kind, prices)
            self.assertTrue(verdict.needsPrice, prices)
            self.assertEqual((verdict.reason, verdict.rule), ("filter", "category"))

    def test_category_junk_spares_green_gear_and_new_items(self):
        self.set_filter(categories=['{class = 4, group = "junk"}', '{class = 7, group = "junk"}'])
        gear = {"itemID": 100, "classID": 4, "subclassID": 1, "equipLoc": "INVTYPE_CHEST", "quality": 2}
        verdict = self.decide(prices=self.CHEAP, **gear)
        self.assertEqual((verdict.kind, verdict.reason), (None, "wearable"))
        unknown = dict(gear)
        del unknown["quality"]
        verdict = self.decide(prices=self.CHEAP, **unknown)
        self.assertEqual((verdict.kind, verdict.reason), (None, "wearable"))
        # white gear may follow the rule
        self.assertEqual(self.kind(prices=self.CHEAP, **dict(gear, quality=1)), "junk")
        verdict = self.decide(newItem=True, prices=self.CHEAP, **self.LINEN)
        self.assertEqual((verdict.kind, verdict.reason), (None, "new"))
        # an item rule names the item, new or not
        self.set_filter(items={2589: "junk"})
        self.assertEqual(self.kind(newItem=True, prices=self.CHEAP, **self.LINEN), "junk")

    def test_rule_targets(self):
        self.set_filter(items={2589: "keep"})
        verdict = self.decide(prices=self.CHEAP, **self.LINEN)
        self.assertEqual((verdict.kind, verdict.reason, verdict.rule), (None, "filter", "item"))

        self.set_filter(items={2589: "profession"})
        verdict = self.decide(prices=self.CHEAP, **self.LINEN)
        self.assertEqual((verdict.kind, verdict.reason), ("profession", "filter"))
        self.db.profession = False
        verdict = self.decide(prices=self.CHEAP, **self.LINEN)
        self.assertEqual((verdict.kind, verdict.reason), ("junk", None))
        self.db.profession = True

        self.set_filter(items={2589: "ah"})
        verdict = self.decide(prices=self.CHEAP, **self.LINEN)
        self.assertEqual((verdict.kind, verdict.reason), ("ah", "filter"))
        verdict = self.decide(bound=True, prices=self.CHEAP, **self.LINEN)
        self.assertEqual((verdict.kind, verdict.reason), ("junk", None))

        self.set_filter(items={2589: "disenchant"})
        self.db.disenchant = True
        verdict = self.decide(prices=self.CHEAP, **self.LINEN)
        self.assertEqual((verdict.kind, verdict.reason), ("junk", None))
        de = self.rt.eval("{value = 50, outcomes = {}}")
        verdict = self.decide(disenchant=de, prices=self.CHEAP, **self.LINEN)
        self.assertEqual((verdict.kind, verdict.reason), ("disenchant", "filter"))
        self.db.disenchant = False
        self.assertIsNone(self.decide(disenchant=de, prices=self.CHEAP, **self.LINEN).reason)

    def test_enchanter_upgrade_applies_to_rule_junk(self):
        self.set_filter(items={2589: "junk"})
        self.db.disenchant = True
        self.ns.DisenchantWins = self.rt.eval("function() return true end")
        de = self.rt.eval("{value = 500, outcomes = {}}")
        verdict = self.decide(disenchant=de, prices=self.CHEAP, **self.LINEN)
        self.assertEqual((verdict.kind, verdict.reason), ("disenchant", "filter"))

    def test_name_not_cached_blocks_rule_junk(self):
        self.set_filter(items={2589: "junk"})
        self.assertIsNone(self.kind(**dict(self.LINEN, quest=None)))
        self.set_filter(categories=['{class = 7, group = "junk"}'])
        self.assertIsNone(self.kind(prices=self.CHEAP, **dict(self.LINEN, quest=None)))


class MarkedJunkTests(unittest.TestCase):
    """Items on the player's own junk list in Scrap."""
    AH_PRICE = {"ah": 1000, "vendor": 100}
    decide = DecideTests.decide

    def setUp(self):
        self.rt, self.ns = load(CORE_FILES + ("Disenchant.lua",))
        self.db = self.rt.eval("KeepOrSellDB")

    def marked(self, **facts):
        verdict = self.decide(markedJunk=True, **facts)
        return verdict.kind, verdict.reason

    def test_mark_beats_auction_house(self):
        self.assertEqual(self.marked(classID=0, prices=self.AH_PRICE), ("junk", "marked"))
        self.assertEqual(self.marked(classID=ARMOR, equipLoc="INVTYPE_CHEST", prices=self.AH_PRICE), ("junk", "marked"))

    def test_mark_beats_disenchant(self):
        self.db.disenchant = True
        disenchant = self.rt.eval("{outcomes = {}, value = 5000}")
        facts = dict(classID=ARMOR, equipLoc="INVTYPE_CHEST", prices=self.AH_PRICE, disenchant=disenchant)
        self.assertEqual(self.decide(**facts).kind, "disenchant")
        self.assertEqual(self.marked(**facts), ("junk", "marked"))

    def test_mark_without_price(self):
        self.assertEqual(self.marked(classID=7), ("junk", "marked"))

    def test_mark_on_an_item_forever_added(self):
        self.assertEqual(self.marked(classID=0, newItem=True), ("junk", "marked"))

    def test_what_is_kept_stays(self):
        self.assertEqual(self.marked(quest="open"), ("quest", "open"))
        self.assertEqual(self.marked(kept=True), (None, "kept"))
        self.assertEqual(self.marked(tool=True), (None, "tool"))
        self.assertEqual(self.marked(classID=7, reagent=True)[0], "profession")


class ClassRestrictionTests(unittest.TestCase):
    STUBS = """
    Enum = {TooltipDataLineType = {UsageRequirement = 43}, TooltipDataUsageRequirementType = {RaceClass = 0}}
    RED, WHITE = {r = 1, g = 0.125, b = 0.125}, {r = 1, g = 1, b = 1}
    LINES = {
      [12] = {{type = 22}, {type = 43, requirementType = 0, leftColor = RED}},   -- mage scroll, player is a druid
      [13] = {{type = 22}, {type = 43, requirementType = 0, leftColor = WHITE}}, -- druid item
      [14] = {{type = 22}, {type = 43, requirementType = 5, leftColor = RED}},   -- level too low only
    }
    ITEMS[12] = {"Scroll: KWYJIBO", 0, 8, "", 15}
    ITEMS[13] = {"Druid Scroll", 0, 8, "", 15}
    ITEMS[14] = {"High Level Potion", 0, 1, "", 15}
    C_TooltipInfo = {GetItemByID = function(id) CALLS = (CALLS or 0) + 1; return {lines = LINES[id] or {}} end}
    """

    def setUp(self):
        self.rt, self.ns = load(stubs=self.STUBS)

    def test_other_class_item_unusable(self):
        self.assertTrue(self.ns.ItemFacts(12, "link12").unusable)

    def test_own_class_or_level_requirement_usable(self):
        self.assertFalse(self.ns.ItemFacts(13, "link13").unusable)
        self.assertFalse(self.ns.ItemFacts(14, "link14").unusable)

    def test_other_class_item_to_ah_or_junk(self):
        # 2s: still more than the vendor pays when one auction doesn't sell and the deposit is lost
        self.rt.execute('AH.link12 = 200')
        self.assertEqual(self.ns.Classify(12, "link12").kind, "ah")
        self.rt.execute('AH.link12 = 16')
        self.ns.ClearCache()  # new prices arrive with a refresh
        self.assertEqual(self.ns.Classify(12, "link12").kind, "junk")

    def test_result_cached(self):
        self.ns.ItemFacts(12, "link12")
        self.ns.ItemFacts(12, "link12")
        self.assertEqual(self.rt.eval("CALLS"), 1)

    def test_not_loaded_asked_again(self):
        self.rt.execute("LINES[15] = nil")
        self.ns.ItemFacts(15, "link15")
        self.ns.ItemFacts(15, "link15")
        self.assertEqual(self.rt.eval("CALLS"), 2)


class OpenableTests(unittest.TestCase):
    STUBS = """
    ITEM_OPENABLE, LOCKED = "<Right Click to Open>", "Locked"
    LINES = {
      [20] = {{leftText = "Small Barnacled Clam"}, {leftText = "<Right Click to Open>"}},
      [21] = {{leftText = "Battered Junkbox"}, {leftText = "Locked"}, {leftText = "<Right Click to Open>"}},
      [22] = {{leftText = "Healing Potion"}},
    }
    ITEMS[20] = {"Small Barnacled Clam", 15, 0, "", 15}
    ITEMS[21] = {"Battered Junkbox", 15, 0, "", 0}
    ITEMS[22] = {"Healing Potion", 0, 1, "", 40}
    C_TooltipInfo = {GetItemByID = function(id) CALLS = (CALLS or 0) + 1; return {lines = LINES[id] or {}} end}
    """

    def setUp(self):
        self.rt, self.ns = load(stubs=self.STUBS)

    def test_right_click_to_open(self):
        self.assertTrue(self.ns.ItemFacts(20, "link20").openable)
        self.assertEqual(self.ns.Classify(20, "link20").kind, "open")

    def test_locked_box_not_openable(self):
        self.assertFalse(self.ns.ItemFacts(21, "link21").openable)

    def test_other_items_not_openable(self):
        self.assertFalse(self.ns.ItemFacts(22, "link22").openable)

    def test_colored_line(self):
        self.rt.execute('LINES[20][2].leftText = "|cff00ff00<Right Click to Open>|r"')
        self.assertTrue(self.ns.ItemFacts(20, "link20").openable)

    def test_bag_slot_with_loot(self):
        self.rt.execute("""
          LINES[23] = {{leftText = "Kleine rankenfuessige Muschel"}}
          ITEMS[23] = {"Clam", 7, 0, "", 15}
          C_Container = {GetContainerItemInfo = function(bag, slot) return {itemID = 23, hasLoot = slot == 1} end}
          function SLOT(n) return {IsBagAndSlot = function() return true end,
            GetBagAndSlot = function() return 0, n end, IsValid = function() return true end} end
        """)
        self.assertTrue(self.ns.ItemFacts(23, "link23", self.rt.eval("SLOT(1)")).openable)
        self.assertFalse(self.ns.ItemFacts(23, "link23", self.rt.eval("SLOT(2)")).openable)
        self.assertFalse(self.ns.ItemFacts(23, "link23").openable)

    def test_locked_box_with_loot_not_openable(self):
        self.assertFalse(self.ns.IsOpenable(self.rt.eval('{{leftText = "Locked"}}'), "<Right Click to Open>", "Locked", True))

    def test_one_tooltip_read_per_item(self):
        self.ns.ItemFacts(20, "link20")
        self.ns.ItemFacts(20, "link20")
        self.assertEqual(self.rt.eval("CALLS"), 1)


class CacheTests(unittest.TestCase):
    def setUp(self):
        self.rt, self.ns = load(stubs="AH.link4 = 15; NOW = 0; GetTime = function() return NOW end")
        self.ns.items = self.rt.eval("{}")

    def test_cached_until_cleared(self):
        self.assertEqual(self.ns.Classify(4, "link4").kind, "junk")
        self.rt.execute("AH.link4 = 1000")
        self.assertEqual(self.ns.Classify(4, "link4").kind, "junk")
        self.ns.ClearCache()
        self.assertEqual(self.ns.Classify(4, "link4").kind, "ah")

    def test_expires_as_prices_age(self):
        self.ns.Classify(4, "link4")
        self.rt.execute("AH.link4 = 1000; NOW = 301")
        self.assertEqual(self.ns.Classify(4, "link4").kind, "ah")

    def test_bound_copy_cached_separately(self):
        self.rt.execute("AH.link3 = 1000; C_Item.IsBound = function(loc) return loc.bound end")
        self.assertEqual(self.ns.Classify(3, "link3", self.rt.eval("{bound = false}")).kind, "ah")
        self.assertIsNone(self.ns.Classify(3, "link3", self.rt.eval("{bound = true}")).kind)

    def test_unloaded_name_not_cached(self):
        self.rt.execute("ITEMS[4][1] = nil")
        self.assertIsNone(self.ns.Classify(4, "link4").kind)
        self.rt.execute("ITEMS[4][1] = 'Linen Cloth'")
        self.assertEqual(self.ns.Classify(4, "link4").kind, "junk")


class FactsTests(unittest.TestCase):
    def test_facts_from_api(self):
        rt, ns = load(stubs='BOUND[5] = true; AH["link5"] = 900')
        ns.items = rt.eval("{['Lean Wolf Flank'] = 'open'}")
        facts = ns.ItemFacts(5, "link5")
        self.assertEqual((facts.classID, facts.equipLoc, facts.unusable, facts.bound, facts.quest),
                         (4, "INVTYPE_CHEST", True, True, False))
        self.assertEqual(facts.prices.ah, 900)
        self.assertFalse(facts.plain)  # green
        self.assertTrue(ns.ItemFacts(10, "link10").plain)
        self.assertTrue(facts.priceData)
        self.assertEqual(ns.ItemFacts(1, "link1").quest, "open")

    def test_location_decides_binding(self):
        rt, ns = load(stubs="C_Item.IsBound = function(loc) return loc.bound end")
        self.assertTrue(ns.ItemFacts(5, "link5", rt.eval("{bound = true}")).bound)
        self.assertFalse(ns.ItemFacts(5, "link5", rt.eval("{bound = false}")).bound)


class KeepAndSetFactsTests(unittest.TestCase):
    STUBS = """
    SET = {}
    C_Container = {GetContainerItemEquipmentSetInfo = function(bag, slot) return SET[slot] == true, SET[slot] and "PvP" or "" end}
    function SLOT(n) return {IsBagAndSlot = function() return true end,
      GetBagAndSlot = function() return 0, n end, IsValid = function() return true end} end
    """

    def setUp(self):
        self.rt, self.ns = load(stubs=self.STUBS)
        self.ns.items = self.rt.eval("{}")

    def test_equipment_set_from_bag_slot(self):
        self.rt.execute("SET[1] = true")
        self.assertTrue(self.ns.ItemFacts(10, "link10", self.rt.eval("SLOT(1)")).equipSet)
        self.assertFalse(self.ns.ItemFacts(10, "link10", self.rt.eval("SLOT(2)")).equipSet)
        self.assertFalse(self.ns.ItemFacts(10, "link10").equipSet)

    def test_set_copy_cached_separately(self):
        self.rt.execute("SET[1] = true")
        self.assertIsNone(self.ns.Classify(10, "link10", self.rt.eval("SLOT(1)")).kind)
        self.assertEqual(self.ns.Classify(10, "link10", self.rt.eval("SLOT(2)")).kind, "junk")

    def test_kept_from_saved_variables(self):
        self.assertFalse(self.ns.ItemFacts(4, "link4").kept)
        self.rt.execute("KeepOrSellDB.keep = {[4] = true}")
        self.assertTrue(self.ns.ItemFacts(4, "link4").kept)
        self.assertIsNone(self.ns.Classify(4, "link4").kind)


class TSMPriceDataTests(unittest.TestCase):
    TSM_WITHOUT_DATA = """
    TSM_API = {ToItemString = function(link) return link end, GetCustomPriceValue = function() return nil end}
    """

    def classify(self, visited):
        rt, ns = load(stubs=self.TSM_WITHOUT_DATA + "KeepOrSellDB.ahVisited = %s" % visited)
        ns.items = rt.eval("{}")
        return ns.Classify(10, "link10").kind

    def test_plain_gear_with_tsm_but_no_scan_stays(self):
        # TSM without realm data must not stand in for Auctionator's "nobody sells it"
        self.assertNotEqual(self.classify("false"), "junk")
        self.assertEqual(self.classify("true"), "junk")


if __name__ == "__main__":
    unittest.main()
