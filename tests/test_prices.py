"""Tests for the price classification (Prices.lua)."""
import unittest

from addon import load


class ClassifyTests(unittest.TestCase):
    def setUp(self):
        self.rt, self.ns = load(("Prices.lua",), base=False)

    def test_ah_at_least_factor(self):
        self.assertEqual(self.ns.ClassifyPrice(200, 100, 2), "ah")
        self.assertEqual(self.ns.ClassifyPrice(500, 100, 2), "ah")

    def test_vendor_below_factor(self):
        self.assertEqual(self.ns.ClassifyPrice(199, 100, 2), ("vendor", "factor"))

    def test_unknown_ah_price(self):
        self.assertIsNone(self.ns.ClassifyPrice(None, 100, 2))
        self.assertIsNone(self.ns.ClassifyPrice(0, 100, 2))

    def test_not_vendorable_but_ah_price(self):
        self.assertEqual(self.ns.ClassifyPrice(50, 0, 2), "ah")
        self.assertEqual(self.ns.ClassifyPrice(50, None, 2), "ah")

    def test_min_profit_after_cut(self):
        # 1000 * 0.95 - 100 = 850 copper profit
        self.assertEqual(self.ns.ClassifyPrice(1000, 100, 2, 850), "ah")
        self.assertEqual(self.ns.ClassifyPrice(1000, 100, 2, 851), ("vendor", "minprofit"))

    def test_unsold_auction_must_still_beat_vendor(self):
        # 1s deposit lost once: 300 x 0.95 - 100 = 185 is more than 100, 200 x 0.95 - 100 = 90 is not
        self.assertEqual(self.ns.ClassifyPrice(300, 100, 2, 0, 100), "ah")
        self.assertEqual(self.ns.ClassifyPrice(200, 100, 2, 0, 100), ("vendor", "deposit"))
        # without a vendor price there is no measured deposit and no vendor to compare with
        self.assertEqual(self.ns.ClassifyPrice(200, None, 2, 0, None), "ah")

    def test_min_profit_without_vendor_price_keeps(self):
        # can't be sold to a vendor either
        self.assertIsNone(self.ns.ClassifyPrice(50, 0, 2, 100))


class DepositTests(unittest.TestCase):
    def setUp(self):
        self.rt, self.ns = load(("Prices.lua",), base=False)

    def test_measured_on_forever(self):
        # Moss Agate, 4s vendor: 20c per 2 hours, 2s 40c at 24 hours
        self.assertEqual(self.ns.AuctionDeposit(400, 1, 2), 20)
        self.assertEqual(self.ns.AuctionDeposit(400, 1, 8), 80)
        self.assertEqual(self.ns.AuctionDeposit(400, 1, 24), 240)
        # Wild Leather Leggings, 15s 32c vendor: 76c per 2 hours, rounded down before multiplying
        self.assertEqual(self.ns.AuctionDeposit(1532, 1, 8), 304)

    def test_counts_the_whole_stack(self):
        self.assertEqual(self.ns.AuctionDeposit(1000, 20, 8), 4000)

    def test_without_vendor_price(self):
        self.assertIsNone(self.ns.AuctionDeposit(None, 1, 8))
        self.assertIsNone(self.ns.AuctionDeposit(0, 1, 8))

    def test_minimum_is_one_copper_per_auction(self):
        # Forever lowered the minimum from 1 silver to 1 copper (weekly maintenance, 17/18 November 2026)
        self.assertEqual(self.ns.AuctionDeposit(13, 1, 8), 1)  # Linen Cloth: 0c per 2 hours
        self.assertEqual(self.ns.AuctionDeposit(13, 21, 2), 13)
        self.assertEqual(self.ns.AuctionDeposit(1, 1, 24), 1)

    def test_one_item_for_eight_hours(self):
        self.assertEqual(self.ns.ItemDeposit(13), 1)  # Linen Cloth
        self.assertEqual(self.ns.ItemDeposit(1532), 304)
        self.assertIsNone(self.ns.ItemDeposit(None))
        self.assertAlmostEqual(self.ns.ItemDeposit(13, 21), 52 / 21)
        self.assertEqual(self.ns.ItemDeposit(13, 0), 1)


