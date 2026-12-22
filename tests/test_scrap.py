"""Tests for the Scrap extension (Scrap.lua)."""
import unittest

from addon import CORE_FILES, load

# 3 silk is worth auctioning, 4 linen is cheap, 5 mail vest is unusable for a druid
STUBS = """
AH = {link3 = 1000, link4 = 15, link5 = 120}
-- like Scrap: the player's list first, then Scrap's automatic (filters, learning)
AUTO = {[99] = true}
Scrap = {junk = {}, IsJunk = function(self, id)
  if self.junk[id] ~= false then return self.junk[id] or AUTO[id] end
end}
"""


class ScrapTests(unittest.TestCase):
    def setUp(self):
        self.rt, self.ns = load(CORE_FILES + ("Scrap.lua",), STUBS)
        self.ns.items = self.rt.eval("{['Lean Wolf Flank'] = 'open'}")
        self.ns.HookScrap()
        self.is_junk = self.rt.eval("function(id) return Scrap:IsJunk(id) end")

    def test_cheap_tradegood_is_junk(self):
        self.assertTrue(self.is_junk(4))

    def test_quest_objective_never_junk(self):
        self.rt.execute("AH.link1 = 6")
        self.assertFalse(self.is_junk(1))

    def test_ah_worthy_not_junk(self):
        self.assertFalse(self.is_junk(3))

    def test_wearable_equipment_never_junk(self):
        self.rt.execute("AH.link7 = 1")
        self.assertFalse(self.is_junk(7))

    def test_white_gear_without_price_is_junk(self):
        self.assertTrue(self.is_junk(10))

    def test_white_gear_kept_before_auction_house_visit(self):
        self.rt.execute("KeepOrSellDB.ahVisited = nil")
        self.assertFalse(self.is_junk(10))

    def test_white_shirt_kept(self):
        self.assertFalse(self.is_junk(11))

    def test_unusable_equipment_is_junk(self):
        self.assertTrue(self.is_junk(5))

    def test_scrap_own_junk_kept(self):
        self.assertTrue(self.is_junk(99))

    def test_scrap_automatic_never_takes_a_quest_objective(self):
        # reported on CurseForge: Scrap sold Darkshore Grouper although a quest needs it
        self.rt.execute("AUTO[1] = true")
        self.assertFalse(self.is_junk(1))

    def test_scrap_automatic_never_takes_a_keep_mark(self):
        self.rt.execute("AUTO[4] = true; KeepOrSellDB.keep = {[4] = true}")
        self.assertFalse(self.is_junk(4))

    def test_scrap_automatic_never_sells_what_goes_to_the_auction_house(self):
        # reported on GitHub (#7): Scrap sold grey Troll Sweat that KeepOrSell put into the AuctionHouse group
        self.rt.execute("AUTO[3] = true")
        self.assertFalse(self.is_junk(3))

    def test_scrap_automatic_never_sells_what_goes_to_disenchant(self):
        self.rt.execute("AUTO[3] = true")
        self.ns.Classify = self.rt.eval("function() return {kind = 'disenchant'} end")
        self.assertFalse(self.is_junk(3))

    def test_scrap_automatic_takes_what_keeporsell_has_no_group_for(self):
        # no price known: KeepOrSell has no say, Scrap decides
        self.rt.execute("AUTO[3] = true")
        self.ns.Classify = self.rt.eval("function() return {needsPrice = true} end")
        self.assertTrue(self.is_junk(3))

    def test_scrap_list_of_the_player_beats_the_auction_house(self):
        self.rt.execute("Scrap.junk[3] = true")
        self.assertTrue(self.is_junk(3))

    def test_scrap_list_of_the_player_beats_a_quest_objective(self):
        self.rt.execute("Scrap.junk[1] = true")
        self.assertTrue(self.is_junk(1))

    def test_marked_junk_leaves_the_auction_house_group(self):
        self.assertEqual(self.ns.Classify(3, "link3").kind, "ah")
        # the mark counts at once, although the decision above is cached
        self.rt.execute("Scrap.junk[3] = true")
        verdict = self.ns.Classify(3, "link3")
        self.assertEqual((verdict.kind, verdict.reason), ("junk", "marked"))
        self.rt.execute("Scrap.junk[3] = false")
        self.assertEqual(self.ns.Classify(3, "link3").kind, "ah")

    def test_scrap_automatic_is_no_mark(self):
        self.rt.execute("AUTO[3] = true")
        self.assertEqual(self.ns.Classify(3, "link3").kind, "ah")

    def test_toggling_a_mark_refreshes(self):
        self.rt.execute("""
          Scrap.ToggleJunk = function(self, id) self.junk[id] = true end
          hooksecurefunc = function(t, name, f)
            local original = t[name]
            t[name] = function(...) original(...); f(...) end
          end""")
        self.ns.SettingsChanged = self.rt.eval("function() REFRESHED = true end")
        self.ns.HookScrap()
        self.rt.execute("Scrap:ToggleJunk(3)")
        self.assertTrue(self.rt.eval("REFRESHED"))

    def test_user_marked_not_junk_respected(self):
        self.rt.execute("Scrap.junk[4] = false")
        self.assertFalse(self.is_junk(4))

    def test_switch_off(self):
        self.rt.execute("KeepOrSellDB.scrap = false")
        self.assertFalse(self.is_junk(4))


if __name__ == "__main__":
    unittest.main()
