"""Tests for the hints (Hints.lua) and unopened professions (Professions.lua)."""
import unittest

from addon import CORE_FILES, load

STUBS = """
-- bag 0: linen (stale price), silk (no price), potion (fine)
BAG = {[1] = 4, [2] = 3, [3] = 9}
NUM_BAG_SLOTS = 0
C_Container = {
  GetContainerNumSlots = function(bag) return 3 end,
  GetContainerItemInfo = function(bag, slot) return {itemID = BAG[slot], hyperlink = "link" .. BAG[slot]} end,
}
AH = {link4 = 15, link9 = 10}
AGE = {link4 = 30}
function GetProfessions() return 1, 2, nil, 3 end
function GetProfessionInfo(i)
  if i == 1 then return "Tailoring", 0, 50, 75, 0, 0, 197 end
  if i == 2 then return "First Aid", 0, 50, 75, 0, 0, 129 end
  return "Fishing", 0, 1, 75, 0, 0, 356
end
"""


class CollectTests(unittest.TestCase):
    def setUp(self):
        self.rt, self.ns = load(CORE_FILES + ("Bags.lua", "Hints.lua"), STUBS)
        self.db = self.rt.eval("KeepOrSellDB")

    def collect(self, **state):
        state.setdefault("unopened", [])
        table = self.rt.table_from({k: v for k, v in state.items() if k != "unopened"})
        table.unopened = self.rt.table_from(state["unopened"])
        return list(self.ns.CollectHints(table, self.db).values())

    def test_nothing_to_do(self):
        self.assertEqual(self.collect(auctionator=True, ahVisited=True, stale=0), [])

    def test_tsm_alone_needs_no_auctionator_hint(self):
        # TSM prices already sort items into the auction house group
        self.assertEqual(self.collect(auctionator=False, tsm=True, ahVisited=False, stale=0), [])

    def test_tsm_only_needs_no_scan_hint(self):
        # with option tsmOnly Auctionator is there just for its tabs
        self.assertEqual(self.collect(auctionator=True, tsm=True, tsmOnly=True, ahVisited=False, stale=0), [])

    def test_forever_ledger_hints_like_auctionator(self):
        self.assertEqual(self.collect(ledger=True, ahVisited=True, stale=0), [])
        self.assertIn("Visit the auction house", self.collect(ledger=True, ahVisited=False, stale=0)[0])
        self.assertIn("older than 7 days", self.collect(ledger=True, ahVisited=True, stale=2)[0])

    def test_without_auctionator(self):
        hints = self.collect(auctionator=False, ahVisited=False, stale=0)
        self.assertEqual(len(hints), 1)
        self.assertIn("Neither Auctionator nor Forever Ledger is loaded", hints[0])

    def test_never_scanned(self):
        hints = self.collect(auctionator=True, ahVisited=False, stale=3)
        self.assertEqual(len(hints), 1)
        self.assertIn("Visit the auction house", hints[0])

    def test_prices_and_professions(self):
        hints = self.collect(auctionator=True, ahVisited=True, stale=3, unopened=["Tailoring"])
        self.assertIn("older than 7 days for 3 item(s)", hints[0])
        self.assertIn("Tailoring", hints[1])

    def test_professions_hint_follows_option(self):
        self.db.profession = False
        self.assertEqual(self.collect(auctionator=True, ahVisited=True, stale=0, unopened=["Tailoring"]), [])


    def test_items_to_open(self):
        hints = self.collect(auctionator=True, ahVisited=True, stale=0, open=10)
        self.assertEqual(len(hints), 1)
        self.assertIn("10 bag slots", hints[0])
        self.assertIn("takes up a bag slot", self.collect(auctionator=True, ahVisited=True, stale=0, open=1)[0])


    def test_unstacked_items(self):
        table = self.rt.eval("""{auctionator = true, ahVisited = true, stale = 0, unopened = {},
          unstacked = {{name = "Scroll: CWAL", slots = 5}, {name = "Rusty Sword", slots = 2}}}""")
        hints = list(self.ns.CollectHints(table, self.db).values())
        self.assertEqual(len(hints), 1)
        self.assertIn("5× Scroll: CWAL, 2× Rusty Sword", hints[0])

    def test_unstacked_list_keeps_duplicates_only(self):
        counts = self.rt.eval("""{[1] = {name = "A", slots = 1}, [2] = {name = "B", slots = 3},
          [3] = {name = "C", slots = 2}}""")
        result = [(e.name, e.slots) for e in self.ns.UnstackedList(counts).values()]
        self.assertEqual(result, [("B", 3), ("C", 2)])