class PricesTests(unittest.TestCase):
    def setUp(self):
        self.rt, self.ns = load(("Prices.lua",), base=False)
        self.db = self.rt.eval("{factor = 2, minProfit = 0, maxAge = 7}")

    def classify(self, **prices):
        result = self.ns.ClassifyPrices(self.rt.table_from(prices), self.db)
        # lupa unpacks two return values into a tuple, a single one stays as is
        return result if isinstance(result, tuple) else (result, None)

    def test_fresh_price(self):
        self.assertEqual(self.classify(ah=300, vendor=100, age=2, hasAge=True), ("ah", None))

    def test_factor_at_least_minimum(self):
        # below 1.1x the 5% AH cut can make the vendor pay more (Auctionator warns then)
        self.db.factor = 1
        self.assertEqual(self.classify(ah=105, vendor=100), ("vendor", "factor"))
        # 110 passes the factor; the deposit is the next rule that fails
        self.assertEqual(self.classify(ah=110, vendor=100), ("vendor", "deposit"))

    def test_deposit_of_one_item(self):
        # Moss Agate at factor 1.1: 4s vendor, 80c deposit for 8 hours: 4s 50c on the AH brings less than the vendor
        # once an unsold auction loses its deposit, 5s 20c brings more
        self.db.factor = 1.1
        self.assertEqual(self.classify(ah=450, vendor=400), ("vendor", "deposit"))
        self.assertEqual(self.classify(ah=520, vendor=400), ("ah", None))

    def test_cheap_linen_cloth_no_longer_pays_one_silver(self):
        # Linen Cloth: 13c vendor, 27c on the AH; the 1c minimum (1s before November 2026) leaves it worth auctioning
        self.assertEqual(self.classify(ah=27, vendor=13), ("ah", None))

    def test_deposit_shared_by_all_copies(self):
        # 1c vendor, 2c on the AH: one copy loses the whole 1c minimum, 21 copies in one auction share 4c
        self.assertEqual(self.classify(ah=2, vendor=1), ("vendor", "deposit"))
        self.assertEqual(self.classify(ah=2, vendor=1, count=21), ("ah", None))

    def test_stale_price_kept(self):
        self.assertEqual(self.classify(ah=300, vendor=100, age=8, hasAge=True), (None, "stale"))

    def test_older_than_auctionator_keeps_age_is_stale(self):
        self.assertEqual(self.classify(ah=300, vendor=100, hasAge=True), (None, "stale"))

    def test_age_check_off_at_21(self):
        self.db.maxAge = 21
        self.assertEqual(self.classify(ah=300, vendor=100, hasAge=True), ("ah", None))

    def test_no_age_api(self):
        self.assertEqual(self.classify(ah=300, vendor=100), ("ah", None))

    def test_no_price(self):
        self.assertEqual(self.classify(vendor=100), (None, "noprice"))

    def test_min_profit_in_silver(self):
        self.db.minProfit = 9  # 900 copper
        self.assertEqual(self.classify(ah=1000, vendor=100, age=0, hasAge=True), ("vendor", "minprofit"))


class LookupTests(unittest.TestCase):
    def test_lookup_uses_auctionator_and_vendor(self):
        rt, ns = load(("Prices.lua",), stubs='AH["link4"] = 200; AGE["link4"] = 1')
        prices = ns.GetPrices("link4")
        self.assertEqual((prices.ah, prices.vendor, prices.age, prices.hasAge), (200, 13, 1, True))
        self.assertIsNone(ns.GetPrices("link3").ah)

    def test_without_auctionator(self):
        rt, ns = load(("Prices.lua",), stubs="Auctionator = nil")
        prices = ns.GetPrices("link4")
        self.assertEqual((prices.ah, prices.vendor), (None, 13))

    def test_without_link(self):
        rt, ns = load(("Prices.lua",))
        self.assertIsNone(ns.GetPrices(None).vendor)


DAY = 86400
NOW = 100 * DAY


class FreshnessTests(unittest.TestCase):
    def setUp(self):
        self.rt, self.ns = load(("Prices.lua",), base=False)

    def fresh(self, days, visit=None):
        return self.rt.table_from({"days": days, "visit": visit} if visit else {"days": days})

    def test_fewer_days_win_regardless_of_scan_time(self):
        self.assertTrue(self.ns.IsFresher(self.fresh(0), self.fresh(1, NOW)))
        self.assertFalse(self.ns.IsFresher(self.fresh(2, NOW), self.fresh(1)))

    def test_same_day_later_full_scan_wins(self):
        self.assertTrue(self.ns.IsFresher(self.fresh(0, NOW - 300), self.fresh(0, NOW - 3 * 3600)))
        self.assertFalse(self.ns.IsFresher(self.fresh(0, NOW - 3 * 3600), self.fresh(0, NOW - 300)))
        # less than a minute apart counts as the same scan
        self.assertFalse(self.ns.IsFresher(self.fresh(0, NOW - 30), self.fresh(0, NOW - 60)))

    def test_same_day_without_scan_time_is_a_tie(self):
        self.assertFalse(self.ns.IsFresher(self.fresh(0, NOW), self.fresh(0)))
        self.assertFalse(self.ns.IsFresher(self.fresh(0), self.fresh(0, NOW - 3600)))
        self.assertFalse(self.ns.IsFresher(self.fresh(1), self.fresh(1)))

    def test_anything_beats_no_price(self):
        self.assertTrue(self.ns.IsFresher(self.fresh(5), None))
        self.assertFalse(self.ns.IsFresher(None, self.fresh(5)))

    def test_own_freshness_uses_full_scan_only_for_todays_prices(self):
        own = self.ns.OwnFreshness(0, NOW - 3600, NOW)
        self.assertEqual((own.days, own.visit), (0, NOW - 3600))
        self.assertIsNone(self.ns.OwnFreshness(1, NOW - 3600, NOW).visit)
        self.assertIsNone(self.ns.OwnFreshness(0, NOW - 2 * DAY, NOW).visit)  # scan was before today's price
        self.assertIsNone(self.ns.OwnFreshness(0, None, NOW).visit)
        self.assertIsNone(self.ns.OwnFreshness(None, NOW, NOW))  # no age, no usable price

    def test_shared_freshness(self):
        entry = self.rt.table_from({"price": 1, "seen": NOW - 300, "visit": NOW - 300})
        fresh = self.ns.SharedFreshness(entry, NOW)
        self.assertEqual((fresh.days, fresh.visit), (0, NOW - 300))
        fresh = self.ns.SharedFreshness(self.rt.table_from({"price": 1, "seen": NOW - 2 * DAY}), NOW)
        self.assertEqual((fresh.days, fresh.visit), (2, None))