class UnstackedStateTests(unittest.TestCase):
    def setUp(self):
        self.rt, self.ns = load(CORE_FILES + ("Bags.lua", "Hints.lua"), STUBS + """
        ITEMS[30] = {"Scroll: CWAL", 0, 8, "", 15}
        ITEMS[20] = {"Small Barnacled Clam", 7, 0, "", 15}
        BAG = {[1] = 30, [2] = 30, [3] = 20}
        C_Container.GetContainerNumSlots = function(bag) return 4 end
        BAG[4] = 20
        C_Item.GetItemMaxStackSizeByID = function(id) return (id == 30 or id == 20) and 1 or 20 end
        ITEM_OPENABLE = "<Right Click to Open>"
        C_TooltipInfo = {GetItemByID = function(id)
          return {lines = id == 20 and {{leftText = ITEM_OPENABLE}} or {{leftText = "x"}}} end}
        """)

    def test_unstacked_hint_skips_items_to_open(self):
        hints = list(self.ns.GetHints().values())
        unstacked = [h for h in hints if "Don't stack" in h]
        self.assertEqual(len(unstacked), 1, hints)
        self.assertIn("2× Scroll: CWAL", unstacked[0])
        self.assertNotIn("Clam", unstacked[0])
        self.assertTrue(any("2 bag slots" in h for h in hints), hints)

    def test_unstacked_hint_skips_class_items(self):
        # a warlock carries many Soul Shards on purpose; their slots are no surprise
        self.rt.execute("""PLAYER_CLASS = "WARLOCK"
          ITEMS[6265] = {"Soul Shard", 15, 0, "", 15}
          BAG = {[1] = 6265, [2] = 6265, [3] = 6265, [4] = 9}
          local max = C_Item.GetItemMaxStackSizeByID
          C_Item.GetItemMaxStackSizeByID = function(id) return id == 6265 and 1 or max(id) end""")
        self.ns.ClearCache()
        hints = list(self.ns.GetHints().values())
        self.assertFalse(any("Soul Shard" in h for h in hints), hints)

    def test_unstackable(self):
        self.assertTrue(self.ns.IsUnstackable(30))
        self.assertFalse(self.ns.IsUnstackable(9))


class OpenStateTests(unittest.TestCase):
    def setUp(self):
        self.rt, self.ns = load(CORE_FILES + ("Bags.lua", "Hints.lua"), STUBS + """
        ITEM_OPENABLE = "<Right Click to Open>"
        ITEMS[20] = {"Small Barnacled Clam", 15, 0, "", 15}
        BAG = {[1] = 20, [2] = 20, [3] = 9}
        C_TooltipInfo = {GetItemByID = function(id)
          return {lines = id == 20 and {{leftText = ITEM_OPENABLE}} or {{leftText = "x"}}} end}
        """)

    def test_counts_slots_of_items_to_open(self):
        hints = list(self.ns.GetHints().values())
        self.assertTrue(any("2 bag slots" in h for h in hints), hints)
        self.assertEqual(self.ns.CountSlots(20), 2)


class StateTests(unittest.TestCase):
    def setUp(self):
        self.rt, self.ns = load(CORE_FILES + ("Bags.lua", "Hints.lua"), STUBS)

    def test_hints_from_bags_and_professions(self):
        hints = list(self.ns.GetHints().values())
        self.assertEqual(len(hints), 2)  # silk without price is no hint
        self.assertIn("older than 7 days for 1 item(s)", hints[0])
        self.assertIn("First Aid, Tailoring", hints[1])  # fishing has no recipes

    def test_opened_profession_drops_out(self):
        self.rt.execute("""C_TradeSkillUI = {
          GetFilteredRecipeIDs = function() return {} end, GetRecipeInfo = function() end,
          GetRecipeSchematic = function() end,
          GetBaseProfessionInfo = function() return {professionName = "Tailoring"} end}""")
        self.ns.ScanProfession()
        self.assertEqual(list(self.ns.UnopenedProfessions().values()), ["First Aid"])

    def test_print_respects_option(self):
        self.rt.execute("PRINTED = 0; print = function() PRINTED = PRINTED + 1 end")
        self.ns.PrintHints()
        self.assertEqual(self.rt.eval("PRINTED"), 2)
        self.rt.execute("PRINTED = 0; KeepOrSellDB.hints = false")
        self.ns.PrintHints()
        self.assertEqual(self.rt.eval("PRINTED"), 0)


if __name__ == "__main__":
    unittest.main()