class SharedPriceTests(unittest.TestCase):
    def setUp(self):
        self.rt, self.ns = load(("Prices.lua",), base=False)

    def pick(self, own, shared):
        shared = self.rt.table_from(shared) if shared else None
        return self.ns.PickPrice(self.rt.table_from(own), shared, NOW)

    def test_no_shared_price_keeps_own(self):
        prices = self.pick({"ah": 300, "vendor": 100, "age": 1, "hasAge": True}, None)
        self.assertEqual((prices.ah, prices.age), (300, 1))

    def test_shared_fills_missing_price(self):
        prices = self.pick({"vendor": 100}, {"price": 500, "seen": NOW - 2 * DAY, "from": "Sven"})
        self.assertEqual((prices.ah, prices.vendor, prices.age, prices.hasAge, prices["from"]),
                         (500, 100, 2, True, "Sven"))

    def test_shared_replaces_older_own(self):
        prices = self.pick({"ah": 300, "vendor": 100, "age": 9, "hasAge": True},
                           {"price": 500, "seen": NOW - 1 * DAY, "from": "Sven"})
        self.assertEqual((prices.ah, prices["from"]), (500, "Sven"))
        # own price older than Auctionator reports (age nil) counts as old too
        prices = self.pick({"ah": 300, "hasAge": True}, {"price": 500, "seen": NOW - 1 * DAY, "from": "Sven"})
        self.assertEqual(prices.ah, 500)

    def test_fresher_own_wins(self):
        prices = self.pick({"ah": 300, "vendor": 100, "age": 1, "hasAge": True},
                           {"price": 500, "seen": NOW - 3 * DAY, "from": "Sven"})
        self.assertEqual((prices.ah, prices["from"]), (300, None))

    def test_own_without_age_api_wins(self):
        # older Auctionator without an age: its price is trusted as before
        prices = self.pick({"ah": 300}, {"price": 500, "seen": NOW, "from": "Sven"})
        self.assertEqual(prices.ah, 300)

    def test_same_day_newer_full_scan_wins(self):
        # both today: the later full scan (here the sender's, 5 minutes ago) beats ours from 3 hours ago
        shared = {"price": 40, "seen": NOW - 300, "visit": NOW - 300, "from": "Sven"}
        own = {"ah": 35, "age": 0, "hasAge": True}
        prices = self.ns.PickPrice(self.rt.table_from(own), self.rt.table_from(shared), NOW, NOW - 3 * 3600)
        self.assertEqual((prices.ah, prices.age, prices["from"]), (40, 0, "Sven"))
        # our own full scan is the later one: keep ours
        prices = self.ns.PickPrice(self.rt.table_from(own), self.rt.table_from(shared), NOW, NOW - 60)
        self.assertEqual(prices.ah, 35)

    def test_same_day_without_own_full_scan_keeps_own(self):
        # only searched single items today: no scan time to compare, a tie keeps our price
        shared = {"price": 40, "seen": NOW - 300, "visit": NOW - 300, "from": "Sven"}
        prices = self.ns.PickPrice(self.rt.table_from({"ah": 35, "age": 0, "hasAge": True}),
                                   self.rt.table_from(shared), NOW, None)
        self.assertEqual(prices.ah, 35)

    def lookup(self, share):
        rt, ns = load(("Prices.lua",), stubs="""
          function GetServerTime() return %d end
          KeepOrSellDB.share = %s
          function GetNormalizedRealmName() return "Realm" end
          function UnitFactionGroup() return "Horde" end
          KeepOrSellDB.sharedPrices = {["Realm-Horde"] = {[3] = {price = 700, seen = %d, from = "Sven"}}}
        """ % (NOW, share, NOW - DAY))
        return ns.GetPrices("link3")

    def test_lookup_uses_shared_price(self):
        prices = self.lookup("true")
        self.assertEqual((prices.ah, prices.vendor, prices.age, prices["from"]), (700, 38, 1, "Sven"))

    def test_lookup_ignores_shared_price_when_option_off(self):
        self.assertIsNone(self.lookup("false").ah)


class MergeFallbackTests(unittest.TestCase):
    def setUp(self):
        self.rt, self.ns = load(("Prices.lua",))

    def merge(self, prices, fallback):
        return self.ns.MergeFallback(self.rt.eval(prices), fallback, "tsm")

    def test_own_price_wins(self):
        p = self.merge("{ah = 200, vendor = 13, age = 1, hasAge = true}", 999)
        self.assertEqual((p.ah, p.hasAge, p.source), (200, True, None))

    def test_fills_missing_price(self):
        p = self.merge("{vendor = 13}", 500)
        self.assertEqual((p.ah, p.vendor, p.hasAge, p.source), (500, 13, False, "tsm"))

    def test_no_fallback_keeps_prices(self):
        self.assertIsNone(self.merge("{vendor = 13}", None).ah)
        self.assertIsNone(self.merge("{vendor = 13}", 0).ah)

    def test_stale_own_price_not_replaced(self):
        p = self.merge("{ah = 200, vendor = 13, age = 15, hasAge = true}", 999)
        self.assertEqual((p.ah, p.age), (200, 15))

    def test_tsm_price_never_stale(self):
        p = self.merge("{vendor = 13}", 500)
        self.assertEqual(self.ns.ClassifyPrices(p, self.rt.eval("{factor = 2, maxAge = 3}")), "ah")


TSM_STUB = """
TSM = {}           -- itemString -> copper
TSM_CALLS = 0
TSM_API = {
  ToItemString = function(link) local id = link:match("%d+") return id and ("i:" .. id) end,
  GetCustomPriceValue = function(str, itemString)
    TSM_CALLS = TSM_CALLS + 1
    assert(str == "first(DBMinBuyout, DBMarket)")
    if TSM_FAIL then error("bad argument") end
    return TSM[itemString]
  end,
}
"""


class TSMLookupTests(unittest.TestCase):
    def load(self, extra=""):
        return load(("Prices.lua", "TSM.lua"), stubs=TSM_STUB + extra)

    def test_only_tsm(self):
        rt, ns = self.load('Auctionator = nil; TSM["i:4"] = 300')
        p = ns.GetPrices("link4")
        self.assertEqual((p.ah, p.vendor, p.hasAge, p.source), (300, 13, False, "tsm"))

    def test_auctionator_wins_without_calling_tsm(self):
        rt, ns = self.load('AH["link4"] = 200; TSM["i:4"] = 300')
        self.assertEqual(ns.GetPrices("link4").ah, 200)
        self.assertEqual(rt.eval("TSM_CALLS"), 0)

    def test_tsm_fills_gap_next_to_auctionator(self):
        rt, ns = self.load('TSM["i:3"] = 900')
        self.assertEqual(ns.GetPrices("link3").source, "tsm")

    def test_shared_price_beats_tsm(self):
        rt, ns = self.load("""
          TSM["i:3"] = 900
          function GetServerTime() return %d end
          KeepOrSellDB.share = true
          function GetNormalizedRealmName() return "Realm" end
          function UnitFactionGroup() return "Horde" end
          KeepOrSellDB.sharedPrices = {["Realm-Horde"] = {[3] = {price = 700, seen = %d, from = "Sven"}}}
        """ % (NOW, NOW - DAY))
        p = ns.GetPrices("link3")
        self.assertEqual((p.ah, p["from"], p.source), (700, "Sven", None))
        self.assertEqual(rt.eval("TSM_CALLS"), 0)

    def test_tsm_error_gives_no_price(self):
        rt, ns = self.load('Auctionator = nil; TSM_FAIL = true')
        self.assertIsNone(ns.GetPrices("link4").ah)

    def test_unparsable_link(self):
        rt, ns = self.load('Auctionator = nil; TSM_API.ToItemString = function() return nil end')
        self.assertIsNone(ns.GetTSMPrice("link4"))
        self.assertEqual(rt.eval("TSM_CALLS"), 0)

    def test_no_data_for_realm(self):
        rt, ns = self.load("Auctionator = nil")
        self.assertIsNone(ns.GetPrices("link4").ah)

    def test_without_tsm(self):
        rt, ns = load(("Prices.lua", "TSM.lua"), stubs="Auctionator = nil")
        self.assertIsNone(ns.GetTSMPrice("link4"))
        self.assertIsNone(ns.GetPrices("link4").ah)


class TSMOnlyTests(unittest.TestCase):
    """Option tsmOnly: TSM is the only auction price source, Auctionator stays installed for its tabs."""
    FILES = ("Prices.lua", "TSM.lua", "ForeverLedger.lua")

    def load(self, extra=""):
        return load(self.FILES, stubs=TSM_STUB + LEDGER_STUB + "KeepOrSellDB.tsmOnly = true; " + extra)

    def test_tsm_beats_auctionator(self):
        rt, ns = self.load('AH["link4"] = 200; TSM["i:4"] = 300')
        p = ns.GetPrices("link4")
        self.assertEqual((p.ah, p.vendor, p.hasAge, p.source), (300, 13, False, "tsm"))

    def test_no_tsm_price_ignores_auctionator(self):
        rt, ns = self.load('AH["link4"] = 200')
        self.assertIsNone(ns.GetPrices("link4").ah)

    def test_ignores_forever_ledger(self):
        rt, ns = self.load('Auctionator = nil; LEDGER[4] = {250, 200, 8, %d}' % NOW)
        self.assertIsNone(ns.GetPrices("link4").ah)

    def test_ignores_shared_prices(self):
        rt, ns = self.load("""
          KeepOrSellDB.share = true
          function GetNormalizedRealmName() return "Realm" end
          function UnitFactionGroup() return "Horde" end
          KeepOrSellDB.sharedPrices = {["Realm-Horde"] = {[3] = {price = 700, seen = %d, from = "Sven"}}}
          TSM["i:3"] = 900
        """ % (NOW - DAY))
        p = ns.GetPrices("link3")
        self.assertEqual((p.ah, p["from"], p.source), (900, None, "tsm"))

    def test_by_item_id_for_disenchanting_materials(self):
        rt, ns = self.load('TSM["i:10940"] = 55; LEDGER[10940] = {60, 50, 8, %d}' % NOW)
        p = ns.GetPricesByID(10940)
        self.assertEqual((p.ah, p.hasAge, p.source), (55, False, "tsm"))
        self.assertIsNone(ns.GetPricesByID(10938).ah)

    def test_without_tsm_the_option_does_nothing(self):
        rt, ns = self.load('TSM_API = nil; AH["link4"] = 200')
        self.assertFalse(ns.TSMOnly())
        self.assertEqual(ns.GetPrices("link4").ah, 200)

    def test_option_off_by_default(self):
        rt, ns = load(self.FILES, stubs=TSM_STUB)
        self.assertFalse(ns.TSMOnly())

    def test_auction_house_visit_is_no_price_data(self):
        # Auctionator's visit says nothing about TSM's data, like TSM alone
        rt, ns = self.load("KeepOrSellDB.ahVisited = true")
        self.assertFalse(ns.HasPriceData())
        rt.execute("KeepOrSellDB.tsmOnly = false")
        self.assertTrue(ns.HasPriceData())


LEDGER_STUB = """
LEDGER = {}        -- itemID -> {typical, cheapest, listed, scan time}
function GetServerTime() return %d end
ForeverLedgerAPI = {
  version = 1,
  GetPrice = function(id)
    assert(type(id) == "number")
    if LEDGER_FAIL then error("broken") end
    if LEDGER[id] then return unpack(LEDGER[id], 1, 4) end
  end,
  GetLastFullScan = function() return LEDGER_SCAN end,
}
""" % NOW


class ForeverLedgerTests(unittest.TestCase):
    FILES = ("Prices.lua", "TSM.lua", "ForeverLedger.lua")

    def load(self, extra=""):
        return load(self.FILES, stubs=LEDGER_STUB + extra)

    def prices(self, extra):
        return self.load(extra)[1].GetPrices("link4")

    def test_alone_gives_cheapest_price_with_age(self):
        p = self.prices("Auctionator = nil; LEDGER[4] = {250, 200, 8, %d}" % (NOW - 2 * DAY - 100))
        self.assertEqual((p.ah, p.vendor, p.age, p.hasAge, p.source), (200, 13, 2, True, "ledger"))

    def test_old_price_is_stale(self):
        rt, ns = self.load("Auctionator = nil; LEDGER[4] = {250, 200, 8, %d}" % (NOW - 9 * DAY))
        self.assertTrue(ns.IsStale(ns.GetPrices("link4"), rt.eval("KeepOrSellDB")))

    def test_clock_ahead_of_the_server_counts_as_now(self):
        p = self.prices("Auctionator = nil; LEDGER[4] = {250, 200, 8, %d}" % (NOW + 500))
        self.assertEqual((p.age, p.seen), (0, NOW))

    def test_fills_a_price_auctionator_lacks(self):
        self.assertEqual(self.prices("LEDGER[4] = {250, 200, 8, %d}" % NOW).source, "ledger")

    def test_fewer_days_than_auctionator_wins(self):
        p = self.prices('AH["link4"] = 300; AGE["link4"] = 5; LEDGER[4] = {250, 200, 8, %d}' % (NOW - DAY))
        self.assertEqual((p.ah, p.age, p.source), (200, 1, "ledger"))

    def test_same_day_keeps_auctionator(self):
        # Auctionator knows the versions of random-stat gear, Forever Ledger's API only the item
        p = self.prices('AH["link4"] = 300; AGE["link4"] = 1; LEDGER[4] = {250, 200, 8, %d}' % (NOW - DAY))
        self.assertEqual((p.ah, p.source), (300, None))

    def test_auctionator_without_age_api_wins(self):
        p = self.prices("""Auctionator.API.v1.GetAuctionAgeByItemLink = nil
          AH["link4"] = 300; LEDGER[4] = {250, 200, 8, %d}""" % NOW)
        self.assertEqual(p.ah, 300)

    def test_auctionator_price_too_old_for_an_age_loses(self):
        p = self.prices("""Auctionator.API.v1.GetAuctionAgeByItemLink = function() return nil end
          AH["link4"] = 300; LEDGER[4] = {250, 200, 8, %d}""" % (NOW - 15 * DAY))
        self.assertEqual((p.ah, p.age), (200, 15))

    def test_none_listed_is_no_price(self):
        self.assertIsNone(self.prices("Auctionator = nil; LEDGER[4] = {nil, nil, 0, %d}" % NOW).ah)

    def test_beats_tsm(self):
        p = self.prices(TSM_STUB + 'Auctionator = nil; TSM["i:4"] = 900; LEDGER[4] = {250, 200, 8, %d}' % NOW)
        self.assertEqual((p.ah, p.source), (200, "ledger"))

    def test_by_item_id(self):
        rt, ns = self.load("Auctionator = nil; LEDGER[10940] = {60, 50, 8, %d}" % (NOW - DAY))
        p = ns.GetPricesByID(10940)
        self.assertEqual((p.ah, p.age, p.hasAge), (50, 1, True))

    def test_error_broken_or_newer_api_gives_no_price(self):
        for extra in ("LEDGER_FAIL = true", "ForeverLedgerAPI.version = 2", "ForeverLedgerAPI.GetPrice = nil",
                      "ForeverLedgerAPI = nil"):
            self.assertIsNone(self.prices("Auctionator = nil; LEDGER[4] = {250, 200, 8, %d}; %s" % (NOW, extra)).ah, extra)

    SHARE = """
      KeepOrSellDB.share = true
      function UnitFactionGroup() return "Horde" end
      KeepOrSellDB.sharedPrices = {["Realm-Horde"] = {[4] = {price = 700, seen = %d, visit = %d, from = "Sven"}}}
    """

    def test_shared_price_from_a_later_scan_today_wins(self):
        ledger = "Auctionator = nil; LEDGER[4] = {250, 200, 8, %d}" % (NOW - 3600)
        self.assertEqual(self.prices(ledger + self.SHARE % (NOW - 600, NOW - 600)).ah, 700)
        p = self.prices(ledger + self.SHARE % (NOW - 7200, NOW - 7200))
        self.assertEqual((p.ah, p.source), (200, "ledger"))

    def has_data(self, extra):
        rt, ns = self.load("function UnitFactionGroup() return 'Horde' end; KeepOrSellDB.ahVisited = true; " + extra)
        return ns.HasPriceData()

    def test_price_data_needs_a_full_scan_of_this_house(self):
        # only then a missing price means nobody sells the item
        scanned = "KeepOrSellDB.fullScans = {['Realm-Horde'] = %d}; LEDGER_SCAN = %d; " % (NOW, NOW)
        self.assertTrue(self.has_data("Auctionator = nil; " + scanned))
        self.assertFalse(self.has_data("Auctionator = nil"))
        self.assertFalse(self.has_data("Auctionator = nil; LEDGER_SCAN = %d" % NOW))
        self.assertFalse(self.has_data("Auctionator = nil; " + scanned + "LEDGER_SCAN = nil"))
        self.assertFalse(self.has_data("Auctionator = nil; " + scanned + "ForeverLedgerAPI = nil"))
        self.assertTrue(self.has_data(""))  # with Auctionator a visit is enough, as before


if __name__ == "__main__":
    unittest.main()
